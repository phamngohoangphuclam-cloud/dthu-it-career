import hashlib
import os
import sqlite3
from config import DB_PATH, IMAGES_DIR, SECRET_SALT, UPLOAD_DIR


def hash_password(password: str) -> str:
    dk = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        SECRET_SALT.encode("utf-8"),
        100_000,
    )
    return dk.hex()


def get_connection() -> sqlite3.Connection:
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    os.makedirs(IMAGES_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=30.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")
    return conn


def _ensure_column(cur: sqlite3.Cursor, table: str, column: str, definition: str):
    cols = [r["name"] for r in cur.execute(f"PRAGMA table_info({table})").fetchall()]
    if column not in cols:
        cur.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")


def init_db():
    conn = get_connection()
    cur = conn.cursor()

    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            phone TEXT,
            role TEXT NOT NULL DEFAULT 'candidate' CHECK(role IN ('candidate', 'employer', 'admin')),
            status TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('active', 'locked')),
            created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
        );

        CREATE TABLE IF NOT EXISTS sessions (
            token TEXT PRIMARY KEY,
            user_id INTEGER NOT NULL,
            created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS candidate_profiles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL UNIQUE,
            university TEXT DEFAULT '',
            major TEXT DEFAULT 'Công nghệ thông tin',
            student_code TEXT DEFAULT '',
            gpa REAL DEFAULT 0.0,
            graduation_year INTEGER DEFAULT 2027,
            skills TEXT DEFAULT '',
            github_url TEXT DEFAULT '',
            address TEXT DEFAULT '',
            bio TEXT DEFAULT '',
            projects TEXT DEFAULT '',
            default_cv TEXT DEFAULT '',
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS companies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL UNIQUE,
            company_name TEXT NOT NULL,
            tax_code TEXT DEFAULT '',
            logo_text TEXT DEFAULT 'IT',
            logo_color TEXT DEFAULT '#00b14f',
            cover_image TEXT DEFAULT 'company_office_tech.jpg',
            industry TEXT DEFAULT 'Công nghệ thông tin & Phần mềm',
            company_size TEXT DEFAULT '50 - 200 nhân sự',
            website TEXT DEFAULT '',
            city TEXT DEFAULT 'TP. Hồ Chí Minh',
            address TEXT DEFAULT '',
            description TEXT DEFAULT '',
            is_verified INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            slug TEXT NOT NULL UNIQUE,
            icon TEXT DEFAULT '💻'
        );

        CREATE TABLE IF NOT EXISTS jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL,
            category_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            job_type TEXT NOT NULL DEFAULT 'fulltime' CHECK(job_type IN ('internship', 'fresher', 'fulltime', 'parttime')),
            level TEXT DEFAULT 'Sinh viên / Thực tập',
            work_mode TEXT DEFAULT 'Tại văn phòng',
            location_city TEXT NOT NULL,
            work_address TEXT DEFAULT '',
            salary_min REAL DEFAULT 0,
            salary_max REAL DEFAULT 0,
            salary_label TEXT NOT NULL,
            vacancies INTEGER NOT NULL DEFAULT 1,
            experience_req TEXT DEFAULT 'Không yêu cầu kinh nghiệm',
            skills_tags TEXT DEFAULT '',
            description TEXT NOT NULL,
            requirements TEXT NOT NULL,
            benefits TEXT NOT NULL,
            deadline TEXT NOT NULL,
            is_urgent INTEGER NOT NULL DEFAULT 0,
            views_count INTEGER NOT NULL DEFAULT 0,
            status TEXT NOT NULL DEFAULT 'approved' CHECK(status IN ('approved', 'pending', 'closed', 'rejected')),
            created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
            updated_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
            FOREIGN KEY (company_id) REFERENCES companies(id) ON DELETE CASCADE,
            FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE RESTRICT
        );

        CREATE TABLE IF NOT EXISTS applications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            job_id INTEGER NOT NULL,
            candidate_id INTEGER NOT NULL,
            cv_file TEXT DEFAULT '',
            cover_letter TEXT DEFAULT '',
            available_date TEXT DEFAULT 'Có thể bắt đầu ngay',
            status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending', 'reviewing', 'interview', 'accepted', 'rejected')),
            employer_note TEXT DEFAULT '',
            applied_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
            updated_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
            FOREIGN KEY (job_id) REFERENCES jobs(id) ON DELETE CASCADE,
            FOREIGN KEY (candidate_id) REFERENCES users(id) ON DELETE CASCADE,
            UNIQUE(job_id, candidate_id)
        );

        CREATE TABLE IF NOT EXISTS saved_jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            job_id INTEGER NOT NULL,
            created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (job_id) REFERENCES jobs(id) ON DELETE CASCADE,
            UNIQUE(user_id, job_id)
        );

        CREATE TABLE IF NOT EXISTS notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            message TEXT NOT NULL,
            link TEXT DEFAULT '/',
            is_read INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS articles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            slug TEXT NOT NULL UNIQUE,
            category TEXT NOT NULL,
            summary TEXT NOT NULL,
            content TEXT NOT NULL,
            cover_image TEXT NOT NULL,
            source_ref TEXT DEFAULT 'DTHU IT Career',
            views_count INTEGER NOT NULL DEFAULT 0,
            published_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS password_resets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            email TEXT NOT NULL,
            otp_code TEXT NOT NULL,
            expires_at TEXT NOT NULL,
            is_used INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );
        """
    )

    _ensure_column(cur, "candidate_profiles", "projects", "TEXT DEFAULT ''")
    _ensure_column(cur, "companies", "cover_image", "TEXT DEFAULT 'company_office_tech.jpg'")
    _ensure_column(cur, "jobs", "work_mode", "TEXT DEFAULT 'Tại văn phòng'")
    _ensure_column(cur, "jobs", "is_urgent", "INTEGER NOT NULL DEFAULT 0")
    conn.commit()

    user_count = cur.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    if user_count == 0:
        seed_initial_data(cur)
        conn.commit()
    else:
        if cur.execute("SELECT COUNT(*) FROM notifications").fetchone()[0] == 0:
            seed_sample_notifications(cur)
        if cur.execute("SELECT COUNT(*) FROM articles").fetchone()[0] == 0:
            seed_articles(cur)
        conn.commit()

    conn.close()


def seed_articles(cur: sqlite3.Cursor):
    articles_data = [
        (
            "Cẩm nang xin việc ngành CNTT 2026 & Định hướng cho sinh viên ĐH Đồng Tháp",
            "cam-nang-xin-viec-cntt-2026-dthu",
            "Cẩm nang CNTT",
            "Nhu cầu nhân lực CNTT tăng ~13%/năm; tìm hiểu các mũi nhọn tuyển dụng tương thích trực tiếp với các ngành Công nghệ thông tin (480201), Khoa học máy tính (480101) và An ninh mạng (480208) tại ĐH Đồng Tháp.",
            """Theo tổng hợp thị trường tuyển dụng ngành Công nghệ Thông tin năm 2026 trên TopCV và ITviec, nhu cầu tuyển dụng kỹ sư phần mềm, chuyên viên dữ liệu và an ninh mạng tại Việt Nam tiếp tục duy trì đà tăng trưởng ổn định khoảng 13%/năm, mở rộng mạnh về cả khu vực Đồng bằng sông Cửu Long (Cần Thơ, Đồng Tháp).

