from config import APPLICATION_STATUSES, CITIES, JOB_TYPES, USER_ROLES
from utils.http_helpers import e, nl2br
from views.public_views import (
    app_status_badge,
    job_type_badge,
    render_layout,
    render_topcv_job_card,
)


def render_application_stepper(status: str) -> str:
    """Thanh tiến trình duyệt hồ sơ trực quan (Đã nộp -> Xem xét -> Phỏng vấn -> Kết quả)."""
    if status == "rejected":
        return """
        <div class="stepper" aria-label="Tiến trình hồ sơ">
          <span class="step-node done"><span class="step-dot">✓</span>Đã nộp</span>
          <span class="step-line done"></span>
          <span class="step-node done"><span class="step-dot">✓</span>Xem xét</span>
          <span class="step-line"></span>
          <span class="step-node rejected"><span class="step-dot">✕</span>Chưa phù hợp</span>
        </div>
        """

    steps = [
        ("pending", "1", "Đã nộp"),
        ("reviewing", "2", "Xem xét"),
        ("interview", "3", "Phỏng vấn"),
        ("accepted", "4", "Trúng tuyển"),
    ]
    order = {"pending": 0, "reviewing": 1, "interview": 2, "accepted": 3}
    cur_idx = order.get(status, 0)

    parts = []
    for idx, (_, num, label) in enumerate(steps):
        cls = "done" if idx < cur_idx else ("current" if idx == cur_idx else "")
        dot_txt = "✓" if idx < cur_idx or (idx == 3 and cur_idx == 3) else num
        parts.append(f'<span class="step-node {cls}"><span class="step-dot">{dot_txt}</span>{label}</span>')
        if idx < len(steps) - 1:
            line_cls = "done" if idx < cur_idx else ""
            parts.append(f'<span class="step-line {line_cls}"></span>')

    return f'<div class="stepper" aria-label="Tiến trình duyệt hồ sơ">{"".join(parts)}</div>'


def render_analytics_charts(analytics: dict, title_prefix: str = "") -> str:
    """Biểu đồ cột ngang trực quan (chạy offline 100%, không phụ thuộc CDN)."""
    cat_items = analytics.get("by_category", [])
    max_cat = max([c["total"] for c in cat_items], default=1) or 1
    cat_bars = "".join(
        f"""
        <div class="chart-row">
          <div class="chart-row-head">
            <span>{e(c.get('icon') or '💻')} {e(c['name'])}</span>
            <span style="color:var(--emerald-dark)">{c['total']} tin</span>
          </div>
          <div class="chart-track">
            <div class="chart-fill" style="width:{max(6, int((c['total']/max_cat)*100)) if c['total'] else 0}%"></div>
          </div>
        </div>
        """
        for c in cat_items
    ) or '<p style="font-size:13px;color:var(--text-light)">Chưa có dữ liệu.</p>'

    st_items = analytics.get("by_status", [])
    max_st = max([s["count"] for s in st_items], default=1) or 1
    colors = {
        "pending": "#f59e0b",
        "reviewing": "#0284c7",
        "interview": "#7c3aed",
        "accepted": "#00b14f",
        "rejected": "#ef4444",
    }
    st_bars = "".join(
        f"""
        <div class="chart-row">
          <div class="chart-row-head">
            <span>{e(s['label'])}</span>
            <strong>{s['count']} hồ sơ</strong>
          </div>
          <div class="chart-track">
            <div class="chart-fill" style="width:{max(6, int((s['count']/max_st)*100)) if s['count'] else 0}%;background:{colors.get(s['key'], '#00b14f')}"></div>
          </div>
        </div>
        """
        for s in st_items
    )

    return f"""
    <div class="charts-grid">
      <div class="card" style="margin-bottom:0">
        <h3>📊 {e(title_prefix)}Tin tuyển dụng theo Chuyên ngành CNTT</h3>
        {cat_bars}
      </div>
      <div class="card" style="margin-bottom:0">
        <h3>📈 {e(title_prefix)}Phân bố Trạng thái Hồ sơ Ứng tuyển</h3>
        {st_bars}
      </div>
    </div>
    """


