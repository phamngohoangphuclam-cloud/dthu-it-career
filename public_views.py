from config import (
    APPLICATION_STATUSES,
    CENTER_ADDRESS,
    CENTER_EMAIL,
    CENTER_NAME,
    CENTER_PHONE,
    CENTER_SHORT_NAME,
    CENTER_SLOGAN,
    CITIES,
    DTHU_IT_MAJORS,
    JOB_TYPES,
    USER_ROLES,
)
from models import repositories as repo
from utils.http_helpers import e, nl2br


def job_type_badge(job_type: str) -> str:
    label = JOB_TYPES.get(job_type, job_type)
    if job_type == "internship":
        cls = "badge-intern"
    elif job_type == "fresher":
        cls = "badge-fresher"
    else:
        cls = "badge-fulltime"
    return f'<span class="badge {cls}">{e(label)}</span>'


def app_status_badge(status: str) -> str:
    label, cls = APPLICATION_STATUSES.get(status, (status, "badge-info"))
    return f'<span class="badge {cls}">{e(label)}</span>'


def render_topcv_job_card(job: dict, saved_ids: set[int] | None = None) -> str:
    saved_ids = saved_ids or set()
    is_saved = job["id"] in saved_ids
    is_urgent = bool(job.get("is_urgent"))

    tags = []
    if job["job_type"] == "internship":
        tags.append('<span class="mini-tag mini-tag-intern">🎓 THỰC TẬP</span>')
    elif job["job_type"] == "fresher":
        tags.append('<span class="mini-tag mini-tag-fresher">🚀 FRESHER</span>')
    else:
        tags.append('<span class="mini-tag mini-tag-full">💼 FULL-TIME</span>')

    if is_urgent:
        tags.append('<span class="mini-tag mini-tag-urgent">🔥 GẤP</span>')

    match_pct = job.get("match_pct", 0)
    if match_pct > 0:
        tags.append(f'<span class="mini-tag mini-tag-match" title="Độ phù hợp kỹ năng với hồ sơ của bạn">🎯 Khớp {match_pct}%</span>')

    matched_set = {s.lower() for s in job.get("matched_skills", [])}
    skills_html = ""
    if job.get("skills_tags"):
        skill_items = [s.strip() for s in job["skills_tags"].split(",") if s.strip()][:4]
        skills_html = '<div class="skill-pills">' + "".join(
            f'<span class="skill-pill {"matched" if s.lower() in matched_set else ""}">{e(s)}</span>'
            for s in skill_items
        ) + "</div>"

    verified = ' <span style="color:#00b14f" title="Doanh nghiệp xác thực">✔</span>' if job.get("is_verified") else ""
    urgent_cls = " is-urgent" if is_urgent else ""

    return f"""
    <article class="job-card-tc{urgent_cls}"
             data-job-type="{e(job['job_type'])}"
             data-city="{e(job['location_city'])}"
             data-salary-max="{e(job.get('salary_max') or 0)}">
      <div>
        <div class="job-top-row">
          <div class="company-avatar" style="background:{e(job.get('logo_color') or '#00b14f')}">
            {e(job.get('logo_text') or 'IT')}
          </div>
          <div style="flex:1;min-width:0">
            <div class="job-tag-row">{''.join(tags)}</div>
            <a class="job-tc-title" href="/jobs/{job['id']}" title="{e(job['title'])}">{e(job['title'])}</a>
            <div class="job-tc-comp">{e(job['company_name'])}{verified}</div>
          </div>
        </div>
        <div style="margin-top:10px">{skills_html}</div>
      </div>

      <div class="job-tc-bottom">
        <div class="meta-chips">
          <span class="meta-chip meta-chip-salary">💰 {e(job['salary_label'])}</span>
          <span class="meta-chip">📍 {e(job['location_city'])}</span>
        </div>
        <button type="button"
                class="heart-btn {'saved' if is_saved else ''}"
                onclick="toggleSaveJob({job['id']}, this)"
                aria-label="Lưu tin tuyển dụng"
                title="{'Bỏ lưu tin' if is_saved else 'Lưu tin tuyển dụng'}">{'♥' if is_saved else '♡'}</button>
      </div>
    </article>
    """


