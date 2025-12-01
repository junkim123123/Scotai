"""
NLP Parser Module - Phase 1: GIGO 문제 해결
자연어 입력을 ShipmentSpec으로 변환하는 모듈

이 모듈은:
- Gemini를 사용하여 자연어를 구조화된 데이터로 변환
- 규칙 기반 파서로 LLM 결과 보정
- 단가 검증 로직으로 비현실적인 값 방지
- 유닛 타입 정규화로 혼동 방지
"""

from typing import Optional, Dict, Any
import logging
from core.models import ShipmentSpec
from core.errors import ParsingError, AIServiceError
from src.ai_pipeline import parse_user_input as ai_parse_user_input
from src.parser import normalize_input, parse_volume, parse_country, parse_channel, Channel

logger = logging.getLogger(__name__)


def extract_shipment_spec_from_text(raw_text: str) -> Dict[str, Any]:
    """
    자연어 텍스트에서 shipment 스펙을 추출 (Gemini + 규칙 기반 보정)
    
    Args:
        raw_text: 사용자 입력 텍스트
        
    Returns:
        딕셔너리 형태의 스펙 (ShipmentSpec으로 변환 전)
        
    Raises:
        ParsingError: 파싱 실패 시
    """
    if not raw_text or len(raw_text.strip()) < 10:
        raise ParsingError("입력 텍스트가 너무 짧습니다 (최소 10자 필요)")
    
    try:
        # Step 1: Gemini로 파싱
        llm_parsed = ai_parse_user_input(raw_text=raw_text, api_key=None)
        
        # Step 2: 규칙 기반 보정 (기존 parser.py 활용)
        normalized = normalize_input(raw_text, llm_parsed)
        
        # Step 3: 추가 필드 추출 (단가, 패키징 등)
        origin = _extract_origin_country(raw_text, normalized)
        destination = _extract_destination_country(raw_text, normalized)
        
        # Phase 5: 국가 이름 정규화 (CSV 매칭 개선)
        from core.data_access import normalize_country_name
        origin = normalize_country_name(origin)
        destination = normalize_country_name(destination)
        
        # Phase 5: 제품 카테고리 분류
        product_category = _classify_product_category(raw_text, normalized.get('product_category', ''))
        
        # Phase 5: 통화 파싱 및 변환
        retail_price_data = _extract_retail_price_with_currency(raw_text)
        
        fob_price_data = _extract_fob_price_with_sanity_check(raw_text, normalized.get('detected_volume', 1000), product_category)

        spec_dict = {
            'product_name': normalized.get('product_category', 'Unknown Product'),
            'quantity': normalized.get('detected_volume', 1000),
            'unit_type': _extract_unit_type(raw_text, normalized),
            'origin_country': origin,
            'destination_country': destination,
            'target_retail_price': retail_price_data['price_usd'],  # USD로 변환된 가격
            'target_retail_currency': retail_price_data['currency'],  # 원본 통화
            'product_category': product_category,  # Phase 5: 제품 카테고리
            'channel': normalized.get('sales_channel', 'Amazon FBA'),
            'packaging': _extract_packaging_info(raw_text),
            'fob_price_per_unit': fob_price_data['price_usd'],  # AI가 추정하거나 나중에 계산
            'fob_price_currency': fob_price_data['currency'],
            'is_estimated': True,
            'data_warnings': []
        }
        
        # Step 4: 단가 검증 및 경고
        warnings = fob_price_data.get('warnings', [])
        if spec_dict.get('target_retail_price') and spec_dict.get('fob_price_per_unit'):
            if spec_dict['fob_price_per_unit'] >= spec_dict['target_retail_price']:
                warnings.append(
                    f"Warning: Estimated FOB price (${spec_dict['fob_price_per_unit']:.2f}) is higher than retail price (${spec_dict['target_retail_price']:.2f}). This is likely unprofitable."
                )
                # Do not nullify, just warn. Let the engine decide.
        
        spec_dict['data_warnings'] = warnings
        
        return spec_dict
        
    except AIServiceError as e:
        logger.error(f"AI 파싱 실패: {e}")
        raise ParsingError(f"AI 파싱 실패: {str(e)}") from e
    except Exception as e:
        logger.error(f"파싱 중 예상치 못한 오류: {e}", exc_info=True)
        raise ParsingError(f"파싱 실패: {str(e)}") from e


