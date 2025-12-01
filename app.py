"""
NexSupply AI - Landing Page & Main Entry Point
B2B Sourcing Consultant App with Landing Page
"""

import streamlit as st
import time
import re
import random
from utils.design_system import apply_theme, ui_card, ui_info_box

# --- Page Configuration (Must be the first Streamlit command) ---
st.set_page_config(
    page_title="NexSupply - Global Sourcing Intelligence",
    layout="wide",
    page_icon="📦",
    initial_sidebar_state="collapsed"
)

# --- Apply Global Design System ---
apply_theme()

# --- Session State Initialization ---
if 'user_email' not in st.session_state:
    st.session_state.user_email = None
if 'show_email_form' not in st.session_state:
    st.session_state.show_email_form = False
if 'show_email_page' not in st.session_state:
    st.session_state['show_email_page'] = False
if 'pending_redirect' not in st.session_state:
    st.session_state['pending_redirect'] = None

# --- Fake Notification System ---
def show_fake_notification():
    """Show random notification to create social proof."""
    notifications = [
        "🔔 A buyer in Texas just requested a quote for 'Yoga Mats'",
        "🔔 12 buyers are currently analyzing 'Bluetooth Speakers'",
        "🔔 New factory data added for 'Organic Cotton' category",
        "🔔 A seller in California saved $1,200 on shipping costs",
        "🔔 'Wireless Earbuds' demand is trending up in EU market"
    ]
    st.toast(random.choice(notifications), icon="🔥")

# Show notification occasionally (30% chance on load)
if random.random() < 0.3:
    show_fake_notification()

# --- Email Collection Form ---
def show_email_form():
    """Displays the email collection form."""
    st.title("📧 NexSupply Beta Access")
    
    ui_info_box("Thanks for joining the beta. Enter your email to get started.", type="info", icon="👋")
    
    # Use columns to constrain the width of the form for better aesthetics
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        with st.form("email_form", clear_on_submit=False):
            email = st.text_input("Email Address:", placeholder="your-email@example.com", help="We'll send analysis results and updates here.")
            submitted = st.form_submit_button("Get Started", width='stretch', type="primary")
            
            if submitted:
                email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
                if not email or not re.match(email_pattern, email):
                    st.error("Please enter a valid email address.")
                else:
                    st.session_state.user_email = email
                    st.session_state.show_email_form = False
                    st.session_state['show_email_page'] = False
                    
                    # Check if there's a pending redirect (from landing page)
                    pending_redirect = st.session_state.get('pending_redirect')
                    if pending_redirect == 'analyze':
                        st.session_state['pending_redirect'] = None
                        st.success("✅ Welcome! Redirecting to analysis...")
                        time.sleep(0.5)
                        st.switch_page("pages/Analyze.py")
                    else:
                        st.success("✅ Welcome! The app will now load.")
                        time.sleep(0.5)
                        st.rerun()

        if st.button("← Back to Landing Page", width='stretch'):
            st.session_state.show_email_form = False
            st.rerun()

# ============================================================================
# Landing Page (랜딩 페이지 - 첫 화면)
# ============================================================================

