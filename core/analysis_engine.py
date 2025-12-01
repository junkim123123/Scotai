"""
Analysis Engine Module - Phase 2: 데이터 접근 레이어 및 리스크 스코어링 통합
ShipmentSpec을 받아서 AnalysisResult를 생성하는 순수 Python 모듈

이 모듈은:
- Streamlit 의존성 없음
- 순수 함수로 구성 (테스트 가능)
- 데이터 접근 레이어 우선 사용 (하드코딩 상수는 fallback)
- 리스크 스코어링 통합
"""

from typing import Dict, Any, Optional, Tuple
import logging
from core.models import ShipmentSpec, AnalysisResult, CostBreakdown, ParsedInput, RiskLevel
from core.business_rules import calculate_estimated_costs, assess_risk_level
from core.errors import NexSupplyError
from services.analysis_service import enrich_analysis_result, calculate_final_costs
from core.data_access import get_freight_rate, get_duty_rate, get_extra_costs, get_reference_transactions, get_product_pricing_hint
from core.risk_scoring import compute_risk_scores

logger = logging.getLogger(__name__)


def run_analysis(spec: ShipmentSpec, api_key: Optional[str] = None) -> Dict[str, Any]:
    """
    ShipmentSpec을 받아서 분석 결과를 생성 (Phase 2: 데이터 접근 레이어 통합)
    
    이 함수는:
    1. 데이터 접근 레이어에서 실제 데이터 조회 (운임, 관세, 부대비용)
    2. 데이터 없을 때만 fallback 사용 + data_warning 플래그
    3. Base/Best/Worst 시나리오 계산
    4. 리스크 스코어링 통합
    5. 심층 분석 데이터 생성 (경쟁사 분석, 규제 체크리스트, 마케팅 키워드)
    6. UI 호환 가능한 딕셔너리 형태로 반환
    
    Args:
        spec: ShipmentSpec 인스턴스
        api_key: Optional Gemini API 키 (심층 분석용)
        
    Returns:
        분석 결과 딕셔너리 (기존 UI와 호환 + 새로운 구조화된 필드)
        
    Raises:
        NexSupplyError: 분석 실패 시
    """
    try:
        # Step 1: 수량 정규화 (유닛 타입 고려)
        normalized_quantity = _normalize_quantity(spec)
        
        # Step 2: 데이터 접근 레이어에서 실제 데이터 조회
        data_quality = {"used_fallbacks": []}
        
        # 상품 가격/마진/세금 힌트 조회
        pricing_hint = get_product_pricing_hint(spec)
        if not pricing_hint:
            data_quality["used_fallbacks"].append("product_pricing")
        
        # 운임 정보 조회
        freight_rate = get_freight_rate(spec)
        if freight_rate.source == "fallback":
            data_quality["used_fallbacks"].append("freight")
        
        # 관세율 조회
        duty_rate = get_duty_rate(spec)
        if duty_rate is None:
            data_quality["used_fallbacks"].append("duty")
        
        # 부대비용 조회
        extra_costs = get_extra_costs(spec)
        if extra_costs.source == "fallback":
            data_quality["used_fallbacks"].append("extra_costs")
        
        # 유사 거래 데이터 조회
        reference_transactions = get_reference_transactions(spec, limit=5)
        data_quality["reference_transaction_count"] = len(reference_transactions)
        if len(reference_transactions) == 0:
            data_quality["used_fallbacks"].append("reference_transactions")
        
        # Step 3: 비용 계산 (데이터 접근 레이어 우선 사용)
        retail_price = spec.target_retail_price
        if not retail_price:
            retail_price = _estimate_retail_price_with_ai(spec, pricing_hint)
            spec.data_warnings.append("Retail price was estimated by AI.")

        # Manufacturing cost (FOB 단가 우선)
        manufacturing_cost = spec.fob_price_per_unit
        if not manufacturing_cost and pricing_hint:
            manufacturing_cost = (pricing_hint.typical_fob_low_usd + pricing_hint.typical_fob_high_usd) / 2
        
        if manufacturing_cost and manufacturing_cost > 0 and manufacturing_cost < retail_price:
            pass # Use provided manufacturing_cost
        else:
            if pricing_hint:
                 manufacturing_cost = (pricing_hint.typical_fob_low_usd + pricing_hint.typical_fob_high_usd) / 2
            else:
                # Fallback: 기존 로직 사용
                temp_breakdown = calculate_estimated_costs(
                    user_input=f"{spec.product_name} {spec.quantity} {spec.unit_type}",
                    retail_price=retail_price,
                    volume=normalized_quantity
                )
                manufacturing_cost = temp_breakdown.get('manufacturing', 0)
        
        if pricing_hint:
            if spec.fob_price_per_unit:
                if not (pricing_hint.typical_fob_low_usd <= spec.fob_price_per_unit <= pricing_hint.typical_fob_high_usd):
                    spec.data_warnings.append("Provided FOB price is outside the typical range.")
            if spec.target_retail_price:
                if not (pricing_hint.typical_retail_price_low_usd <= spec.target_retail_price <= pricing_hint.typical_retail_price_high_usd):
                    spec.data_warnings.append("Provided retail price is outside the typical range.")
        
        # Shipping cost (데이터 접근 레이어 사용)
        # 간단한 추정: weight_kg 계산 (기존 로직 활용)
        estimated_weight_kg = _estimate_weight(spec, normalized_quantity)
        
        if freight_rate.rate_per_kg:
            shipping_cost = estimated_weight_kg * freight_rate.rate_per_kg
        elif freight_rate.rate_per_cbm:
            estimated_cbm = estimated_weight_kg / 200.0  # 일반적인 밀도
            shipping_cost = estimated_cbm * freight_rate.rate_per_cbm
        else:
            # Fallback
            shipping_cost = estimated_weight_kg * 5.0
        
        # Duty cost (데이터 접근 레이어 사용)
        if duty_rate is not None:
            duty_cost = (manufacturing_cost + shipping_cost) * duty_rate
        else:
            # Fallback
            duty_cost = manufacturing_cost * 0.038
        
        # Extra costs (부대비용)
        misc_cost = (
            extra_costs.terminal_handling +
            extra_costs.customs_clearance +
            extra_costs.inland_transport
        )
        
        # Base case cost breakdown
        base_cost_breakdown = {
            "manufacturing": manufacturing_cost,
            "shipping": shipping_cost,
            "duty": duty_cost,
            "misc": misc_cost
        }
        
        # Step 4: Best/Worst 시나리오 계산
        # Best case: -10% 변동
        best_cost_breakdown = {
            "manufacturing": manufacturing_cost * 0.90,
            "shipping": shipping_cost * 0.90,
            "duty": duty_cost * 0.90,
            "misc": misc_cost * 0.90
        }
        
        # Worst case: +15% 변동
        worst_cost_breakdown = {
            "manufacturing": manufacturing_cost * 1.15,
            "shipping": shipping_cost * 1.15,
            "duty": duty_cost * 1.15,
            "misc": misc_cost * 1.15
        }
        
        # 최종 비용 정규화
        base_final = calculate_final_costs(
            cost_breakdown=base_cost_breakdown,
            volume=normalized_quantity,
            retail_price=retail_price
        )
        best_final = calculate_final_costs(
            cost_breakdown=best_cost_breakdown,
            volume=normalized_quantity,
            retail_price=retail_price
        )
        worst_final = calculate_final_costs(
            cost_breakdown=worst_cost_breakdown,
            volume=normalized_quantity,
            retail_price=retail_price
        )
        
        unit_ddp_base = base_final.get('unit_ddp', 0)
        unit_ddp_best = best_final.get('unit_ddp', 0)
        unit_ddp_worst = worst_final.get('unit_ddp', 0)
        
        
        cost_scenarios = {
            "base": unit_ddp_base,
            "best": unit_ddp_best,
            "worst": unit_ddp_worst
        }
        
        # Step 5: 리스크 스코어링
        risk_scores = compute_risk_scores(spec, cost_scenarios, data_quality, pricing_hint)
        
        # Step 6: 기존 리스크 평가 (하위 호환성)
        risk_level, risk_notes = assess_risk_level(
            cost_breakdown=base_final,
            volume=normalized_quantity,
            market=spec.destination_country
        )
        
        # Step 7: 수익성 계산
        net_profit_per_unit = retail_price - unit_ddp_base if retail_price > 0 else 0
        net_margin = (net_profit_per_unit / retail_price * 100) if retail_price > 0 else 0
        
        # Step 8: 리드타임 (운임 데이터에서 가져오기)
        lead_time_days = freight_rate.transit_days if freight_rate.transit_days else 45
        
        # Step 9: 결과 딕셔너리 구성 (기존 UI 호환 + 새로운 필드)
        result = {
            # 기존 필드 (하위 호환성)
            "cost_breakdown": {
                "manufacturing": base_final.get('manufacturing', 0),
                "shipping": base_final.get('shipping', 0),
                "duty": base_final.get('duty', 0),
                "misc": base_final.get('misc', 0),
                "total_landed_cost": unit_ddp_base,
                "currency": "USD"
            },
            "profitability": {
                "retail_price": retail_price,
                "unit_ddp": unit_ddp_base,
                "net_profit_per_unit": net_profit_per_unit,
                "net_profit_percent": net_margin,
                "total_profit": net_profit_per_unit * normalized_quantity
            },
            "risk_analysis": {
                "level": risk_level,
                "notes": risk_notes
            },
            "lead_time": {
                "total_days": lead_time_days,
                "breakdown": f"Production (15d) + Shipping ({freight_rate.transit_days - 20}d) + Customs (5d)"
            },
            "ai_context": {
                "assumptions": {
                    "volume": normalized_quantity,
                    "market": spec.destination_country,
                    "origin": spec.origin_country,
                    "product_name": spec.product_name,
                    "unit_type": spec.unit_type,
                    "channel": spec.channel or "Amazon FBA"
                }
            },
            # 새로운 구조화된 필드 (Phase 2)
            "cost_scenarios": cost_scenarios,  # base, best, worst
            "risk_scores": risk_scores,  # success_probability, overall_risk_score, sub-scores
            "data_quality": data_quality,  # used_fallbacks, reference_transaction_count
            "shipment_spec": spec.model_dump(),
            "data_warnings": spec.data_warnings + (
                [f"Data Gaps: {', '.join(data_quality['used_fallbacks'])}"]
                if data_quality['used_fallbacks'] else []
            ),
            "is_estimated": spec.is_estimated or len(data_quality['used_fallbacks']) > 0,
            "market_context": {
                "average_import_price_last_month": (manufacturing_cost * 1.05), # Simulated
                "price_trend": "stable",
                "category": spec.product_category or "similar products"
            }
        }
        
        # Step 10: 심층 분석 데이터 생성 (경쟁사 분석, 규제 체크리스트, 마케팅 키워드)
        try:
            deep_analysis = _generate_deep_analysis(spec, retail_price, unit_ddp_base, api_key=api_key)
            result.update(deep_analysis)
        except Exception as e:
            logger.warning(f"Deep analysis generation failed: {e}, using fallback")
            # Fallback: 기본값으로 채우기
            result.update(_get_fallback_deep_analysis(spec, retail_price, unit_ddp_base))
        
        # Step 11: Macro Environment Analysis 추가 (No Zero 정책 적용)
        try:
            from services.risk_engine import RiskEngine
            risk_engine = RiskEngine()
            macro_analysis = risk_engine.get_macro_analysis_scores(
                market=spec.destination_country,
                product_category=spec.product_category,
                origin_country=spec.origin_country,
                destination_country=spec.destination_country
            )
            result['macro_analysis'] = macro_analysis
        except Exception as e:
            logger.warning(f"Macro analysis generation failed: {e}, using defaults")
            # Fallback: 기본값 (0이 아닌 값)
            result['macro_analysis'] = {
                "geopolitical_risk": {"score": 25, "factors": {"Trade Relations": 30, "Political Stability": 60, "Regulatory Changes": 25}},
                "supplier_stability": {"score": 65, "factors": {"On-time Delivery": 70, "Quality Claims": 60, "Supplier Experience": 65}},
                "market_volatility": {"score": 35, "factors": {"Raw Materials": 30, "Exchange Rate": 50, "Oil Price": 40}}
            }
        
        logger.info(
            f"Analysis complete: {spec.product_name}, Landed Cost ${unit_ddp_base:.2f}, "
            f"Margin {net_margin:.1f}%, Success Prob {risk_scores['success_probability']:.1%}, "
            f"Risk Score {risk_scores['overall_risk_score']:.1f}/100"
        )
        
        return result
        
    except Exception as e:
        logger.error(f"run_analysis failed: {e}", exc_info=True)
        raise NexSupplyError(f"Analysis failed: {str(e)}") from e