def _extract_unit_type(raw_text: str, normalized: Dict[str, Any]) -> str:
    """
    유닛 타입 추출 및 정규화
    
    Args:
        raw_text: 원본 텍스트
        normalized: 정규화된 파싱 결과
        
    Returns:
        정규화된 유닛 타입 (bag, box, carton, unit 등)
    """
    text_lower = raw_text.lower()
    
    # 명시적 유닛 타입 키워드 매칭
    unit_keywords = {
        'bag': ['bag', '봉지', 'sack'],
        'box': ['box', '박스', 'case'],
        'carton': ['carton', '카톤', 'ctn'],
        'unit': ['unit', '개', 'piece', 'pcs', 'ea'],
        'pack': ['pack', '팩', 'package'],
        'bottle': ['bottle', '병', 'btl'],
        'can': ['can', '캔'],
    }
    
    for unit_type, keywords in unit_keywords.items():
        for keyword in keywords:
            if keyword in text_lower:
                return unit_type
    
    # 기본값: unit
    return 'unit'


def _extract_origin_country(raw_text: str, normalized: Dict[str, Any]) -> str:
    """
    출발 국가 추출 (Phase 4: 한국 제품 기본값 지원)
    
    Args:
        raw_text: 원본 텍스트
        normalized: 정규화된 파싱 결과
        
    Returns:
        출발 국가 이름
    """
    import re
    
    text_lower = raw_text.lower()
    
    # 1. 명시적 국가 키워드 감지 (한국어 + 영어 지원)
    korean_keywords = ['한국', '대한민국', 'korea', 'south korea', 'kr', 'south korean']
    china_keywords = ['중국', 'china', 'cn', 'chinese']
    us_keywords = ['미국', 'usa', 'united states', 'us', 'america']
    
    # 출발 국가 명시적 키워드 검사
    for keyword in korean_keywords:
        if keyword in text_lower:
            return 'South Korea'
    
    for keyword in china_keywords:
        if keyword in text_lower:
            return 'China'
    
    # 2. "from X to Y" 패턴에서 X 추출 시도
    from_pattern = re.search(r'from\s+([a-z가-힣\s]+?)(?:\s+to|\s+에|$)', text_lower)
    if from_pattern:
        country_candidate = from_pattern.group(1).strip()
        country_map = {
            'china': 'China',
            '중국': 'China',
            'korea': 'South Korea',
            'south korea': 'South Korea',
            '한국': 'South Korea',
            '대한민국': 'South Korea',
            'kr': 'South Korea',
            'india': 'India',
            '인도': 'India',
            'vietnam': 'Vietnam',
            '베트남': 'Vietnam',
        }
        for key, value in country_map.items():
            if key in country_candidate:
                return value
    
    # 3. 한국 제품 키워드 감지 (새우깡, 농심, 초코파이 등)
    korean_product_keywords = [
        '새우깡', '농심', '초코파이', '오리온', '삼양', '불닭', '라면',
        'shrimp', 'nongshim', 'orion', 'samyang', 'buldak', 'ramen',
        'chocopie', 'honey butter', '허니버터', '콘칩', '포카칩'
    ]
    
    product_name = normalized.get('product_category', '').lower()
    for keyword in korean_product_keywords:
        if keyword in text_lower or keyword in product_name:
            logger.info(f"한국 제품 감지: '{keyword}' → origin을 South Korea로 설정")
            return 'South Korea'
    
    # 4. 규칙 기반 파서 활용
    parsed_country = parse_country(raw_text)
    
    # 5. 기본값 결정
    # - 규칙 기반 파서가 USA가 아닌 국가를 반환하면 사용
    # - 그 외에는 한국 제품이면 South Korea, 아니면 China
    if parsed_country and parsed_country != 'USA':
        return parsed_country
    
    # 한국 제품 신호가 있으면 South Korea, 없으면 China
    # (이미 위에서 한국 제품 키워드 체크했으므로 여기서는 China)
    return 'China'


