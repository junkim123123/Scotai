"""
NexSupply AI - Analysis Processing Page
This page handles the actual AI analysis and redirects to Results page.
"""
import streamlit as st
import time
from utils.error_handler import handle_error_with_retry_button
from utils.design_system import apply_theme
from config.constants import (
    STATUS_CONNECTING, STATUS_AUTHENTICATING, STATUS_PARSING,
    STATUS_ANALYZING, STATUS_PROCESSING, STATUS_COMPLETE,
    COLOR_BLUE, COLOR_CYAN, COLOR_GREEN
)

# Page configuration
st.set_page_config(
    page_title="NexSupply AI - Analyzing...",
    layout="centered",
    page_icon="⏳",
    initial_sidebar_state="collapsed"
)

# Apply theme
apply_theme()

# Check if we have shipment input
if 'shipment_input' not in st.session_state:
    st.error("No shipment data found. Please go back to the Analyze page.")
    if st.button("← Back to Analyze"):
        st.switch_page("pages/Analyze.py")
    st.stop()

shipment_input = st.session_state.shipment_input
user_input = shipment_input.get('user_input', '')
image_data_list = shipment_input.get('image_data_list', [])

# Show loading state with improved UX
LOADING_ANIMATION_CSS = """
<style>
    @keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.5; } }
    @keyframes spin { 0% { transform: rotate(0deg); } 100% { transform: rotate(360deg); } }
    @keyframes slideIn { from { transform: translateY(20px); opacity: 0; } to { transform: translateY(0); opacity: 1; } }
    @keyframes blink { 50% { opacity: 0; } }
    @keyframes fadeIn { to { opacity: 1; } }
    .loading-container { text-align: center; padding: 4rem 2rem; animation: slideIn 0.5s ease-out; }
    .loading-title { font-size: 2.5rem; font-weight: 700; margin-bottom: 1rem; background: linear-gradient(120deg, #3b82f6 0%, #06b6d4 100%); -webkit-background-clip: text; -webkit-text-fill-color: transparent; animation: pulse 2s ease-in-out infinite; }
    .loading-spinner { display: inline-block; width: 40px; height: 40px; border: 4px solid rgba(59, 130, 246, 0.2); border-top-color: #3b82f6; border-radius: 50%; animation: spin 1s linear infinite; margin: 1rem 0; }
    .status-text { font-size: 1.2rem; color: #64748b; margin-top: 1rem; animation: pulse 1.5s ease-in-out infinite; }
    .terminal-log { font-family: 'Courier New', monospace; background: rgba(15, 23, 42, 0.9); border: 1px solid rgba(59, 130, 246, 0.3); border-radius: 8px; padding: 1.5rem; color: #10B981; box-shadow: 0 0 20px rgba(16, 185, 129, 0.1); margin-bottom: 2rem; min-height: 200px; }
    .cursor { display: inline-block; width: 8px; height: 15px; background: #10B981; animation: blink 1s step-end infinite; vertical-align: middle; margin-left: 4px; }
    .log-entry { margin-bottom: 0.5rem; opacity: 0; animation: fadeIn 0.3s forwards; }
</style>
"""
st.markdown(LOADING_ANIMATION_CSS, unsafe_allow_html=True)

status_container = st.empty()
progress_bar = st.progress(0)