1. Các mũi nhọn ngành nghề phù hợp với sinh viên Trường Đại học Đồng Tháp (DThU):
- Ngành Công nghệ thông tin (Mã ngành 480201) & Khoa học máy tính — Công nghệ phần mềm (480101): Phù hợp các vị trí Thực tập sinh Web (PHP/Laravel, Python, ReactJS), .NET/Java Spring và Kiểm thử phần mềm (QA/QC).
- Ngành An ninh mạng (Mã ngành 480208) & Mạng máy tính: Nhu cầu cực cao cho vị trí SOC Engineer, AWS Cloud Security, Quản trị hạ tầng mạng doanh nghiệp tại Viettel, FPT IS, NextEdge (Cần Thơ - TP.HCM).
- Định hướng Trí tuệ nhân tạo ứng dụng & Khoa học dữ liệu (460108): Mở ra cơ hội Fresher Data Analyst, Applied AI Engineer và AI Quality Engineer (LLM QA).

2. Lộ trình chuẩn bị từ năm 3 đến năm 4:
- Hoàn thiện ít nhất 2 đồ án thực tế (có thiết kế CSDL chuẩn 3NF, mã nguồn trên GitHub và giao diện demo hoàn chỉnh).
- Chủ động đăng ký kỳ thực tập sớm từ 3–6 tháng để vừa được xác nhận dấu mộc báo cáo tốt nghiệp, vừa có cơ hội ký hợp đồng nhân viên chính thức ngay khi ra trường.""",
            "news_career_guide.jpg",
            "Tổng hợp từ DThU & TopCV 2026",
            342,
            "2026-12-10",
        ),
        (
            "Hướng dẫn viết CV Sinh viên IT chuẩn 6 phần & Cách ghi điểm khi chưa có kinh nghiệm",
            "huong-dan-viet-cv-sinh-vien-it-chuan",
            "Hướng dẫn CV",
            "Cấu trúc CV IT chuẩn chỉnh gồm 6 phần thiết yếu, cách trình bày đồ án môn học nổi bật trên GitHub và bí quyết chuẩn bị CV tiếng Anh ứng tuyển công ty công nghệ Nhật Bản, Đức, Úc.",
            """Nhà tuyển dụng CNTT thường chỉ dành trung bình 30–45 giây lướt qua một bản CV thực tập sinh hoặc Fresher. Để vượt qua vòng lọc hồ sơ ngay lập tức, sinh viên CNTT nên trình bày CV theo cấu trúc chuẩn 6 phần:

1. Thông tin cá nhân & Liên kết kỹ thuật: Họ tên, vị trí ứng tuyển rõ ràng (VD: Thực tập sinh Lập trình Web Python/PHP), Email chuyên nghiệp, SĐT và bắt buộc nên có link GitHub / Portfolio.
2. Mục tiêu nghề nghiệp ngắn gọn (2–3 câu): Nêu rõ công nghệ thế mạnh và mong muốn đóng góp trong kỳ thực tập 3–6 tháng.
3. Học vấn: Ghi rõ Trường (VD: Trường Đại học Đồng Tháp), Chuyên ngành, năm dự kiến tốt nghiệp và điểm GPA (nếu từ 3.0/4.0 trở lên).
4. Kỹ năng chuyên môn CNTT (nhóm theo mảng): Ngôn ngữ lập trình, Cơ sở dữ liệu (MySQL/SQL Server/SQLite), Công cụ (Git, Postman, StarUML, Figma).
5. Dự án & Đồ án học tập tiêu biểu (QUAN TRỌNG NHẤT): Thay vì liệt kê tên đề tài chung chung, hãy nêu rõ: Vai trò của bạn + Công nghệ sử dụng + Kết quả đo lường được (VD: Thiết kế 9 bảng CSDL chuẩn 3NF, tích hợp phân quyền 3 vai trò & Chatbot).
6. Chuẩn bị thêm phiên bản CV tiếng Anh: Rất cần thiết khi ứng tuyển các doanh nghiệp đa quốc gia như Bosch (BGSV), Money Forward Vietnam hay FPT Software.

Mẹo nhanh: Bạn có thể dùng ngay Trình Tạo CV IT trực tuyến ngay trên thanh menu website để tự sinh bản CV chuẩn A4 và xuất ra PDF miễn phí!""",
            "news_cv_interview.jpg",
            "Tổng hợp từ TopCV Career Guide",
            418,
            "2026-12-14",
        ),
        (
            "Bức tranh Lương IT Việt Nam 2026: Từ Thực tập sinh đến Senior & Nghệ thuật Deal lương",
            "buc-tranh-luong-it-viet-nam-va-cach-deal-luong",
            "Thị trường & Lương",
            "Cập nhật khung lương thực tế trên TopCV & ITviec (Thực tập sinh 2–6 triệu đến Senior 25–35+ triệu) cùng bí quyết đàm phán thu nhập & chế độ thực tập khéo léo.",
            """Hiểu rõ mặt bằng thu nhập thực tế giúp sinh viên và kỹ sư trẻ tự tin định giá năng lực bản thân, tránh rơi vào tình trạng chọn đại mức lương quá thấp hoặc đặt kỳ vọng thiếu thực tế.

1. Khung thu nhập tham khảo ngành CNTT tại Việt Nam (theo số liệu tin tuyển dụng TopCV & ITviec 2026):
- Thực tập sinh (Internship / OJT): Phổ biến từ 2.5 – 6 triệu VNĐ/tháng (một số chương trình thực tập theo dự án thực tế có thưởng đạt 7 – 10+ triệu), đi kèm quyền lợi quan trọng là Mentor hướng dẫn và hỗ trợ đóng dấu mộc báo cáo thực tập.
- Fresher / Entry-level (0–1 năm kinh nghiệm): 8 – 15 triệu VNĐ/tháng (triển khai phần mềm, Backend PHP/Java/.NET, QA/Tester, Data Analyst mới ra trường).
- Junior / Middle (1–3 năm kinh nghiệm): 13 – 22 triệu VNĐ/tháng (BA phần mềm, Mobile Flutter, Frontend React/TypeScript, Cloud/SOC).
- Senior / Fullstack (4+ năm kinh nghiệm): 22 – 35+ triệu VNĐ/tháng trở lên.