def _extract_destination_country(raw_text: str, normalized: Dict[str, Any]) -> str:
    """
    도착 국가 추출 (Phase 4: 명시적 키워드 지원)
    
    Args:
        raw_text: 원본 텍스트
        normalized: 정규화된 파싱 결과
        
    Returns:
        도착 국가 이름
    """
    import re
    
    text_lower = raw_text.lower()
    
    # 1. "to Y" 패턴에서 Y 추출 시도 (가장 우선순위 높음)
    to_pattern = re.search(r'to\s+([a-z가-힣\s]+?)(?:\s+에|$)', text_lower)
    if to_pattern:
        country_candidate = to_pattern.group(1).strip()
        if country_candidate:
            from core.data_access import normalize_country_name
            return normalize_country_name(country_candidate)

    # 2. 명시적 국가 키워드 감지
    country_keywords = {
        'United States': ['미국', 'usa', 'united states', 'us', 'america', '미국에'],
        'South Korea': ['한국', '대한민국', 'korea', 'south korea', 'kr'],
        'Germany': ['독일', 'germany', 'de'],
        'France': ['프랑스', 'france', 'fr'],
        'Netherlands': ['네덜란드', 'netherlands', 'nl'],
        'Japan': ['일본', 'japan', 'jp'],
        'China': ['중국', 'china', 'cn'],
        'EU': ['eu', 'europe', '유럽']
    }

    for country, keywords in country_keywords.items():
        for keyword in keywords:
            if keyword in text_lower:
                return country

    # 3. 기본값: LLM 파서 결과 또는 USA
    parsed_market = normalized.get('target_market')
    if parsed_market:
        from core.data_access import normalize_country_name
        return normalize_country_name(parsed_market)

    return 'United States'


def _classify_product_category(raw_text: str, product_name: str) -> Optional[str]:
    """
    제품 카테고리 분류 (Phase 5: 저가 식품 보정용)
    
    Args:
        raw_text: 원본 텍스트
        product_name: 제품 이름
        
    Returns:
        제품 카테고리 (korean_snack, korean_ramen, korean_confectionery 등) 또는 None
    """
    text_lower = (raw_text + " " + product_name).lower()
    
    # 한국 라면 카테고리
    ramen_keywords = ['라면', 'ramen', 'noodle', '신라면', '불닭', '불닭볶음면', 'buldak', 'shin ramyun']
    if any(kw in text_lower for kw in ramen_keywords):
        return 'korean_ramen'
    
    # 한국 과자/스낵 카테고리
    snack_keywords = ['새우깡', '과자', '스낵', 'snack', 'chip', 'crisp', '콘칩', '포카칩']
    if any(kw in text_lower for kw in snack_keywords):
        return 'korean_snack'
    
    # 한국 제과류 카테고리
    confectionery_keywords = ['초코파이', 'chocopie', '과자류', 'confectionery', 'cookie', 'biscuit']
    if any(kw in text_lower for kw in confectionery_keywords):
        return 'korean_confectionery'
    
    return None


def _extract_retail_price_with_currency(raw_text: str) -> Dict[str, Any]:
    """
    소매 가격 추출 (Phase 5: 다중 통화 지원)
    
    Args:
        raw_text: 원본 텍스트
        
    Returns:
        딕셔너리: {'price_usd': float, 'currency': str, 'original_price': float}
    """
    import re
    
    # Phase 5: 다중 통화 패턴
    price_patterns = [
        # USD
        (r'\$(\d+(?:\.\d+)?)', 'USD'),
        (r'(\d+(?:\.\d+)?)\s*dollars?', 'USD'),
        (r'(\d+(?:\.\d+)?)\s*달러', 'USD'),
        (r'(\d+(?:\.\d+)?)\s*불', 'USD'),
        # KRW
        (r'(\d+(?:,\d{3})*(?:\.\d+)?)\s*원', 'KRW'),
        (r'(\d+(?:,\d{3})*(?:\.\d+)?)\s*KRW', 'KRW'),
        (r'₩\s*(\d+(?:,\d{3})*(?:\.\d+)?)', 'KRW'),
        # EUR
        (r'(\d+(?:\.\d+)?)\s*유로', 'EUR'),
        (r'(\d+(?:\.\d+)?)\s*EUR', 'EUR'),
        (r'€\s*(\d+(?:\.\d+)?)', 'EUR'),
        (r'(\d+(?:\.\d+)?)\s*euro', 'EUR'),
        # JPY
        (r'(\d+(?:,\d{3})*(?:\.\d+)?)\s*엔', 'JPY'),
        (r'(\d+(?:,\d{3})*(?:\.\d+)?)\s*엔화', 'JPY'),
        (r'(\d+(?:,\d{3})*(?:\.\d+)?)\s*JPY', 'JPY'),
        (r'¥\s*(\d+(?:,\d{3})*(?:\.\d+)?)', 'JPY'),
        (r'(\d+(?:,\d{3})*(?:\.\d+)?)\s*yen', 'JPY'),
        # GBP
        (r'(\d+(?:\.\d+)?)\s*파운드', 'GBP'),
        (r'(\d+(?:\.\d+)?)\s*GBP', 'GBP'),
        (r'£\s*(\d+(?:\.\d+)?)', 'GBP'),
        # Generic patterns (USD 기본값)
        (r'retail\s*price[:\s]*\$?(\d+(?:\.\d+)?)', 'USD'),
        (r'selling\s*at\s*\$?(\d+(?:\.\d+)?)', 'USD'),
    ]
    
    for pattern, currency in price_patterns:
        match = re.search(pattern, raw_text, re.IGNORECASE)
        if match:
            try:
                price_str = match.group(1).replace(',', '')
                original_price = float(price_str)
                if 0.01 <= original_price <= 100000:  # 합리적인 범위 검증
                    # 통화 변환 (USD로)
                    price_usd = _convert_to_usd(original_price, currency)
                    return {
                        'price_usd': price_usd,
                        'currency': currency,
                        'original_price': original_price
                    }
            except (ValueError, IndexError):
                continue
    
    return {'price_usd': None, 'currency': 'USD', 'original_price': None}


