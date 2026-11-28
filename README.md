# Cổng Thực Hành Lập Trình Python Nâng Cao (4 Tab Hợp Nhất)

Trang web ứng dụng hợp nhất toàn bộ 4 bài toán khoa học dữ liệu, mô phỏng vật lý và kinh tế vĩ mô vào một hệ thống web duy nhất với **4 Tab chuyên biệt**, sử dụng **FastAPI**, **Jinja2**, **Bootstrap 5**, và **Chart.js**.

---

## 🚀 Hướng dẫn khởi chạy nhanh

Mở Terminal tại thư mục gốc `website/` và chạy một trong các lệnh sau:

### Cách 1: Sử dụng script có sẵn
```bash
./run.sh
```

### Cách 2: Chạy trực tiếp bằng Python / Uvicorn
```bash
python3 main.py
# hoặc
uvicorn main:app --reload --port 8000
```

Truy cập trên trình duyệt tại: **[http://localhost:8000](http://localhost:8000)**

---

## 📂 Cấu trúc 4 Tab trong Ứng dụng

### 🔬 Tab 1: Mô phỏng Chuyển động Brown (Brownian Motion)
- **Mô phỏng Canvas Real-time**: Trực quan hóa quỹ đạo hỗn loạn ngẫu nhiên của các hạt trong hộp kín với va chạm phản xạ đàn hồi và hiệu ứng vệt quỹ đạo hạt mẫu theo thời gian thực (60 FPS).
- **Thanh điều khiển thông số**: Điều chỉnh số lượng hạt (10–200), nhiệt độ / tốc độ mô phỏng, bán kính hạt, tạm dừng / tiếp tục, đếm số lần va chạm.
- **Video thực nghiệm**: Xem video `brownian_motion.mp4` kết xuất từ Python.
- **Biểu đồ & Cơ sở toán học**: Biểu đồ Bình phương Độ dịch chuyển $r^2(t)$ cập nhật real-time kèm 4 chỉ số đo đạc trực tiếp và phương trình Einstein–Smoluchowski ($\langle r^2(t) \rangle = 4Dt$).
- **Hướng dẫn quan sát**: Quỹ đạo zigzag, va chạm đàn hồi bảo toàn động lượng, hiện tượng khuếch tán Fick.

### 📈 Tab 2: Dashboard Phân tích Cổ phiếu ABC-23
- **Module 1 - Bộ lọc đa chiều**: Lọc theo khoảng ngày (1–365), khoảng giá đóng cửa, trạng thái phiên (Tăng, Giảm, Tăng trần, Giảm sàn, Đứng giá), tùy chỉnh chu kỳ Moving Average (3–50 ngày), chọn ngày xem chi tiết 7 phiên.
- **Module 2 - 8 Thẻ KPI động**: Số ngày lọc, Giá đóng cửa cuối kỳ, Hiệu suất cả kỳ (%), Cao nhất / Thấp nhất, Giá TB, Độ biến động (std), Tăng/Giảm/Đứng, Số phiên Trần/Sàn.
- **Module 3 - 3 Biểu đồ tương tác**:
  1. Biểu đồ đường giá đóng cửa, đường MA và dải giá Trần (+10%) / Sàn (-10%).
  2. Biểu đồ dao động 7 phiên trong ngày đã chọn.
  3. Biểu đồ phân phối tần suất biến động (%) dạng cột.
- **Module 4 - Bảng số liệu & Xuất CSV**: Xem bảng chi tiết có định dạng màu sắc theo trạng thái và nút **"Xuất CSV đã lọc"** tải về máy tính.

### 🩺 Tab 3: Hồi quy Sức khỏe & Dự đoán Cholesterol
- **Đánh giá thể trạng & BMI**: Thanh trượt Chiều cao (120–220 cm) và Cân nặng (30–160 kg), thước đo gradient thể trạng WHO (Thiếu cân, Bình thường, Thừa cân, Béo phì I, II, III), nguy cơ sức khỏe và lời khuyên dinh dưỡng.
- **Phỏng đoán Cholesterol bằng Machine Learning**:
  - Tích hợp mô hình hồi quy tuyến tính 2 biến (`age` + `bmi`) đã huấn luyện (`health_regression.joblib`).
  - Công thức: `chol = 0.4555 + (0.0541 * age) + (0.0334 * bmi)`.
  - Độ chính xác mô hình: **R² = 0.8815**, **RMSE = 0.2806**.
  - Tự động phát hiện và cảnh báo ngoại suy dữ liệu khi tuổi hoặc BMI nằm ngoài miền quan sát thực tế (Tuổi: 20–63, BMI: 19.8–26.7).
- **Biểu đồ phân tán & Tập dữ liệu**: Trực quan hóa tương quan Tuổi vs Cholesterol và BMI vs Cholesterol trên 18 mẫu quan sát thực tế.

### 📊 Tab 4: Thống kê GDP & Lạm phát Việt Nam (1985–2024)
- **Tổng quan & KPI vĩ mô**: Thống kê 40 năm phát triển kinh tế (1985–2024), GDP trung bình 6.39%, Lạm phát trung bình 5.61%, Hệ số tương quan Pearson r = -0.023 (tương quan tuyến tính rất yếu).
- **4 Chuyên đề phân tích chuyên sâu**:
  1. *Xu hướng lịch sử*: Biểu đồ đường GDP & Lạm phát gắn liền với các mốc lịch sử (Đổi Mới 1986, WTO 2007, Đỉnh lạm phát 2008, COVID-19 2020, Phục hồi 2022).
  2. *Tương quan phân tán*: Biểu đồ Scatter và đường hồi quy xu hướng.
  3. *Chu kỳ kinh tế*: So sánh mức tăng trưởng và lạm phát qua 5 giai đoạn lịch sử.
  4. *Bản đồ 4 trạng thái vĩ mô*: Phân loại 4 góc phần tư (Lý tưởng, Tăng nóng, Bất ổn / Đình lạm, Giảm tốc) với 2 thanh trượt điều chỉnh ngưỡng GDP và ngưỡng Lạm phát tức thì.
- **Tải lên CSV tùy ý**: Hỗ trợ người dùng tải tệp CSV ngoài để phân tích nhanh.

---

## 🛠️ Cấu trúc thư mục

```text
website/
├── main.py                  # Backend FastAPI & toàn bộ API endpoints
├── run.sh                   # Script khởi chạy web
├── requirements.txt         # Thư viện phụ thuộc
├── render.yaml              # Cấu hình triển khai Render Cloud
├── templates/
│   └── index.html           # Giao diện chính chứa 4 Tab
├── static/
│   ├── css/
│   │   └── style.css        # Giao diện dashboard hiện đại
│   ├── js/
│   │   └── app.js           # Điều khiển Canvas, Chart.js & AJAX
│   └── video/
│       └── brownian_motion.mp4
├── data/
│   ├── abc-23.csv                         # Dữ liệu cổ phiếu 365 ngày × 7 phiên
│   ├── health.csv                         # Dữ liệu sức khỏe & Cholesterol
│   ├── vietnam_gdp_growth_1985_2024.csv   # Dữ liệu tăng trưởng GDP VN (1985–2024)
│   ├── vietnam_inflation_1996_2024.csv    # Dữ liệu lạm phát VN (1996–2024)
│   └── vietnam_gdp_inflation_1985_2024.csv # Dữ liệu vĩ mô tổng hợp VN
└── artifacts/
    ├── health_regression.joblib           # Mô hình hồi quy Cholesterol
    └── linear_regression.joblib           # Mô hình hồi quy tuyến tính
```
