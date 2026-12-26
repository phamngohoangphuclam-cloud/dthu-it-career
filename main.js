document.addEventListener("DOMContentLoaded", () => {
  // 1. Tự động đóng thông báo flash sau 6 giây
  const flash = document.querySelector(".flash");
  if (flash) {
    setTimeout(() => {
      flash.style.transition = "opacity 0.4s ease";
      flash.style.opacity = "0";
      setTimeout(() => flash.remove(), 400);
    }, 6000);
  }

  // 2. Chuyển đổi trường đăng ký Ứng viên / Nhà tuyển dụng
  const roleRadios = document.querySelectorAll('input[name="role"]');
  const employerFields = document.getElementById("employer-extra-fields");
  const candidateFields = document.getElementById("candidate-extra-fields");
  function syncRoleFields() {
    const checked = document.querySelector('input[name="role"]:checked');
    if (!checked || !employerFields || !candidateFields) return;
    employerFields.style.display = checked.value === "employer" ? "block" : "none";
    candidateFields.style.display = checked.value === "employer" ? "none" : "block";
  }
  roleRadios.forEach((r) => r.addEventListener("change", syncRoleFields));
  syncRoleFields();

  // 3. Chuông thông báo (Đưa panel ra body để không bị navbar kẹp tọa độ + tự căn trong màn hình)
  const notifBtn = document.getElementById("notif-toggle-btn");
  const notifPanel = document.getElementById("notif-panel");
  if (notifBtn && notifPanel) {
    document.body.appendChild(notifPanel);

    function positionNotifPanel() {
      const rect = notifBtn.getBoundingClientRect();
      const panelW = Math.min(360, window.innerWidth - 32);
      const top = Math.min(rect.bottom + 8, window.innerHeight - 180);
      // Nếu chuông nằm gần mép trái thì mở thẳng sang phải từ mép trái nút chuông
      let left = rect.left;
      if (left + panelW > window.innerWidth - 16) {
        left = rect.right - panelW;
      }
      left = Math.max(16, Math.min(left, window.innerWidth - panelW - 16));
      notifPanel.style.position = "fixed";
      notifPanel.style.right = "auto";
      notifPanel.style.top = `${Math.round(top)}px`;
      notifPanel.style.left = `${Math.round(left)}px`;
      notifPanel.style.width = `${Math.round(panelW)}px`;
    }

    notifBtn.addEventListener("click", (ev) => {
      ev.stopPropagation();
      const willOpen = !notifPanel.classList.contains("open");
      if (willOpen) positionNotifPanel();
      notifPanel.classList.toggle("open", willOpen);
      if (willOpen) {
        const badge = document.getElementById("notif-unread-badge");
        if (badge) {
          fetch("/api/notifications/read", { method: "POST" })
            .then(() => badge.remove())
            .catch(() => {});
        }
      }
    });
    window.addEventListener("resize", () => {
      if (notifPanel.classList.contains("open")) positionNotifPanel();
    });
    window.addEventListener("scroll", () => {
      if (notifPanel.classList.contains("open")) positionNotifPanel();
    }, { passive: true });
    document.addEventListener("click", (ev) => {
      if (!notifPanel.contains(ev.target) && ev.target !== notifBtn) {
        notifPanel.classList.remove("open");
      }
    });
  }

  // 4. Lọc tức thì lưới việc làm 3 cột trên Trang chủ (Tab + Chip địa điểm)
  const homeGrid = document.getElementById("home-smart-jobs");
  if (homeGrid) {
    let activeType = "all";
    let activeCity = "all";
    const cards = Array.from(homeGrid.querySelectorAll(".job-card-tc"));
    const emptyMsg = document.getElementById("home-filter-empty");

    function applyHomeFilter() {
      let visible = 0;
      cards.forEach((card) => {
        const jType = card.dataset.jobType || "";
        const jCity = card.dataset.city || "";
        const sMax = parseFloat(card.dataset.salaryMax || "0");
        const okType =
          activeType === "all" ||
          (activeType === "high_salary" ? sMax >= 12 : jType === activeType);
        const okCity = activeCity === "all" || jCity === activeCity;
        const show = okType && okCity;
        card.style.display = show ? "flex" : "none";
        if (show) visible++;
      });
      if (emptyMsg) emptyMsg.style.display = visible === 0 ? "block" : "none";
    }

    document.querySelectorAll(".seg-tab").forEach((btn) => {
      btn.addEventListener("click", () => {
        document.querySelectorAll(".seg-tab").forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        activeType = btn.dataset.filterType || "all";
        applyHomeFilter();
      });
    });

    document.querySelectorAll(".city-chip").forEach((btn) => {
      btn.addEventListener("click", () => {
        document.querySelectorAll(".city-chip").forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        activeCity = btn.dataset.filterCity || "all";
        applyHomeFilter();
      });
    });
  }

  // 5. Khởi tạo Chatbot nổi góc phải dưới
  initFloatingChatbot();

  // 6. Live Preview cho Trình tạo CV IT (/cv-builder)
  initCvBuilderPreview();

  // 7. Máy tính lương Gross <-> Net (/tools)
  initSalaryCalculator();
});