def _convert_to_usd(amount: float, currency: str) -> float:
    """
    통화를 USD로 변환 (Phase 5: 간단한 FX 테이블)
    
    Args:
        amount: 금액
        currency: 통화 코드 (USD, KRW, EUR, JPY, GBP)
        
    Returns:
        USD 금액
    """
    # Phase 5: 간단한 FX 테이블 (환경변수로 교체 가능)
    FX_RATES = {
        'USD': 1.0,
        'KRW': 1.0 / 1350.0,  # 1 USD = 1,350 KRW
        'EUR': 1.1,  # 1 EUR ≈ 1.1 USD
        'JPY': 1.0 / 150.0,  # 1 USD ≈ 150 JPY
        'GBP': 1.27,  # 1 GBP ≈ 1.27 USD
    }
    
    rate = FX_RATES.get(currency.upper(), 1.0)
    return amount * rate


def _extract_retail_price(raw_text: str) -> Optional[float]:
    """
    소매 가격 추출 (하위 호환성 유지)
    
    Args:
        raw_text: 원본 텍스트
        
    Returns:
        소매 가격 (USD) 또는 None
    """
    result = _extract_retail_price_with_currency(raw_text)
    return result['price_usd']


def _extract_packaging_info(raw_text: str) -> Optional[Dict[str, Any]]:
    """
    패키징 정보 추출 (예: carton당 몇 개)
    
    Args:
        raw_text: 원본 텍스트
        
    Returns:
        패키징 정보 딕셔너리 또는 None
    """
    import re
    
    text_lower = raw_text.lower()
    packaging = {}
    
    # "X per carton" 또는 "X/box" 패턴
    per_carton_pattern = r'(\d+)\s*(?:per|/)\s*(?:carton|box|ctn)'
    match = re.search(per_carton_pattern, text_lower)
    if match:
        packaging['units_per_carton'] = int(match.group(1))
    
    # "X cartons per pallet" 패턴
    per_pallet_pattern = r'(\d+)\s*(?:cartons?|boxes?)\s*(?:per|/)\s*(?:pallet|plt)'
    match = re.search(per_pallet_pattern, text_lower)
    if match:
        packaging['cartons_per_pallet'] = int(match.group(1))
    
    return packaging if packaging else None

