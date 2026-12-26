import csv
import io
import os
import re
import secrets
import time
from config import APPLICATION_STATUSES, JOB_TYPES, UPLOAD_DIR
from database.db import get_connection, hash_password


# =====================================================================
# 0. THUẬT TOÁN TÍNH % ĐỘ KHỚP KỸ NĂNG (SMART SKILL MATCHING)
# =====================================================================
def _tokenize_skills(text: str) -> set[str]:
    if not text:
        return set()
    parts = re.split(r"[,;/|\n]+", text.lower())
    tokens = set()
    for p in parts:
        clean = p.strip()
        if clean:
            tokens.add(clean)
            # Chuẩn hóa một số từ khóa phổ biến ngành CNTT
            if "react" in clean:
                tokens.add("reactjs")
                tokens.add("react")
            if "mysql" in clean or "sql" in clean:
                tokens.add("sql")
            if "html" in clean or "css" in clean:
                tokens.add("html/css")
            if "js" in clean or "javascript" in clean:
                tokens.add("javascript")
            if "test" in clean or "qa" in clean:
                tokens.add("tester")
    return tokens


def compute_skill_match(candidate_skills: str, job_skills: str) -> tuple[int, list[str]]:
    """So sánh kỹ năng ứng viên và tin tuyển dụng, trả về (% độ khớp, danh sách kỹ năng trùng)."""
    if not candidate_skills or not job_skills:
        return 0, []
    cand_tokens = _tokenize_skills(candidate_skills)
    raw_job_items = [s.strip() for s in re.split(r"[,;]+", job_skills) if s.strip()]
    if not raw_job_items:
        return 0, []

    matched = []
    for item in raw_job_items:
        item_tokens = _tokenize_skills(item)
        if cand_tokens.intersection(item_tokens):
            matched.append(item)

    if not matched:
        return 0, []

    pct = min(98, int(round((len(matched) / len(raw_job_items)) * 100)))
    # Đảm bảo tối thiểu 25% khi có ít nhất 1 kỹ năng cốt lõi trùng
    pct = max(25, pct)
    return pct, matched


def attach_match_scores(jobs: list[dict], user: dict | None) -> list[dict]:
    """Gắn thêm trường match_pct và matched_skills vào từng tin nếu ứng viên đang đăng nhập."""
    if not user or user.get("role") != "candidate":
        for j in jobs:
            j["match_pct"] = 0
            j["matched_skills"] = []
        return jobs

    profile = get_candidate_profile(user["id"])
    cand_skills = profile.get("skills", "")
    for j in jobs:
        pct, matched = compute_skill_match(cand_skills, j.get("skills_tags", ""))
        j["match_pct"] = pct
        j["matched_skills"] = matched
    return jobs


# =====================================================================
# 1. THÔNG BÁO THỜI GIAN THỰC (NOTIFICATIONS)
# =====================================================================
def create_notification(user_id: int, title: str, message: str, link: str = "/"):
    conn = get_connection()
    conn.execute(
        "INSERT INTO notifications (user_id, title, message, link, is_read) VALUES (?, ?, ?, ?, 0)",
        (user_id, title, message, link),
    )
    conn.commit()
    conn.close()


def list_notifications(user_id: int, limit: int = 12) -> list[dict]:
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM notifications WHERE user_id = ? ORDER BY id DESC LIMIT ?",
        (user_id, limit),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_unread_notification_count(user_id: int) -> int:
    conn = get_connection()
    cnt = conn.execute(
        "SELECT COUNT(*) FROM notifications WHERE user_id = ? AND is_read = 0",
        (user_id,),
    ).fetchone()[0]
    conn.close()
    return cnt


def mark_all_notifications_read(user_id: int):
    conn = get_connection()
    conn.execute("UPDATE notifications SET is_read = 1 WHERE user_id = ?", (user_id,))
    conn.commit()
    conn.close()


# =====================================================================
# 2. XÁC THỰC & PHÂN QUYỀN NGƯỜI DÙNG (USERS & SESSIONS)
# =====================================================================
def authenticate_user(email: str, password: str) -> tuple[dict | None, str | None]:
    conn = get_connection()
    row = conn.execute(
        "SELECT * FROM users WHERE lower(email) = lower(?)",
        (email.strip(),),
    ).fetchone()
    conn.close()
    if not row:
        return None, "Email hoặc mật khẩu không chính xác."
    if row["password_hash"] != hash_password(password):
        return None, "Email hoặc mật khẩu không chính xác."
    if row["status"] != "active":
        return None, "Tài khoản này đã bị tạm khóa bởi Quản trị viên."
    return dict(row), None


def create_session(user_id: int) -> str:
    token = secrets.token_urlsafe(32)
    conn = get_connection()
    conn.execute("INSERT INTO sessions (token, user_id) VALUES (?, ?)", (token, user_id))
    conn.commit()
    conn.close()
    return token


def delete_session(token: str):
    if not token:
        return
    conn = get_connection()
    conn.execute("DELETE FROM sessions WHERE token = ?", (token,))
    conn.commit()
    conn.close()


def get_user_by_session(token: str) -> dict | None:
    if not token:
        return None
    conn = get_connection()
    row = conn.execute(
        """SELECT u.* FROM sessions s
           JOIN users u ON u.id = s.user_id
           WHERE s.token = ? AND u.status = 'active'""",
        (token,),
    ).fetchone()
    conn.close()
    return dict(row) if row else None


