import pandas as pd
import numpy as np
import joblib
import os

# --- CẤU HÌNH ĐƯỜNG DẪN TỰ ĐỘNG (FIX LỖI PATH) ---
# Lấy đường dẫn tuyệt đối của file ifrs9_engine.py đang chạy
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
# Từ src/, lùi ra 1 cấp (..) để về root, sau đó vào thư mục models
DEFAULT_MODEL_DIR = os.path.join(CURRENT_DIR, '..', 'models')

class IFRS9Calculator:
    def __init__(self, model_dir=None):
        """
        Khởi tạo bộ máy tính toán.
        Nếu không truyền model_dir, sẽ tự động lấy đường dẫn mặc định.
        """
        if model_dir is None:
            self.model_dir = DEFAULT_MODEL_DIR
        else:
            self.model_dir = model_dir

        print(f"⚙️ Đang khởi động IFRS 9 Engine...")
        print(f"📂 Đang tìm model tại: {os.path.abspath(self.model_dir)}")
        
        try:
            # 1. Load PD Model & Artifacts
            self.pd_model = joblib.load(os.path.join(self.model_dir, 'pd_model.pkl'))
            self.woe_map = joblib.load(os.path.join(self.model_dir, 'woe_transform.pkl'))
            self.pd_features = joblib.load(os.path.join(self.model_dir, 'model_features.pkl'))
            
            # 2. Load LGD & EAD Models
            self.lgd_model = joblib.load(os.path.join(self.model_dir, 'lgd_model.pkl'))
            self.ead_model = joblib.load(os.path.join(self.model_dir, 'ead_model.pkl'))
            self.lgd_ead_features = joblib.load(os.path.join(self.model_dir, 'lgd_ead_features.pkl'))
            
            print("✅ Đã load thành công toàn bộ Models!")
            
        except FileNotFoundError as e:
            print(f"\n❌ LỖI CRITICAL: Không tìm thấy file model!")
            print(f"   Máy đang tìm tại: {os.path.join(self.model_dir, 'pd_model.pkl')}")
            print(f"   Hãy kiểm tra lại xem thư mục 'models' có chứa file .pkl chưa?")
            print(f"   Chi tiết lỗi: {e}")
            raise

    def _transform_woe(self, input_data):
        df_woe = input_data.copy()
        for col, mapping in self.woe_map.items():
            woe_col_name = f'{col}_woe'
            val = df_woe.get(col, np.nan)
            if isinstance(val, pd.Series): val = val.iloc[0]
                
            found_woe = 0 
            for bin_key, woe_val in mapping.items():
                if str(val) in str(bin_key): 
                    found_woe = woe_val
                    break
            df_woe[woe_col_name] = found_woe
            
        for feat in self.pd_features:
            if feat not in df_woe.columns:
                df_woe[feat] = 0.0
                
        return df_woe[self.pd_features]

    def _preprocess_lgd_ead(self, input_data):
        df_processed = pd.DataFrame(0, index=[0], columns=self.lgd_ead_features)
        for col in input_data.columns:
            if col in df_processed.columns:
                df_processed[col] = input_data[col].values
        
        categorical_cols = ['grade', 'home_ownership', 'purpose', 'term']
        for col in categorical_cols:
            val = input_data.get(col)
            if val is not None:
                if isinstance(val, pd.Series): val = val.iloc[0]
                dummy_name = f"{col}_{val}"
                if dummy_name in df_processed.columns:
                    df_processed[dummy_name] = 1
        return df_processed

    def determine_stage(self, pd_12month, delinq_2yrs):
        if delinq_2yrs > 0: return 2
        elif pd_12month > 0.20: return 2
        else: return 1

    def predict(self, customer_data):
        input_df = pd.DataFrame([customer_data])
        
        # 1. TÍNH PD (RAW)
        X_pd = self._transform_woe(input_df)
        pd_prob_raw = self.pd_model.predict_proba(X_pd)[:, 1][0]
        
        # --- EXPERT CALIBRATION ---
        grade = customer_data.get('grade', 'C')
        
        # Hệ số hiệu chỉnh theo Grade
        calibration_map = {'A': 8.0, 'B': 5.0, 'C': 3.0, 'D': 2.0, 'E': 1.5, 'F': 1.0, 'G': 1.0}
        factor = calibration_map.get(grade, 2.0)
        pd_prob = pd_prob_raw / factor
        
        # Hard Cap cho Grade tốt (nếu lịch sử sạch)
        delinq = customer_data.get('delinq_2yrs', 0)
        days_past_due = customer_data.get('days_past_due', 0) # <--- THAM SỐ MỚI QUAN TRỌNG
        
        if delinq == 0 and days_past_due == 0:
            if grade == 'A': pd_prob = min(pd_prob, 0.03)
            elif grade == 'B': pd_prob = min(pd_prob, 0.08)
        
        pd_prob = np.clip(pd_prob, 0.01, 0.99)
        
        # 2. TÍNH LGD & EAD
        X_lgd_ead = self._preprocess_lgd_ead(input_df)
        lgd_rate = self.lgd_model.predict(X_lgd_ead)[0]
        ead_ccf = self.ead_model.predict(X_lgd_ead)[0]
        
        # Điều chỉnh LGD nếu có tài sản
        home = customer_data.get('home_ownership', 'RENT')
        if home in ['OWN', 'MORTGAGE']:
            lgd_rate = lgd_rate * 0.75
            
        lgd_rate = np.clip(lgd_rate, 0.1, 1.0)
        ead_ccf = np.clip(ead_ccf, 0.1, 1.0)
        
        funded_amount = customer_data.get('loan_amnt', 0)
        ead_amount = funded_amount * ead_ccf
        
        # 3. XÁC ĐỊNH STAGE (LOGIC IFRS 9 CHUẨN)
        # Stage 3: Quá hạn > 90 ngày (Default)
        if days_past_due > 90:
            stage = 3
            pd_prob = 1.0 # Đã vỡ nợ thì PD là 100%
        # Stage 2: Quá hạn > 30 ngày HOẶC rủi ro cao (PD > 15%) HOẶC có lịch sử xấu
        elif days_past_due > 30 or delinq > 0 or pd_prob > 0.15:
            stage = 2
        # Stage 1: Còn lại
        else:
            stage = 1
            
        # 4. TÍNH ECL
        # Stage 1: PD 12 tháng
        # Stage 2: PD Lifetime (giả định x3)
        # Stage 3: PD = 100%
        
        if stage == 1:
            final_pd = pd_prob
        elif stage == 2:
            final_pd = min(pd_prob * 3.0, 1.0)
        else: # Stage 3
            final_pd = 1.0 
            
        ecl_value = final_pd * lgd_rate * ead_amount
        
        return {
            'PD': float(pd_prob),
            'LGD': float(lgd_rate),
            'EAD_CCF': float(ead_ccf),
            'EAD_Amount': float(ead_amount),
            'Stage': stage,
            'ECL': float(ecl_value),
            'Risk_Rating': 'Default' if stage == 3 else ('High' if stage == 2 else 'Low')
        }