def render_layout(
    title: str,
    body_html: str,
    user: dict | None = None,
    active_nav: str = "",
    flash: tuple[str, str] | None = None,
) -> str:
    notif_html = ""
    if user:
        notifs = repo.list_notifications(user["id"], limit=10)
        unread = repo.get_unread_notification_count(user["id"])
        unread_badge = f'<span id="notif-unread-badge" class="notif-count">{unread}</span>' if unread > 0 else ""
        notif_items = "".join(
            f"""
            <a href="{e(n['link'])}" class="notif-item {'unread' if not n['is_read'] else ''}">
              <strong>{e(n['title'])}</strong>
              <p>{e(n['message'])}</p>
              <small>🕒 {e(n['created_at'])}</small>
            </a>
            """
            for n in notifs
        ) or '<div style="padding:18px;text-align:center;font-size:13px;color:var(--text-light)">Chưa có thông báo nào.</div>'

        notif_html = f"""
        <div class="notif-wrap">
          <button type="button" id="notif-toggle-btn" class="notif-btn" aria-label="Thông báo" title="Thông báo">
            🔔{unread_badge}
          </button>
          <div id="notif-panel" class="notif-panel">
            <div class="notif-header">
              <span>🔔 Thông báo mới nhất</span>
              <span style="font-size:11.5px;color:var(--emerald-dark)">Tự động cập nhật</span>
            </div>
            <div class="notif-list">{notif_items}</div>
          </div>
        </div>
        """

        role_label = USER_ROLES.get(user["role"], user["role"])
        if user["role"] == "admin":
            dash_link = '<a href="/admin" class="btn btn-sm btn-primary">⚙️ Quản trị</a>'
        elif user["role"] == "employer":
            dash_link = (
                '<a href="/employer/jobs/new" class="btn btn-sm btn-primary">+ Đăng tin</a>'
                '<a href="/employer" class="btn btn-sm btn-dark">🏢 Tuyển dụng</a>'
            )
        else:
            dash_link = '<a href="/candidate" class="btn btn-sm btn-primary">📄 Hồ sơ & Ứng tuyển</a>'

        auth_html = f"""
        {notif_html}
        {dash_link}
        <div class="user-pill">
          <span>{e(user['full_name'])}</span>
          <span class="role-tag">{e(role_label)}</span>
        </div>
        <a href="/logout" class="btn btn-sm btn-outline">Đăng xuất</a>
        """
    else:
        auth_html = """
        <a href="/register" class="btn btn-sm btn-outline-emerald">Đăng ký</a>
        <a href="/login" class="btn btn-sm btn-primary">Đăng nhập</a>
        <a href="/login?next=/employer" class="btn btn-sm btn-dark">Đăng tuyển &amp; tìm CV</a>
        """

    flash_html = ""
    if flash:
        cat, msg = flash
        cls = "flash-error" if cat == "error" else ("flash-info" if cat == "info" else "flash-success")
        flash_html = f"""
        <div class="container">
          <div class="flash {cls}">
            <span>{e(msg)}</span>
            <button onclick="this.parentElement.remove()" style="background:none;border:none;cursor:pointer;font-weight:700;font-size:16px;color:inherit">✕</button>
          </div>
        </div>
        """

    return f"""<!DOCTYPE html>
<html lang="vi">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{e(title)} | {e(CENTER_NAME)}</title>
  <link rel="stylesheet" href="/static/css/style.css?v=3">
</head>
<body>
  <header class="navbar">
    <div class="container navbar-inner">
      <a href="/" class="brand">
        <div class="brand-logo">IT</div>
        <div class="brand-text">
          <strong>{e(CENTER_SHORT_NAME)}</strong>
          <span>{e(CENTER_NAME)}</span>
        </div>
      </a>
      <nav class="nav-links" aria-label="Điều hướng chính">
        <a href="/" class="nav-link {'active' if active_nav == 'home' else ''}">Trang chủ</a>
        <a href="/jobs" class="nav-link {'active' if active_nav == 'jobs' else ''}">Việc làm CNTT</a>
        <a href="/jobs?job_type=internship" class="nav-link {'active' if active_nav == 'intern' else ''}">Thực tập</a>
        <a href="/cv-builder" class="nav-link {'active' if active_nav == 'cv' else ''}">Tạo CV IT</a>
        <a href="/news" class="nav-link {'active' if active_nav == 'news' else ''}">Cẩm nang</a>
        <a href="/tools" class="nav-link {'active' if active_nav == 'tools' else ''}">Công cụ</a>
        <a href="/companies" class="nav-link {'active' if active_nav == 'companies' else ''}">Doanh nghiệp</a>
      </nav>
      <div class="nav-actions">
        {auth_html}
      </div>
    </div>
  </header>

  {flash_html}

  <main style="flex:1">
    {body_html}
  </main>

  <footer class="footer">
    <div class="container">
      <div class="footer-grid">
        <div>
          <h4>{e(CENTER_NAME)} ({e(CENTER_SHORT_NAME)})</h4>
          <p style="margin-bottom:8px">{e(CENTER_SLOGAN)}</p>
          <p>📍 Địa chỉ: {e(CENTER_ADDRESS)}</p>
          <p>📧 Email: {e(CENTER_EMAIL)} | ☎️ Điện thoại: {e(CENTER_PHONE)}</p>
        </div>
        <div>
          <h4>Hệ sinh thái Sinh viên CNTT</h4>
          <a href="/jobs?job_type=internship">Chương trình Thực tập CNTT</a>
          <a href="/cv-builder">Trình tạo &amp; Xuất CV IT PDF</a>
          <a href="/tools">Tính lương Gross ↔ Net &amp; Phỏng vấn IT</a>
          <a href="/candidate">Quản lý CV &amp; Tiến trình duyệt</a>
        </div>
        <div>
          <h4>Dành cho Doanh nghiệp Đối tác</h4>
          <a href="/register">Đăng ký đối tác tuyển dụng</a>
          <a href="/employer/jobs/new">Đăng tin tuyển dụng &amp; thực tập</a>
          <a href="/employer">Duyệt hồ sơ &amp; Xuất Excel (CSV)</a>
        </div>
      </div>
      <div style="padding-top:18px;text-align:center;font-size:12.5px">
        © 2026 {e(CENTER_NAME)} — Đề tài STIN2302_40: Thiết kế Website giới thiệu việc làm và thực tập ngành Công nghệ Thông tin.
      </div>
    </div>
  </footer>

  <!-- CHATBOT TƯ VẤN VIỆC LÀM & THỰC TẬP CNTT (NỔI GÓC PHẢI DƯỚI) -->
  <button type="button" id="chat-fab" class="chat-fab" aria-label="Mở Trợ lý Chatbot việc làm CNTT">
    <span>🤖</span>
    <span>Trợ lý Việc làm IT</span>
  </button>

  <section id="chat-window" class="chat-window" aria-label="Khung chat Trợ lý CNTT">
    <div class="chat-head">
      <div>
        <strong style="font-size:14.5px;display:block">🤖 Trợ lý {e(CENTER_SHORT_NAME)}</strong>
        <span style="font-size:11.5px;color:#d1fae5">● Kết nối trực tiếp dữ liệu tuyển dụng CNTT</span>
      </div>
      <button type="button" id="chat-close" style="background:rgba(255,255,255,0.2);border:none;color:#fff;width:28px;height:28px;border-radius:50%;cursor:pointer;font-weight:700">✕</button>
    </div>
    <div id="chat-messages" class="chat-messages" aria-live="polite"></div>
    <div id="chat-quick-bar" class="chat-quick-bar"></div>
    <form id="chat-form" class="chat-input-bar">
      <input type="text" id="chat-input" placeholder="VD: Tìm thực tập Web ở Đồng Tháp..." autocomplete="off">
      <button type="submit" class="btn btn-sm btn-primary">Gửi</button>
    </form>
  </section>

  <script src="/static/js/main.js?v=3"></script>
</body>
</html>"""


