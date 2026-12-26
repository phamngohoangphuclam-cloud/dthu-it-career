import json
import mimetypes
import os
import re
import sys
import webbrowser
from wsgiref.simple_server import make_server

from config import BASE_DIR, CENTER_NAME, HOST, PORT
from database.db import init_db
from models import chatbot_engine
from models import repositories as repo
from utils.http_helpers import (
    make_flash_cookie,
    parse_cookies,
    parse_post_data,
    parse_query,
    read_flash_cookie,
    save_uploaded_cv,
)
from views.dashboard_views import (
    render_admin_dashboard,
    render_candidate_dashboard,
    render_employer_dashboard,
    render_job_form_page,
)
from views.public_views import (
    render_companies_page,
    render_company_detail_page,
    render_forgot_password_page,
    render_home_page,
    render_job_detail_page,
    render_jobs_list_page,
    render_layout,
    render_login_page,
    render_register_page,
    render_reset_password_page,
)
from views.tools_views import (
    build_standalone_cv_html,
    render_cv_builder_page,
    render_news_detail_page,
    render_news_list_page,
    render_tools_page,
)


def html_response(start_response, html_text: str, status: str = "200 OK", extra_headers=None):
    data = html_text.encode("utf-8")
    headers = [
        ("Content-Type", "text/html; charset=utf-8"),
        ("Content-Length", str(len(data))),
    ]
    if extra_headers:
        headers.extend(extra_headers)
    start_response(status, headers)
    return [data]


def json_response(start_response, payload: dict, status: str = "200 OK"):
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    start_response(
        status,
        [
            ("Content-Type", "application/json; charset=utf-8"),
            ("Content-Length", str(len(data))),
        ],
    )
    return [data]


def csv_response(start_response, csv_bytes: bytes, filename: str):
    start_response(
        "200 OK",
        [
            ("Content-Type", "text/csv; charset=utf-8"),
            ("Content-Disposition", f'attachment; filename="{filename}"'),
            ("Content-Length", str(len(csv_bytes))),
        ],
    )
    return [csv_bytes]


def redirect(start_response, location: str, flash_msg: str | None = None, flash_cat: str = "success", extra_headers=None):
    headers = [("Location", location)]
    if flash_msg:
        headers.append(("Set-Cookie", make_flash_cookie(flash_msg, flash_cat)))
    if extra_headers:
        headers.extend(extra_headers)
    start_response("303 See Other", headers)
    return [b""]


def serve_static(environ, start_response, rel_path: str):
    safe_norm = os.path.normpath(rel_path).lstrip("\\/")
    full_path = os.path.abspath(os.path.join(BASE_DIR, "static", safe_norm))
    static_root = os.path.abspath(os.path.join(BASE_DIR, "static"))

    if not full_path.startswith(static_root) or not os.path.isfile(full_path):
        start_response("404 Not Found", [("Content-Type", "text/plain; charset=utf-8")])
        return ["Không tìm thấy tệp.".encode("utf-8")]

    ctype, _ = mimetypes.guess_type(full_path)
    ctype = ctype or "application/octet-stream"
    if ctype.startswith("text/") or ctype in ("application/javascript",):
        ctype += "; charset=utf-8"

    with open(full_path, "rb") as f:
        content = f.read()

    start_response(
        "200 OK",
        [
            ("Content-Type", ctype),
            ("Content-Length", str(len(content))),
        ],
    )
    return [content]


