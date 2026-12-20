/* Students page: live search/filter + per-student breakdown drawer. */

import { toast, fetchJson, showLoading } from "./app.js";

const searchInput = document.getElementById("studentSearch");
const tbody = document.getElementById("studentsTableBody");
const tableWrap = document.getElementById("studentsTableWrap");

let students = [];

async function loadStudents() {
  try {
    students = await fetchJson("/api/students");
    render(students);
  } catch (err) {
    toast("Failed to load students: " + (err.message || "unknown error"), "error");
  }
}

function percentColor(pct) {
  if (pct == null) return "muted";
  if (pct < 70) return "bad";
  if (pct < 75) return "warn";
  return "ok";
}

function render(list) {
  tbody.innerHTML = "";
  if (!list.length) {
    tbody.innerHTML = `<tr><td colspan="6" class="empty">No matching students.</td></tr>`;
    return;
  }
  for (const s of list) {
    const overall = s.overall || {};
    const pct = overall.percentage == null ? "N/A" : overall.percentage.toFixed(2);
    const row = document.createElement("tr");
    row.innerHTML = `
      <td><code>${escapeHtml(s.roll_no)}</code></td>
      <td>${escapeHtml(s.name)}</td>
      <td>${escapeHtml(s.section)}</td>
      <td class="${percentColor(overall.percentage)}">${pct}%</td>
      <td>${overall.classes_needed ?? "&mdash;"}</td>
      <td class="num"><button class="btn btn-sm" type="button" data-roll="${escapeHtml(s.roll_no)}" title="View breakdown">View</button></td>
    `;
    tbody.appendChild(row);
  }
}

searchInput.addEventListener("input", (e) => {
  const q = e.target.value.toLowerCase();
  render(students.filter(s =>
    s.roll_no.toLowerCase().includes(q) ||
    s.name.toLowerCase().includes(q) ||
    s.section.toLowerCase().includes(q)
  ));
});

tbody.addEventListener("click", async (e) => {
  const btn = e.target.closest("button[data-roll]");
  if (!btn) return;
  const roll = btn.getAttribute("data-roll");
  openDrawer(roll);
});

async function openDrawer(roll) {
  const drawer = document.getElementById("studentDrawer");
  const overlay = document.getElementById("drawerOverlay");
  const closeBtn = document.getElementById("drawerClose");
  const body = document.getElementById("drawerBody");
  const nameEl = document.getElementById("drawerName");
  const metaEl = document.getElementById("drawerMeta");

  showLoading(body, "Loading breakdown&hellip;");
  drawer.classList.add("open");
  overlay.classList.add("open");

  try {
    const data = await fetchJson(`/api/students/${roll}`);
    const s = {
      roll_no: data.roll_no, name: data.name, section: data.section,
      email: data.email,
    };
    nameEl.textContent = `${s.roll_no} &middot; ${escapeHtml(s.name)}`;
    metaEl.innerHTML = `Section <strong>${escapeHtml(s.section)}</strong>${s.email ? ` &middot; ${escapeHtml(s.email)}` : ""}`;
    renderDrawerBody(data);
  } catch (err) {
    toast("Failed to load student details: " + (err.message || "unknown error"), "error");
  }

  const cleanup = () => {
    drawer.classList.remove("open");
    overlay.classList.remove("open");
  };
  closeBtn.onclick = cleanup;
  overlay.onclick = cleanup;
}

function escapeHtml(text) {
  const d = document.createElement("div"); d.textContent = text == null ? "" : String(text); return d.innerHTML;
}

function renderDrawerBody(data) {
  const body = document.getElementById("drawerBody");
  const overall = data.overall;
  let html = `<div class="field" style="margin-bottom:14px;">
    <label class="field-label">Overall Attendance</label>
    <div style="display:flex;align-items:center;gap:10px;">
      <div style="flex:1;height:10px;background:#1e293b;border:1px solid var(--border);border-radius:6px;overflow:hidden;">
        <div style="height:100%;width:${overall.percentage == null ? 0 : Math.min(100, overall.percentage)}%;background:${percentColorCss(overall.percentage)};"></div>
      </div>
      <span style="min-width:55px;text-align:right;font-variant-numeric:tabular-nums;">
        ${overall.percentage == null ? "N/A" : overall.percentage.toFixed(2)}%
      </span>
    </div>
    <p class="field-hint">${overall.present}/${overall.total} classes &middot; ${overall.classes_needed} more class(es) to reach 75%</p>
  </div>`;

  html += `<div class="field"><label class="field-label">Per Subject</label>`;
  if (!data.subjects.length) {
    html += `<p class="field-hint">No subject attendance yet.</p>`;
  } else {
    html += `<table class="data-table" style="margin-top:8px;">
      <thead><tr><th>Subject</th><th>Present</th><th>Total</th><th>%</th><th>Classes Needed</th></tr></thead>
      <tbody>`;
    for (const sub of data.subjects) {
      if (sub.total === 0) continue;
      html += `<tr>
        <td><code>${escapeHtml(sub.code)}</code></td>
        <td>${sub.present}</td>
        <td>${sub.total}</td>
        <td class="${percentColor(sub.percentage)}">${sub.percentage.toFixed(2)}%</td>
        <td>${sub.classes_needed}</td>
      </tr>`;
    }
    html += `</tbody></table>`;
  }
  html += `</div>`;
  body.innerHTML = html;
}

function percentColorCss(pct) {
  if (pct == null) return "#94a3b8";
  if (pct < 70) return "var(--coral)";
  if (pct < 75) return "var(--amber)";
  return "var(--emerald)";
}

loadStudents();
