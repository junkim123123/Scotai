"""
NexSupply Design System (Silicon Valley Dark SaaS)
- Implements a premium, dark-mode-first design system inspired by Linear and Vercel.
- Features:
  - Deep Navy & Glassmorphism UI
  - Electric Blue / Neon Cyan Gradients
  - Inter Typography
  - Custom HTML/CSS Components for Streamlit
"""

import streamlit as st
import textwrap

# --- 1. DESIGN TOKENS & CSS ---

FONT_URL = "https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap"

GLOBAL_STYLES = f"""
<style>
    @import url('{FONT_URL}');

    :root {{
        /* Color Palette */
        --bg-deep: #0F172A;       /* Deep Navy Background */
        --bg-card: rgba(30, 41, 59, 0.7); /* Glass Card Background */
        --bg-card-hover: rgba(51, 65, 85, 0.8);
        
        --text-primary: #F8FAFC;  /* Pure White */
        --text-secondary: #94A3B8; /* Muted Gray */
        --text-accent: #38BDF8;   /* Light Blue Accent */
        
        --border-color: rgba(255, 255, 255, 0.1);
        --border-focus: rgba(59, 130, 246, 0.5);
        
        --gradient-primary: linear-gradient(135deg, #3B82F6 0%, #06B6D4 100%); /* Electric Blue -> Neon Cyan */
        --gradient-hover: linear-gradient(135deg, #2563EB 0%, #0891B2 100%);
        
        --shadow-sm: 0 1px 2px 0 rgba(0, 0, 0, 0.05);
        --shadow-md: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06);
        --shadow-lg: 0 10px 15px -3px rgba(0, 0, 0, 0.1), 0 4px 6px -2px rgba(0, 0, 0, 0.05);
        --shadow-glow: 0 0 20px rgba(59, 130, 246, 0.3);
        
        --radius-sm: 0.375rem;
        --radius-md: 0.5rem;
        --radius-lg: 0.75rem;
        --radius-xl: 1rem;
        --radius-full: 9999px;
        
        /* Animations */
        --transition-fast: 0.2s ease;
        --transition-normal: 0.3s ease;
    }}

    /* Global Reset & Typography */
    * {{
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
        box-sizing: border-box;
    }}
    
    .stApp {{
        background-color: var(--bg-deep);
        color: var(--text-primary);
    }}

    /* Hide Streamlit Default Elements */
    #MainMenu {{visibility: hidden;}}
    footer {{visibility: hidden;}}
    header {{visibility: hidden;}}
    
    /* Hide Sidebar on Landing Page */
    section[data-testid="stSidebar"] {{
        visibility: hidden;
        display: none;
    }}
    
    /* Ensure main content takes full width */
    .main .block-container {{
        max-width: 100% !important;
        padding-left: 2rem !important;
        padding-right: 2rem !important;
    }}

    /* Typography Overrides */
    h1, h2, h3, h4, h5, h6 {{
        color: var(--text-primary);
        font-weight: 700;
        letter-spacing: -0.025em;
    }}
    
    p, span, div {{
        color: var(--text-secondary);
        line-height: 1.6;
    }}

    /* Input Fields (Text, Number) */
    .stTextInput input, .stNumberInput input, .stTextArea textarea, .stSelectbox div[data-baseweb="select"] {{
        background-color: rgba(15, 23, 42, 0.6) !important;
        border: 1px solid var(--border-color) !important;
        border-radius: var(--radius-md) !important;
        color: var(--text-primary) !important;
        transition: all 0.2s ease;
    }}
    
    .stTextInput input:focus, .stNumberInput input:focus, .stTextArea textarea:focus {{
        border-color: #3B82F6 !important;
        box-shadow: 0 0 0 2px var(--border-focus) !important;
        background-color: rgba(15, 23, 42, 0.9) !important;
    }}

    /* Buttons (Pill Shape & Gradient) */
    .stButton > button {{
        background: var(--gradient-primary) !important;
        color: white !important;
        border: none !important;
        border-radius: var(--radius-full) !important;
        padding: 0.6rem 1.5rem !important;
        font-weight: 600 !important;
        letter-spacing: 0.02em !important;
        transition: all var(--transition-fast) !important;
        box-shadow: var(--shadow-md) !important;
    }}
    
    .stButton > button:hover {{
        transform: translateY(-2px) !important;
        box-shadow: var(--shadow-glow) !important;
        background: var(--gradient-hover) !important;
    }}
    
    .stButton > button:active {{
        transform: scale(0.98) !important;
        box-shadow: none !important;
    }}

    /* Secondary Button */
    button[kind="secondary"] {{
        background: transparent !important;
        border: 1px solid var(--border-color) !important;
        color: var(--text-secondary) !important;
    }}
    
    button[kind="secondary"]:hover {{
        border-color: var(--text-primary) !important;
        color: var(--text-primary) !important;
        background: rgba(255, 255, 255, 0.05) !important;
    }}

    /* Custom Scrollbar */
    ::-webkit-scrollbar {{
        width: 8px;
        height: 8px;
    }}
    ::-webkit-scrollbar-track {{
        background: var(--bg-deep);
    }}
    ::-webkit-scrollbar-thumb {{
        background: #334155;
        border-radius: 4px;
    }}
    ::-webkit-scrollbar-thumb:hover {{
        background: #475569;
    }}
    
    /* Expander Styling */
    .streamlit-expanderHeader {{
        background-color: transparent !important;
        color: var(--text-primary) !important;
        border-bottom: 1px solid var(--border-color);
    }}
    
    /* Metric Card Override */
    div[data-testid="stMetric"] {{
        background-color: var(--bg-card);
        border: 1px solid var(--border-color);
        padding: 1rem;
        border-radius: var(--radius-lg);
        backdrop-filter: blur(12px);
    }}
    
    div[data-testid="stMetricLabel"] {{
        color: var(--text-secondary);
        font-size: 0.875rem;
    }}
    
    div[data-testid="stMetricValue"] {{
        color: var(--text-primary);
        font-size: 1.5rem;
        font-weight: 700;
    }}

    /* Toast Notification Styling */
    div[data-testid="stToast"] {{
        background-color: rgba(30, 41, 59, 0.9) !important;
        border: 1px solid var(--border-color) !important;
        border-radius: var(--radius-lg) !important;
        backdrop-filter: blur(12px) !important;
        color: var(--text-primary) !important;
        box-shadow: var(--shadow-lg) !important;
    }}
</style>
"""