function showToast(text) {
  const old = document.querySelector(".toast-box");
  if (old) old.remove();
  const div = document.createElement("div");
  div.className = "toast-box";
  div.textContent = text;
  document.body.appendChild(div);
  setTimeout(() => div.remove(), 2600);
}

function fillDemoLogin(email, password) {
  const emailInput = document.getElementById("login-email");
  const passInput = document.getElementById("login-password");
  const form = document.getElementById("login-form");
  if (emailInput && passInput && form) {
    emailInput.removeAttribute("readonly");
    passInput.removeAttribute("readonly");
    emailInput.value = email;
    passInput.value = password;
    form.submit();
  }
}

// Đảm bảo trang Đăng nhập luôn trắng sạch khi mở hoặc bấm nút Back trình duyệt
window.addEventListener("pageshow", () => {
  const emailInput = document.getElementById("login-email");
  const passInput = document.getElementById("login-password");
  if (emailInput && passInput) {
    emailInput.value = "";
    passInput.value = "";
  }
});

async function toggleSaveJob(jobId, btnEl) {
  try {
    const res = await fetch(`/api/jobs/${jobId}/save`, { method: "POST" });
    if (res.status === 401) {
      window.location.href = `/login?next=/jobs/${jobId}`;
      return;
    }
    const data = await res.json();
    if (!data.ok) {
      showToast(data.message || "Chức năng lưu tin dành cho Ứng viên.");
      return;
    }
    btnEl.classList.toggle("saved", data.saved);
    btnEl.textContent = data.saved ? "♥" : "♡";
    btnEl.title = data.saved ? "Bỏ lưu tin" : "Lưu tin tuyển dụng";
    showToast(data.saved ? "💚 Đã lưu tin vào danh sách yêu thích!" : "Đã bỏ lưu tin tuyển dụng.");
  } catch (err) {
    showToast("Không thể lưu tin lúc này.");
  }
}

/* =========================================================
   CHATBOT TƯ VẤN VIỆC LÀM & THỰC TẬP CNTT
   ========================================================= */