def _extract_fob_price_with_sanity_check(raw_text: str, quantity: int, product_category: Optional[str]) -> Dict[str, Any]:
    """
    Extracts FOB price with a sanity check to differentiate between unit and total price.
    
    개선사항:
    - "total", "total value", "total cost" 등의 키워드를 더 강력하게 감지
    - 수량이 0이 아닐 때 항상 총액을 단가로 변환 시도
    - 여러 가격이 있을 때 가장 합리적인 것을 선택
    """
    import re
    warnings = []
    
    # Define reasonable price range for a single unit
    # This can be refined by product_category
    sane_min, sane_max = (0.1, 5.0) if product_category in ['korean_snack', 'korean_ramen'] else (0.1, 100.0)

    text_lower = raw_text.lower()
    
    # Step 1: 명시적 "per unit" 또는 "per piece" 패턴 (가장 신뢰)
    unit_price_patterns = [
        r'\$(\d+(?:\.\d+)?)\s*(?:per|/)\s*(?:unit|piece|pc|pcs|each|ea)',
        r'(?:per|/)\s*(?:unit|piece|pc|pcs|each|ea)[:\s]*\$(\d+(?:\.\d+)?)',
        r'fob[:\s]*\$(\d+(?:\.\d+)?)\s*(?:per|/)?\s*(?:unit|piece|pc|pcs|each|ea)?',
    ]
    
    unit_price = None
    for pattern in unit_price_patterns:
        match = re.search(pattern, text_lower, re.IGNORECASE)
        if match:
            try:
                unit_price = float(match.group(1).replace(',', ''))
                if sane_min <= unit_price <= sane_max:
                    return {'price_usd': unit_price, 'currency': 'USD', 'warnings': warnings}
            except (ValueError, IndexError):
                continue
    
    # Step 2: 명시적 "total" 키워드가 있는 가격 (총액으로 간주)
    total_price_patterns = [
        r'total[:\s]*(?:value|cost|price|amount|shipment)?[:\s]*\$(\d+(?:,\d{3})*(?:\.\d+)?)',
        r'\$(\d+(?:,\d{3})*(?:\.\d+)?)\s*(?:total|for\s+all|for\s+\d+)',
        r'(?:total|all|entire)[:\s]*\$(\d+(?:,\d{3})*(?:\.\d+)?)',
    ]
    
    total_price = None
    for pattern in total_price_patterns:
        match = re.search(pattern, text_lower, re.IGNORECASE)
        if match:
            try:
                total_price = float(match.group(1).replace(',', ''))
                if quantity > 0:
                    derived_unit_price = total_price / quantity
                    if sane_min <= derived_unit_price <= sane_max:
                        warnings.append(f"Detected total shipment value ${total_price:.2f}, calculated unit price: ${derived_unit_price:.2f}")
                        return {'price_usd': derived_unit_price, 'currency': 'USD', 'warnings': warnings}
            except (ValueError, IndexError):
                continue
    
    # Step 3: 모든 가격 패턴 추출 (여러 가격이 있을 수 있음)
    all_prices = []
    price_pattern = r'\$(\d+(?:,\d{3})*(?:\.\d+)?)'
    for match in re.finditer(price_pattern, raw_text):
        try:
            price = float(match.group(1).replace(',', ''))
            all_prices.append(price)
        except ValueError:
            continue
    
    # Step 4: 여러 가격 중 가장 합리적인 것 선택
    if all_prices:
        # 가격을 크기순으로 정렬
        all_prices.sort()
        
        # 각 가격이 단가인지 총액인지 판단
        for price in all_prices:
            # 단가로 보이는 경우
            if sane_min <= price <= sane_max:
                # 하지만 수량으로 나눴을 때도 합리적이면 총액일 수도 있음
                if quantity > 0:
                    derived_from_total = price / quantity
                    if sane_min <= derived_from_total <= sane_max:
                        # 둘 다 합리적이면, 더 작은 값이 단가일 가능성이 높음
                        if price < derived_from_total:
                            return {'price_usd': price, 'currency': 'USD', 'warnings': warnings}
                        else:
                            warnings.append(f"Detected total value ${price:.2f}, calculated unit price: ${derived_from_total:.2f}")
                            return {'price_usd': derived_from_total, 'currency': 'USD', 'warnings': warnings}
                return {'price_usd': price, 'currency': 'USD', 'warnings': warnings}
            
            # 총액으로 보이는 경우 (단가 범위를 벗어남)
            if quantity > 0:
                derived_unit_price = price / quantity
                if sane_min <= derived_unit_price <= sane_max:
                    warnings.append(f"Assumed ${price:.2f} was total shipment value, calculated unit price: ${derived_unit_price:.2f}")
                    return {'price_usd': derived_unit_price, 'currency': 'USD', 'warnings': warnings}
        
        # 모든 가격이 범위를 벗어나면, 가장 작은 가격을 총액으로 간주
        if quantity > 0 and all_prices:
            smallest_price = all_prices[0]
            derived_unit_price = smallest_price / quantity
            if derived_unit_price > 0:  # 최소한 양수여야 함
                warnings.append(f"Could not determine if ${smallest_price:.2f} is unit or total. Assuming total, calculated unit price: ${derived_unit_price:.2f}")
                return {'price_usd': derived_unit_price, 'currency': 'USD', 'warnings': warnings}
    
    # Step 5: Fallback - 단가가 명시되지 않았고 총액도 감지되지 않음
    return {'price_usd': None, 'currency': 'USD', 'warnings': warnings}


