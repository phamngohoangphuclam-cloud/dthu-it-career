import unicodedata
from config import CENTER_NAME, JOB_TYPES
from models import repositories as repo


def _norm(text: str) -> str:
    """Chuẩn hóa chữ thường không dấu để Chatbot hiểu cả tiếng Việt có dấu và không dấu."""
    text = (text or "").lower().replace("đ", "d")
    nfkd = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in nfkd if not unicodedata.combining(ch))


CITY_KEYWORDS = [
    ("dong thap", "Đồng Tháp"),
    ("cao lanh", "Đồng Tháp"),
    ("can tho", "Cần Thơ"),
    ("ho chi minh", "TP. Hồ Chí Minh"),
    ("tp hcm", "TP. Hồ Chí Minh"),
    ("tphcm", "TP. Hồ Chí Minh"),
    ("hcm", "TP. Hồ Chí Minh"),
    ("sai gon", "TP. Hồ Chí Minh"),
    ("da nang", "Đà Nẵng"),
    ("ha noi", "Hà Nội"),
    ("binh duong", "Bình Dương"),
    ("remote", "Remote / Làm từ xa"),
    ("tu xa", "Remote / Làm từ xa"),
    ("online", "Remote / Làm từ xa"),
]

SKILL_KEYWORDS = [
    ("php", "PHP"),
    ("laravel", "Laravel"),
    ("python", "Python"),
    ("react", "React"),
    ("typescript", "TypeScript"),
    ("javascript", "JavaScript"),
    ("java", "Java"),
    (".net", ".NET"),
    ("dotnet", ".NET"),
    ("c#", "C#"),
    ("aws", "AWS"),
    ("soc", "SOC"),
    ("cloud", "Cloud"),
    ("flutter", "Flutter"),
    ("mobile", "Mobile"),
    ("tester", "Tester"),
    ("kiem thu", "Tester"),
    ("qa", "QA"),
    ("data", "Data"),
    ("ai", "AI"),
    ("llm", "LLM"),
    ("machine learning", "Machine Learning"),
    ("mang", "Mạng"),
    ("network", "Networking"),
    ("an ninh", "Cybersecurity"),
    ("bao mat", "Security"),
    ("security", "Security"),
    ("linux", "Linux"),
    ("figma", "Figma"),
    ("ui/ux", "UI/UX"),
    ("ui ux", "UI/UX"),
    ("ba ", "BA"),
    ("sql", "SQL"),
    ("web", "Web"),
    ("frontend", "Frontend"),
    ("backend", "Backend"),
    ("fullstack", "Fullstack"),
]


def _format_job_item(job: dict) -> dict:
    return {
        "id": job["id"],
        "title": job["title"],
        "company": job["company_name"],
        "salary": job["salary_label"],
        "city": job["location_city"],
        "job_type": JOB_TYPES.get(job["job_type"], job["job_type"]),
        "match_pct": job.get("match_pct", 0),
        "url": f"/jobs/{job['id']}",
    }


