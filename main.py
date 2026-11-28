import io
import os
from pathlib import Path
from typing import Optional, List, Dict, Any

from fastapi import FastAPI, Request, UploadFile, File, Form, Query
from fastapi.responses import HTMLResponse, StreamingResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import joblib
import numpy as np
import pandas as pd
from scipy.stats import pearsonr, spearmanr

app = FastAPI(title="Khoa học Dữ liệu & Ứng dụng Web Đa chức năng")

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
ARTIFACTS_DIR = BASE_DIR / "artifacts"

# Mount static and templates
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

# ==============================================================================
# 1. TẢI DỮ LIỆU & MÔ HÌNH TOÀN CỤC
# ==============================================================================

# Stock data
STOCK_CSV_PATH = DATA_DIR / "abc-23.csv"
raw_sessions_df: Optional[pd.DataFrame] = None
stock_df: Optional[pd.DataFrame] = None

def init_stock_data():
    global raw_sessions_df, stock_df
    if STOCK_CSV_PATH.exists():
        raw = pd.read_csv(STOCK_CSV_PATH, header=None)
        session_cols = [f"Phien_{i + 1}" for i in range(raw.shape[1])]
        raw.columns = session_cols

        initial_ref = 10000.0
        close_prices = raw[session_cols[-1]].to_numpy()
        ref_prices = np.concatenate([[initial_ref], close_prices[:-1]])

        daily = pd.DataFrame({
            "Ngay": np.arange(1, len(raw) + 1),
            "Tham_chieu": ref_prices,
            "Gia_san": np.round(0.9 * ref_prices, 1),
            "Gia_tran": np.round(1.1 * ref_prices, 1),
            "Mo_cua": raw[session_cols[0]],
            "Cao_nhat": raw.max(axis=1),
            "Thap_nhat": raw.min(axis=1),
            "Dong_cua": close_prices,
            "Gia_TB": np.round(raw.mean(axis=1), 1),
            "Do_lech_chuan": np.round(raw.std(axis=1), 2),
        })

        daily["Bien_dong_gia"] = daily["Dong_cua"] - daily["Tham_chieu"]
        daily["Bien_dong_%"] = np.round((daily["Bien_dong_gia"] / daily["Tham_chieu"]) * 100.0, 2)
        daily["Bien_do_%"] = np.round(((daily["Cao_nhat"] - daily["Thap_nhat"]) / daily["Tham_chieu"]) * 100.0, 2)

        def classify_status(pct: float) -> str:
            if pct >= 9.99:
                return "Tăng trần"
            if pct <= -9.99:
                return "Giảm sàn"
            if pct > 0.01:
                return "Tăng"
            if pct < -0.01:
                return "Giảm"
            return "Đứng giá"

        daily["Trang_thai"] = daily["Bien_dong_%"].apply(classify_status)
        raw_sessions_df = raw
        stock_df = daily

# Health Model
HEALTH_MODEL_PATH = ARTIFACTS_DIR / "health_regression.joblib"
health_model_artifact: Optional[Dict[str, Any]] = None
health_df: Optional[pd.DataFrame] = None

def init_health_data():
    global health_model_artifact, health_df
    if HEALTH_MODEL_PATH.exists():
        try:
            health_model_artifact = joblib.load(HEALTH_MODEL_PATH)
        except Exception as e:
            print(f"Warning: Could not load joblib model ({e}), using formula fallback.")
            health_model_artifact = None
    health_csv = DATA_DIR / "health.csv"
    if health_csv.exists():
        health_df = pd.read_csv(health_csv)

# Macro Data
MACRO_CSV_PATH = DATA_DIR / "vietnam_gdp_inflation_1985_2024.csv"
macro_df: Optional[pd.DataFrame] = None

def init_macro_data():
    global macro_df
    if MACRO_CSV_PATH.exists():
        macro_df = pd.read_csv(MACRO_CSV_PATH)

init_stock_data()
init_health_data()
init_macro_data()

# ==============================================================================
# ROUTE CHÍNH
# ==============================================================================

@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "stock_count": len(stock_df) if stock_df is not None else 0,
            "has_health_model": health_model_artifact is not None,
            "macro_count": len(macro_df) if macro_df is not None else 0,
        },
    )

@app.get("/health")
async def health_check():
    return {"status": "ok", "app": "Unified 4-Tab Web Application"}

