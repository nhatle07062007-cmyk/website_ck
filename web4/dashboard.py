from __future__ import annotations

import io
import os
from pathlib import Path
from typing import Optional

from IPython.display import HTML, clear_output, display
import ipywidgets as widgets
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import pearsonr, spearmanr
import seaborn as sns

# Thiết lập cấu hình đồ họa mặc định
sns.set_theme(style="whitegrid", context="notebook")
plt.rcParams["figure.dpi"] = 110
plt.rcParams["axes.unicode_minus"] = False


class CsvStatisticsDashboard:
    """Dashboard phân tích Thống kê CSV & Kinh tế Vĩ mô Việt Nam (Voilà & ipywidgets)."""

    MAX_FILE_SIZE = 15 * 1024 * 1024
    MAX_ROWS = 300_000
    MAX_COLUMNS = 200

    def __init__(self) -> None:
        self.df: Optional[pd.DataFrame] = None
        self.file_name: Optional[str] = None
        self.gdp_df: Optional[pd.DataFrame] = None
        self.inf_df: Optional[pd.DataFrame] = None
        self.overlap_df: Optional[pd.DataFrame] = None

        self._create_widgets()
        self._register_callbacks()
        self._set_data_controls(False)

        # Nạp dữ liệu mặc định (sample_data.csv hoặc các tệp GDP/Lạm phát)
        self._init_default_data()

    def _repr_mimebundle_(self, include=None, exclude=None):
        """Cho phép hiển thị trực tiếp widget khi gọi instance trong Jupyter."""
        return self.root._repr_mimebundle_(include=include, exclude=exclude)

    def _init_default_data(self) -> None:
        """Tự động tìm kiếm và nạp bộ dữ liệu vĩ mô Việt Nam khi khởi động."""
        candidates = [
            Path("sample_data.csv"),
            Path("vietnam_gdp_inflation_1985_2024.csv"),
            Path("../csv-statistics-voila/sample_data.csv"),
            Path("csv-statistics-voila/sample_data.csv"),
        ]
        target_path = next((p for p in candidates if p.exists()), None)
        if target_path:
            self._load_from_path(target_path)
            self._prepare_macro_data()
            self._render_all_views()

    def _create_widgets(self) -> None:
        # 1. Header Banner
        self.title = widgets.HTML("""
        <div style="padding:20px 24px;border-radius:12px;
        background:linear-gradient(135deg,#1e3a8a,#2563eb,#38bdf8);
        color:white;margin-bottom:16px;box-shadow:0 4px 10px rgba(37,99,235,0.25)">
            <h2 style="margin:0 0 6px 0;font-size:24px;font-weight:700">
                Phân tích Tăng trưởng GDP & Lạm phát Việt Nam (1985–2024)
            </h2>
            <div style="font-size:14px;opacity:0.95;line-height:1.5">
                Ứng dụng web tương tác xây dựng bằng <b>ipywidgets</b> & <b>Voilà</b>. 
                Hỗ trợ khám phá bảng dữ liệu, thống kê mô tả, 5 dạng biểu đồ tổng quát và 4 chuyên đề phân tích kinh tế vĩ mô chuyên sâu.
            </div>
        </div>""")

        # ----------------- SECTION 1: NGUỒN DỮ LIỆU & TẢI CSV -----------------
        self.upload = widgets.FileUpload(
            accept=".csv,text/csv",
            multiple=False,
            description="Chọn CSV",
            button_style="primary",
            icon="upload",
        )
        self.load_sample_btn = widgets.Button(
            description="Nạp dữ liệu GDP & Lạm phát VN",
            button_style="success",
            icon="database",
            layout=widgets.Layout(width="280px"),
        )
        self.reload_button = widgets.Button(
            description="Đọc lại",
            icon="refresh",
            button_style="info",
        )
        self.separator = widgets.Dropdown(
            options=[
                ("Tự động", "auto"),
                ("Dấu phẩy (,)", ","),
                ("Dấu chấm phẩy (;)", ";"),
                ("Tab (\\t)", "\t"),
                ("Gạch đứng (|)", "|"),
            ],
            value="auto",
            description="Phân cách:",
            layout=widgets.Layout(width="220px"),
        )
        self.decimal = widgets.Dropdown(
            options=[("Dấu chấm (.)", "."), ("Dấu phẩy (,)", ",")],
            value=".",
            description="Thập phân:",
            layout=widgets.Layout(width="220px"),
        )
        self.status = widgets.HTML("<b>Chưa có dữ liệu.</b>")
        self.summary_output = widgets.Output()

        upload_box = widgets.VBox([
            widgets.HTML("<h4>1. Quản lý nguồn dữ liệu CSV</h4>"),
            widgets.HBox([self.upload, self.load_sample_btn, self.reload_button]),
            widgets.HBox([self.separator, self.decimal]),
            self.status,
            self.summary_output,
        ])

        # ----------------- SECTION 2: BẢNG DỮ LIỆU & THỐNG KÊ -----------------
        self.numeric_only = widgets.Checkbox(value=False, description="Chỉ hiện cột số", indent=False)
        self.column_selector = widgets.SelectMultiple(options=[], description="Chọn cột:", rows=6, layout=widgets.Layout(width="50%"))
        self.table_size = widgets.Dropdown(options=[5, 10, 20, 50, 100], value=10, description="Số dòng:", layout=widgets.Layout(width="200px"))
        self.show_index = widgets.Checkbox(value=False, description="Hiện chỉ số dòng", indent=False)
        self.show_table_button = widgets.Button(description="Cập nhật bảng", icon="table", button_style="primary")

        self.statistic_selector = widgets.SelectMultiple(
            options=[
                ("Số hợp lệ (count)", "count"),
                ("Số thiếu (missing)", "missing"),
                ("Trung bình (mean)", "mean"),
                ("Độ lệch chuẩn (std)", "std"),
                ("Nhỏ nhất (min)", "min"),
                ("Tứ phân vị 1 (Q1)", "q1"),
                ("Trung vị (median)", "median"),
                ("Tứ phân vị 3 (Q3)", "q3"),
                ("Lớn nhất (max)", "max"),
                ("Số giá trị phân biệt (nunique)", "nunique"),
            ],
            value=("count", "missing", "mean", "std", "min", "median", "max"),
            description="Thống kê:",
            rows=6,
            layout=widgets.Layout(width="50%"),
        )
        self.calculate_button = widgets.Button(description="Tính thống kê", icon="calculator", button_style="success")

        self.table_output = widgets.Output()
        self.statistics_output = widgets.Output()

        table_stat_box = widgets.VBox([
            widgets.HTML("<h4>2. Xem dữ liệu chi tiết và Thống kê mô tả</h4>"),
            widgets.HBox([
                widgets.VBox([self.numeric_only, self.column_selector]),
                widgets.VBox([self.table_size, self.show_index, self.show_table_button]),
            ]),
            self.table_output,
            widgets.HTML("<hr style='margin:12px 0'>"),
            widgets.HBox([self.statistic_selector, widgets.VBox([self.calculate_button])]),
            self.statistics_output,
        ])

        # ----------------- SECTION 3: BIỂU ĐỒ 1 (GDP & LẠM PHÁT) -----------------
        self.c1_year_range = widgets.IntRangeSlider(
            value=[1985, 2024],
            min=1985,
            max=2024,
            step=1,
            description="Năm:",
            continuous_update=False,
            layout=widgets.Layout(width="420px"),
        )
        self.c1_show_spans = widgets.Checkbox(value=True, description="Vùng màu thời kỳ kinh tế", indent=False)
        self.c1_target_inf = widgets.FloatSlider(
            value=4.0,
            min=2.0,
            max=8.0,
            step=0.5,
            description="Mục tiêu LP (%):",
            continuous_update=False,
            layout=widgets.Layout(width="320px"),
        )
        self.c1_btn = widgets.Button(description="Cập nhật Biểu đồ 1", button_style="primary", icon="refresh")
        self.c1_output = widgets.Output()

        chart1_box = widgets.VBox([
            widgets.HTML("""
            <h4>Biểu đồ 1: Diễn biến Tăng trưởng GDP (1985–2024) và Song hành GDP – Lạm phát (1996–2024)</h4>
            <p style="color:#555;font-size:13px">Xem toàn cảnh tốc độ tăng trưởng GDP qua 40 năm Đổi Mới và sự biến động song hành cùng tỉ lệ lạm phát.</p>
            """),
            widgets.HBox([self.c1_year_range, self.c1_target_inf]),
            widgets.HBox([self.c1_show_spans, self.c1_btn]),
            self.c1_output,
        ])

        # ----------------- SECTION 4: BIỂU ĐỒ 2 (TƯƠNG QUAN & ĐỘ TRỄ) -----------------
        self.c2_period = widgets.Dropdown(
            options=[
                ("Tất cả 4 giai đoạn vĩ mô", "all"),
                ("1996–2003 (Hậu khủng hoảng Châu Á)", "1996–2003"),
                ("2004–2011 (Tăng nóng & Bất ổn)", "2004–2011"),
                ("2012–2019 (Ổn định vĩ mô)", "2012–2019"),
                ("2020–2024 (COVID-19 & Phục hồi)", "2020–2024"),
            ],
            value="all",
            description="Giai đoạn:",
            layout=widgets.Layout(width="340px"),
        )
        self.c2_max_lag = widgets.Dropdown(
            options=[("Độ trễ 1–3 năm", 3), ("Độ trễ 1–4 năm", 4), ("Độ trễ 1–5 năm", 5)],
            value=3,
            description="Độ trễ (Lag):",
            layout=widgets.Layout(width="240px"),
        )
        self.c2_btn = widgets.Button(description="Cập nhật Biểu đồ 2", button_style="primary", icon="refresh")
        self.c2_output = widgets.Output()

        chart2_box = widgets.VBox([
            widgets.HTML("""
            <h4>Biểu đồ 2: Phân tích Tương quan Cùng kỳ, Theo giai đoạn & Phân tích Trễ (Lag)</h4>
            <p style="color:#555;font-size:13px">Giải mã nghịch lý tương quan cùng kỳ gần 0 qua lăng kính từng chu kỳ kinh tế và độ trễ chính sách (1–5 năm).</p>
            """),
            widgets.HBox([self.c2_period, self.c2_max_lag, self.c2_btn]),
            self.c2_output,
        ])

        # ----------------- SECTION 5: BIỂU ĐỒ 3 (PHÂN PHỐI & HEATMAP) -----------------
        self.c3_type = widgets.Dropdown(
            options=[("Kết hợp Boxplot & Swarmplot", "both"), ("Chỉ Boxplot", "box"), ("Chỉ Swarmplot", "swarm")],
            value="both",
            description="Dạng biểu đồ:",
            layout=widgets.Layout(width="280px"),
        )
        self.c3_cmap = widgets.Dropdown(
            options=[("YlGnBu (Xanh lam vàng)", "YlGnBu"), ("Blues (Xanh lam)", "Blues"), ("viridis (Cầu vồng)", "viridis"), ("coolwarm (Nóng lạnh)", "coolwarm")],
            value="YlGnBu",
            description="Bảng màu:",
            layout=widgets.Layout(width="260px"),
        )
        self.c3_btn = widgets.Button(description="Cập nhật Biểu đồ 3", button_style="primary", icon="refresh")
        self.c3_output = widgets.Output()

        chart3_box = widgets.VBox([
            widgets.HTML("""
            <h4>Biểu đồ 3: Phân phối Xác suất & Bảng nhiệt Chỉ số Vĩ mô theo Giai đoạn</h4>
            <p style="color:#555;font-size:13px">So sánh mức độ tập trung, tứ phân vị và độ bất ổn (độ lệch chuẩn) của GDP và Lạm phát qua các thời kỳ.</p>
            """),
            widgets.HBox([self.c3_type, self.c3_cmap, self.c3_btn]),
            self.c3_output,
        ])

        # ----------------- SECTION 6: BIỂU ĐỒ 4 (4 TRẠNG THÁI VĨ MÔ) -----------------
        self.c4_gdp_thresh = widgets.FloatSlider(
            value=6.43,
            min=4.5,
            max=8.0,
            step=0.1,
            description="GDP TB (%):",
            continuous_update=False,
            layout=widgets.Layout(width="340px"),
        )
        self.c4_inf_thresh = widgets.FloatSlider(
            value=4.0,
            min=2.0,
            max=7.0,
            step=0.5,
            description="Ngưỡng LP (%):",
            continuous_update=False,
            layout=widgets.Layout(width="340px"),
        )
        self.c4_labels = widgets.Checkbox(value=True, description="Hiển thị năm trên biểu đồ", indent=False)
        self.c4_btn = widgets.Button(description="Cập nhật Bản đồ", button_style="primary", icon="refresh")
        self.c4_output = widgets.Output()

        chart4_box = widgets.VBox([
            widgets.HTML("""
            <h4>Biểu đồ 4: Bản đồ 4 Trạng thái Kinh tế Vĩ mô Việt Nam (1996–2024)</h4>
            <p style="color:#555;font-size:13px">Phân loại từng năm vào 4 góc phần tư: Lý tưởng (Goldilocks), Tăng trưởng nóng, Bất ổn / Đình lạm, Giảm tốc.</p>
            """),
            widgets.HBox([self.c4_gdp_thresh, self.c4_inf_thresh]),
            widgets.HBox([self.c4_labels, self.c4_btn]),
            self.c4_output,
        ])

        # ----------------- SECTION 7: BIỂU ĐỒ TÙY BIẾN TỔNG QUÁT -----------------
        self.chart_type = widgets.Dropdown(
            options=[
                ("Histogram (Phân phối tần số)", "hist"),
                ("Boxplot (Hộp phân vị)", "box"),
                ("Scatter (Biểu đồ phân tán)", "scatter"),
                ("Đường (Line Chart)", "line"),
                ("Cột (Bar Chart theo trung bình)", "bar"),
            ],
            value="hist",
            description="Biểu đồ:",
            layout=widgets.Layout(width="280px"),
        )
        self.x_column = widgets.Dropdown(options=[], description="Trục X:", layout=widgets.Layout(width="240px"))
        self.y_column = widgets.Dropdown(options=[], description="Trục Y:", layout=widgets.Layout(width="240px"))
        self.bins = widgets.IntSlider(value=15, min=5, max=50, step=5, description="Số lớp (bins):", continuous_update=False, layout=widgets.Layout(width="300px"))
        self.figure_width = widgets.FloatSlider(value=9.5, min=5, max=16, step=0.5, description="Rộng:", continuous_update=False, layout=widgets.Layout(width="250px"))
        self.figure_height = widgets.FloatSlider(value=5.0, min=3, max=10, step=0.5, description="Cao:", continuous_update=False, layout=widgets.Layout(width="250px"))
        self.plot_button = widgets.Button(description="Vẽ biểu đồ tùy biến", icon="bar-chart", button_style="warning")
        self.chart_output = widgets.Output()

        generic_chart_box = widgets.VBox([
            widgets.HTML("<h4>Vẽ biểu đồ tùy chọn theo yêu cầu bài thực hành</h4>"),
            widgets.HBox([self.chart_type, self.x_column, self.y_column]),
            widgets.HBox([self.bins, self.figure_width, self.figure_height]),
            self.plot_button,
            self.chart_output,
        ])

        # ----------------- SECTION 8: TỔNG KẾT NHẬN ĐỊNH VĨ MÔ -----------------
        summary_card = widgets.HTML("""
        <div style="background-color:#f8fafc;padding:20px 24px;border-left:5px solid #2563eb;border-radius:10px;box-shadow:0 2px 5px rgba(0,0,0,0.05)">
            <h4 style="margin:0 0 14px 0;color:#1e3a8a;font-size:18px">Tổng kết Phân tích Kinh tế Vĩ mô Việt Nam (1996–2024)</h4>
            <div style="line-height:1.7;color:#334155;font-size:14px">
                <p><b>1. Lạm phát cao bất thường luôn đi kèm suy giảm hoặc bất ổn tăng trưởng:</b><br>
                Hai đỉnh lạm phát lịch sử (<code>23.1%</code> năm 2008 và <code>18.7%</code> năm 2011) đều dẫn tới tăng trưởng GDP rơi xuống dưới mức trung bình (<code>5.4%–5.7%</code>) và kéo dài sang các năm 2012–2013 (<code>5.5%–5.6%</code>). Giai đoạn <b>2004–2011</b> ghi nhận lạm phát trung bình lên tới <code>11.19%</code> với độ biến động rất lớn (<code>std = 6.15%</code>).</p>
                
                <p><b>2. Kiểm soát lạm phát ổn định (quanh 2%–4%) là bệ phóng cho tăng trưởng bền vững:</b><br>
                Giai đoạn <b>2012–2019</b> chứng kiến lạm phát trung bình hạ xuống <code>4.11%</code> và độ lệch chuẩn giảm mạnh còn <code>2.62%</code>, giúp GDP duy trì ổn định ở mức trung bình <code>6.62%</code> (<code>std = 0.75%</code>) và đạt <code>7.4%–7.5%</code> vào 2018–2019. Các năm <b>2015–2019, 2022 và 2024</b> đều nằm trong vùng <b>Lý tưởng (Goldilocks)</b> trên bản đồ vĩ mô (GDP ≥ <code>6.43%</code>, lạm phát ≤ <code>4%</code>).</p>
                
                <p><b>3. Lạm phát quá thấp / giảm phát cũng phản ánh sự suy yếu của nền kinh tế:</b><br>
                Năm <b>2000–2001</b> (giảm phát <code>-1.7%</code> và <code>-0.4%</code>) và năm <b>2021</b> (lạm phát <code>1.8%</code>, GDP <code>2.6%</code>) phản ánh sự suy yếu của tổng cầu và tác động tiêu cực của các cú sốc bên ngoài hơn là ổn định giá cả chủ động.</p>
            </div>
        </div>
        """)
        summary_box = widgets.VBox([summary_card])

        # ----------------- ACCORDION CHÍNH -----------------
        self.accordion = widgets.Accordion(
            children=[
                chart1_box,
                chart2_box,
                chart3_box,
                chart4_box,
                table_stat_box,
                generic_chart_box,
                upload_box,
                summary_box,
            ],
            selected_index=0,
        )
        titles = [
            "📈 1. Toàn cảnh GDP & Lạm phát (Biểu đồ 1)",
            "📉 2. Tương quan giai đoạn & Độ trễ Lag (Biểu đồ 2)",
            "📊 3. Phân phối & Bảng nhiệt Heatmap (Biểu đồ 3)",
            "🧭 4. Bản đồ 4 trạng thái vĩ mô (Biểu đồ 4)",
            "📋 5. Bảng dữ liệu & Thống kê mô tả",
            "🎨 6. Biểu đồ CSV tùy biến (Chuẩn slide thực hành)",
            "📤 7. Tải lên tệp CSV khác",
            "📝 8. Tổng kết & Nhận định kinh tế vĩ mô",
        ]
        for idx, title_str in enumerate(titles):
            self.accordion.set_title(idx, title_str)

        self.root = widgets.VBox(
            [
                self.title,
                self.accordion,
                widgets.HTML("<div style='margin-top:14px;color:#64748b;font-size:12px;text-align:center'>Ứng dụng phân tích dữ liệu vĩ mô Việt Nam xây dựng bằng ipywidgets và Voilà. Sẵn sàng triển khai Render.</div>"),
            ],
            layout=widgets.Layout(width="100%", max_width="1250px", margin="0 auto"),
        )

    def _register_callbacks(self) -> None:
        # Tải dữ liệu
        self.upload.observe(self._on_upload, names="value")
        self.load_sample_btn.on_click(self._on_load_sample)
        self.reload_button.on_click(self._on_reload)
        self.numeric_only.observe(self._on_numeric_filter, names="value")
        self.show_table_button.on_click(self._show_table)
        self.calculate_button.on_click(self._calculate_statistics)

        # Biểu đồ chuyên đề
        self.c1_btn.on_click(lambda b: self._draw_chart_1())
        self.c1_year_range.observe(lambda c: self._draw_chart_1(), names="value")
        self.c1_show_spans.observe(lambda c: self._draw_chart_1(), names="value")
        self.c1_target_inf.observe(lambda c: self._draw_chart_1(), names="value")

        self.c2_btn.on_click(lambda b: self._draw_chart_2())
        self.c2_period.observe(lambda c: self._draw_chart_2(), names="value")
        self.c2_max_lag.observe(lambda c: self._draw_chart_2(), names="value")

        self.c3_btn.on_click(lambda b: self._draw_chart_3())
        self.c3_type.observe(lambda c: self._draw_chart_3(), names="value")
        self.c3_cmap.observe(lambda c: self._draw_chart_3(), names="value")

        self.c4_btn.on_click(lambda b: self._draw_chart_4())
        self.c4_gdp_thresh.observe(lambda c: self._draw_chart_4(), names="value")
        self.c4_inf_thresh.observe(lambda c: self._draw_chart_4(), names="value")
        self.c4_labels.observe(lambda c: self._draw_chart_4(), names="value")

        # Biểu đồ tùy biến
        self.plot_button.on_click(self._draw_generic_chart)
        self.chart_type.observe(self._update_chart_controls, names="value")

    def _data_controls(self):
        return [
            self.column_selector,
            self.numeric_only,
            self.table_size,
            self.show_index,
            self.show_table_button,
            self.statistic_selector,
            self.calculate_button,
            self.chart_type,
            self.x_column,
            self.y_column,
            self.bins,
            self.figure_width,
            self.figure_height,
            self.plot_button,
        ]

    def _set_data_controls(self, enabled: bool) -> None:
        for control in self._data_controls():
            control.disabled = not enabled
        self.reload_button.disabled = not bool(self.upload.value)

    @staticmethod
    def _extract_uploaded_file(upload_value):
        """Tương thích cấu trúc FileUpload của ipywidgets 7 và 8."""
        if not upload_value:
            return None, None
        if isinstance(upload_value, dict):
            name = next(iter(upload_value))
            info = upload_value[name]
            return name, bytes(info["content"])
        first = upload_value[0]
        if hasattr(first, "content"):
            name = getattr(first, "name", "uploaded.csv")
            content = bytes(first.content)
            return name, content
        return first.get("name", "uploaded.csv"), bytes(first["content"])

    @staticmethod
    def _read_csv_bytes(content: bytes, separator: str, decimal: str):
        errors = []
        for encoding in ["utf-8-sig", "utf-8", "cp1258", "latin1"]:
            try:
                options = dict(encoding=encoding, decimal=decimal)
                if separator == "auto":
                    options.update(sep=None, engine="python")
                else:
                    options.update(sep=separator)
                return pd.read_csv(io.BytesIO(content), **options)
            except (UnicodeDecodeError, pd.errors.ParserError) as error:
                errors.append(error)
        raise ValueError("Không đọc được CSV; kiểm tra mã hóa và dấu phân cách.")

    def _prepare_macro_data(self) -> None:
        """Chuẩn bị dữ liệu chuỗi GDP, Lạm phát và giao thoa cho các biểu đồ chuyên đề."""
        if self.df is None:
            return

        # Kiểm tra xem DataFrame hiện tại có đủ cột vĩ mô không
        cols = self.df.columns
        has_gdp = "Tang_truong_%" in cols or any("tang_truong" in c.lower() or "gdp" in c.lower() for c in cols)
        has_inf = "Lam_phat_%" in cols or any("lam_phat" in c.lower() or "inflation" in c.lower() for c in cols)

        if has_gdp and "Nam" in cols:
            gdp_col = "Tang_truong_%" if "Tang_truong_%" in cols else [c for c in cols if "gdp" in c.lower() or "tang_truong" in c.lower()][0]
            self.gdp_df = self.df[["Nam", gdp_col]].dropna().rename(columns={gdp_col: "Tang_truong_%"}).sort_values("Nam").reset_index(drop=True)
            self.gdp_df["Tang_truong_%"] = pd.to_numeric(self.gdp_df["Tang_truong_%"], errors="coerce")

        if has_inf and "Nam" in cols:
            inf_col = "Lam_phat_%" if "Lam_phat_%" in cols else [c for c in cols if "lam_phat" in c.lower() or "inflation" in c.lower()][0]
            self.inf_df = self.df[["Nam", inf_col]].dropna().rename(columns={inf_col: "Lam_phat_%"}).sort_values("Nam").reset_index(drop=True)
            self.inf_df["Lam_phat_%"] = pd.to_numeric(self.inf_df["Lam_phat_%"], errors="coerce")

        # Nếu tệp tải lên chưa đủ, nạp bổ sung từ file gốc
        if self.gdp_df is None or len(self.gdp_df) < 10:
            candidates = [
                "vietnam_gdp_growth_1985_2024.csv",
                "vietnam_gdp_growth_1985_2024 copy.csv",
                "../vietnam_gdp_growth_1985_2024.csv",
                "../vietnam_gdp_growth_1985_2024 copy.csv",
            ]
            for cand in candidates:
                if os.path.exists(cand):
                    self.gdp_df = pd.read_csv(cand)
                    break

        if self.inf_df is None or len(self.inf_df) < 10:
            candidates = ["vietnam_inflation_1996_2024.csv", "../vietnam_inflation_1996_2024.csv"]
            for cand in candidates:
                if os.path.exists(cand):
                    self.inf_df = pd.read_csv(cand)
                    break

        if self.gdp_df is not None and self.inf_df is not None:
            self.overlap_df = pd.merge(self.gdp_df, self.inf_df, on="Nam", how="inner").sort_values("Nam").reset_index(drop=True)
            self.overlap_df["Tang_truong_%"] = pd.to_numeric(self.overlap_df["Tang_truong_%"], errors="coerce")
            self.overlap_df["Lam_phat_%"] = pd.to_numeric(self.overlap_df["Lam_phat_%"], errors="coerce")

            def assign_period(year: int) -> str:
                if year <= 1995:
                    return "1985–1995 (Đổi Mới)"
                if year <= 2003:
                    return "1996–2003 (Hậu khủng hoảng CA)"
                if year <= 2011:
                    return "2004–2011 (Tăng nóng & Bất ổn)"
                if year <= 2019:
                    return "2012–2019 (Ổn định vĩ mô)"
                return "2020–2024 (COVID-19 & Phục hồi)"

            self.overlap_df["Giai_doan"] = self.overlap_df["Nam"].apply(assign_period)

    def _render_all_views(self) -> None:
        """Cập nhật hiển thị toàn bộ bảng và biểu đồ ngay khi có dữ liệu."""
        self._show_table(None)
        self._calculate_statistics(None)
        self._draw_chart_1()
        self._draw_chart_2()
        self._draw_chart_3()
        self._draw_chart_4()
        self._draw_generic_chart(None)

    def _load_from_path(self, path: Path | str) -> None:
        p = Path(path)
        if not p.exists():
            self._show_error(f"Tệp không tồn tại: {p.name}")
            return
        with p.open("rb") as f:
            content = f.read()
        self._load_file_content(p.name, content)

    def _on_load_sample(self, button) -> None:
        self._init_default_data()

    def _on_upload(self, change) -> None:
        self._load_uploaded_file()

    def _on_reload(self, button) -> None:
        self._load_uploaded_file()

    def _load_uploaded_file(self) -> None:
        name, content = self._extract_uploaded_file(self.upload.value)
        self.reload_button.disabled = content is None
        if content is None:
            return
        self._load_file_content(name, content)
        self._prepare_macro_data()
        self._render_all_views()

    def _load_file_content(self, name: str, content: bytes) -> None:
        if len(content) > self.MAX_FILE_SIZE:
            self._show_error("File vượt giới hạn 15 MB.")
            return
        try:
            df = self._read_csv_bytes(content, self.separator.value, self.decimal.value)
        except Exception as error:
            self._show_error(str(error))
            return
        if df.empty:
            self._show_error("File không chứa dữ liệu.")
            return
        if len(df) > self.MAX_ROWS:
            self._show_error(f"File vượt giới hạn {self.MAX_ROWS:,} dòng.")
            return
        if df.shape[1] > self.MAX_COLUMNS:
            self._show_error(f"File vượt giới hạn {self.MAX_COLUMNS} cột.")
            return
        self.df, self.file_name = df, name
        self.status.value = (
            "<span style='color:#15803d'><b>Đã nạp thành công:</b> "
            f"<code>{name}</code> | {df.shape[0]:,} dòng | {df.shape[1]:,} cột</span>"
        )
        self._set_data_controls(True)
        self._refresh_column_controls()
        self._show_data_summary()

    def _show_error(self, message: str) -> None:
        self.df = None
        self.status.value = (
            "<span style='color:#b91c1c'><b>Lỗi:</b> " + message + "</span>"
        )
        self._set_data_controls(False)

    def _refresh_column_controls(self) -> None:
        if self.df is None:
            return
        all_columns = list(self.df.columns)
        numeric_columns = list(self.df.select_dtypes(include=np.number).columns)
        shown = numeric_columns if self.numeric_only.value else all_columns
        self.column_selector.options = shown
        self.column_selector.value = tuple(shown[:min(6, len(shown))])
        self.x_column.options = all_columns
        self.y_column.options = numeric_columns or all_columns

        # Mặc định chọn các cột phù hợp
        if "Nam" in all_columns:
            self.x_column.value = "Nam"
        elif all_columns:
            self.x_column.value = all_columns[0]

        if "Tang_truong_%" in self.y_column.options:
            self.y_column.value = "Tang_truong_%"
        elif self.y_column.options:
            self.y_column.value = self.y_column.options[0]

        self._update_chart_controls()

    def _on_numeric_filter(self, change) -> None:
        self._refresh_column_controls()

    def _show_data_summary(self) -> None:
        summary = pd.DataFrame({
            "Kiểu dữ liệu": self.df.dtypes.astype(str),
            "Số hợp lệ": self.df.notna().sum(),
            "Số thiếu": self.df.isna().sum(),
            "Số phân biệt": self.df.nunique(dropna=True),
        })
        with self.summary_output:
            clear_output(wait=True)
            display(HTML("<h5 style='margin-top:10px'>Cấu trúc tệp dữ liệu:</h5>"))
            display(summary)

    def _selected_columns(self):
        if self.df is None:
            return []
        return list(self.column_selector.value) or list(self.df.columns)

    def _show_table(self, button) -> None:
        if self.df is None:
            return
        table = self.df.loc[:, self._selected_columns()].head(self.table_size.value)
        with self.table_output:
            clear_output(wait=True)
            display(HTML(f"<h5>Hiển thị {len(table)} dòng đầu tiên:</h5>"))
            if self.show_index.value:
                display(table)
            else:
                display(HTML(table.to_html(index=False, escape=True)))

    @staticmethod
    def _column_statistic(series: pd.Series, statistic: str):
        if statistic == "count":
            return series.count()
        if statistic == "missing":
            return series.isna().sum()
        if statistic == "nunique":
            return series.nunique(dropna=True)
        numeric = pd.to_numeric(series, errors="coerce")
        if numeric.notna().sum() == 0:
            return np.nan
        functions = {
            "mean": numeric.mean,
            "std": numeric.std,
            "min": numeric.min,
            "q1": lambda: numeric.quantile(0.25),
            "median": numeric.median,
            "q3": lambda: numeric.quantile(0.75),
            "max": numeric.max,
        }
        return functions[statistic]()

    def _calculate_statistics(self, button) -> None:
        if self.df is None:
            return
        statistics = list(self.statistic_selector.value)
        if not statistics:
            with self.statistics_output:
                clear_output(wait=True)
                print("Vui lòng chọn ít nhất một chỉ số thống kê.")
            return
        labels = {value: label.split("(")[0].strip() for label, value in self.statistic_selector.options}
        columns = self._selected_columns()
        result = pd.DataFrame(index=columns)
        for statistic in statistics:
            result[labels[statistic]] = [
                self._column_statistic(self.df[column], statistic)
                for column in columns
            ]
        result.index.name = "Chỉ số / Biến"
        with self.statistics_output:
            clear_output(wait=True)
            display(HTML("<h5>Bảng kết quả thống kê mô tả:</h5>"))
            display(result.round(4))

    def _update_chart_controls(self, change=None) -> None:
        chart = self.chart_type.value
        self.bins.layout.display = "" if chart == "hist" else "none"
        self.x_column.disabled = chart in {"hist", "box"}

    def _numeric_values(self, column):
        return pd.to_numeric(self.df[column], errors="coerce").dropna()

    def _draw_generic_chart(self, button) -> None:
        if self.df is None:
            return
        chart, x_col, y_col = (
            self.chart_type.value,
            self.x_column.value,
            self.y_column.value,
        )
        with self.chart_output:
            clear_output(wait=True)
            try:
                fig, ax = plt.subplots(figsize=(self.figure_width.value, self.figure_height.value))
                if chart == "hist":
                    ax.hist(
                        self._numeric_values(y_col),
                        bins=self.bins.value,
                        edgecolor="black",
                        alpha=0.75,
                        color="#3b82f6",
                    )
                    ax.set(xlabel=y_col, ylabel="Tần số", title=f"Histogram phân phối của biến {y_col}")
                elif chart == "box":
                    ax.boxplot(self._numeric_values(y_col), tick_labels=[y_col])
                    ax.set(ylabel="Giá trị", title=f"Boxplot phân vị của biến {y_col}")
                elif chart in {"scatter", "line"}:
                    data = self.df[[x_col, y_col]].copy()
                    data[y_col] = pd.to_numeric(data[y_col], errors="coerce")
                    data = data.dropna()
                    if chart == "scatter":
                        ax.scatter(data[x_col], data[y_col], alpha=0.75, color="#2563eb", s=55)
                    else:
                        ax.plot(data[x_col], data[y_col], marker="o", markersize=4, color="#1d4ed8", linewidth=1.8)
                    ax.set(xlabel=x_col, ylabel=y_col, title=f"Biểu đồ quan hệ: {y_col} theo {x_col}")
                else:
                    data = self.df[[x_col, y_col]].copy()
                    data[y_col] = pd.to_numeric(data[y_col], errors="coerce")
                    grouped = data.dropna().groupby(x_col)[y_col].mean().head(30)
                    grouped.plot(kind="bar", ax=ax, color="#38bdf8", edgecolor="#0284c7")
                    ax.set(xlabel=x_col, ylabel=f"Trung bình {y_col}", title=f"Trung bình {y_col} theo từng nhóm {x_col}")
                ax.grid(alpha=0.25)
                plt.tight_layout()
                plt.show()
            except Exception as error:
                plt.close("all")
                print(f"Không thể vẽ biểu đồ: {error}")

    def _draw_chart_1(self) -> None:
        """Biểu đồ 1: Toàn cảnh GDP & Song hành Lạm phát."""
        if self.gdp_df is None or self.overlap_df is None:
            return
        with self.c1_output:
            clear_output(wait=True)
            try:
                min_yr, max_yr = self.c1_year_range.value
                sub_gdp = self.gdp_df[(self.gdp_df["Nam"] >= min_yr) & (self.gdp_df["Nam"] <= max_yr)]
                sub_ov = self.overlap_df[(self.overlap_df["Nam"] >= min_yr) & (self.overlap_df["Nam"] <= max_yr)]

                fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(13.0, 8.5))

                if self.c1_show_spans.value:
                    period_spans = [
                        (1985, 1995.5, "#e0f2fe", "1985–1995: Đổi Mới"),
                        (1995.5, 2003.5, "#fef9c3", "1996–2003: Hậu khủng hoảng CA"),
                        (2003.5, 2011.5, "#fee2e2", "2004–2011: Lạm phát cao"),
                        (2011.5, 2019.5, "#dcfce7", "2012–2019: Ổn định vĩ mô"),
                        (2019.5, 2024.5, "#f3e8ff", "2020–2024: COVID-19 & Phục hồi"),
                    ]
                    for x0, x1, bg, lbl in period_spans:
                        if x1 >= min_yr and x0 <= max_yr:
                            ax1.axvspan(max(x0, min_yr - 0.5), min(x1, max_yr + 0.5), color=bg, alpha=0.55, zorder=0)
                            ax1.text((max(x0, min_yr) + min(x1, max_yr)) / 2, 10.1, lbl, ha="center", va="top", fontsize=8.5, fontweight="bold", color="#334155")

                sns.lineplot(data=sub_gdp, x="Nam", y="Tang_truong_%", marker="o", linewidth=2.3, color="#1d4ed8", ax=ax1)
                gdp_mean = sub_gdp["Tang_truong_%"].mean()
                ax1.axhline(gdp_mean, color="#475569", linestyle="--", linewidth=1.2, label=f"Trung bình GDP: {gdp_mean:.2f}%")

                gdp_annotations = [
                    (1986, 2.8, "1986: 2.8%", (0, -16)),
                    (1995, 9.5, "Đỉnh 1995: 9.5%", (0, -16)),
                    (1999, 4.8, "1999: 4.8%", (0, -16)),
                    (2008, 5.7, "2008: 5.7%", (0, -16)),
                    (2021, 2.6, "COVID 2021: 2.6%", (-18, -16)),
                    (2022, 8.5, "Phục hồi 2022: 8.5%", (-12, 10)),
                ]
                for yr, val, txt, offset in gdp_annotations:
                    if min_yr <= yr <= max_yr:
                        ax1.annotate(txt, (yr, val), textcoords="offset points", xytext=offset, ha="center", fontsize=8.5, fontweight="bold", color="#0f172a")

                ax1.set_title("Toàn cảnh tốc độ tăng trưởng GDP Việt Nam", fontsize=12, fontweight="bold")
                ax1.set_ylabel("Tăng trưởng GDP (%)")
                ax1.set_xlabel("")
                ax1.set_xlim(min_yr - 0.5, max_yr + 0.5)
                ax1.legend(loc="lower left")

                if not sub_ov.empty:
                    long_df = sub_ov.melt(
                        id_vars=["Nam", "Giai_doan"],
                        value_vars=["Tang_truong_%", "Lam_phat_%"],
                        var_name="Chi_tieu",
                        value_name="Gia_tri_%",
                    )
                    long_df["Chi_tieu"] = long_df["Chi_tieu"].map({"Tang_truong_%": "Tăng trưởng GDP (%)", "Lam_phat_%": "Tỉ lệ lạm phát (%)"})

                    sns.lineplot(
                        data=long_df, x="Nam", y="Gia_tri_%", hue="Chi_tieu", style="Chi_tieu",
                        markers=True, dashes=False, linewidth=2.3,
                        palette={"Tăng trưởng GDP (%)": "#1d4ed8", "Tỉ lệ lạm phát (%)": "#dc2626"},
                        ax=ax2,
                    )
                    ax2.axhline(0, color="#334155", linewidth=1.0)
                    t_inf = self.c1_target_inf.value
                    ax2.axhspan(0, t_inf, color="#dcfce7", alpha=0.4, label=f"Vùng lạm phát mục tiêu (0–{t_inf:.1f}%)")

                    inf_annotations = [
                        (2000, -1.7, "Giảm phát 2000: -1.7%", (8, -15)),
                        (2008, 23.1, "Đỉnh 2008: 23.1%", (0, 8)),
                        (2011, 18.7, "Đỉnh 2011: 18.7%", (0, 8)),
                        (2015, 0.6, "2015: 0.6%", (0, -15)),
                    ]
                    for yr, val, txt, offset in inf_annotations:
                        if min_yr <= yr <= max_yr:
                            ax2.annotate(txt, (yr, val), textcoords="offset points", xytext=offset, ha="center", fontsize=8.5, fontweight="bold", color="#991b1b")

                    ax2.set_title("Tỉ lệ lạm phát trong mối liên hệ với Tăng trưởng GDP Việt Nam", fontsize=12, fontweight="bold")
                    ax2.set_xlabel("Năm")
                    ax2.set_ylabel("Phần trăm (%)")
                    ax2.set_xlim(max(1995.5, min_yr - 0.5), max_yr + 0.5)
                    ax2.legend(loc="upper right")

                plt.tight_layout()
                plt.show()
            except Exception as e:
                plt.close("all")
                print(f"Lỗi vẽ Biểu đồ 1: {e}")

    def _draw_chart_2(self) -> None:
        """Biểu đồ 2: Tương quan & Phân tích trễ (Lag)."""
        if self.overlap_df is None:
            return
        with self.c2_output:
            clear_output(wait=True)
            try:
                fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.0, 4.8))

                short_labels = {
                    "1996–2003 (Hậu khủng hoảng CA)": "1996–2003",
                    "2004–2011 (Tăng nóng & Bất ổn)": "2004–2011",
                    "2012–2019 (Ổn định vĩ mô)": "2012–2019",
                    "2020–2024 (COVID-19 & Phục hồi)": "2020–2024",
                }
                plot_ov = self.overlap_df.copy()
                plot_ov["Giai_doan_ngan"] = plot_ov["Giai_doan"].map(short_labels)

                period_choice = self.c2_period.value
                colors = {"1996–2003": "#2563eb", "2004–2011": "#dc2626", "2012–2019": "#16a34a", "2020–2024": "#9333ea"}

                if period_choice == "all":
                    for period, grp in plot_ov.groupby("Giai_doan_ngan"):
                        r_p, _ = pearsonr(grp["Tang_truong_%"], grp["Lam_phat_%"])
                        sns.regplot(
                            data=grp, x="Tang_truong_%", y="Lam_phat_%",
                            label=f"{period} (r = {r_p:+.2f})",
                            color=colors.get(period, "#475569"),
                            ci=None, scatter_kws={"s": 55, "alpha": 0.85},
                            ax=ax1,
                        )
                else:
                    grp = plot_ov[plot_ov["Giai_doan_ngan"] == period_choice]
                    r_p, _ = pearsonr(grp["Tang_truong_%"], grp["Lam_phat_%"])
                    sns.regplot(
                        data=grp, x="Tang_truong_%", y="Lam_phat_%",
                        label=f"{period_choice} (r = {r_p:+.2f})",
                        color=colors.get(period_choice, "#2563eb"),
                        ci=None, scatter_kws={"s": 65, "alpha": 0.9},
                        ax=ax1,
                    )
                ax1.set_title("Hồi quy GDP vs Lạm phát theo giai đoạn", fontsize=11, fontweight="bold")
                ax1.set_xlabel("Tăng trưởng GDP (%)")
                ax1.set_ylabel("Tỉ lệ lạm phát (%)")
                ax1.legend(loc="upper left", fontsize=9)

                max_l = self.c2_max_lag.value
                lags = list(range(-max_l, max_l + 1))
                lag_corrs = []
                for k in lags:
                    if k > 0:
                        s1 = self.overlap_df["Tang_truong_%"].iloc[:-k]
                        s2 = self.overlap_df["Lam_phat_%"].iloc[k:]
                    elif k < 0:
                        s1 = self.overlap_df["Tang_truong_%"].iloc[-k:]
                        s2 = self.overlap_df["Lam_phat_%"].iloc[:k]
                    else:
                        s1 = self.overlap_df["Tang_truong_%"]
                        s2 = self.overlap_df["Lam_phat_%"]
                    r_k, _ = pearsonr(s1, s2)
                    lbl = f"GDP(t) vs LP(t+{k})" if k > 0 else (f"GDP(t{k}) vs LP(t)" if k < 0 else "Cùng kỳ (k=0)")
                    lag_corrs.append({"Lag": k, "Nhan": lbl, "Pearson_r": r_k})

                lag_df = pd.DataFrame(lag_corrs)
                bar_colors = ["#dc2626" if v < 0 else "#2563eb" for v in lag_df["Pearson_r"]]
                sns.barplot(data=lag_df, x="Nhan", y="Pearson_r", hue="Nhan", palette=bar_colors, legend=False, ax=ax2)
                ax2.axhline(0, color="#334155", linewidth=1)
                for i, v in enumerate(lag_df["Pearson_r"]):
                    ax2.text(i, v + (0.015 if v >= 0 else -0.028), f"{v:+.3f}", ha="center", fontsize=8.5, fontweight="bold")
                ax2.set_title(f"Tương quan chéo theo độ trễ (1–{max_l} năm)", fontsize=11, fontweight="bold")
                ax2.set_xlabel("Quan hệ trễ thời gian")
                ax2.set_ylabel("Hệ số tương quan Pearson r")
                ax2.set_ylim(-0.4, 0.4)
                ax2.tick_params(axis="x", rotation=20)

                plt.tight_layout()
                plt.show()
            except Exception as e:
                plt.close("all")
                print(f"Lỗi vẽ Biểu đồ 2: {e}")

    def _draw_chart_3(self) -> None:
        """Biểu đồ 3: Phân phối & Bảng nhiệt chỉ số vĩ mô."""
        if self.overlap_df is None:
            return
        with self.c3_output:
            clear_output(wait=True)
            try:
                fig, axes = plt.subplots(1, 3, figsize=(16.0, 4.8))

                short_labels = {
                    "1996–2003 (Hậu khủng hoảng CA)": "1996–2003",
                    "2004–2011 (Tăng nóng & Bất ổn)": "2004–2011",
                    "2012–2019 (Ổn định vĩ mô)": "2012–2019",
                    "2020–2024 (COVID-19 & Phục hồi)": "2020–2024",
                }
                plot_ov = self.overlap_df.copy()
                plot_ov["Giai_doan_ngan"] = plot_ov["Giai_doan"].map(short_labels)
                order = ["1996–2003", "2004–2011", "2012–2019", "2020–2024"]

                c_type = self.c3_type.value
                if c_type in ("both", "box"):
                    sns.boxplot(data=plot_ov, x="Giai_doan_ngan", y="Tang_truong_%", hue="Giai_doan_ngan", order=order, palette="Blues", legend=False, ax=axes[0])
                    sns.boxplot(data=plot_ov, x="Giai_doan_ngan", y="Lam_phat_%", hue="Giai_doan_ngan", order=order, palette="Reds", legend=False, ax=axes[1])
                if c_type in ("both", "swarm"):
                    sns.swarmplot(data=plot_ov, x="Giai_doan_ngan", y="Tang_truong_%", order=order, color="#0f172a", size=5.5, ax=axes[0])
                    sns.swarmplot(data=plot_ov, x="Giai_doan_ngan", y="Lam_phat_%", order=order, color="#0f172a", size=5.5, ax=axes[1])

                axes[0].set_title("Phân phối Tăng trưởng GDP", fontsize=11, fontweight="bold")
                axes[0].set_xlabel("Giai đoạn")
                axes[0].set_ylabel("Tăng trưởng GDP (%)")

                axes[1].axhline(4.0, color="#16a34a", linestyle="--", linewidth=1.2, label="Ngưỡng 4%")
                axes[1].set_title("Phân phối Lạm phát", fontsize=11, fontweight="bold")
                axes[1].set_xlabel("Giai đoạn")
                axes[1].set_ylabel("Tỉ lệ lạm phát (%)")
                axes[1].legend(loc="upper right")

                period_summary = (
                    plot_ov.groupby("Giai_doan_ngan", observed=True)[["Tang_truong_%", "Lam_phat_%"]]
                    .agg(["mean", "std"])
                    .loc[order]
                )
                period_summary.columns = ["GDP TB (%)", "GDP Std", "Lạm phát TB (%)", "Lạm phát Std"]
                sns.heatmap(period_summary, annot=True, fmt=".2f", cmap=self.c3_cmap.value, linewidths=0.5, ax=axes[2])
                axes[2].set_title("Bảng nhiệt chỉ số vĩ mô theo giai đoạn", fontsize=11, fontweight="bold")
                axes[2].set_ylabel("")

                plt.tight_layout()
                plt.show()
                display(HTML("<b>Bảng thống kê Mean & Độ lệch chuẩn (Std) theo giai đoạn:</b>"))
                display(period_summary.round(2))
            except Exception as e:
                plt.close("all")
                print(f"Lỗi vẽ Biểu đồ 3: {e}")

    def _draw_chart_4(self) -> None:
        """Biểu đồ 4: Bản đồ 4 Trạng thái Kinh tế Vĩ mô."""
        if self.overlap_df is None:
            return
        with self.c4_output:
            clear_output(wait=True)
            try:
                gdp_thresh = self.c4_gdp_thresh.value
                inf_thresh = self.c4_inf_thresh.value

                def macro_regime(row) -> str:
                    high_g = row["Tang_truong_%"] >= gdp_thresh
                    low_i = row["Lam_phat_%"] <= inf_thresh
                    if high_g and low_i:
                        return "Lý tưởng (GDP cao, LP ≤ mục tiêu)"
                    if high_g and not low_i:
                        return "Tăng trưởng nóng (GDP cao, LP > mục tiêu)"
                    if not high_g and not low_i:
                        return "Bất ổn / Đình lạm (GDP thấp, LP > mục tiêu)"
                    return "Giảm tốc (GDP thấp, LP ≤ mục tiêu)"

                plot_ov = self.overlap_df.copy()
                plot_ov["Trang_thai_vi_mo"] = plot_ov.apply(macro_regime, axis=1)

                fig, ax = plt.subplots(figsize=(10.5, 5.8))
                regime_palette = {
                    "Lý tưởng (GDP cao, LP ≤ mục tiêu)": "#16a34a",
                    "Tăng trưởng nóng (GDP cao, LP > mục tiêu)": "#d97706",
                    "Bất ổn / Đình lạm (GDP thấp, LP > mục tiêu)": "#dc2626",
                    "Giảm tốc (GDP thấp, LP ≤ mục tiêu)": "#2563eb",
                }
                sns.scatterplot(
                    data=plot_ov,
                    x="Tang_truong_%",
                    y="Lam_phat_%",
                    hue="Trang_thai_vi_mo",
                    palette=regime_palette,
                    s=120,
                    edgecolor="white",
                    linewidth=1.1,
                    ax=ax,
                )
                ax.axvline(gdp_thresh, color="#334155", linestyle="--", linewidth=1.3, label=f"Ngưỡng GDP = {gdp_thresh:.2f}%")
                ax.axhline(inf_thresh, color="#059669", linestyle="-.", linewidth=1.3, label=f"Ngưỡng LP = {inf_thresh:.1f}%")

                if self.c4_labels.value:
                    custom_offsets = {
                        2002: (-26, -10),
                        2014: (6, 6),
                        2003: (6, -9),
                        2017: (-26, 5),
                        2018: (6, 5),
                        2019: (6, -8),
                    }
                    for _, r in plot_ov.iterrows():
                        yr = int(r["Nam"])
                        offset = custom_offsets.get(yr, (5, 4))
                        ax.annotate(str(yr), (r["Tang_truong_%"], r["Lam_phat_%"]), textcoords="offset points", xytext=offset, fontsize=8)

                ax.set_title("Bản đồ 4 trạng thái vĩ mô của Việt Nam (1996–2024)", fontsize=12, fontweight="bold")
                ax.set_xlabel("Tăng trưởng GDP (%)")
                ax.set_ylabel("Tỉ lệ lạm phát (%)")
                ax.legend(loc="upper right", fontsize=8.8)
                plt.tight_layout()
                plt.show()

                display(HTML("<b>Phân bố số năm theo từng trạng thái vĩ mô:</b>"))
                display(plot_ov["Trang_thai_vi_mo"].value_counts().to_frame("Số năm"))
            except Exception as e:
                plt.close("all")
                print(f"Lỗi vẽ Biểu đồ 4: {e}")

    def display(self) -> None:
        display(self.root)


def create_app() -> CsvStatisticsDashboard:
    """Khởi tạo dashboard và tự động nạp dữ liệu."""
    app = CsvStatisticsDashboard()
    app.display()
    return app