def _estimate_weight(spec: ShipmentSpec, quantity: int) -> float:
    """
    제품 무게 추정 (Phase 5: product_category 우선 사용)
    
    Args:
        spec: ShipmentSpec 인스턴스
        quantity: 정규화된 수량
        
    Returns:
        총 무게 (kg)
    """
    # Phase 5: product_category가 있으면 우선 사용
    if spec.product_category:
        category_weights = {
            'korean_snack': 0.1,  # 과자류: 100g
            'korean_ramen': 0.12,  # 라면: 120g
            'korean_confectionery': 0.15,  # 제과류: 150g
        }
        weight_per_unit = category_weights.get(spec.product_category)
        if weight_per_unit:
            return weight_per_unit * quantity
    
    # Fallback: 기존 키워드 매칭
    from core.business_rules import PRODUCT_KEYWORD_DATABASE
    
    product_lower = spec.product_name.lower()
    
    best_match = "default"
    for keyword in PRODUCT_KEYWORD_DATABASE:
        if keyword in product_lower:
            best_match = keyword
            break
    
    product_data = PRODUCT_KEYWORD_DATABASE[best_match]
    weight_per_unit = product_data["weight_kg"]
    
    return weight_per_unit * quantity


def _estimate_retail_price_with_ai(spec: ShipmentSpec, pricing_hint: Optional[Any]) -> float:
    """
    AI를 사용하여 시장 평균 소매가를 추정합니다.
    
    개선사항:
    - Gemini API를 직접 사용하여 더 정확한 추정
    - 제품 카테고리와 목적지 국가를 고려한 추정
    - 여러 fallback 레벨 제공
    """
    try:
        import google.generativeai as genai
        import os
        from dotenv import load_dotenv
        
        # API 키 설정
        load_dotenv()
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("GEMINI_API_KEY not found")
        
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel('gemini-1.5-pro')
        
        # 상세한 프롬프트 작성
        prompt = f"""You are a market research analyst. Estimate the typical retail price in USD for the following product sold in {spec.destination_country}.

Product: {spec.product_name}
Category: {spec.product_category or 'General'}
Destination Market: {spec.destination_country}
Sales Channel: {spec.channel or 'Amazon FBA'}

Consider:
- Similar products on Amazon/e-commerce platforms
- Typical markup from wholesale to retail (usually 2-5x for consumer goods)
- Market standards for this product category

Return ONLY a single number (the estimated retail price in USD), no explanation needed.
Example: 4.99

If you cannot estimate, return 0."""
        
        response = model.generate_content(prompt)
        
        if response and response.text:
            # 숫자만 추출
            import re
            numbers = re.findall(r'\d+\.?\d*', response.text)
            if numbers:
                estimated_price = float(numbers[0])
                if 0.1 <= estimated_price <= 1000:  # 합리적인 범위 검증
                    logger.info(f"AI estimated retail price for '{spec.product_name}': ${estimated_price}")
                    return estimated_price
        
        raise ValueError("AI response did not contain a valid price")
        
    except Exception as e:
        logger.warning(f"AI retail price estimation failed: {e}")
        
        # Fallback 1: Pricing hint 사용
        if pricing_hint and hasattr(pricing_hint, 'typical_retail_price_low_usd') and hasattr(pricing_hint, 'typical_retail_price_high_usd'):
            avg_price = (pricing_hint.typical_retail_price_low_usd + pricing_hint.typical_retail_price_high_usd) / 2
            if avg_price > 0:
                logger.info(f"Using pricing hint average: ${avg_price}")
                return avg_price
        
        # Fallback 2: 제품 카테고리 기반 추정
        category_defaults = {
            'korean_snack': 3.99,
            'korean_ramen': 2.99,
            'korean_confectionery': 4.99,
        }
        if spec.product_category and spec.product_category in category_defaults:
            default_price = category_defaults[spec.product_category]
            logger.info(f"Using category default for {spec.product_category}: ${default_price}")
            return default_price
        
        # Fallback 3: FOB 가격 기반 추정 (일반적으로 3-5배 마크업)
        if spec.fob_price_per_unit and spec.fob_price_per_unit > 0:
            estimated_retail = spec.fob_price_per_unit * 4.0  # 4배 마크업 가정
            logger.info(f"Using FOB-based estimate (4x markup): ${estimated_retail}")
            return estimated_retail
        
        # Final fallback: 범용 기본값
        logger.warning("Using final fallback retail price: $5.00")
        return 5.0


