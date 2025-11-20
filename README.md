🏦 End-to-End IFRS 9 Credit Risk Modeling System
Hệ thống đánh giá rủi ro tín dụng toàn diện, tự động hóa quy trình từ xử lý dữ liệu thô đến tính toán dự phòng (ECL) theo chuẩn mực báo cáo tài chính quốc tế IFRS 9.
-------------------------------------------------------------------------------------------
📖 Tổng quan (Overview) //thực ra thì còn hơi cùi// 
Trong ngành tài chính ngân hàng hiện đại, việc chỉ dự đoán khách hàng "Có vỡ nợ hay không" (Binary Classification) là chưa đủ. Các ngân hàng cần biết chính xác "Cần trích lập bao nhiêu tiền dự phòng?" để tuân thủ chuẩn IFRS 9.

Dự án này giải quyết bài toán trên bằng cách xây dựng hệ thống 3 mô hình liên kết:

PD (Probability of Default): Xác suất vỡ nợ.

LGD (Loss Given Default): Tỷ trọng tổn thất khi vỡ nợ.

EAD (Exposure at Default): Dư nợ tại thời điểm vỡ nợ.

Kết quả cuối cùng là ECL (Expected Credit Loss) được tính toán tự động và trực quan hóa trên Dashboard.
-------------------------------------------------------------------------------------------
🚀 Tính năng chính (Key Features)
- End-to-End Pipeline: Quy trình tự động từ Raw Data -> ETL -> Feature Engineering (WOE/IV) -> Model Training.
- IFRS 9 Compliant Engine: Phân loại tự động Stage 1, 2, 3 dựa trên rủi ro và số ngày quá hạn và ECL 12 tháng và ECL trọn đời (Lifetime).
- Risk Scorecard: Xuất bản thẻ điểm (Scorecard) trong suốt (White-box), dễ dàng giải trình với nghiệp vụ.
- Expert Calibration: Tích hợp lớp "Expert Overlay" để hiệu chỉnh kết quả mô hình khớp với thực tế kinh doanh (Logic Hạng tín dụng, Tài sản đảm bảo).
- Interactive Dashboard: Single App(Thẩm định hồ sơ vay cá nhân theo thời gian thực.) và Batch Processing: Upload file CSV để chấm điểm và tính toán dự phòng cho cả danh mục đầu tư.
-------------------------------------------------------------------------------------------
🛠️ Công nghệ sử dụng (Tech Stack)
Ngôn ngữ: Python 3.10
Data Processing: Pandas, NumPy
Feature Engineering: Weight of Evidence (WOE), Information Value (IV)
Machine Learning:
PD Model: Logistic Regression (với Class Weight Balanced).
LGD & EAD Model: Random Forest Regressor.
Dashboard: Streamlit, Plotly Interactive Charts.
Deployment: Pickle (Model serialization).
-------------------------------------------------------------------------------------------
📊 Kiến trúc hệ thống (Architecture)
graph LR
A[Raw Data (Lending Club)] --> B(Data Pipeline ETL)
B --> C{Model Training}
C -->|Logistic Reg| D[PD Model]
C -->|Random Forest| E[LGD Model]
C -->|Random Forest| F[EAD Model]
D & E & F --> G[IFRS 9 Calculation Engine]
G --> H[Streamlit Dashboard]
-------------------------------------------------------------------------------------------
Credit-Risk-IFRS9-System/
├── app/
│   └── dashboard/
│       └── app.py            # Giao diện người dùng (Streamlit)
├── data/
│   ├── raw/                  # Dữ liệu thô
│   └── processed/            # Dữ liệu sạch (Parquet)
├── models/                   # Chứa các file .pkl đã train
│   ├── pd_model.pkl
│   ├── lgd_model.pkl
│   ├── ead_model.pkl
│   └── ...
├── notebooks/                # Quá trình nghiên cứu & Train model
│   ├── 1_eda_data_cleaning.ipynb
│   ├── 2_feature_engineering_pd.ipynb
│   ├── 3_scorecard_export.ipynb
│   └── 4_lgd_ead_model_dev.ipynb
├── src/                      # Source code lõi (Backend)
│   ├── data_processing.py
│   └── ifrs9_engine.py       # Class tính toán ECL & Staging
├── test/                    
│   └── sameple_data.csv        
├── requirements.txt          # Danh sách thư viện
└── README.md                 # Tài liệu dự án
-------------------------------------------------------------------------------------------
📸 Demo Dashboard
1. Phân tích Khách hàng lẻ (Single Application)
![alt text](/img/image.png)
2. Quản trị Danh mục (Portfolio Management)
![alt text](/img/image-1.png)
-------------------------------------------------------------------------------------------
⚙️ Cài đặt & Chạy thử (Installation)
Clone dự án: 
Cài đặt thư viện: 
    Khuyên dùng: python -m pip install -r requirements.txt
    python -m pip install pandas numpy scikit-learn streamlit plotly joblib pyarrow
Chạy Dashboard: python -m streamlit run app/dashboard/app.py
    Truy cập đường dẫn: http://localhost:8501
-------------------------------------------------------------------------------------------
📈 Kết quả Mô hình (Model Performance)
Model,Thuật toán,Metric,Kết quả
PD,Logistic Regression,AUC (ROC),0.70
EAD,Random Forest,MAE,0.25
LGD,Random Forest,MAE,0.20
![alt text](/img/image-2.png)
Lưu ý: Mô hình được huấn luyện trên bộ dữ liệu Lending Club (giai đoạn 2007-2015).
-------------------------------------------------------------------------------------------
👤 Tác giả
[Le Pham Hoang Phuong & Genmini,ChatGPT]
Role: AI Engineer / Business Analyst
Email: hoangphuong2003@yahoo.com
LinkedIn: [linkedin.com/in/phuongleph/](https://www.linkedin.com/in/phuongleph/)
