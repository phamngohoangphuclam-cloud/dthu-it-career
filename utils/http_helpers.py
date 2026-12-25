import html
import os
import re
import time
import urllib.parse
from email.parser import BytesParser
from email.policy import default as default_email_policy
from http.cookies import SimpleCookie
from config import UPLOAD_DIR

ALLOWED_CV_EXTENSIONS = {".pdf", ".doc", ".docx", ".html", ".txt", ".png", ".jpg", ".jpeg"}


def e(val) -> str:
    """Escape HTML an toàn chống XSS."""
    if val is None:
        return ""
    return html.escape(str(val), quote=True)


def nl2br(val) -> str:
    """Chuyển xuống dòng thành danh sách/đoạn HTML đẹp mắt."""
    if not val:
        return ""
    escaped = e(val)
    return escaped.replace("\r\n", "<br>").replace("\n", "<br>")


def parse_cookies(environ) -> dict:
    raw = environ.get("HTTP_COOKIE", "")
    cookie = SimpleCookie()
    try:
        cookie.load(raw)
    except Exception:
        return {}
    return {k: morsel.value for k, morsel in cookie.items()}


def parse_query(environ) -> dict:
    qs = environ.get("QUERY_STRING", "")
    parsed = urllib.parse.parse_qs(qs, keep_blank_values=True)
    return {k: v[0] if len(v) == 1 else v[-1] for k, v in parsed.items()}


def parse_post_data(environ) -> tuple[dict, dict]:
    """
    Phân tích dữ liệu POST cho cả application/x-www-form-urlencoded và multipart/form-data.
    Tương thích hoàn toàn với Python 3.13 / 3.14+ (không phụ thuộc module cgi cũ).
    Trả về (fields_dict, files_dict).
    """
    try:
        length = int(environ.get("CONTENT_LENGTH") or 0)
    except ValueError:
        length = 0

    if length <= 0:
        return {}, {}

    body = environ["wsgi.input"].read(length)
    content_type = environ.get("CONTENT_TYPE", "")

    if content_type.startswith("multipart/form-data"):
        header_bytes = f"Content-Type: {content_type}\r\nMIME-Version: 1.0\r\n\r\n".encode("utf-8")
        msg = BytesParser(policy=default_email_policy).parsebytes(header_bytes + body)
        fields = {}
        files = {}
        if msg.is_multipart():
            for part in msg.iter_parts():
                cd = part.get("Content-Disposition", "")
                if "form-data" not in cd:
                    continue
                name = part.get_param("name", header="content-disposition")
                filename = part.get_filename()
                payload = part.get_payload(decode=True) or b""
                if not name:
                    continue
                if filename:
                    files[name] = {
                        "filename": filename,
                        "content": payload,
                        "content_type": part.get_content_type(),
                    }
                else:
                    fields[name] = payload.decode("utf-8", errors="replace").strip()
        return fields, files

    # Mặc định: application/x-www-form-urlencoded
    decoded = body.decode("utf-8", errors="replace")
    parsed = urllib.parse.parse_qs(decoded, keep_blank_values=True)
    fields = {k: v[-1].strip() for k, v in parsed.items()}
    return fields, {}


def save_uploaded_cv(file_item: dict, prefix: str = "CV") -> tuple[str | None, str | None]:
    """Lưu file CV tải lên và trả về (saved_filename, error_message)."""
    if not file_item or not file_item.get("filename"):
        return None, None

    orig_name = os.path.basename(file_item["filename"])
    _, ext = os.path.splitext(orig_name)
    ext = ext.lower()

    if ext not in ALLOWED_CV_EXTENSIONS:
        return None, "Định dạng file CV không hợp lệ (Chỉ hỗ trợ PDF, DOC, DOCX, HTML, TXT, PNG, JPG)."

    content = file_item.get("content", b"")
    if len(content) == 0:
        return None, "File CV tải lên đang trống."
    if len(content) > 10 * 1024 * 1024:
        return None, "Dung lượng file CV tối đa là 10MB."

    safe_stem = re.sub(r"[^a-zA-Z0-9_-]+", "_", os.path.splitext(orig_name)[0])[:40].strip("_") or "HoSo"
    saved_name = f"{prefix}_{int(time.time())}_{safe_stem}{ext}"
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    full_path = os.path.join(UPLOAD_DIR, saved_name)
    with open(full_path, "wb") as f:
        f.write(content)
    return saved_name, None


def make_flash_cookie(message: str, category: str = "success") -> str:
    raw = urllib.parse.quote(f"{category}|{message}")
    return f"flash_msg={raw}; Path=/; Max-Age=15; SameSite=Lax"


def read_flash_cookie(cookies: dict) -> tuple[str, str] | None:
    raw = cookies.get("flash_msg")
    if not raw:
        return None
    decoded = urllib.parse.unquote(raw)
    if "|" in decoded:
        cat, msg = decoded.split("|", 1)
        return cat, msg
    return "info", decoded