function escapeHtml(str) {
  return String(str || "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function formatBotText(str) {
  let safe = escapeHtml(str);
  safe = safe.replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");
  safe = safe.replace(/\*(.+?)\*/g, "<em>$1</em>");
  return safe;
}

function initFloatingChatbot() {
  const fab = document.getElementById("chat-fab");
  const win = document.getElementById("chat-window");
  const closeBtn = document.getElementById("chat-close");
  const form = document.getElementById("chat-form");
  const input = document.getElementById("chat-input");
  const box = document.getElementById("chat-messages");
  const quickBar = document.getElementById("chat-quick-bar");

  if (!fab || !win || !form || !box) return;

  let initialized = false;

  function appendUser(text) {
    const div = document.createElement("div");
    div.className = "chat-bubble user";
    div.textContent = text;
    box.appendChild(div);
    box.scrollTop = box.scrollHeight;
  }

  function appendBot(payload) {
    const div = document.createElement("div");
    div.className = "chat-bubble bot";
    let html = `<div>${formatBotText(payload.reply)}</div>`;

    if (payload.jobs && payload.jobs.length) {
      payload.jobs.forEach((j) => {
        const matchTag = j.match_pct
          ? `<span style="background:#fef3c7;color:#b45309;padding:1px 6px;border-radius:4px;font-weight:700;margin-left:5px;">🎯 Khớp ${j.match_pct}%</span>`
          : "";
        html += `
          <a href="${escapeHtml(j.url)}" class="chat-job-mini">
            <strong style="color:#008f3f;display:block;">${escapeHtml(j.title)}</strong>
            <span style="color:#4b5563;">🏢 ${escapeHtml(j.company)} • 📍 ${escapeHtml(j.city)}</span><br>
            <span style="color:#047857;font-weight:700;">💰 ${escapeHtml(j.salary)}</span>${matchTag}
          </a>`;
      });
    }

    if (payload.links && payload.links.length) {
      html += `<div style="margin-top:8px;display:flex;gap:6px;flex-wrap:wrap;">`;
      payload.links.forEach((lk) => {
        html += `<a href="${escapeHtml(lk.url)}" class="btn btn-sm btn-outline-emerald" style="font-size:12px;padding:4px 10px;">${escapeHtml(lk.label)}</a>`;
      });
      html += `</div>`;
    }

    div.innerHTML = html;
    box.appendChild(div);
    box.scrollTop = box.scrollHeight;

    if (quickBar && payload.quick_replies) {
      quickBar.innerHTML = "";
      payload.quick_replies.forEach((q) => {
        const b = document.createElement("button");
        b.type = "button";
        b.className = "chat-quick-btn";
        b.textContent = q;
        b.addEventListener("click", () => sendChatMessage(q));
        quickBar.appendChild(b);
      });
    }
  }

  async function sendChatMessage(msg, silentUser = false) {
    if (!silentUser && msg) appendUser(msg);
    try {
      const res = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: msg }),
      });
      const data = await res.json();
      appendBot(data);
    } catch (e) {
      appendBot({
        reply: "Xin lỗi, kết nối Chatbot tạm gián đoạn. Bạn thử gửi lại nhé!",
        jobs: [],
        links: [],
        quick_replies: ["Tìm thực tập CNTT ở Đồng Tháp"],
      });
    }
  }

  fab.addEventListener("click", () => {
    const isOpen = win.classList.toggle("open");
    if (isOpen && !initialized) {
      initialized = true;
      sendChatMessage("start", true);
    }
    if (isOpen && input) input.focus();
  });

  if (closeBtn) {
    closeBtn.addEventListener("click", () => win.classList.remove("open"));
  }

  form.addEventListener("submit", (ev) => {
    ev.preventDefault();
    const text = (input.value || "").trim();
    if (!text) return;
    input.value = "";
    sendChatMessage(text);
  });
}

/* =========================================================
   TRÌNH TẠO CV IT TRỰC TUYẾN (LIVE SYNC)
   ========================================================= */