def parse_user_input(raw_text: str, image_data: Optional[bytes] = None, api_key: Optional[str] = None) -> ShipmentSpec:
    """
    자연어 입력을 ShipmentSpec으로 변환 (Phase 1 메인 함수)
    
    이 함수는:
    1. Gemini Vision API를 사용하여 이미지 분석 (이미지가 제공된 경우)
    2. Gemini를 사용하여 자연어 파싱
    3. 규칙 기반 파서로 보정
    4. 단가 검증 및 경고 생성
    5. ShipmentSpec 모델로 반환
    
    Args:
        raw_text: 사용자 입력 텍스트 (예: "새우깡 5000봉지 미국에 4달러씩 팔거야")
        image_data: Optional 이미지 바이트 데이터 (제품 사진 또는 견적서)
        api_key: Optional Gemini API 키
        
    Returns:
        ShipmentSpec 인스턴스
        
    Raises:
        ParsingError: 파싱 실패 시
    """
    try:
        # Step 1: 이미지가 있으면 Vision 분석 수행
        vision_insights = {}
        if image_data:
            try:
                vision_insights = _analyze_image_with_vision(image_data, raw_text, api_key)
                logger.info(f"Vision 분석 완료: {len(vision_insights)} 개 인사이트 추출")
            except Exception as e:
                logger.warning(f"Vision 분석 실패, 텍스트만 사용: {e}")
        
        # Step 2: 텍스트 파싱 (Vision 인사이트를 텍스트에 추가)
        enhanced_text = raw_text
        if vision_insights:
            vision_summary = ", ".join([f"{k}: {v}" for k, v in vision_insights.items() if v])
            enhanced_text = f"{raw_text}\n\n[이미지 분석 결과] {vision_summary}"
        
        spec_dict = extract_shipment_spec_from_text(enhanced_text)
        
        # Step 3: Vision 인사이트를 spec_dict에 병합
        if vision_insights:
            # 재질 정보가 있으면 패키징 정보에 추가
            if vision_insights.get('material'):
                if 'packaging' not in spec_dict:
                    spec_dict['packaging'] = {}
                spec_dict['packaging']['material'] = vision_insights['material']
            
            # 포장 형태 정보 추가
            if vision_insights.get('packaging_type'):
                if 'packaging' not in spec_dict:
                    spec_dict['packaging'] = {}
                spec_dict['packaging']['type'] = vision_insights['packaging_type']
            
            # 부피/무게 추정 정보가 있으면 활용
            if vision_insights.get('estimated_weight_kg'):
                # 이 정보는 나중에 비용 계산에 활용될 수 있음
                spec_dict['_vision_weight_hint'] = vision_insights['estimated_weight_kg']
            
            # 데이터 경고에 Vision 분석 정보 추가
            if 'data_warnings' not in spec_dict:
                spec_dict['data_warnings'] = []
            spec_dict['data_warnings'].append("이미지 분석을 통해 제품 스펙을 추출했습니다.")
        
        # ShipmentSpec 모델로 변환 및 검증
        spec = ShipmentSpec(**spec_dict)
        
        logger.info(f"파싱 성공: {spec.product_name}, {spec.quantity} {spec.unit_type}, "
                   f"{spec.origin_country} → {spec.destination_country}")
        
        return spec
        
    except Exception as e:
        if isinstance(e, ParsingError):
            raise
        logger.error(f"parse_user_input 실패: {e}", exc_info=True)
        raise ParsingError(f"입력 파싱 실패: {str(e)}") from e


