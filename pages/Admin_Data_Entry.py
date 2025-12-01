import streamlit as st
import pandas as pd
from sqlalchemy import text
from utils.design_system import apply_theme
from utils.mock_data import generate_mock_data

st.set_page_config(page_title="NexSupply Admin", layout="wide", page_icon="🔐")
apply_theme()

# 1. 관리자 인증 (비밀번호 체크)
if "is_admin" not in st.session_state:
    st.session_state.is_admin = False

if not st.session_state.is_admin:
    st.title("🔐 Admin Login")
    pw = st.text_input("Password", type="password")
    if st.button("Login"):
        # secrets.toml에 있는 비번과 비교
        if pw == st.secrets["general"]["admin_password"]:
            st.session_state.is_admin = True
            st.rerun()
        else:
            st.error("Wrong password")
    st.stop()

# --- 관리자 로그인 성공 후 화면 ---

st.title("💼 Real-World Data Entry")
st.markdown("AI 예측값과 **실제 거래값(Reality)**의 차이를 기록하는 공간입니다.")

# --- Mock Data Generator (Demo Mode) ---
with st.expander("🧪 Mock Data Generator (Demo Mode)", expanded=False):
    st.warning("⚠️ This will insert fake data into the database. Use only for demos.")
    if st.button("Generate 50 Mock Entries"):
        with st.spinner("Generating synthetic market data..."):
            count = generate_mock_data(50)
            st.success(f"✅ Successfully inserted {count} mock analysis logs.")
            st.rerun()

# DB 연결
conn = st.connection("postgresql", type="sql")

# 2. 최근 분석 요청 목록 가져오기
st.subheader("1️⃣ Recent Analysis Requests")
try:
    # 아직 거래 데이터가 입력되지 않은 최근 요청 10개 조회
    df = conn.query("SELECT * FROM analysis_logs ORDER BY created_at DESC LIMIT 10;", ttl=0)
    
    if df.empty:
        st.info("No analysis logs found yet.")
    else:
        # 데이터프레임 보여주기
        st.dataframe(df)
        
        # 입력할 대상 선택
        selected_id = st.selectbox("Select Request ID to Update", df['id'].tolist())
        
        if selected_id:
            selected_row = df[df['id'] == selected_id].iloc[0]
            st.info(f"Selected: **{selected_row['product_name']}** (AI Est: ${selected_row['ai_estimated_price']})")
            
            # 3. 실제 데이터 입력 폼
            st.divider()
            st.subheader("2️⃣ Input Real Transaction Data")
            
            with st.form("real_data_form"):
                c1, c2 = st.columns(2)
                with c1:
                    real_price = st.number_input("Final Negotiated FOB Price ($)", min_value=0.0, step=0.01)
                    real_shipping = st.number_input("Actual Shipping Cost ($)", min_value=0.0, step=10.0)
                with c2:
                    supplier_rating = st.slider("Supplier Rating", 1, 5, 3)
                    memo = st.text_area("Supplier Note / Issues", placeholder="Ex: Good quality but slow response.")
                
                submitted = st.form_submit_button("💾 Save to Knowledge Base", type="primary")
                
                if submitted:
                    # 실제 데이터 저장 쿼리
                    with conn.session as s:
                        # 1. real_transactions에 저장
                        insert_sql = text("""
                            INSERT INTO real_transactions (log_id, final_fob_price, actual_shipping_cost, supplier_rating, memo)
                            VALUES (:id, :price, :ship, :rate, :memo)
                        """)
                        s.execute(insert_sql, {
                            "id": int(selected_id),
                            "price": real_price,
                            "ship": real_shipping,
                            "rate": supplier_rating,
                            "memo": memo
                        })
                        # 2. 로그 상태 업데이트
                        update_sql = text("UPDATE analysis_logs SET status = 'completed' WHERE id = :id")
                        s.execute(update_sql, {"id": int(selected_id)})
                        s.commit()
                    
                    st.success("✅ Data saved! NexSupply is now smarter.")
                    st.rerun()

except Exception as e:
    st.error(f"Database connection error: {e}")
    st.markdown("Did you run the SQL create table script in Supabase?")