# =====================================================================
# 1. TRANG DÀNH CHO ỨNG VIÊN / SINH VIÊN CNTT
# =====================================================================
def render_candidate_dashboard(
    user: dict,
    profile: dict,
    applications: list[dict],
    saved_jobs: list[dict],
    recommended_jobs: list[dict],
    saved_ids: set[int],
    tab: str = "apps",
    flash=None,
) -> str:
    if tab == "saved":
        content = (
            '<div class="jobs-grid-3">' + "".join(render_topcv_job_card(j, saved_ids=saved_ids) for j in saved_jobs) + "</div>"
            if saved_jobs
            else '<div class="card"><p>Bạn chưa lưu vị trí tuyển dụng nào. Hãy nhấn nút <strong>♡</strong> ở bất kỳ thẻ việc làm nào để lưu nhanh.</p></div>'
        )
    elif tab == "profile":
        cv_info = (
            f'<p style="font-size:13px;color:var(--emerald-dark);margin-top:6px">📎 CV mặc định hiện tại: <a href="/static/uploads/cv/{e(profile["default_cv"])}" target="_blank"><strong>{e(profile["default_cv"])}</strong></a></p>'
            if profile.get("default_cv")
            else '<p style="font-size:12.5px;color:var(--text-light);margin-top:6px">Chưa có CV mặc định. Bạn có thể tải file lên hoặc dùng <a href="/cv-builder">Trình tạo CV IT</a>.</p>'
        )
        content = f"""
        <div class="card">
          <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;margin-bottom:14px">
            <h3 style="margin:0">👨‍🎓 Cập nhật Hồ sơ Năng lực Sinh viên / Ứng viên CNTT</h3>
            <a href="/cv-builder" class="btn btn-sm btn-outline-emerald">📄 Mở Trình tạo CV IT &amp; Xuất PDF →</a>
          </div>
          <form action="/candidate/profile" method="POST" enctype="multipart/form-data">
            <div class="form-grid">
              <div class="form-group">
                <label>Họ và tên *</label>
                <input type="text" name="full_name" class="form-control" value="{e(user['full_name'])}" required>
              </div>
              <div class="form-group">
                <label>Số điện thoại *</label>
                <input type="text" name="phone" class="form-control" value="{e(user.get('phone') or '')}" required>
              </div>
              <div class="form-group">
                <label>Trường Đại học / Cao đẳng</label>
                <input type="text" name="university" class="form-control" value="{e(profile.get('university') or '')}">
              </div>
              <div class="form-group">
                <label>Chuyên ngành đào tạo</label>
                <input type="text" name="major" class="form-control" value="{e(profile.get('major') or '')}">
              </div>
              <div class="form-group">
                <label>Mã số sinh viên</label>
                <input type="text" name="student_code" class="form-control" value="{e(profile.get('student_code') or '')}">
              </div>
              <div class="form-group">
                <label>Điểm GPA (Hệ 4.0)</label>
                <input type="number" step="0.01" min="0" max="4" name="gpa" class="form-control" value="{e(profile.get('gpa') or 0)}">
              </div>
              <div class="form-group">
                <label>Năm tốt nghiệp (Dự kiến)</label>
                <input type="number" name="graduation_year" class="form-control" value="{e(profile.get('graduation_year') or 2027)}">
              </div>
              <div class="form-group">
                <label>Link GitHub / Portfolio</label>
                <input type="text" name="github_url" class="form-control" value="{e(profile.get('github_url') or '')}" placeholder="https://github.com/username">
              </div>
              <div class="form-group full">
                <label>Kỹ năng công nghệ (Ngăn cách bằng dấu phẩy — Hệ thống tự động tính % độ khớp việc làm)</label>
                <input type="text" name="skills" class="form-control" value="{e(profile.get('skills') or '')}" placeholder="VD: PHP, Python, MySQL, ReactJS, Tester, Git...">
              </div>
              <div class="form-group full">
                <label>Địa chỉ liên hệ</label>
                <input type="text" name="address" class="form-control" value="{e(profile.get('address') or '')}">
              </div>
              <div class="form-group full">
                <label>Dự án &amp; Đồ án học tập tiêu biểu</label>
                <textarea name="projects" class="form-control">{e(profile.get('projects') or '')}</textarea>
              </div>
              <div class="form-group full">
                <label>Tải lên file CV mặc định mới (PDF, DOC, DOCX, HTML, PNG, JPG)</label>
                <input type="file" name="cv_file" class="form-control" accept=".pdf,.doc,.docx,.html,.txt,.png,.jpg,.jpeg">
                {cv_info}
              </div>
              <div class="form-group full">
                <label>Giới thiệu bản thân &amp; Mục tiêu nghề nghiệp</label>
                <textarea name="bio" class="form-control">{e(profile.get('bio') or '')}</textarea>
              </div>
            </div>
            <button type="submit" class="btn btn-primary">💾 Lưu Hồ sơ Năng lực</button>
          </form>
        </div>
        """
    else:
        rows = ""
        for a in applications:
            cv_link = (
                f'<a href="/static/uploads/cv/{e(a["cv_file"])}" target="_blank" class="btn btn-sm btn-outline">📎 Xem CV</a>'
                if a.get("cv_file")
                else "—"
            )
            note = (
                f'<div style="margin-top:8px;padding:9px 12px;background:#f0fdf4;border-left:3px solid var(--emerald);border-radius:8px;font-size:13px"><strong>💬 Phản hồi từ Doanh nghiệp:</strong> {nl2br(a["employer_note"])}</div>'
                if a.get("employer_note")
                else '<div style="margin-top:6px;font-size:12.5px;color:var(--text-light)">Hồ sơ đang được doanh nghiệp tiếp nhận xử lý.</div>'
            )
            rows += f"""
            <div style="border:1px solid var(--border);border-radius:14px;padding:16px 18px;margin-bottom:14px;background:#fff">
              <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:12px;flex-wrap:wrap">
                <div>
                  <a href="/jobs/{a['job_id']}" style="font-weight:800;font-size:15.5px;color:var(--text)">{e(a['job_title'])}</a>
                  <div style="font-size:13px;color:var(--text-muted);margin-top:2px">
                    🏢 <strong>{e(a['company_name'])}</strong> • 📍 {e(a['location_city'])} • 💰 {e(a['salary_label'])}
                  </div>
                </div>
                <div style="display:flex;gap:8px;align-items:center">
                  {app_status_badge(a['status'])}
                  {cv_link}
                </div>
              </div>
              {render_application_stepper(a['status'])}
              {note}
              <div style="margin-top:8px;font-size:12px;color:var(--text-light)">🕒 Ngày nộp: {e(a['applied_at'])}</div>
            </div>
            """

        rec_html = ""
        if recommended_jobs:
            rec_cards = "".join(render_topcv_job_card(j, saved_ids=saved_ids) for j in recommended_jobs[:3])
            rec_html = f"""
            <div style="margin-top:24px">
              <h3 style="color:var(--emerald-dark);margin-bottom:12px">🎯 Gợi ý Việc làm &amp; Thực tập Khớp nhất với Kỹ năng của bạn</h3>
              <div class="jobs-grid-3">{rec_cards}</div>
            </div>
            """

        content = f"""
        <div class="card">
          <h3>📨 Theo dõi Tiến trình Hồ sơ Đã Ứng tuyển ({len(applications)})</h3>
          {rows or '<p style="color:var(--text-muted)">Bạn chưa nộp hồ sơ ứng tuyển nào. <a href="/jobs">Khám phá việc làm &amp; thực tập ngay →</a></p>'}
        </div>
        {rec_html}
        """

    body = f"""
    <div class="dash-header">
      <div class="container">
        <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px">
          <div>
            <h1 style="font-size:23px">👨‍🎓 Không gian Ứng viên: {e(user['full_name'])}</h1>
            <p style="color:#d1fae5;font-size:13.5px">{e(profile.get('university') or 'Sinh viên CNTT')} • Chuyên ngành: {e(profile.get('major') or 'CNTT')} • Kỹ năng: {e(profile.get('skills') or 'Chưa cập nhật')}</p>
          </div>
          <a href="/cv-builder" class="btn btn-primary">📄 Tạo &amp; Xuất CV PDF</a>
        </div>
        <div class="dash-tabs">
          <a href="/candidate?tab=apps" class="dash-tab {'active' if tab == 'apps' else ''}">📨 Hồ sơ đã nộp ({len(applications)})</a>
          <a href="/candidate?tab=saved" class="dash-tab {'active' if tab == 'saved' else ''}">♥ Việc làm đã lưu ({len(saved_jobs)})</a>
          <a href="/candidate?tab=profile" class="dash-tab {'active' if tab == 'profile' else ''}">📝 Hồ sơ năng lực &amp; Kỹ năng</a>
        </div>
      </div>
    </div>
    <div class="container" style="padding-bottom:44px">{content}</div>
    """
    return render_layout("Hồ sơ & Ứng tuyển", body, user=user, flash=flash)


