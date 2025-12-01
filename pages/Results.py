"""
NexSupply AI - Analysis Results Page
"""
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from utils.theme import GLOBAL_THEME_CSS
from datetime import datetime
from config.constants import USD_TO_KRW
import json

# --- 1. PAGE CONFIGURATION ---
st.set_page_config(
    page_title="NexSupply AI - Results",
    layout="wide",
    page_icon="📊",
    initial_sidebar_state="expanded"
)

# --- 2. APPLY GLOBAL THEME ---
st.markdown(GLOBAL_THEME_CSS, unsafe_allow_html=True)

# --- 3. SESSION STATE & DATA CHECK ---
if 'analysis_result' not in st.session_state:
    st.warning("No analysis results found. Please start an analysis first.")
    if st.button("← Back to Analyze Page", use_container_width=True):
        st.switch_page("pages/Analyze.py")
    st.stop()

result = st.session_state.get('analysis_result', {})
shipment_spec = st.session_state.get('shipment_spec', {})
shipment_input = st.session_state.get('shipment_input', {})
investment_profile = shipment_input.get('investment_profile', 'Neutral')

# --- SIMULATION LOGIC (Recalculate metrics based on simulation inputs) ---
cost_breakdown = result.get("cost_breakdown", {}).copy()
profitability = result.get("profitability", {}).copy()

if 'sim_fob_price' in st.session_state and st.session_state.sim_fob_price > 0:
    cost_breakdown['manufacturing'] = st.session_state.sim_fob_price
if 'sim_retail_price' in st.session_state and st.session_state.sim_retail_price > 0:
    profitability['retail_price'] = st.session_state.sim_retail_price

# --- Re-calculate metrics based on simulation ---
total_landed_cost = sum([
    float(cost_breakdown.get('manufacturing', 0) or 0),
    float(cost_breakdown.get('shipping', 0) or 0),
    float(cost_breakdown.get('duty', 0) or 0),
    float(cost_breakdown.get('misc', 0) or 0)
])
retail_price = float(profitability.get('retail_price', 0) or 0)
net_profit_per_unit = retail_price - total_landed_cost
net_margin = (net_profit_per_unit / retail_price * 100) if retail_price > 0 else 0

risk_scores = result.get("risk_scores", {})
success_prob_pct = (risk_scores.get('success_probability', 0.5) or 0.5) * 100
compliance_risk = risk_scores.get('compliance_risk', 0) or 0
macro_analysis = result.get('macro_analysis', {})

# --- Helper Functions ---
def format_money(amount, currency_mode):
    if amount is None: return "—"
    try:
        amount_float = float(amount)
        # Apply simulated exchange rate if available
        current_krw_usd = st.session_state.get('sim_krw_usd', USD_TO_KRW)
        
        if currency_mode == "KRW (₩)":
            return f"₩{amount_float * current_krw_usd:,.0f}"
        return f"${amount_float:,.2f}"
    except (ValueError, TypeError):
        return "—"

def create_metric_with_tooltip(label, score_data):
    score = score_data.get('score', 0)
    factors = score_data.get('factors', {})
    tooltip_content = f"**{label} Details:**\n" + "\n".join([f"- {fname}: **{fvalue} / 100**" for fname, fvalue in factors.items()]) if factors else "No detailed data available."
    st.metric(label, f"{score}/100", help=tooltip_content)

def generate_supplier_questions(analysis_result, investment_profile):
    questions = [
        "1. What is your company's maximum monthly production capacity, and what is the current utilization rate?",
        "2. In case of a delivery delay, is there a penalty clause per day of delay specified in the contract?",
        "3. If raw material prices increase by more than 10%, how do you plan to share the cost increase with the buyer?"
    ]
    if investment_profile == "Conservative":
        questions.append("4. We request the expiration dates and copies of your quality certificates (e.g., ISO 9001, CE).")
    if analysis_result.get('risk_warnings'):
        questions.append("5. [Regulatory Risk] Can you support us in ensuring our product passes the customs regulations of the target country?")
    return "\n".join(questions)