# Run analysis
try:
    # Check if analysis is already running or done
    if st.session_state.get('analysis_status') == 'running':
        # Helper function for status updates with improved UX
        def update_status(message, progress, color=COLOR_BLUE, hint=None):
            # Simulate terminal output
            status_container.markdown(f"""
                <div class="terminal-log">
                    <div class="log-entry">> Initializing NexSupply AI Core... [OK]</div>
                    <div class="log-entry">> Establishing secure connection... [OK]</div>
                    <div class="log-entry">> {message}<span class="cursor"></span></div>
                </div>
            """, unsafe_allow_html=True)
            progress_bar.progress(progress / 100)
        
        start_time = time.time()
        
        # Step 1: Initializing
        update_status(STATUS_CONNECTING, 10, hint="Analyzing your request and comparing it with decades of trade data.")
        
        # Get API key (optimized: check once)
        # Priority: external_api.gemini_api_key → GEMINI_API_KEY → environment variable
        api_key = None
        if hasattr(st, 'secrets'):
            try:
                # Try external_api section first
                if 'external_api' in st.secrets and 'gemini_api_key' in st.secrets['external_api']:
                    api_key = st.secrets['external_api']['gemini_api_key']
                # Fallback to root level
                elif 'GEMINI_API_KEY' in st.secrets:
                    api_key = st.secrets['GEMINI_API_KEY']
            except Exception as e:
                import logging
                logging.warning(f"Could not read API key from secrets: {e}")
        
        if not api_key:
            import os
            from dotenv import load_dotenv
            load_dotenv()
            api_key = os.getenv("GEMINI_API_KEY")
        
        if not api_key:
            raise ValueError("GEMINI_API_KEY not found. Please configure it in Streamlit Secrets or .env file.")
        
        # Step 2: Authenticating
        update_status(STATUS_AUTHENTICATING, 20, hint="Parsing your shipment details")
        
        # Step 3: Parsing input (Phase 1: Use new NLP parser if available)
        update_status(STATUS_PARSING, 35, COLOR_CYAN, hint="Checking global logistics networks and customs regulations to identify unexpected costs.")
        
        # Step 4: AI Analysis (Phase 1: Use new analysis engine if available)
        update_status(STATUS_ANALYZING, 50, COLOR_CYAN, hint="Combining AI analysis with expert know-how to generate the final report.")
        
        # Phase 4: Use new analysis engine (parse_user_input + run_analysis)
        result = None
        try:
            from core.nlp_parser import parse_user_input
            from core.analysis_engine import run_analysis
            from core.models import ShipmentSpec
            
            # Step 3: Parse user input to ShipmentSpec
            update_status(STATUS_PARSING, 40, COLOR_CYAN, hint="Extracting product details")
            
            # Check if we already have a parsed spec, otherwise parse now
            shipment_spec = None
            shipment_spec_dict = st.session_state.get('shipment_spec')
            if shipment_spec_dict and isinstance(shipment_spec_dict, dict):
                try:
                    shipment_spec = ShipmentSpec(**shipment_spec_dict)
                except Exception:
                    # If cached spec is invalid, re-parse
                    image_data = image_data_list[0] if image_data_list else None
                    shipment_spec = parse_user_input(user_input, image_data=image_data, api_key=api_key)
                    st.session_state['shipment_spec'] = shipment_spec.model_dump()
            else:
                # Parse fresh
                image_data = image_data_list[0] if image_data_list else None
                shipment_spec = parse_user_input(user_input, image_data=image_data, api_key=api_key)
                st.session_state['shipment_spec'] = shipment_spec.model_dump()
            
            # Step 4: Run analysis with new engine
            update_status(STATUS_ANALYZING, 60, COLOR_CYAN, hint="Calculating costs and risks")
            result = run_analysis(shipment_spec, api_key=api_key)
            
        except Exception as e:
            if not result:  # Only run fallback if result is not already populated
                import logging
                logging.error(f"New analysis engine failed: {e}", exc_info=True)
                # User-friendly error message (Customer Service feedback)
                error_msg = str(e)
                if "API" in error_msg or "key" in error_msg.lower():
                    user_friendly_msg = "⚠️ API connection issue. Please check your API key settings or try again later."
                elif "parse" in error_msg.lower() or "input" in error_msg.lower():
                    # More specific feedback for parsing errors
                    missing_info = []
                    if "product" not in user_input.lower(): missing_info.append("product name")
                    if "quantity" not in user_input.lower() and not any(char.isdigit() for char in user_input): missing_info.append("quantity")
                    if "price" not in user_input.lower() and "$" not in user_input and "원" not in user_input: missing_info.append("price")
                    if "from" not in user_input.lower(): missing_info.append("origin country")
                    if "to" not in user_input.lower(): missing_info.append("destination country")
                    
                    if missing_info:
                        user_friendly_msg = f"⚠️ **Missing Information:** The AI could not find the following information: {', '.join(missing_info)}. Please try again with more details."
                    else:
                        user_friendly_msg = "⚠️ **Input Not Understood:** Please write a clearer sentence so the AI can analyze it more accurately. (e.g., 5,000 units of XX from Korea to the US...)"
                elif "timeout" in error_msg.lower():
                    user_friendly_msg = "⏱️ Analysis timed out. Please try again in a few moments."
                else:
                    user_friendly_msg = "⚠️ An unknown error occurred. Please check your input or try again shortly."
                
                # Fallback to legacy AI analysis if new engine fails
                update_status("Deep analyzing market data... (Taking extra care)", 55, COLOR_CYAN, hint="This might take a few extra seconds.")
                try:
                    from src.ai import analyze_input
                    result = analyze_input(
                        text=user_input,
                        api_key=api_key,
                        use_pipeline=True
                    )
                except Exception as fallback_error:
                    logging.error(f"Legacy analysis also failed: {fallback_error}")
                    # Show final user-friendly error
                    st.error(f"❌ **Analysis Failed**: {user_friendly_msg}")
                    st.info("💡 **Tips to fix this**:\n- Check your internet connection\n- Verify your input includes: product name, quantity, origin country, destination country, and target price\n- Try refreshing the page")
                    raise fallback_error
        
        elapsed_time = time.time() - start_time
        
        # Step 5: Processing results
        if elapsed_time > 20:
            update_status(STATUS_PROCESSING, 80, COLOR_GREEN, hint="This is a complex case, so it's taking a bit longer. Almost done!")
        else:
            update_status(STATUS_PROCESSING, 80, COLOR_GREEN, hint="Generating the final report. Almost done!")
        
        # Step 6: Complete
        update_status(STATUS_COMPLETE, 100, COLOR_GREEN)
        
        # Reassurance message
        if elapsed_time < 20:
            status_container.markdown("""
                <div style="text-align: center; padding: 1rem; margin-top: 1rem;">
                    <p style="font-size: 0.85rem; color: #64748b;">Typical analyses finish under 15–20 seconds.</p>
                </div>
            """, unsafe_allow_html=True)
        
        # Store result in session state
        st.session_state['analysis_result'] = result
        st.session_state['analysis_status'] = 'done'
        
        # Phase 4: Store shipment_spec if we have it
        if 'shipment_spec' not in st.session_state and 'shipment_spec' in locals():
            st.session_state['shipment_spec'] = shipment_spec.model_dump()
        
        # PostgreSQL: Save analysis log to database
        try:
            from utils.postgres_db import insert_analysis_log, is_postgresql_available
            
            if is_postgresql_available():
                # Extract data from result for logging
                cost_breakdown = result.get("cost_breakdown", {})
                profitability = result.get("profitability", {})
                risk_scores = result.get("risk_scores", {})
                data_quality = result.get("data_quality", {})
                
                # Insert analysis log (only if shipment_spec exists)
                if shipment_spec:
                    log_id = insert_analysis_log(
                        user_input=user_input,
                        user_email=st.session_state.get('user_email'),
                        product_name=shipment_spec.product_name if hasattr(shipment_spec, 'product_name') else None,
                        origin_country=shipment_spec.origin_country if hasattr(shipment_spec, 'origin_country') else None,
                        destination_country=shipment_spec.destination_country if hasattr(shipment_spec, 'destination_country') else None,
                        quantity=shipment_spec.quantity if hasattr(shipment_spec, 'quantity') else None,
                        target_retail_price=float(shipment_spec.target_retail_price) if hasattr(shipment_spec, 'target_retail_price') and shipment_spec.target_retail_price else None,
                        target_retail_currency=getattr(shipment_spec, 'target_retail_currency', 'USD') if hasattr(shipment_spec, 'target_retail_currency') else 'USD',
                        landed_cost_per_unit=float(cost_breakdown.get('total_landed_cost', 0)) if cost_breakdown.get('total_landed_cost') else None,
                        net_margin_percent=float(profitability.get('net_profit_percent', 0)) if profitability.get('net_profit_percent') else None,
                        success_probability=float(risk_scores.get('success_probability', 0)) if risk_scores.get('success_probability') else None,
                        overall_risk_score=int(risk_scores.get('overall_risk_score', 0)) if risk_scores.get('overall_risk_score') else None,
                        price_risk=int(risk_scores.get('price_risk', 0)) if risk_scores.get('price_risk') else 0,
                        lead_time_risk=int(risk_scores.get('lead_time_risk', 0)) if risk_scores.get('lead_time_risk') else 0,
                        compliance_risk=int(risk_scores.get('compliance_risk', 0)) if risk_scores.get('compliance_risk') else 0,
                        reputation_risk=int(risk_scores.get('reputation_risk', 0)) if risk_scores.get('reputation_risk') else 0,
                        verdict=result.get("verdict") or result.get("risk_analysis", {}).get("level", "Unknown"),
                        used_fallbacks=data_quality.get('used_fallbacks', []),
                        reference_transaction_count=data_quality.get('reference_transaction_count', 0),
                        full_result=result,
                        status="success"
                    )
                else:
                    log_id = None
                
                if log_id:
                    logging.info(f"Analysis log saved to PostgreSQL: {log_id}")
        except Exception as db_error:
            # PostgreSQL 로그 저장 실패해도 앱은 계속 진행
            logging.warning(f"Failed to save analysis log to PostgreSQL: {db_error}")
        
        # Small delay before redirect
        time.sleep(0.3)
        
        # Redirect to Results page
        st.switch_page("pages/Results.py")
        
    elif st.session_state.get('analysis_status') == 'done':
        # Already done, redirect immediately
        st.switch_page("pages/Results.py")
    else:
        # Start analysis
        st.session_state['analysis_status'] = 'running'
        st.rerun()
        