# =====================================================================
# 2. TRANG DÀNH CHO NHÀ TUYỂN DỤNG / DOANH NGHIỆP
# =====================================================================
def render_employer_dashboard(
    user: dict,
    company: dict,
    stats: dict,
    analytics: dict,
    jobs: list[dict],
    applications: list[dict],
    tab: str = "jobs",
    filters: dict | None = None,
    flash=None,
) -> str:
    filters = filters or {}
    if tab == "company":
        city_opts = "".join(
            f'<option value="{e(c)}" {"selected" if c == company.get("city") else ""}>{e(c)}</option>'
            for c in CITIES
        )
        content = f"""
        <div class="card">
          <h3>🏢 Cập nhật Hồ sơ Doanh nghiệp Đối tác</h3>
          <form action="/employer/company" method="POST">
            <div class="form-grid">
              <div class="form-group">
                <label>Tên Doanh nghiệp / Công ty *</label>
                <input type="text" name="company_name" class="form-control" value="{e(company['company_name'])}" required>
              </div>
              <div class="form-group">
                <label>Mã số thuế</label>
                <input type="text" name="tax_code" class="form-control" value="{e(company.get('tax_code') or '')}">
              </div>
              <div class="form-group">
                <label>Ký hiệu Logo (2 - 4 chữ cái)</label>
                <input type="text" name="logo_text" maxlength="4" class="form-control" value="{e(company.get('logo_text') or 'IT')}">
              </div>
              <div class="form-group">
                <label>Màu nhận diện thương hiệu</label>
                <input type="color" name="logo_color" class="form-control" style="height:42px;padding:4px" value="{e(company.get('logo_color') or '#00b14f')}">
              </div>
              <div class="form-group">
                <label>Lĩnh vực hoạt động</label>
                <input type="text" name="industry" class="form-control" value="{e(company.get('industry') or '')}">
              </div>
              <div class="form-group">
                <label>Quy mô nhân sự</label>
                <input type="text" name="company_size" class="form-control" value="{e(company.get('company_size') or '')}">
              </div>
              <div class="form-group">
                <label>Website doanh nghiệp</label>
                <input type="text" name="website" class="form-control" value="{e(company.get('website') or '')}">
              </div>
              <div class="form-group">
                <label>Tỉnh / Thành phố chính</label>
                <select name="city" class="form-control">{city_opts}</select>
              </div>
              <div class="form-group full">
                <label>Địa chỉ trụ sở / chi nhánh</label>
                <input type="text" name="address" class="form-control" value="{e(company.get('address') or '')}">
              </div>
              <div class="form-group">
                <label>Người phụ trách tuyển dụng (HR)</label>
                <input type="text" name="full_name" class="form-control" value="{e(user['full_name'])}" required>
              </div>
              <div class="form-group">
                <label>Số điện thoại liên hệ</label>
                <input type="text" name="phone" class="form-control" value="{e(user.get('phone') or '')}">
              </div>
              <div class="form-group full">
                <label>Giới thiệu doanh nghiệp &amp; Môi trường thực tập/làm việc</label>
                <textarea name="description" class="form-control">{e(company.get('description') or '')}</textarea>
              </div>
            </div>
            <button type="submit" class="btn btn-primary">💾 Cập nhật Thông tin Doanh nghiệp</button>
          </form>
        </div>
        """
    elif tab == "applications":
        job_filter = filters.get("job_id", "")
        status_filter = filters.get("status", "")
        job_opts = '<option value="">Tất cả vị trí tuyển dụng</option>' + "".join(
            f'<option value="{j["id"]}" {"selected" if str(j["id"]) == str(job_filter) else ""}>{e(j["title"])}</option>'
            for j in jobs
        )
        st_opts = '<option value="">Tất cả trạng thái</option>' + "".join(
            f'<option value="{k}" {"selected" if k == status_filter else ""}>{e(v[0])}</option>'
            for k, v in APPLICATION_STATUSES.items()
        )

        app_cards = ""
        for a in applications:
            status_options = "".join(
                f'<option value="{k}" {"selected" if k == a["status"] else ""}>{e(v[0])}</option>'
                for k, v in APPLICATION_STATUSES.items()
            )
            cv_btn = (
                f'<a href="/static/uploads/cv/{e(a["cv_file"])}" target="_blank" class="btn btn-sm btn-outline-emerald">📎 Mở xem File CV</a>'
                if a.get("cv_file")
                else '<span class="badge badge-warning">Không có file đính kèm</span>'
            )
            match_tag = (
                f'<span class="badge badge-salary">🎯 Khớp kỹ năng: {a["match_pct"]}%</span>'
                if a.get("match_pct")
                else ""
            )
            app_cards += f"""
            <div style="border:1px solid var(--border);border-radius:14px;padding:18px;margin-bottom:15px;background:#fff">
              <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:12px;flex-wrap:wrap;margin-bottom:10px">
                <div>
                  <strong style="font-size:16px">{e(a['candidate_name'])}</strong>
                  <span style="font-size:13px;color:var(--text-muted)"> • 📧 {e(a['candidate_email'])} • 📞 {e(a.get('candidate_phone') or '—')}</span>
                  <div style="font-size:13px;color:var(--emerald-dark);font-weight:700;margin-top:3px">
                    Vị trí: <a href="/jobs/{a['job_id']}">{e(a['job_title'])}</a>
                  </div>
                </div>
                <div style="display:flex;gap:6px;flex-wrap:wrap">{match_tag} {app_status_badge(a['status'])}</div>
              </div>

              <div style="background:#f9fafb;padding:12px;border-radius:10px;font-size:13px;margin-bottom:12px;display:grid;grid-template-columns:repeat(3,1fr);gap:8px">
                <div>🎓 Trường: <strong>{e(a.get('university') or '—')}</strong></div>
                <div>📘 Ngành: <strong>{e(a.get('major') or 'CNTT')}</strong> {f"(MSSV: {e(a['student_code'])})" if a.get('student_code') else ''}</div>
                <div>⭐ GPA: <strong>{e(a.get('gpa') or '—')}</strong> • Tốt nghiệp: {e(a.get('graduation_year') or '—')}</div>
                <div style="grid-column:1/-1">🛠️ Kỹ năng: <strong>{e(a.get('skills') or 'Chưa cập nhật')}</strong></div>
                <div style="grid-column:1/-1">📅 Sẵn sàng: <strong>{e(a.get('available_date') or '—')}</strong></div>
              </div>

              <div style="font-size:13.5px;color:var(--text-muted);margin-bottom:12px">
                <strong>✉️ Thư giới thiệu:</strong><br>{nl2br(a.get('cover_letter') or 'Không có thư giới thiệu.')}
              </div>

              <div style="margin-bottom:13px;display:flex;gap:10px;align-items:center;flex-wrap:wrap">
                {cv_btn}
                {f'<a href="{e(a["github_url"])}" target="_blank" class="btn btn-sm btn-outline">💻 GitHub</a>' if a.get('github_url') else ''}
                <span style="font-size:12px;color:var(--text-light);margin-left:auto">Nộp lúc: {e(a['applied_at'])}</span>
              </div>

              <form action="/employer/applications/{a['id']}/review" method="POST" style="background:#f0fdf4;border:1px solid #bbf7d0;padding:12px;border-radius:12px;display:grid;grid-template-columns:200px 1fr auto;gap:10px;align-items:center">
                <select name="status" class="form-control">{status_options}</select>
                <input type="text" name="employer_note" class="form-control" value="{e(a.get('employer_note') or '')}" placeholder="Nhập phản hồi, lịch hẹn phỏng vấn (Hệ thống tự bắn thông báo tới SV)...">
                <button type="submit" class="btn btn-primary">✔ Cập nhật duyệt</button>
              </form>
            </div>
            """

        content = f"""
        <div class="card">
          <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px;margin-bottom:16px">
            <h3 style="margin:0">📋 Quản lý &amp; Duyệt Hồ sơ Ứng tuyển ({len(applications)})</h3>
            <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center">
              <form action="/employer" method="GET" style="display:flex;gap:8px;flex-wrap:wrap">
                <input type="hidden" name="tab" value="applications">
                <select name="job_id" class="form-control" style="width:auto">{job_opts}</select>
                <select name="status" class="form-control" style="width:auto">{st_opts}</select>
                <button type="submit" class="btn btn-outline btn-sm">Lọc hồ sơ</button>
              </form>
              <a href="/employer/applications/export" class="btn btn-dark btn-sm">📥 Xuất Excel (CSV)</a>
            </div>
          </div>
          {app_cards or '<p style="color:var(--text-muted)">Chưa có hồ sơ ứng tuyển nào khớp bộ lọc.</p>'}
        </div>
        """
    else:
        rows = ""
        for j in jobs:
            st_badge = (
                '<span class="badge badge-success">Đang mở</span>'
                if j["status"] == "approved"
                else f'<span class="badge badge-warning">{e(j["status"])}</span>'
            )
            urg = '<span class="mini-tag mini-tag-urgent" style="margin-left:4px">🔥 GẤP</span>' if j.get("is_urgent") else ""
            rows += f"""
            <tr>
              <td>
                <a href="/jobs/{j['id']}" style="font-weight:700;font-size:14.5px">{e(j['title'])}</a>{urg}
                <div style="margin-top:4px">{job_type_badge(j['job_type'])} <span class="badge badge-city">📍 {e(j['location_city'])}</span> <span class="badge badge-salary">{e(j['salary_label'])}</span></div>
              </td>
              <td>{e(j['deadline'])}<br><small style="color:var(--text-light)">👁️ {j['views_count']} lượt xem</small></td>
              <td>{st_badge}</td>
              <td>
                <a href="/employer?tab=applications&job_id={j['id']}" class="btn btn-sm btn-outline-emerald">
                  📨 {j['app_count']} hồ sơ {f"({j['pending_apps']} mới)" if j['pending_apps'] else ""}
                </a>
              </td>
              <td>
                <div style="display:flex;gap:6px;flex-wrap:wrap">
                  <a href="/employer/jobs/{j['id']}/edit" class="btn btn-sm btn-outline">✏️ Sửa</a>
                  <form action="/employer/jobs/{j['id']}/delete" method="POST" onsubmit="return confirm('Xóa tin tuyển dụng này?');">
                    <button type="submit" class="btn btn-sm btn-danger">🗑️ Xóa</button>
                  </form>
                </div>
              </td>
            </tr>
            """
        content = f"""
        {render_analytics_charts(analytics, title_prefix="Doanh nghiệp: ")}
        <div class="card">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:16px;flex-wrap:wrap;gap:10px">
            <h3 style="margin:0">💼 Danh sách Tin Tuyển dụng &amp; Thực tập ({len(jobs)})</h3>
            <div style="display:flex;gap:8px;flex-wrap:wrap">
              <a href="/employer/applications/export" class="btn btn-outline btn-sm">📥 Xuất DS Ứng viên (CSV)</a>
              <a href="/employer/jobs/new" class="btn btn-primary btn-sm">+ Đăng tin tuyển dụng mới</a>
            </div>
          </div>
          <div class="table-wrap">
            <table class="data-table">
              <thead>
                <tr>
                  <th>Tiêu đề vị trí</th>
                  <th>Hạn nộp / Lượt xem</th>
                  <th>Trạng thái</th>
                  <th>Hồ sơ ứng viên</th>
                  <th>Thao tác</th>
                </tr>
              </thead>
              <tbody>{rows or '<tr><td colspan="5">Chưa có tin đăng nào.</td></tr>'}</tbody>
            </table>
          </div>
        </div>
        """

    body = f"""
    <div class="dash-header">
      <div class="container">
        <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px">
          <div>
            <h1 style="font-size:23px">🏢 Quản lý Tuyển dụng: {e(company['company_name'])}</h1>
            <p style="color:#d1fae5;font-size:13.5px">Người phụ trách: {e(user['full_name'])} • Khu vực: {e(company.get('city'))}</p>
          </div>
          <div style="display:flex;gap:8px;flex-wrap:wrap">
            <a href="/employer/applications/export" class="btn btn-outline" style="background:rgba(255,255,255,0.12);color:#fff;border-color:rgba(255,255,255,0.3)">📥 Xuất Excel (CSV)</a>
            <a href="/employer/jobs/new" class="btn btn-primary">+ Đăng tin mới</a>
          </div>
        </div>
        <div class="dash-tabs">
          <a href="/employer?tab=jobs" class="dash-tab {'active' if tab == 'jobs' else ''}">💼 Tin tuyển dụng &amp; Biểu đồ ({stats['total_jobs']})</a>
          <a href="/employer?tab=applications" class="dash-tab {'active' if tab == 'applications' else ''}">📋 Duyệt hồ sơ ứng tuyển ({stats['total_apps']})</a>
          <a href="/employer?tab=company" class="dash-tab {'active' if tab == 'company' else ''}">🏢 Thông tin Doanh nghiệp</a>
        </div>
      </div>
    </div>

    <div class="container" style="padding-bottom:44px">
      <div class="stats-grid">
        <div class="stat-card"><div class="stat-icon">📢</div><div><strong>{stats['active_jobs']} / {stats['total_jobs']}</strong><span>Tin đang mở tuyển</span></div></div>
        <div class="stat-card"><div class="stat-icon">📨</div><div><strong>{stats['total_apps']}</strong><span>Tổng hồ sơ ứng viên</span></div></div>
        <div class="stat-card"><div class="stat-icon" style="background:var(--amber-bg);color:var(--amber)">⏳</div><div><strong>{stats['pending_apps']}</strong><span>Hồ sơ cần xem xét</span></div></div>
        <div class="stat-card"><div class="stat-icon" style="background:var(--purple-bg);color:var(--purple)">👁️</div><div><strong>{stats['total_views']}</strong><span>Tổng lượt xem tin</span></div></div>
      </div>
      {content}
    </div>
    """
    return render_layout("Quản lý Tuyển dụng", body, user=user, flash=flash)


