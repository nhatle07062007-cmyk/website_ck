// ==============================================================================
// CỔNG THỰC HÀNH PYTHON NÂNG CAO - JAVASCRIPT ĐIỀU KHIỂN 4 TAB
// ==============================================================================

document.addEventListener("DOMContentLoaded", function () {
    initBrownianSimulation();
    initStockDashboard();
    initHealthRegression();
    initMacroDashboard();
});

// ==============================================================================
// 1. TAB 1: MÔ PHỎNG CHUYỂN ĐỘNG BROWN (BROWNIAN MOTION)
// ==============================================================================

function initBrownianSimulation() {
    const canvas = document.getElementById("brownianCanvas");
    if (!canvas) return;
    const ctx = canvas.getContext("2d");

    let isRunning = true;
    let animFrameId = null;
    let particles = [];
    let collisionCount = 0;
    let totalDistance = 0;
    let frameCounter = 0;
    let trail = [];
    const maxTrailLength = 300;
    let msdChart = null;

    const ctxMsd = document.getElementById("brownianMsdChart")?.getContext("2d");
    if (ctxMsd) {
        msdChart = new Chart(ctxMsd, {
            type: "line",
            data: {
                labels: [0],
                datasets: [{
                    label: "Bình phương độ dịch chuyển r² (px²)",
                    data: [0],
                    borderColor: "#2563eb",
                    backgroundColor: "rgba(37, 99, 235, 0.1)",
                    borderWidth: 2,
                    pointRadius: 2,
                    fill: true,
                    tension: 0.2,
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                animation: false,
                plugins: { legend: { display: false } },
                scales: {
                    x: { title: { display: true, text: "Thời gian (khung hình)", font: { size: 10 } }, ticks: { maxTicksLimit: 8, font: { size: 9 } } },
                    y: { beginAtZero: true, title: { display: true, text: "r² (px²)", font: { size: 10 } }, ticks: { font: { size: 9 } } }
                }
            }
        });
    }

    let particleCount = parseInt(document.getElementById("slider-particle-count")?.value || "80");
    let speedMultiplier = parseFloat(document.getElementById("slider-sim-speed")?.value || "1.5");
    let baseRadius = parseFloat(document.getElementById("slider-particle-radius")?.value || "4");
    let drawTrace = document.getElementById("check-trace-path")?.checked ?? true;

    function resetSimulation() {
        collisionCount = 0;
        totalDistance = 0;
        frameCounter = 0;
        trail = [];
        particles = [];
        if (msdChart) {
            msdChart.data.labels = [];
            msdChart.data.datasets[0].data = [];
            msdChart.update();
        }
        const w = canvas.width;
        const h = canvas.height;

        // Hạt mẫu số 0 (theo dõi chuyển động đặc biệt: màu đỏ cam, kích thước to hơn)
        particles.push({
            x: w / 2,
            y: h / 2,
            vx: (Math.random() - 0.5) * 3,
            vy: (Math.random() - 0.5) * 3,
            radius: baseRadius * 1.8,
            color: "#ef4444",
            isTracked: true,
        });

        // Các hạt môi trường bình thường
        for (let i = 1; i < particleCount; i++) {
            particles.push({
                x: Math.random() * (w - 20) + 10,
                y: Math.random() * (h - 20) + 10,
                vx: (Math.random() - 0.5) * 2.5,
                vy: (Math.random() - 0.5) * 2.5,
                radius: baseRadius,
                color: "#38bdf8",
                isTracked: false,
            });
        }
        updateStats();
    }

    function updateStats() {
        const lblColl = document.getElementById("lbl-collision-count");
        if (lblColl) lblColl.textContent = collisionCount;

        const kpiColl = document.getElementById("sim-kpi-collisions");
        if (kpiColl) kpiColl.textContent = collisionCount.toLocaleString("vi-VN");

        if (particles.length > 0) {
            const p0 = particles[0];
            const dx = p0.x - canvas.width / 2;
            const dy = p0.y - canvas.height / 2;
            const r2 = dx * dx + dy * dy;
            const r = Math.sqrt(r2);

            const kpiDist = document.getElementById("sim-kpi-distance");
            const kpiDisp = document.getElementById("sim-kpi-displacement");
            const kpiMsd = document.getElementById("sim-kpi-msd");
            if (kpiDist) kpiDist.textContent = Math.round(totalDistance).toLocaleString("vi-VN");
            if (kpiDisp) kpiDisp.textContent = Math.round(r).toLocaleString("vi-VN");
            if (kpiMsd) kpiMsd.textContent = Math.round(r2).toLocaleString("vi-VN");

            if (msdChart && frameCounter % 15 === 0) {
                msdChart.data.labels.push(frameCounter);
                msdChart.data.datasets[0].data.push(Math.round(r2));
                if (msdChart.data.labels.length > 60) {
                    msdChart.data.labels.shift();
                    msdChart.data.datasets[0].data.shift();
                }
                msdChart.update("none");
            }
        }
    }

    function step() {
        if (!isRunning) return;
        const w = canvas.width;
        const h = canvas.height;

        ctx.fillStyle = "#090d16";
        ctx.fillRect(0, 0, w, h);

        // Vẽ lưới toạ độ mờ nhẹ
        ctx.strokeStyle = "rgba(255, 255, 255, 0.04)";
        ctx.lineWidth = 1;
        for (let x = 40; x < w; x += 40) {
            ctx.beginPath();
            ctx.moveTo(x, 0);
            ctx.lineTo(x, h);
            ctx.stroke();
        }
        for (let y = 40; y < h; y += 40) {
            ctx.beginPath();
            ctx.moveTo(0, y);
            ctx.lineTo(w, y);
            ctx.stroke();
        }

        // Cập nhật toạ độ và va chạm
        frameCounter++;
        for (let i = 0; i < particles.length; i++) {
            const p = particles[i];
            const stepX = p.vx * speedMultiplier;
            const stepY = p.vy * speedMultiplier;
            p.x += stepX;
            p.y += stepY;
            if (p.isTracked) {
                totalDistance += Math.sqrt(stepX * stepX + stepY * stepY);
            }

            // Va chạm thành hộp (phản xạ đàn hồi hoàn hảo)
            if (p.x - p.radius <= 0) {
                p.x = p.radius;
                p.vx = -p.vx;
                collisionCount++;
            } else if (p.x + p.radius >= w) {
                p.x = w - p.radius;
                p.vx = -p.vx;
                collisionCount++;
            }

            if (p.y - p.radius <= 0) {
                p.y = p.radius;
                p.vy = -p.vy;
                collisionCount++;
            } else if (p.y + p.radius >= h) {
                p.y = h - p.radius;
                p.vy = -p.vy;
                collisionCount++;
            }

            // Va chạm nhẹ ngẫu nhiên giữa các hạt
            if (Math.random() < 0.015) {
                p.vx += (Math.random() - 0.5) * 0.8;
                p.vy += (Math.random() - 0.5) * 0.8;
                // Giới hạn vận tốc
                const spd = Math.sqrt(p.vx * p.vx + p.vy * p.vy);
                if (spd > 4) {
                    p.vx = (p.vx / spd) * 4;
                    p.vy = (p.vy / spd) * 4;
                }
            }
        }

        // Lưu vết quỹ đạo của hạt số 0
        if (particles.length > 0 && particles[0].isTracked) {
            trail.push({ x: particles[0].x, y: particles[0].y });
            if (trail.length > maxTrailLength) trail.shift();
        }

        // Vẽ vết quỹ đạo nếu được kích hoạt
        if (drawTrace && trail.length > 1) {
            ctx.strokeStyle = "rgba(239, 68, 68, 0.4)";
            ctx.lineWidth = 1.5;
            ctx.beginPath();
            ctx.moveTo(trail[0].x, trail[0].y);
            for (let i = 1; i < trail.length; i++) {
                ctx.lineTo(trail[i].x, trail[i].y);
            }
            ctx.stroke();
        }

        // Vẽ các hạt
        for (let i = 0; i < particles.length; i++) {
            const p = particles[i];
            ctx.beginPath();
            ctx.arc(p.x, p.y, p.radius, 0, Math.PI * 2);
            ctx.fillStyle = p.color;
            ctx.shadowBlur = p.isTracked ? 12 : 4;
            ctx.shadowColor = p.color;
            ctx.fill();
            ctx.shadowBlur = 0;
        }

        updateStats();
        animFrameId = requestAnimationFrame(step);
    }

    // Gắn sự kiện điều khiển
    document.getElementById("slider-particle-count")?.addEventListener("input", function (e) {
        particleCount = parseInt(e.target.value);
        document.getElementById("val-particle-count").textContent = particleCount;
        resetSimulation();
    });

    document.getElementById("slider-sim-speed")?.addEventListener("input", function (e) {
        speedMultiplier = parseFloat(e.target.value);
        document.getElementById("val-sim-speed").textContent = speedMultiplier.toFixed(1) + "x";
    });

    document.getElementById("slider-particle-radius")?.addEventListener("input", function (e) {
        baseRadius = parseFloat(e.target.value);
        document.getElementById("val-particle-radius").textContent = baseRadius + "px";
        particles.forEach(p => p.radius = p.isTracked ? baseRadius * 1.8 : baseRadius);
    });

    document.getElementById("check-trace-path")?.addEventListener("change", function (e) {
        drawTrace = e.target.checked;
        if (!drawTrace) trail = [];
    });

    const btnToggle = document.getElementById("btn-toggle-sim");
    const iconToggle = document.getElementById("icon-sim-toggle");
    const badgeStatus = document.getElementById("sim-status-badge");

    btnToggle?.addEventListener("click", function () {
        isRunning = !isRunning;
        if (isRunning) {
            btnToggle.innerHTML = '<i class="bi bi-pause-fill me-1"></i> Tạm dừng';
            if (badgeStatus) badgeStatus.textContent = "Đang chạy (60 FPS)";
            step();
        } else {
            btnToggle.innerHTML = '<i class="bi bi-play-fill me-1"></i> Tiếp tục';
            if (badgeStatus) badgeStatus.textContent = "Đã tạm dừng";
            cancelAnimationFrame(animFrameId);
        }
    });

    document.getElementById("btn-reset-sim")?.addEventListener("click", function () {
        resetSimulation();
        if (!isRunning) {
            isRunning = true;
            if (btnToggle) btnToggle.innerHTML = '<i class="bi bi-pause-fill me-1"></i> Tạm dừng';
            step();
        }
    });

    resetSimulation();
    step();
}

// ==============================================================================
// 2. TAB 2: CỔ PHIẾU ABC-23 (STOCK DASHBOARD)
// ==============================================================================

let stockPriceChartInstance = null;
let stockSessionChartInstance = null;
let stockReturnChartInstance = null;

function initStockDashboard() {
    const btnApply = document.getElementById("stock-btn-apply");
    const btnReset = document.getElementById("stock-btn-reset");
    const dayMinInp = document.getElementById("stock-day-min");
    const dayMaxInp = document.getElementById("stock-day-max");
    const priceMinInp = document.getElementById("stock-price-min");
    const priceMaxInp = document.getElementById("stock-price-max");
    const statusSelect = document.getElementById("stock-filter-status");
    const maWindowSlider = document.getElementById("stock-ma-window");
    const inspectDaySlider = document.getElementById("stock-inspect-day");
    const toggleMA = document.getElementById("stock-toggle-ma");
    const toggleBand = document.getElementById("stock-toggle-band");

    // Sync labels
    dayMinInp?.addEventListener("input", () => document.getElementById("lbl-day-min").textContent = dayMinInp.value);
    dayMaxInp?.addEventListener("input", () => document.getElementById("lbl-day-max").textContent = dayMaxInp.value);
    maWindowSlider?.addEventListener("input", () => document.getElementById("lbl-ma-window").textContent = maWindowSlider.value);
    inspectDaySlider?.addEventListener("input", () => {
        document.getElementById("lbl-inspect-day").textContent = "Ngày " + inspectDaySlider.value;
        loadStockData();
    });

    toggleMA?.addEventListener("change", () => loadStockData());
    toggleBand?.addEventListener("change", () => loadStockData());

    btnApply?.addEventListener("click", () => loadStockData());
    btnReset?.addEventListener("click", () => {
        if (dayMinInp) dayMinInp.value = 1;
        if (dayMaxInp) dayMaxInp.value = 365;
        if (priceMinInp) priceMinInp.value = 0;
        if (priceMaxInp) priceMaxInp.value = 100000;
        if (statusSelect) statusSelect.value = "Tất cả";
        if (maWindowSlider) maWindowSlider.value = 14;
        if (inspectDaySlider) inspectDaySlider.value = 2;
        if (toggleMA) toggleMA.checked = true;
        if (toggleBand) toggleBand.checked = true;
        document.getElementById("lbl-day-min").textContent = "1";
        document.getElementById("lbl-day-max").textContent = "365";
        document.getElementById("lbl-ma-window").textContent = "14";
        document.getElementById("lbl-inspect-day").textContent = "Ngày 2";
        loadStockData();
    });

    // Initial load
    loadStockData();
}

async function loadStockData() {
    const dayMin = document.getElementById("stock-day-min")?.value || 1;
    const dayMax = document.getElementById("stock-day-max")?.value || 365;
    const priceMin = document.getElementById("stock-price-min")?.value || 0;
    const priceMax = document.getElementById("stock-price-max")?.value || 100000;
    const status = document.getElementById("stock-filter-status")?.value || "Tất cả";
    const maWindow = document.getElementById("stock-ma-window")?.value || 14;
    const inspectDay = document.getElementById("stock-inspect-day")?.value || 2;

    const showMA = document.getElementById("stock-toggle-ma")?.checked ?? true;
    const showBand = document.getElementById("stock-toggle-band")?.checked ?? true;

    // Update export link URL
    const exportBtn = document.getElementById("stock-btn-export");
    if (exportBtn) {
        exportBtn.href = `/api/stock/export?day_min=${dayMin}&day_max=${dayMax}&price_min=${priceMin}&price_max=${priceMax}&status=${encodeURIComponent(status)}`;
    }

    try {
        const url = `/api/stock/data?day_min=${dayMin}&day_max=${dayMax}&price_min=${priceMin}&price_max=${priceMax}&status=${encodeURIComponent(status)}&ma_window=${maWindow}&inspect_day=${inspectDay}`;
        const res = await fetch(url);
        if (!res.ok) throw new Error("Lỗi tải dữ liệu");
        const data = await res.json();

        renderStockKPIs(data.kpis);
        renderStockCharts(data, showMA, showBand);
        renderStockTable(data.table, data.total_filtered);
    } catch (err) {
        console.error("Stock fetch error:", err);
    }
}

function renderStockKPIs(kpis) {
    if (!kpis) return;
    document.getElementById("kpi-total-days").textContent = kpis.total_days + " ngày";
    document.getElementById("kpi-end-price").textContent = kpis.end_price.toLocaleString("vi-VN") + " đ";

    const periodElem = document.getElementById("kpi-period-return");
    periodElem.textContent = (kpis.period_return >= 0 ? "+" : "") + kpis.period_return.toFixed(2) + "%";
    periodElem.className = "kpi-value " + (kpis.period_return >= 0 ? "text-success" : "text-danger");

    document.getElementById("kpi-high-low").textContent = `${kpis.max_price.toLocaleString("vi-VN")} / ${kpis.min_price.toLocaleString("vi-VN")}`;
    document.getElementById("kpi-mean-price").textContent = kpis.mean_price.toLocaleString("vi-VN") + " đ";
    document.getElementById("kpi-volatility").textContent = kpis.volatility_std.toFixed(2) + "%";
    document.getElementById("kpi-up-down-flat").textContent = `${kpis.count_up} / ${kpis.count_down} / ${kpis.count_flat}`;
    document.getElementById("kpi-ceil-floor").textContent = `${kpis.count_ceiling} / ${kpis.count_floor}`;
}

function renderStockCharts(data, showMA, showBand) {
    const chartData = data.chart;
    const days = chartData.days.map(d => "Ngày " + d);

    // 1. Main Price Chart
    const ctxPrice = document.getElementById("stockPriceChart")?.getContext("2d");
    if (ctxPrice) {
        if (stockPriceChartInstance) stockPriceChartInstance.destroy();

        const datasets = [
            {
                label: "Giá đóng cửa (VNĐ)",
                data: chartData.close,
                borderColor: "#2563eb",
                backgroundColor: "rgba(37, 99, 235, 0.08)",
                borderWidth: 2,
                pointRadius: chartData.close.length > 100 ? 0 : 2,
                fill: true,
                tension: 0.1,
            }
        ];

        if (showMA) {
            datasets.push({
                label: `Đường MA (${document.getElementById("stock-ma-window")?.value || 14} ngày)`,
                data: chartData.ma,
                borderColor: "#d97706",
                borderWidth: 1.8,
                borderDash: [4, 4],
                pointRadius: 0,
                fill: false,
            });
        }

        if (showBand) {
            datasets.push(
                {
                    label: "Giá trần (+10%)",
                    data: chartData.ceiling,
                    borderColor: "rgba(147, 51, 234, 0.45)",
                    borderWidth: 1,
                    borderDash: [2, 2],
                    pointRadius: 0,
                    fill: false,
                },
                {
                    label: "Giá sàn (-10%)",
                    data: chartData.floor,
                    borderColor: "rgba(2, 132, 199, 0.45)",
                    borderWidth: 1,
                    borderDash: [2, 2],
                    pointRadius: 0,
                    fill: false,
                }
            );
        }

        stockPriceChartInstance = new Chart(ctxPrice, {
            type: "line",
            data: { labels: days, datasets: datasets },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                interaction: { mode: "index", intersect: false },
                plugins: {
                    legend: { position: "top", labels: { boxWidth: 12, font: { size: 11 } } },
                    tooltip: {
                        callbacks: {
                            label: function (ctx) {
                                return ctx.dataset.label + ": " + (ctx.parsed.y ? ctx.parsed.y.toLocaleString("vi-VN") + " đ" : "--");
                            }
                        }
                    }
                },
                scales: {
                    x: { ticks: { maxTicksLimit: 12, font: { size: 10 } }, grid: { display: false } },
                    y: {
                        ticks: {
                            callback: function (val) {
                                return (val / 1000).toFixed(0) + "k";
                            },
                            font: { size: 10 }
                        }
                    }
                }
            }
        });
        document.getElementById("stock-chart-meta").textContent = chartData.close.length + " ngày";
    }

    // 2. 7-Session Intraday Chart
    const ctxSession = document.getElementById("stockSessionChart")?.getContext("2d");
    if (ctxSession) {
        if (stockSessionChartInstance) stockSessionChartInstance.destroy();

        const sessionLabels = ["Phiên 1", "Phiên 2", "Phiên 3", "Phiên 4", "Phiên 5", "Phiên 6", "Phiên 7"];
        stockSessionChartInstance = new Chart(ctxSession, {
            type: "line",
            data: {
                labels: sessionLabels,
                datasets: [{
                    label: `Ngày ${data.inspect_day}`,
                    data: data.session_data,
                    borderColor: "#f59e0b",
                    backgroundColor: "rgba(245, 158, 11, 0.15)",
                    borderWidth: 2,
                    pointRadius: 4,
                    pointBackgroundColor: "#d97706",
                    fill: true,
                    tension: 0.2,
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: { legend: { display: false } },
                scales: {
                    x: { ticks: { font: { size: 9 } }, grid: { display: false } },
                    y: { ticks: { font: { size: 9 } } }
                }
            }
        });
    }

    // 3. Return Distribution Chart
    const ctxReturn = document.getElementById("stockReturnChart")?.getContext("2d");
    if (ctxReturn && chartData.returns) {
        if (stockReturnChartInstance) stockReturnChartInstance.destroy();

        // Binning returns
        const bins = ["< -7%", "-7% đến -3%", "-3% đến -0.5%", "Đứng giá (±0.5%)", "0.5% đến 3%", "3% đến 7%", "> 7%"];
        const counts = [0, 0, 0, 0, 0, 0, 0];

        chartData.returns.forEach(r => {
            if (r < -7) counts[0]++;
            else if (r < -3) counts[1]++;
            else if (r < -0.5) counts[2]++;
            else if (r <= 0.5) counts[3]++;
            else if (r <= 3) counts[4]++;
            else if (r <= 7) counts[5]++;
            else counts[6]++;
        });

        stockReturnChartInstance = new Chart(ctxReturn, {
            type: "bar",
            data: {
                labels: bins,
                datasets: [{
                    label: "Số ngày",
                    data: counts,
                    backgroundColor: [
                        "#0284c7", "#ef4444", "#f87171", "#94a3b8", "#4ade80", "#16a34a", "#9333ea"
                    ],
                    borderRadius: 4,
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: { legend: { display: false } },
                scales: {
                    x: { ticks: { font: { size: 8 } }, grid: { display: false } },
                    y: { ticks: { font: { size: 9 }, stepSize: 5 } }
                }
            }
        });
    }
}

function renderStockTable(rows, total) {
    const tbody = document.querySelector("#stock-data-table tbody");
    const counterBadge = document.getElementById("stock-table-count");
    if (!tbody) return;

    if (counterBadge) {
        counterBadge.textContent = `Hiển thị ${rows.length} / ${total} ngày`;
    }

    if (!rows || rows.length === 0) {
        tbody.innerHTML = `<tr><td colspan="10" class="text-center text-muted py-4">Không có dữ liệu phù hợp với bộ lọc!</td></tr>`;
        return;
    }

    let html = "";
    rows.forEach(r => {
        let badgeClass = "badge-dung";
        if (r.Trang_thai === "Tăng trần") badgeClass = "badge-tang-tran";
        else if (r.Trang_thai === "Giảm sàn") badgeClass = "badge-giam-san";
        else if (r.Trang_thai === "Tăng") badgeClass = "badge-tang";
        else if (r.Trang_thai === "Giảm") badgeClass = "badge-giam";

        const retSign = r["Bien_dong_%"] > 0 ? "+" : "";
        const retColor = r["Bien_dong_%"] > 0 ? "text-success" : (r["Bien_dong_%"] < 0 ? "text-danger" : "text-muted");

        html += `
            <tr>
                <td class="fw-bold">Ngày ${r.Ngay}</td>
                <td>${r.Tham_chieu.toLocaleString("vi-VN")}</td>
                <td>${r.Mo_cua.toLocaleString("vi-VN")}</td>
                <td class="text-success">${r.Cao_nhat.toLocaleString("vi-VN")}</td>
                <td class="text-danger">${r.Thap_nhat.toLocaleString("vi-VN")}</td>
                <td class="fw-bold text-primary">${r.Dong_cua.toLocaleString("vi-VN")}</td>
                <td>${r.Gia_TB.toLocaleString("vi-VN")}</td>
                <td class="fw-bold ${retColor}">${retSign}${r["Bien_dong_%"].toFixed(2)}%</td>
                <td>${r["Bien_do_%"].toFixed(2)}%</td>
                <td><span class="badge ${badgeClass}">${r.Trang_thai}</span></td>
            </tr>
        `;
    });
    tbody.innerHTML = html;
}

// ==============================================================================
// 3. TAB 3: HỒI QUY SỨC KHỎE & CHOLESTEROL
// ==============================================================================

let healthAgeChartInstance = null;
let healthBmiChartInstance = null;

function initHealthRegression() {
    const sliderHeight = document.getElementById("bmi-height");
    const sliderWeight = document.getElementById("bmi-weight");
    const btnPredict = document.getElementById("btn-predict-chol");

    function onBmiChange() {
        const h = parseFloat(sliderHeight?.value || 170);
        const w = parseFloat(sliderWeight?.value || 65);
        document.getElementById("lbl-bmi-height").textContent = h + " cm";
        document.getElementById("lbl-bmi-weight").textContent = w + " kg";

        const bmi = w / Math.pow(h / 100, 2);
        let cat = "Bình thường", risk = "Trung bình", badgeClass = "bg-success", color = "#16a34a";
        let advice = "Thể trạng lý tưởng! Tiếp tục duy trì chế độ ăn lành mạnh và thể dục đều đặn.";

        if (bmi < 18.5) {
            cat = "Thiếu cân (Underweight)";
            risk = "Thấp (Low)";
            badgeClass = "bg-info text-dark";
            color = "#0284c7";
            advice = "Cần bổ sung dinh dưỡng cân đối và tập luyện tăng khối cơ.";
        } else if (bmi < 25.0) {
            cat = "Bình thường (Normal)";
            risk = "Trung bình (Average)";
            badgeClass = "bg-success";
            color = "#16a34a";
        } else if (bmi < 30.0) {
            cat = "Thừa cân (Overweight)";
            risk = "Tăng nhẹ";
            badgeClass = "bg-warning text-dark";
            color = "#d97706";
            advice = "Nên kiểm soát lượng đường bột, giảm mỡ bão hòa và tăng vận động thể thao.";
        } else if (bmi < 35.0) {
            cat = "Béo phì độ I (Obese I)";
            risk = "Trung bình - Cao";
            badgeClass = "bg-warning text-dark";
            color = "#ea580c";
            advice = "Cần tham khảo ý kiến chuyên gia dinh dưỡng để giảm cân an toàn.";
        } else {
            cat = "Béo phì độ II-III";
            risk = "Nghiêm trọng";
            badgeClass = "bg-danger";
            color = "#dc2626";
            advice = "Nguy cơ cao về bệnh tim mạch và huyết áp; cần can thiệp y tế chuyên sâu.";
        }

        const gaugePct = Math.min(Math.max((bmi - 12.0) / (45.0 - 12.0) * 100.0, 0), 100);

        const bmiValDisp = document.getElementById("bmi-val-display");
        if (bmiValDisp) {
            bmiValDisp.innerHTML = `${bmi.toFixed(2)} <span class="fs-6 text-muted fw-normal">kg/m²</span>`;
            bmiValDisp.style.color = color;
        }

        const badgeCat = document.getElementById("bmi-badge-cat");
        if (badgeCat) {
            badgeCat.textContent = cat;
            badgeCat.className = "badge " + badgeClass;
        }

        const lblRisk = document.getElementById("bmi-val-risk");
        if (lblRisk) lblRisk.textContent = risk;

        const pin = document.getElementById("bmi-gauge-pin");
        if (pin) pin.style.left = gaugePct.toFixed(1) + "%";

        const lblAdvice = document.getElementById("bmi-advice-text");
        if (lblAdvice) lblAdvice.textContent = advice;
    }

    sliderHeight?.addEventListener("input", onBmiChange);
    sliderWeight?.addEventListener("input", onBmiChange);
    onBmiChange();

    // Cholesterol prediction handler
    async function predictCholesterol() {
        const h = parseFloat(document.getElementById("pred-height")?.value || 170);
        const w = parseFloat(document.getElementById("pred-weight")?.value || 65);
        const age = parseFloat(document.getElementById("pred-age")?.value || 40);

        const formData = new FormData();
        formData.append("height", h);
        formData.append("weight", w);
        formData.append("age", age);

        try {
            const res = await fetch("/api/health/predict", {
                method: "POST",
                body: formData,
            });
            if (!res.ok) throw new Error("Lỗi dự đoán");
            const data = await res.json();

            document.getElementById("pred-bmi-step").innerHTML = `BMI = <b>${data.bmi}</b> kg/m² (<span style="color:${data.bmi_color}">${data.bmi_category}</span>)`;
            document.getElementById("pred-chol-val").innerHTML = `${data.predicted_chol.toFixed(3)} <span class="fs-6 text-muted fw-normal">mmol/L</span>`;
            document.getElementById("pred-eq-text").textContent = data.equation;
            document.getElementById("pred-r2").textContent = data.r2.toFixed(4);
            document.getElementById("pred-rmse").textContent = data.rmse.toFixed(4);

            const alertBox = document.getElementById("pred-extrap-alert");
            const msgBox = document.getElementById("pred-extrap-msg");
            if (data.is_extrapolation) {
                alertBox.classList.remove("d-none");
                msgBox.textContent = data.extrapolation_note;
            } else {
                alertBox.classList.add("d-none");
            }
        } catch (err) {
            console.error("Health prediction error:", err);
        }
    }

    btnPredict?.addEventListener("click", predictCholesterol);
    predictCholesterol();

    // Load dataset and scatter charts
    loadHealthScatterCharts();
}

async function loadHealthScatterCharts() {
    try {
        const res = await fetch("/api/health/dataset");
        if (!res.ok) return;
        const data = await res.json();
        const records = data.records;

        // Chart 1: Age vs Chol
        const ctxAge = document.getElementById("healthAgeChart")?.getContext("2d");
        if (ctxAge) {
            const pointsAge = records.map(r => ({ x: r.age, y: r.chol }));
            healthAgeChartInstance = new Chart(ctxAge, {
                type: "scatter",
                data: {
                    datasets: [{
                        label: "Mẫu quan sát",
                        data: pointsAge,
                        backgroundColor: "#2563eb",
                        pointRadius: 6,
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: { legend: { display: false } },
                    scales: {
                        x: { title: { display: true, text: "Tuổi (năm)", font: { size: 11 } } },
                        y: { title: { display: true, text: "Cholesterol (mmol/L)", font: { size: 11 } } }
                    }
                }
            });
        }

        // Chart 2: BMI vs Chol
        const ctxBmi = document.getElementById("healthBmiChart")?.getContext("2d");
        if (ctxBmi) {
            const pointsBmi = records.map(r => ({ x: r.bmi, y: r.chol }));
            healthBmiChartInstance = new Chart(ctxBmi, {
                type: "scatter",
                data: {
                    datasets: [{
                        label: "Mẫu quan sát",
                        data: pointsBmi,
                        backgroundColor: "#16a34a",
                        pointRadius: 6,
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: { legend: { display: false } },
                    scales: {
                        x: { title: { display: true, text: "Chỉ số BMI (kg/m²)", font: { size: 11 } } },
                        y: { title: { display: true, text: "Cholesterol (mmol/L)", font: { size: 11 } } }
                    }
                }
            });
        }
    } catch (err) {
        console.error("Error loading health charts:", err);
    }
}

// ==============================================================================
// 4. TAB 4: THỐNG KÊ GDP & LẠM PHÁT VIỆT NAM (MACRO)
// ==============================================================================

let macroTrendChartInstance = null;
let macroScatterChartInstance = null;
let macroPeriodChartInstance = null;
let macroRegimesChartInstance = null;

function initMacroDashboard() {
    const sliderGdp = document.getElementById("macro-gdp-thresh");
    const sliderInf = document.getElementById("macro-inf-thresh");
    const btnUpdateRegimes = document.getElementById("macro-btn-update-regimes");
    const btnDefault = document.getElementById("macro-btn-load-default");
    const csvFileInput = document.getElementById("macro-csv-file");

    sliderGdp?.addEventListener("input", () => {
        document.getElementById("lbl-macro-gdp-thresh").textContent = sliderGdp.value + "%";
    });
    sliderInf?.addEventListener("input", () => {
        document.getElementById("lbl-macro-inf-thresh").textContent = sliderInf.value + "%";
    });

    btnUpdateRegimes?.addEventListener("click", () => loadMacroData());
    btnDefault?.addEventListener("click", () => loadMacroData());

    csvFileInput?.addEventListener("change", async function (e) {
        if (!e.target.files.length) return;
        const file = e.target.files[0];
        const formData = new FormData();
        formData.append("file", file);

        try {
            const res = await fetch("/api/macro/upload", {
                method: "POST",
                body: formData,
            });
            if (!res.ok) throw new Error("Lỗi tải tệp CSV");
            const data = await res.json();
            alert(`Đã tải tệp ${data.filename}: ${data.shape[0]} dòng × ${data.shape[1]} cột thành công!`);
        } catch (err) {
            alert("Lỗi tải tệp CSV: " + err.message);
        }
    });

    loadMacroData();
}

async function loadMacroData() {
    const gdpThresh = parseFloat(document.getElementById("macro-gdp-thresh")?.value || 6.5);
    const infThresh = parseFloat(document.getElementById("macro-inf-thresh")?.value || 5.0);

    try {
        const res = await fetch(`/api/macro/data?gdp_thresh=${gdpThresh}&inf_thresh=${infThresh}`);
        if (!res.ok) throw new Error("Lỗi tải dữ liệu vĩ mô");
        const data = await res.json();

        // 1. Render KPIs
        document.getElementById("macro-kpi-years").textContent = data.overview.total_years + " năm";
        document.getElementById("macro-kpi-gdp-mean").textContent = data.overview.gdp_mean + "%";
        document.getElementById("macro-kpi-inf-mean").textContent = data.overview.inf_mean + "%";
        document.getElementById("macro-kpi-pearson").textContent = data.overview.pearson_r.toFixed(3);

        // 2. Render Historical Trend Chart
        renderMacroTrendChart(data.series, data.milestones);

        // 3. Render Correlation Scatter Chart
        renderMacroScatterChart(data.overlap_scatter, data.overview);

        // 4. Render Economic Period Cycles Chart
        renderMacroPeriodChart();

        // 5. Render 4 Regimes Chart
        renderMacroRegimesChart(data.overlap_scatter, gdpThresh, infThresh, data.regime_counts);

        // 6. Milestones Badges
        renderMacroMilestones(data.milestones);

        // 7. Table
        renderMacroTable(data.table_data);
    } catch (err) {
        console.error("Macro fetch error:", err);
    }
}

function renderMacroTrendChart(series, milestones) {
    const ctx = document.getElementById("macroTrendChart")?.getContext("2d");
    if (!ctx) return;
    if (macroTrendChartInstance) macroTrendChartInstance.destroy();

    macroTrendChartInstance = new Chart(ctx, {
        type: "line",
        data: {
            labels: series.years,
            datasets: [
                {
                    label: "Tăng trưởng GDP (%)",
                    data: series.gdp,
                    borderColor: "#2563eb",
                    backgroundColor: "rgba(37, 99, 235, 0.1)",
                    borderWidth: 2.5,
                    pointRadius: 3,
                    tension: 0.2,
                },
                {
                    label: "Lạm phát (%)",
                    data: series.inflation,
                    borderColor: "#dc2626",
                    backgroundColor: "rgba(220, 38, 38, 0.05)",
                    borderWidth: 2.5,
                    pointRadius: 3,
                    tension: 0.2,
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            interaction: { mode: "index", intersect: false },
            plugins: {
                legend: { position: "top" }
            },
            scales: {
                x: { ticks: { maxTicksLimit: 15, font: { size: 10 } } },
                y: {
                    title: { display: true, text: "Tỉ lệ (%)" },
                    ticks: { callback: v => v + "%" }
                }
            }
        }
    });
}

function renderMacroScatterChart(scatterPoints, overview) {
    const ctx = document.getElementById("macroScatterChart")?.getContext("2d");
    if (!ctx) return;
    if (macroScatterChartInstance) macroScatterChartInstance.destroy();

    const points = scatterPoints.map(p => ({ x: p.gdp, y: p.inf, label: p.year }));

    // Regression line points
    const minG = Math.min(...scatterPoints.map(p => p.gdp));
    const maxG = Math.max(...scatterPoints.map(p => p.gdp));
    const regLine = [
        { x: minG, y: overview.regression_intercept + overview.regression_slope * minG },
        { x: maxG, y: overview.regression_intercept + overview.regression_slope * maxG },
    ];

    macroScatterChartInstance = new Chart(ctx, {
        type: "scatter",
        data: {
            datasets: [
                {
                    label: "Các năm quan sát (1996–2024)",
                    data: points,
                    backgroundColor: "#2563eb",
                    pointRadius: 6,
                },
                {
                    label: `Đường hồi quy (r = ${overview.pearson_r.toFixed(3)})`,
                    data: regLine,
                    type: "line",
                    borderColor: "#dc2626",
                    borderWidth: 2,
                    borderDash: [5, 5],
                    fill: false,
                    pointRadius: 0,
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                tooltip: {
                    callbacks: {
                        label: function (ctx) {
                            const raw = ctx.raw;
                            return raw.label ? `Năm ${raw.label}: GDP = ${raw.x}%, LP = ${raw.y}%` : `Đường hồi quy: ${raw.y.toFixed(2)}%`;
                        }
                    }
                }
            },
            scales: {
                x: { title: { display: true, text: "Tăng trưởng GDP (%)" } },
                y: { title: { display: true, text: "Tỉ lệ Lạm phát (%)" } }
            }
        }
    });
}

function renderMacroPeriodChart() {
    const ctx = document.getElementById("macroPeriodChart")?.getContext("2d");
    if (!ctx) return;
    if (macroPeriodChartInstance) macroPeriodChartInstance.destroy();

    const periods = ["1985–1995", "1996–2003", "2004–2011", "2012–2019", "2020–2024"];
    const gdpMeans = [6.85, 6.89, 6.54, 6.53, 5.24];
    const infMeans = [null, 3.78, 12.21, 3.45, 3.12];

    macroPeriodChartInstance = new Chart(ctx, {
        type: "bar",
        data: {
            labels: periods,
            datasets: [
                {
                    label: "GDP Trung bình (%)",
                    data: gdpMeans,
                    backgroundColor: "#3b82f6",
                    borderRadius: 4,
                },
                {
                    label: "Lạm phát Trung bình (%)",
                    data: infMeans,
                    backgroundColor: "#ef4444",
                    borderRadius: 4,
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { position: "top" } },
            scales: {
                y: { ticks: { callback: v => v + "%" } }
            }
        }
    });
}

function renderMacroRegimesChart(scatterPoints, gdpThresh, infThresh, counts) {
    const ctx = document.getElementById("macroRegimesChart")?.getContext("2d");
    if (!ctx) return;
    if (macroRegimesChartInstance) macroRegimesChartInstance.destroy();

    const colorMap = {
        "Lý tưởng (GDP cao, LP ≤ mục tiêu)": "#16a34a",
        "Tăng trưởng nóng (GDP cao, LP > mục tiêu)": "#d97706",
        "Bất ổn / Đình lạm (GDP thấp, LP > mục tiêu)": "#dc2626",
        "Giảm tốc (GDP thấp, LP ≤ mục tiêu)": "#2563eb",
    };

    const datasets = Object.keys(colorMap).map(regime => {
        const pts = scatterPoints
            .filter(p => p.regime === regime)
            .map(p => ({ x: p.gdp, y: p.inf, year: p.year }));
        return {
            label: regime,
            data: pts,
            backgroundColor: colorMap[regime],
            pointRadius: 7,
        };
    });

    macroRegimesChartInstance = new Chart(ctx, {
        type: "scatter",
        data: { datasets: datasets },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { position: "top", labels: { boxWidth: 10, font: { size: 10 } } },
                tooltip: {
                    callbacks: {
                        label: ctx => `Năm ${ctx.raw.year}: GDP ${ctx.raw.x}%, LP ${ctx.raw.y}%`
                    }
                }
            },
            scales: {
                x: { title: { display: true, text: `Tăng trưởng GDP (%) [Ngưỡng: ${gdpThresh}%]` } },
                y: { title: { display: true, text: `Lạm phát (%) [Ngưỡng: ${infThresh}%]` } }
            }
        }
    });

    // Update counts badges
    document.getElementById("cnt-regime-ideal").textContent = counts["Lý tưởng (GDP cao, LP ≤ mục tiêu)"] || 0;
    document.getElementById("cnt-regime-hot").textContent = counts["Tăng trưởng nóng (GDP cao, LP > mục tiêu)"] || 0;
    document.getElementById("cnt-regime-stag").textContent = counts["Bất ổn / Đình lạm (GDP thấp, LP > mục tiêu)"] || 0;
    document.getElementById("cnt-regime-slow").textContent = counts["Giảm tốc (GDP thấp, LP ≤ mục tiêu)"] || 0;
}

function renderMacroMilestones(milestones) {
    const container = document.getElementById("macro-milestone-badges");
    if (!container || !milestones) return;
    container.innerHTML = milestones.map(m => `
        <span class="badge bg-white text-dark border p-2">
            <strong class="text-primary">${m.year}:</strong> ${m.note} 
            ${m.inf ? `<span class="text-danger fw-bold">(${m.inf}%)</span>` : ""}
        </span>
    `).join("");
}

function renderMacroTable(data) {
    const tbody = document.querySelector("#macro-data-table tbody");
    if (!tbody || !data) return;

    tbody.innerHTML = data.map(r => `
        <tr>
            <td class="fw-bold">${r.Nam}</td>
            <td class="text-primary fw-bold">${r["Tang_truong_%"] !== "-" ? r["Tang_truong_%"] + "%" : "--"}</td>
            <td class="text-danger fw-bold">${r["Lam_phat_%"] !== "-" ? r["Lam_phat_%"] + "%" : "--"}</td>
            <td><span class="badge bg-light text-dark border">${r.Giai_doan}</span></td>
        </tr>
    `).join("");
}
