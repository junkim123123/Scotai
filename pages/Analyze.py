"""
NexSupply AI - Analysis Page (v2.0)
- Refactored for a clean, professional UI using the new Global Theme.
- All inline CSS has been removed and replaced with centralized styles.
- Layout is structured with st.container and the 'glass-container' class.
"""
import streamlit as st
import re
from utils.design_system import apply_theme, ui_step_indicator, ui_info_box
from config.locales import DEFAULT_LANG
from dotenv import load_dotenv
import time

load_dotenv()

# --- 1. PAGE CONFIGURATION ---
st.set_page_config(
    page_title="NexSupply AI - Analyze",
    layout="wide",
    page_icon="📦",
    initial_sidebar_state="collapsed"
)

# --- 2. APPLY GLOBAL THEME ---
apply_theme()

# --- 3. EMAIL VERIFICATION ---
if not st.session_state.get('user_email'):
    st.warning("📧 Email required. Please return to the landing page to enter your email.")
    if st.button("← Back to Landing Page"):
        st.switch_page("app.py")
    st.stop()

# --- 3. SESSION STATE INITIALIZATION ---
if 'language' not in st.session_state:
    st.session_state.language = DEFAULT_LANG
if 'user_input' not in st.session_state:
    st.session_state.user_input = ""
if 'shipment_input' in st.session_state:
    # If returning from the results page, restore the previous input
    st.session_state.user_input = st.session_state.shipment_input.get('user_input', '')

# --- 4. PAGE HEADER & INSTRUCTIONS ---
st.title("📦 Feasibility Study & Landed Cost Analysis")
st.markdown(
    "**AI-powered feasibility studies for import costs, margins, and risks.**\n\n*A final, accurate quote requires review by a human expert.*"
)

ui_step_indicator(1, labels=["Input Details", "AI Analysis", "Strategic Results"])

st.markdown("---")

# --- [수정] 예시 데이터 섹션 (그럴듯한 B2B 상품으로 변경) ---
with st.container(border=True):
    st.markdown("### 💡 Need inspiration?")
    st.markdown("Click the button below to load a realistic sourcing scenario.")
    
    # 3가지 다른 시나리오 제공 (있어 보이는 걸로)
    col_ex1, col_ex2, col_ex3 = st.columns(3)
    
    # 시나리오 1: 요가 매트 (스테디셀러)
    with col_ex1:
        if st.button("🧘 Yoga Mats (China→USA)", width='stretch'):
            sample_text = "I want to import 2,000 units of 'Eco-friendly TPE Yoga Mats' from China to USA. FOB price is $4.50 per unit. Target retail price is $32 on Amazon FBA."
            st.session_state.user_input = sample_text
            st.session_state.main_input = sample_text  # 위젯 키를 직접 수정
            st.toast("✅ Example loaded! Scroll down and click 'Get Full Analysis'.", icon="⬇️")
            time.sleep(0.5) # 토스트 메시지 볼 시간 주고 리런
            st.rerun()

    # 시나리오 2: 블루투스 스피커 (전자제품)
    with col_ex2:
        if st.button("🔊 BT Speakers (Korea→USA)", width='stretch'):
            sample_text = "Sourcing 500 units of 'Portable Waterproof Bluetooth Speakers' from South Korea to Los Angeles. Unit cost is $18.50. Planning to sell for $65 via Shopify DTC."
            st.session_state.user_input = sample_text
            st.session_state.main_input = sample_text  # 위젯 키를 직접 수정
            st.toast("✅ Example loaded! Scroll down and click 'Get Full Analysis'.", icon="⬇️")
            time.sleep(0.5)
            st.rerun()

    # 시나리오 3: 유기농 타월 (베트남 소싱)
    with col_ex3:
        if st.button("🧺 Organic Towels (Vietnam→US)", width='stretch'):
            sample_text = "Importing 10,000 pcs of 'Organic Cotton Hand Towels' from Vietnam to New York. FOB: $1.20/pc. Retail: $8.99. Looking for low tariff options."
            st.session_state.user_input = sample_text
            st.session_state.main_input = sample_text  # 위젯 키를 직접 수정
            st.toast("✅ Example loaded! Scroll down and click 'Get Full Analysis'.", icon="⬇️")
            time.sleep(0.5)
            st.rerun()

