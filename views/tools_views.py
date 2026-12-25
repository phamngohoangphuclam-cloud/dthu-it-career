from utils.http_helpers import e, nl2br
from views.public_views import render_layout


def build_standalone_cv_html(data: dict) -> str:
    """Sinh file HTML CV sạch đẹp để lưu lên máy chủ làm CV đính kèm khi nộp hồ sơ."""
    skills = [s.strip() for s in (data.get("skills") or "").split(",") if s.strip()]
    skill_tags = "".join(f'<span class="tag">{e(s)}</span>' for s in skills)
    return f"""<!DOCTYPE html>
<html lang="vi">
<head>
  <meta charset="UTF-8">
  <title>CV IT - {e(data.get('full_name'))}</title>
  <style>
    body {{ font-family: "Segoe UI", Arial, sans-serif; max-width: 800px; margin: 28px auto; padding: 34px; border: 1px solid #d1d5db; border-radius: 12px; color: #1f2937; line-height: 1.65; }}
    .head {{ border-bottom: 3px solid #00b14f; padding-bottom: 14px; margin-bottom: 18px; }}
    h1 {{ margin: 0 0 4px; color: #0b3b2b; font-size: 26px; }}
    .sub {{ color: #008f3f; font-weight: 700; font-size: 15px; }}
    .contact {{ font-size: 13.5px; color: #4b5563; margin-top: 6px; }}
    h2 {{ color: #008f3f; font-size: 14.5px; text-transform: uppercase; letter-spacing: 0.6px; border-bottom: 1px solid #e5e7eb; padding-bottom: 4px; margin: 20px 0 8px; }}
    .tag {{ display: inline-block; background: #ecfdf5; color: #047857; border: 1px solid #a7f3d0; padding: 3px 11px; border-radius: 99px; font-size: 12.5px; font-weight: 600; margin: 2px; }}
  </style>
</head>
<body>
  <div class="head">
    <h1>{e(data.get('full_name'))}</h1>
    <div class="sub">Chuyên ngành: {e(data.get('major'))} • {e(data.get('university'))}</div>
    <div class="contact">
      📧 {e(data.get('email'))} | 📞 {e(data.get('phone'))} | 📍 {e(data.get('address'))} | 💻 {e(data.get('github_url'))}
    </div>
  </div>
  <h2>Mục tiêu nghề nghiệp</h2>
  <p>{nl2br(data.get('bio'))}</p>
  <h2>Học vấn</h2>
  <p><strong>{e(data.get('university'))}</strong> (Dự kiến tốt nghiệp: {e(data.get('graduation_year'))})<br>
  Ngành: {e(data.get('major'))} • MSSV: {e(data.get('student_code'))} • GPA: <strong>{e(data.get('gpa'))} / 4.0</strong></p>
  <h2>Kỹ năng chuyên môn CNTT</h2>
  <div>{skill_tags}</div>
  <h2>Dự án &amp; Đồ án tiêu biểu</h2>
  <div>{nl2br(data.get('projects'))}</div>
</body>
</html>"""


