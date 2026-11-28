# Phân tích Tăng trưởng GDP & Lạm phát Việt Nam (1985–2024) - Web App Voilà & ipywidgets

Ứng dụng web tương tác phân tích chuyên sâu mối liên hệ giữa **Tốc độ tăng trưởng GDP** và **Tỉ lệ lạm phát** của Việt Nam giai đoạn 1985–2024 (Bài 4), kết hợp công cụ phân tích và trực quan hóa tệp CSV tổng quát. 

Dự án được xây dựng dựa trên `ipywidgets`, chuyển đổi thành web app bằng `Voilà` và cấu hình sẵn sàng triển khai trên nền tảng đám mây `Render`.

---

## 📁 Cấu trúc tệp dự án (Tại thư mục gốc `web4/` và thư mục con `csv-statistics-voila/`)

```text
web4/
|-- app.ipynb                                # Jupyter Notebook chính cho Voilà (gọi dashboard)
|-- dashboard.py                             # Lớp CsvStatisticsDashboard: UI, thống kê mô tả & 4 chuyên đề Bài 4
|-- build_notebook.py                        # Script tự động tạo app.ipynb bằng nbformat (Slide 26-27)
|-- requirements.txt                         # Danh sách dependencies (voila, ipywidgets, pandas, matplotlib, seaborn, scipy)
|-- runtime.txt                              # Phiên bản Python (python-3.12.8) chuẩn Render
|-- render.yaml                              # Cấu hình Blueprint triển khai trên Render (Slide 28)
|-- sample_data.csv                          # Dữ liệu mẫu gộp GDP và Lạm phát Việt Nam (1985–2024) kèm phân kỳ
|-- vietnam_gdp_inflation_1985_2024.csv      # Dữ liệu gộp đầy đủ các chỉ số vĩ mô
|-- vietnam_gdp_growth_1985_2024.csv         # Dữ liệu chuỗi GDP gốc (1985–2024)
|-- vietnam_gdp_growth_1985_2024 copy.csv    # Bản sao tệp GDP gốc
|-- vietnam_inflation_1996_2024.csv          # Dữ liệu chuỗi Lạm phát gốc (1996–2024)
|-- bai4_vietnam_gdp_inflation.ipynb         # Jupyter Notebook phân tích gốc đã kiểm thử thành công
|-- README.md                                # Tài liệu hướng dẫn sử dụng & triển khai
`-- .gitignore                               # Bỏ qua venv, cache, file tạm hệ thống
```

---

## 🚀 Các tính năng chính của ứng dụng

### 1. Phân tích Chuyên sâu Kinh tế Vĩ mô Việt Nam (Bài 4)
- **📈 Biểu đồ 1 - Toàn cảnh GDP & Song hành Lạm phát (1985–2024):**
  - Panel 1: Tốc độ tăng trưởng GDP 40 năm Đổi Mới, tô màu nền 5 thời kỳ kinh tế và chú thích các mốc đỉnh/đáy lịch sử.
  - Panel 2: Diễn biến song hành GDP – Lạm phát giai đoạn 1996–2024 kèm vùng kiểm soát lạm phát mục tiêu (0–4%).
  - Tương tác: Lọc khoảng năm (1985–2024), tùy chỉnh ngưỡng lạm phát mục tiêu, bật/tắt dải màu giai đoạn.
- **📉 Biểu đồ 2 - Tương quan giai đoạn & Phân tích trễ (Lag Analysis):**
  - Hồi quy tuyến tính GDP vs Lạm phát theo từng thời kỳ kinh tế kèm hệ số tương quan Pearson $r$.
  - Biểu đồ tương quan chéo theo độ trễ chính sách từ 1 đến 5 năm ($k = -5 \dots +5$).
  - Tương tác: Chọn xem toàn bộ hoặc lọc theo từng giai đoạn, thay đổi phạm vi độ trễ.
- **📊 Biểu đồ 3 - Phân phối xác suất & Bảng nhiệt (Heatmap):**
  - So sánh phân phối của GDP và Lạm phát bằng Boxplot và Swarmplot.
  - Bảng nhiệt (Heatmap) thể hiện giá trị Trung bình (Mean) và Độ bất ổn (Std).
  - Tương tác: Chuyển đổi dạng biểu đồ (Boxplot / Swarmplot / Cả hai), thay đổi bảng màu (colormap).
- **🧭 Biểu đồ 4 - Bản đồ 4 trạng thái kinh tế vĩ mô (Quadrants):**
  - Phân loại 29 năm (1996–2024) vào 4 góc phần tư: *Lý tưởng (Goldilocks)*, *Tăng trưởng nóng*, *Bất ổn / Đình lạm*, *Giảm tốc*.
  - Tương tác: Kéo thanh trượt điều chỉnh ngưỡng GDP trung bình và ngưỡng Lạm phát mục tiêu để quan sát sự dịch chuyển các năm giữa các vùng trạng thái và cập nhật tức thì bảng số năm.
- **📝 Tổng kết nhận định vĩ mô:**
  - Tổng hợp 3 bài học kinh tế cốt lõi rút ra từ dữ liệu thực tế 1985–2024.

### 2. Khám phá CSV & Thống kê Mô tả Tổng quát (Chuẩn Slide thực hành)
- **📋 Bảng dữ liệu & Thống kê:**
  - Xem trước dữ liệu, lọc các cột số, chọn số dòng hiển thị (5, 10, 20, 50, 100), bật/tắt chỉ số dòng.
  - Tính 10 chỉ số thống kê mô tả: *count, missing, mean, std, min, Q1, median, Q3, max, nunique*.
- **🎨 5 dạng biểu đồ tùy biến:**
  - Vẽ *Histogram* (tùy chỉnh số lớp bins), *Boxplot*, *Scatter*, *Đường (Line)*, *Cột (Bar)* cho bất kỳ cột dữ liệu nào.
- **📤 Tải lên tệp CSV tùy ý:**
  - Đọc file CSV trực tiếp qua RAM bằng `io.BytesIO`. Hỗ trợ mã hóa `utf-8-sig`, `utf-8`, `cp1258`, `latin1`.
  - Tùy chỉnh dấu phân cách (dấu phẩy, chấm phẩy, tab, gạch đứng) và dấu thập phân.

---

## 💻 Hướng dẫn chạy cục bộ (Local Development)

### 1. Chuẩn bị môi trường ảo
```bash
# Di chuyển vào thư mục dự án
cd "/Users/lemanhnhat0706/Desktop/lập trình python nâng cao/web_ck/web4"