st.markdown("---")
with st.container(border=True):
    st.markdown("##### 👔 A Tip from the Manager")
    st.markdown("""
    The AI calculates smartly based on the information you provide. But remember the saying: **'Garbage in, garbage out.'**
    - **Detailed Descriptions:** Be specific, like 'Bluetooth Speaker Model X' rather than just 'electronics'.
    - **Accurate Numbers:** Even if they are estimates, the more precise the quantity and price, the more realistic the results.
    
    **This AI analysis is a powerful starting point for your business.** Before making a final decision, always check with our expert team and assess the on-the-ground situation to minimize risks.
    """)

# --- 5. MAIN INPUT & VALIDATION ---
def validate_input(text):
    """Provides real-time, experience-based feedback on the user's input."""
    if not text or len(text.strip()) < 10:
        st.warning("A word from the manager: 'Reports should be more detailed.' (Please enter at least 10 characters)", icon="👔")
        return False

    text_lower = text.lower()
    missing = []
    if not any(kw in text_lower for kw in ['product', 'item', 'unit', 'bag', 'box', 'chip', 'speaker', 'toy']):
        missing.append("You need to specify the **product** to accurately check regulations and tariffs.")
    if not any(kw in text_lower for kw in ['from', 'korea', 'china', 'vietnam']):
        missing.append("The **country of origin** significantly affects logistics costs and risks.")
    if not any(kw in text_lower for kw in ['to', 'usa', 'us', 'europe']):
        missing.append("The **destination country** is required for accurate tariff calculations.")
    if not (re.search(r'\d', text) and any(kw in text_lower for kw in ['$', '¥', '€', 'won', 'dollar', 'price', 'cost'])):
        missing.append("The unit price is missing. **Price** information is key to profitability analysis.")
    if not re.search(r'\d{2,}', text) or not any(kw in text_lower for kw in ['quantity', 'units', 'pieces', 'bags', 'boxes']):
        missing.append("The most important detail, **quantity**, is missing. Total cost cannot be calculated without it.")
        
    if missing:
        ui_info_box(f"**Expert Tip:** {missing[0]}", type="warning", icon="💡")
        return True
    
    ui_info_box("Great! The key information is included, which increases the accuracy of the analysis.", type="success", icon="✅")
    return True

with st.container(border=True):
    st.subheader("📝 Describe Your Shipment")
    user_input = st.text_area(
        label="Shipment Description",
        value=st.session_state.user_input,
        placeholder="e.g., I want to import 5,000 bags of shrimp chips from South Korea. FOB price is $0.30 per unit. I plan to sell them for $4 each on Amazon FBA in the US.",
        height=150,
        label_visibility="collapsed",
        key="main_input"
    )
    st.session_state.user_input = user_input

    # --- [NEW] Image Uploader ---
    uploaded_files = st.file_uploader(
        "📷 Upload Product Image or Quote (Optional)",
        type=['png', 'jpg', 'jpeg'],
        accept_multiple_files=True,
        help="Upload an image of the product or a quotation sheet for more accurate analysis."
    )
    st.session_state.uploaded_images = []
    if uploaded_files:
        for uploaded_file in uploaded_files:
            st.session_state.uploaded_images.append(uploaded_file.getvalue())
        st.success(f"{len(uploaded_files)} image(s) uploaded successfully!")

    is_valid_input = validate_input(user_input)

# --- 6. ADVANCED OPTIONS ---
with st.expander("⚙️ Advanced Options"):
    st.info("These options will further increase the accuracy of the AI analysis. If you're unsure, you can skip them.", icon="💡")
    
    adv_col1, adv_col2 = st.columns(2)
    with adv_col1:
        st.selectbox("Freight Mode", ["Auto-detect", "Ocean", "Air"], key="freight_mode")
        st.text_input("HS/HTS Code", placeholder="e.g., 1905.90", key="hts_code")
        st.selectbox("Incoterm", ["FOB", "CIF", "EXW", "DDP"], key="incoterm")
    with adv_col2:
        st.number_input("Unit Weight in kg", min_value=0.0, step=0.1, value=None, key="unit_weight")
        st.radio(
            "Investment Profile",
            ["Conservative", "Neutral", "Aggressive"],
            index=1,
            key="investment_profile",
            help="The selected profile will adjust the tone of the final verdict and expert comments."
        )