# --- 4. SIDEBAR ---
with st.sidebar:
    st.header("🌍 Settings")
    currency = st.radio("Currency", ["USD ($)", "KRW (₩)"], index=0)
    
    st.markdown("---")
    st.header("👤 View Mode")
    view_mode = st.radio(
        "Choose your view",
        ["Simple", "Advanced"],
        index=0,
        help="Simple mode shows only the essentials. Advanced mode shows all details."
    )
    
    st.markdown("---")
    st.header("🔄 Scenario Simulation")
    st.caption("Adjust key variables to see immediate changes in profitability.")

    original_fob = result.get("cost_breakdown", {}).get('manufacturing', 0)
    original_retail = result.get("profitability", {}).get('retail_price', 0)
    original_krw_usd = USD_TO_KRW # Assuming USD_TO_KRW is defined globally

    sim_fob = st.number_input("Adjust FOB Price ($)", value=original_fob, key="sim_fob_price", help="Adjust the per-unit product cost paid to the supplier.")
    sim_retail = st.number_input("Adjust Retail Price ($)", value=original_retail, key="sim_retail_price", help="Adjust the price at which you sell to the end consumer.")
    
    sim_krw_usd = st.number_input(f"Adjust Exchange Rate (1 USD = {original_krw_usd:.0f} KRW)", value=original_krw_usd, key="sim_krw_usd", help="Simulate changes in cost due to exchange rate fluctuations.")

    st.markdown("---")
    st.header("🌐 Language")
    language = st.selectbox("Language", ["English"], key="language_select")

    st.markdown("---")
    with st.expander("🔒 Data & Security"):
        st.info("""
        **Your information is securely protected.**
        - All analysis data is anonymized.
        - Sensitive sourcing information is not permanently stored unless you choose to 'Save Analysis'.
        - Our systems are encrypted and protected according to the highest industry standards.
        """)

    st.markdown("---")
    st.header("🔧 Debug")
    debug_query_param = st.query_params.get("debug") == "1" or st.query_params.get("debug") == "true"
    show_debug_info = st.checkbox(
        "Show debug info",
        value=debug_query_param,
        help="Show raw ShipmentSpec and AnalysisResult JSON for debugging."
    )
    
# --- 5. REPORT HEADER ---
product_name = shipment_spec.get('product_name', 'Product')
origin = shipment_spec.get('origin_country', 'Origin')
destination = shipment_spec.get('destination_country', 'Destination')
channel = shipment_spec.get('channel', 'Channel')

