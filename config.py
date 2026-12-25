import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "database", "it_career.db")
UPLOAD_DIR = os.path.join(BASE_DIR, "static", "uploads", "cv")
IMAGES_DIR = os.path.join(BASE_DIR, "static", "images")

# Cấu hình tên trung tâm (Cập nhật chuẩn thông tin Trường Đại học Đồng Tháp - dthu.edu.vn)
CENTER_NAME = "Trung tâm Kết nối Việc làm & Thực tập CNTT"
CENTER_SHORT_NAME = "DTHU IT Career"
CENTER_SLOGAN = "Cầu nối sinh viên Công nghệ Thông tin ĐH Đồng Tháp với doanh nghiệp công nghệ hàng đầu"
CENTER_ADDRESS = "783 Phạm Hữu Lầu, Phường Cao Lãnh, tỉnh Đồng Tháp"
CENTER_EMAIL = "dhdt@dthu.edu.vn"
CENTER_PHONE = "0277 388 1518"

DTHU_IT_MAJORS = [
    ("Công nghệ thông tin", "480201"),
    ("Khoa học máy tính (CNPM / Mạng / AI)", "480101"),
    ("An ninh mạng", "480208"),
    ("Sư phạm Tin học", "140210"),
    ("Khoa học dữ liệu", "460108"),
]

HOST = os.environ.get("HOST", "0.0.0.0" if os.environ.get("PORT") else "127.0.0.1")
PORT = int(os.environ.get("PORT", "8000"))
SECRET_SALT = os.environ.get("SECRET_SALT", "stin2302_40_it_career_secret_2026")

CITIES = [
    "TP. Hồ Chí Minh",
    "Đồng Tháp",
    "Cần Thơ",
    "Hà Nội",
    "Đà Nẵng",
    "Bình Dương",
    "Remote / Làm từ xa",
]

JOB_TYPES = {
    "internship": "Thực tập sinh (Internship)",
    "fresher": "Fresher / Mới ra trường",
    "fulltime": "Toàn thời gian (Full-time)",
    "parttime": "Bán thời gian (Part-time)",
}

APPLICATION_STATUSES = {
    "pending": ("Chờ duyệt", "badge-warning"),
    "reviewing": ("Đang xem xét", "badge-info"),
    "interview": ("Mời phỏng vấn", "badge-primary"),
    "accepted": ("Trúng tuyển", "badge-success"),
    "rejected": ("Chưa phù hợp", "badge-danger"),
}

USER_ROLES = {
    "candidate": "Ứng viên / Sinh viên",
    "employer": "Nhà tuyển dụng",
    "admin": "Quản trị viên",
}
