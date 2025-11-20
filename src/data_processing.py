import pandas as pd
import numpy as np
import os

# --- CẤU HÌNH ĐƯỜNG DẪN (Tuyệt đối để tránh lỗi) ---
# Đường dẫn file đầu vào (Raw)
INPUT_FILE_PATH = r'C:/Users/ADMIN/Downloads/Credit_Risk_IRFS9_System/data/raw/lending_club_data.csv'

# Đường dẫn thư mục đầu ra (Processed)
OUTPUT_DIR = r'C:/Users/ADMIN/Downloads/Credit_Risk_IRFS9_System/data/processed/'

def load_and_clean_data(filepath):
    """
    Hàm ETL chuẩn cho bộ dữ liệu Lending Club mẫu.
    Output: Trả về dataframe sạch, đầy đủ target PD, LGD, EAD.
    """
    # 1. Load Data
    print(f"--- [1/3] Loading Data from: {filepath} ---")
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"❌ Không tìm thấy file tại: {filepath}")
        
    df = pd.read_csv(filepath, low_memory=False)
    
    # 2. Lọc trạng thái khoản vay
    target_status = [
        'Fully Paid', 'Charged Off', 'Default', 
        'Does not meet the credit policy. Status:Fully Paid', 
        'Does not meet the credit policy. Status:Charged Off'
    ]
    df = df[df['loan_status'].isin(target_status)].copy()
    
    # 3. Xử lý Ngày tháng
    date_cols = ['issue_d', 'earliest_cr_line']
    for col in date_cols:
        df[col] = pd.to_datetime(df[col], format='%Y%m%dT%H%M%S', errors='coerce')
    
    # 4. Xử lý cột 'term'
    df['term'] = df['term'].astype(str).str.replace(' months', '').str.strip().astype(int)
    
    # 5. Xử lý cột 'emp_length'
    df['emp_length_int'] = df['emp_length'].str.extract(r'(\d+)').fillna(0).astype(int)
    
    # 6. TARGET ENGINEERING
    # --- Target PD ---
    bad_indicators = ['Charged Off', 'Default', 'Does not meet the credit policy. Status:Charged Off']
    df['target_pd'] = np.where(df['loan_status'].isin(bad_indicators), 1, 0)
    
    # --- Target EAD (CCF) ---
    df['outstanding_balance'] = df['funded_amnt'] - df['total_rec_prncp']
    df['target_ead_ccf'] = (df['outstanding_balance'] / df['funded_amnt']).clip(0, 1)
    
    # --- Target LGD ---
    # Xử lý chia cho 0 bằng cách replace 0 bằng 1 (tránh lỗi)
    safe_outstanding = df['outstanding_balance'].replace(0, 1)
    df['recovery_rate'] = df['recoveries'] / safe_outstanding
    df['target_lgd'] = (1 - df['recovery_rate']).clip(0, 1)
    
    # 7. Xử lý Missing Values
    if 'mths_since_last_delinq' in df.columns:
        df['mths_since_last_delinq'] = df['mths_since_last_delinq'].fillna(999)
    df['annual_inc'] = df['annual_inc'].fillna(df['annual_inc'].median())

    print(f"--- Data Cleaned Successfully. Shape: {df.shape} ---")
    print(f"Distribution Target PD: \n{df['target_pd'].value_counts(normalize=True)}")
    
    return df

def save_final_datasets(df, output_dir):
    """
    Hàm tách dữ liệu và lưu thành file Parquet.
    """
    print(f"--- [2/3] Splitting & Saving Data to: {output_dir} ---")
    
    # Tạo thư mục nếu chưa có
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
        print(f"Đã tạo thư mục mới: {output_dir}")

    # DANH SÁCH CÁC CỘT LEAKAGE (Cần loại bỏ khi train PD)
    leakage_cols = [
        'recoveries', 'collection_recovery_fee', 'total_pymnt', 'total_pymnt_inv',
        'total_rec_prncp', 'total_rec_int', 'total_rec_late_fee', 
        'last_pymnt_d', 'last_pymnt_amnt', 'next_pymnt_d', 
        'outstanding_balance', 'recovery_rate', 
        'bad_loans', 'final_d', 'loan_status' # Bỏ luôn loan_status gốc vì đã có target_pd
    ]
    
    # 1. Dataset cho PD Model (Tất cả hồ sơ, bỏ cột leakage)
    df_pd = df.drop(columns=leakage_cols, errors='ignore')
    
    # 2. Dataset cho LGD & EAD Model (Chỉ lấy hồ sơ Bad)
    # Lưu ý: LGD/EAD vẫn cần features đầu vào, nhưng target của nó được tính từ leakage cols.
    # Sau khi tính target xong ở bước trên, ta cũng drop leakage cols đi để tránh model nhìn thấy đáp án.
    df_lgd_ead = df[df['target_pd'] == 1].drop(columns=leakage_cols, errors='ignore')
    
    try:
        # Lưu file Parquet (Ưu tiên)
        pd_path = os.path.join(output_dir, 'train_pd.parquet')
        lgd_ead_path = os.path.join(output_dir, 'train_lgd_ead.parquet')
        
        df_pd.to_parquet(pd_path, index=False)
        df_lgd_ead.to_parquet(lgd_ead_path, index=False)
        
        print(f"✅ [3/3] HOÀN TẤT! File đã được lưu:")
        print(f"   1. {pd_path} (Dùng để train PD)")
        print(f"   2. {lgd_ead_path} (Dùng để train LGD/EAD)")
        
    except ImportError:
        print("Chưa cài pyarrow. Đang lưu dưới dạng CSV...")
        df_pd.to_csv(os.path.join(output_dir, 'train_pd.csv'), index=False)
        df_lgd_ead.to_csv(os.path.join(output_dir, 'train_lgd_ead.csv'), index=False)


if __name__ == "__main__":
    # Bước 1: Load & Clean
    try:
        df_clean = load_and_clean_data(INPUT_FILE_PATH)
        
        # Kiểm tra nhanh dữ liệu
        cols_to_check = ['term', 'target_pd', 'target_lgd', 'target_ead_ccf']
        print("\nSample Data Check (5 rows):")
        print(df_clean[cols_to_check].head())
        
        # Bước 2: Save
        save_final_datasets(df_clean, OUTPUT_DIR)
        
    except Exception as e:
        print(f"\n CÓ LỖI XẢY RA: {e}")