#!/bin/bash
# Script khởi chạy Cổng Thực Hành Python Nâng Cao (4 Tab Hợp Nhất)

PORT=${PORT:-8000}
echo "=========================================================="
echo "Khởi chạy Web App Hợp Nhất 4 Tab (FastAPI + Bootstrap 5)"
echo "Đang mở tại: http://localhost:$PORT"
echo "=========================================================="

python3 -m uvicorn main:app --host 0.0.0.0 --port $PORT --reload