def application(environ, start_response):
    path = environ.get("PATH_INFO", "/") or "/"
    try:
        path = path.encode("latin-1").decode("utf-8")
    except Exception:
        pass

    method = environ.get("REQUEST_METHOD", "GET").upper()

    if path.startswith("/static/"):
        return serve_static(environ, start_response, path[len("/static/"):])

    cookies = parse_cookies(environ)
    query = parse_query(environ)
    user = repo.get_user_by_session(cookies.get("session_token", ""))
    flash = read_flash_cookie(cookies)
    clear_flash_headers = [("Set-Cookie", "flash_msg=; Path=/; Max-Age=0")] if flash else []
    saved_ids = repo.get_saved_job_ids(user["id"]) if user and user["role"] == "candidate" else set()

    # -----------------------------------------------------------------
    # 0. CÁC API JSON (CHATBOT, LƯU TIN AJAX, THÔNG BÁO)
    # -----------------------------------------------------------------
    if path == "/api/chat" and method == "POST":
        try:
            length = int(environ.get("CONTENT_LENGTH") or 0)
            body = environ["wsgi.input"].read(length).decode("utf-8", errors="replace") if length > 0 else "{}"
            payload = json.loads(body) if body.strip() else {}
        except Exception:
            payload = {}
        reply = chatbot_engine.generate_chat_reply(payload.get("message", ""), user=user)
        return json_response(start_response, reply)

    m_api_save = re.fullmatch(r"/api/jobs/(\d+)/save", path)
    if m_api_save and method == "POST":
        if not user:
            return json_response(start_response, {"ok": False, "message": "Vui lòng đăng nhập."}, status="401 Unauthorized")
        if user["role"] != "candidate":
            return json_response(start_response, {"ok": False, "message": "Chức năng lưu tin dành cho tài khoản Ứng viên / Sinh viên."})
        saved = repo.toggle_saved_job(user["id"], int(m_api_save.group(1)))
        return json_response(start_response, {"ok": True, "saved": saved})

    if path == "/api/notifications/read" and method == "POST":
        if user:
            repo.mark_all_notifications_read(user["id"])
        return json_response(start_response, {"ok": True})

    # -----------------------------------------------------------------
    # 1. TRANG CHỦ, TÌM KIẾM, CHI TIẾT, DOANH NGHIỆP, TẠO CV & CÔNG CỤ
    # -----------------------------------------------------------------
    if path == "/" and method == "GET":
        stats = repo.get_home_stats()
        categories = repo.list_categories()
        all_jobs = repo.attach_match_scores(repo.search_jobs(limit=15), user)
        companies = repo.list_companies()
        articles = repo.list_articles(limit=4)
        html_doc = render_home_page(
            user, stats, categories, all_jobs, companies, articles=articles, saved_ids=saved_ids, flash=flash
        )
        return html_response(start_response, html_doc, extra_headers=clear_flash_headers)

    if path == "/jobs" and method == "GET":
        jobs = repo.search_jobs(
            q=query.get("q", ""),
            city=query.get("city", ""),
            salary=query.get("salary", ""),
            job_type=query.get("job_type", ""),
            category_id=query.get("category_id", ""),
        )
        repo.attach_match_scores(jobs, user)
        categories = repo.list_categories()
        html_doc = render_jobs_list_page(user, jobs, categories, query, saved_ids=saved_ids, flash=flash)
        return html_response(start_response, html_doc, extra_headers=clear_flash_headers)

    m_job = re.fullmatch(r"/jobs/(\d+)", path)
    if m_job and method == "GET":
        job_id = int(m_job.group(1))
        job = repo.get_job_detail(job_id, increment_view=True)
        if not job:
            return html_response(
                start_response,
                render_layout("Không tìm thấy", '<div class="container" style="padding:48px 20px"><h2>Không tìm thấy tin tuyển dụng.</h2><a href="/jobs">Quay lại danh sách</a></div>', user=user),
                status="404 Not Found",
            )
        repo.attach_match_scores([job], user)
        related = repo.get_related_jobs(job_id, job["category_id"])
        existing_app = None
        cand_profile = None
        saved = False
        if user and user["role"] == "candidate":
            existing_app = repo.get_application_for_job(job_id, user["id"])
            cand_profile = repo.get_candidate_profile(user["id"])
            saved = repo.is_job_saved(user["id"], job_id)
        html_doc = render_job_detail_page(user, job, related, existing_app, cand_profile, saved, flash=flash)
        return html_response(start_response, html_doc, extra_headers=clear_flash_headers)

    m_save = re.fullmatch(r"/jobs/(\d+)/save", path)
    if m_save and method == "POST":
        job_id = int(m_save.group(1))
        if not user or user["role"] != "candidate":
            return redirect(start_response, f"/login?next=/jobs/{job_id}", "Vui lòng đăng nhập tài khoản Ứng viên.", "info")
        is_saved = repo.toggle_saved_job(user["id"], job_id)
        msg = "Đã lưu tin vào danh sách yêu thích!" if is_saved else "Đã bỏ lưu tin tuyển dụng."
        return redirect(start_response, f"/jobs/{job_id}", msg, "success")

    m_apply = re.fullmatch(r"/jobs/(\d+)/apply", path)
    if m_apply and method == "POST":
        job_id = int(m_apply.group(1))
        if not user or user["role"] != "candidate":
            return redirect(start_response, f"/login?next=/jobs/{job_id}", "Vui lòng đăng nhập tài khoản Ứng viên để nộp CV.", "error")

        fields, files = parse_post_data(environ)
        saved_cv, err = save_uploaded_cv(files.get("cv_file"), prefix=f"UV{user['id']}_Job{job_id}")
        if err:
            return redirect(start_response, f"/jobs/{job_id}", err, "error")

        if not saved_cv:
            profile = repo.get_candidate_profile(user["id"])
            saved_cv = profile.get("default_cv", "")

        if not saved_cv:
            return redirect(start_response, f"/jobs/{job_id}", "Vui lòng đính kèm file CV hoặc tạo CV bằng Trình tạo CV IT.", "error")

        ok, msg = repo.submit_application(
            job_id=job_id,
            candidate_id=user["id"],
            cv_file=saved_cv,
            cover_letter=fields.get("cover_letter", ""),
            available_date=fields.get("available_date", "Có thể bắt đầu ngay"),
        )
        return redirect(start_response, f"/jobs/{job_id}", msg, "success" if ok else "error")

    if path == "/companies" and method == "GET":
        companies = repo.list_companies()
        return html_response(
            start_response,
            render_companies_page(user, companies, flash=flash),
            extra_headers=clear_flash_headers,
        )

    m_comp = re.fullmatch(r"/companies/(\d+)", path)
    if m_comp and method == "GET":
        cid = int(m_comp.group(1))
        company = repo.get_company_by_id(cid)
        if not company:
            return redirect(start_response, "/companies", "Không tìm thấy doanh nghiệp.", "error")
        jobs = repo.attach_match_scores(repo.search_jobs(company_id=str(cid)), user)
        return html_response(
            start_response,
            render_company_detail_page(user, company, jobs, saved_ids=saved_ids, flash=flash),
            extra_headers=clear_flash_headers,
        )

    # TRÌNH TẠO CV IT TRỰC TUYẾN
    if path == "/cv-builder" and method == "GET":
        profile = repo.get_candidate_profile(user["id"]) if user and user["role"] == "candidate" else None
        return html_response(
            start_response,
            render_cv_builder_page(user, profile=profile, flash=flash),
            extra_headers=clear_flash_headers,
        )

    if path == "/cv-builder/save" and method == "POST":
        if not user or user["role"] != "candidate":
            return redirect(start_response, "/login?next=/cv-builder", "Vui lòng đăng nhập tài khoản Ứng viên / Sinh viên để lưu CV.", "error")
        fields, _ = parse_post_data(environ)
        cv_html = build_standalone_cv_html(fields)
        saved_name = repo.save_generated_cv_html(user["id"], fields.get("full_name", user["full_name"]), cv_html, fields)
        return redirect(
            start_response,
            "/cv-builder",
            f"Đã lưu CV mới ({saved_name}) làm CV mặc định! Bạn có thể ứng tuyển ngay vào các vị trí CNTT.",
            "success",
        )

    # CÔNG CỤ SINH VIÊN IT (GROSS-NET & PHỎNG VẤN)
    if path == "/tools" and method == "GET":
        return html_response(
            start_response,
            render_tools_page(user, flash=flash),
            extra_headers=clear_flash_headers,
        )

    # TIN TỨC & CẨM NANG NGHỀ NGHIỆP CNTT
    if path == "/news" and method == "GET":
        articles = repo.list_articles(limit=20)
        return html_response(
            start_response,
            render_news_list_page(user, articles, flash=flash),
            extra_headers=clear_flash_headers,
        )

    m_news = re.fullmatch(r"/news/(\d+)", path)
    if m_news and method == "GET":
        art = repo.get_article_by_id(int(m_news.group(1)), increment_view=True)
        if not art:
            return redirect(start_response, "/news", "Không tìm thấy bài viết.", "error")
        others = repo.list_articles(limit=6)
        return html_response(
            start_response,
            render_news_detail_page(user, art, others, flash=flash),
            extra_headers=clear_flash_headers,
        )

    # -----------------------------------------------------------------
    # 2. ĐĂNG NHẬP / ĐĂNG KÝ / ĐĂNG XUẤT
    # -----------------------------------------------------------------
    if path == "/login":
        if method == "GET":
            return html_response(
                start_response,
                render_login_page(next_url=query.get("next", ""), flash=flash),
                extra_headers=clear_flash_headers,
            )
        fields, _ = parse_post_data(environ)
        auth_user, err = repo.authenticate_user(fields.get("email", ""), fields.get("password", ""))
        if err:
            return redirect(start_response, "/login", err, "error")
        token = repo.create_session(auth_user["id"])
        cookie_hdr = f"session_token={token}; Path=/; HttpOnly; SameSite=Lax"
        next_url = fields.get("next", "").strip()
        if not next_url.startswith("/"):
            if auth_user["role"] == "admin":
                next_url = "/admin"
            elif auth_user["role"] == "employer":
                next_url = "/employer"
            else:
                next_url = "/"
        return redirect(
            start_response,
            next_url,
            f"Xin chào {auth_user['full_name']}! Đăng nhập thành công.",
            "success",
            extra_headers=[("Set-Cookie", cookie_hdr)],
        )

    if path == "/register":
        if method == "GET":
            return html_response(
                start_response,
                render_register_page(flash=flash),
                extra_headers=clear_flash_headers,
            )
        fields, _ = parse_post_data(environ)
        new_user, err = repo.register_user(
            full_name=fields.get("full_name", ""),
            email=fields.get("email", ""),
            password=fields.get("password", ""),
            phone=fields.get("phone", ""),
            role=fields.get("role", "candidate"),
            company_name=fields.get("company_name", ""),
            company_city=fields.get("company_city", "TP. Hồ Chí Minh"),
            university=fields.get("university", ""),
        )
        if err:
            return redirect(start_response, "/register", err, "error")
        token = repo.create_session(new_user["id"])
        cookie_hdr = f"session_token={token}; Path=/; HttpOnly; SameSite=Lax"
        dest = "/employer" if new_user["role"] == "employer" else "/candidate?tab=profile"
        return redirect(
            start_response,
            dest,
            "Đăng ký tài khoản thành công! Chào mừng bạn đến với hệ thống.",
            "success",
            extra_headers=[("Set-Cookie", cookie_hdr)],
        )

    if path == "/logout":
        repo.delete_session(cookies.get("session_token", ""))
        return redirect(
            start_response,
            "/",
            "Đã đăng xuất khỏi hệ thống.",
            "info",
            extra_headers=[("Set-Cookie", "session_token=; Path=/; Max-Age=0")],
        )

    # QUÊN MẬT KHẨU & ĐẶT LẠI MẬT KHẨU QUA MÃ OTP 6 SỐ
    if path == "/forgot-password":
        if method == "GET":
            return html_response(
                start_response,
                render_forgot_password_page(email=query.get("email", ""), flash=flash),
                extra_headers=clear_flash_headers,
            )
        fields, _ = parse_post_data(environ)
        otp_info, err = repo.create_password_reset_otp(fields.get("email", ""))
        if err:
            return redirect(start_response, "/forgot-password", err, "error")
        return html_response(
            start_response,
            render_reset_password_page(
                email=otp_info["email"],
                demo_otp=otp_info["otp_code"],
                full_name=otp_info["full_name"],
                expires_at=otp_info["expires_at"],
                flash=("success", f"Đã tạo mã xác nhận OTP 6 số cho {otp_info['email']}!"),
            ),
            extra_headers=clear_flash_headers,
        )

    if path == "/reset-password":
        if method == "GET":
            return html_response(
                start_response,
                render_reset_password_page(email=query.get("email", ""), flash=flash),
                extra_headers=clear_flash_headers,
            )
        fields, _ = parse_post_data(environ)
        ok, msg = repo.reset_password_with_otp(
            email=fields.get("email", ""),
            otp_code=fields.get("otp_code", ""),
            new_password=fields.get("new_password", ""),
            confirm_password=fields.get("confirm_password", ""),
        )
        if not ok:
            return html_response(
                start_response,
                render_reset_password_page(
                    email=fields.get("email", ""),
                    flash=("error", msg),
                ),
                extra_headers=clear_flash_headers,
            )
        return redirect(start_response, "/login", msg, "success")

    # -----------------------------------------------------------------
    # 3. PHÂN QUYỀN ỨNG VIÊN (CANDIDATE)
    # -----------------------------------------------------------------
    if path.startswith("/candidate"):
        if not user or user["role"] != "candidate":
            return redirect(start_response, "/login?next=/candidate", "Vui lòng đăng nhập bằng tài khoản Ứng viên / Sinh viên.", "error")

        if path == "/candidate" and method == "GET":
            profile = repo.get_candidate_profile(user["id"])
            apps = repo.list_candidate_applications(user["id"])
            saved_jobs = repo.attach_match_scores(repo.list_saved_jobs(user["id"]), user)
            all_open = repo.attach_match_scores(repo.search_jobs(limit=20), user)
            recommended = sorted(all_open, key=lambda x: (x.get("match_pct", 0), x["views_count"]), reverse=True)[:3]
            tab = query.get("tab", "apps")
            return html_response(
                start_response,
                render_candidate_dashboard(user, profile, apps, saved_jobs, recommended, saved_ids, tab=tab, flash=flash),
                extra_headers=clear_flash_headers,
            )

        if path == "/candidate/profile" and method == "POST":
            fields, files = parse_post_data(environ)
            saved_cv, err = save_uploaded_cv(files.get("cv_file"), prefix=f"HoSo_UV{user['id']}")
            if err:
                return redirect(start_response, "/candidate?tab=profile", err, "error")
            repo.update_candidate_profile(user["id"], fields, new_cv_file=saved_cv)
            return redirect(start_response, "/candidate?tab=profile", "Đã cập nhật hồ sơ năng lực thành công!", "success")

    # -----------------------------------------------------------------
    # 4. PHÂN QUYỀN NHÀ TUYỂN DỤNG (EMPLOYER)
    # -----------------------------------------------------------------
    if path.startswith("/employer"):
        if not user or user["role"] != "employer":
            return redirect(start_response, "/login?next=/employer", "Khu vực dành riêng cho tài khoản Nhà tuyển dụng.", "error")

        company = repo.get_company_by_user(user["id"])

        if path == "/employer" and method == "GET":
            tab = query.get("tab", "jobs")
            stats = repo.get_employer_stats(company["id"])
            analytics = repo.get_chart_analytics(company_id=company["id"])
            jobs = repo.list_employer_jobs(company["id"])
            apps = repo.list_employer_applications(
                company["id"],
                job_id_filter=query.get("job_id", ""),
                status_filter=query.get("status", ""),
            )
            return html_response(
                start_response,
                render_employer_dashboard(user, company, stats, analytics, jobs, apps, tab=tab, filters=query, flash=flash),
                extra_headers=clear_flash_headers,
            )

        if path == "/employer/applications/export" and method == "GET":
            csv_data = repo.export_applications_csv(company_id=company["id"])
            return csv_response(start_response, csv_data, f"DanhSach_UngVien_{company['logo_text']}.csv")

        if path == "/employer/company" and method == "POST":
            fields, _ = parse_post_data(environ)
            repo.update_company_profile(user["id"], fields)
            return redirect(start_response, "/employer?tab=company", "Đã cập nhật thông tin doanh nghiệp!", "success")

        if path == "/employer/jobs/new":
            categories = repo.list_categories()
            if method == "GET":
                return html_response(
                    start_response,
                    render_job_form_page(user, company, categories, job=None, flash=flash),
                    extra_headers=clear_flash_headers,
                )
            fields, _ = parse_post_data(environ)
            new_id = repo.create_or_update_job(company["id"], fields)
            return redirect(start_response, f"/jobs/{new_id}", "Đã đăng tin tuyển dụng mới thành công!", "success")

        m_edit = re.fullmatch(r"/employer/jobs/(\d+)/edit", path)
        if m_edit:
            jid = int(m_edit.group(1))
            job = repo.get_job_detail(jid)
            if not job or job["company_id"] != company["id"]:
                return redirect(start_response, "/employer", "Không tìm thấy tin tuyển dụng của doanh nghiệp.", "error")
            categories = repo.list_categories()
            if method == "GET":
                return html_response(
                    start_response,
                    render_job_form_page(user, company, categories, job=job, flash=flash),
                    extra_headers=clear_flash_headers,
                )
            fields, _ = parse_post_data(environ)
            repo.create_or_update_job(company["id"], fields, job_id=jid)
            return redirect(start_response, "/employer?tab=jobs", "Đã cập nhật tin tuyển dụng thành công!", "success")

        m_del = re.fullmatch(r"/employer/jobs/(\d+)/delete", path)
        if m_del and method == "POST":
            repo.delete_employer_job(int(m_del.group(1)), company["id"])
            return redirect(start_response, "/employer?tab=jobs", "Đã xóa tin tuyển dụng.", "info")

        m_rev = re.fullmatch(r"/employer/applications/(\d+)/review", path)
        if m_rev and method == "POST":
            fields, _ = parse_post_data(environ)
            ok = repo.review_application(
                app_id=int(m_rev.group(1)),
                company_id=company["id"],
                new_status=fields.get("status", "reviewing"),
                employer_note=fields.get("employer_note", ""),
            )
            msg = "Đã cập nhật trạng thái duyệt & gửi thông báo cho ứng viên!" if ok else "Không thể cập nhật hồ sơ."
            return redirect(start_response, "/employer?tab=applications", msg, "success" if ok else "error")

    # -----------------------------------------------------------------
    # 5. PHÂN QUYỀN QUẢN TRỊ VIÊN (ADMIN)
    # -----------------------------------------------------------------
    if path.startswith("/admin"):
        if not user or user["role"] != "admin":
            return redirect(start_response, "/login?next=/admin", "Chỉ Quản trị viên hệ thống mới có quyền truy cập khu vực này.", "error")

        if path == "/admin" and method == "GET":
            tab = query.get("tab", "jobs")
            data = repo.get_admin_dashboard_data()
            analytics = repo.get_chart_analytics()
            categories = repo.list_categories()
            return html_response(
                start_response,
                render_admin_dashboard(user, data, analytics, categories, tab=tab, flash=flash),
                extra_headers=clear_flash_headers,
            )

        if path == "/admin/applications/export" and method == "GET":
            csv_data = repo.export_applications_csv()
            return csv_response(start_response, csv_data, "BaoCao_HoSo_UngTuyen_DTHU_IT.csv")

        m_u = re.fullmatch(r"/admin/users/(\d+)", path)
        if m_u and method == "POST":
            fields, _ = parse_post_data(environ)
            repo.admin_update_user(int(m_u.group(1)), fields.get("action", ""), user["id"])
            return redirect(start_response, "/admin?tab=users", "Đã cập nhật quyền / trạng thái tài khoản!", "success")

        m_j = re.fullmatch(r"/admin/jobs/(\d+)", path)
        if m_j and method == "POST":
            fields, _ = parse_post_data(environ)
            repo.admin_update_job_status(int(m_j.group(1)), fields.get("status", "approved"))
            return redirect(start_response, "/admin?tab=jobs", "Đã cập nhật trạng thái tin tuyển dụng!", "success")

        m_c = re.fullmatch(r"/admin/companies/(\d+)/verify", path)
        if m_c and method == "POST":
            repo.admin_toggle_company_verify(int(m_c.group(1)))
            return redirect(start_response, "/admin?tab=companies", "Đã cập nhật trạng thái xác thực doanh nghiệp!", "success")

        if path == "/admin/categories" and method == "POST":
            fields, _ = parse_post_data(environ)
            repo.admin_add_category(fields.get("name", ""), fields.get("icon", "💻"))
            return redirect(start_response, "/admin?tab=categories", "Đã thêm chuyên ngành CNTT mới!", "success")

    return html_response(
        start_response,
        render_layout(
            "404 - Không tìm thấy trang",
            '<div class="container" style="padding:60px 20px;text-align:center"><h1>404</h1><p style="margin:12px 0 20px">Trang bạn yêu cầu không tồn tại.</p><a href="/" class="btn btn-primary">Về Trang chủ</a></div>',
            user=user,
        ),
        status="404 Not Found",
    )


def main():
    init_db()
    url = f"http://{HOST}:{PORT}"
    print("=" * 68)
    print(f"  {CENTER_NAME}")
    print(f"  Máy chủ Web đang chạy tại: {url}")
    print("  Tài khoản mẫu (Mật khẩu chung: 123456):")
    print("    - Ứng viên / Sinh viên : sinhvien@dthu.edu.vn")
    print("    - Nhà tuyển dụng       : tuyendung@viettel.com.vn")
    print("    - Quản trị viên        : admin@dthu.edu.vn")
    print("  Nhấn Ctrl + C để dừng máy chủ.")
    print("=" * 68)

    if "--no-browser" not in sys.argv:
        try:
            webbrowser.open(url)
        except Exception:
            pass

    with make_server(HOST, PORT, application) as httpd:
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nĐã dừng máy chủ Web.")


if __name__ == "__main__":
    main()