def main():
    """Main landing page function."""
    # Handle query parameters (for Next.js integration)
    _handle_query_params()
    
    
    # Navigation Bar
    nav_col1, nav_col2 = st.columns([3, 1])
    with nav_col1:
        st.markdown("### 📦 NexSupply")
    with nav_col2:
        if st.button("🚀 Start Free", width='stretch', type="primary"):
            _handle_start_action()
    
    st.markdown("<br>", unsafe_allow_html=True)

    # Hero Section
    hero_col1, hero_col2 = st.columns([1.2, 1])
    
    with hero_col1:
        st.markdown("""
        <div style='text-align: left; padding: 2rem 0;'>
            <h1 style='font-size: 3.5rem; margin-bottom: 1rem; color: #F8FAFC; font-weight: 700; line-height: 1.2;'>
                Know your landed cost<br>
                <span style='color: #3B82F6;'>before you wire a dollar.</span>
            </h1>
            <p style='font-size: 1.1rem; color: #94A3B8; margin-bottom: 1rem; line-height: 1.6;'>
                While you're still guessing, your competitors already know their exact margins.
            </p>
            <p style='font-size: 1rem; color: #E2E8F0; margin-bottom: 2rem; line-height: 1.6;'>
                Same product, same factory. Some buyers save $1 per unit on freight and duties. Others lose $3. <span style='color: #10B981;'>The difference? They use NexSupply.</span>
            </p>
            <div style="background: rgba(245, 158, 11, 0.1); border-left: 4px solid #F59E0B; padding: 1rem; border-radius: 4px; margin-bottom: 2rem;">
                <p style="color: #FBBF24; font-size: 0.9rem; margin: 0;">
                    <strong>💡 Stop being the one who overpays.</strong> Upload a product description once. Get factory cost, freight, duties, and risk in 15 seconds. <strong>No Excel. No 3 years of sourcing experience needed.</strong>
                </p>
            </div>
            <p style="color: #ef4444; font-size: 0.8rem; margin-bottom: 0.5rem;">The question isn't whether you need this. <span style="color: #94a3b8;">It's whether you can afford to keep sourcing blind while your competition uses data.</span></p>
        </div>
        """, unsafe_allow_html=True)

        # Input using Streamlit widgets
        col_input, col_btn = st.columns([3, 1])
        with col_input:
            st.text_input(
                "Product",
                placeholder="Type a product you want to import, such as silicone spatula to USA.",
                key="hero_product_input",
                label_visibility="collapsed"
            )
        with col_btn:
            if st.button("🚀 Start", width='stretch', type="primary", key="hero_analyze_btn"):
                _handle_start_action()

    with hero_col2:
        # Live Analysis Card Simulation
        card_html = """
        <div style="background: rgba(15, 23, 42, 0.6); backdrop-filter: blur(12px); border: 1px solid rgba(59, 130, 246, 0.2); border-radius: 16px; padding: 20px; box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.1), 0 10px 10px -5px rgba(0, 0, 0, 0.04); margin-top: 2rem;">
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 15px;">
                <span style="color: #3B82F6; font-size: 0.75rem; font-weight: 700; letter-spacing: 0.05em;">LIVE ANALYSIS</span>
                <span style="background: rgba(16, 185, 129, 0.2); color: #10B981; padding: 2px 8px; border-radius: 999px; font-size: 0.7rem; font-weight: 600;">Verified</span>
            </div>
            <h3 style="color: #F8FAFC; margin: 0 0 5px 0; font-size: 1.5rem;">Silicone Spatula</h3>
            <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin-top: 20px;">
                <div style="background: rgba(30, 41, 59, 0.5); padding: 10px; border-radius: 8px;">
                    <div style="color: #94A3B8; font-size: 0.7rem; text-transform: uppercase;">Unit Cost</div>
                    <div style="color: #F8FAFC; font-size: 1.2rem; font-weight: 700;">$1.20</div>
                    <div style="color: #94A3B8; font-size: 0.65rem;">Inc. Shipping</div>
                </div>
                <div style="background: rgba(16, 185, 129, 0.1); padding: 10px; border-radius: 8px; border: 1px solid rgba(16, 185, 129, 0.2);">
                    <div style="color: #10B981; font-size: 0.7rem; text-transform: uppercase;">Net Margin</div>
                    <div style="color: #10B981; font-size: 1.2rem; font-weight: 700;">45.2%</div>
                    <div style="color: #10B981; font-size: 0.65rem;">High Profit</div>
                </div>
                <div style="background: rgba(30, 41, 59, 0.5); padding: 10px; border-radius: 8px;">
                    <div style="color: #94A3B8; font-size: 0.7rem; text-transform: uppercase;">Lead Time</div>
                    <div style="color: #F8FAFC; font-size: 1.1rem; font-weight: 600;">35 Days</div>
                    <div style="color: #94A3B8; font-size: 0.65rem;">Fast Boat</div>
                </div>
                <div style="background: rgba(30, 41, 59, 0.5); padding: 10px; border-radius: 8px;">
                    <div style="color: #94A3B8; font-size: 0.7rem; text-transform: uppercase;">Risk Score</div>
                    <div style="color: #F8FAFC; font-size: 1.1rem; font-weight: 600;">Low</div>
                    <div style="color: #3B82F6; font-size: 0.65rem;">Safe to Buy</div>
                </div>
            </div>
            <div style="margin-top: 20px;">
                <div style="background: #3B82F6; color: white; text-align: center; padding: 8px; border-radius: 6px; font-size: 0.8rem; font-weight: 600;">View Full Report →</div>
            </div>
        </div>
        """
        st.markdown(card_html, unsafe_allow_html=True)

    st.markdown("<br><br>", unsafe_allow_html=True)

    # Trusted By Section
    st.markdown("""
    <div style="text-align: center; margin-bottom: 3rem;">
        <p style="color: #64748B; font-size: 0.8rem; letter-spacing: 0.1em; text-transform: uppercase; margin-bottom: 1.5rem;">Trusted by modern brands</p>
        <div style="display: flex; justify-content: center; gap: 3rem; opacity: 0.5; filter: grayscale(100%);">
            <span style="font-weight: 700; font-size: 1.2rem; color: #94A3B8;">Amazon</span>
            <span style="font-weight: 700; font-size: 1.2rem; color: #94A3B8;">Shopify</span>
            <span style="font-weight: 700; font-size: 1.2rem; color: #94A3B8;">Stripe</span>
            <span style="font-weight: 700; font-size: 1.2rem; color: #94A3B8;">Flexport</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # Value Proposition
    st.markdown("<h2 style='text-align: center;'>One Platform, Every Sourcing Scenario</h2>", unsafe_allow_html=True)
    st.markdown("<p style='text-align: center; color: #94A3B8;'>Built for e-commerce brands, FBA sellers, and enterprise procurement teams.</p>", unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns(3, gap="medium")
    
    with col1:
        ui_card("For E-commerce Brands", "Problem: Hidden costs eat into margins when importing products.", "Solution: Get true landed cost calculations before you commit to a supplier.", "🛍️", color="primary")
    
    with col2:
        ui_card("For FBA Sellers", "Problem: Amazon fees and import duties can turn profitable products into losses.", "Solution: Calculate net margins including all FBA fees and duties upfront.", "📦", color="warning")
    
    with col3:
        ui_card("For Enterprise Buyers", "Problem: Manual cost analysis slows down procurement decisions.", "Solution: Analyze multiple shipments at once and generate reports for your team.", "🏢", color="neutral")
    
    st.markdown("<br><br>", unsafe_allow_html=True)

    # Core Features
    st.markdown("<h2 style='text-align: center;'>The Brain Behind Your Analysis</h2>", unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)
    
    feature_col1, feature_col2, feature_col3 = st.columns(3, gap="medium")
    
    with feature_col1:
        ui_card("True Landed Cost", "Calculate product cost, freight, duties, and fees in one accurate estimate.", "", "💰", color="neutral")
    
    with feature_col2:
        ui_card("Regulatory Shield", "Identify compliance requirements and certification needs before you ship.", "", "🛡️", color="neutral")
    
    with feature_col3:
        ui_card("Supplier Vetting", "Assess supplier reliability and estimate realistic lead times for your shipment.", "", "🔍", color="neutral")
    
    # CTA Section
    st.markdown("<br><br><br>", unsafe_allow_html=True)
    
    st.markdown("""
    <div style="text-align: center; background: linear-gradient(180deg, rgba(15, 23, 42, 0) 0%, rgba(30, 41, 59, 0.5) 100%); padding: 4rem 2rem; border-radius: 20px; border: 1px solid rgba(255, 255, 255, 0.05);">
        <h2 style='font-size: 2.5rem; margin-bottom: 1rem;'>Ready to Start Sourcing?</h2>
        <p style='color: #94A3B8; margin-bottom: 2rem;'>Analyze your first product for free. No credit card required.</p>
    </div>
    """, unsafe_allow_html=True)
    
    col_cta1, col_cta2, col_cta3 = st.columns([1, 2, 1])
    with col_cta2:
        if st.button("🚀 Start", width='stretch', type="primary", key="footer_cta"):
            _handle_start_action()
    
    # Footer
    st.markdown("<br><br>", unsafe_allow_html=True)
    st.markdown("""
    <div style="text-align: center; padding: 2rem; color: #64748b; border-top: 1px solid #334155; font-size: 0.8rem;">
        <p>Copyright © 2025 NexSupply Inc. All rights reserved.</p>
        <div style="display: flex; justify-content: center; gap: 2rem; margin-top: 1rem;">
            <span>API Docs</span>
            <span>Enterprise Solutions</span>
            <span>Partnership</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

# --- Helper Functions ---
def _handle_query_params():
    """Handle query parameters from external sources (e.g., Next.js)."""
    try:
        if hasattr(st, 'query_params'):
            product_param = st.query_params.get('product')
            redirect_param = st.query_params.get('redirect')
            
            if redirect_param == 'email' and not st.session_state.get('redirected_from_landing'):
                st.session_state['redirected_from_landing'] = True
                if not st.session_state.get('user_email'):
                    st.session_state['show_landing'] = False
                    st.session_state['show_email_page'] = True
                    if product_param:
                        st.session_state.user_input = product_param
                        st.session_state['pending_redirect'] = 'analyze'
                    st.rerun()
                    return
            
            if product_param and redirect_param == 'analyze' and not st.session_state.get('redirected_from_landing'):
                st.session_state['redirected_from_landing'] = True
                st.session_state.user_input = product_param
                if not st.session_state.get('user_email'):
                    st.session_state['show_landing'] = False
                    st.session_state['show_email_page'] = True
                    st.session_state['pending_redirect'] = 'analyze'
                    st.rerun()
                    return
                st.switch_page("pages/Analyze.py")
                return
    except Exception:
        pass  # Query params not available, continue normally

def _handle_start_action():
    """Handle start button click - redirect to email or analyze."""
    if not st.session_state.get('user_email'):
        st.session_state['show_landing'] = False
        st.session_state['show_email_page'] = True
        st.rerun()
    else:
        st.switch_page("pages/Analyze.py")

# --- Main Application Logic ---
if st.session_state.user_email:
    st.switch_page("pages/Analyze.py")
elif st.session_state.show_email_form or st.session_state.get('show_email_page'):
    show_email_form()
else:
    main()