# ==============================================================================
# TAB 2: CỔ PHIẾU ABC-23 API
# ==============================================================================

@app.get("/api/stock/data")
async def get_stock_data(
    day_min: int = Query(1, ge=1),
    day_max: int = Query(365, le=365),
    price_min: float = Query(0.0),
    price_max: float = Query(100000.0),
    status: str = Query("Tất cả"),
    ma_window: int = Query(14, ge=2, le=50),
    inspect_day: int = Query(2, ge=1, le=365),
):
    if stock_df is None or raw_sessions_df is None:
        return JSONResponse({"error": "Dữ liệu cổ phiếu chưa sẵn sàng"}, status_code=500)

    # Lọc dữ liệu
    mask = (
        stock_df["Ngay"].between(day_min, day_max)
        & stock_df["Dong_cua"].between(price_min, price_max)
    )
    if status == "Tăng giá (gồm trần)":
        mask &= stock_df["Bien_dong_%"] > 0.01
    elif status == "Giảm giá (gồm sàn)":
        mask &= stock_df["Bien_dong_%"] < -0.01
    elif status != "Tất cả":
        mask &= stock_df["Trang_thai"] == status

    fdf = stock_df.loc[mask].copy()

    # Tính đường Moving Average (MA) trên toàn bộ dữ liệu gốc để không đứt gãy
    full_ma = stock_df["Dong_cua"].rolling(window=ma_window, min_periods=1).mean().round(1)
    fdf["MA"] = full_ma.loc[fdf.index]

    # Tính KPI
    if fdf.empty:
        kpis = {
            "total_days": 0,
            "end_price": 0,
            "period_return": 0,
            "max_price": 0,
            "min_price": 0,
            "mean_price": 0,
            "volatility_std": 0,
            "count_up": 0,
            "count_down": 0,
            "count_flat": 0,
            "count_ceiling": 0,
            "count_floor": 0,
        }
    else:
        start_p = float(fdf["Mo_cua"].iloc[0])
        end_p = float(fdf["Dong_cua"].iloc[-1])
        period_ret = round(((end_p - start_p) / start_p) * 100.0, 2)
        kpis = {
            "total_days": int(len(fdf)),
            "end_price": end_p,
            "period_return": period_ret,
            "max_price": float(fdf["Cao_nhat"].max()),
            "min_price": float(fdf["Thap_nhat"].min()),
            "mean_price": round(float(fdf["Dong_cua"].mean()), 1),
            "volatility_std": round(float(fdf["Bien_dong_%"].std()), 2) if len(fdf) > 1 else 0.0,
            "count_up": int((fdf["Bien_dong_%"] > 0.01).sum()),
            "count_down": int((fdf["Bien_dong_%"] < -0.01).sum()),
            "count_flat": int((fdf["Bien_dong_%"].abs() <= 0.01).sum()),
            "count_ceiling": int((fdf["Trang_thai"] == "Tăng trần").sum()),
            "count_floor": int((fdf["Trang_thai"] == "Giảm sàn").sum()),
        }

    # Dữ liệu 7 phiên trong ngày đã chọn
    inspect_idx = inspect_day - 1
    session_data = []
    if 0 <= inspect_idx < len(raw_sessions_df):
        session_data = raw_sessions_df.iloc[inspect_idx].tolist()

    # Dữ liệu phân phối biến động % (histogram bins)
    returns = fdf["Bien_dong_%"].tolist() if not fdf.empty else []

    # Bảng dữ liệu (trả về 50 dòng đầu của bộ lọc)
    table_records = fdf.head(60).to_dict(orient="records")

    return {
        "kpis": kpis,
        "chart": {
            "days": fdf["Ngay"].tolist(),
            "close": fdf["Dong_cua"].tolist(),
            "open": fdf["Mo_cua"].tolist(),
            "high": fdf["Cao_nhat"].tolist(),
            "low": fdf["Thap_nhat"].tolist(),
            "ma": fdf["MA"].tolist(),
            "ref": fdf["Tham_chieu"].tolist(),
            "ceiling": fdf["Gia_tran"].tolist(),
            "floor": fdf["Gia_san"].tolist(),
            "returns": returns,
        },
        "inspect_day": inspect_day,
        "session_data": session_data,
        "table": table_records,
        "total_filtered": len(fdf),
    }