def render_home_page(
    user: dict | None,
    stats: dict,
    categories: list[dict],
    all_jobs: list[dict],
    companies: list[dict],
    articles: list[dict] | None = None,
    saved_ids: set[int] | None = None,
    flash=None,
) -> str:
    articles = articles or []
    city_opts = '<option value="">📍 Tất cả địa điểm</option>' + "".join(
        f'<option value="{e(c)}">{e(c)}</option>' for c in CITIES
    )

    cat_menu_html = "".join(
        f"""
        <a href="/jobs?category_id={c['id']}" class="hero-cat-item">
          <span>{e(c['icon'])} {e(c['name'])}</span>
          <span class="cnt">{c['job_count']} ›</span>
        </a>
        """
        for c in categories[:6]
    )

    job_cards_html = "".join(render_topcv_job_card(j, saved_ids=saved_ids) for j in all_jobs)

    pro_comp_html = "".join(
        f"""
        <a href="/companies/{c['id']}" class="pro-company-card">
          <img src="/static/images/{e(c.get('cover_image') or 'company_office_tech.jpg')}" alt="Văn phòng {e(c['company_name'])}" class="company-cover-img">
          <div style="padding:14px 15px 15px;display:flex;flex-direction:column;gap:9px;flex:1">
            <div style="display:flex;align-items:center;gap:11px;margin-top:-30px">
              <div class="company-avatar" style="width:48px;height:48px;font-size:13px;border:3px solid #fff;background:{e(c['logo_color'])}">{e(c['logo_text'])}</div>
              <div style="min-width:0;padding-top:16px">
                <strong style="font-size:14px;display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">{e(c['company_name'])}</strong>
                <span style="font-size:12px;color:var(--text-light)">📍 {e(c['city'])}</span>
              </div>
            </div>
            <p style="font-size:12.5px;color:var(--text-muted);flex:1">{e(c['industry'])}</p>
            <div style="display:flex;justify-content:space-between;align-items:center;padding-top:8px;border-top:1px solid #f3f4f6;font-size:12.5px">
              <span style="color:#00b14f;font-weight:700">✔ Đối tác uy tín</span>
              <strong style="color:#111827">{c['open_jobs']} vị trí →</strong>
            </div>
          </div>
        </a>
        """
        for c in companies[:4]
    )

    news_cards_html = "".join(
        f"""
        <a href="/news/{a['id']}" class="news-card">
          <img src="/static/images/{e(a['cover_image'])}" alt="{e(a['title'])}" class="news-thumb">
          <div class="news-body">
            <div style="display:flex;justify-content:space-between;align-items:center;font-size:11.5px;color:var(--text-light)">
              <span class="mini-tag mini-tag-intern">{e(a['category'])}</span>
              <span>📅 {e(a['published_at'])}</span>
            </div>
            <div class="news-title">{e(a['title'])}</div>
            <p class="news-summary">{e(a['summary'])}</p>
            <div style="font-size:12px;font-weight:700;color:var(--emerald-dark);padding-top:4px">Đọc chi tiết →</div>
          </div>
        </a>
        """
        for a in articles[:4]
    )

    majors_html = "".join(
        f'<a href="/jobs" class="badge badge-primary" style="font-size:12px">🎓 {e(name)} ({e(code)})</a>'
        for name, code in DTHU_IT_MAJORS
    )

    body = f"""
    <!-- HERO XANH LỤC BẢO CHUẨN MẪU 2 (TOPCV STYLE) -->
    <section class="hero-emerald">
      <div class="container">
        <div class="hero-top-title">
          <h1>{e(CENTER_SHORT_NAME)} — Tìm Việc làm &amp; Thực tập CNTT, Tạo CV Chuyên nghiệp</h1>
          <p>{e(CENTER_SLOGAN)}</p>
        </div>

        <form action="/jobs" method="GET" class="pill-search">
          <input type="text" name="q" placeholder="🔍 Vị trí tuyển dụng, kỹ năng (PHP, Python, ReactJS, Tester...), tên công ty...">
          <select name="city">{city_opts}</select>
          <select name="salary">
            <option value="">💰 Tất cả mức lương</option>
            <option value="under5">Trợ cấp thực tập (&lt; 5 triệu)</option>
            <option value="5to10">5 - 10 triệu</option>
            <option value="10to20">10 - 20 triệu</option>
            <option value="over15">Trên 15 triệu</option>
            <option value="over20">Trên 20 triệu</option>
            <option value="negotiable">Thỏa thuận</option>
          </select>
          <select name="job_type">
            <option value="">💼 Tất cả loại hình</option>
            <option value="internship">Thực tập sinh (Internship)</option>
            <option value="fresher">Fresher / Mới ra trường</option>
            <option value="fulltime">Toàn thời gian</option>
            <option value="parttime">Bán thời gian</option>
          </select>
          <button type="submit" class="btn btn-primary btn-lg">Tìm kiếm</button>
        </form>

        <div class="hero-split">
          <div class="hero-cat-menu">
            <div>
              <div style="font-size:12px;font-weight:800;text-transform:uppercase;color:var(--text-light);padding:4px 10px 8px">
                📂 Chuyên ngành CNTT
              </div>
              {cat_menu_html}
            </div>
            <div style="padding:8px 10px 2px;border-top:1px solid #f3f4f6;margin-top:6px;display:flex;justify-content:space-between;font-size:12.5px">
              <a href="/jobs" style="font-weight:700">Xem tất cả vị trí</a>
              <span style="color:var(--text-light)">{stats['total_jobs']} tin mở</span>
            </div>
          </div>

          <div class="hero-promo-card">
            <div>
              <span class="promo-pill">CHƯƠNG TRÌNH TRỌNG ĐIỂM NGÀNH CNTT 2026</span>
              <h2>Tuần lễ Kết nối Thực tập &amp; Việc làm Sinh viên Công nghệ Thông tin</h2>
              <p>Hỗ trợ tạo CV IT trực tuyến, tự động chấm <strong>% độ khớp kỹ năng</strong>, nộp hồ sơ 1 chạm tới doanh nghiệp đối tác và theo dõi tiến trình duyệt 5 bước trực quan.</p>
              <div class="promo-metrics">
                <div class="promo-metric"><strong>{stats['total_jobs']}</strong><span>Tin đang mở tuyển</span></div>
                <div class="promo-metric"><strong>{stats['intern_jobs']}</strong><span>Vị trí Thực tập CNTT</span></div>
                <div class="promo-metric"><strong>{stats['total_vacancies']}+</strong><span>Chỉ tiêu tuyển dụng</span></div>
              </div>
            </div>
            <div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap">
              <a href="/jobs?job_type=internship" class="btn btn-primary">🎓 Khám phá Thực tập CNTT →</a>
              <a href="/cv-builder" class="btn btn-outline" style="background:rgba(255,255,255,0.12);color:#fff;border-color:rgba(255,255,255,0.35)">📄 Tạo CV IT Miễn phí</a>
            </div>
          </div>
        </div>
      </div>
    </section>

    <div class="container">
      <!-- LƯỚI 3 CỘT MẬT ĐỘ CAO + BỘ LỌC TỨC THÌ -->
      <section class="section">
        <div class="section-head">
          <div>
            <h2>💼 Việc làm &amp; Thực tập CNTT Tốt nhất</h2>
            <p style="font-size:13.5px;color:var(--text-light)">Lọc nhanh theo loại hình, khu vực hoặc bấm ♡ để lưu tin yêu thích ngay lập tức</p>
          </div>
          <a href="/jobs" class="btn btn-outline-emerald btn-sm">Xem toàn bộ danh sách →</a>
        </div>

        <div class="filter-strip">
          <div class="seg-tabs" role="tablist">
            <button type="button" class="seg-tab active" data-filter-type="all">Tất cả ({len(all_jobs)})</button>
            <button type="button" class="seg-tab" data-filter-type="internship">🎓 Thực tập sinh</button>
            <button type="button" class="seg-tab" data-filter-type="fresher">🚀 Fresher</button>
            <button type="button" class="seg-tab" data-filter-type="high_salary">💎 Lương cao (&ge; 12tr)</button>
          </div>
          <div class="city-chips">
            <button type="button" class="city-chip active" data-filter-city="all">Tất cả tỉnh thành</button>
            <button type="button" class="city-chip" data-filter-city="Đồng Tháp">Đồng Tháp</button>
            <button type="button" class="city-chip" data-filter-city="Cần Thơ">Cần Thơ</button>
            <button type="button" class="city-chip" data-filter-city="TP. Hồ Chí Minh">TP. HCM</button>
            <button type="button" class="city-chip" data-filter-city="Hà Nội">Hà Nội</button>
            <button type="button" class="city-chip" data-filter-city="Đà Nẵng">Đà Nẵng</button>
            <button type="button" class="city-chip" data-filter-city="Remote / Làm từ xa">Remote</button>
          </div>
        </div>

        <div id="home-smart-jobs" class="jobs-grid-3">
          {job_cards_html}
        </div>
        <div id="home-filter-empty" class="card" style="display:none;text-align:center;margin-top:12px">
          <p style="color:var(--text-muted)">Không có vị trí nào khớp bộ lọc nhanh này. Hãy chọn <strong>Tất cả</strong> hoặc dùng <a href="/jobs">Trang tìm kiếm nâng cao</a>.</p>
        </div>

        <div class="majors-ribbon">
          <span style="font-size:13px;font-weight:700;color:#0b3b2b">🏫 Định hướng thực tập các ngành CNTT — ĐH Đồng Tháp:</span>
          <div style="display:flex;gap:7px;flex-wrap:wrap">{majors_html}</div>
        </div>
      </section>

      <!-- PRO COMPANY SHOWCASE -->
      <section class="section">
        <div class="pro-company-wrap">
          <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px">
            <div>
              <span style="background:#f59e0b;color:#111827;font-size:11.5px;font-weight:800;padding:3px 10px;border-radius:99px">PRO COMPANY • {stats['total_companies']} ĐỐI TÁC XÁC THỰC</span>
              <h2 style="font-size:21px;color:#fff;margin-top:6px">🏢 Doanh nghiệp Công nghệ Tiêu biểu</h2>
            </div>
            <a href="/companies" class="btn btn-sm btn-outline" style="background:rgba(255,255,255,0.12);color:#fff;border-color:rgba(255,255,255,0.3)">Xem tất cả {stats['total_companies']} doanh nghiệp →</a>
          </div>
          <div class="pro-company-grid">{pro_comp_html}</div>
        </div>
      </section>

      <!-- TIN TỨC & CẨM NANG NGHỀ NGHIỆP CNTT -->
      <section class="section">
        <div class="section-head">
          <div>
            <h2>📰 Tin tức &amp; Cẩm nang Việc làm — Thực tập CNTT 2026</h2>
            <p style="font-size:13.5px;color:var(--text-light)">Tổng hợp kiến thức viết CV IT, mức lương thực tế, xu hướng AI/Cloud và định hướng thực tập doanh nghiệp</p>
          </div>
          <a href="/news" class="btn btn-outline-emerald btn-sm">Xem tất cả bài viết →</a>
        </div>
        <div class="news-grid">{news_cards_html}</div>
      </section>

      <!-- HỆ SINH THÁI CÔNG CỤ SINH VIÊN IT -->
      <section class="section" style="padding-bottom:44px">
        <div class="section-head">
          <div>
            <h2>🛠️ Hệ sinh thái Công cụ Hỗ trợ Sinh viên CNTT</h2>
            <p style="font-size:13.5px;color:var(--text-light)">Chuẩn bị hồ sơ chuyên nghiệp và tự tin chinh phục kỳ thực tập &amp; phỏng vấn đầu tiên</p>
          </div>
        </div>
        <div class="tools-grid">
          <a href="/cv-builder" class="tool-card">
            <div class="tool-icon">📄</div>
            <div>
              <strong style="font-size:15.5px;color:var(--text);display:block;margin-bottom:4px">Trình tạo CV Sinh viên IT</strong>
              <p style="font-size:13px;color:var(--text-muted)">Tự động dựng mẫu CV chuẩn ngành phần mềm từ hồ sơ, lưu làm CV ứng tuyển ngay hoặc xuất file PDF.</p>
            </div>
          </a>
          <a href="/tools" class="tool-card">
            <div class="tool-icon">🧮</div>
            <div>
              <strong style="font-size:15.5px;color:var(--text);display:block;margin-bottom:4px">Tính lương Gross ↔ Net &amp; Phỏng vấn IT</strong>
              <p style="font-size:13px;color:var(--text-muted)">Quy đổi lương thực nhận chuẩn Việt Nam kèm ngân hàng câu hỏi phỏng vấn Web, SQL, Tester &amp; OOP.</p>
            </div>
          </a>
          <div class="tool-card" style="cursor:pointer" onclick="document.getElementById('chat-fab').click()">
            <div class="tool-icon">🤖</div>
            <div>
              <strong style="font-size:15.5px;color:var(--text);display:block;margin-bottom:4px">Trợ lý Chatbot Tư vấn Việc làm 24/7</strong>
              <p style="font-size:13px;color:var(--text-muted)">Hỏi bằng ngôn ngữ tự nhiên để tìm việc thực tập gần bạn, gợi ý theo kỹ năng và hướng dẫn thủ tục.</p>
            </div>
          </div>
        </div>
      </section>
    </div>
    """
    return render_layout("Trang chủ", body, user=user, active_nav="home", flash=flash)