is_loading = st.session_state.get('is_analyzing', False)
user_input_clean = (st.session_state.get('user_input', '') or '').strip()
# Allow image-only analysis
has_image = 'uploaded_images' in st.session_state and st.session_state.uploaded_images
min_chars = 10 if not has_image else 0
button_disabled = len(user_input_clean) < min_chars or is_loading

col1, col2, col3 = st.columns([1, 2, 1])
with col2:
    analyze_button = st.button(
        "🚀 Get Full Analysis",
        key="analyze_btn",
        type="primary",
        width='stretch',
        disabled=button_disabled,
        help="Calculates landed cost, profit margin, and risks based on your input."
    )
    
    if button_disabled and len(user_input_clean) < min_chars:
        st.caption("💡 Please enter more details to activate the analysis.", help="A good description includes the product, quantity, origin, destination, and target price.")


# --- 7. FORM SUBMISSION LOGIC ---
if analyze_button:
    user_input_clean = (st.session_state.get('user_input', '') or '').strip()
    image_data_list = st.session_state.get('uploaded_images', [])
    
    if not user_input_clean and not image_data_list:
        st.error("Please describe your shipment or upload an image to start.")
    else:
        # Store image data in session state to pass to the next page
        st.session_state['image_data_list'] = image_data_list

        try:
            from core.nlp_parser import parse_user_input
            # Pass both text and image for multimodal parsing
            shipment_spec = parse_user_input(user_input_clean, image_data_list[0] if image_data_list else None)
            
            st.session_state["shipment_spec"] = shipment_spec.model_dump()
            
            from config.constants import DEFAULT_RETAIL_PRICE
            hts_code_input = st.session_state.get('hts_code', '') or ''
            st.session_state["shipment_input"] = {
                'user_input': user_input_clean,
                'image_data_list': image_data_list,
                'retail_price': shipment_spec.target_retail_price or DEFAULT_RETAIL_PRICE,
                'include_fba': "fba" in user_input_clean.lower() or (shipment_spec.channel and "fba" in shipment_spec.channel.lower()),
                'hts_code': hts_code_input.strip() if hts_code_input else '',
                'investment_profile': st.session_state.get('investment_profile', 'Neutral')
            }
            
        except Exception as e:
            import logging
            logging.warning(f"Phase 1 parser failed, using legacy format: {e}")
            from config.constants import DEFAULT_RETAIL_PRICE
            hts_code_input = st.session_state.get('hts_code', '') or ''
            st.session_state["shipment_input"] = {
                'user_input': user_input_clean,
                'image_data_list': image_data_list,
                'retail_price': DEFAULT_RETAIL_PRICE,
                'include_fba': "fba" in user_input_clean.lower(),
                'hts_code': hts_code_input.strip() if hts_code_input else '',
            }
        
        st.session_state["analysis_status"] = "running"
        st.switch_page("pages/Analyze_Results.py")

st.markdown("---")
st.markdown("### Sourcing Request")
st.markdown("Want to source this product at a better price? Our team can help.")
if st.button("Request Sourcing", key="sourcing_request_btn"):
    # Replace with your actual email or contact form URL
    st.markdown('<a href="mailto:k.myungjun@nexsupply.net?subject=Sourcing Request" target="_blank">Click here to send a sourcing request</a>', unsafe_allow_html=True)

# --- 8. FOOTER ---
st.markdown("""
    <hr>
    <div style="text-align: center; color: var(--color-text-secondary); font-size: 0.875rem;">
        <p>NexSupply © 2025 | A new era of B2B Sourcing</p>
    </div>
""", unsafe_allow_html=True)