@app.get("/api/stock/export")
async def export_stock_csv(
    day_min: int = 1,
    day_max: int = 365,
    price_min: float = 0.0,
    price_max: float = 100000.0,
    status: str = "Tất cả",
):
    if stock_df is None:
        return JSONResponse({"error": "No stock data"}, status_code=500)

    mask = (
        stock_df["Ngay"].between(day_min, day_max)
        & stock_df["Dong_cua"].between(price_min, price_max)
    )
    if status == "Tăng giá (gồm trần)":
        mask &= stock_df["Bien_dong_%"] > 0.01
    elif status == "Giảm giá (gồm sàn)":
        mask &= stock_df["Bien_dong_%"] < -0.01
    elif status != "Tất cả":
        mask &= stock_df["Trang_thai"] == status

    fdf = stock_df.loc[mask]
    stream = io.StringIO()
    fdf.to_csv(stream, index=False)
    stream.seek(0)

    response = StreamingResponse(iter([stream.getvalue()]), media_type="text/csv")
    response.headers["Content-Disposition"] = "attachment; filename=abc_stock_filtered.csv"
    return response

# ==============================================================================
# TAB 3: HỒI QUY SỨC KHỎE & CHOLESTEROL API
# ==============================================================================

def compute_bmi(height_cm: float, weight_kg: float) -> float:
    height_m = height_cm / 100.0
    return weight_kg / (height_m ** 2)

def classify_bmi(bmi: float) -> tuple[str, str, str, str]:
    if bmi < 18.5:
        return (
            "Thiếu cân (Underweight)",
            "Thấp (Low)",
            "#0284c7",
            "Cần bổ sung dinh dưỡng cân đối và tập luyện tăng khối cơ.",
        )
    if bmi < 25.0:
        return (
            "Bình thường (Normal)",
            "Trung bình (Average)",
            "#16a34a",
            "Thể trạng lý tưởng! Tiếp tục duy trì chế độ ăn lành mạnh và thể dục đều đặn.",
        )
    if bmi < 30.0:
        return (
            "Thừa cân (Overweight)",
            "Tăng nhẹ (Mildly increased)",
            "#d97706",
            "Nên kiểm soát lượng đường bột, giảm mỡ bão hòa và tăng vận động thể thao.",
        )
    if bmi < 35.0:
        return (
            "Béo phì độ I (Obese I)",
            "Trung bình - Cao (Moderate)",
            "#ea580c",
            "Cần tham khảo ý kiến chuyên gia dinh dưỡng để xây dựng lộ trình giảm cân an toàn.",
        )
    if bmi < 40.0:
        return (
            "Béo phì độ II (Obese II)",
            "Nghiêm trọng (Severe)",
            "#dc2626",
            "Nguy cơ cao về bệnh tim mạch và huyết áp; cần can thiệp y tế và giám sát chặt chẽ.",
        )
    return (
        "Béo phì độ III (Obese III)",
        "Rất nghiêm trọng (Very Severe)",
        "#991b1b",
        "Nguy cơ sức khỏe rất cao, cần phác đồ điều trị y tế chuyên sâu ngay lập tức.",
    )

@app.post("/api/health/bmi")
async def api_bmi(height: float = Form(...), weight: float = Form(...)):
    bmi = compute_bmi(height, weight)
    cat, risk, color, advice = classify_bmi(bmi)
    pos_pct = min(max((bmi - 12.0) / (45.0 - 12.0) * 100.0, 0.0), 100.0)
    return {
        "height": height,
        "weight": weight,
        "bmi": round(bmi, 2),
        "category": cat,
        "risk": risk,
        "color": color,
        "advice": advice,
        "gauge_pct": round(pos_pct, 1),
    }

