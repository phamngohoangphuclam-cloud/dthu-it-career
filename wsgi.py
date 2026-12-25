import os
import sys

# Đảm bảo thư mục dự án luôn nằm trong sys.path (tương thích PythonAnywhere, Render, Gunicorn)
PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
if PROJECT_DIR not in sys.path:
    sys.path.insert(0, PROJECT_DIR)

from database.db import init_db
from app import application  # noqa: E402, F401

# Tự động khởi tạo CSDL 9 bảng và dữ liệu mẫu ngay khi máy chủ Cloud nạp ứng dụng
init_db()