def create_password_reset_otp(email: str) -> tuple[dict | None, str | None]:
    """Tạo mã OTP 6 chữ số (hiệu lực 15 phút) để người dùng lấy lại mật khẩu."""
    clean_email = (email or "").strip().lower()
    if not clean_email:
        return None, "Vui lòng nhập địa chỉ Email đã đăng ký."
    conn = get_connection()
    user = conn.execute(
        "SELECT id, full_name, email, status FROM users WHERE lower(email) = ?",
        (clean_email,),
    ).fetchone()
    if not user:
        conn.close()
        return None, "Không tìm thấy tài khoản nào ứng với địa chỉ Email này."
    if user["status"] != "active":
        conn.close()
        return None, "Tài khoản này đang bị tạm khóa, vui lòng liên hệ Quản trị viên."

    otp = f"{100000 + secrets.randbelow(900000)}"
    # Hủy các mã OTP cũ chưa dùng của tài khoản này
    conn.execute("UPDATE password_resets SET is_used = 1 WHERE user_id = ? AND is_used = 0", (user["id"],))
    conn.execute(
        """INSERT INTO password_resets (user_id, email, otp_code, expires_at, is_used)
           VALUES (?, ?, ?, datetime('now', 'localtime', '+15 minutes'), 0)""",
        (user["id"], user["email"], otp),
    )
    row = conn.execute(
        "SELECT expires_at FROM password_resets WHERE user_id = ? ORDER BY id DESC LIMIT 1",
        (user["id"],),
    ).fetchone()
    conn.commit()
    conn.close()
    return {
        "user_id": user["id"],
        "full_name": user["full_name"],
        "email": user["email"],
        "otp_code": otp,
        "expires_at": row["expires_at"],
    }, None


def reset_password_with_otp(email: str, otp_code: str, new_password: str, confirm_password: str) -> tuple[bool, str]:
    """Xác thực mã OTP 6 số, đổi mật khẩu mới và hủy các phiên đăng nhập cũ."""
    clean_email = (email or "").strip().lower()
    clean_otp = (otp_code or "").strip()
    if not clean_email or not clean_otp:
        return False, "Vui lòng nhập đầy đủ Email và mã xác nhận OTP."
    if len(new_password or "") < 6:
        return False, "Mật khẩu mới phải có tối thiểu 6 ký tự."
    if new_password != confirm_password:
        return False, "Mật khẩu xác nhận không khớp với mật khẩu mới."

    conn = get_connection()
    rec = conn.execute(
        """SELECT * FROM password_resets
           WHERE lower(email) = ? AND otp_code = ? AND is_used = 0
           ORDER BY id DESC LIMIT 1""",
        (clean_email, clean_otp),
    ).fetchone()
    if not rec:
        conn.close()
        return False, "Mã xác nhận OTP không đúng hoặc đã được sử dụng."

    valid = conn.execute(
        "SELECT 1 FROM password_resets WHERE id = ? AND expires_at >= datetime('now', 'localtime')",
        (rec["id"],),
    ).fetchone()
    if not valid:
        conn.execute("UPDATE password_resets SET is_used = 1 WHERE id = ?", (rec["id"],))
        conn.commit()
        conn.close()
        return False, "Mã OTP đã hết hạn (quá 15 phút). Vui lòng yêu cầu gửi lại mã mới."

    conn.execute(
        "UPDATE users SET password_hash = ? WHERE id = ?",
        (hash_password(new_password), rec["user_id"]),
    )
    conn.execute("UPDATE password_resets SET is_used = 1 WHERE id = ?", (rec["id"],))
    conn.execute("DELETE FROM sessions WHERE user_id = ?", (rec["user_id"],))
    conn.execute(
        "INSERT INTO notifications (user_id, title, message, link) VALUES (?, ?, ?, ?)",
        (
            rec["user_id"],
            "🔐 Đổi mật khẩu thành công",
            "Mật khẩu tài khoản của bạn vừa được đặt lại qua mã xác nhận OTP.",
            "/",
        ),
    )
    conn.commit()
    conn.close()
    return True, "Đặt lại mật khẩu thành công! Bạn hãy đăng nhập bằng mật khẩu mới nhé."


def register_user(
    full_name: str,
    email: str,
    password: str,
    phone: str,
    role: str,
    company_name: str = "",
    company_city: str = "TP. Hồ Chí Minh",
    university: str = "",
) -> tuple[dict | None, str | None]:
    if role not in ("candidate", "employer"):
        role = "candidate"
    conn = get_connection()
    exists = conn.execute("SELECT id FROM users WHERE lower(email) = lower(?)", (email.strip(),)).fetchone()
    if exists:
        conn.close()
        return None, "Email này đã được đăng ký trên hệ thống."

    cur = conn.cursor()
    cur.execute(
        "INSERT INTO users (full_name, email, password_hash, phone, role) VALUES (?, ?, ?, ?, ?)",
        (full_name.strip(), email.strip().lower(), hash_password(password), phone.strip(), role),
    )
    user_id = cur.lastrowid

    if role == "employer":
        cname = company_name.strip() or f"Công ty CNTT của {full_name.strip()}"
        words = [w[0].upper() for w in cname.split() if w][:3]
        logo_text = "".join(words) or "IT"
        cur.execute(
            """INSERT INTO companies (user_id, company_name, logo_text, logo_color, city, description, is_verified)
               VALUES (?, ?, ?, '#00b14f', ?, ?, 1)""",
            (
                user_id,
                cname,
                logo_text,
                company_city,
                f"{cname} là đối tác tuyển dụng nhân sự và thực tập sinh ngành Công nghệ Thông tin.",
            ),
        )
        cur.execute(
            "INSERT INTO notifications (user_id, title, message, link) VALUES (?, ?, ?, ?)",
            (user_id, "🎉 Chào mừng Đối tác Doanh nghiệp!", "Bạn có thể đăng tin tuyển dụng & thực tập CNTT ngay bây giờ.", "/employer/jobs/new"),
        )
    else:
        cur.execute(
            """INSERT INTO candidate_profiles (user_id, university, major)
               VALUES (?, ?, 'Công nghệ Thông tin')""",
            (user_id, university.strip() or "Trường Đại học Đồng Tháp"),
        )
        cur.execute(
            "INSERT INTO notifications (user_id, title, message, link) VALUES (?, ?, ?, ?)",
            (user_id, "🎓 Chào mừng Sinh viên CNTT!", "Hãy cập nhật kỹ năng hoặc dùng Trình tạo CV IT để hệ thống gợi ý việc làm phù hợp nhất.", "/cv-builder"),
        )

    conn.commit()
    user = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    conn.close()
    return dict(user), None