@app.post("/api/health/predict")
async def api_predict_chol(
    height: float = Form(...),
    weight: float = Form(...),
    age: float = Form(...),
):
    bmi = compute_bmi(height, weight)
    cat, risk, color, advice = classify_bmi(bmi)

    if health_model_artifact is None:
        # Fallback formula: chol = 0.4555 + 0.0541*age + 0.0334*bmi
        pred_chol = 0.4555 + (0.0541 * age) + (0.0334 * bmi)
        metrics = {"r2": 0.8815, "rmse": 0.2806, "mae": 0.22}
        data_range = {"age_min": 20, "age_max": 63, "bmi_min": 19.8, "bmi_max": 26.7}
        eq = "chol = 0.4555 + (0.0541 * age) + (0.0334 * bmi)"
    else:
        model = health_model_artifact["model"]
        feature_names = health_model_artifact["feature_names"]
        input_df = pd.DataFrame([[age, bmi]], columns=feature_names)
        raw_pred = float(model.predict(input_df)[0])
        pred_chol = max(raw_pred, 0.0)
        metrics = health_model_artifact.get("metrics", {})
        data_range = health_model_artifact.get(
            "data_range", {"age_min": 20, "age_max": 63, "bmi_min": 19.8, "bmi_max": 26.7}
        )
        eq = health_model_artifact.get("equations", {}).get(
            "both", "chol = 0.4555 + (0.0541 * age) + (0.0334 * bmi)"
        )

    # Ngoại suy
    in_range_age = (data_range["age_min"] <= age <= data_range["age_max"])
    in_range_bmi = (data_range["bmi_min"] <= bmi <= data_range["bmi_max"])
    is_extrapolation = not (in_range_age and in_range_bmi)

    extrap_note = ""
    if is_extrapolation:
        extrap_note = (
            f"Giá trị nhập (Tuổi: {int(age)}, BMI: {bmi:.1f}) nằm ngoài khoảng quan sát của mẫu huấn luyện "
            f"(Tuổi: {int(data_range['age_min'])}–{int(data_range['age_max'])}, "
            f"BMI: {data_range['bmi_min']:.1f}–{data_range['bmi_max']:.1f}). "
            "Dự đoán ngoại suy có thể có độ lệch lớn hơn bình thường."
        )

    return {
        "height": height,
        "weight": weight,
        "age": age,
        "bmi": round(bmi, 2),
        "bmi_category": cat,
        "bmi_color": color,
        "predicted_chol": round(pred_chol, 3),
        "equation": eq,
        "r2": round(metrics.get("r2", 0.8815), 4),
        "rmse": round(metrics.get("rmse", 0.2806), 4),
        "is_extrapolation": is_extrapolation,
        "extrapolation_note": extrap_note,
        "data_range": data_range,
    }

@app.get("/api/health/dataset")
async def api_health_dataset():
    if health_df is None:
        return JSONResponse({"error": "No health dataset found"}, status_code=500)

    corr = health_df.corr().round(4).to_dict()
    records = health_df.to_dict(orient="records")

    return {
        "records": records,
        "correlation": corr,
        "summary": health_df.describe().round(2).to_dict(),
    }

# ==============================================================================
# TAB 4: KINH TẾ VĨ MÔ GDP & LẠM PHÁT VIỆT NAM API
# ==============================================================================