def _analyze_image_with_vision(image_data: bytes, context_text: str = "", api_key: Optional[str] = None) -> Dict[str, Any]:
    """
    Gemini Vision API를 사용하여 제품 이미지 또는 견적서를 분석합니다.
    
    Args:
        image_data: 이미지 바이트 데이터
        context_text: 컨텍스트 텍스트 (선택사항)
        api_key: Optional Gemini API 키
        
    Returns:
        추출된 인사이트 딕셔너리 (material, packaging_type, estimated_weight_kg 등)
    """
    try:
        import google.generativeai as genai
        import PIL.Image
        import io
        
        # API 키 설정
        if api_key:
            genai.configure(api_key=api_key)
        else:
            import os
            from dotenv import load_dotenv
            load_dotenv()
            api_key = os.getenv("GEMINI_API_KEY")
            if not api_key:
                raise ValueError("GEMINI_API_KEY not found")
            genai.configure(api_key=api_key)
        
        # 이미지 로드
        image = PIL.Image.open(io.BytesIO(image_data))
        
        # Vision 프롬프트 (멀티모달 분석)
        vision_prompt = """이 이미지를 분석하여 다음 정보를 추출해주세요:

1. **제품 재질 (Material)**: 포장재나 제품 자체의 재질을 식별하세요 (예: 알루미늄 증착 필름, 플라스틱, 종이, 유리 등)

2. **포장 형태 (Packaging Type)**: 포장 방식을 설명하세요 (예: 개별 포장, 박스 포장, 진공 포장, 습기 방지 포장 등)

3. **예상 무게/부피 (Estimated Weight/Volume)**: 이미지를 보고 단위당 예상 무게(kg)를 추정하세요. 정확하지 않아도 괜찮습니다.

4. **제품 카테고리**: 제품이 어떤 카테고리인지 추정하세요 (예: 스낵류, 전자제품, 의류 등)

5. **특수 요구사항**: 포장이나 운송에 필요한 특수 요구사항이 보이면 기록하세요 (예: 습기 방지, 충격 방지, 냉장 운송 등)

JSON 형식으로 반환해주세요:
{
  "material": "재질 설명",
  "packaging_type": "포장 형태",
  "estimated_weight_kg": 숫자 (또는 null),
  "product_category": "카테고리",
  "special_requirements": ["요구사항1", "요구사항2"]
}

만약 견적서나 문서 이미지라면, 가격, 수량, 제품명 등의 정보를 추출해주세요."""
        
        # Gemini 1.5 Pro 모델 사용 (Vision 지원)
        model = genai.GenerativeModel('gemini-1.5-pro')
        
        # 이미지와 텍스트를 함께 전송
        if context_text:
            full_prompt = f"{vision_prompt}\n\n[사용자 입력 컨텍스트]\n{context_text}"
        else:
            full_prompt = vision_prompt
        
        response = model.generate_content([full_prompt, image])
        
        if not response or not response.text:
            logger.warning("Vision API 응답이 비어있습니다")
            return {}
        
        # JSON 추출
        import json
        import re
        
        response_text = response.text.strip()
        
        # JSON 블록 추출
        json_match = re.search(r'\{[\s\S]*\}', response_text)
        if json_match:
            try:
                vision_data = json.loads(json_match.group())
                logger.info(f"Vision 분석 결과: {vision_data}")
                return vision_data
            except json.JSONDecodeError:
                logger.warning(f"JSON 파싱 실패: {response_text[:200]}")
        
        # JSON 파싱 실패 시 텍스트에서 키워드 추출
        insights = {}
        text_lower = response_text.lower()
        
        # 재질 키워드 매칭
        material_keywords = {
            'aluminum': '알루미늄',
            'plastic': '플라스틱',
            'paper': '종이',
            'glass': '유리',
            'film': '필름'
        }
        for keyword, material in material_keywords.items():
            if keyword in text_lower:
                insights['material'] = material
                break
        
        # 포장 형태 키워드 매칭
        if 'vacuum' in text_lower or '진공' in response_text:
            insights['packaging_type'] = '진공 포장'
        elif 'moisture' in text_lower or '습기' in response_text:
            insights['packaging_type'] = '습기 방지 포장'
        elif 'individual' in text_lower or '개별' in response_text:
            insights['packaging_type'] = '개별 포장'
        
        return insights
        
    except Exception as e:
        logger.error(f"Vision 분석 중 오류: {e}", exc_info=True)
        return {}

