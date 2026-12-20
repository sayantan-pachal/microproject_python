/* Analytics page: chart cache-busting refresh, export buttons, and a
   filterable/sortable shortage table. */

import { fetchJson } from "./app.js";

const images = {
  students: document.getElementById("imgStudents"),
  daily: document.getElementById("imgDaily"),
  subjects: document.getElementById("imgSubjects"),
};
const refreshBtn = document.getElementById("refreshCharts");
const searchInput = document.getElementById("shortageSearch");
const sortSelect = document.getElementById("shortageSort");
const tbody = document.getElementById("shortageTableBody");
const hint = document.getElementById("shortageHint");

let shortage = [];

function refreshCharts() {
  const t = Date.now();
  for (const [name, img] of Object.entries(images)) {
    img.src = `/charts/${name}.png?t=${t}`;
  }
}

async function loadShortage() {
  try {
    shortage = await fetchJson("/api/shortage");
    renderShortage();
  } catch (err) {
    // Table stays empty on failure; charts still render.
  }
}

function renderShortage() {
  const q = searchInput.value.toLowerCase();
  const sort = sortSelect.value;
  const filtered = shortage.filter(s =>
    s.roll_no.toLowerCase().includes(q) ||
    s.name.toLowerCase().includes(q) ||
    s.section.toLowerCase().includes(q)
  );
  filtered.sort((a, b) => {
    if (sort === "roll") return a.roll_no.localeCompare(b.roll_no);
    const pa = a.percentage == null ? 100 : a.percentage;
    const pb = b.percentage == null ? 100 : b.percentage;
    return pa - pb;
  });

  tbody.innerHTML = "";
  hint.hidden = filtered.length > 0;
  if (!filtered.length) return;
  for (const s of filtered) {
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td><code>${escapeHtml(s.roll_no)}</code></td>
      <td>${escapeHtml(s.name)}</td>
      <td>${escapeHtml(s.section)}</td>
      <td class="${s.percentage == null ? "muted" : s.percentage < 70 ? "bad" : s.percentage < 75 ? "warn" : "ok"}">
        ${s.percentage == null ? "N/A" : s.percentage.toFixed(2)}%
      </td>
      <td>${s.classes_needed ?? "&mdash;"}</td>
    `;
    tbody.appendChild(tr);
  }
}

function escapeHtml(text) {
  const d = document.createElement("div"); d.textContent = text == null ? "" : String(text); return d.innerHTML;
}

refreshBtn.addEventListener("click", refreshCharts);
searchInput.addEventListener("input", renderShortage);
sortSelect.addEventListener("change", renderShortage);

refreshCharts();
loadShortage();