except Exception as e:
    import logging
    logger = logging.getLogger(__name__)
    logger.error(f"Analysis failed: {e}", exc_info=True)
    
    progress_bar.progress(100)
    status_container.markdown("""
        <div class="terminal-log">
            <div class="log-entry">> Initializing NexSupply AI Core... [OK]</div>
            <div class="log-entry">> Establishing secure connection... [OK]</div>
            <div class="log-entry">> ❌ Analysis failed</div>
        </div>
    """, unsafe_allow_html=True)
    
    # Show error with retry option
    # Show error with retry option
    try:
        error_info = handle_error_with_retry_button(
        error=e,
            retry_callback=lambda: st.session_state.update({'analysis_status': None}),
            lang="en"
    )
    
        # Display error information
        st.error(f"**{error_info.get('title', 'An error occurred')}**")
        st.warning(error_info.get('message', str(e)))
        
        if error_info.get('suggestion'):
            st.info(f"💡 {error_info['suggestion']}")
        
        # Retry button if applicable
        if error_info.get('can_retry') and error_info.get('retry_callback'):
            col1, col2 = st.columns(2)
            with col1:
                if st.button("🔄 Retry", type="primary"):
                    error_info['retry_callback']()
                    st.rerun()
            with col2:
                if st.button("← Back to Analyze"):
                    st.switch_page("pages/Analyze.py")
        else:
            if st.button("← Back to Analyze"):
                st.switch_page("pages/Analyze.py")
    except Exception as inner_e:
        # Fallback error display
        logger.error(f"Error handling failed: {inner_e}", exc_info=True)
        st.error(f"**An unexpected error occurred**")
        st.warning(f"Error details: {str(e)}")
        st.info("💡 Please refresh the page or try again in a moment.")
        
        if st.button("← Back to Analyze"):
            st.switch_page("pages/Analyze.py")