def render_cv_builder_page(user: dict | None, profile: dict | None = None, flash=None) -> str:
    p = profile or {}
    full_name = (user or {}).get("full_name") or "Phạm Minh Khôi"
    email = (user or {}).get("email") or "sinhvien@dthu.edu.vn"
    phone = (user or {}).get("phone") or "0918 234 567"
    university = p.get("university") or "Trường Đại học Đồng Tháp"
    major = p.get("major") or "Công nghệ Thông tin"
    student_code = p.get("student_code") or "0023410123"
    gpa = p.get("gpa") or 3.45
    grad_year = p.get("graduation_year") or 2027
    skills = p.get("skills") or "Python, PHP, MySQL, JavaScript, HTML/CSS, ReactJS, Git"
    github = p.get("github_url") or "https://github.com/minhkhoi-it"
    address = p.get("address") or "Phường 6, TP. Cao Lãnh, Đồng Tháp"
    bio = p.get("bio") or (
        "Sinh viên năm cuối ngành Công nghệ Thông tin mong muốn thực tập vị trí Lập trình Web / Phần mềm "
        "để vận dụng kiến thức thiết kế CSDL, lập trình ứng dụng và học hỏi quy trình dự án thực tế."
    )
    projects = p.get("projects") or (
        "1. Website Giới thiệu Việc làm & Thực tập CNTT (STIN2302_40): Thiết kế CSDL 8 bảng chuẩn 3NF, tìm kiếm đa tiêu chí, Chatbot tư vấn & phân quyền 3 vai trò.\n"
        "2. Ứng dụng Quản lý Sinh viên & Học phần (PHP + MySQL): Chức năng CRUD, tìm kiếm và xuất báo cáo."
    )

    save_button = (
        '<button type="submit" class="btn btn-primary">💾 Lưu thành CV Mặc định trên Hệ thống</button>'
        if user and user["role"] == "candidate"
        else '<a href="/login?next=/cv-builder" class="btn btn-outline-emerald">🔑 Đăng nhập Sinh viên để Lưu CV</a>'
    )

    body = f"""
    <div class="hero-emerald no-print" style="padding:24px 0 28px">
      <div class="container">
        <h1 style="font-size:24px;color:#6ee7b7;margin-bottom:4px">📄 Trình Tạo CV Sinh viên CNTT Trực tuyến</h1>
        <p style="color:#d1fae5;font-size:13.5px">Nhập thông tin bên trái — xem bản CV chuẩn ngành phần mềm cập nhật tức thì bên phải, lưu làm CV mặc định hoặc xuất file PDF!</p>
      </div>
    </div>

    <div class="container" style="padding:24px 20px 44px">
      <div class="cv-builder-layout">
        <!-- FORM NHẬP THÔNG TIN -->
        <div class="card no-print">
          <h3>✏️ Thông tin Hồ sơ CV của bạn</h3>
          <form id="cv-builder-form" action="/cv-builder/save" method="POST">
            <div class="form-grid">
              <div class="form-group">
                <label>Họ và tên *</label>
                <input id="cv-in-name" type="text" name="full_name" class="form-control" value="{e(full_name)}" required>
              </div>
              <div class="form-group">
                <label>Chuyên ngành CNTT</label>
                <input id="cv-in-major" type="text" name="major" class="form-control" value="{e(major)}">
              </div>
              <div class="form-group">
                <label>Email liên hệ</label>
                <input id="cv-in-email" type="email" name="email" class="form-control" value="{e(email)}">
              </div>
              <div class="form-group">
                <label>Số điện thoại</label>
                <input id="cv-in-phone" type="text" name="phone" class="form-control" value="{e(phone)}">
              </div>
              <div class="form-group">
                <label>Trường Đại học / Cao đẳng</label>
                <input id="cv-in-uni" type="text" name="university" class="form-control" value="{e(university)}">
              </div>
              <div class="form-group">
                <label>Mã số sinh viên</label>
                <input id="cv-in-code" type="text" name="student_code" class="form-control" value="{e(student_code)}">
              </div>
              <div class="form-group">
                <label>Điểm GPA (Hệ 4.0)</label>
                <input id="cv-in-gpa" type="number" step="0.01" min="0" max="4" name="gpa" class="form-control" value="{e(gpa)}">
              </div>
              <div class="form-group">
                <label>Năm tốt nghiệp (Dự kiến)</label>
                <input id="cv-in-grad" type="number" name="graduation_year" class="form-control" value="{e(grad_year)}">
              </div>
              <div class="form-group">
                <label>Địa chỉ</label>
                <input id="cv-in-address" type="text" name="address" class="form-control" value="{e(address)}">
              </div>
              <div class="form-group">
                <label>Link GitHub / Portfolio</label>
                <input id="cv-in-github" type="text" name="github_url" class="form-control" value="{e(github)}">
              </div>
              <div class="form-group full">
                <label>Kỹ năng CNTT (Ngăn cách bằng dấu phẩy — dùng để hệ thống chấm % khớp việc làm)</label>
                <input id="cv-in-skills" type="text" name="skills" class="form-control" value="{e(skills)}">
              </div>
              <div class="form-group full">
                <label>Mục tiêu nghề nghiệp</label>
                <textarea id="cv-in-bio" name="bio" class="form-control">{e(bio)}</textarea>
              </div>
              <div class="form-group full">
                <label>Dự án &amp; Đồ án học tập tiêu biểu</label>
                <textarea id="cv-in-projects" name="projects" class="form-control" style="min-height:115px">{e(projects)}</textarea>
              </div>
            </div>
            <div style="display:flex;gap:10px;flex-wrap:wrap;margin-top:6px">
              {save_button}
              <button type="button" onclick="window.print()" class="btn btn-dark">🖨️ Xuất / In ra file PDF</button>
            </div>
          </form>
        </div>

        <!-- XEM TRƯỚC TRỰC TIẾP BẢN CV A4 -->
        <div>
          <div class="no-print" style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px">
            <span style="font-size:13px;font-weight:700;color:var(--emerald-dark)">👁️ Bản xem trước CV chuẩn A4 (Cập nhật trực tiếp)</span>
            <button type="button" onclick="window.print()" class="btn btn-sm btn-outline-emerald">📥 Lưu PDF ngay</button>
          </div>
          <div class="cv-sheet">
            <div class="cv-sheet-head">
              <h1 id="cv-out-name">{e(full_name)}</h1>
              <div style="color:var(--emerald-dark);font-weight:700;font-size:14.5px">
                Chuyên ngành: <span id="cv-out-major">{e(major)}</span> • <span id="cv-out-uni">{e(university)}</span>
              </div>
              <div style="font-size:12.5px;color:var(--text-muted);margin-top:6px;display:flex;gap:12px;flex-wrap:wrap">
                <span>📧 <span id="cv-out-email">{e(email)}</span></span>
                <span>📞 <span id="cv-out-phone">{e(phone)}</span></span>
                <span>📍 <span id="cv-out-address">{e(address)}</span></span>
                <span>💻 <span id="cv-out-github">{e(github)}</span></span>
              </div>
            </div>

            <div class="cv-section-title">Mục tiêu nghề nghiệp</div>
            <p id="cv-out-bio" style="font-size:13.5px;color:#374151;white-space:pre-line">{e(bio)}</p>

            <div class="cv-section-title">Học vấn</div>
            <p style="font-size:13.5px;color:#374151">
              <strong>{e(university)}</strong> — Tốt nghiệp dự kiến: <strong id="cv-out-grad">{e(grad_year)}</strong><br>
              MSSV: <span id="cv-out-code">{e(student_code)}</span> • Điểm trung bình tích lũy (GPA): <strong id="cv-out-gpa">{e(gpa)}</strong> / 4.0
            </p>

            <div class="cv-section-title">Kỹ năng chuyên môn CNTT</div>
            <div id="cv-out-skills" style="margin-top:4px"></div>

            <div class="cv-section-title">Dự án &amp; Đồ án tiêu biểu</div>
            <div id="cv-out-projects" style="font-size:13.5px;color:#374151;white-space:pre-line">{e(projects)}</div>
          </div>
        </div>
      </div>
    </div>
    """
    return render_layout("Trình tạo CV Sinh viên IT", body, user=user, active_nav="cv", flash=flash)