# =====================================================================
# 3. DANH MỤC & THỐNG KÊ TRANG CHỦ
# =====================================================================
def list_categories() -> list[dict]:
    conn = get_connection()
    rows = conn.execute(
        """SELECT c.*,
                  COUNT(CASE WHEN j.status = 'approved' THEN 1 END) AS job_count
           FROM categories c
           LEFT JOIN jobs j ON j.category_id = c.id
           GROUP BY c.id
           ORDER BY c.id ASC"""
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_home_stats() -> dict:
    conn = get_connection()
    total_jobs = conn.execute("SELECT COUNT(*) FROM jobs WHERE status = 'approved'").fetchone()[0]
    intern_jobs = conn.execute(
        "SELECT COUNT(*) FROM jobs WHERE status = 'approved' AND job_type = 'internship'"
    ).fetchone()[0]
    total_companies = conn.execute("SELECT COUNT(*) FROM companies").fetchone()[0]
    total_candidates = conn.execute("SELECT COUNT(*) FROM users WHERE role = 'candidate'").fetchone()[0]
    total_vacancies = conn.execute(
        "SELECT COALESCE(SUM(vacancies), 0) FROM jobs WHERE status = 'approved'"
    ).fetchone()[0]
    total_apps = conn.execute("SELECT COUNT(*) FROM applications").fetchone()[0]
    conn.close()
    return {
        "total_jobs": total_jobs,
        "intern_jobs": intern_jobs,
        "total_companies": total_companies,
        "total_candidates": total_candidates,
        "total_vacancies": total_vacancies,
        "total_apps": total_apps,
    }


# =====================================================================
# 4. TÌM KIẾM & CHI TIẾT TIN TUYỂN DỤNG / THỰC TẬP
# =====================================================================
def search_jobs(
    q: str = "",
    city: str = "",
    salary: str = "",
    job_type: str = "",
    category_id: str = "",
    company_id: str = "",
    limit: int = 50,
) -> list[dict]:
    conn = get_connection()
    sql = """
        SELECT j.*,
               c.company_name, c.logo_text, c.logo_color, c.is_verified, c.city AS company_city,
               cat.name AS category_name, cat.icon AS category_icon
        FROM jobs j
        JOIN companies c ON c.id = j.company_id
        JOIN categories cat ON cat.id = j.category_id
        WHERE j.status = 'approved'
    """
    params = []

    if q.strip():
        kw = f"%{q.strip()}%"
        sql += " AND (j.title LIKE ? OR j.skills_tags LIKE ? OR c.company_name LIKE ? OR j.description LIKE ? OR cat.name LIKE ?)"
        params.extend([kw, kw, kw, kw, kw])

    if city.strip():
        sql += " AND j.location_city = ?"
        params.append(city.strip())

    if job_type.strip():
        sql += " AND j.job_type = ?"
        params.append(job_type.strip())

    if category_id.strip().isdigit():
        sql += " AND j.category_id = ?"
        params.append(int(category_id.strip()))

    if company_id.strip().isdigit():
        sql += " AND j.company_id = ?"
        params.append(int(company_id.strip()))

    if salary == "under5":
        sql += " AND j.salary_max > 0 AND j.salary_min <= 5"
    elif salary == "5to10":
        sql += " AND j.salary_max >= 5 AND j.salary_min <= 10"
    elif salary == "10to20":
        sql += " AND j.salary_max >= 10 AND j.salary_min <= 20"
    elif salary == "over15":
        sql += " AND j.salary_max >= 15"
    elif salary == "over20":
        sql += " AND j.salary_max >= 20"
    elif salary == "negotiable":
        sql += " AND j.salary_min = 0 AND j.salary_max = 0"

    sql += " ORDER BY j.is_urgent DESC, j.id DESC LIMIT ?"
    params.append(limit)

    rows = conn.execute(sql, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_job_detail(job_id: int, increment_view: bool = False) -> dict | None:
    conn = get_connection()
    if increment_view:
        conn.execute("UPDATE jobs SET views_count = views_count + 1 WHERE id = ?", (job_id,))
        conn.commit()
    row = conn.execute(
        """SELECT j.*,
                  c.company_name, c.logo_text, c.logo_color, c.cover_image AS company_cover,
                  c.industry, c.company_size,
                  c.website, c.address AS company_address, c.city AS company_city,
                  c.description AS company_description, c.is_verified, c.user_id AS employer_user_id,
                  cat.name AS category_name, cat.icon AS category_icon
           FROM jobs j
           JOIN companies c ON c.id = j.company_id
           JOIN categories cat ON cat.id = j.category_id
           WHERE j.id = ?""",
        (job_id,),
    ).fetchone()
    conn.close()
    return dict(row) if row else None


def get_related_jobs(job_id: int, category_id: int, limit: int = 4) -> list[dict]:
    conn = get_connection()
    rows = conn.execute(
        """SELECT j.*, c.company_name, c.logo_text, c.logo_color, c.is_verified
           FROM jobs j
           JOIN companies c ON c.id = j.company_id
           WHERE j.status = 'approved' AND j.id != ? AND j.category_id = ?
           ORDER BY j.id DESC LIMIT ?""",
        (job_id, category_id, limit),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# =====================================================================
# 5. DOANH NGHIỆP & QUẢN LÝ TIN TUYỂN DỤNG (EMPLOYER)
# =====================================================================
def list_companies() -> list[dict]:
    conn = get_connection()
    rows = conn.execute(
        """SELECT c.*,
                  COUNT(CASE WHEN j.status = 'approved' THEN 1 END) AS open_jobs
           FROM companies c
           LEFT JOIN jobs j ON j.company_id = c.id
           GROUP BY c.id
           ORDER BY open_jobs DESC, c.id ASC"""
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_company_by_id(company_id: int) -> dict | None:
    conn = get_connection()
    row = conn.execute("SELECT * FROM companies WHERE id = ?", (company_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def get_company_by_user(user_id: int) -> dict | None:
    conn = get_connection()
    row = conn.execute("SELECT * FROM companies WHERE user_id = ?", (user_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def update_company_profile(user_id: int, data: dict):
    conn = get_connection()
    cname = data.get("company_name", "").strip() or "Doanh nghiệp CNTT"
    logo_text = (data.get("logo_text", "").strip() or cname[:3]).upper()[:4]
    conn.execute(
        """UPDATE companies
           SET company_name = ?, tax_code = ?, logo_text = ?, logo_color = ?,
               industry = ?, company_size = ?, website = ?, city = ?, address = ?, description = ?
           WHERE user_id = ?""",
        (
            cname,
            data.get("tax_code", ""),
            logo_text,
            data.get("logo_color", "#00b14f") or "#00b14f",
            data.get("industry", ""),
            data.get("company_size", ""),
            data.get("website", ""),
            data.get("city", "TP. Hồ Chí Minh"),
            data.get("address", ""),
            data.get("description", ""),
            user_id,
        ),
    )
    if data.get("full_name"):
        conn.execute(
            "UPDATE users SET full_name = ?, phone = ? WHERE id = ?",
            (data.get("full_name"), data.get("phone", ""), user_id),
        )
    conn.commit()
    conn.close()


def create_or_update_job(company_id: int, data: dict, job_id: int | None = None) -> int:
    try:
        s_min = float(data.get("salary_min") or 0)
    except ValueError:
        s_min = 0.0
    try:
        s_max = float(data.get("salary_max") or 0)
    except ValueError:
        s_max = 0.0
    try:
        vacancies = max(1, int(data.get("vacancies") or 1))
    except ValueError:
        vacancies = 1
    try:
        cat_id = int(data.get("category_id") or 1)
    except ValueError:
        cat_id = 1

    is_urgent = 1 if data.get("is_urgent") in ("1", "on", "true", "yes") else 0
    work_mode = data.get("work_mode", "Tại văn phòng").strip() or "Tại văn phòng"

    salary_label = data.get("salary_label", "").strip()
    if not salary_label:
        if s_min > 0 and s_max > 0:
            salary_label = f"{s_min:g} - {s_max:g} triệu"
        elif s_max > 0:
            salary_label = f"Tới {s_max:g} triệu"
        else:
            salary_label = "Thỏa thuận"

    conn = get_connection()
    cur = conn.cursor()
    if job_id:
        cur.execute(
            """UPDATE jobs
               SET category_id = ?, title = ?, job_type = ?, level = ?, work_mode = ?, location_city = ?,
                   work_address = ?, salary_min = ?, salary_max = ?, salary_label = ?,
                   vacancies = ?, experience_req = ?, skills_tags = ?, description = ?,
                   requirements = ?, benefits = ?, deadline = ?, is_urgent = ?, status = ?,
                   updated_at = datetime('now', 'localtime')
               WHERE id = ? AND company_id = ?""",
            (
                cat_id,
                data.get("title", "").strip(),
                data.get("job_type", "fulltime"),
                data.get("level", "Nhân viên"),
                work_mode,
                data.get("location_city", "TP. Hồ Chí Minh"),
                data.get("work_address", ""),
                s_min,
                s_max,
                salary_label,
                vacancies,
                data.get("experience_req", "Không yêu cầu kinh nghiệm"),
                data.get("skills_tags", ""),
                data.get("description", ""),
                data.get("requirements", ""),
                data.get("benefits", ""),
                data.get("deadline", "2027-06-30"),
                is_urgent,
                data.get("status", "approved"),
                job_id,
                company_id,
            ),
        )
        res_id = job_id
    else:
        cur.execute(
            """INSERT INTO jobs
               (company_id, category_id, title, job_type, level, work_mode, location_city, work_address,
                salary_min, salary_max, salary_label, vacancies, experience_req, skills_tags,
                description, requirements, benefits, deadline, is_urgent, status)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'approved')""",
            (
                company_id,
                cat_id,
                data.get("title", "").strip(),
                data.get("job_type", "fulltime"),
                data.get("level", "Sinh viên / Thực tập"),
                work_mode,
                data.get("location_city", "TP. Hồ Chí Minh"),
                data.get("work_address", ""),
                s_min,
                s_max,
                salary_label,
                vacancies,
                data.get("experience_req", "Không yêu cầu kinh nghiệm"),
                data.get("skills_tags", ""),
                data.get("description", ""),
                data.get("requirements", ""),
                data.get("benefits", ""),
                data.get("deadline", "2027-06-30"),
                is_urgent,
            ),
        )
        res_id = cur.lastrowid

    conn.commit()
    conn.close()
    return res_id


def delete_employer_job(job_id: int, company_id: int):
    conn = get_connection()
    conn.execute("DELETE FROM jobs WHERE id = ? AND company_id = ?", (job_id, company_id))
    conn.commit()
    conn.close()


def list_employer_jobs(company_id: int) -> list[dict]:
    conn = get_connection()
    rows = conn.execute(
        """SELECT j.*, cat.name AS category_name,
                  COUNT(a.id) AS app_count,
                  COUNT(CASE WHEN a.status = 'pending' THEN 1 END) AS pending_apps
           FROM jobs j
           JOIN categories cat ON cat.id = j.category_id
           LEFT JOIN applications a ON a.job_id = j.id
           WHERE j.company_id = ?
           GROUP BY j.id
           ORDER BY j.id DESC""",
        (company_id,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_employer_stats(company_id: int) -> dict:
    conn = get_connection()
    total_jobs = conn.execute("SELECT COUNT(*) FROM jobs WHERE company_id = ?", (company_id,)).fetchone()[0]
    active_jobs = conn.execute(
        "SELECT COUNT(*) FROM jobs WHERE company_id = ? AND status = 'approved'", (company_id,)
    ).fetchone()[0]
    total_apps = conn.execute(
        """SELECT COUNT(*) FROM applications a
           JOIN jobs j ON j.id = a.job_id
           WHERE j.company_id = ?""",
        (company_id,),
    ).fetchone()[0]
    pending_apps = conn.execute(
        """SELECT COUNT(*) FROM applications a
           JOIN jobs j ON j.id = a.job_id
           WHERE j.company_id = ? AND a.status IN ('pending', 'reviewing')""",
        (company_id,),
    ).fetchone()[0]
    total_views = conn.execute(
        "SELECT COALESCE(SUM(views_count), 0) FROM jobs WHERE company_id = ?", (company_id,)
    ).fetchone()[0]
    conn.close()
    return {
        "total_jobs": total_jobs,
        "active_jobs": active_jobs,
        "total_apps": total_apps,
        "pending_apps": pending_apps,
        "total_views": total_views,
    }


# =====================================================================
# 6. ỨNG VIÊN: HỒ SƠ CÁ NHÂN, TRÌNH TẠO CV, NỘP & DUYỆT HỒ SƠ
# =====================================================================
def get_candidate_profile(user_id: int) -> dict:
    conn = get_connection()
    row = conn.execute("SELECT * FROM candidate_profiles WHERE user_id = ?", (user_id,)).fetchone()
    if not row:
        conn.execute("INSERT INTO candidate_profiles (user_id) VALUES (?)", (user_id,))
        conn.commit()
        row = conn.execute("SELECT * FROM candidate_profiles WHERE user_id = ?", (user_id,)).fetchone()
    conn.close()
    return dict(row)


def update_candidate_profile(user_id: int, data: dict, new_cv_file: str | None = None):
    try:
        gpa = float(data.get("gpa") or 0)
    except ValueError:
        gpa = 0.0
    try:
        grad_year = int(data.get("graduation_year") or 2027)
    except ValueError:
        grad_year = 2027

    conn = get_connection()
    if data.get("full_name"):
        conn.execute(
            "UPDATE users SET full_name = ?, phone = ? WHERE id = ?",
            (data.get("full_name", "").strip(), data.get("phone", "").strip(), user_id),
        )

    base_params = [
        data.get("university", ""),
        data.get("major", ""),
        data.get("student_code", ""),
        gpa,
        grad_year,
        data.get("skills", ""),
        data.get("github_url", ""),
        data.get("address", ""),
        data.get("bio", ""),
        data.get("projects", ""),
    ]

    if new_cv_file:
        conn.execute(
            """UPDATE candidate_profiles
               SET university = ?, major = ?, student_code = ?, gpa = ?, graduation_year = ?,
                   skills = ?, github_url = ?, address = ?, bio = ?, projects = ?, default_cv = ?
               WHERE user_id = ?""",
            (*base_params, new_cv_file, user_id),
        )
    else:
        conn.execute(
            """UPDATE candidate_profiles
               SET university = ?, major = ?, student_code = ?, gpa = ?, graduation_year = ?,
                   skills = ?, github_url = ?, address = ?, bio = ?, projects = ?
               WHERE user_id = ?""",
            (*base_params, user_id),
        )
    conn.commit()
    conn.close()


def save_generated_cv_html(user_id: int, full_name: str, html_doc: str, form_data: dict) -> str:
    """Lưu bản CV IT được sinh từ Trình tạo CV làm CV mặc định của sinh viên."""
    safe_name = re.sub(r"[^a-zA-Z0-9_-]+", "_", full_name or "SinhVien")[:30].strip("_") or "SinhVien"
    filename = f"CV_Builder_UV{user_id}_{int(time.time())}_{safe_name}.html"
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    with open(os.path.join(UPLOAD_DIR, filename), "w", encoding="utf-8") as f:
        f.write(html_doc)
    update_candidate_profile(user_id, form_data, new_cv_file=filename)
    return filename


def get_application_for_job(job_id: int, candidate_id: int) -> dict | None:
    conn = get_connection()
    row = conn.execute(
        "SELECT * FROM applications WHERE job_id = ? AND candidate_id = ?",
        (job_id, candidate_id),
    ).fetchone()
    conn.close()
    return dict(row) if row else None


def submit_application(
    job_id: int,
    candidate_id: int,
    cv_file: str,
    cover_letter: str,
    available_date: str,
) -> tuple[bool, str]:
    conn = get_connection()
    exists = conn.execute(
        "SELECT id FROM applications WHERE job_id = ? AND candidate_id = ?",
        (job_id, candidate_id),
    ).fetchone()
    if exists:
        conn.close()
        return False, "Bạn đã nộp hồ sơ cho vị trí tuyển dụng này rồi."

    conn.execute(
        """INSERT INTO applications (job_id, candidate_id, cv_file, cover_letter, available_date, status)
           VALUES (?, ?, ?, ?, ?, 'pending')""",
        (job_id, candidate_id, cv_file, cover_letter, available_date),
    )

    # Tạo thông báo tự động cho Nhà tuyển dụng
    job_info = conn.execute(
        """SELECT j.title, c.user_id AS employer_user_id
           FROM jobs j JOIN companies c ON c.id = j.company_id
           WHERE j.id = ?""",
        (job_id,),
    ).fetchone()
    cand_info = conn.execute("SELECT full_name FROM users WHERE id = ?", (candidate_id,)).fetchone()
    if job_info and cand_info:
        conn.execute(
            "INSERT INTO notifications (user_id, title, message, link) VALUES (?, ?, ?, ?)",
            (
                job_info["employer_user_id"],
                f"📨 Hồ sơ mới: {cand_info['full_name']}",
                f"Ứng viên {cand_info['full_name']} vừa nộp CV cho vị trí '{job_info['title']}'.",
                f"/employer?tab=applications&job_id={job_id}",
            ),
        )

    conn.commit()
    conn.close()
    return True, "Nộp hồ sơ ứng tuyển thành công! Nhà tuyển dụng sẽ sớm phản hồi cho bạn."


def list_candidate_applications(candidate_id: int) -> list[dict]:
    conn = get_connection()
    rows = conn.execute(
        """SELECT a.*, j.title AS job_title, j.job_type, j.location_city, j.salary_label,
                  c.company_name, c.logo_text, c.logo_color
           FROM applications a
           JOIN jobs j ON j.id = a.job_id
           JOIN companies c ON c.id = j.company_id
           WHERE a.candidate_id = ?
           ORDER BY a.id DESC""",
        (candidate_id,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def list_employer_applications(company_id: int, job_id_filter: str = "", status_filter: str = "") -> list[dict]:
    conn = get_connection()
    sql = """
        SELECT a.*, j.title AS job_title, j.job_type, j.skills_tags AS job_skills,
               u.full_name AS candidate_name, u.email AS candidate_email, u.phone AS candidate_phone,
               cp.university, cp.major, cp.student_code, cp.gpa, cp.graduation_year, cp.skills, cp.github_url
        FROM applications a
        JOIN jobs j ON j.id = a.job_id
        JOIN users u ON u.id = a.candidate_id
        LEFT JOIN candidate_profiles cp ON cp.user_id = u.id
        WHERE j.company_id = ?
    """
    params = [company_id]
    if job_id_filter.isdigit():
        sql += " AND j.id = ?"
        params.append(int(job_id_filter))
    if status_filter:
        sql += " AND a.status = ?"
        params.append(status_filter)

    sql += " ORDER BY a.id DESC"
    rows = conn.execute(sql, params).fetchall()
    conn.close()
    results = []
    for r in rows:
        item = dict(r)
        pct, _ = compute_skill_match(item.get("skills") or "", item.get("job_skills") or "")
        item["match_pct"] = pct
        results.append(item)
    return results


def review_application(app_id: int, company_id: int, new_status: str, employer_note: str) -> bool:
    if new_status not in ("pending", "reviewing", "interview", "accepted", "rejected"):
        return False
    conn = get_connection()
    row = conn.execute(
        """SELECT a.id, a.candidate_id, j.title AS job_title, c.company_name
           FROM applications a
           JOIN jobs j ON j.id = a.job_id
           JOIN companies c ON c.id = j.company_id
           WHERE a.id = ? AND j.company_id = ?""",
        (app_id, company_id),
    ).fetchone()
    if not row:
        conn.close()
        return False

    conn.execute(
        """UPDATE applications
           SET status = ?, employer_note = ?, updated_at = datetime('now', 'localtime')
           WHERE id = ?""",
        (new_status, employer_note.strip(), app_id),
    )

    # Gửi thông báo tức thì cho Sinh viên / Ứng viên
    status_label = APPLICATION_STATUSES.get(new_status, (new_status, ""))[0]
    note_preview = f" Lời nhắn: {employer_note.strip()[:120]}" if employer_note.strip() else ""
    conn.execute(
        "INSERT INTO notifications (user_id, title, message, link) VALUES (?, ?, ?, ?)",
        (
            row["candidate_id"],
            f"🔔 {row['company_name']}: {status_label}",
            f"Hồ sơ vị trí '{row['job_title']}' đã chuyển sang trạng thái '{status_label}'.{note_preview}",
            "/candidate?tab=apps",
        ),
    )
    conn.commit()
    conn.close()
    return True


def is_job_saved(user_id: int, job_id: int) -> bool:
    conn = get_connection()
    row = conn.execute(
        "SELECT id FROM saved_jobs WHERE user_id = ? AND job_id = ?", (user_id, job_id)
    ).fetchone()
    conn.close()
    return bool(row)


def get_saved_job_ids(user_id: int | None) -> set[int]:
    if not user_id:
        return set()
    conn = get_connection()
    rows = conn.execute("SELECT job_id FROM saved_jobs WHERE user_id = ?", (user_id,)).fetchall()
    conn.close()
    return {r["job_id"] for r in rows}


def toggle_saved_job(user_id: int, job_id: int) -> bool:
    conn = get_connection()
    row = conn.execute(
        "SELECT id FROM saved_jobs WHERE user_id = ? AND job_id = ?", (user_id, job_id)
    ).fetchone()
    if row:
        conn.execute("DELETE FROM saved_jobs WHERE id = ?", (row["id"],))
        saved = False
    else:
        conn.execute("INSERT INTO saved_jobs (user_id, job_id) VALUES (?, ?)", (user_id, job_id))
        saved = True
    conn.commit()
    conn.close()
    return saved


def list_saved_jobs(user_id: int) -> list[dict]:
    conn = get_connection()
    rows = conn.execute(
        """SELECT j.*, c.company_name, c.logo_text, c.logo_color, c.is_verified,
                  s.created_at AS saved_at
           FROM saved_jobs s
           JOIN jobs j ON j.id = s.job_id
           JOIN companies c ON c.id = j.company_id
           WHERE s.user_id = ?
           ORDER BY s.id DESC""",
        (user_id,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# =====================================================================
# 7. THỐNG KÊ BIỂU ĐỒ & XUẤT BÁO CÁO EXCEL (CSV UTF-8 BOM)
# =====================================================================
def get_chart_analytics(company_id: int | None = None) -> dict:
    conn = get_connection()
    if company_id:
        cat_rows = conn.execute(
            """SELECT cat.name, cat.icon, COUNT(j.id) AS total
               FROM categories cat
               LEFT JOIN jobs j ON j.category_id = cat.id AND j.company_id = ?
               GROUP BY cat.id
               HAVING total > 0
               ORDER BY total DESC""",
            (company_id,),
        ).fetchall()
        app_rows = conn.execute(
            """SELECT a.status, COUNT(*) AS total
               FROM applications a
               JOIN jobs j ON j.id = a.job_id
               WHERE j.company_id = ?
               GROUP BY a.status""",
            (company_id,),
        ).fetchall()
    else:
        cat_rows = conn.execute(
            """SELECT cat.name, cat.icon, COUNT(j.id) AS total
               FROM categories cat
               LEFT JOIN jobs j ON j.category_id = cat.id
               GROUP BY cat.id
               ORDER BY total DESC"""
        ).fetchall()
        app_rows = conn.execute(
            "SELECT status, COUNT(*) AS total FROM applications GROUP BY status"
        ).fetchall()

    city_rows = conn.execute(
        """SELECT location_city AS city, COUNT(*) AS total
           FROM jobs WHERE status = 'approved'
           GROUP BY location_city ORDER BY total DESC LIMIT 6"""
    ).fetchall()
    conn.close()

    status_map = {r["status"]: r["total"] for r in app_rows}
    status_breakdown = [
        {"key": k, "label": APPLICATION_STATUSES[k][0], "count": status_map.get(k, 0)}
        for k in ("pending", "reviewing", "interview", "accepted", "rejected")
    ]
    return {
        "by_category": [dict(r) for r in cat_rows],
        "by_status": status_breakdown,
        "by_city": [dict(r) for r in city_rows],
    }


def export_applications_csv(company_id: int | None = None) -> bytes:
    """Xuất danh sách hồ sơ ứng tuyển ra file CSV chuẩn UTF-8 BOM mở đẹp trên Excel Windows."""
    conn = get_connection()
    sql = """
        SELECT a.id, u.full_name, u.email, u.phone,
               cp.university, cp.major, cp.student_code, cp.gpa, cp.skills,
               j.title AS job_title, j.job_type, c.company_name,
               a.available_date, a.status, a.employer_note, a.applied_at
        FROM applications a
        JOIN users u ON u.id = a.candidate_id
        LEFT JOIN candidate_profiles cp ON cp.user_id = u.id
        JOIN jobs j ON j.id = a.job_id
        JOIN companies c ON c.id = j.company_id
    """
    params = []
    if company_id:
        sql += " WHERE j.company_id = ?"
        params.append(company_id)
    sql += " ORDER BY a.id DESC"
    rows = conn.execute(sql, params).fetchall()
    conn.close()

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow([
        "Mã HS", "Họ tên Ứng viên", "Email", "Số điện thoại",
        "Trường đào tạo", "Chuyên ngành", "MSSV", "GPA", "Kỹ năng CNTT",
        "Vị trí ứng tuyển", "Loại hình", "Doanh nghiệp",
        "Thời gian sẵn sàng", "Trạng thái duyệt", "Phản hồi của NTD", "Ngày nộp hồ sơ",
    ])
    for r in rows:
        writer.writerow([
            r["id"], r["full_name"], r["email"], r["phone"] or "",
            r["university"] or "", r["major"] or "", r["student_code"] or "", r["gpa"] or "",
            r["skills"] or "", r["job_title"], JOB_TYPES.get(r["job_type"], r["job_type"]),
            r["company_name"], r["available_date"] or "",
            APPLICATION_STATUSES.get(r["status"], (r["status"], ""))[0],
            r["employer_note"] or "", r["applied_at"],
        ])

    return ("\ufeff" + buf.getvalue()).encode("utf-8")


# =====================================================================
# 8. QUẢN TRỊ HỆ THỐNG (ADMIN DASHBOARD)
# =====================================================================
def get_admin_dashboard_data() -> dict:
    conn = get_connection()
    stats = {
        "users": conn.execute("SELECT COUNT(*) FROM users").fetchone()[0],
        "candidates": conn.execute("SELECT COUNT(*) FROM users WHERE role = 'candidate'").fetchone()[0],
        "employers": conn.execute("SELECT COUNT(*) FROM users WHERE role = 'employer'").fetchone()[0],
        "companies": conn.execute("SELECT COUNT(*) FROM companies").fetchone()[0],
        "jobs": conn.execute("SELECT COUNT(*) FROM jobs").fetchone()[0],
        "internships": conn.execute("SELECT COUNT(*) FROM jobs WHERE job_type = 'internship'").fetchone()[0],
        "applications": conn.execute("SELECT COUNT(*) FROM applications").fetchone()[0],
        "accepted_apps": conn.execute("SELECT COUNT(*) FROM applications WHERE status = 'accepted'").fetchone()[0],
    }
    users = [dict(r) for r in conn.execute("SELECT * FROM users ORDER BY id DESC").fetchall()]
    jobs = [
        dict(r)
        for r in conn.execute(
            """SELECT j.*, c.company_name, cat.name AS category_name,
                      COUNT(a.id) AS app_count
               FROM jobs j
               JOIN companies c ON c.id = j.company_id
               JOIN categories cat ON cat.id = j.category_id
               LEFT JOIN applications a ON a.job_id = j.id
               GROUP BY j.id
               ORDER BY j.id DESC"""
        ).fetchall()
    ]
    companies = [
        dict(r)
        for r in conn.execute(
            """SELECT c.*, u.email AS owner_email, u.full_name AS owner_name
               FROM companies c
               JOIN users u ON u.id = c.user_id
               ORDER BY c.id DESC"""
        ).fetchall()
    ]
    applications = [
        dict(r)
        for r in conn.execute(
            """SELECT a.*, j.title AS job_title, c.company_name, u.full_name AS candidate_name, u.email AS candidate_email
               FROM applications a
               JOIN jobs j ON j.id = a.job_id
               JOIN companies c ON c.id = j.company_id
               JOIN users u ON u.id = a.candidate_id
               ORDER BY a.id DESC LIMIT 30"""
        ).fetchall()
    ]
    conn.close()
    return {
        "stats": stats,
        "users": users,
        "jobs": jobs,
        "companies": companies,
        "applications": applications,
    }


def admin_update_user(target_user_id: int, action: str, current_admin_id: int):
    if target_user_id == current_admin_id:
        return
    conn = get_connection()
    if action == "toggle_lock":
        conn.execute(
            """UPDATE users
               SET status = CASE WHEN status = 'active' THEN 'locked' ELSE 'active' END
               WHERE id = ?""",
            (target_user_id,),
        )
    elif action in ("role_candidate", "role_employer", "role_admin"):
        new_role = action.replace("role_", "")
        conn.execute("UPDATE users SET role = ? WHERE id = ?", (new_role, target_user_id))
    conn.commit()
    conn.close()


def admin_update_job_status(job_id: int, new_status: str):
    conn = get_connection()
    info = conn.execute(
        "SELECT j.title, c.user_id AS employer_uid FROM jobs j JOIN companies c ON c.id = j.company_id WHERE j.id = ?",
        (job_id,),
    ).fetchone()
    if new_status == "delete":
        conn.execute("DELETE FROM jobs WHERE id = ?", (job_id,))
    elif new_status in ("approved", "pending", "closed", "rejected"):
        conn.execute("UPDATE jobs SET status = ? WHERE id = ?", (new_status, job_id))
        if info:
            conn.execute(
                "INSERT INTO notifications (user_id, title, message, link) VALUES (?, ?, ?, ?)",
                (
                    info["employer_uid"],
                    "⚙️ Cập nhật từ Quản trị viên",
                    f"Tin tuyển dụng '{info['title']}' đã được cập nhật trạng thái: {new_status}.",
                    "/employer?tab=jobs",
                ),
            )
    conn.commit()
    conn.close()


def admin_toggle_company_verify(company_id: int):
    conn = get_connection()
    conn.execute(
        "UPDATE companies SET is_verified = CASE WHEN is_verified = 1 THEN 0 ELSE 1 END WHERE id = ?",
        (company_id,),
    )
    conn.commit()
    conn.close()


def admin_add_category(name: str, icon: str = "💻"):
    if not name.strip():
        return
    slug = re.sub(r"[^a-z0-9]+", "-", name.strip().lower()).strip("-") or "cntt"
    conn = get_connection()
    try:
        conn.execute(
            "INSERT INTO categories (name, slug, icon) VALUES (?, ?, ?)",
            (name.strip(), f"{slug}-{secrets.token_hex(2)}", icon.strip() or "💻"),
        )
        conn.commit()
    except Exception:
        pass
    conn.close()


# =====================================================================
# 9. TIN TỨC & CẨM NANG NGHỀ NGHIỆP CNTT (ARTICLES)
# =====================================================================
def list_articles(category: str = "", limit: int = 20) -> list[dict]:
    conn = get_connection()
    if category.strip():
        rows = conn.execute(
            "SELECT * FROM articles WHERE category = ? ORDER BY published_at DESC, id DESC LIMIT ?",
            (category.strip(), limit),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM articles ORDER BY published_at DESC, id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_article_by_id(article_id: int, increment_view: bool = False) -> dict | None:
    conn = get_connection()
    if increment_view:
        conn.execute("UPDATE articles SET views_count = views_count + 1 WHERE id = ?", (article_id,))
        conn.commit()
    row = conn.execute("SELECT * FROM articles WHERE id = ?", (article_id,)).fetchone()
    conn.close()
    return dict(row) if row else None