@app.get("/api/macro/data")
async def get_macro_data(
    gdp_thresh: float = Query(6.5),
    inf_thresh: float = Query(5.0),
):
    if macro_df is None:
        return JSONResponse({"error": "No macro data found"}, status_code=500)

    df = macro_df.copy()
    overlap = df.dropna(subset=["Tang_truong_%", "Lam_phat_%"]).copy()

    # Tương quan Pearson & Spearman
    p_corr, p_val = pearsonr(overlap["Tang_truong_%"], overlap["Lam_phat_%"])
    s_corr, s_val = spearmanr(overlap["Tang_truong_%"], overlap["Lam_phat_%"])

    # Đường xu hướng hồi quy tuyến tính
    slope, intercept = np.polyfit(overlap["Tang_truong_%"], overlap["Lam_phat_%"], 1)

    # 4 Trạng thái vĩ mô
    def macro_regime(row):
        high_g = row["Tang_truong_%"] >= gdp_thresh
        low_i = row["Lam_phat_%"] <= inf_thresh
        if high_g and low_i:
            return "Lý tưởng (GDP cao, LP ≤ mục tiêu)"
        if high_g and not low_i:
            return "Tăng trưởng nóng (GDP cao, LP > mục tiêu)"
        if not high_g and not low_i:
            return "Bất ổn / Đình lạm (GDP thấp, LP > mục tiêu)"
        return "Giảm tốc (GDP thấp, LP ≤ mục tiêu)"

    overlap["Trang_thai_vi_mo"] = overlap.apply(macro_regime, axis=1)
    regime_counts = overlap["Trang_thai_vi_mo"].value_counts().to_dict()

    # Thống kê theo giai đoạn
    period_stats = (
        overlap.groupby("Giai_doan")[["Tang_truong_%", "Lam_phat_%"]]
        .agg(["mean", "std"])
        .round(2)
        .to_dict()
    )

    # Mốc lịch sử nổi bật
    milestones = [
        {"year": 1986, "gdp": 2.8, "inf": None, "note": "Bắt đầu Đổi Mới"},
        {"year": 1995, "gdp": 9.5, "inf": None, "note": "Bình thường hóa quan hệ VN-Hoa Kỳ"},
        {"year": 1997, "gdp": 8.2, "inf": 3.6, "note": "Khủng hoảng tài chính châu Á"},
        {"year": 2007, "gdp": 7.1, "inf": 8.3, "note": "Gia nhập WTO"},
        {"year": 2008, "gdp": 5.7, "inf": 23.1, "note": "Khủng hoảng toàn cầu, Đỉnh Lạm phát 23.1%"},
        {"year": 2011, "gdp": 6.4, "inf": 18.7, "note": "Lạm phát tăng vọt (18.7%), Nghị quyết 11 kiềm chế"},
        {"year": 2015, "gdp": 7.0, "inf": 0.6, "note": "Lạm phát chạm đáy thấp nhất (0.6%)"},
        {"year": 2020, "gdp": 2.9, "inf": 3.2, "note": "Đại dịch COVID-19 bùng phát"},
        {"year": 2022, "gdp": 8.5, "inf": 3.2, "note": "Phục hồi ấn tượng sau đại dịch (8.5%)"},
        {"year": 2024, "gdp": 7.1, "inf": 3.6, "note": "Tăng trưởng bền vững, lạm phát ổn định"},
    ]

    return {
        "overview": {
            "total_years": len(df),
            "overlap_years": len(overlap),
            "gdp_mean": round(float(df["Tang_truong_%"].mean()), 2),
            "gdp_std": round(float(df["Tang_truong_%"].std()), 2),
            "gdp_min": round(float(df["Tang_truong_%"].min()), 2),
            "gdp_max": round(float(df["Tang_truong_%"].max()), 2),
            "inf_mean": round(float(overlap["Lam_phat_%"].mean()), 2),
            "inf_std": round(float(overlap["Lam_phat_%"].std()), 2),
            "inf_min": round(float(overlap["Lam_phat_%"].min()), 2),
            "inf_max": round(float(overlap["Lam_phat_%"].max()), 2),
            "pearson_r": round(float(p_corr), 4),
            "pearson_p": round(float(p_val), 5),
            "spearman_rho": round(float(s_corr), 4),
            "spearman_p": round(float(s_val), 5),
            "regression_slope": round(float(slope), 4),
            "regression_intercept": round(float(intercept), 4),
        },
        "series": {
            "years": df["Nam"].tolist(),
            "gdp": [round(x, 2) if pd.notnull(x) else None for x in df["Tang_truong_%"]],
            "inflation": [round(x, 2) if pd.notnull(x) else None for x in df["Lam_phat_%"]],
            "periods": df["Giai_doan"].tolist(),
        },
        "overlap_scatter": [
            {
                "year": int(r["Nam"]),
                "gdp": round(float(r["Tang_truong_%"]), 2),
                "inf": round(float(r["Lam_phat_%"]), 2),
                "regime": r["Trang_thai_vi_mo"],
                "period": r["Giai_doan"],
            }
            for _, r in overlap.iterrows()
        ],
        "regime_counts": regime_counts,
        "milestones": milestones,
        "table_data": df.fillna("-").to_dict(orient="records"),
    }

@app.post("/api/macro/upload")
async def upload_csv_file(file: UploadFile = File(...)):
    try:
        contents = await file.read()
        df = pd.read_csv(io.BytesIO(contents))
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        summary = df.describe().round(3).to_dict()
        corr = df[numeric_cols].corr().round(4).to_dict() if len(numeric_cols) > 1 else {}
        records = df.head(100).fillna("").to_dict(orient="records")

        return {
            "filename": file.filename,
            "shape": df.shape,
            "columns": df.columns.tolist(),
            "numeric_columns": numeric_cols,
            "summary": summary,
            "correlation": corr,
            "records": records,
        }
    except Exception as e:
        return JSONResponse({"error": f"Lỗi đọc file CSV: {str(e)}"}, status_code=400)

if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run("main:app", host="0.0.0.0", port=port, reload=True)