def render_jobs_list_page(
    user: dict | None,
    jobs: list[dict],
    categories: list[dict],
    filters: dict,
    saved_ids: set[int] | None = None,
    flash=None,
) -> str:
    q = filters.get("q", "")
    city = filters.get("city", "")
    salary = filters.get("salary", "")
    job_type = filters.get("job_type", "")
    cat_id = filters.get("category_id", "")

    city_opts = '<option value="">📍 Tất cả địa điểm</option>' + "".join(
        f'<option value="{e(c)}" {"selected" if c == city else ""}>{e(c)}</option>' for c in CITIES
    )
    salary_items = [
        ("", "💰 Tất cả mức lương"),
        ("under5", "Dưới 5 triệu (Trợ cấp thực tập)"),
        ("5to10", "5 - 10 triệu"),
        ("10to20", "10 - 20 triệu"),
        ("over15", "Trên 15 triệu"),
        ("over20", "Trên 20 triệu"),
        ("negotiable", "Thỏa thuận"),
    ]
    salary_opts = "".join(
        f'<option value="{val}" {"selected" if val == salary else ""}>{label}</option>'
        for val, label in salary_items
    )
    type_opts = '<option value="">💼 Tất cả loại hình</option>' + "".join(
        f'<option value="{k}" {"selected" if k == job_type else ""}>{e(v)}</option>'
        for k, v in JOB_TYPES.items()
    )
    cat_opts = '<option value="">📂 Tất cả chuyên ngành</option>' + "".join(
        f'<option value="{c["id"]}" {"selected" if str(c["id"]) == str(cat_id) else ""}>{e(c["name"])}</option>'
        for c in categories
    )

    cards_html = (
        '<div class="jobs-grid-3">' + "".join(render_topcv_job_card(j, saved_ids=saved_ids) for j in jobs) + "</div>"
        if jobs
        else """
        <div class="card" style="text-align:center;padding:48px 24px">
          <div style="font-size:42px;margin-bottom:10px">🔎</div>
          <h3>Không tìm thấy vị trí tuyển dụng phù hợp</h3>
          <p style="color:var(--text-light);margin-bottom:16px">Hãy thử mở rộng từ khóa, địa điểm hoặc mức lương tìm kiếm.</p>
          <a href="/jobs" class="btn btn-primary">Xóa bộ lọc tìm kiếm</a>
        </div>
        """
    )

    page_heading = (
        "Chương trình Thực tập sinh Công nghệ Thông tin"
        if job_type == "internship"
        else "Tìm kiếm Việc làm & Thực tập Ngành CNTT"
    )
    active_nav = "intern" if job_type == "internship" else "jobs"

    body = f"""
    <div class="hero-emerald" style="padding:26px 0 30px">
      <div class="container">
        <h1 style="font-size:24px;color:#6ee7b7;margin-bottom:6px">{e(page_heading)}</h1>
        <p style="color:#d1fae5;font-size:13.5px;margin-bottom:16px">Lọc đa tiêu chí theo vị trí chuyên môn, địa điểm, mức lương và chuyên ngành đào tạo</p>
        <form action="/jobs" method="GET" class="pill-search" style="grid-template-columns:1.5fr 0.95fr 0.95fr 0.95fr 1fr auto">
          <input type="text" name="q" value="{e(q)}" placeholder="🔍 Vị trí, kỹ năng (PHP, Python, Tester...), công ty...">
          <select name="city">{city_opts}</select>
          <select name="salary">{salary_opts}</select>
          <select name="job_type">{type_opts}</select>
          <select name="category_id">{cat_opts}</select>
          <button type="submit" class="btn btn-primary">Lọc tin</button>
        </form>
      </div>
    </div>

    <div class="container" style="padding-top:24px;padding-bottom:44px">
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:16px;flex-wrap:wrap;gap:10px">
        <p style="font-size:14.5px;color:var(--text-muted)">Tìm thấy <strong style="color:var(--emerald-dark)">{len(jobs)}</strong> vị trí đang mở tuyển</p>
        {('<a href="/jobs" class="btn btn-sm btn-outline">✕ Đặt lại bộ lọc</a>') if any([q, city, salary, job_type, cat_id]) else ''}
      </div>
      {cards_html}
    </div>
    """
    return render_layout(page_heading, body, user=user, active_nav=active_nav, flash=flash)