# --- 2. GLOBAL THEME APPLICATION ---

def apply_theme():
    """Applies the global design system to the Streamlit app."""
    st.markdown(GLOBAL_STYLES, unsafe_allow_html=True)

# --- 3. CUSTOM UI COMPONENTS ---

def ui_card(title, value, subtext=None, icon=None, color="primary"):
    """
    Renders a glassmorphism card component.
    
    Args:
        title (str): The label of the card.
        value (str): The main value to display.
        subtext (str, optional): Small description below value.
        icon (str, optional): Emoji or icon character.
        color (str): 'primary', 'success', 'warning', 'danger'.
    """
    
    color_map = {
        "primary": "linear-gradient(135deg, #3B82F6, #06B6D4)",
        "success": "#10B981",
        "warning": "#F59E0B",
        "danger": "#EF4444",
        "neutral": "#94A3B8"
    }
    accent_color = color_map.get(color, color_map["primary"])
    
    icon_html = f'<div style="font-size: 1.5rem; margin-bottom: 0.5rem;">{icon}</div>' if icon else ""
    subtext_html = f'<div style="font-size: 0.875rem; color: #94A3B8; margin-top: 0.25rem;">{subtext}</div>' if subtext else ""
    blur_style = "filter: blur(5px); user-select: none;" if "BLURRED" in str(value) else ""
    
    html = textwrap.dedent(f"""
    <div style="
        background: rgba(30, 41, 59, 0.7);
        backdrop-filter: blur(12px);
        -webkit-backdrop-filter: blur(12px);
        border: 1px solid rgba(255, 255, 255, 0.1);
        border-radius: 1rem;
        padding: 1.5rem;
        height: 100%;
        transition: all 0.3s ease;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1);
        cursor: default;
        position: relative;
        overflow: hidden;
        " onmouseover="this.style.transform='translateY(-5px)'; this.style.boxShadow='0 0 20px rgba(59, 130, 246, 0.3)';" onmouseout="this.style.transform='translateY(0)'; this.style.boxShadow='0 4px 6px -1px rgba(0, 0, 0, 0.1)';">
        {icon_html}
        <div style="font-size: 0.875rem; color: #94A3B8; text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 0.5rem;">{title}</div>
        <div style="font-size: 1.75rem; font-weight: 700; color: #F8FAFC; background: {accent_color if 'gradient' in accent_color else 'transparent'}; -webkit-background-clip: {'text' if 'gradient' in accent_color else 'unset'}; -webkit-text-fill-color: {'transparent' if 'gradient' in accent_color else 'initial'}; {blur_style}">
            {value}
        </div>
        {subtext_html}
    </div>
    """)
    st.markdown(html, unsafe_allow_html=True)