def render_job_form_page(
    user: dict,
    company: dict,
    categories: list[dict],
    job: dict | None = None,
    flash=None,
) -> str:
    is_edit = job is not None
    j = job or {
        "title": "",
        "category_id": 1,
        "job_type": "internship",
        "level": "Thực tập sinh / Fresher",
        "work_mode": "Tại văn phòng",
        "location_city": company.get("city", "TP. Hồ Chí Minh"),
        "work_address": company.get("address", ""),
        "salary_min": 3,
        "salary_max": 5,
        "salary_label": "",
        "vacancies": 3,
        "experience_req": "Không yêu cầu kinh nghiệm (Sinh viên năm 3, 4)",
        "skills_tags": "PHP, Python, MySQL, HTML/CSS, Git",
        "deadline": "2027-04-30",
        "is_urgent": 1,
        "status": "approved",
        "description": "- Tham gia phát triển dự án phần mềm / Website thực tế dưới sự hướng dẫn của Mentor.\n- Phân tích yêu cầu, thiết kế CSDL và lập trình các phân hệ chức năng.",
        "requirements": "- Sinh viên chuyên ngành Công nghệ thông tin, Kỹ thuật phần mềm.\n- Có kiến thức cơ bản về lập trình Web và Cơ sở dữ liệu SQL.",
        "benefits": "- Hỗ trợ phụ cấp hàng tháng + thưởng dự án.\n- Hỗ trợ xác nhận dấu mộc báo cáo thực tập tốt nghiệp.\n- Cơ hội trở thành nhân viên chính thức.",
    }

    cat_opts = "".join(
        f'<option value="{c["id"]}" {"selected" if int(j["category_id"]) == int(c["id"]) else ""}>{e(c["name"])}</option>'
        for c in categories
    )
    type_opts = "".join(
        f'<option value="{k}" {"selected" if j["job_type"] == k else ""}>{e(v)}</option>'
        for k, v in JOB_TYPES.items()
    )
    city_opts = "".join(
        f'<option value="{e(c)}" {"selected" if j["location_city"] == c else ""}>{e(c)}</option>'
        for c in CITIES
    )
    mode_opts = "".join(
        f'<option value="{m}" {"selected" if (j.get("work_mode") or "Tại văn phòng") == m else ""}>{m}</option>'
        for m in ("Tại văn phòng", "Hybrid", "Remote")
    )
    action_url = f"/employer/jobs/{j['id']}/edit" if is_edit else "/employer/jobs/new"
    heading = "✏️ Cập nhật Tin Tuyển dụng / Thực tập" if is_edit else "➕ Đăng Tin Tuyển dụng / Thực tập Mới"

    status_field = ""
    if is_edit:
        status_field = f"""
        <div class="form-group">
          <label>Trạng thái hiển thị tin</label>
          <select name="status" class="form-control">
            <option value="approved" {'selected' if j['status'] == 'approved' else ''}>Đang mở nhận hồ sơ</option>
            <option value="closed" {'selected' if j['status'] == 'closed' else ''}>Đã đóng tuyển dụng</option>
          </select>
        </div>
        """

    body = f"""
    <div class="container" style="padding:26px 20px 44px">
      <div style="margin-bottom:14px"><a href="/employer">← Quay lại Quản lý Tuyển dụng</a></div>
      <div class="card">
        <h2>{heading}</h2>
        <p style="color:var(--text-light);font-size:13.5px;margin-bottom:18px">Doanh nghiệp: <strong>{e(company['company_name'])}</strong></p>

        <form action="{action_url}" method="POST">
          <div class="form-grid">
            <div class="form-group full">
              <label>Tiêu đề vị trí tuyển dụng / thực tập *</label>
              <input type="text" name="title" class="form-control" value="{e(j['title'])}" placeholder="VD: Thực tập sinh Lập trình Web (PHP / Python / MySQL)" required>
            </div>
            <div class="form-group">
              <label>Chuyên ngành CNTT *</label>
              <select name="category_id" class="form-control">{cat_opts}</select>
            </div>
            <div class="form-group">
              <label>Loại hình công việc *</label>
              <select name="job_type" class="form-control">{type_opts}</select>
            </div>
            <div class="form-group">
              <label>Tỉnh / Thành phố *</label>
              <select name="location_city" class="form-control">{city_opts}</select>
            </div>
            <div class="form-group">
              <label>Hình thức làm việc</label>
              <select name="work_mode" class="form-control">{mode_opts}</select>
            </div>
            <div class="form-group">
              <label>Cấp bậc</label>
              <input type="text" name="level" class="form-control" value="{e(j['level'])}">
            </div>
            <div class="form-group">
              <label>Số lượng cần tuyển *</label>
              <input type="number" min="1" name="vacancies" class="form-control" value="{e(j['vacancies'])}" required>
            </div>
            <div class="form-group">
              <label>Lương / Trợ cấp tối thiểu (Triệu VNĐ, nhập 0 nếu Thỏa thuận)</label>
              <input type="number" step="0.5" min="0" name="salary_min" class="form-control" value="{e(j['salary_min'])}">
            </div>
            <div class="form-group">
              <label>Lương / Trợ cấp tối đa (Triệu VNĐ)</label>
              <input type="number" step="0.5" min="0" name="salary_max" class="form-control" value="{e(j['salary_max'])}">
            </div>
            <div class="form-group">
              <label>Nhãn mức lương hiển thị (Để trống tự tạo)</label>
              <input type="text" name="salary_label" class="form-control" value="{e(j['salary_label'])}" placeholder="VD: 3 - 5 triệu">
            </div>
            <div class="form-group">
              <label>Hạn cuối nộp hồ sơ *</label>
              <input type="date" name="deadline" class="form-control" value="{e(j['deadline'])}" required>
            </div>
            <div class="form-group">
              <label>Yêu cầu kinh nghiệm</label>
              <input type="text" name="experience_req" class="form-control" value="{e(j['experience_req'])}">
            </div>
            {status_field}
            <div class="form-group" style="display:flex;align-items:center;padding-top:22px">
              <label style="display:flex;align-items:center;gap:8px;cursor:pointer;margin:0">
                <input type="checkbox" name="is_urgent" value="1" {'checked' if j.get('is_urgent') else ''}>
                <span>🔥 Đánh dấu tin <strong>TUYỂN GẤP / NỔI BẬT</strong></span>
              </label>
            </div>
            <div class="form-group full">
              <label>Từ khóa kỹ năng (Ngăn cách bằng dấu phẩy để hệ thống tự khớp ứng viên)</label>
              <input type="text" name="skills_tags" class="form-control" value="{e(j['skills_tags'])}" placeholder="PHP, MySQL, Python, ReactJS, Tester...">
            </div>
            <div class="form-group full">
              <label>Địa chỉ làm việc cụ thể</label>
              <input type="text" name="work_address" class="form-control" value="{e(j['work_address'])}">
            </div>
            <div class="form-group full">
              <label>Mô tả công việc chi tiết *</label>
              <textarea name="description" class="form-control" required>{e(j['description'])}</textarea>
            </div>
            <div class="form-group full">
              <label>Yêu cầu chuyên môn &amp; kỹ năng *</label>
              <textarea name="requirements" class="form-control" required>{e(j['requirements'])}</textarea>
            </div>
            <div class="form-group full">
              <label>Quyền lợi, phụ cấp thực tập &amp; chế độ đãi ngộ *</label>
              <textarea name="benefits" class="form-control" required>{e(j['benefits'])}</textarea>
            </div>
          </div>

          <div style="display:flex;gap:12px">
            <button type="submit" class="btn btn-primary btn-lg">{'💾 Lưu cập nhật tin' if is_edit else '🚀 Đăng tin tuyển dụng'}</button>
            <a href="/employer" class="btn btn-outline btn-lg">Hủy bỏ</a>
          </div>
        </form>
      </div>
    </div>
    """
    return render_layout(heading, body, user=user, flash=flash)