def render_job_detail_page(
    user: dict | None,
    job: dict,
    related_jobs: list[dict],
    existing_app: dict | None,
    candidate_profile: dict | None,
    saved: bool,
    flash=None,
) -> str:
    match_pct = job.get("match_pct", 0)
    matched_set = {s.lower() for s in job.get("matched_skills", [])}

    skills_html = "".join(
        f'<span class="skill-pill {"matched" if s.strip().lower() in matched_set else ""}" style="font-size:13px;padding:4px 12px">{e(s.strip())}</span>'
        for s in (job.get("skills_tags") or "").split(",")
        if s.strip()
    )

    match_banner = ""
    if user and user["role"] == "candidate" and match_pct > 0:
        matched_str = ", ".join(job.get("matched_skills", []))
        match_banner = f"""
        <div style="margin:14px 0;padding:12px 15px;border-radius:12px;background:#f0fdf4;border:1px solid #86efac;display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap">
          <div>
            <strong style="color:#15803d">🎯 Mức độ phù hợp với hồ sơ của bạn: {match_pct}%</strong>
            <div style="font-size:12.5px;color:#166534">Kỹ năng trùng khớp: <strong>{e(matched_str)}</strong></div>
          </div>
          <a href="/candidate?tab=profile" class="btn btn-sm btn-outline-emerald">Cập nhật kỹ năng</a>
        </div>
        """

    save_btn = ""
    if user and user["role"] == "candidate":
        save_label = "♥ Đã lưu tin" if saved else "♡ Lưu tin tuyển dụng"
        save_btn = f"""
        <form action="/jobs/{job['id']}/save" method="POST" style="display:inline">
          <button type="submit" class="btn btn-outline-emerald">{save_label}</button>
        </form>
        """

    if not user:
        apply_box = f"""
        <div class="card" id="apply-section" style="border:2px solid #86efac;background:#f0fdf4">
          <h3>📩 Ứng tuyển vào vị trí này</h3>
          <p style="color:var(--text-muted);margin-bottom:14px">Đăng nhập tài khoản <strong>Ứng viên / Sinh viên</strong> để nộp hồ sơ CV và theo dõi kết quả duyệt 5 bước từ doanh nghiệp.</p>
          <a href="/login?next=/jobs/{job['id']}" class="btn btn-primary">Đăng nhập để Ứng tuyển ngay</a>
          <a href="/register" class="btn btn-outline" style="margin-left:8px">Đăng ký Sinh viên</a>
        </div>
        """
    elif user["role"] != "candidate":
        apply_box = f"""
        <div class="card" id="apply-section">
          <h3>ℹ️ Chế độ xem dành cho {e(USER_ROLES.get(user['role']))}</h3>
          <p style="color:var(--text-muted)">Chức năng nộp CV dành cho tài khoản Ứng viên / Sinh viên.</p>
        </div>
        """
    elif existing_app:
        note_html = (
            f'<div style="margin-top:10px;padding:12px;background:#fff;border-left:4px solid var(--emerald);border-radius:6px"><strong>💬 Phản hồi từ Nhà tuyển dụng:</strong><br>{nl2br(existing_app["employer_note"])}</div>'
            if existing_app.get("employer_note")
            else ""
        )
        cv_link = (
            f'<a href="/static/uploads/cv/{e(existing_app["cv_file"])}" target="_blank">📎 Xem CV đã nộp ({e(existing_app["cv_file"])})</a>'
            if existing_app.get("cv_file")
            else "Chưa đính kèm file"
        )
        apply_box = f"""
        <div class="card" id="apply-section" style="border:2px solid #86efac;background:#f0fdf4">
          <h3>✅ Bạn đã nộp hồ sơ cho vị trí này</h3>
          <p style="margin-bottom:8px">Ngày nộp: <strong>{e(existing_app['applied_at'])}</strong> • Trạng thái duyệt: {app_status_badge(existing_app['status'])}</p>
          <p style="font-size:13.5px;margin-bottom:8px">{cv_link}</p>
          {note_html}
          <div style="margin-top:14px">
            <a href="/candidate" class="btn btn-sm btn-primary">Xem tiến trình duyệt 5 bước →</a>
          </div>
        </div>
        """
    else:
        default_cv = (candidate_profile or {}).get("default_cv", "")
        default_cv_hint = (
            f'<p style="font-size:12.5px;color:var(--emerald-dark);margin-top:5px">✔ Đã có sẵn CV mặc định: <a href="/static/uploads/cv/{e(default_cv)}" target="_blank"><strong>{e(default_cv)}</strong></a> (Hoặc vào <a href="/cv-builder">Trình tạo CV IT</a> để tạo bản mới).</p>'
            if default_cv
            else '<p style="font-size:12.5px;color:var(--text-light);margin-top:5px">Hỗ trợ PDF, DOC, DOCX, HTML, PNG, JPG (Tối đa 10MB) — hoặc tạo nhanh tại <a href="/cv-builder">Trình tạo CV IT</a>.</p>'
        )
        apply_box = f"""
        <div class="card" id="apply-section" style="border:2px solid var(--emerald)">
          <h3>📩 Nộp Hồ sơ Ứng tuyển / Đăng ký Thực tập</h3>
          <form action="/jobs/{job['id']}/apply" method="POST" enctype="multipart/form-data">
            <div class="form-grid">
              <div class="form-group">
                <label>Họ và tên ứng viên</label>
                <input type="text" class="form-control" value="{e(user['full_name'])}" disabled>
              </div>
              <div class="form-group">
                <label>Thời gian có thể bắt đầu làm việc / thực tập *</label>
                <input type="text" name="available_date" class="form-control" value="Có thể bắt đầu ngay (Theo lịch thực tập / Full-time)" required>
              </div>
              <div class="form-group full">
                <label>Tải lên Hồ sơ CV đính kèm {'(Tùy chọn nếu dùng CV mặc định)' if default_cv else '*'}</label>
                <input type="file" name="cv_file" class="form-control" accept=".pdf,.doc,.docx,.html,.txt,.png,.jpg,.jpeg" {'' if default_cv else 'required'}>
                {default_cv_hint}
              </div>
              <div class="form-group full">
                <label>Thư giới thiệu bản thân (Cover Letter) *</label>
                <textarea name="cover_letter" class="form-control" required placeholder="Giới thiệu ngắn gọn về trường/chuyên ngành, kỹ năng lập trình, đồ án tiêu biểu và mong muốn khi ứng tuyển..."></textarea>
              </div>
            </div>
            <button type="submit" class="btn btn-primary btn-lg">🚀 Gửi Hồ sơ Ứng tuyển</button>
          </form>
        </div>
        """

    related_html = (
        "".join(
            f"""
            <div style="padding:11px 0;border-bottom:1px solid var(--border)">
              <a href="/jobs/{r['id']}" style="font-weight:700;font-size:13.5px;display:block;color:var(--text)">{e(r['title'])}</a>
              <span style="font-size:12.5px;color:var(--text-muted)">{e(r['company_name'])} • 💰 {e(r['salary_label'])}</span>
            </div>
            """
            for r in related_jobs
        )
        or '<p style="font-size:13px;color:var(--text-light)">Chưa có tin tuyển dụng cùng chuyên ngành.</p>'
    )

    body = f"""
    <div class="container" style="padding-top:26px;padding-bottom:44px">
      <div style="margin-bottom:14px;font-size:13px;color:var(--text-light)">
        <a href="/">Trang chủ</a> / <a href="/jobs">Tin tuyển dụng</a> / <span>{e(job['title'])}</span>
      </div>

      <div class="two-col">
        <div>
          <div class="card">
            <div style="display:flex;gap:16px;align-items:flex-start;flex-wrap:wrap">
              <div class="company-avatar" style="width:66px;height:66px;font-size:19px;background:{e(job['logo_color'])}">
                {e(job['logo_text'])}
              </div>
              <div style="flex:1">
                <div style="margin-bottom:6px;display:flex;gap:6px;flex-wrap:wrap">
                  {job_type_badge(job['job_type'])}
                  <span class="badge badge-city">{e(job['category_icon'])} {e(job['category_name'])}</span>
                  <span class="badge badge-city">💻 {e(job.get('work_mode') or 'Tại văn phòng')}</span>
                </div>
                <h1 style="font-size:22px;line-height:1.3;margin-bottom:5px">{e(job['title'])}</h1>
                <a href="/companies/{job['company_id']}" style="font-weight:700;font-size:14.5px">{e(job['company_name'])} {'✔' if job['is_verified'] else ''}</a>
              </div>
            </div>

            {match_banner}

            <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:18px 0;padding:15px;background:#f9fafb;border-radius:12px;border:1px solid var(--border)">
              <div><span style="font-size:12px;color:var(--text-light);display:block">Mức lương / Trợ cấp</span><strong style="color:#047857">💰 {e(job['salary_label'])}</strong></div>
              <div><span style="font-size:12px;color:var(--text-light);display:block">Địa điểm</span><strong>📍 {e(job['location_city'])}</strong></div>
              <div><span style="font-size:12px;color:var(--text-light);display:block">Kinh nghiệm</span><strong>🎓 {e(job['experience_req'])}</strong></div>
              <div><span style="font-size:12px;color:var(--text-light);display:block">Cấp bậc</span><strong>{e(job['level'])}</strong></div>
              <div><span style="font-size:12px;color:var(--text-light);display:block">Số lượng tuyển</span><strong>{e(job['vacancies'])} người</strong></div>
              <div><span style="font-size:12px;color:var(--text-light);display:block">Hạn nộp hồ sơ</span><strong style="color:var(--danger)">{e(job['deadline'])}</strong></div>
            </div>

            <div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap">
              <a href="#apply-section" class="btn btn-primary">📩 Ứng tuyển ngay</a>
              {save_btn}
              <span style="margin-left:auto;font-size:12.5px;color:var(--text-light)">👁️ {job['views_count']} lượt xem</span>
            </div>
          </div>

          <div class="card">
            <h3>📋 Mô tả công việc</h3>
            <div style="color:var(--text-muted);margin-bottom:20px">{nl2br(job['description'])}</div>

            <h3>✅ Yêu cầu ứng viên</h3>
            <div style="color:var(--text-muted);margin-bottom:20px">{nl2br(job['requirements'])}</div>

            <h3>🎁 Quyền lợi &amp; Chế độ đãi ngộ</h3>
            <div style="color:var(--text-muted);margin-bottom:20px">{nl2br(job['benefits'])}</div>

            <h3>🛠️ Kỹ năng chuyên môn</h3>
            <div class="skill-pills" style="margin-bottom:18px">{skills_html}</div>

            <h3>📍 Địa chỉ làm việc cụ thể</h3>
            <p style="color:var(--text-muted)">{e(job['work_address'] or job['company_address'] or job['location_city'])}</p>
          </div>

          {apply_box}
        </div>

        <aside>
          <div class="card" style="padding:0;overflow:hidden">
            <img src="/static/images/{e(job.get('company_cover') or 'company_office_tech.jpg')}" alt="{e(job['company_name'])}" style="width:100%;height:125px;object-fit:cover;display:block">
            <div style="padding:18px 20px 20px">
              <div style="display:flex;align-items:center;gap:12px;margin-top:-36px;margin-bottom:10px">
                <div class="company-avatar" style="border:3px solid #fff;background:{e(job['logo_color'])}">{e(job['logo_text'])}</div>
                <div style="padding-top:18px">
                  <strong style="display:block">{e(job['company_name'])}</strong>
                  <span style="font-size:12px;color:var(--text-light)">{e(job['industry'])}</span>
                </div>
              </div>
              <p style="font-size:13.5px;color:var(--text-muted);margin-bottom:12px">{e(job['company_description'])}</p>
              <div style="font-size:13px;color:var(--text-muted);display:flex;flex-direction:column;gap:6px;margin-bottom:14px">
                <div>👥 Quy mô: <strong>{e(job['company_size'])}</strong></div>
                <div>📍 Khu vực: <strong>{e(job['company_city'])}</strong></div>
                {f'<div>🌐 Website: <a href="{e(job["website"])}" target="_blank">{e(job["website"])}</a></div>' if job.get('website') else ''}
              </div>
              <a href="/companies/{job['company_id']}" class="btn btn-outline-emerald btn-sm" style="width:100%">Xem trang doanh nghiệp →</a>
            </div>
          </div>

          <div class="card">
            <h3>💼 Việc làm cùng chuyên ngành</h3>
            {related_html}
          </div>
        </aside>
      </div>
    </div>
    """
    return render_layout(job["title"], body, user=user, active_nav="jobs", flash=flash)