2. Nghệ thuật Deal lương thông minh:
- Theo thống kê NBER được TopCV trích dẫn, hơn 50% ứng viên thường gật đầu ngay với mức đề nghị đầu tiên mà không trao đổi thêm về gói phúc lợi (phụ cấp ăn trưa, gửi xe, bảo hiểm, thưởng dự án, lịch xét tăng lương 2 lần/năm).
- Hãy luôn quy đổi trước mức lương mong muốn giữa Gross và Net bằng Công cụ Tính lương Gross ↔ Net trên hệ thống trước khi bước vào vòng phỏng vấn HR!""",
            "news_ai_salary.jpg",
            "Số liệu thị trường TopCV & ITviec",
            509,
            "2026-12-18",
        ),
        (
            "Xu hướng tuyển dụng IT 2026–2027: AI Engineering, LLM QA, Cloud Security & Hybrid",
            "xu-huong-tuyen-dung-it-2026-2027-ai-cloud",
            "Xu hướng Công nghệ",
            "Các công ty công nghệ hàng đầu đang ưu tiên kỹ sư biết làm chủ AI trong phát triển phần mềm, kiểm thử hệ thống AI (LLM QA), bảo mật đám mây AWS/SOC và mô hình làm việc Hybrid linh hoạt.",
            """Khảo sát các tin tuyển dụng mới nhất cuối năm 2026 từ các tập đoàn công nghệ (MB Bank, FPT IS, Bosch BGSV, Money Forward Vietnam, bbv Vietnam, NextEdge) cho thấy 4 dịch chuyển lớn mà sinh viên CNTT nên nắm bắt ngay:

1. Lập trình viên "AI-First" nhưng làm chủ kiến trúc: Doanh nghiệp đánh giá rất cao ứng viên biết sử dụng công cụ AI để tăng tốc độ lập trình và kiểm thử, nhưng đồng thời phải hiểu sâu cấu trúc dữ liệu, cơ sở dữ liệu quan hệ, bảo mật và không phụ thuộc mù quáng vào code sinh tự động.
2. Nghề mới bùng nổ — AI Quality Engineer (LLM QA): Bên cạnh kiểm thử truyền thống (Manual/API/Automation), nhiều doanh nghiệp mở vị trí kiểm thử chất lượng AI Agents, xây dựng bộ benchmark và tự động hóa đánh giá trên CI/CD.
3. Cloud Security & SOC mở rộng về ĐBSCL: Không chỉ tập trung ở Hà Nội và TP.HCM, các vị trí An ninh mạng (AWS, IAM, SIEM, Quản trị hệ thống) đã xuất hiện văn phòng tuyển dụng ngay tại Cần Thơ và Đồng Tháp.
4. Văn hóa làm việc Hybrid (lên văn phòng 1–2 ngày/tuần), Remote-first và chính sách No OT trở thành tiêu chuẩn cạnh tranh thu hút nhân tài công nghệ trẻ.""",
            "company_office_tech.jpg",
            "Phân tích dữ liệu ITviec 12/2026",
            287,
            "2026-12-21",
        ),
    ]
    cur.executemany(
        """INSERT OR IGNORE INTO articles
        (title, slug, category, summary, content, cover_image, source_ref, views_count, published_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        articles_data,
    )


def seed_sample_notifications(cur: sqlite3.Cursor):
    notifs = [
        (
            6,
            "🎉 Lời mời phỏng vấn từ Viettel Solutions",
            "Hồ sơ của bạn cho vị trí Thực tập sinh Lập trình Web đã được duyệt sang vòng Phỏng vấn. Xem lịch hẹn chi tiết!",
            "/candidate?tab=apps",
            0,
        ),
        (
            6,
            "👀 FPT Software đang xem xét hồ sơ của bạn",
            "Bộ phận Tuyển dụng FPT Software đã tiếp nhận CV vị trí Thực tập sinh Fullstack Web Developer.",
            "/candidate?tab=apps",
            0,
        ),
        (
            3,
            "📨 Hồ sơ ứng tuyển mới: Phạm Minh Khôi",
            "Sinh viên Phạm Minh Khôi (GPA 3.45 - ĐH Đồng Tháp) vừa ứng tuyển vào vị trí Thực tập sinh Lập trình Web.",
            "/employer?tab=applications",
            0,
        ),
        (
            1,
            "📊 Cập nhật dữ liệu thị trường CNTT 2026",
            "Hệ thống đã cập nhật 8 doanh nghiệp đối tác hàng đầu, 14 tin tuyển dụng & thực tập và 4 bài cẩm nang nghề nghiệp mới.",
            "/admin",
            0,
        ),
    ]
    for uid, title, msg, link, is_read in notifs:
        exists = cur.execute("SELECT id FROM users WHERE id = ?", (uid,)).fetchone()
        if exists:
            cur.execute(
                "INSERT INTO notifications (user_id, title, message, link, is_read) VALUES (?, ?, ?, ?, ?)",
                (uid, title, msg, link, is_read),
            )