def render_tools_page(user: dict | None, flash=None) -> str:
    interview_qa = [
        (
            "🌐 Lập trình Web & Cơ sở dữ liệu",
            "Phân biệt khóa chính (Primary Key) và khóa ngoại (Foreign Key)? Tại sao cần chuẩn hóa 3NF?",
            "Khóa chính định danh duy nhất mỗi bản ghi trong bảng (không NULL, không trùng). Khóa ngoại liên kết dữ liệu sang khóa chính bảng khác để đảm bảo toàn vẹn tham chiếu. Chuẩn hóa 3NF giúp loại bỏ dữ liệu dư thừa, tránh bất thường khi thêm/sửa/xóa dữ liệu (ví dụ tách bảng companies, jobs, applications riêng biệt).",
        ),
        (
            "🌐 Lập trình Web & Bảo mật",
            "Mô hình MVC hoạt động thế nào và cách chống lỗi SQL Injection / XSS cơ bản?",
            "MVC tách ứng dụng thành Model (truy vấn CSDL), View (giao diện HTML) và Controller (điều phối xử lý). Chống SQL Injection bằng Prepared Statement / Parameterized Query (?); chống XSS bằng cách mã hóa ký tự HTML (html.escape) trước khi xuất ra giao diện.",
        ),
        (
            "🧪 Kiểm thử phần mềm (QA / Tester)",
            "Phân biệt Verification và Validation? Một báo cáo lỗi (Bug Report) tốt cần những gì?",
            "Verification kiểm tra 'xây dựng sản phẩm đúng quy trình/đặc tả chưa', còn Validation kiểm tra 'sản phẩm có đúng nhu cầu thực tế của người dùng không'. Một Bug Report chuẩn gồm: Tiêu đề rõ ràng, Môi trường, Các bước tái hiện (Steps to reproduce), Kết quả thực tế vs Mong đợi và Ảnh chụp minh họa.",
        ),
        (
            "💻 Lập trình Hướng đối tượng (OOP)",
            "Nêu 4 tính chất cơ bản của OOP và cho ví dụ thực tế trong dự án Web?",
            "4 tính chất gồm: Đóng gói (Encapsulation), Kế thừa (Inheritance), Đa hình (Polymorphism) và Trừu tượng (Abstraction). Ví dụ trong hệ thống tuyển dụng: lớp User là lớp cha có chung thông tin đăng nhập, còn Candidate và Employer kế thừa mở rộng các thuộc tính hồ sơ riêng.",
        ),
        (
            "🎓 Phỏng vấn Thực tập sinh CNTT",
            "Nhà tuyển dụng hỏi: 'Em chưa có kinh nghiệm thực tế, vì sao công ty nên nhận em thực tập?'",
            "Hãy nhấn mạnh 3 điểm: (1) Nền tảng kiến thức vững (nêu cụ thể đồ án Website/CSDL bạn đã tự tay hoàn thiện trên GitHub), (2) Tinh thần chủ động tự học công nghệ mới nhanh, và (3) Cam kết thời gian thực tập ổn định để đóng góp thực tế cho nhóm dự án.",
        ),
    ]

    qa_html = "".join(
        f"""
        <details style="border:1px solid var(--border);border-radius:12px;padding:13px 16px;margin-bottom:10px;background:#fff">
          <summary style="cursor:pointer;font-weight:700;font-size:14.5px;color:#111827">
            <span class="badge badge-primary" style="margin-right:6px">{e(cat)}</span> {e(q)}
          </summary>
          <div style="margin-top:10px;padding-top:10px;border-top:1px dashed var(--border);font-size:13.5px;color:var(--text-muted)">
            <strong style="color:var(--emerald-dark)">💡 Gợi ý trả lời:</strong> {e(ans)}
          </div>
        </details>
        """
        for cat, q, ans in interview_qa
    )

    body = f"""
    <div class="hero-emerald" style="padding:24px 0 28px">
      <div class="container">
        <h1 style="font-size:24px;color:#6ee7b7;margin-bottom:4px">🧮 Công cụ Hỗ trợ Sinh viên &amp; Kỹ sư CNTT</h1>
        <p style="color:#d1fae5;font-size:13.5px">Tính nhanh lương Gross ↔ Net chuẩn quy định Việt Nam và ôn tập bộ câu hỏi phỏng vấn thực tập / Fresher IT</p>
      </div>
    </div>

    <div class="container" style="padding:26px 20px 44px">
      <div class="two-col" style="grid-template-columns:1fr 1.15fr">
        <!-- MÁY TÍNH LƯƠNG GROSS - NET -->
        <div class="card">
          <h3>💰 Tính lương Gross ↔ Net (Chuẩn Việt Nam)</h3>
          <p style="font-size:13px;color:var(--text-light);margin-bottom:14px">Áp dụng BHXH 8%, BHYT 1.5%, BHTN 1%, giảm trừ bản thân 11 triệu &amp; người phụ thuộc 4.4 triệu/người.</p>

          <div class="form-group">
            <label>Chiều quy đổi</label>
            <div style="display:flex;gap:14px;flex-wrap:wrap">
              <label style="display:flex;align-items:center;gap:6px;cursor:pointer;font-weight:600">
                <input type="radio" name="sal_mode" value="gross2net" checked> Gross → Net (Lương thực nhận)
              </label>
              <label style="display:flex;align-items:center;gap:6px;cursor:pointer;font-weight:600">
                <input type="radio" name="sal_mode" value="net2gross"> Net → Gross
              </label>
            </div>
          </div>

          <div class="form-grid">
            <div class="form-group">
              <label>Thu nhập (VNĐ / tháng)</label>
              <input id="sal-amount" type="number" step="500000" min="0" class="form-control" value="15000000">
            </div>
            <div class="form-group">
              <label>Số người phụ thuộc</label>
              <input id="sal-deps" type="number" min="0" max="10" class="form-control" value="0">
            </div>
          </div>

          <button type="button" id="calc-salary-btn" class="btn btn-primary" style="width:100%;margin-bottom:16px">⚡ Tính toán ngay</button>

          <div style="background:#f0fdf4;border:1px solid #86efac;border-radius:12px;padding:15px">
            <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;padding-bottom:10px;border-bottom:1px solid #bbf7d0;margin-bottom:10px">
              <div><span style="font-size:12px;color:var(--text-muted);display:block">Lương Gross</span><strong id="res-gross" style="font-size:17px;color:#111827">—</strong></div>
              <div><span style="font-size:12px;color:var(--text-muted);display:block">Lương Net (Thực nhận)</span><strong id="res-net" style="font-size:18px;color:#008f3f">—</strong></div>
            </div>
            <div style="font-size:13px;display:flex;flex-direction:column;gap:5px;color:#374151">
              <div style="display:flex;justify-content:space-between"><span>Bảo hiểm xã hội (8%):</span><strong id="res-bhxh">—</strong></div>
              <div style="display:flex;justify-content:space-between"><span>Bảo hiểm y tế (1.5%):</span><strong id="res-bhyt">—</strong></div>
              <div style="display:flex;justify-content:space-between"><span>Bảo hiểm thất nghiệp (1%):</span><strong id="res-bhtn">—</strong></div>
              <div style="display:flex;justify-content:space-between"><span>Thuế thu nhập cá nhân (TNCN):</span><strong id="res-pit" style="color:var(--danger)">—</strong></div>
            </div>
          </div>
        </div>

        <!-- CÂU HỎI PHỎNG VẤN CNTT -->
        <div class="card">
          <h3>🎯 Bộ Câu hỏi Phỏng vấn Thực tập &amp; Fresher CNTT</h3>
          <p style="font-size:13px;color:var(--text-light);margin-bottom:14px">Bấm vào từng câu hỏi để xem gợi ý trả lời ngắn gọn, chuẩn kỹ thuật:</p>
          {qa_html}
          <div style="margin-top:14px;padding:14px;background:#f9fafb;border-radius:12px;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px">
            <span style="font-size:13px;color:var(--text-muted)">Cần tư vấn thêm vị trí thực tập phù hợp?</span>
            <button type="button" class="btn btn-sm btn-primary" onclick="document.getElementById('chat-fab').click()">🤖 Hỏi Trợ lý Chatbot ngay</button>
          </div>
        </div>
      </div>
    </div>
    """
    return render_layout("Công cụ Sinh viên IT", body, user=user, active_nav="tools", flash=flash)