def render_companies_page(user: dict | None, companies: list[dict], flash=None) -> str:
    cards = "".join(
        f"""
        <div class="card" style="margin-bottom:0;padding:0;overflow:hidden;display:flex;flex-direction:column">
          <img src="/static/images/{e(c.get('cover_image') or 'company_office_tech.jpg')}" alt="Văn phòng {e(c['company_name'])}" style="width:100%;height:148px;object-fit:cover;display:block">
          <div style="padding:18px 20px 20px;display:flex;flex-direction:column;gap:11px;flex:1">
            <div style="display:flex;align-items:center;gap:12px;margin-top:-36px">
              <div class="company-avatar" style="border:3px solid #fff;background:{e(c['logo_color'])}">{e(c['logo_text'])}</div>
              <div style="padding-top:16px">
                <a href="/companies/{c['id']}" style="font-weight:800;font-size:16px;color:var(--text)">{e(c['company_name'])}</a>
                <div style="font-size:12.5px;color:var(--text-light)">📍 {e(c['city'])} • 👥 {e(c['company_size'])}</div>
              </div>
            </div>
            <div style="font-size:12.5px;font-weight:700;color:var(--emerald-dark)">{e(c['industry'])}</div>
            <p style="font-size:13.5px;color:var(--text-muted);flex:1">{e(c['description'])}</p>
            <div style="display:flex;justify-content:space-between;align-items:center;padding-top:10px;border-top:1px solid var(--border)">
              <span class="badge badge-primary">{c['open_jobs']} tin đang tuyển</span>
              <a href="/companies/{c['id']}" class="btn btn-sm btn-outline-emerald">Xem chi tiết →</a>
            </div>
          </div>
        </div>
        """
        for c in companies
    )
    body = f"""
    <div class="hero-emerald" style="padding:28px 0">
      <div class="container">
        <h1 style="font-size:25px;color:#6ee7b7;margin-bottom:5px">🏢 Doanh nghiệp Công nghệ Đối tác ({len(companies)})</h1>
        <p style="color:#d1fae5">Các tập đoàn phần mềm, ngân hàng số, Fintech và chuyển đổi số liên kết tuyển dụng nhân sự &amp; sinh viên thực tập CNTT</p>
      </div>
    </div>
    <div class="container" style="padding:26px 20px 44px">
      <div class="jobs-grid-2">{cards}</div>
    </div>
    """
    return render_layout("Doanh nghiệp đối tác", body, user=user, active_nav="companies", flash=flash)