function initCvBuilderPreview() {
  const form = document.getElementById("cv-builder-form");
  if (!form) return;

  const map = [
    ["cv-in-name", "cv-out-name", "TÊN SINH VIÊN CNTT"],
    ["cv-in-major", "cv-out-major", "Công nghệ Thông tin"],
    ["cv-in-uni", "cv-out-uni", "Trường Đại học Đồng Tháp"],
    ["cv-in-email", "cv-out-email", "email@dthu.edu.vn"],
    ["cv-in-phone", "cv-out-phone", "09xx xxx xxx"],
    ["cv-in-address", "cv-out-address", "TP. Cao Lãnh, Đồng Tháp"],
    ["cv-in-github", "cv-out-github", "github.com/student"],
    ["cv-in-gpa", "cv-out-gpa", "3.45"],
    ["cv-in-grad", "cv-out-grad", "2027"],
    ["cv-in-code", "cv-out-code", "0023410123"],
    ["cv-in-bio", "cv-out-bio", "Mục tiêu nghề nghiệp của bạn..."],
    ["cv-in-projects", "cv-out-projects", "Chưa nhập dự án học tập."],
  ];

  function updatePreview() {
    map.forEach(([inId, outId, fallback]) => {
      const inp = document.getElementById(inId);
      const out = document.getElementById(outId);
      if (inp && out) out.textContent = inp.value.trim() || fallback;
    });
    const skIn = document.getElementById("cv-in-skills");
    const skOut = document.getElementById("cv-out-skills");
    if (skIn && skOut) {
      const items = skIn.value
        .split(",")
        .map((s) => s.trim())
        .filter(Boolean);
      skOut.innerHTML = items
        .map(
          (s) =>
            `<span style="display:inline-block;background:#ecfdf5;color:#047857;border:1px solid #a7f3d0;padding:3px 10px;border-radius:99px;font-size:12px;font-weight:600;margin:2px;">${escapeHtml(s)}</span>`
        )
        .join("");
    }
  }

  form.querySelectorAll("input, textarea").forEach((el) => {
    el.addEventListener("input", updatePreview);
  });
  updatePreview();
}

/* =========================================================
   MÁY TÍNH LƯƠNG GROSS <-> NET (CÔNG CỤ SINH VIÊN IT)
   ========================================================= */
function calcNetFromGross(gross, dependents) {
  const bhxh = Math.min(gross, 46800000) * 0.08;
  const bhyt = Math.min(gross, 46800000) * 0.015;
  const bhtn = Math.min(gross, 99200000) * 0.01;
  const totalIns = bhxh + bhyt + bhtn;
  const beforeTax = gross - totalIns;
  const personalDeduct = 11000000;
  const depDeduct = dependents * 4400000;
  const taxable = Math.max(0, beforeTax - personalDeduct - depDeduct);

  // Biểu thuế lũy tiến 7 bậc chuẩn Việt Nam
  const brackets = [
    [5000000, 0.05],
    [5000000, 0.1],
    [8000000, 0.15],
    [14000000, 0.2],
    [20000000, 0.25],
    [28000000, 0.3],
    [Infinity, 0.35],
  ];
  let rem = taxable;
  let pit = 0;
  for (const [cap, rate] of brackets) {
    if (rem <= 0) break;
    const chunk = Math.min(rem, cap);
    pit += chunk * rate;
    rem -= chunk;
  }
  const net = beforeTax - pit;
  return { gross, bhxh, bhyt, bhtn, totalIns, taxable, pit, net };
}

function initSalaryCalculator() {
  const btn = document.getElementById("calc-salary-btn");
  if (!btn) return;
  const fmt = (n) => Math.round(n).toLocaleString("vi-VN") + " VNĐ";

  function runCalc() {
    const mode = document.querySelector('input[name="sal_mode"]:checked')?.value || "gross2net";
    const rawVal = parseFloat((document.getElementById("sal-amount").value || "15000000").replace(/[^\d.]/g, "")) || 0;
    const deps = parseInt(document.getElementById("sal-deps").value || "0", 10) || 0;

    let res;
    if (mode === "gross2net") {
      res = calcNetFromGross(rawVal, deps);
    } else {
      // Tìm kiếm nhị phân Gross từ Net mong muốn
      let lo = rawVal, hi = rawVal * 1.8 + 5000000;
      for (let i = 0; i < 40; i++) {
        const mid = (lo + hi) / 2;
        if (calcNetFromGross(mid, deps).net < rawVal) lo = mid;
        else hi = mid;
      }
      res = calcNetFromGross((lo + hi) / 2, deps);
    }

    document.getElementById("res-gross").textContent = fmt(res.gross);
    document.getElementById("res-net").textContent = fmt(res.net);
    document.getElementById("res-bhxh").textContent = "-" + fmt(res.bhxh);
    document.getElementById("res-bhyt").textContent = "-" + fmt(res.bhyt);
    document.getElementById("res-bhtn").textContent = "-" + fmt(res.bhtn);
    document.getElementById("res-pit").textContent = "-" + fmt(res.pit);
  }

  btn.addEventListener("click", runCalc);
  runCalc();
}
