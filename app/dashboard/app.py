import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import sys
import os

# --- CẤU HÌNH SYSTEM ---
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.abspath(os.path.join(current_dir, '..', '..'))
sys.path.append(os.path.join(project_root, 'src'))

from ifrs9_engine import IFRS9Calculator

st.set_page_config(page_title="IFRS 9 Risk System Pro", page_icon="🏦", layout="wide")

# --- LOAD ENGINE ---
@st.cache_resource
def get_engine():
    return IFRS9Calculator(model_dir=os.path.join(project_root, 'models'))

try:
    engine = get_engine()
except:
    st.error("❌ System Offline. Kiểm tra lại thư mục models.")
    st.stop()

# --- GIAO DIỆN CHÍNH ---
st.title("🏦 Enterprise Credit Risk System (IFRS 9)")

# TẠO 2 TAB CHỨC NĂNG
tab1, tab2 = st.tabs(["👤 Single Application (Khách lẻ)", "📂 Batch Portfolio (Danh mục)"])

# ==========================================
# TAB 1: KHÁCH HÀNG LẺ
# ==========================================
with tab1:
    col_input, col_result = st.columns([1, 2])
    
    with col_input:
        st.subheader("Hồ sơ vay")
        with st.form("single_form"):
            loan_amnt = st.number_input("Loan Amount ($)", 10000, step=1000)
            grade = st.selectbox("Grade", ['A','B','C','D','E','F','G'])
            home = st.selectbox("Home", ['RENT','MORTGAGE','OWN'])
            inc = st.number_input("Annual Income ($)", 60000)
            
            st.markdown("---")
            st.caption("Thông tin Giám sát (Monitoring)")
            delinq = st.number_input("Delinquency (Lịch sử quá hạn)", 0)
            # [QUAN TRỌNG] Thêm trường này để test Stage 3
            days_past_due = st.number_input("Days Past Due (Hiện tại)", 0, help="Nhập > 90 để test Stage 3")
            
            # Các trường ẩn để mặc định cho nhanh
            term = 36
            int_rate = 12.0
            dti = 20.0
            
            btn_calc = st.form_submit_button("🚀 PHÂN TÍCH NGAY")

    with col_result:
        if btn_calc:
            data = {
                'loan_amnt': loan_amnt, 'grade': grade, 'home_ownership': home,
                'annual_inc': inc, 'delinq_2yrs': delinq, 'days_past_due': days_past_due,
                'term': term, 'int_rate': int_rate, 'dti': dti, 'purpose': 'debt_consolidation'
            }
            res = engine.predict(data)
            
            # CSS CHO 3 STAGE (XANH - VÀNG - ĐỎ)
            st.markdown("""
            <style>
            .card {box-shadow: 0 4px 8px 0 rgba(0,0,0,0.2); padding: 20px; border-radius: 10px; text-align: center; margin-bottom: 20px;}
            .stage1 {background-color: #d1e7dd; color: #0f5132; border: 1px solid #badbcc;} /* Xanh */
            .stage2 {background-color: #fff3cd; color: #664d03; border: 1px solid #ffecb5;} /* Vàng */
            .stage3 {background-color: #f8d7da; color: #842029; border: 1px solid #f5c2c7;} /* Đỏ */
            </style>
            """, unsafe_allow_html=True)
            
            # Logic hiển thị theo Stage
            if res['Stage'] == 1:
                css_class = "stage1"
                status_text = "✅ STAGE 1 - PERFORMING (AN TOÀN)"
            elif res['Stage'] == 2:
                css_class = "stage2"
                status_text = "⚠️ STAGE 2 - UNDER PERFORMING (CẢNH BÁO)"
            else:
                css_class = "stage3"
                status_text = "🚨 STAGE 3 - DEFAULT (VỠ NỢ)"
            
            st.markdown(f"""
            <div class="card {css_class}">
                <h2>{status_text}</h2>
                <h1 style="margin:0;">ECL: ${res['ECL']:,.2f}</h1>
                <p>Dự phòng rủi ro tín dụng cần trích lập</p>
            </div>
            """, unsafe_allow_html=True)
            
            # Metrics chi tiết
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("PD (Vỡ nợ)", f"{res['PD']:.2%}")
            c2.metric("LGD (Mất vốn)", f"{res['LGD']:.2%}")
            c3.metric("EAD (Dư nợ)", f"${res['EAD_Amount']:,.0f}")
            c4.metric("Phân loại", res['Risk_Rating'])