def _generate_deep_analysis(
    spec: ShipmentSpec,
    retail_price: float,
    unit_ddp: float,
    api_key: Optional[str] = None
) -> Dict[str, Any]:
    """
    Gemini AI를 사용하여 심층 분석 데이터 생성
    - 경쟁사 가격 분석 (Alibaba/Amazon)
    - 규제 체크리스트
    - 마케팅 키워드
    
    Args:
        spec: ShipmentSpec 인스턴스
        retail_price: 소매 가격
        unit_ddp: 단위당 DDP 비용
        api_key: Optional Gemini API 키
        
    Returns:
        심층 분석 데이터 딕셔너리
    """
    try:
        import google.generativeai as genai
        import os
        import json
        import re
        from dotenv import load_dotenv
        
        # API 키 설정
        if not api_key:
            load_dotenv()
            api_key = os.getenv("GEMINI_API_KEY")
            if not api_key:
                raise ValueError("GEMINI_API_KEY not found")
        
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel('gemini-1.5-pro')
        
        # 상세 프롬프트 작성
        prompt = f"""You are a world-class sourcing analyst. Generate comprehensive market analysis for the following product:

Product: {spec.product_name}
Category: {spec.product_category or 'General'}
Origin: {spec.origin_country}
Destination: {spec.destination_country}
Estimated Unit DDP Cost: ${unit_ddp:.2f}
Target Retail Price: ${retail_price:.2f}
Sales Channel: {spec.channel or 'Amazon FBA'}

Return ONLY valid JSON (no markdown, no code blocks):

{{
  "competitor_analysis": {{
    "alibaba_price_range": {{"low_usd": float, "high_usd": float}},
    "amazon_price_range": {{"low_usd": float, "high_usd": float}},
    "market_position": "string (Competitive/Premium/Budget)"
  }},
  "regulatory_checklist": [
    {{
      "name": "string (specific regulation name, e.g., FDA Facility Registration)",
      "details": "string (brief description)",
      "link": "string (URL to agency)",
      "priority": "string (High/Medium/Low)",
      "estimated_cost": float,
      "estimated_time_days": int
    }}
  ],
  "marketing_keywords": [
    {{
      "keyword": "string",
      "search_volume": "string (High/Medium/Low)",
      "competition": "string (High/Medium/Low)"
    }}
  ]
}}

Requirements:
1. Competitor Analysis: Research similar products on Alibaba (wholesale) and Amazon (retail). Provide realistic price ranges.
2. Regulatory Checklist: List SPECIFIC regulations/certifications required for this product in the destination country. Be specific (e.g., "FDA Facility Registration" not just "FDA compliance").
3. Marketing Keywords: Provide 5 high-volume Amazon search keywords relevant to this product.

Return ONLY the JSON object, no explanation."""
        
        response = model.generate_content(prompt)
        
        if not response or not response.text:
            raise ValueError("Empty response from Gemini")
        
        # JSON 추출
        response_text = response.text.strip()
        
        # Markdown 코드 블록 제거
        if "```json" in response_text:
            response_text = re.sub(r'```json\s*', '', response_text)
        if "```" in response_text:
            response_text = re.sub(r'```\s*', '', response_text)
        
        # JSON 파싱
        try:
            deep_data = json.loads(response_text)
        except json.JSONDecodeError:
            # JSON 파싱 실패 시 텍스트에서 추출 시도
            json_match = re.search(r'\{[\s\S]*\}', response_text)
            if json_match:
                deep_data = json.loads(json_match.group())
            else:
                raise ValueError("Could not extract JSON from response")
        
        logger.info(f"Deep analysis generated: {len(deep_data.get('regulatory_checklist', []))} regulations, "
                   f"{len(deep_data.get('marketing_keywords', []))} keywords")
        
        return deep_data
        
    except Exception as e:
        logger.error(f"Deep analysis generation failed: {e}", exc_info=True)
        raise


