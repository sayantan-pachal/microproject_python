/* Students page: live search/filter + per-student breakdown drawer. */

import { toast, fetchJson, showLoading, escapeHtml } from "./app.js";

const searchInput = document.getElementById("studentSearch");
const tbody = document.getElementById("studentsTableBody");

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
    const pctText = overall.percentage == null ? "N/A" : `${overall.percentage.toFixed(2)}%`;
    const neededText = overall.total === 0 ? "&mdash;" : (overall.classes_needed ?? "&mdash;");
    const row = document.createElement("tr");
    row.innerHTML = `
      <td><code>${escapeHtml(s.roll_no)}</code></td>
      <td>${escapeHtml(s.name)}</td>
      <td>${escapeHtml(s.section)}</td>
      <td class="${percentColor(overall.percentage)}">${pctText}</td>
      <td class="mono">${neededText}</td>
      <td class="num"><button class="btn btn-sm btn-outline" type="button" data-roll="${escapeHtml(s.roll_no)}" title="View breakdown">View</button></td>
    `;
    tbody.appendChild(row);
  }
}

searchInput.addEventListener("input", (e) => {
  const q = e.target.value.toLowerCase();
  render(students.filter((s) =>
    s.roll_no.toLowerCase().includes(q) ||
    s.name.toLowerCase().includes(q) ||
    s.section.toLowerCase().includes(q)
  ));
});

tbody.addEventListener("click", (e) => {
  const btn = e.target.closest("button[data-roll]");
  if (!btn) return;
  openDrawer(btn.getAttribute("data-roll"));
});

async function openDrawer(roll) {
  const drawer = document.getElementById("studentDrawer");
  const overlay = document.getElementById("drawerOverlay");
  const closeBtn = document.getElementById("drawerClose");
  const body = document.getElementById("drawerBody");
  const nameEl = document.getElementById("drawerName");
  const metaEl = document.getElementById("drawerMeta");

  showLoading(body, "Loading breakdown&hellip;");
  drawer.hidden = false;
  drawer.classList.add("open");

  const cleanup = () => {
    drawer.classList.remove("open");
    drawer.hidden = true;
  };
  closeBtn.onclick = cleanup;
  overlay.onclick = cleanup;

  try {
    const data = await fetchJson(`/api/students/${encodeURIComponent(roll)}`);
    nameEl.textContent = `${data.roll_no} · ${data.name}`;
    metaEl.innerHTML = `Section <strong>${escapeHtml(data.section)}</strong>${data.email ? ` &middot; ${escapeHtml(data.email)}` : ""}`;
    renderDrawerBody(data);
  } catch (err) {
    toast("Failed to load student details: " + (err.message || "unknown error"), "error");
    cleanup();
  }
}

function renderDrawerBody(data) {
  const body = document.getElementById("drawerBody");
  const overall = data.overall;
  const pctLabel = overall.percentage == null ? "N/A" : `${overall.percentage.toFixed(2)}%`;
  const hint = overall.total === 0
    ? "No attendance recorded yet."
    : `${overall.present}/${overall.total} classes &middot; ${overall.classes_needed} more class(es) to reach 75%`;

  let html = `<div class="field" style="margin-bottom:18px;">
    <label class="field-label">Overall Attendance</label>
    <div style="display:flex;align-items:center;gap:10px;">
      <div style="flex:1;height:10px;background:var(--surface-2);border:1px solid var(--border);border-radius:999px;overflow:hidden;">
        <div style="height:100%;width:${overall.percentage == null ? 0 : Math.min(100, overall.percentage)}%;background:${percentColorCss(overall.percentage)};"></div>
      </div>
      <span class="mono" style="min-width:60px;text-align:right;font-variant-numeric:tabular-nums;">${pctLabel}</span>
    </div>
    <p class="field-hint">${hint}</p>
  </div>`;

  const activeSubjects = (data.subjects || []).filter((sub) => sub.total > 0);
  html += `<div class="field"><label class="field-label">Per Subject</label>`;
  if (!activeSubjects.length) {
    html += `<p class="field-hint">No subject attendance yet.</p>`;
  } else {
    html += `<div class="table-wrap" style="margin-top:8px;">
      <table class="data-table">
        <thead><tr><th>Subject</th><th>Present</th><th>Total</th><th>%</th><th>Needed</th></tr></thead>
        <tbody>`;
    for (const sub of activeSubjects) {
      html += `<tr>
        <td><code>${escapeHtml(sub.code)}</code></td>
        <td class="mono">${sub.present}</td>
        <td class="mono">${sub.total}</td>
        <td class="${percentColor(sub.percentage)}">${sub.percentage.toFixed(2)}%</td>
        <td class="mono">${sub.classes_needed}</td>
      </tr>`;
    }
    html += `</tbody></table></div>`;
  }
  html += `</div>`;
  body.innerHTML = html;
}

function percentColorCss(pct) {
  if (pct == null) return "#64748b";
  if (pct < 70) return "var(--bad)";
  if (pct < 75) return "var(--warn)";
  return "var(--ok)";
}

loadStudents();