# ==========================================
# TAB 2: XỬ LÝ DANH MỤC
# ==========================================
with tab2:
    st.header("📂 Quản trị Danh mục Đầu tư (Portfolio Management)")
    st.info("💡 Upload file CSV chứa danh sách khách hàng để tính toán ECL hàng loạt.")
    
    # Upload file
    uploaded_file = st.file_uploader("Upload CSV (Mẫu: loan_data.csv)", type=['csv'])
    
    if uploaded_file:
        try:
            # Đọc file (Chỉ lấy 100 dòng đầu để demo cho nhanh)
            df_upload = pd.read_csv(uploaded_file).head(100)
            
            if st.button("⚡ CHẠY BATCH PROCESSING"):
                results = []
                progress_bar = st.progress(0)
                
                # Giả lập chạy từng dòng
                for i, row in df_upload.iterrows():
                    # Map data từ CSV vào format của Engine
                    input_data = {
                        'loan_amnt': row.get('loan_amnt', 10000),
                        'grade': row.get('grade', 'C'),
                        'home_ownership': row.get('home_ownership', 'RENT'),
                        'annual_inc': row.get('annual_inc', 50000),
                        'delinq_2yrs': row.get('delinq_2yrs', 0),
                        'days_past_due': row.get('days_past_due', 0), # [MỚI] Đọc thêm cột này
                        'term': 36, 
                        'int_rate': row.get('int_rate', 15),
                        'dti': row.get('dti', 20),
                        'purpose': row.get('purpose', 'other')
                    }
                    
                    res = engine.predict(input_data)
                    res['Loan_ID'] = row.get('id', i)
                    results.append(res)
                    progress_bar.progress((i + 1) / len(df_upload))
                
                # Tạo DataFrame kết quả
                df_res = pd.DataFrame(results)
                
                # --- DASHBOARD BÁO CÁO ---
                st.success("✅ Đã xử lý xong!")
                
                kpi1, kpi2, kpi3 = st.columns(3)
                total_exposure = df_res['EAD_Amount'].sum()
                total_ecl = df_res['ECL'].sum()
                avg_pd = df_res['PD'].mean()
                
                kpi1.metric("Tổng Dư Nợ (Total Exposure)", f"${total_exposure:,.0f}")
                kpi2.metric("Tổng Dự Phòng (Total ECL)", f"${total_ecl:,.0f}", delta="-Cost")
                kpi3.metric("PD Trung bình Portfolio", f"{avg_pd:.2%}")
                
                # Biểu đồ phân bổ Stage
                c1, c2 = st.columns(2)
                
                with c1:
                    st.subheader("Phân bổ Stage (IFRS 9)")
                    if not df_res.empty:
                        stage_counts = df_res['Stage'].value_counts().reset_index()
                        stage_counts.columns = ['Stage', 'Count']
                        fig_pie = px.pie(stage_counts, values='Count', names='Stage', color='Stage',
                                         color_discrete_map={1:'#d1e7dd', 2:'#fff3cd', 3:'#f8d7da'})
                        st.plotly_chart(fig_pie, use_container_width=True)
                    
                with c2:
                    st.subheader("Top 100 Khách hàng Rủi ro nhất")
                    st.dataframe(df_res.sort_values('ECL', ascending=False)[['Loan_ID', 'PD', 'ECL', 'Stage']].head(100))
                    
        except Exception as e:
            st.error(f"Lỗi đọc file: {e}")