def render_company_detail_page(
    user: dict | None, company: dict, jobs: list[dict], saved_ids: set[int] | None = None, flash=None
) -> str:
    jobs_html = (
        '<div class="jobs-grid-3">' + "".join(render_topcv_job_card(j, saved_ids=saved_ids) for j in jobs) + "</div>"
        if jobs
        else '<div class="card"><p>Doanh nghiệp hiện chưa có tin tuyển dụng nào đang mở.</p></div>'
    )
    body = f"""
    <div class="container" style="padding:26px 20px 44px">
      <div class="card" style="padding:0;overflow:hidden">
        <img src="/static/images/{e(company.get('cover_image') or 'company_office_tech.jpg')}" alt="Không gian làm việc {e(company['company_name'])}" class="company-cover-hero">
        <div style="padding:0 24px 24px">
          <div style="display:flex;gap:18px;align-items:flex-end;flex-wrap:wrap;margin-top:-36px">
            <div class="company-avatar" style="width:82px;height:82px;font-size:23px;border:4px solid #fff;background:{e(company['logo_color'])}">
              {e(company['logo_text'])}
            </div>
            <div style="flex:1;padding-top:40px">
              <h1 style="font-size:24px;margin-bottom:4px">{e(company['company_name'])} {'<span style="color:#00b14f;font-size:14px">✔ Đối tác xác thực</span>' if company['is_verified'] else ''}</h1>
              <p style="color:var(--emerald-dark);font-weight:700;margin-bottom:6px">{e(company['industry'])}</p>
              <div style="font-size:13.5px;color:var(--text-muted);display:flex;gap:16px;flex-wrap:wrap">
                <span>📍 {e(company['address'] or company['city'])}</span>
                <span>👥 Quy mô: {e(company['company_size'])}</span>
                {f'<span>🌐 <a href="{e(company["website"])}" target="_blank">{e(company["website"])}</a></span>' if company.get('website') else ''}
              </div>
            </div>
          </div>
          <div style="margin-top:18px;padding-top:16px;border-top:1px solid var(--border);color:var(--text-muted)">
            <h3 style="color:var(--text);margin-bottom:8px">Giới thiệu doanh nghiệp</h3>
            <p>{nl2br(company['description'])}</p>
          </div>
        </div>
      </div>

      <h2 style="margin:22px 0 14px;color:var(--emerald-dark)">💼 Vị trí đang tuyển dụng tại {e(company['company_name'])} ({len(jobs)})</h2>
      {jobs_html}
    </div>
    """
    return render_layout(company["company_name"], body, user=user, active_nav="companies", flash=flash)


def render_login_page(next_url: str = "", flash=None) -> str:
    body = f"""
    <div class="container">
      <div class="auth-wrap card">
        <h2 style="text-align:center;font-size:23px;color:var(--emerald-dark)">Đăng nhập {e(CENTER_SHORT_NAME)}</h2>
        <p style="text-align:center;color:var(--text-light);font-size:13.5px;margin-bottom:20px">
          Truy cập cổng Việc làm &amp; Thực tập CNTT theo đúng vai trò tài khoản
        </p>

        <form id="login-form" action="/login" method="POST" autocomplete="off">
          <input type="hidden" name="next" value="{e(next_url)}">
          <div class="form-group">
            <label>Địa chỉ Email</label>
            <input type="email" id="login-email" name="email" class="form-control" placeholder="nhapemail@dthu.edu.vn" value="" autocomplete="off" readonly onfocus="this.removeAttribute('readonly');" required>
          </div>
          <div class="form-group">
            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:5px">
              <label style="margin:0">Mật khẩu</label>
              <a href="/forgot-password" style="font-size:12.5px;font-weight:600">Quên mật khẩu?</a>
            </div>
            <input type="password" id="login-password" name="password" class="form-control" placeholder="••••••••" value="" autocomplete="new-password" readonly onfocus="this.removeAttribute('readonly');" required>
          </div>
          <button type="submit" class="btn btn-primary btn-lg" style="width:100%">Đăng nhập ngay</button>
        </form>

        <div class="demo-box">
          <div style="font-size:12.5px;font-weight:700;color:var(--emerald-deep)">⚡ Đăng nhập nhanh tài khoản mẫu (Demo bảo vệ đồ án — Mật khẩu: <code>123456</code>):</div>
          <div class="demo-btns">
            <button type="button" class="btn btn-sm btn-outline-emerald" onclick="fillDemoLogin('sinhvien@dthu.edu.vn','123456')">👨‍🎓 Ứng viên / SV</button>
            <button type="button" class="btn btn-sm btn-outline-emerald" onclick="fillDemoLogin('tuyendung@viettel.com.vn','123456')">🏢 Nhà tuyển dụng</button>
            <button type="button" class="btn btn-sm btn-outline-emerald" onclick="fillDemoLogin('admin@dthu.edu.vn','123456')">⚙️ Quản trị viên</button>
          </div>
        </div>

        <p style="text-align:center;margin-top:18px;font-size:13.5px;color:var(--text-muted)">
          Chưa có tài khoản? <a href="/register" style="font-weight:700">Đăng ký tài khoản mới</a>
        </p>
      </div>
    </div>
    """
    return render_layout("Đăng nhập", body, flash=flash)