# Tạo và kích hoạt môi trường ảo
python3 -m venv .venv
source .venv/bin/activate

# Cài đặt thư viện
pip install --upgrade pip
pip install -r requirements.txt
```

### 2. Khởi chạy ứng dụng web Voilà
```bash
# Sinh tệp notebook app.ipynb (nếu cần cập nhật lại)
python build_notebook.py

# Khởi chạy giao diện web Voilà
voila app.ipynb
```
Trình duyệt sẽ tự động mở trang web tại `http://localhost:8866/` (hoặc cổng xuất hiện trong terminal).

---

## 🌐 Hướng dẫn triển khai lên Render (Render Web Service)

### Cách 1: Triển khai bằng Render Blueprint (Khuyên dùng)
1. Khởi tạo Git và đẩy mã nguồn lên GitHub:
   ```bash
   git init
   git add .
   git commit -m "Deploy Vietnam GDP and Inflation Voila Web App"
   git branch -M main
   git remote add origin https://github.com/<USERNAME>/<REPO_NAME>.git
   git push -u origin main
   ```
2. Đăng nhập [Render.com](https://render.com), chọn **New +** > **Blueprint**.
3. Chọn repository vừa tạo. Render sẽ tự động nhận diện file [render.yaml](render.yaml) để cấu hình và triển khai.
4. Bấm **Apply**. Sau khi build xong, truy cập đường dẫn `https://<ten-dich-vu>.onrender.com`.

### Cách 2: Triển khai thủ công (Web Service)
- **Environment**: Python
- **Build Command**:
  ```bash
  python -m pip install --upgrade pip && pip install -r requirements.txt && python build_notebook.py
  ```
- **Start Command**:
  ```bash
  voila app.ipynb --no-browser --Voila.ip=0.0.0.0 --port=$PORT
  ```