def seed_initial_data(cur: sqlite3.Cursor):
    pw = hash_password("123456")

    sample_cv_name = "CV_Mau_SinhVien_CNTT.html"
    sample_cv_path = os.path.join(UPLOAD_DIR, sample_cv_name)
    if not os.path.exists(sample_cv_path):
        with open(sample_cv_path, "w", encoding="utf-8") as f:
            f.write(
                """<!DOCTYPE html><html lang="vi"><head><meta charset="utf-8"><title>CV Sinh Viên CNTT - Phạm Minh Khôi</title>
                <style>body{font-family:Segoe UI,Arial,sans-serif;max-width:780px;margin:32px auto;padding:34px;border:1px solid #e2e8f0;border-radius:14px;color:#1e293b;line-height:1.65}
                h1{color:#008a3d;margin:0 0 4px}h2{color:#0b3b2b;border-bottom:2px solid #bbf7d0;padding-bottom:6px;margin-top:24px;font-size:17px}.tag{display:inline-block;background:#ecfdf5;color:#047857;padding:3px 11px;border-radius:99px;font-size:13px;font-weight:600;margin:2px}</style></head>
                <body><h1>PHẠM MINH KHÔI</h1><p><strong>Sinh viên năm 4 - Ngành Công nghệ Thông tin (480201)</strong> | Trường Đại học Đồng Tháp</p>
                <p>Email: sinhvien@dthu.edu.vn | SĐT: 0918 234 567 | GitHub: github.com/minhkhoi-it</p>
                <h2>Mục tiêu nghề nghiệp</h2><p>Mong muốn tham gia chương trình Thực tập sinh / Fresher Phát triển Web để vận dụng kiến thức lập trình Backend, Cơ sở dữ liệu và học hỏi quy trình phát triển phần mềm thực tế tại doanh nghiệp.</p>
                <h2>Học vấn</h2><p><strong>Trường Đại học Đồng Tháp (2023 - 2027)</strong><br>Chuyên ngành: Công nghệ Thông tin | GPA: 3.45 / 4.0</p>
                <h2>Kỹ năng chuyên môn</h2><div><span class="tag">Python</span><span class="tag">PHP / MySQL</span><span class="tag">JavaScript / React</span><span class="tag">HTML5 / CSS3</span><span class="tag">Git / GitHub</span><span class="tag">RESTful API</span></div>
                <h2>Dự án học tập tiêu biểu</h2><ul><li><strong>Website Giới thiệu việc làm & Thực tập CNTT (STIN2302_40):</strong> Phân tích thiết kế CSDL 9 bảng chuẩn 3NF, tìm kiếm đa tiêu chí, Chatbot tư vấn việc làm, nộp & duyệt CV theo phân quyền 3 vai trò.</li></ul></body></html>"""
            )

    # 1. Users (1 Admin, 8 Nhà tuyển dụng doanh nghiệp thật, 2 Sinh viên ĐH Đồng Tháp)
    users_data = [
        ("Quản trị viên Hệ thống", "admin@dthu.edu.vn", pw, "02773881518", "admin"),
        ("Nguyễn Hoàng Nam (HR FPT Software)", "hr@fptsoftware.vn", pw, "0903111222", "employer"),
        ("Trần Thanh Thảo (HR Viettel Đồng Tháp)", "tuyendung@viettel.com.vn", pw, "0988333444", "employer"),
        ("Lê Quốc Bảo (HR Mekong Digital)", "hr@mekongtech.vn", pw, "0919555666", "employer"),
        ("Đặng Minh Tuấn (HR VNG)", "talent@vng.com.vn", pw, "0938777888", "employer"),
        ("Phạm Minh Khôi", "sinhvien@dthu.edu.vn", pw, "0918234567", "candidate"),
        ("Lê Thị Ngọc Hân", "ngochan.it@dthu.edu.vn", pw, "0945678910", "candidate"),
        ("Nguyễn Thu Hà (Talent MB Bank IT)", "careers@mbbank.com.vn", pw, "02462661088", "employer"),
        ("Trần Quang Vinh (HR FPT IS)", "tuyendung@fpt-is.com", pw, "02873007373", "employer"),
        ("Lý Minh Châu (HR Bosch BGSV)", "hr@bosch-vietnam.vn", pw, "02838128000", "employer"),
        ("Võ Ngọc Ánh (HR Money Forward VN)", "recruit@moneyforward.vn", pw, "02835358899", "employer"),
    ]
    cur.executemany(
        "INSERT INTO users (full_name, email, password_hash, phone, role) VALUES (?, ?, ?, ?, ?)",
        users_data,
    )

    # 2. Candidate Profiles (id user 6 & 7)
    candidates_data = [
        (
            6,
            "Trường Đại học Đồng Tháp",
            "Công nghệ Thông tin (480201)",
            "0023410123",
            3.45,
            2027,
            "Python, PHP, MySQL, JavaScript, HTML/CSS, ReactJS, Git",
            "https://github.com/minhkhoi-it",
            "Phường Cao Lãnh, tỉnh Đồng Tháp",
            "Sinh viên năm cuối ngành CNTT Trường ĐH Đồng Tháp đam mê phát triển Web Backend và Thiết kế Cơ sở dữ liệu. Chăm chỉ, ham học hỏi và sẵn sàng đi thực tập toàn thời gian.",
            "1. Website Giới thiệu Việc làm & Thực tập CNTT (STIN2302_40): Thiết kế 9 bảng CSDL chuẩn 3NF, phân quyền 3 vai trò, tích hợp Chatbot nối CSDL & Trình tạo CV PDF.\n2. Hệ thống Quản lý Thư viện Sinh viên (PHP + MySQL): Quản lý mượn trả sách, tìm kiếm nhanh và xuất thống kê.",
            sample_cv_name,
        ),
        (
            7,
            "Trường Đại học Đồng Tháp",
            "Khoa học Máy tính — CNPM (480101)",
            "0023410456",
            3.62,
            2027,
            "Manual Test, Test Case, Automation Test, SQL, Postman, Jira, Figma, UML",
            "https://github.com/ngochan-qa",
            "Phường Cao Lãnh, tỉnh Đồng Tháp",
            "Yêu thích lĩnh vực Kiểm thử phần mềm (QA/Tester) và Phân tích nghiệp vụ (BA). Cẩn thận, tư duy logic tốt, có khả năng viết Test Case và tài liệu SRS.",
            "1. Kiểm thử hệ thống Thương mại Điện tử MiniShop: Viết 120+ Test Case chức năng, kiểm thử API bằng Postman và quản lý Bug trên Jira.\n2. Thiết kế đặc tả SRS & Prototype Figma cho ứng dụng Đặt lịch phòng học thông minh.",
            sample_cv_name,
        ),
    ]
    cur.executemany(
        """INSERT INTO candidate_profiles
        (user_id, university, major, student_code, gpa, graduation_year, skills, github_url, address, bio, projects, default_cv)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        candidates_data,
    )

    # 3. 8 Doanh nghiệp IT đối tác thực tế (kèm cover_image cục bộ siêu sắc nét!)
    companies_data = [
        (
            2, "FPT Software", "0101248141", "FPT", "#ea580c", "company_office_tech.jpg",
            "Phát triển Phần mềm & Xuất khẩu CNTT", "10.000+ nhân sự", "https://fptsoftware.com",
            "TP. Hồ Chí Minh", "Lô T2, Đường D1, Khu Công nghệ cao, TP. Thủ Đức, TP.HCM & Chi nhánh Cần Thơ",
            "Công ty xuất khẩu phần mềm lớn nhất Việt Nam, thường xuyên tổ chức chương trình thực tập sinh CNTT On-Job-Training (OJT) có trợ cấp, cấp chứng chỉ và tuyển thẳng Fresher.",
            1,
        ),
        (
            3, "Viettel Solutions (Chi nhánh Đồng Tháp)", "0100109106", "VT", "#dc2626", "company_campus_mekong.jpg",
            "Viễn thông, Chuyển đổi số & An toàn thông tin", "1.000 - 5.000 nhân sự", "https://solutions.viettel.vn",
            "Đồng Tháp", "Số 126 Nguyễn Huệ, TP. Cao Lãnh, tỉnh Đồng Tháp",
            "Tổng Công ty Giải pháp Doanh nghiệp Viettel triển khai các dự án Chính quyền số, Y tế số, Giáo dục thông minh tại Đồng Tháp và khu vực Đồng bằng sông Cửu Long.",
            1,
        ),
        (
            4, "Công ty Phần mềm Mekong Digital", "1402156789", "MK", "#0284c7", "company_campus_mekong.jpg",
            "Thiết kế Web, ERP & Giải pháp Nông nghiệp số", "50 - 200 nhân sự", "https://mekongtech.vn",
            "Cần Thơ", "Số 88 Đường 3/2, Quận Ninh Kiều, TP. Cần Thơ (Hỗ trợ VP Cao Lãnh)",
            "Doanh nghiệp phần mềm năng động tại ĐBSCL chuyên xây dựng hệ thống Web/App thương mại điện tử, quản trị doanh nghiệp và IoT nông nghiệp thông minh. Đối tác thực tập thân thiết của sinh viên DThU.",
            1,
        ),
        (
            5, "VNG Corporation", "0303490096", "VNG", "#0d9488", "company_office_tech.jpg",
            "Cloud, AI, Fintech & Nền tảng số", "2.000 - 5.000 nhân sự", "https://vng.com.vn",
            "TP. Hồ Chí Minh", "Z06 Đường số 13, Khu chế xuất Tân Thuận, Quận 7, TP.HCM",
            "Kỳ lân công nghệ hàng đầu Việt Nam với hệ sinh thái Zalo, ZaloPay, VNG Cloud và chương trình VNG Tech Fresher / Internship dành cho tài năng trẻ ngành CNTT.",
            1,
        ),
        (
            8, "MB Bank — Khối CNTT (MBIT)", "0100283873", "MB", "#1d4ed8", "company_office_tech.jpg",
            "Ngân hàng Số & Fintech Product (Java / Go / Data)", "1.000+ kỹ sư IT", "https://mbbank.com.vn",
            "Hà Nội", "Số 18 Lê Văn Lương, Cầu Giấy, Hà Nội & Trung tâm CNTT TP.HCM",
            "Ngân hàng Số hàng đầu Việt Nam phục vụ hơn 30 triệu khách hàng với hơn 1.000 kỹ sư MBITers; vinh danh Vietnam Best IT Companies (4.8/5 sao) với hệ sinh thái Java, Go, Data & Cloud Security.",
            1,
        ),
        (
            9, "FPT IS (Hệ thống Thông tin FPT)", "0104128565", "FIS", "#059669", "company_office_tech.jpg",
            "AI Software, Chuyển đổi số & Hệ thống ERP", "1.000+ nhân sự", "https://fpt-is.com",
            "TP. Hồ Chí Minh", "Tòa nhà FPT Tân Thuận, Quận 7, TP.HCM & Trụ sở Hà Nội",
            "Thành viên Tập đoàn FPT chuyên phát triển sản phẩm công nghệ Made by FPT, chuyển đổi số y tế, tài chính công, ERP và AI ứng dụng trên nền tảng Java, .NET, SQL, React Native.",
            1,
        ),
        (
            10, "Bosch Global Software Technologies (BGSV)", "0310474123", "BGS", "#7c3aed", "company_office_tech.jpg",
            "IT Product, Automotive & Enterprise Software (Đức)", "1.000+ kỹ sư", "https://www.bosch-softwaretechnologies.com",
            "TP. Hồ Chí Minh", "Tòa nhà Etown 2, 364 Cộng Hòa, Tân Bình, TP.HCM & Hà Nội",
            "Trung tâm phát triển phần mềm đầu tiên của Tập đoàn Robert Bosch (Đức) tại Đông Nam Á, chuyên nghiên cứu giải pháp kỹ thuật phần mềm, AI, công nghệ ô tô và hệ thống doanh nghiệp toàn cầu.",
            1,
        ),
        (
            11, "Money Forward Vietnam", "0315234890", "MFV", "#0f766e", "company_campus_mekong.jpg",
            "Fintech SaaS B2B (100% Nhật Bản — No OT)", "301 - 500 nhân sự", "https://moneyforward.vn",
            "TP. Hồ Chí Minh", "Quận 1, TP. Hồ Chí Minh & Chi nhánh Hà Nội",
            "Công ty Fintech hàng đầu Nhật Bản phát triển nền tảng SaaS MF Cloud Series & Money Forward ME; môi trường làm việc chuẩn quốc tế, văn hóa No OT, đạt giải Vietnam Best IT Companies 2026.",
            1,
        ),
    ]
    cur.executemany(
        """INSERT INTO companies
        (user_id, company_name, tax_code, logo_text, logo_color, cover_image, industry, company_size, website, city, address, description, is_verified)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        companies_data,
    )

    # 4. 6 Danh mục chuyên ngành CNTT
    categories_data = [
        ("Phát triển Web (Frontend / Backend)", "phat-trien-web", "🌐"),
        ("Lập trình Di động (Mobile App)", "mobile-app", "📱"),
        ("Kiểm thử phần mềm (Tester / QA-QC)", "kiem-thu-phan-mem", "🧪"),
        ("Dữ liệu & Trí tuệ nhân tạo (Data / AI)", "du-lieu-ai", "🤖"),
        ("Mạng, Hệ thống & An toàn thông tin", "mang-bao-mat", "🛡️"),
        ("Phân tích nghiệp vụ & Thiết kế (BA / UI-UX)", "ba-ui-ux", "🎨"),
    ]
    cur.executemany(
        "INSERT INTO categories (name, slug, icon) VALUES (?, ?, ?)",
        categories_data,
    )

    # 5. 14 Tin tuyển dụng & Thực tập CNTT thực tế (kết hợp dữ liệu thật từ ITviec, TopCV & ĐBSCL)
    jobs_data = [
        (
            2, 1,
            "Thực tập sinh Lập trình Web (PHP / Python / MySQL)",
            "internship", "Thực tập sinh", "Tại văn phòng", "Đồng Tháp",
            "Số 126 Nguyễn Huệ, TP. Cao Lãnh, tỉnh Đồng Tháp",
            3.0, 5.0, "3 - 5 triệu", 5,
            "Sinh viên năm 3, năm 4 ngành CNTT",
            "PHP, Python, MySQL, HTML/CSS, JavaScript",
            "- Tham gia hỗ trợ phát triển các phân hệ Web cổng thông tin điện tử và phần mềm chuyển đổi số cho cơ quan, doanh nghiệp tại Đồng Tháp.\n- Thiết kế cơ sở dữ liệu quan hệ, viết truy vấn SQL và xây dựng chức năng CRUD, báo cáo thống kê.\n- Được kỹ sư nhiều kinh nghiệm (Mentor) hướng dẫn trực tiếp và hỗ trợ xác nhận dấu mộc báo cáo thực tập tốt nghiệp.",
            "- Sinh viên năm 3 hoặc năm 4 chuyên ngành Công nghệ thông tin (480201), Khoa học máy tính (480101).\n- Nắm vững kiến thức nền tảng về lập trình Web (PHP hoặc Python) và hệ quản trị CSDL MySQL/SQL Server.\n- Đảm bảo thời gian thực tập tối thiểu 3 - 4 ngày/tuần.",
            "- Trợ cấp thực tập từ 3.000.000 - 5.000.000 VNĐ/tháng theo năng lực.\n- Hỗ trợ đầy đủ số liệu, xác nhận thực tập và đóng dấu mộc báo cáo thực tập cho sinh viên.\n- Cơ hội ký hợp đồng nhân viên chính thức ngay sau khi tốt nghiệp.",
            "2027-03-30", 1, 184, "approved",
        ),
        (
            1, 1,
            "Thực tập sinh Fullstack Web Developer (ReactJS / Java / Python)",
            "internship", "Thực tập sinh (OJT)", "Hybrid", "TP. Hồ Chí Minh",
            "Khu Công nghệ cao, TP. Thủ Đức, TP.HCM",
            4.0, 6.0, "4 - 6 triệu", 15,
            "Không yêu cầu kinh nghiệm",
            "ReactJS, Python, Java, SQL, Git",
            "- Tham gia khóa đào tạo thực chiến On-Job-Training (OJT) tại FPT Software Academy.\n- Phát triển giao diện Frontend bằng ReactJS/HTML5/CSS3 và tích hợp RESTful API với hệ thống Backend.\n- Làm việc theo quy trình Agile/Scrum chuẩn quốc tế.",
            "- Sinh viên năm cuối ngành CNTT hoặc mới tốt nghiệp dưới 6 tháng.\n- Có kiến thức cơ bản về lập trình hướng đối tượng (OOP), CSDL SQL và HTML/CSS/JS.\n- Tư duy logic tốt, chủ động học hỏi công nghệ mới.",
            "- Học bổng / Trợ cấp thực tập 4 - 6 triệu VNĐ/tháng.\n- Cấp chứng chỉ hoàn thành kỳ thực tập OJT tại FPT Software.\n- Xét tuyển thẳng lên vị trí Fresher mức lương 10 - 15 triệu sau kỳ thực tập.",
            "2027-02-28", 1, 342, "approved",
        ),
        (
            3, 3,
            "Thực tập sinh Kiểm thử phần mềm (Software Tester / QA Intern)",
            "internship", "Thực tập sinh", "Tại văn phòng", "Cần Thơ",
            "Số 88 Đường 3/2, Quận Ninh Kiều, TP. Cần Thơ",
            2.5, 4.5, "2.5 - 4.5 triệu", 4,
            "Không yêu cầu kinh nghiệm",
            "Manual Test, Test Case, SQL, Postman, Jira",
            "- Đọc hiểu tài liệu yêu cầu phần mềm (SRS/Use Case) cho các dự án Website và Mobile App.\n- Thiết kế Test Scenario, viết Test Case và thực hiện kiểm thử chức năng, giao diện.\n- Ghi nhận lỗi (Bug) lên Jira và phối hợp với lập trình viên để kiểm tra lại.",
            "- Sinh viên năm 3, năm 4 ngành CNTT yêu thích công việc kiểm thử và đảm bảo chất lượng phần mềm.\n- Cẩn thận, tỉ mỉ, biết truy vấn SQL cơ bản để kiểm tra dữ liệu.\n- Biết sử dụng Postman là một điểm cộng lớn.",
            "- Phụ cấp thực tập hàng tháng + thưởng dự án.\n- Hỗ trợ dấu mộc thực tập và hướng dẫn đề tài khóa luận tốt nghiệp.\n- Linh hoạt lịch học trên trường cho sinh viên.",
            "2027-03-15", 1, 215, "approved",
        ),
        (
            6, 1,
            "Thực tập sinh .NET / Java Spring Developer (Hỗ trợ dấu mộc)",
            "internship", "Thực tập sinh", "Tại văn phòng", "TP. Hồ Chí Minh",
            "Tòa nhà FPT Tân Thuận, Quận 7, TP.HCM",
            3.0, 5.0, "3 - 5 triệu", 10,
            "Không yêu cầu kinh nghiệm",
            "ASP.NET, C#, Java Spring, SQL Server, REST API",
            "- Tham gia đội ngũ phát triển giải pháp chuyển đổi số, phần mềm quản trị doanh nghiệp ERP và hệ thống y tế thông minh Made by FPT.\n- Được đào tạo bài bản quy trình phát triển Backend bằng ASP.NET Core / C# hoặc Java Spring Boot.",
            "- Sinh viên năm 3, năm 4 chuyên ngành CNTT, Kỹ thuật phần mềm.\n- Nắm vững OOP, C#/.NET hoặc Java và truy vấn SQL cơ bản.\n- Đọc hiểu tài liệu kỹ thuật tiếng Anh cơ bản.",
            "- Phụ cấp thực tập 3 - 5 triệu/tháng + thưởng hiệu quả dự án.\n- Xác nhận dấu mộc báo cáo thực tập, cơ hội trở thành nhân viên chính thức FPT IS.\n- Tham gia team building, đào tạo kỹ năng mềm miễn phí.",
            "2027-04-05", 1, 268, "approved",
        ),
        (
            5, 5,
            "Security Operations (SOC) & Cloud Security Engineer (AWS / IAM)",
            "fulltime", "Junior - Middle", "Tại văn phòng", "Cần Thơ",
            "Khu vực Quận Ninh Kiều, TP. Cần Thơ & CN TP.HCM",
            15.0, 25.0, "15 - 25 triệu", 3,
            "Từ 1 năm kinh nghiệm (Hoặc SV An ninh mạng giỏi)",
            "Cybersecurity, AWS, Cloud Security, SIEM, Linux, Networking",
            "- Giám sát vận hành trung tâm an ninh mạng (SOC), phân tích cảnh báo SIEM và ứng cứu sự cố bảo mật hệ thống ngân hàng số & điện toán đám mây.\n- Quản trị định danh và phân quyền truy cập AWS IAM, SSO và kiểm thử lỗ hổng hạ tầng.",
            "- Tốt nghiệp ngành An ninh mạng (480208), Mạng máy tính hoặc CNTT.\n- Nắm vững kiến thức TCP/IP, Linux, Cloud AWS/IAM và công cụ giám sát bảo mật.\n- Có khả năng đọc hiểu tài liệu tiếng Anh chuyên ngành.",
            "- Thu nhập cạnh tranh 15 - 25 triệu + lương tháng 13 + thưởng hiệu suất.\n- Hưởng 100% lương thử việc, 14 ngày phép năm, hỗ trợ thi chứng chỉ bảo mật quốc tế.",
            "2027-04-12", 1, 310, "approved",
        ),
        (
            7, 3,
            "AI Quality Engineer (LLM QA / Automation Test Python)",
            "fulltime", "Junior - Senior", "Hybrid", "TP. Hồ Chí Minh",
            "Tòa nhà Etown 2, 364 Cộng Hòa, Tân Bình, TP.HCM",
            18.0, 30.0, "18 - 30 triệu", 3,
            "Từ 1 - 2 năm kinh nghiệm QA/Automation",
            "QA QC, Automation Test, Python, LLM, API, CI/CD",
            "- Xây dựng chiến lược kiểm thử tự động (SDET) cho hệ thống phần mềm doanh nghiệp và các nền tảng ứng dụng AI Agents / LLM.\n- Thiết kế bộ benchmark đánh giá độ chính xác AI, kiểm thử API tự động tích hợp trong quy trình CI/CD.",
            "- Nền tảng vững về kiểm thử phần mềm (Automation Test, API Testing) và lập trình Python.\n- Yêu thích công nghệ AI/LLM, tư duy phân tích hệ thống chặt chẽ.\n- Giao tiếp tiếng Anh tốt trong môi trường kỹ sư quốc tế.",
            "- Lương 18 - 30 triệu/tháng + lương tháng 13 + thưởng gắn bó.\n- Chính sách làm việc Hybrid linh hoạt, bảo hiểm chăm sóc sức khỏe cao cấp Bosch.",
            "2027-04-18", 1, 389, "approved",
        ),
        (
            8, 1,
            "Software Engineer (Python / Ruby / ReactJS — No OT Culture)",
            "fresher", "Fresher - Junior", "Hybrid", "TP. Hồ Chí Minh",
            "Quận 1, TP. Hồ Chí Minh",
            14.0, 24.0, "14 - 24 triệu", 5,
            "Dưới 1 năm kinh nghiệm / SV mới tốt nghiệp",
            "Python, ReactJS, TypeScript, SQL, Docker, Git",
            "- Phát triển sản phẩm Fintech SaaS B2B (MF Cloud Series) phục vụ hàng trăm nghìn doanh nghiệp Nhật Bản.\n- Tham gia từ khâu phân tích thiết kế tính năng, viết code sạch, viết Unit Test đến triển khai trên Cloud.",
            "- Sinh viên mới ra trường hoặc dưới 1 năm kinh nghiệm ngành CNTT, Khoa học máy tính.\n- Tư duy thuật toán & CSDL tốt, thành thạo ít nhất 1 ngôn ngữ Web (Python, ReactJS, TypeScript hoặc Ruby).\n- Có khả năng đọc viết tiếng Anh khá.",
            "- Thu nhập 14 - 24 triệu/tháng + xét tăng lương 2 lần/năm.\n- Văn hóa Nhật Bản chuẩn No OT, cấp MacBook Pro làm việc, 15 ngày phép năm.",
            "2027-04-22", 0, 294, "approved",
        ),
        (
            3, 1,
            "Lập trình viên Backend PHP / Laravel (Fresher - Junior)",
            "fresher", "Fresher / Junior", "Tại văn phòng", "Cần Thơ",
            "Số 88 Đường 3/2, Quận Ninh Kiều, TP. Cần Thơ",
            9.0, 14.0, "9 - 14 triệu", 3,
            "Từ 0 - 1 năm kinh nghiệm",
            "PHP, Laravel, MySQL, REST API, Docker",
            "- Phát triển và bảo trì hệ thống Website thương mại điện tử, cổng quản lý doanh nghiệp bằng PHP (Laravel/MVC) và MySQL.\n- Tối ưu hóa truy vấn CSDL, phân quyền người dùng và bảo mật ứng dụng Web.",
            "- Tốt nghiệp Cao đẳng/Đại học chuyên ngành Công nghệ thông tin.\n- Thành thạo PHP, mô hình MVC, MySQL và Git.\n- Đã từng hoàn thành đồ án Website hoàn chỉnh là lợi thế lớn.",
            "- Lương cứng 9 - 14 triệu + thưởng hiệu quả dự án + lương tháng 13.\n- Đóng đầy đủ BHXH, BHYT theo quy định; xét tăng lương 2 lần/năm.",
            "2027-04-10", 0, 224, "approved",
        ),
        (
            2, 5,
            "Chuyên viên Quản trị Mạng & An toàn thông tin",
            "fulltime", "Nhân viên chính thức", "Tại văn phòng", "Đồng Tháp",
            "TP. Cao Lãnh, tỉnh Đồng Tháp",
            12.0, 18.0, "12 - 18 triệu", 2,
            "Từ 1 năm kinh nghiệm (Hoặc SV Giỏi)",
            "Linux, Windows Server, Networking, Firewall, Security",
            "- Vận hành hệ thống máy chủ (Linux/Windows Server), hệ thống mạng LAN/WAN và hạ tầng trung tâm dữ liệu cho khách hàng doanh nghiệp, cơ quan nhà nước tại Đồng Tháp.\n- Giám sát an toàn thông tin, sao lưu phục hồi cơ sở dữ liệu định kỳ.",
            "- Tốt nghiệp Đại học ngành CNTT, An ninh mạng hoặc Mạng máy tính.\n- Hiểu biết vững về TCP/IP, Routing/Switching, Linux Server, Firewall.",
            "- Thu nhập hấp dẫn 12 - 18 triệu/tháng + phụ cấp công tác.\n- Chế độ phúc lợi Tập đoàn Viettel, nghỉ phép 12 ngày/năm, khám sức khỏe định kỳ.",
            "2027-03-25", 0, 167, "approved",
        ),
        (
            4, 4,
            "Fresher Data Analyst & AI Engineer (Python / SQL)",
            "fresher", "Fresher", "Hybrid", "TP. Hồ Chí Minh",
            "VNG Campus, Quận 7, TP.HCM",
            14.0, 22.0, "14 - 22 triệu", 6,
            "Sinh viên mới ra trường / GPA >= 3.0",
            "Python, SQL, PowerBI, Machine Learning, Pandas, AI",
            "- Thu thập, làm sạch và phân tích dữ liệu người dùng trên các sản phẩm số hàng triệu người dùng.\n- Xây dựng báo cáo trực quan hóa dữ liệu (Dashboard) và hỗ trợ huấn luyện mô hình gợi ý thông minh.",
            "- Sinh viên năm cuối hoặc mới tốt nghiệp ngành CNTT, Khoa học dữ liệu, Khoa học máy tính.\n- Thành thạo truy vấn SQL nâng cao và lập trình Python (Pandas, NumPy).\n- Tư duy phân tích số liệu và giải quyết vấn đề tốt.",
            "- Mức lương khởi điểm cạnh tranh 14 - 22 triệu VNĐ/tháng.\n- Miễn phí ăn trưa, phòng Gym, xe đưa đón tại VNG Campus.",
            "2027-04-05", 1, 410, "approved",
        ),
        (
            5, 4,
            "IT Freshers 2027 — Tài năng Công nghệ (Java / Go / Data)",
            "fresher", "Fresher Talent", "Hybrid", "Hà Nội",
            "18 Lê Văn Lương, Cầu Giấy, Hà Nội",
            12.0, 20.0, "12 - 20 triệu", 12,
            "Sinh viên năm cuối / Dưới 1 năm kinh nghiệm",
            "Java, Go, SQL, Microservices, Data Engineering, AI",
            "- Chương trình phát triển tài năng trẻ khối CNTT ngân hàng số (MBITers) dành cho sinh viên năm cuối và kỹ sư trẻ.\n- Được xoay vòng trải nghiệm các dự án Core Banking, Mobile App >10 triệu người dùng, Data Platform và Applied AI.",
            "- Sinh viên năm cuối hoặc mới tốt nghiệp chuyên ngành CNTT, KHMT, Khoa học dữ liệu.\n- Nắm chắc cấu trúc dữ liệu & giải thuật, OOP (Java/Go/Python) và CSDL SQL.",
            "- Thu nhập khởi điểm 12 - 20 triệu/tháng + thưởng ngân hàng cực hấp dẫn.\n- Được đào tạo bởi đội ngũ chuyên gia kiến trúc hệ thống quy mô lớn.",
            "2027-04-28", 1, 355, "approved",
        ),
        (
            1, 2,
            "Lập trình viên Mobile Flutter / React Native",
            "fulltime", "Junior / Middle", "Hybrid", "Đà Nẵng",
            "FPT Complex, Quận Ngũ Hành Sơn, Đà Nẵng",
            15.0, 25.0, "15 - 25 triệu", 4,
            "Từ 1 năm kinh nghiệm",
            "Flutter, Dart, React Native, Firebase, REST API",
            "- Phát triển ứng dụng di động đa nền tảng (iOS & Android) cho khách hàng Nhật Bản, Châu Âu và thị trường trong nước.\n- Tối ưu hiệu năng giao diện, tích hợp Push Notification và bảo mật API.",
            "- Có kinh nghiệm phát triển Mobile App bằng Flutter hoặc React Native.\n- Nắm vững quy trình đưa ứng dụng lên App Store và Google Play.",
            "- Mức lương 15 - 25 triệu + thưởng dự án Onsite/Offshore.\n- Bảo hiểm sức khỏe FPT Care cho bản thân và gia đình.",
            "2027-03-20", 0, 182, "approved",
        ),
        (
            6, 6,
            "Nhân viên Triển khai & Phân tích Nghiệp vụ Phần mềm (BA Fresher)",
            "fresher", "Fresher", "Tại văn phòng", "Đồng Tháp",
            "Hỗ trợ dự án Y tế số & Giáo dục thông minh tại Đồng Tháp - Cần Thơ",
            8.0, 15.0, "8 - 15 triệu", 4,
            "Không yêu cầu kinh nghiệm",
            "BA, SQL, SRS, UML, Triển khai phần mềm, Giao tiếp",
            "- Khảo sát nghiệp vụ, cài đặt cấu hình và hướng dẫn sử dụng hệ thống phần mềm quản lý bệnh viện, cổng thông tin điện tử cho khách hàng khu vực Đồng Tháp và miền Tây.\n- Viết tài liệu đặc tả yêu cầu (SRS), truy vấn SQL kiểm tra số liệu báo cáo.",
            "- Tốt nghiệp Đại học/Cao đẳng ngành CNTT, Hệ thống thông tin hoặc Sư phạm Tin học.\n- Biết sử dụng SQL cơ bản, vẽ sơ đồ UML/Use Case và giao tiếp hướng dẫn khách hàng tốt.",
            "- Lương cứng 8 - 15 triệu/tháng (không yêu cầu kinh nghiệm, được đào tạo từ đầu).\n- Phụ cấp công tác, BHXH đầy đủ và lộ trình thăng tiến lên Senior BA / PM.",
            "2027-04-18", 0, 231, "approved",
        ),
        (
            3, 6,
            "Thực tập sinh Phân tích nghiệp vụ & Thiết kế UI/UX (BA / Figma)",
            "internship", "Thực tập sinh", "Remote", "Remote / Làm từ xa",
            "Làm việc Remote linh hoạt (Họp online hàng ngày)",
            2.5, 4.5, "2.5 - 4.5 triệu", 3,
            "Sinh viên CNTT năm 3 - 4",
            "UML, StarUML, Figma, SRS, Use Case, ERD",
            "- Hỗ trợ khảo sát yêu cầu khách hàng, vẽ sơ đồ Use Case, Activity Diagram, ERD và viết tài liệu đặc tả hệ thống.\n- Thiết kế Wireframe và Prototype giao diện Website/Mobile trên công cụ Figma.",
            "- Sinh viên ngành CNTT nắm vững môn Phân tích thiết kế hệ thống và Cơ sở dữ liệu.\n- Sử dụng tốt StarUML / Draw.io và cơ bản về Figma.",
            "- Làm việc từ xa linh hoạt thời gian cho sinh viên còn lịch học trên trường.\n- Phụ cấp 2.5 - 4.5 triệu/tháng + xác nhận dấu mộc thực tập đầy đủ.",
            "2027-04-15", 0, 276, "approved",
        ),
    ]
    cur.executemany(
        """INSERT INTO jobs
        (company_id, category_id, title, job_type, level, work_mode, location_city, work_address,
         salary_min, salary_max, salary_label, vacancies, experience_req, skills_tags,
         description, requirements, benefits, deadline, is_urgent, views_count, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        jobs_data,
    )

    # 6. Applications mẫu
    applications_data = [
        (
            1, 6, sample_cv_name,
            "Em là sinh viên năm 4 ngành CNTT Trường Đại học Đồng Tháp. Em đã hoàn thành các học phần Lập trình Web, Cơ sở dữ liệu và Phân tích thiết kế hệ thống với GPA 3.45. Em rất mong được thực tập tại Quý công ty ở TP. Cao Lãnh ạ!",
            "Bắt đầu ngay (Full-time thứ 2 - thứ 6)",
            "interview",
            "Hồ sơ của em rất phù hợp! Mời em tham gia phỏng vấn trực tiếp vào 09:00 sáng Thứ Tư tuần tới tại VP Viettel Đồng Tháp (126 Nguyễn Huệ, TP. Cao Lãnh).",
        ),
        (
            2, 6, sample_cv_name,
            "Em mong muốn đăng ký chương trình thực tập OJT Fullstack Web tại FPT Software để rèn luyện kỹ năng dự án thực tế.",
            "Tháng sau",
            "reviewing",
            "Bộ phận Tuyển dụng FPT Software đã nhận được CV và đang chuyển sang nhóm chuyên môn đánh giá.",
        ),
        (
            3, 7, sample_cv_name,
            "Em có định hướng phát triển chuyên sâu mảng Software Testing (QA/QC), biết viết Test Case, truy vấn SQL và kiểm thử API bằng Postman. Rất mong nhận được cơ hội thực tập tại Mekong Digital.",
            "Có thể đi thực tập 4 ngày/tuần",
            "accepted",
            "Chúc mừng Ngọc Hân đã trúng tuyển vị trí Thực tập sinh Tester! Phòng Nhân sự đã gửi email hướng dẫn thủ tục nhận việc.",
        ),
    ]
    cur.executemany(
        """INSERT INTO applications
        (job_id, candidate_id, cv_file, cover_letter, available_date, status, employer_note)
        VALUES (?, ?, ?, ?, ?, ?, ?)""",
        applications_data,
    )

    cur.executemany(
        "INSERT INTO saved_jobs (user_id, job_id) VALUES (?, ?)",
        [(6, 1), (6, 4), (6, 7), (7, 3), (7, 6)],
    )

    seed_articles(cur)
    seed_sample_notifications(cur)