def render_news_list_page(user: dict | None, articles: list[dict], flash=None) -> str:
    cards = "".join(
        f"""
        <a href="/news/{a['id']}" class="news-card">
          <img src="/static/images/{e(a['cover_image'])}" alt="{e(a['title'])}" class="news-thumb" style="height:190px">
          <div class="news-body" style="padding:18px">
            <div style="display:flex;justify-content:space-between;align-items:center;font-size:12px;color:var(--text-light)">
              <span class="badge badge-primary">{e(a['category'])}</span>
              <span>📅 {e(a['published_at'])} • 👁️ {a['views_count']}</span>
            </div>
            <div style="font-size:17px;font-weight:800;color:#111827;line-height:1.35;margin-top:4px">{e(a['title'])}</div>
            <p style="font-size:13.5px;color:var(--text-muted);flex:1">{e(a['summary'])}</p>
            <div style="display:flex;justify-content:space-between;align-items:center;padding-top:10px;border-top:1px solid #f3f4f6;font-size:12.5px">
              <span style="color:var(--text-light)">Nguồn: {e(a['source_ref'])}</span>
              <strong style="color:var(--emerald-dark)">Đọc bài viết →</strong>
            </div>
          </div>
        </a>
        """
        for a in articles
    )
    body = f"""
    <div class="hero-emerald" style="padding:26px 0 30px">
      <div class="container">
        <h1 style="font-size:25px;color:#6ee7b7;margin-bottom:5px">📰 Tin tức &amp; Cẩm nang Nghề nghiệp CNTT 2026</h1>
        <p style="color:#d1fae5">Kiến thức viết CV IT, mức lương thị trường, xu hướng AI/Cloud Security và kinh nghiệm thực tập doanh nghiệp cho sinh viên</p>
      </div>
    </div>
    <div class="container" style="padding:26px 20px 44px">
      <div class="jobs-grid-2">{cards}</div>
    </div>
    """
    return render_layout("Cẩm nang & Tin tức CNTT", body, user=user, active_nav="news", flash=flash)


