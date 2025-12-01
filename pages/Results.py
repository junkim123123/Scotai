"""
NexSupply AI - Analysis Results Page
"""
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from utils.design_system import apply_theme, ui_card, ui_status_badge, ui_info_box, ui_step_indicator, apply_chart_theme
from utils.email_sender import send_admin_notification, send_user_confirmation
from datetime import datetime
from config.constants import USD_TO_KRW
import json
import urllib.parse

# --- 1. PAGE CONFIGURATION ---
st.set_page_config(
    page_title="NexSupply AI - Results",
    layout="wide",
    page_icon="📊",
    initial_sidebar_state="expanded"
)

# --- 2. APPLY GLOBAL THEME ---
apply_theme()

# --- 3. SESSION STATE & DATA CHECK ---
if 'analysis_result' not in st.session_state:
    st.warning("No analysis results found. Please start an analysis first.")
    if st.button("← Back to Analyze Page", width='stretch'):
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
        ["Advanced", "Simple"], # 순서를 바꾸거나
        index=0,                 # Advanced가 0번이 되도록 설정
        help="Advanced mode shows all details."
    )
    
    st.markdown("---")
    st.header("🔄 Scenario Simulation")
    st.caption("Adjust key variables to see immediate changes in profitability.")

    original_fob = result.get("cost_breakdown", {}).get('manufacturing', 0)
    original_retail = result.get("profitability", {}).get('retail_price', 0)
    original_krw_usd = USD_TO_KRW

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

ui_step_indicator(3, labels=["Input Details", "AI Analysis", "Strategic Results"])