def render_register_page(flash=None) -> str:
    city_opts = "".join(f'<option value="{e(c)}">{e(c)}</option>' for c in CITIES)
    body = f"""
    <div class="container">
      <div class="auth-wrap card" style="max-width:600px">
        <h2 style="text-align:center;font-size:23px;color:var(--emerald-dark)">Đăng ký Tài khoản Mới</h2>
        <p style="text-align:center;color:var(--text-light);font-size:13.5px;margin-bottom:20px">
          Chọn vai trò để hệ thống mở đúng bộ công cụ dành cho bạn
        </p>

        <form action="/register" method="POST" autocomplete="off">
          <div class="form-group">
            <label>Bạn đăng ký với vai trò nào? *</label>
            <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px">
              <label style="border:1.5px solid var(--emerald);background:#f0fdf4;padding:12px;border-radius:12px;cursor:pointer;display:flex;align-items:center;gap:8px">
                <input type="radio" name="role" value="candidate" checked>
                <span><strong>👨‍🎓 Ứng viên / Sinh viên</strong><br><small style="color:var(--text-light)">Tạo CV, tìm việc &amp; thực tập</small></span>
              </label>
              <label style="border:1px solid var(--border);padding:12px;border-radius:12px;cursor:pointer;display:flex;align-items:center;gap:8px">
                <input type="radio" name="role" value="employer">
                <span><strong>🏢 Nhà tuyển dụng</strong><br><small style="color:var(--text-light)">Đăng tin &amp; duyệt CV</small></span>
              </label>
            </div>
          </div>

          <div class="form-grid">
            <div class="form-group">
              <label>Họ và tên người dùng *</label>
              <input type="text" name="full_name" class="form-control" placeholder="Nguyễn Văn A" required>
            </div>
            <div class="form-group">
              <label>Số điện thoại *</label>
              <input type="text" name="phone" class="form-control" placeholder="0912 345 678" required>
            </div>
            <div class="form-group">
              <label>Địa chỉ Email *</label>
              <input type="email" name="email" class="form-control" placeholder="email@dthu.edu.vn" required>
            </div>
            <div class="form-group">
              <label>Mật khẩu *</label>
              <input type="password" name="password" class="form-control" minlength="6" placeholder="Tối thiểu 6 ký tự" autocomplete="new-password" required>
            </div>
          </div>

          <div id="candidate-extra-fields">
            <div class="form-group">
              <label>Trường Đại học / Cao đẳng đang theo học</label>
              <input type="text" name="university" class="form-control" value="Trường Đại học Đồng Tháp">
            </div>
          </div>

          <div id="employer-extra-fields" style="display:none">
            <div class="form-grid">
              <div class="form-group">
                <label>Tên Doanh nghiệp / Công ty *</label>
                <input type="text" name="company_name" class="form-control" placeholder="Công ty TNHH Phần mềm ABC">
              </div>
              <div class="form-group">
                <label>Tỉnh / Thành phố</label>
                <select name="company_city" class="form-control">{city_opts}</select>
              </div>
            </div>
          </div>

          <button type="submit" class="btn btn-primary btn-lg" style="width:100%;margin-top:6px">Tạo tài khoản</button>
        </form>

        <p style="text-align:center;margin-top:16px;font-size:13.5px;color:var(--text-muted)">
          Đã có tài khoản? <a href="/login" style="font-weight:700">Đăng nhập tại đây</a>
        </p>
      </div>
    </div>
    """
    return render_layout("Đăng ký tài khoản", body, flash=flash)


def render_forgot_password_page(email: str = "", flash=None) -> str:
    body = f"""
    <div class="container">
      <div class="auth-wrap card">
        <div style="text-align:center;font-size:38px;margin-bottom:6px">🔐</div>
        <h2 style="text-align:center;font-size:23px;color:var(--emerald-dark)">Quên mật khẩu</h2>
        <p style="text-align:center;color:var(--text-light);font-size:13.5px;margin-bottom:20px">
          Nhập địa chỉ Email đã đăng ký để nhận mã xác nhận <strong>OTP (6 chữ số)</strong> đặt lại mật khẩu mới.
        </p>

        <form action="/forgot-password" method="POST" autocomplete="off">
          <div class="form-group">
            <label>Địa chỉ Email tài khoản *</label>
            <input type="email" name="email" class="form-control" value="{e(email)}" placeholder="VD: sinhvien@dthu.edu.vn" required>
          </div>
          <button type="submit" class="btn btn-primary btn-lg" style="width:100%">📨 Gửi mã xác nhận OTP</button>
        </form>

        <div class="demo-box" style="margin-top:16px;font-size:12.5px;color:var(--text-muted)">
          💡 <strong>Gợi ý kiểm thử nhanh:</strong> Bạn có thể nhập email mẫu <code>sinhvien@dthu.edu.vn</code> hoặc email tài khoản bạn vừa đăng ký để nhận mã OTP 6 số.
        </div>

        <p style="text-align:center;margin-top:18px;font-size:13.5px;color:var(--text-muted)">
          Nhớ lại mật khẩu? <a href="/login" style="font-weight:700">← Quay lại Đăng nhập</a>
        </p>
      </div>
    </div>
    """
    return render_layout("Quên mật khẩu", body, flash=flash)


def render_reset_password_page(
    email: str = "",
    demo_otp: str = "",
    full_name: str = "",
    expires_at: str = "",
    flash=None,
) -> str:
    demo_mail_box = ""
    if demo_otp:
        demo_mail_box = f"""
        <div style="background:#f0fdf4;border:1.5px solid var(--emerald);border-radius:12px;padding:15px;margin-bottom:18px">
          <div style="font-size:12.5px;font-weight:800;color:#065f46;margin-bottom:6px">📩 HỘP THƯ MÔ PHỎNG EMAIL OTP (Chế độ Demo đồ án)</div>
          <p style="font-size:13px;color:#1f2937;margin-bottom:8px">
            Xin chào <strong>{e(full_name or email)}</strong>, mã xác nhận đặt lại mật khẩu của bạn là:
          </p>
          <div style="display:flex;align-items:center;justify-content:space-between;gap:10px;background:#fff;border:1px dashed var(--emerald);border-radius:10px;padding:10px 14px">
            <span style="font-size:24px;font-weight:800;letter-spacing:5px;color:#008f3f;font-family:Consolas,monospace">{e(demo_otp)}</span>
            <button type="button" class="btn btn-sm btn-outline-emerald" onclick="document.getElementById('reset-otp-input').value='{e(demo_otp)}'">📋 Điền nhanh OTP</button>
          </div>
          <div style="font-size:11.5px;color:#4b5563;margin-top:6px">⏳ Hiệu lực đến: <strong>{e(expires_at)}</strong> (15 phút, chỉ dùng 1 lần).</div>
        </div>
        """

    body = f"""
    <div class="container">
      <div class="auth-wrap card">
        <div style="text-align:center;font-size:36px;margin-bottom:6px">🔑</div>
        <h2 style="text-align:center;font-size:23px;color:var(--emerald-dark)">Đặt lại Mật khẩu Mới</h2>
        <p style="text-align:center;color:var(--text-light);font-size:13.5px;margin-bottom:18px">
          Nhập mã xác nhận OTP 6 chữ số và mật khẩu mới cho tài khoản của bạn.
        </p>

        {demo_mail_box}

        <form action="/reset-password" method="POST" autocomplete="off">
          <div class="form-group">
            <label>Địa chỉ Email *</label>
            <input type="email" name="email" class="form-control" value="{e(email)}" required>
          </div>
          <div class="form-group">
            <label>Mã xác nhận OTP (6 chữ số) *</label>
            <input id="reset-otp-input" type="text" name="otp_code" class="form-control" maxlength="6" placeholder="Nhập 6 chữ số OTP..." required>
          </div>
          <div class="form-group">
            <label>Mật khẩu mới (tối thiểu 6 ký tự) *</label>
            <input type="password" name="new_password" class="form-control" minlength="6" autocomplete="new-password" placeholder="Nhập mật khẩu mới..." required>
          </div>
          <div class="form-group">
            <label>Xác nhận lại mật khẩu mới *</label>
            <input type="password" name="confirm_password" class="form-control" minlength="6" autocomplete="new-password" placeholder="Nhập lại mật khẩu mới..." required>
          </div>
          <button type="submit" class="btn btn-primary btn-lg" style="width:100%">✅ Xác nhận Đổi mật khẩu</button>
        </form>

        <p style="text-align:center;margin-top:16px;font-size:13px;color:var(--text-muted)">
          Chưa nhận được mã? <a href="/forgot-password" style="font-weight:700">Gửi lại mã OTP mới</a> • <a href="/login">Đăng nhập</a>
        </p>
      </div>
    </div>
    """
    return render_layout("Đặt lại mật khẩu", body, flash=flash)