def render_news_detail_page(user: dict | None, article: dict, other_articles: list[dict], flash=None) -> str:
    other_html = "".join(
        f"""
        <a href="/news/{a['id']}" style="display:flex;gap:10px;align-items:center;padding:10px 0;border-bottom:1px solid var(--border);color:var(--text)">
          <img src="/static/images/{e(a['cover_image'])}" alt="{e(a['title'])}" style="width:72px;height:52px;object-fit:cover;border-radius:8px;flex-shrink:0">
          <div>
            <strong style="font-size:13px;line-height:1.3;display:block">{e(a['title'])}</strong>
            <span style="font-size:11.5px;color:var(--text-light)">{e(a['published_at'])}</span>
          </div>
        </a>
        """
        for a in other_articles
        if a["id"] != article["id"]
    )
    body = f"""
    <div class="container" style="padding:26px 20px 44px">
      <div style="margin-bottom:14px;font-size:13px;color:var(--text-light)">
        <a href="/">Trang chủ</a> / <a href="/news">Cẩm nang CNTT</a> / <span>{e(article['category'])}</span>
      </div>
      <div class="two-col">
        <article class="card" style="padding:0;overflow:hidden">
          <img src="/static/images/{e(article['cover_image'])}" alt="{e(article['title'])}" style="width:100%;max-height:340px;object-fit:cover;display:block">
          <div style="padding:26px">
            <div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin-bottom:10px;font-size:12.5px;color:var(--text-light)">
              <span class="badge badge-primary">{e(article['category'])}</span>
              <span>📅 {e(article['published_at'])}</span>
              <span>👁️ {article['views_count']} lượt đọc</span>
              <span>📌 {e(article['source_ref'])}</span>
            </div>
            <h1 style="font-size:24px;line-height:1.35;margin-bottom:14px;color:#0b3b2b">{e(article['title'])}</h1>
            <p style="font-size:15px;font-weight:600;color:#374151;background:#f0fdf4;padding:14px;border-left:4px solid var(--emerald);border-radius:8px;margin-bottom:20px">
              {e(article['summary'])}
            </p>
            <div style="font-size:15px;color:#374151;line-height:1.8">{nl2br(article['content'])}</div>
            <div style="margin-top:26px;padding-top:16px;border-top:1px solid var(--border);display:flex;gap:10px;flex-wrap:wrap">
              <a href="/jobs?job_type=internship" class="btn btn-primary">🎓 Tìm vị trí Thực tập CNTT ngay</a>
              <a href="/cv-builder" class="btn btn-outline-emerald">📄 Mở Trình tạo CV IT</a>
            </div>
          </div>
        </article>
        <aside>
          <div class="card">
            <h3>📚 Bài viết Cẩm nang khác</h3>
            {other_html}
          </div>
          <div class="card" style="background:linear-gradient(135deg,#0b3b2b,#00b14f);color:#fff">
            <h3 style="color:#fff">🤖 Hỏi Trợ lý Việc làm IT</h3>
            <p style="font-size:13px;color:#d1fae5;margin-bottom:12px">Cần tìm nhanh nơi thực tập ở Đồng Tháp, Cần Thơ, TP.HCM hoặc gợi ý việc khớp kỹ năng?</p>
            <button type="button" class="btn btn-dark btn-sm" onclick="document.getElementById('chat-fab').click()">Mở khung chat ngay</button>
          </div>
        </aside>
      </div>
    </div>
    """
    return render_layout(article["title"], body, user=user, active_nav="news", flash=flash)