def _get_fallback_deep_analysis(
    spec: ShipmentSpec,
    retail_price: float,
    unit_ddp: float
) -> Dict[str, Any]:
    """
    Fallback: AI 호출 실패 시 기본값으로 심층 분석 데이터 생성
    
    Args:
        spec: ShipmentSpec 인스턴스
        retail_price: 소매 가격
        unit_ddp: 단위당 DDP 비용
        
    Returns:
        기본 심층 분석 데이터 딕셔너리
    """
    # 경쟁사 분석 (기본 추정)
    estimated_wholesale_low = unit_ddp * 0.8  # 도매가는 DDP의 80%
    estimated_wholesale_high = unit_ddp * 1.2
    estimated_retail_low = retail_price * 0.8 if retail_price > 0 else unit_ddp * 2.5
    estimated_retail_high = retail_price * 1.2 if retail_price > 0 else unit_ddp * 4.0
    
    # 규제 체크리스트 (제품 카테고리 기반)
    regulatory_checklist = []
    if spec.product_category in ['korean_snack', 'korean_ramen', 'korean_confectionery']:
        if 'usa' in spec.destination_country.lower() or 'united states' in spec.destination_country.lower():
            regulatory_checklist = [
                {
                    "name": "FDA Facility Registration",
                    "details": "Food facilities that manufacture, process, pack, or hold food for consumption in the US must register with FDA",
                    "link": "https://www.fda.gov/food/food-facility-registration",
                    "priority": "High",
                    "estimated_cost": 500.0,
                    "estimated_time_days": 30
                },
                {
                    "name": "FDA Food Labeling Requirements",
                    "details": "All food products must comply with FDA labeling requirements including nutrition facts, ingredient list, and allergen information",
                    "link": "https://www.fda.gov/food/food-labeling-nutrition",
                    "priority": "High",
                    "estimated_cost": 200.0,
                    "estimated_time_days": 14
                }
            ]
    elif any(kw in spec.product_name.lower() for kw in ['electronic', 'battery', '전자']):
        if 'usa' in spec.destination_country.lower():
            regulatory_checklist = [
                {
                    "name": "FCC Part 15 Certification",
                    "details": "Required for electronic devices that emit radio frequency energy",
                    "link": "https://www.fcc.gov/general/equipment-authorization",
                    "priority": "High",
                    "estimated_cost": 2000.0,
                    "estimated_time_days": 60
                }
            ]
    
    # 마케팅 키워드 (기본 추정)
    marketing_keywords = []
    product_lower = spec.product_name.lower()
    origin_lower = spec.origin_country.lower()
    
    # 제품 카테고리 기반 키워드
    if 'korean' in product_lower or 'korea' in origin_lower:
        base_keywords = ['korean', 'authentic korean', 'korean food', 'korean snack']
    else:
        base_keywords = [spec.product_category or 'product']
    
    for i, base in enumerate(base_keywords[:5]):
        marketing_keywords.append({
            "keyword": f"{base} {spec.destination_country.lower()}" if i == 0 else base,
            "search_volume": "High" if i < 2 else "Medium",
            "competition": "High" if i < 2 else "Medium"
        })
    
    return {
        "competitor_analysis": {
            "alibaba_price_range": {
                "low_usd": estimated_wholesale_low,
                "high_usd": estimated_wholesale_high
            },
            "amazon_price_range": {
                "low_usd": estimated_retail_low,
                "high_usd": estimated_retail_high
            },
            "market_position": "Competitive" if retail_price > 0 and unit_ddp > 0 and (retail_price / unit_ddp) > 2.0 else "Budget"
        },
        "regulatory_checklist": regulatory_checklist,
        "marketing_keywords": marketing_keywords
    }


def _normalize_quantity(spec: ShipmentSpec) -> int:
    """
    수량 정규화 (유닛 타입 및 패키징 정보 고려)
    
    예:
    - quantity=5000, unit_type="bag", packaging={"units_per_carton": 20}
      → 실제 수량은 5000 bags (정규화 불필요)
    
    - quantity=100, unit_type="carton", packaging={"units_per_carton": 20}
      → 실제 수량은 100 * 20 = 2000 units
    
    Args:
        spec: ShipmentSpec 인스턴스
        
    Returns:
        정규화된 수량 (기본 단위 기준)
    """
    quantity = spec.quantity
    
    # 패키징 정보가 있으면 계산
    if spec.packaging and 'units_per_carton' in spec.packaging:
        units_per_carton = spec.packaging['units_per_carton']
        
        # unit_type이 "carton"이면 실제 unit 수로 변환
        if spec.unit_type in ['carton', 'box', 'ctn']:
            quantity = quantity * units_per_carton
            logger.info(
                f"수량 정규화: {spec.quantity} {spec.unit_type} "
                f"× {units_per_carton} units/{spec.unit_type} = {quantity} units"
            )
    
    return quantity