def generate_chat_reply(message: str, user: dict | None = None) -> dict:
    raw = (message or "").strip()
    norm = _norm(raw)

    default_quick = [
        "Tìm thực tập CNTT ở Đồng Tháp",
        "Gợi ý việc làm hợp kỹ năng tôi",
        "Việc làm lương cao trên 15 triệu",
        "Hướng dẫn tạo CV & xin dấu thực tập",
    ]

    if not raw or any(g == norm for g in ("hi", "hello", "chao", "xin chao", "alo", "start")):
        greeting = (
            f"Xin chào **{user['full_name']}**! "
            if user
            else f"Xin chào bạn! Mình là **Trợ lý AI của {CENTER_NAME}**. "
        )
        return {
            "reply": (
                greeting
                + "Mình kết nối trực tiếp dữ liệu tuyển dụng thật trên hệ thống và có thể giúp bạn:\n"
                "• Tìm việc làm / thực tập CNTT theo vị trí, địa điểm, mức lương\n"
                "• Gợi ý vị trí khớp với kỹ năng lập trình của bạn\n"
                "• Hướng dẫn tạo CV IT, xin dấu mộc thực tập & tính lương Gross ↔ Net\n\n"
                "Bạn muốn hỏi gì nào?"
            ),
            "jobs": [],
            "links": [],
            "quick_replies": default_quick,
        }

    # 1. Ý định: Gợi ý cá nhân hóa theo kỹ năng hồ sơ sinh viên
    if any(k in norm for k in ("goi y", "phu hop voi toi", "hop ky nang", "de xuat cho toi", "recommend")):
        all_jobs = repo.search_jobs(limit=30)
        if user and user["role"] == "candidate":
            profile = repo.get_candidate_profile(user["id"])
            skills = profile.get("skills", "")
            repo.attach_match_scores(all_jobs, user)
            ranked = sorted(all_jobs, key=lambda x: (x.get("match_pct", 0), x["views_count"]), reverse=True)[:4]
            if skills:
                return {
                    "reply": (
                        f"Dựa trên bộ kỹ năng trong hồ sơ của bạn (**{skills}**), "
                        f"mình đã quét toàn bộ tin tuyển dụng đang mở và chọn ra **4 vị trí khớp nhất** cho bạn:"
                    ),
                    "jobs": [_format_job_item(j) for j in ranked],
                    "links": [{"label": "📝 Cập nhật kỹ năng & tạo CV IT", "url": "/cv-builder"}],
                    "quick_replies": ["Tìm thực tập ở Đồng Tháp", "Kiểm tra hồ sơ đã nộp", "Tính lương Gross Net"],
                }
        intern_top = repo.search_jobs(job_type="internship", limit=3)
        return {
            "reply": (
                "Để mình chấm điểm `%` độ khớp kỹ năng cá nhân hóa, bạn có thể đăng nhập tài khoản **Sinh viên** "
                "(hoặc gõ trực tiếp kỹ năng của bạn như *'Tìm việc PHP'* hay *'Thực tập Tester'*).\n"
                "Dưới đây là 3 chương trình **Thực tập CNTT nổi bật** đang mở:"
            ),
            "jobs": [_format_job_item(j) for j in intern_top],
            "links": [{"label": "🔑 Đăng nhập tài khoản Sinh viên", "url": "/login"}],
            "quick_replies": ["Tìm việc Python", "Tìm việc Web ở Cần Thơ", "Hướng dẫn tạo CV IT"],
        }

    # 2. Ý định: Hỏi về Tạo CV / Hồ sơ / Dấu mộc thực tập
    if any(k in norm for k in ("tao cv", "mau cv", "dau moc", "bao cao thuc tap", "nop ho so", "ung tuyen nhu the nao")):
        return {
            "reply": (
                "🎓 **Hướng dẫn chuẩn bị hồ sơ & thực tập CNTT nhanh gọn:**\n"
                "1. Vào **Trình tạo CV IT** để hệ thống tự điền Học vấn, GPA, Kỹ năng & Đồ án thành bản CV chuyên nghiệp (có thể lưu làm CV mặc định hoặc xuất **PDF**).\n"
                "2. Chọn vị trí thực tập phù hợp và bấm **Ứng tuyển ngay**.\n"
                "3. Các doanh nghiệp đối tác (Viettel Solutions Đồng Tháp, FPT Software, Mekong Digital...) đều **hỗ trợ xác nhận số liệu & đóng dấu mộc báo cáo thực tập tốt nghiệp**.\n"
                "4. Theo dõi trạng thái duyệt 5 bước và lịch phỏng vấn tại mục **Hồ sơ & Ứng tuyển**."
            ),
            "jobs": [],
            "links": [
                {"label": "📄 Mở Trình tạo CV Sinh viên IT", "url": "/cv-builder"},
                {"label": "🎓 Xem tất cả tin Thực tập CNTT", "url": "/jobs?job_type=internship"},
            ],
            "quick_replies": ["Tìm thực tập CNTT ở Đồng Tháp", "Bộ câu hỏi phỏng vấn IT", "Tính lương Gross Net"],
        }

    # 3. Ý định: Tính lương Gross - Net, câu hỏi phỏng vấn hoặc Cẩm nang/Tin tức
    if any(k in norm for k in ("gross", "net", "tinh luong", "phong van", "cau hoi", "cam nang", "tin tuc", "cong cu", "deal luong")):
        return {
            "reply": (
                "🧮 Hệ thống có sẵn mục **Công cụ Sinh viên IT** và **Cẩm nang Nghề nghiệp CNTT 2026**:\n"
                "• **Máy tính lương Gross ↔ Net** & **Bộ câu hỏi Phỏng vấn IT** kèm gợi ý trả lời\n"
                "• **Cẩm nang CNTT 2026**: Bức tranh lương IT Việt Nam, Hướng dẫn viết CV 6 phần, Xu hướng AI/LLM QA & Cloud Security!"
            ),
            "jobs": [],
            "links": [
                {"label": "🧮 Mở Công cụ Gross-Net & Phỏng vấn", "url": "/tools"},
                {"label": "📰 Đọc Cẩm nang & Tin tức CNTT", "url": "/news"},
            ],
            "quick_replies": ["Tìm thực tập CNTT ở Đồng Tháp", "Tạo CV Sinh viên IT", "Việc làm lương trên 15 triệu"],
        }

    # 4. Ý định: Hỏi cho Nhà tuyển dụng
    if any(k in norm for k in ("dang tin", "nha tuyen dung", "duyet ho so", "xuat excel", "csv")):
        return {
            "reply": (
                "🏢 **Dành cho Nhà tuyển dụng / Doanh nghiệp:**\n"
                "• Đăng nhập quyền **Nhà tuyển dụng** để đăng mới, sửa hoặc đánh dấu **Tuyển gấp**.\n"
                "• Xem hồ sơ ứng viên có sẵn **% độ khớp kỹ năng**, tải CV đính kèm và duyệt chuyển trạng thái kèm lịch phỏng vấn (hệ thống tự bắn chuông thông báo cho sinh viên!).\n"
                "• Hỗ trợ nút **Xuất danh sách ứng viên ra Excel (CSV)** chỉ với 1 chạm."
            ),
            "jobs": [],
            "links": [
                {"label": "🏢 Vào Trang Nhà tuyển dụng", "url": "/employer"},
                {"label": "➕ Đăng tin tuyển dụng mới", "url": "/employer/jobs/new"},
            ],
            "quick_replies": ["Thống kê hệ thống hiện tại", "Danh sách doanh nghiệp đối tác"],
        }

    # 5. Ý định: Hỏi về Doanh nghiệp đối tác
    if any(k in norm for k in ("doanh nghiep", "cong ty nao", "doi tac", "fpt", "viettel", "mekong", "vng", "mb bank", "mbbank", "bosch", "money forward")):
        companies = repo.list_companies()
        matched_comp = [
            c for c in companies
            if _norm(c["company_name"]) in norm
            or any(w in norm for w in ("fpt is", "fpt software", "fpt", "viettel", "mekong", "vng", "mb bank", "mbbank", "bosch", "money forward") if w in _norm(c["company_name"]))
        ]
        if matched_comp:
            comp = matched_comp[0]
            comp_jobs = repo.search_jobs(company_id=str(comp["id"]), limit=4)
            repo.attach_match_scores(comp_jobs, user)
            return {
                "reply": (
                    f"🏢 **{comp['company_name']}** ({comp['city']} • Quy mô: {comp['company_size']})\n"
                    f"{comp['description']}\n\nHiện đang mở **{len(comp_jobs)} vị trí** trên hệ thống:"
                ),
                "jobs": [_format_job_item(j) for j in comp_jobs],
                "links": [{"label": f"Xem trang {comp['company_name']} →", "url": f"/companies/{comp['id']}"}],
                "quick_replies": ["Tìm thực tập ở Đồng Tháp", "Gợi ý việc làm hợp kỹ năng tôi"],
            }
        comp_lines = "\n".join(
            f"• **{c['company_name']}** ({c['city']}) — {c['open_jobs']} tin đang mở"
            for c in companies
        )
        return {
            "reply": f"🏢 Hiện hệ thống có **{len(companies)} Doanh nghiệp công nghệ đối tác** đã xác thực:\n{comp_lines}",
            "jobs": [],
            "links": [{"label": "🏢 Xem tất cả Doanh nghiệp đối tác", "url": "/companies"}],
            "quick_replies": ["Viettel tuyển gì?", "FPT Software tuyển gì?", "Mekong Digital tuyển gì?"],
        }

    # 6. Ý định: Hỏi thống kê tổng quan
    if any(k in norm for k in ("thong ke", "bao nhieu viec", "tong quan", "he thong co gi")):
        st = repo.get_home_stats()
        return {
            "reply": (
                f"📊 **Thị trường việc làm trên {CENTER_NAME} hôm nay:**\n"
                f"• Tin tuyển dụng đang mở: **{st['total_jobs']} vị trí** (trong đó có **{st['intern_jobs']} chương trình Thực tập sinh CNTT**)\n"
                f"• Tổng chỉ tiêu đang tuyển: **{st['total_vacancies']} nhân sự / sinh viên**\n"
                f"• Doanh nghiệp đối tác xác thực: **{st['total_companies']} đơn vị**\n"
                f"• Hồ sơ đã tiếp nhận: **{st['total_apps']} lượt ứng tuyển**"
            ),
            "jobs": [],
            "links": [{"label": "🔎 Khám phá tất cả việc làm", "url": "/jobs"}],
            "quick_replies": default_quick,
        }

    # 7. Ý định chính: TÌM KIẾM VIỆC LÀM / THỰC TẬP THEO TIÊU CHÍ TỰ NHIÊN
    detected_city = ""
    for kw, city_val in CITY_KEYWORDS:
        if kw in norm:
            detected_city = city_val
            break

    detected_type = ""
    if any(k in norm for k in ("thuc tap", "intern", "ojt", "sinh vien")):
        detected_type = "internship"
    elif "fresher" in norm or "moi ra truong" in norm:
        detected_type = "fresher"
    elif "part" in norm or "ban thoi gian" in norm:
        detected_type = "parttime"
    elif "fulltime" in norm or "toan thoi gian" in norm:
        detected_type = "fulltime"

    detected_salary = ""
    if any(k in norm for k in ("tren 20", ">20", "20 trieu")):
        detected_salary = "over20"
    elif any(k in norm for k in ("tren 15", ">15", "15 trieu", "luong cao")):
        detected_salary = "over15"
    elif any(k in norm for k in ("tren 10", "10 den 20", "10 - 20", "10 trieu")):
        detected_salary = "10to20"
    elif any(k in norm for k in ("5 den 10", "5 - 10")):
        detected_salary = "5to10"
    elif any(k in norm for k in ("duoi 5", "tro cap", "phu cap")):
        detected_salary = "under5"

    detected_skill = ""
    for kw, label in SKILL_KEYWORDS:
        if kw in norm:
            detected_skill = label
            break

    if any([detected_city, detected_type, detected_salary, detected_skill]) or any(
        w in norm for w in ("tim", "viec", "tuyen", "luong", "vi tri")
    ):
        jobs = repo.search_jobs(
            q=detected_skill,
            city=detected_city,
            salary=detected_salary,
            job_type=detected_type,
            limit=4,
        )
        # Fallback mềm nếu lọc kết hợp quá chặt chưa có kết quả
        relaxed = False
        if not jobs and detected_skill:
            jobs = repo.search_jobs(q=detected_skill, limit=4)
            relaxed = True
        elif not jobs and detected_city:
            jobs = repo.search_jobs(city=detected_city, limit=4)
            relaxed = True
        elif not jobs and detected_type:
            jobs = repo.search_jobs(job_type=detected_type, limit=4)
            relaxed = True

        repo.attach_match_scores(jobs, user)

        criteria = []
        if detected_type:
            criteria.append(JOB_TYPES.get(detected_type, detected_type))
        if detected_skill:
            criteria.append(f"kỹ năng {detected_skill}")
        if detected_city:
            criteria.append(f"tại {detected_city}")
        if detected_salary:
            criteria.append("theo mức lương yêu cầu")
        crit_text = ", ".join(criteria) if criteria else "phù hợp nhất"

        if jobs:
            note = " (mình mở rộng nhẹ bộ lọc để bạn có thêm lựa chọn)" if relaxed else ""
            return {
                "reply": f"🔎 Mình tìm thấy **{len(jobs)} vị trí {crit_text}**{note}. Bạn bấm vào từng thẻ để xem chi tiết & ứng tuyển nhé:",
                "jobs": [_format_job_item(j) for j in jobs],
                "links": [{"label": "Mở trang Tìm kiếm nâng cao →", "url": "/jobs"}],
                "quick_replies": ["Tìm thực tập ở Cần Thơ", "Gợi ý việc làm hợp kỹ năng tôi", "Tạo CV Sinh viên IT"],
            }

        return {
            "reply": f"Hiện tại chưa có vị trí nào khớp hoàn toàn với tiêu chí **{crit_text}**. Bạn thử mở rộng địa điểm hoặc xem toàn bộ các tin đang tuyển nhé!",
            "jobs": [],
            "links": [{"label": "📋 Xem tất cả tin đang tuyển", "url": "/jobs"}],
            "quick_replies": default_quick,
        }

    # Mặc định thân thiện
    return {
        "reply": (
            "Mình chưa hiểu rõ ý bạn lắm 😊 Bạn có thể hỏi ngắn gọn theo các mẫu như:\n"
            "• *'Tìm thực tập Web ở Đồng Tháp'*\n"
            "• *'Việc làm Python lương trên 15 triệu'*\n"
            "• *'Gợi ý việc làm hợp kỹ năng tôi'*\n"
            "• *'Hướng dẫn tạo CV & xin dấu mộc thực tập'*"
        ),
        "jobs": [],
        "links": [],
        "quick_replies": default_quick,
    }