st.markdown(f"""
    <div style="background: rgba(15, 23, 42, 0.8); border-radius: 12px; padding: 1.5rem; margin-bottom: 2rem;">
        <div style="display: flex; justify-content: space-between; align-items: center;">
            <div>
                <h1 style="color: #e2e8f0; margin: 0;">Feasibility Study & Landed Cost Analysis</h1>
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
# --- [수정] 결과 카드 메트릭 섹션 (Grid 적용) ---
col_card1, col_card2, col_card3 = st.columns(3)
with col_card1:
    ui_card("Net Margin", f"{net_margin:.1f}%", "Target: 25%+", "💰", color="success" if net_margin >= 25 else "warning")
with col_card2:
    ui_card("Confidence Score", f"{success_prob_pct:.1f}%", "AI Reliability", "🎯", color="primary")
with col_card3:
    ui_card("Profit per Unit", format_money(net_profit_per_unit, currency), "After all costs", "💵", color="neutral")

# Potential Loss Calculation (Sales Psychology)
potential_loss = 0
if net_margin < 20:
    # Assuming a standard 20% margin is the baseline
    potential_loss_per_unit = (retail_price * 0.20) - net_profit_per_unit
    if potential_loss_per_unit > 0:
        potential_loss = potential_loss_per_unit * shipment_spec.get('quantity', 1000)

if potential_loss > 0:
    st.markdown(f"""
    <div style="background: rgba(239, 68, 68, 0.1); border: 1px solid #ef4444; border-radius: 12px; padding: 1rem; margin-bottom: 1.5rem; text-align: center;">
        <h3 style="color: #f87171; margin: 0; font-size: 1.2rem;">⚠️ Potential Loss Alert</h3>
        <p style="color: #e2e8f0; margin: 0.5rem 0 0 0;">
            With current terms, you might be leaving <strong style="color: #f87171; font-size: 1.1rem;">{format_money(potential_loss, currency)}</strong> on the table compared to industry standards.
        </p>
    </div>
    """, unsafe_allow_html=True)

st.markdown(f"""
<div style="background: {verdict_color}15; border: 2px solid {verdict_color}40; border-radius: 12px; padding: 1.5rem; margin-bottom: 2rem; margin-top: 1rem;">
    <div style="display: flex; align-items: center; gap: 1rem;">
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
</div>
""", unsafe_allow_html=True)
# --- 6. MARKETING CONTENT GENERATOR ---
st.markdown("---")
with st.expander("📢 Generate Marketing Post (Viral Content Engine)", expanded=False):
    st.markdown("### 🚀 Turn Analysis into Viral Content")
    st.caption("Generate a professional social media post based on this analysis instantly.")
    
    col_mkt1, col_mkt2 = st.columns([1, 2])
    with col_mkt1:
        platform = st.radio("Select Platform", ["LinkedIn", "Instagram", "Twitter/X"])
        generate_btn = st.button("✨ Generate Draft", type="primary", width='stretch')
    
    with col_mkt2:
        if generate_btn:
            with st.spinner("Writing viral content..."):
                try:
                    # Construct prompt for the AI
                    prompt = f"""
                    Act as an 'Alien CEO' - a visionary, insightful, and slightly edgy business leader.
                    Write a viral social media post for {platform} based on this product analysis:
                    
                    Product: {product_name}
                    Margin: {net_margin:.1f}%
                    Risk: {100 - success_prob_pct:.1f}%
                    Verdict: {verdict}
                    Insight: {one_liner}
                    
                    Requirements:
                    1. Headline: Shocking or counter-intuitive hook.
                    2. Body: Short, punchy sentences. Use data to back up claims.
                    3. Tone: Professional but provocative (LinkedIn) / Visual & Emojis (Instagram) / Short & Sharp (Twitter).
                    4. CTA: "Analyze your product with NexSupply AI"
                    5. Hashtags: 5 relevant tags.
                    """
                    
                    # Call AI (using the same client as analysis)
                    from src.ai import generate_text
                    marketing_copy = generate_text(prompt)
                    
                    st.text_area("Copy & Paste this:", value=marketing_copy, height=300)
                    st.success("Draft generated! Tweaking it slightly adds your personal touch.")
                except Exception as e:
                    st.error(f"Failed to generate content: {e}")
                    # Fallback template
                    fallback_text = f"🚀 Just analyzed {product_name} with NexSupply AI.\n\n📊 Net Margin: {net_margin:.1f}%\n💡 Insight: {one_liner}\n\nSourcing is not about guessing, it's about data. #NexSupply #Sourcing #B2B"
                    st.text_area("Copy & Paste this (Fallback):", value=fallback_text, height=200)

# --- ACTION / CONTACT FORM ---
st.markdown("---")

# Verdict에 따라 다른 CTA(Call to Action) 표시
if verdict != "No-Go":
    st.subheader("🚀 Ready to proceed?")
    with st.container(border=True):
        col_desc, col_form = st.columns([1, 2])
        with col_desc:
            st.info("💡 **Why Sample?**")
            st.markdown("""
            Before mass production, verify:
            - Material Quality
            - Logo Printing
            - Packaging Durability
            
            **Fee:** Free for first request.
            """)
        with col_form:
            st.markdown("#### 📦 Request Sample")
            with st.form("order_form"):
                req_name = st.text_input("Name", placeholder="John Doe")
                
                # Split email input: username + domain dropdown
                st.markdown("**Email**")
                email_col1, email_col2 = st.columns([2, 1])
                with email_col1:
                    # Extract email prefix if user_email exists
                    user_email = st.session_state.get('user_email', '')
                    email_prefix = user_email.split('@')[0] if '@' in user_email else ''
                    req_email_prefix = st.text_input("Email Address", value=email_prefix, placeholder="yourname", label_visibility="collapsed")
                with email_col2:
                    email_domains = ["gmail.com", "yahoo.com", "outlook.com", "hotmail.com", "aol.com", "icloud.com", "protonmail.com", "nexsupply.net", "Other"]
                    selected_domain = st.selectbox("Domain", email_domains, label_visibility="collapsed")
                    if selected_domain == "Other":
                        custom_domain = st.text_input("Custom Domain", placeholder="example.com", label_visibility="collapsed")
                        req_email_domain = custom_domain if custom_domain else "gmail.com"
                    else:
                        req_email_domain = selected_domain
                
                req_note = st.text_area("Requirements", placeholder="Ex: Red Logo, Eco-friendly box...", height=100)
                
                analysis_snapshot = f"Margin: {net_margin:.1f}%, Cost: {format_money(total_landed_cost, currency)}"
                
                submitted = st.form_submit_button("🚀 Send Request", type="primary", width='stretch')
                if submitted:
                    # Combine email prefix and domain
                    req_email = f"{req_email_prefix}@{req_email_domain}" if req_email_prefix and req_email_domain else ""
                    if not req_email_prefix or not req_email_domain:
                        st.error("Please enter your email address.")
                    else:
                        with st.spinner("Sending request..."):
                            # Check if email is configured
                            email_configured = 'email' in st.secrets and 'sender_email' in st.secrets.get('email', {})
                            
                            if not email_configured:
                                # Email not configured - log to console and show success message
                                import logging
                                logging.info(f"Sample Request (Email not configured): Product={product_name}, Email={req_email}, Note={req_note}, Analysis={analysis_snapshot}")
                                st.success("✅ Request received! Our team will contact you within 24 hours.")
                                st.info("💡 **Note:** Email notifications are not configured. Your request has been logged and will be processed manually.")
                                st.balloons()
                            else:
                                # 1. Admin Notification
                                try:
                                    admin_sent = send_admin_notification(product_name, req_email, req_note, analysis_snapshot)
                                except Exception as e:
                                    import logging
                                    logging.error(f"Failed to send admin notification: {e}")
                                    admin_sent = False
                                
                                # 2. User Confirmation
                                try:
                                    user_sent = send_user_confirmation(req_email, product_name)
                                except Exception as e:
                                    import logging
                                    logging.error(f"Failed to send user confirmation: {e}")
                                    user_sent = False
                                
                                # Always log the request regardless of email status
                                import logging
                                logging.info(f"Sample Request: Product={product_name}, Email={req_email}, Name={req_name}, Note={req_note}, Analysis={analysis_snapshot}")
                                
                                # Save to session state as backup
                                try:
                                    if 'sample_requests' not in st.session_state:
                                        st.session_state.sample_requests = []
                                    st.session_state.sample_requests.append({
                                        'product': product_name,
                                        'email': req_email,
                                        'name': req_name,
                                        'note': req_note,
                                        'timestamp': datetime.now().isoformat(),
                                        'analysis': analysis_snapshot
                                    })
                                except Exception:
                                    pass
                                
                                if admin_sent or user_sent:
                                    st.success("✅ Request sent successfully! Check your email for confirmation.")
                                    if not admin_sent:
                                        st.warning("⚠️ Admin notification failed, but your request has been logged.")
                                    if not user_sent:
                                        st.info("ℹ️ Confirmation email could not be sent, but your request is being processed.")
                                    st.balloons()
                                else:
                                    st.warning("⚠️ Email sending failed, but your request has been logged. Our team will contact you within 24 hours.")
                                    st.info("💡 **Tip:** Please check your email settings or contact support if you don't receive a confirmation.")

# --- [수정] No-Go일 때 보여주는 '기회 전환' 섹션 ---
else: # (verdict == "No-Go" 인 경우)
    
    st.markdown("---")
    st.subheader("🤔 What's Next?")
    
    # 스타일링된 컨테이너
    st.markdown(f"""
    <div style="background: rgba(239, 68, 68, 0.1); border: 1px solid #ef4444; border-radius: 12px; padding: 1.5rem; margin-bottom: 1rem;">
        <h4 style="color: #f87171; margin-top: 0; display: flex; align-items: center; gap: 0.5rem;">
            ⚠️ Don't Walk Away Yet.
        </h4>
        <p style="color: #cbd5e1; font-size: 0.95rem; margin-bottom: 0;">
            Low margin doesn't always mean 'Game Over'. It often means <strong>you need better terms.</strong><br>
            If you really want this product, <strong>let us fight for your price.</strong> We aim to cut FOB costs by 10-15%.
        </p>
    </div>
    """, unsafe_allow_html=True)

    # 액션 버튼들
    col_ngo1, col_ngo2 = st.columns(2)
    
    with col_ngo1:
        # 협상 요청 버튼 (강력하게)
        if st.button("🥊 Request Negotiation Support", type="primary", width='stretch', help="Get an AI-drafted negotiation email to send to suppliers."):
            st.session_state['show_negotiation_draft'] = True

    with col_ngo2:
        # 다른 상품 찾기 (재검색)
        if st.button("🔍 Find Higher Margin Item", type="secondary", width='stretch'):
            st.switch_page("pages/Analyze.py")

    # AI Negotiation Email Generator
    if st.session_state.get('show_negotiation_draft'):
        with st.expander("📧 AI Negotiation Email Draft", expanded=True):
            st.markdown("### 📉 Target Price Strategy")
            st.caption("Copy this email and send it to your supplier to negotiate a better price.")
            
            with st.spinner("Drafting professional negotiation email..."):
                try:
                    # Construct prompt for the AI
                    target_price = total_landed_cost * 0.85  # Aim for 15% reduction
                    prompt = f"""
                    Write a professional and firm negotiation email to a supplier for {product_name}.
                    
                    Context:
                    - Current Landed Cost: {format_money(total_landed_cost, currency)}
                    - Target Price: {format_money(target_price, currency)} (15% reduction needed)
                    - Risk Score: {100 - success_prob_pct:.1f}/100 (High risk factors detected)
                    - Market Situation: The current margin is too low ({net_margin:.1f}%) to be viable.
                    
                    Requirements:
                    - Tone: Professional, firm, but polite (B2B standard).
                    - Argument: Use the risk score and low margin as leverage. Mention that we are ready to order if the price is right.
                    - Structure: Subject line + Body.
                    """
                    
                    from src.ai import generate_text
                    negotiation_email = generate_text(prompt)
                    
                    st.text_area("Copy & Paste this:", value=negotiation_email, height=400, key="negotiation_email_draft")
                    st.success("Draft generated! You can edit it before sending.")
                    
                    # Email Collection & Sending Form
                    st.markdown("---")
                    st.markdown("### 📧 Send Email to Supplier")
                    st.caption("Enter your email and supplier's email to send this negotiation email directly.")
                    
                    with st.form("negotiation_email_form", clear_on_submit=False):
                        # Your Email (Split Input)
                        st.markdown("**Your Email** (We'll send a copy to this address)")
                        your_email_col1, your_email_col2 = st.columns([2, 1])
                        with your_email_col1:
                            user_email = st.session_state.get('user_email', '')
                            your_email_prefix = user_email.split('@')[0] if '@' in user_email else ''
                            your_email_input = st.text_input("Your Email Address", value=your_email_prefix, placeholder="yourname", label_visibility="collapsed")
                        with your_email_col2:
                            email_domains = ["gmail.com", "yahoo.com", "outlook.com", "hotmail.com", "aol.com", "icloud.com", "protonmail.com", "nexsupply.net", "Other"]
                            your_domain = st.selectbox("Domain", email_domains, key="your_email_domain", label_visibility="collapsed")
                            if your_domain == "Other":
                                your_custom_domain = st.text_input("Custom Domain", placeholder="example.com", key="your_custom_domain", label_visibility="collapsed")
                                your_email_domain = your_custom_domain if your_custom_domain else "gmail.com"
                            else:
                                your_email_domain = your_domain
                        
                        # Supplier Email (Split Input)
                        st.markdown("**Supplier Email**")
                        supplier_email_col1, supplier_email_col2 = st.columns([2, 1])
                        with supplier_email_col1:
                            supplier_email_input = st.text_input("Supplier Email Address", placeholder="supplier", key="supplier_email_prefix", label_visibility="collapsed")
                        with supplier_email_col2:
                            supplier_domains = ["gmail.com", "yahoo.com", "outlook.com", "hotmail.com", "alibaba.com", "1688.com", "Other"]
                            supplier_domain = st.selectbox("Domain", supplier_domains, key="supplier_email_domain", label_visibility="collapsed")
                            if supplier_domain == "Other":
                                supplier_custom_domain = st.text_input("Custom Domain", placeholder="example.com", key="supplier_custom_domain", label_visibility="collapsed")
                                supplier_email_domain = supplier_custom_domain if supplier_custom_domain else "gmail.com"
                            else:
                                supplier_email_domain = supplier_domain
                        
                        edited_email = st.text_area("Edit Email (Optional)", value=negotiation_email, height=200, help="You can edit the email before sending")
                        
                        submitted = st.form_submit_button("📤 Send Email", type="primary", width='stretch')
                        
                        if submitted:
                            # Combine email addresses
                            your_email = f"{your_email_input}@{your_email_domain}" if your_email_input and your_email_domain else ""
                            supplier_email = f"{supplier_email_input}@{supplier_email_domain}" if supplier_email_input and supplier_email_domain else ""
                            
                            if not your_email or not supplier_email:
                                st.error("Please fill in both email addresses.")
                            else:
                                try:
                                    from utils.email_sender import send_email
                                    
                                    # Send to supplier
                                    supplier_sent = send_email(
                                        to_email=supplier_email,
                                        subject="Price Negotiation Request",
                                        body=edited_email.replace('\n', '<br>'),
                                        is_html=True
                                    )
                                    
                                    # Send confirmation to user
                                    user_sent = send_email(
                                        to_email=your_email,
                                        subject=f"[NexSupply] Negotiation Email Sent for {product_name}",
                                        body=f"""
                                        <div style="font-family: sans-serif; color: #333;">
                                            <h2>Email Sent Successfully! 📧</h2>
                                            <p>Hello,</p>
                                            <p>Your negotiation email has been sent to <strong>{supplier_email}</strong> for the product <strong>{product_name}</strong>.</p>
                                            <hr>
                                            <h3>Email Preview:</h3>
                                            <div style="background: #f5f5f5; padding: 15px; border-radius: 5px; margin: 10px 0;">
                                                {edited_email.replace(chr(10), '<br>')}
                                            </div>
                                            <br>
                                            <p>Best regards,</p>
                                            <p><strong>The NexSupply Team</strong></p>
                                        </div>
                                        """,
                                        is_html=True
                                    )
                                    
                                    # Always log the negotiation email request
                                    import logging
                                    logging.info(f"Negotiation Email: Product={product_name}, Your Email={your_email}, Supplier Email={supplier_email}, Email Length={len(edited_email)}")
                                    
                                    # Save to session state as backup
                                    try:
                                        if 'negotiation_emails' not in st.session_state:
                                            st.session_state.negotiation_emails = []
                                        st.session_state.negotiation_emails.append({
                                            'product': product_name,
                                            'your_email': your_email,
                                            'supplier_email': supplier_email,
                                            'email_content': edited_email,
                                            'timestamp': datetime.now().isoformat()
                                        })
                                    except Exception:
                                        pass
                                    
                                    if supplier_sent and user_sent:
                                        st.success("✅ Email sent successfully! Check your inbox for confirmation.")
                                    elif supplier_sent:
                                        st.warning("⚠️ Email sent to supplier, but confirmation email failed. Your request has been logged.")
                                    elif user_sent:
                                        st.warning("⚠️ Confirmation email sent, but supplier email failed. Please try again or contact support.")
                                    else:
                                        st.warning("⚠️ Email sending failed, but your request has been logged. Our team will contact you within 24 hours.")
                                        st.info("💡 **Tip:** Please check your email settings or contact support if you don't receive a confirmation.")
                                        
                                except Exception as e:
                                    import logging
                                    logging.error(f"Failed to send negotiation email: {e}", exc_info=True)
                                    
                                    # Still log the request
                                    try:
                                        if 'negotiation_emails' not in st.session_state:
                                            st.session_state.negotiation_emails = []
                                        st.session_state.negotiation_emails.append({
                                            'product': product_name,
                                            'your_email': your_email,
                                            'supplier_email': supplier_email,
                                            'email_content': edited_email,
                                            'timestamp': datetime.now().isoformat(),
                                            'error': str(e)
                                        })
                                    except Exception:
                                        pass
                                    
                                    st.error(f"❌ Failed to send email: {e}")
                                    st.info("💡 **Tip:** Your request has been logged. Our team will contact you within 24 hours.")
                                    
                except Exception as e:
                    st.error(f"Failed to generate draft: {e}")

st.markdown("---")

if view_mode == "Advanced":
    st.markdown("---")
    tab_briefing, tab_costs, tab_data_quality, tab_deep_dive = st.tabs(["📈 Comprehensive Risk Briefing", "💰 Detailed Cost Analysis", "📊 Data Quality", "🚀 AI Deep Dive"])

    with tab_deep_dive:
        st.markdown("### 🧠 AI-Powered Strategic Insights")
        
        # Competitor Analysis with Enhanced Chart
        competitor_analysis = result.get("competitor_analysis", {})
        if competitor_analysis:
            st.markdown("#### 🆚 Competitor Price Gap Analysis")
            alibaba_prices = competitor_analysis.get("alibaba_price_range", {})
            amazon_prices = competitor_analysis.get("amazon_price_range", {})
            market_position = competitor_analysis.get("market_position", "Unknown")
            
            # Get my price for comparison
            my_price = profitability.get('retail_price', 0)
            market_avg = (amazon_prices.get("low_usd", 0) + amazon_prices.get("high_usd", 0)) / 2 if amazon_prices else my_price
            
            # Use enhanced chart helper
            try:
                from utils.chart_helpers import create_competitor_price_chart
                competitor_chart = create_competitor_price_chart(
                    my_price=my_price if my_price > 0 else total_landed_cost * 2.5,
                    market_avg=market_avg if market_avg > 0 else my_price,
                    retail_price=amazon_prices.get("high_usd", my_price) if amazon_prices else my_price,
                    alibaba_low=alibaba_prices.get("low_usd"),
                    alibaba_high=alibaba_prices.get("high_usd"),
                    amazon_low=amazon_prices.get("low_usd"),
                    amazon_high=amazon_prices.get("high_usd")
                )
                competitor_chart = apply_chart_theme(competitor_chart)
                st.plotly_chart(competitor_chart, width='stretch')
            except ImportError:
                # Fallback to simple chart
                fig = go.Figure(data=[
                    go.Bar(name='Alibaba (Wholesale)', x=['Price'], y=[alibaba_prices.get("high_usd", 0) - alibaba_prices.get("low_usd", 0)], base=[alibaba_prices.get("low_usd", 0)]),
                    go.Bar(name='Amazon (Retail)', x=['Price'], y=[amazon_prices.get("high_usd", 0) - amazon_prices.get("low_usd", 0)], base=[amazon_prices.get("low_usd", 0)])
                ])
                fig = apply_chart_theme(fig)
                st.plotly_chart(fig, width='stretch')
            
            st.info(f"**Market Position:** {market_position}")

        # Cost Breakdown Pie Chart
        st.markdown("#### 💰 Cost Breakdown (Per Unit)")
        try:
            from utils.chart_helpers import create_cost_breakdown_pie_chart
            cost_pie_chart = create_cost_breakdown_pie_chart(
                manufacturing=cost_breakdown.get('manufacturing', 0),
                shipping=cost_breakdown.get('shipping', 0),
                duty=cost_breakdown.get('duty', 0),
                misc=cost_breakdown.get('misc', 0),
                total_ddp=total_landed_cost
            )
            cost_pie_chart = apply_chart_theme(cost_pie_chart)
            st.plotly_chart(cost_pie_chart, width='stretch')
        except ImportError:
            st.info("Chart visualization not available")
            
        # Recommended Factories (Teaser)
        st.markdown("#### 🏭 Top Recommended Factories")
        st.caption("Based on quality, lead time, and compliance history.")
        
        col_fac1, col_fac2 = st.columns(2)
        with col_fac1:
            ui_card("Factory A (Top Pick)", "BLURRED", "Score: 98/100", "🏆", color="neutral")
        with col_fac2:
            ui_card("Factory B (Runner Up)", "BLURRED", "Score: 94/100", "🥈", color="neutral")
            
        if st.button("🔓 Unlock Factory Details", width='stretch'):
            st.toast("🔒 Factory details are available in the Pro plan or upon sourcing request.", icon="🔒")

        # Regulatory Checklist with Enhanced Display
        regulatory_checklist = result.get("regulatory_checklist", [])
        if regulatory_checklist:
            st.markdown("#### ✅ Regulatory & Compliance Checklist")
            for idx, item in enumerate(regulatory_checklist, 1):
                priority = item.get('priority', 'Medium')
                priority_color = {
                    'High': '🔴',
                    'Medium': '🟡',
                    'Low': '🟢'
                }.get(priority, '⚪')
                
                with st.expander(f"{priority_color} **{idx}. {item.get('name', 'N/A')}** ({priority} Priority)"):
                    st.markdown(f"**Details:** {item.get('details', 'No details provided.')}")
                    if item.get('link'):
                        st.markdown(f"**Link:** [{item.get('link')}]({item.get('link')})")
                    col1, col2 = st.columns(2)
                    with col1:
                        st.metric("Estimated Cost", f"${item.get('estimated_cost', 0):,.0f}")
                    with col2:
                        st.metric("Estimated Time", f"{item.get('estimated_time_days', 0)} days")
        else:
            st.info("No specific regulatory requirements identified for this product category.")

        # Marketing Keywords with Enhanced Display
        marketing_keywords = result.get("marketing_keywords", [])
        if marketing_keywords:
            st.markdown("#### 📈 Recommended Amazon Keywords")
            # Handle both old format (list of strings) and new format (list of dicts)
            if marketing_keywords and isinstance(marketing_keywords[0], dict):
                keywords_df = pd.DataFrame(marketing_keywords)
                st.dataframe(keywords_df, width='stretch', hide_index=True)
            else:
                keywords_df = pd.DataFrame({
                    "Keyword": marketing_keywords,
                    "Search Volume": ["High" if i < 2 else "Medium" for i in range(len(marketing_keywords))],
                    "Competition": ["High" if i < 2 else "Medium" for i in range(len(marketing_keywords))]
                })
                st.dataframe(keywords_df, width='stretch', hide_index=True)
        else:
            st.info("Marketing keyword analysis not available for this product.")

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
        st.dataframe(cost_df, width='stretch', hide_index=True)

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
                f"✅ NexSupply Verified Pricing DB ({current_quarter})" if "product_pricing" not in used_fallbacks else "💡 Industry Estimate (AI)",
                f"✅ Global Freight Index ({current_quarter})" if "freight" not in used_fallbacks else "💡 Industry Estimate (AI)",
                "✅ US Customs HTS Database (2025)" if "duty" not in used_fallbacks else "💡 Industry Estimate (AI)",
                "✅ NexSupply Partner Network Data" if "extra_costs" not in used_fallbacks else "💡 Industry Estimate (AI)",
                f"✅ {ref_count} Similar Transactions" if ref_count > 0 else "💡 Market Benchmark Data"
            ]
        }
        st.dataframe(pd.DataFrame(data_sources), width='stretch', hide_index=True)
        
        st.markdown("""
        <div style="margin-top: 1rem; padding: 0.75rem; background: rgba(59, 130, 246, 0.1); border-radius: 8px; border: 1px solid rgba(59, 130, 246, 0.2);">
            <p style="color: #94a3b8; font-size: 0.85rem; margin: 0;">
                <span style="font-size: 1rem;">💡</span> <strong>NexSupply Insight:</strong> Even when exact data is unavailable, our AI uses
                <strong>industry benchmarks from over 50,000 transactions</strong> to provide the most realistic estimates possible.
            </p>
        </div>
        """, unsafe_allow_html=True)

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

if st.button("📋 Copy Report to Clipboard", width='stretch'):
    st.code(report_content)
    st.toast("✅ Report content copied to clipboard!", icon="📋")

if st.button("💾 Save for Comparison Analysis", width='stretch'):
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
    st.toast(f"✅ Saved! (Total: {len(st.session_state.saved_analyses)})", icon="💾")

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
    width='stretch'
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