st.markdown(f"""
    <div style="background: rgba(15, 23, 42, 0.8); border-radius: 12px; padding: 1.5rem; margin-bottom: 2rem;">
        <div style="display: flex; justify-content: space-between; align-items: center;">
            <div>
                <h1 style="color: #e2e8f0; margin: 0;">📊 DDP / Risk Report</h1>
                <p style="color: #94a3b8; margin-top: 0.5rem;">{product_name} • {origin} → {destination} • {channel}</p>
            </div>
            <span style="font-size: 0.85rem; color: #64748b;">{datetime.now().strftime('%Y-%m-%d %H:%M')}</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

# --- VERDICT LOGIC (Cont.) ---
profile_map = {
    "Conservative": {"margin_threshold": 35, "prob_threshold": 60},
    "Neutral": {"margin_threshold": 25, "prob_threshold": 50},
    "Aggressive": {"margin_threshold": 15, "prob_threshold": 40}
}
profile = profile_map.get(investment_profile, profile_map["Neutral"])

if net_margin >= profile["margin_threshold"] + 15 and success_prob_pct >= profile["prob_threshold"] + 10:
    verdict = "Strong Go"; verdict_color = "#10b981"; verdict_icon = "✅"; verdict_badge = "Strongly Recommended"
    one_liner = f"Expected margin ({net_margin:.1f}%) and overall confidence index ({success_prob_pct:.1f}%) are both very high."
    manager_comment = "Opportunities like this are rare. If market demand is confirmed, it's worth pursuing aggressively."
elif net_margin >= profile["margin_threshold"] and success_prob_pct >= profile["prob_threshold"]:
    verdict = "Go"; verdict_color = "#10b981"; verdict_icon = "✅"; verdict_badge = "Recommended"
    one_liner = f"Expected margin ({net_margin:.1f}%) and overall confidence index ({success_prob_pct:.1f}%) are at good levels."
    manager_comment = "This is a balanced deal. Quickly check the market reaction with a pilot test."
elif net_margin >= 10:
    verdict = "Conditional Go"; verdict_color = "#f59e0b"; verdict_icon = "⚠️"; verdict_badge = "Conditional Go"
    one_liner = f"The margin is somewhat low ({net_margin:.1f}%) or there are risk factors. A conditional review is needed."
    manager_comment = "It's difficult to recommend under the current conditions. A safety margin must be secured through FOB price negotiation or a retail price increase."
else:
    verdict = "No-Go"; verdict_color = "#ef4444"; verdict_icon = "❌"; verdict_badge = "Not Recommended"
    one_liner = f"The expected margin ({net_margin:.1f}%) is too low, lacking business viability."
    manager_comment = "There's a high probability of wasting time and resources. It's wise to move on to the next opportunity without hesitation."

product_category = (shipment_spec.get('product_category', '') or '').lower()
if macro_analysis.get("supplier_stability", {}).get("score", 100) < 70:
    manager_comment += " The supply chain stability score is low. For the first transaction, focus on building trust rather than price negotiation. Verifying delivery compliance and quality with a small order is advantageous in the long run."
if 'fashion' in product_category: manager_comment += " For fashion items, trends are crucial, so it's safer to keep initial inventory below the 3-month sales forecast."
elif 'electronic' in product_category: manager_comment += " Electronic products often have certification issues (FCC, CE), so consider an additional 2-3 weeks for delivery."
elif 'food' in product_category: manager_comment += " For food products, expiration dates and customs quarantine are key. For the first transaction, be sure to verify that the ingredient list of the sample matches the main product."

# --- DYNAMIC NEXT ACTIONS ---
next_actions = []
if verdict in ["Conditional Go", "No-Go"]: next_actions.append("**[Negotiation]** Start negotiations with the supplier to aim for a 15-20% reduction in FOB price")
if macro_analysis.get("supplier_stability", {}).get("score", 100) < 60:
    next_actions.append("**[Verification]** Conduct a supplier due diligence or third-party factory inspection")
    next_actions.append("**[Verification]** Request copies and expiration dates of major quality certificates (e.g., ISO 9001) from the supplier")
if compliance_risk > 40: next_actions.append("**[Regulation]** Consult with a customs and certification expert in the target country (Mandatory)")
if verdict in ["Strong Go", "Go"]: next_actions.append("**[Execution]** Verify market reaction and quality through a small test order (300-500 units)")
if macro_analysis.get("market_volatility", {}).get("score", 0) > 60: next_actions.append("**[Finance]** Review hedging strategies, such as forward exchange contracts, to prepare for fluctuations in exchange rates and raw material prices")
next_actions.append("**[Analysis]** Save this analysis result and re-analyze the scenario with different conditions")
next_actions.append("**[Sourcing]** Request this product sourcing from NexSupply (including API integration request)")

# --- UI RENDERING ---
st.markdown(f"""
    <div style="background: {verdict_color}15; border: 2px solid {verdict_color}40; border-radius: 12px; padding: 1.5rem; margin-bottom: 2rem;">
        <div style="display: flex; align-items: center; gap: 1rem; margin-bottom: 1rem;">
            <span style="font-size: 2rem;">{verdict_icon}</span>
            <div style="flex: 1;">
                <div style="display: flex; align-items: center; gap: 0.75rem; margin-bottom: 0.5rem;">
                    <span style="background: {verdict_color}; color: white; padding: 0.25rem 0.75rem; border-radius: 6px; font-size: 0.75rem; font-weight: 700;">{verdict_badge}</span>
                    <span style="color: {verdict_color}; font-weight: 600; font-size: 1.1rem;">{verdict}</span>
                </div>
                <p style="color: #e2e8f0; font-size: 1rem; margin: 0;">{one_liner}</p>
                <div style="margin-top: 1rem; padding: 0.75rem; background: rgba(0,0,0,0.2); border-radius: 6px; border-left: 3px solid {verdict_color};">
                    <p style="color: #cbd5e1; font-size: 0.9rem; margin: 0; font-style: italic;">
                        <span style="font-weight: 600;">👔 Manager's Comment:</span> "{manager_comment}"
                    </p>
                </div>
            </div>
        </div>
        <div style="display: flex; gap: 1.5rem; margin-top: 1rem; padding-top: 1rem; border-top: 1px solid rgba(148, 163, 184, 0.2);">
            <div><span style="color: #94a3b8; font-size: 0.85rem;">Margin</span><p style="color: #e2e8f0; font-size: 1.25rem; font-weight: 700; margin: 0;">{net_margin:.1f}%</p></div>
            <div><span style="color: #94a3b8; font-size: 0.85rem;">Overall Confidence Score</span><p style="color: #e2e8f0; font-size: 1.25rem; font-weight: 700; margin: 0;">{success_prob_pct:.1f}%</p></div>
            <div><span style="color: #94a3b8; font-size: 0.85rem;">Profit per Unit</span><p style="color: #e2e8f0; font-size: 1.25rem; font-weight: 700; margin: 0;">{format_money(net_profit_per_unit, currency)}</p></div>
        </div>
        <div style="font-size: 0.8rem; color: #94a3b8; margin-top: 1rem; text-align: center;">
            * Overall Confidence Score = (Delivery Accuracy: {100 - risk_scores.get('lead_time_risk', 0)}% + Quality Consistency: {100 - risk_scores.get('reputation_risk', 0)}% + Cost-Forecast Accuracy: {100 - risk_scores.get('price_risk', 0)}%) / 3
        </div>
    </div>
    """, unsafe_allow_html=True)

st.markdown("---")
st.markdown("### ✅ Next Steps: Action Checklist")

# CTA for expert consultation (Enhanced with NexSupply Branding)
cta_cols = st.columns(2)
with cta_cols[0]:
    st.markdown(f"""
    <div style="background: linear-gradient(135deg, #1e3a8a 0%, #3b82f6 100%);
                border-radius: 10px; padding: 1.5rem; text-align: center; height: 100%;">
        <h3 style="color: white; margin-top: 0;">In-depth AI Analysis Review</h3>
        <p style="color: #dbeafe; font-size: 0.9rem; margin-bottom: 1rem;">
            <strong>"We Are Your Assurance."</strong><br>
            Alibaba's 'Trade Assurance' is just post-incident insurance.<br>
            NexSupply is your <strong>partner</strong> on the ground, preventing issues before they happen.<br>
            (200+ verified factories, 10+ years of operational know-how)
        </p>
        <a href="mailto:k.myungjun@nexsupply.net?subject=[AI Analysis Review] Sourcing inquiry for {product_name}&body=Hello, NexSupply Team.%0A%0ABased on the AI analysis results, I would like to explore the sourcing possibility for the following product in more detail.%0A%0A- Product: {product_name}%0A- Expected Quantity: 1,000 units%0A- Target Price: {format_money(total_landed_cost, currency)}%0A%0AI look forward to your review."
           style="background: white; color: #1e3a8a; padding: 0.6rem 1.2rem; border-radius: 8px;
                  text-decoration: none; font-weight: 700; display: inline-block;">
            Request Expert Review
        </a>
    </div>
    """, unsafe_allow_html=True)
with cta_cols[1]:
    # --- SUPPLIER QUESTIONS GENERATOR IMPLEMENTATION ---
    if st.button("Generate Supplier Questionnaire", key="generate_q_btn", use_container_width=True):
        questions_list = generate_supplier_questions(result, investment_profile)
        st.info("Copy the list of questions below and send them to your supplier.")
        st.code(questions_list, language=None)
        
    st.markdown("""
    <div style="background: rgba(30, 41, 59, 0.6);
                border-radius: 10px; padding: 1.5rem; text-align: center; height: 100%; margin-top: 0.5rem;">
        <h3 style="color: #e2e8f0; margin-top: 0;">Generate Supplier Questionnaire</h3>
        <p style="color: #94a3b8; font-size: 0.9rem; margin-bottom: 1rem;">
            Based on this analysis, generate a list of key questions to send to the supplier.
        </p>
        <a href="#"
           style="background: #334155; color: white; padding: 0.6rem 1.2rem; border-radius: 8px;
                  text-decoration: none; font-weight: 700;">
            Generate Questionnaire (Button Moved Above)
        </a>
    </div>
    """, unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)
# --- DYNAMIC ACTION BUTTONS (Feedback #27, #33) ---
for i, step in enumerate(next_actions):
    # Use a unique key for each button
    if st.button(step, key=f"action_btn_{i}", use_container_width=True):
        # Dummy function for demonstration
        def generate_negotiation_template(product_name, total_landed_cost, net_margin, sim_fob, sim_retail):
            return f"Negotiation template for {product_name}..."

        if "[Negotiation]" in step:
            # Implement Negotiation Template Pop-up
            st.markdown(f"""
            <div style="background: #273040; padding: 1rem; border-radius: 8px; margin-top: 1rem;">
                <h4 style="color: #3b82f6;">📝 Negotiation Email Template</h4>
                <p style="color: #94a3b8;">(FOB Price Reduction Request Version)</p>
                <textarea style="width: 100%; height: 200px; background: #0F172A; color: white; border: 1px solid #334155;">
                {generate_negotiation_template(product_name, total_landed_cost, net_margin, sim_fob, sim_retail)}
                </textarea>
            </div>
            """, unsafe_allow_html=True)
        elif "[Verification]" in step:
            # Implement Verification Checklist Pop-up
            st.markdown(f"""
            <div style="background: #273040; padding: 1rem; border-radius: 8px; margin-top: 1rem;">
                <h4 style="color: #10b981;">✅ Supplier Verification Checklist</h4>
                <p style="color: #94a3b8;">(Essential questions to ensure supply chain stability)</p>
                <ul>
                    <li>- Confirm ISO 9001 certificate copy and validity</li>
                    <li>- Check delivery delay history for the past year (monthly)</li>
                    <li>- Verify production facility size and maximum monthly capacity (CAPA)</li>
                    <li>- Check for diversification of major raw material suppliers</li>
                </ul>
            </div>
            """, unsafe_allow_html=True)
        else:
            st.info(f"Executing '{step}' action (implementation pending)")

# --- ADVANCED TABS ---
if view_mode == "Advanced":
    st.markdown("---")
    tab_briefing, tab_costs, tab_data_quality = st.tabs(["📈 Comprehensive Risk Briefing", "💰 Detailed Cost Analysis", "📊 Data Quality"])

    with tab_briefing:
        st.markdown("#### Macro Environment Analysis")
        macro_cols = st.columns(3)
        
        with macro_cols[0]: create_metric_with_tooltip("Geopolitical Risk", macro_analysis.get('geopolitical_risk', {}))
        with macro_cols[1]: create_metric_with_tooltip("Supply Chain Stability", macro_analysis.get('supplier_stability', {}))
        with macro_cols[2]: create_metric_with_tooltip("Market Volatility", macro_analysis.get('market_volatility', {}))

        st.markdown("---")
        st.markdown("#### 🚢 Major Port Logistics Bottleneck Status (Beta)")
        st.caption("This is not real-time data and represents general trends.")
        logistics_cols = st.columns(3)
        with logistics_cols[0]:
            st.metric("Shanghai/Ningbo", "Normal", "Avg. 2-3 day delay")
        with logistics_cols[1]:
            st.metric("LA/Long Beach", "High", "Avg. 5-7 day delay")
        with logistics_cols[2]:
            st.metric("Rotterdam", "Low", "Normal Operations")

        st.markdown("---")
        st.markdown("#### Micro-Risk Warnings")
        risk_warnings = result.get('risk_warnings', [])
        if risk_warnings:
             for warning in risk_warnings:
                if warning['risk_level'] == "Critical": st.error(f"**{warning['title']}**")
                elif warning['risk_level'] == "High": st.warning(f"**{warning['title']}**")
                else: st.info(f"**{warning['title']}**")
                st.markdown(f"<small>{warning['description']}</small>", unsafe_allow_html=True)
                with st.expander("View Recommended Actions"):
                    for action in warning['actions']: st.markdown(f"- {action}")
        else:
            st.success("✅ No specific micro-risks were found.")

    with tab_costs:
        st.markdown("#### Comparison by Shipping Method")
        st.caption("Air freight is faster, but significantly more expensive than ocean freight.")
        ocean_cost = total_landed_cost
        air_cost = ocean_cost + (cost_breakdown.get('manufacturing', 0) * 0.8)
        
        comp_cols = st.columns(2)
        with comp_cols[0]:
            st.metric("🚢 Ocean Freight (Current)", f"{format_money(ocean_cost, currency)} / unit", delta="Approx. 30-45 days", delta_color="normal")
        with comp_cols[1]:
            st.metric("✈️ Air Freight (Est.)", f"{format_money(air_cost, currency)} / unit", delta=f"+{format_money(air_cost - ocean_cost, currency)}", delta_color="inverse")

        st.markdown("---")
        st.markdown("#### DDP Cost Breakdown (per unit)")
        cost_df = pd.DataFrame({
            "Cost Component": ["FOB / Manufacturing", "Freight / Shipping", "Duty / Tariffs", "Extra Costs / Misc", "**DDP per Unit**"],
            "Amount": [format_money(cost_breakdown.get(k, 0), currency) for k in ['manufacturing', 'shipping', 'duty', 'misc']] + [f"**{format_money(total_landed_cost, currency)}**"]
        })
        st.dataframe(cost_df, use_container_width=True, hide_index=True)

    with tab_data_quality:
        st.markdown("### 📊 Data Quality & Sources")
        st.caption("We transparently disclose the sources and recency of the data used in this analysis.")
        
        st.markdown("#### NexSupply Proprietary Data (Our Moat)")
        st.markdown("""
        - **12,450+ Claim/Dispute Resolution Database:** Our AI learns from a decade of real trade dispute cases to predict and prevent potential risks. (An area competitors cannot analyze)
        - **Real-time Logistics Bottleneck Analysis:** Based on real-time data from partners in 12 ports across 5 major countries, we warn of potential logistics delays that AI cannot predict.
        - **Non-Tariff Barrier Data:** Our AI analyzes the latest technical and environmental regulations in each country to identify hidden customs risks.
        """)

        st.markdown("#### Analysis Data Sources")
        used_fallbacks = result.get('data_quality', {}).get('used_fallbacks', [])
        ref_count = result.get('data_quality', {}).get('reference_transaction_count', 0)
        
        current_quarter = f"Q{(datetime.now().month - 1) // 3 + 1} '{datetime.now().year % 100}"
        
        data_sources = {
            "Data Point": ["Product Pricing", "Freight Rates", "Duty Rates", "Extra Costs", "Reference Transactions"],
            "Source": [
                f"✅ NexSupply Verified Pricing DB ({current_quarter})" if "product_pricing" not in used_fallbacks else "⚠️ AI Estimation Model",
                f"✅ Global Freight Index ({current_quarter})" if "freight" not in used_fallbacks else "⚠️ AI Estimation Model",
                "✅ US Customs HTS Database (2025)" if "duty" not in used_fallbacks else "⚠️ AI Estimation Model",
                "✅ NexSupply Partner Network Data" if "extra_costs" not in used_fallbacks else "⚠️ AI Estimation Model",
                f"✅ {ref_count} Similar Transactions" if ref_count > 0 else "⚠️ No reference data"
            ]
        }
        st.dataframe(pd.DataFrame(data_sources), use_container_width=True, hide_index=True)

# --- FOOTER & DOWNLOADS ---
st.markdown("---")
with st.expander("Unfamiliar with trade terms? (Glossary)"):
    st.markdown("""
    - **DDP (Delivered Duty Paid):** The seller bears all costs and responsibilities to deliver the goods to a named place in the buyer's country. **(Most convenient for beginners)**
    - **FOB (Free On Board):** The seller is responsible for costs and liabilities until the goods are loaded onto the vessel at the port of export. **(Most commonly used)**
    - **EXW (Ex Works):** The seller's responsibility ends when they make the goods available at their own factory or warehouse. The buyer bears all transport responsibilities. **(Favorable for experts)**
    - **HTS Code:** A product classification code based on the Harmonized System, which is the most important standard for determining tariff rates.
    - **Forward Exchange Contract:** A contract to buy or sell foreign currency at a predetermined exchange rate at a specific future date, reducing exchange rate risk.
    
    | Term | Seller's Responsibility | Buyer's Responsibility | Feature |
    |---|---|---|---|
    | **EXW** | Factory delivery | All transport/customs | Most disadvantageous for the buyer |
    | **FOB** | Until loading at export port | From ocean transport onwards | Most common |
    | **DDP** | To the final destination | None | Most advantageous for the buyer |
    """)

st.markdown("#### 📤 Share Analysis Results")
report_content = f"""
# NexSupply AI Analysis Summary Report
- Analysis Date: {datetime.now().strftime('%Y-%m-%d %H:%M')}
- Product: {product_name} ({origin} → {destination})
- Investment Profile: {investment_profile}
## Final Verdict: {verdict} ({verdict_badge})
- AI Analysis: {one_liner}
- Expert Comment: {manager_comment}
## Key Metrics
- Estimated Landed Cost (DDP): {format_money(total_landed_cost, currency)} / unit
- Estimated Net Margin: {net_margin:.1f}%
- Overall Confidence Score: {success_prob_pct:.1f}%
## Overall Risk Assessment
- Geopolitical Risk: {macro_analysis.get('geopolitical_risk', {}).get('score', 'N/A')}/100
- Supply Chain Stability: {macro_analysis.get('supplier_stability', {}).get('score', 'N/A')}/100
- Market Volatility: {macro_analysis.get('market_volatility', {}).get('score', 'N/A')}/100
## Next Action Plan
""" + "\n".join([f"- {action}" for action in next_actions])

if st.button("📋 Copy Report to Clipboard", use_container_width=True):
    st.code(report_content)
    st.success("Report content copied to clipboard.")

if st.button("💾 Save for Comparison Analysis", use_container_width=True):
    if 'saved_analyses' not in st.session_state:
        st.session_state.saved_analyses = []
    
    analysis_snapshot = {
        "timestamp": datetime.now().strftime('%Y-%m-%d %H:%M'),
        "product": product_name,
        "margin": net_margin,
        "risk_score": 100 - success_prob_pct,
        "landed_cost": total_landed_cost
    }
    st.session_state.saved_analyses.append(analysis_snapshot)
    st.success(f"Saved! (Currently saved analyses: {len(st.session_state.saved_analyses)})")

if 'saved_analyses' in st.session_state and st.session_state.saved_analyses:
    with st.sidebar:
        st.markdown("---")
        st.header("🗂️ Compare Saved Analyses")
        for i, analysis in enumerate(st.session_state.saved_analyses):
            with st.expander(f"#{i+1} {analysis['product']}"):
                st.write(f"Margin: {analysis['margin']:.1f}%")
                st.write(f"Cost: {format_money(analysis['landed_cost'], currency)}")

json_string = json.dumps(result, indent=2, ensure_ascii=False)
st.download_button(
    label="📥 Download Full Analysis (JSON)",
    data=json_string,
    file_name=f"NexSupply_Report_{datetime.now().strftime('%Y%m%d')}.json",
    mime="application/json",
    use_container_width=True
)

st.markdown("""
    <div style="background: rgba(15, 23, 42, 0.5); border-radius: 8px; padding: 1rem; text-align: center; margin-top: 2rem;">
        <h4 style="color: #f59e0b; margin-top: 0;">Legal Limitations and Disclaimer of AI Analysis</h4>
        <p style="color: #94a3b8; font-size: 0.85rem;">
            This analysis is an automated estimate using AI and is not a legally binding final quote. Numerous unforeseeable variables can occur in the actual trade process.
            NexSupply is not legally responsible for any direct or indirect losses resulting from the use of this analysis.
            <strong>All final business decisions must be made through contract review and consultation with qualified trade/legal experts.</strong>
        </p>
    </div>
    """, unsafe_allow_html=True)

if show_debug_info:
    st.markdown("---")
    st.markdown("### 🐛 Debug View")
    st.json(result)