def ui_status_badge(status, text=None):
    """
    Renders a pill-shaped status badge.
    
    Args:
        status (str): 'success', 'warning', 'danger', 'info', 'neutral'.
        text (str, optional): Text to display. Defaults to status.title().
    """
    colors = {
        "success": {"bg": "rgba(16, 185, 129, 0.2)", "text": "#34D399", "border": "rgba(16, 185, 129, 0.3)"},
        "warning": {"bg": "rgba(245, 158, 11, 0.2)", "text": "#FBBF24", "border": "rgba(245, 158, 11, 0.3)"},
        "danger": {"bg": "rgba(239, 68, 68, 0.2)", "text": "#F87171", "border": "rgba(239, 68, 68, 0.3)"},
        "info": {"bg": "rgba(59, 130, 246, 0.2)", "text": "#60A5FA", "border": "rgba(59, 130, 246, 0.3)"},
        "neutral": {"bg": "rgba(148, 163, 184, 0.2)", "text": "#CBD5E1", "border": "rgba(148, 163, 184, 0.3)"}
    }
    
    style = colors.get(status, colors["neutral"])
    display_text = text if text else status.title()
    
    html = textwrap.dedent(f"""
        <span style="
            display: inline-flex;
            align-items: center;
            padding: 0.25rem 0.75rem;
            background-color: {style['bg']};
            color: {style['text']};
            border: 1px solid {style['border']};
            border-radius: 9999px;
            font-size: 0.75rem;
            font-weight: 600;
            letter-spacing: 0.025em;
            text-transform: uppercase;
        ">
            <span style="width: 6px; height: 6px; background-color: {style['text']}; border-radius: 50%; margin-right: 6px;"></span>
            {display_text}
        </span>
    """)
    st.markdown(html, unsafe_allow_html=True)

def ui_info_box(text, type="info", icon="💡"):
    """
    Renders a styled info/warning box.
    """
    colors = {
        "info": "rgba(59, 130, 246, 0.1)",
        "warning": "rgba(245, 158, 11, 0.1)",
        "success": "rgba(16, 185, 129, 0.1)",
        "danger": "rgba(239, 68, 68, 0.1)"
    }
    border_colors = {
        "info": "#3B82F6",
        "warning": "#F59E0B",
        "success": "#10B981",
        "danger": "#EF4444"
    }
    
    bg_color = colors.get(type, colors["info"])
    border_color = border_colors.get(type, border_colors["info"])
    
    html = textwrap.dedent(f"""
        <div style="
            background-color: {bg_color};
            border-left: 4px solid {border_color};
            padding: 1rem;
            border-radius: 0.5rem;
            margin-bottom: 1rem;
            display: flex;
            align-items: flex-start;
            gap: 0.75rem;
        ">
            <div style="font-size: 1.25rem;">{icon}</div>
            <div style="color: #E2E8F0; font-size: 0.95rem; line-height: 1.5;">{text}</div>
        </div>
    """)
    st.markdown(html, unsafe_allow_html=True)

def ui_step_indicator(current_step, total_steps=3, labels=None):
    """
    Renders a progress step indicator.
    """
    if labels is None:
        labels = ["Input", "Analysis", "Results"]
    
    # Calculate step states
    step_states = []
    for i in range(1, total_steps + 1):
        is_active = i <= current_step
        is_current = i == current_step
        step_states.append({
            'number': i,
            'is_active': is_active,
            'is_current': is_current,
            'label': labels[i-1] if i-1 < len(labels) else f'Step {i}'
        })
    
    # Build HTML structure properly
    steps_html = ""
    for idx, step in enumerate(step_states):
        color = "#3B82F6" if step['is_active'] else "#334155"
        text_color = "#F8FAFC" if step['is_active'] else "#64748B"
        weight = "700" if step['is_current'] else "500"
        shadow = "0 0 10px rgba(59, 130, 246, 0.5)" if step['is_current'] else "none"
        
        steps_html += f'<div style="display: flex; flex-direction: column; align-items: center; position: relative; z-index: 1; flex: 1;"><div style="width: 2rem; height: 2rem; border-radius: 50%; background-color: {color}; display: flex; align-items: center; justify-content: center; color: white; font-weight: bold; font-size: 0.875rem; margin-bottom: 0.5rem; box-shadow: {shadow};">{step["number"]}</div><div style="color: {text_color}; font-size: 0.75rem; font-weight: {weight}; text-align: center;">{step["label"]}</div></div>'
        
        # Add connector line if not last step
        if idx < len(step_states) - 1:
            line_color = "#3B82F6" if step['is_active'] else "#334155"
            steps_html += f'<div style="flex: 1; height: 2px; background-color: {line_color}; margin-top: -1.25rem; margin-left: -10px; margin-right: -10px; z-index: 0; max-width: 100px;"></div>'

    html = f'<div style="display: flex; align-items: center; justify-content: space-between; margin: 2rem 0; padding: 0 1rem; width: 100%;">{steps_html}</div>'
    st.markdown(html, unsafe_allow_html=True)

# --- 4. PLOTLY THEMING ---

def apply_chart_theme(fig):
    """
    Applies the custom dark theme to a Plotly figure.
    """
    fig.update_layout(
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font=dict(
            family="Inter, sans-serif",
            color="#94A3B8"
        ),
        colorway=['#3B82F6', '#22D3EE', '#10B981', '#F472B6'],
        xaxis=dict(
            gridcolor='rgba(255, 255, 255, 0.05)',
            zerolinecolor='rgba(255, 255, 255, 0.05)',
        ),
        yaxis=dict(
            gridcolor='rgba(255, 255, 255, 0.05)',
            zerolinecolor='rgba(255, 255, 255, 0.05)',
        ),
        margin=dict(l=20, r=20, t=40, b=20),
    )
    return fig