if __name__ == "__main__":
    # Test
    test_customer = {
        'grade': 'C', 'home_ownership': 'RENT', 'purpose': 'debt_consolidation',
        'annual_inc': 60000, 'dti': 20.5, 'loan_amnt': 10000, 'int_rate': 15.5,
        'term': 36, 'delinq_2yrs': 0, 'emp_length_int': 3
    }
    
    try:
        # KHÔNG CẦN TRUYỀN ĐƯỜNG DẪN NỮA, NÓ SẼ TỰ TÌM
        engine = IFRS9Calculator() 
        result = engine.predict(test_customer)
        
        print("\n" + "="*30)
        print("   KẾT QUẢ TÍNH TOÁN IFRS 9")
        print("="*30)
        print(f"1. Xác suất vỡ nợ (PD): {result['PD']:.2%}")
        print(f"2. Tỷ lệ mất vốn (LGD):  {result['LGD']:.2%}")
        print(f"3. Dư nợ rủi ro (EAD):  ${result['EAD_Amount']:,.2f}")
        print(f"4. Phân loại Stage:     Stage {result['Stage']}")
        print("-" * 30)
        print(f" DỰ PHÒNG (ECL):      ${result['ECL']:,.2f}")
        print("="*30 + "\n")
        
    except Exception as e:
        print(f" Lỗi chạy thử: {e}")