# =====================================================================
# 3. TRANG QUẢN TRỊ HỆ THỐNG (ADMIN DASHBOARD)
# =====================================================================
def render_admin_dashboard(
    user: dict,
    data: dict,
    analytics: dict,
    categories: list[dict],
    tab: str = "jobs",
    flash=None,
) -> str:
    stats = data["stats"]

    if tab == "users":
        rows = ""
        for u in data["users"]:
            role_badge = USER_ROLES.get(u["role"], u["role"])
            st_badge = (
                '<span class="badge badge-success">Hoạt động</span>'
                if u["status"] == "active"
                else '<span class="badge badge-danger">Đã khóa</span>'
            )
            actions = (
                '<span style="font-size:12px;color:var(--text-light)">Tài khoản hiện tại</span>'
                if u["id"] == user["id"]
                else f"""
                <div style="display:flex;gap:6px;flex-wrap:wrap">
                  <form action="/admin/users/{u['id']}" method="POST">
                    <input type="hidden" name="action" value="toggle_lock">
                    <button type="submit" class="btn btn-sm {'btn-danger' if u['status'] == 'active' else 'btn-primary'}">
                      {'🔒 Khóa' if u['status'] == 'active' else '🔓 Mở khóa'}
                    </button>
                  </form>
                  <form action="/admin/users/{u['id']}" method="POST" style="display:flex;gap:4px">
                    <select name="action" class="form-control" style="padding:4px 8px;font-size:12px;width:auto">
                      <option value="role_candidate" {'selected' if u['role'] == 'candidate' else ''}>Quyền: Ứng viên</option>
                      <option value="role_employer" {'selected' if u['role'] == 'employer' else ''}>Quyền: Nhà tuyển dụng</option>
                      <option value="role_admin" {'selected' if u['role'] == 'admin' else ''}>Quyền: Quản trị</option>
                    </select>
                    <button type="submit" class="btn btn-sm btn-outline">Đổi quyền</button>
                  </form>
                </div>
                """
            )
            rows += f"""
            <tr>
              <td>#{u['id']}</td>
              <td><strong>{e(u['full_name'])}</strong><br><small style="color:var(--text-light)">{e(u['email'])} • {e(u.get('phone') or '')}</small></td>
              <td><span class="badge badge-primary">{e(role_badge)}</span></td>
              <td>{st_badge}</td>
              <td>{actions}</td>
            </tr>
            """
        content = f"""
        <div class="card">
          <h3>👥 Quản lý Người dùng &amp; Phân quyền Hệ thống ({len(data['users'])})</h3>
          <div class="table-wrap">
            <table class="data-table">
              <thead><tr><th>ID</th><th>Họ tên / Email</th><th>Vai trò hiện tại</th><th>Trạng thái</th><th>Phân quyền &amp; Khóa</th></tr></thead>
              <tbody>{rows}</tbody>
            </table>
          </div>
        </div>
        """
    elif tab == "companies":
        rows = ""
        for c in data["companies"]:
            v_badge = (
                '<span class="badge badge-success">✔ Đã xác thực</span>'
                if c["is_verified"]
                else '<span class="badge badge-warning">Chưa xác thực</span>'
            )
            rows += f"""
            <tr>
              <td><strong>{e(c['company_name'])}</strong><br><small style="color:var(--text-light)">MST: {e(c.get('tax_code') or '—')} • 📍 {e(c['city'])}</small></td>
              <td>{e(c['owner_name'])}<br><small>{e(c['owner_email'])}</small></td>
              <td>{e(c['industry'])}</td>
              <td>{v_badge}</td>
              <td>
                <form action="/admin/companies/{c['id']}/verify" method="POST">
                  <button type="submit" class="btn btn-sm btn-outline-emerald">
                    {'Hủy xác thực' if c['is_verified'] else '✔ Cấp tích xác thực'}
                  </button>
                </form>
              </td>
            </tr>
            """
        content = f"""
        <div class="card">
          <h3>🏢 Quản lý &amp; Xác thực Doanh nghiệp Đối tác ({len(data['companies'])})</h3>
          <div class="table-wrap">
            <table class="data-table">
              <thead><tr><th>Doanh nghiệp</th><th>Tài khoản đại diện</th><th>Lĩnh vực</th><th>Xác thực</th><th>Thao tác</th></tr></thead>
              <tbody>{rows}</tbody>
            </table>
          </div>
        </div>
        """
    elif tab == "categories":
        cat_rows = "".join(
            f"<tr><td>#{c['id']}</td><td>{e(c['icon'])} <strong>{e(c['name'])}</strong></td><td><code>{e(c['slug'])}</code></td><td>{c['job_count']} tin</td></tr>"
            for c in categories
        )
        app_rows = "".join(
            f"<tr><td><strong>{e(a['candidate_name'])}</strong><br><small>{e(a['candidate_email'])}</small></td><td>{e(a['job_title'])}</td><td>{e(a['company_name'])}</td><td>{app_status_badge(a['status'])}</td><td>{e(a['applied_at'])}</td></tr>"
            for a in data["applications"]
        )
        content = f"""
        <div class="card">
          <h3>📂 Danh mục Chuyên ngành CNTT</h3>
          <form action="/admin/categories" method="POST" style="display:flex;gap:10px;margin-bottom:16px;flex-wrap:wrap">
            <input type="text" name="icon" class="form-control" style="width:80px" value="💻" placeholder="Icon">
            <input type="text" name="name" class="form-control" style="flex:1" placeholder="Nhập tên chuyên ngành CNTT mới (VD: DevOps &amp; Cloud)" required>
            <button type="submit" class="btn btn-primary">+ Thêm chuyên ngành</button>
          </form>
          <div class="table-wrap">
            <table class="data-table">
              <thead><tr><th>ID</th><th>Tên chuyên ngành</th><th>Slug</th><th>Số tin đăng</th></tr></thead>
              <tbody>{cat_rows}</tbody>
            </table>
          </div>
        </div>

        <div class="card">
          <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;margin-bottom:12px">
            <h3 style="margin:0">📨 Nhật ký Hồ sơ Ứng tuyển Toàn hệ thống ({len(data['applications'])})</h3>
            <a href="/admin/applications/export" class="btn btn-sm btn-dark">📥 Xuất toàn bộ ra Excel (CSV)</a>
          </div>
          <div class="table-wrap">
            <table class="data-table">
              <thead><tr><th>Ứng viên</th><th>Vị trí ứng tuyển</th><th>Doanh nghiệp</th><th>Trạng thái</th><th>Ngày nộp</th></tr></thead>
              <tbody>{app_rows}</tbody>
            </table>
          </div>
        </div>
        """
    else:
        rows = ""
        for j in data["jobs"]:
            st_map = {
                "approved": '<span class="badge badge-success">Đã duyệt (Mở)</span>',
                "pending": '<span class="badge badge-warning">Chờ duyệt</span>',
                "closed": '<span class="badge badge-city">Đã đóng</span>',
                "rejected": '<span class="badge badge-danger">Từ chối</span>',
            }
            rows += f"""
            <tr>
              <td>
                <a href="/jobs/{j['id']}" style="font-weight:700">{e(j['title'])}</a>
                <div style="font-size:12.5px;color:var(--text-muted)">{e(j['company_name'])} • 📍 {e(j['location_city'])}</div>
                <div style="margin-top:4px">{job_type_badge(j['job_type'])} <span class="badge badge-salary">{e(j['salary_label'])}</span></div>
              </td>
              <td>{e(j['category_name'])}</td>
              <td>{j['app_count']} hồ sơ<br><small>👁️ {j['views_count']} xem</small></td>
              <td>{st_map.get(j['status'], j['status'])}</td>
              <td>
                <div style="display:flex;gap:6px;flex-wrap:wrap">
                  {f'<form action="/admin/jobs/{j["id"]}" method="POST"><input type="hidden" name="status" value="approved"><button class="btn btn-sm btn-primary">✔ Duyệt mở</button></form>' if j['status'] != 'approved' else ''}
                  {f'<form action="/admin/jobs/{j["id"]}" method="POST"><input type="hidden" name="status" value="closed"><button class="btn btn-sm btn-outline">Đóng tin</button></form>' if j['status'] == 'approved' else ''}
                  <form action="/admin/jobs/{j['id']}" method="POST" onsubmit="return confirm('Xóa vĩnh viễn tin này?');">
                    <input type="hidden" name="status" value="delete">
                    <button class="btn btn-sm btn-danger">🗑️ Xóa</button>
                  </form>
                </div>
              </td>
            </tr>
            """
        content = f"""
        {render_analytics_charts(analytics, title_prefix="Toàn hệ thống: ")}
        <div class="card">
          <h3>📢 Kiểm duyệt &amp; Quản lý Toàn bộ Tin Tuyển dụng ({len(data['jobs'])})</h3>
          <div class="table-wrap">
            <table class="data-table">
              <thead><tr><th>Vị trí tuyển dụng / Công ty</th><th>Chuyên ngành</th><th>Thống kê</th><th>Trạng thái</th><th>Thao tác quản trị</th></tr></thead>
              <tbody>{rows}</tbody>
            </table>
          </div>
        </div>
        """

    body = f"""
    <div class="dash-header">
      <div class="container">
        <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px">
          <div>
            <h1 style="font-size:23px">⚙️ Bảng điều khiển Quản trị viên Hệ thống</h1>
            <p style="color:#d1fae5;font-size:13.5px">Thống kê trực quan, quản lý phân quyền, xác thực doanh nghiệp và xuất báo cáo toàn hệ thống</p>
          </div>
          <a href="/admin/applications/export" class="btn btn-primary">📥 Xuất Báo cáo Hồ sơ (CSV/Excel)</a>
        </div>
        <div class="dash-tabs">
          <a href="/admin?tab=jobs" class="dash-tab {'active' if tab == 'jobs' else ''}">📊 Biểu đồ &amp; Tin đăng ({stats['jobs']})</a>
          <a href="/admin?tab=users" class="dash-tab {'active' if tab == 'users' else ''}">👥 Người dùng &amp; Phân quyền ({stats['users']})</a>
          <a href="/admin?tab=companies" class="dash-tab {'active' if tab == 'companies' else ''}">🏢 Doanh nghiệp ({stats['companies']})</a>
          <a href="/admin?tab=categories" class="dash-tab {'active' if tab == 'categories' else ''}">📂 Chuyên ngành &amp; Hồ sơ ({stats['applications']})</a>
        </div>
      </div>
    </div>

    <div class="container" style="padding-bottom:44px">
      <div class="stats-grid">
        <div class="stat-card"><div class="stat-icon">👥</div><div><strong>{stats['users']}</strong><span>Tài khoản ({stats['candidates']} UV, {stats['employers']} NTD)</span></div></div>
        <div class="stat-card"><div class="stat-icon" style="background:var(--amber-bg);color:var(--amber)">🏢</div><div><strong>{stats['companies']}</strong><span>Doanh nghiệp đối tác</span></div></div>
        <div class="stat-card"><div class="stat-icon">💼</div><div><strong>{stats['jobs']}</strong><span>Tin đăng ({stats['internships']} tin Thực tập)</span></div></div>
        <div class="stat-card"><div class="stat-icon" style="background:var(--purple-bg);color:var(--purple)">📨</div><div><strong>{stats['applications']}</strong><span>Hồ sơ ({stats['accepted_apps']} trúng tuyển)</span></div></div>
      </div>
      {content}
    </div>
    """
    return render_layout("Quản trị hệ thống", body, user=user, flash=flash)
