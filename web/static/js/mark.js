/* Mark Attendance page: live absentee chip preview via /api/attendance/preview,
   overwrite confirmation modal, and commit via /api/attendance. */

import { toast, showLoading, fetchJson, CustomDropdown, ConfirmModal,
       escapeHtml } from "./app.js";

const dateInput = document.getElementById("markDate");
const subjectDropdownEl = document.getElementById("subjectDropdown");
const sectionDropdownEl = document.getElementById("sectionDropdown");
const absenteeInput = document.getElementById("absenteeRolls");
const form = document.getElementById("markForm");
const conflictBanner = document.getElementById("conflictBanner");
const conflictDetail = document.getElementById("conflictDetail");
const confirmOverwrite = document.getElementById("confirmOverwrite");
const previewWrap = document.getElementById("previewWrap");
const previewTitle = document.getElementById("previewTitle");
const previewMeta = document.getElementById("previewMeta");
const previewCounts = document.getElementById("previewCounts");
const previewChips = document.getElementById("previewChips");
const markResult = document.getElementById("markResult");
const clearBtn = document.getElementById("clearPreview");

let pendingOverwrite = null; // {date, subject, section, absentees}
let previewTimer = null;

// Default date: today
const today = new Date().toISOString().slice(0, 10);
dateInput.value = today;

const subjectDropdown = new CustomDropdown({
  element: subjectDropdownEl,
  valueField: 'input[name="subject"]',
  displayField: "#subjectDisplay",
  listField: "#subjectList",
  onChange: () => schedulePreview(),
});

const sectionDropdown = new CustomDropdown({
  element: sectionDropdownEl,
  valueField: 'input[name="section"]',
  displayField: "#sectionDisplay",
  listField: "#sectionList",
  onChange: () => schedulePreview(),
});

function parseRolls(raw) {
  return String(raw || "").replace(/,/g, " ").split(/\s+/).map(s => s.trim()).filter(Boolean);
}

function schedulePreview() {
  if (previewTimer) clearTimeout(previewTimer);
  previewTimer = setTimeout(runPreview, 350);
}

function validateBasics() {
  const date = dateInput.value.trim();
  const subject = subjectDropdown.getValue();
  const section = sectionDropdown.getValue();
  if (!date || !subject || !section) return null;
  return { date, subject, section };
}

async function runPreview() {
  const basics = validateBasics();
  if (!basics) {
    previewWrap.hidden = true;
    conflictBanner.hidden = true;
    return;
  }
  const absentees = parseRolls(absenteeInput.value);
  showLoading(previewChips, "Previewing&hellip;");
  previewWrap.hidden = false;
  try {
    const data = await fetchJson("/api/attendance/preview", {
      method: "POST",
      body: JSON.stringify({ ...basics, absentee_rolls: absentees }),
    });
    renderPreview(data, basics);
    conflictBanner.hidden = !data.conflict;
    if (data.conflict) {
      conflictDetail.textContent = `${data.existing_count} student row(s) already recorded.`;
      pendingOverwrite = { ...basics, absentees };
    } else {
      pendingOverwrite = null;
    }
    markResult.hidden = true;
  } catch (err) {
    previewChips.innerHTML = `<div class="chip unknown-chip">Error: ${escapeHtml(err.message)}</div>`;
  }
}

function renderPreview(data, basics) {
  previewMeta.textContent = `${basics.date} &middot; ${basics.subject} &middot; Section ${basics.section}`;
  previewCounts.innerHTML = `<span class="badge present-chip">${data.present_count} Present</span> <span class="badge absent-chip">${data.absent_count} Absent</span>`;
  previewChips.innerHTML = "";
  for (const row of data.preview) {
    const chip = document.createElement("div");
    chip.className = `chip ${row.status === "P" ? "present-chip" : "absent-chip"}`;
    chip.innerHTML = `<code>${escapeHtml(row.roll_no)}</code> <span>${escapeHtml(row.status === "P" ? "Present" : "Absent")}</span>`;
    previewChips.appendChild(chip);
  }
  if (data.invalid_rolls.length) {
    for (const roll of data.invalid_rolls) {
      const chip = document.createElement("div");
      chip.className = "chip unknown-chip";
      chip.innerHTML = `<code>${escapeHtml(roll)}</code> <span>unknown roll</span>`;
      previewChips.appendChild(chip);
    }
  }
  if (data.wrong_section_rolls.length) {
    for (const roll of data.wrong_section_rolls) {
      const chip = document.createElement("div");
      chip.className = "chip unknown-chip";
      chip.innerHTML = `<code>${escapeHtml(roll)}</code> <span>wrong section</span>`;
      previewChips.appendChild(chip);
    }
  }
}

absenteeInput.addEventListener("input", schedulePreview);
dateInput.addEventListener("change", schedulePreview);
clearBtn.addEventListener("click", () => {
  absenteeInput.value = "";
  previewWrap.hidden = true;
  conflictBanner.hidden = true;
  pendingOverwrite = null;
  markResult.hidden = true;
});

confirmOverwrite.addEventListener("click", () => {
  if (!pendingOverwrite) return;
  conflictBanner.hidden = true;
  commitAttendance(pendingOverwrite.date, pendingOverwrite.subject, pendingOverwrite.section, pendingOverwrite.absentees, true);
});

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  const basics = validateBasics();
  if (!basics) { toast("Fill in date, subject and section first.", "warning"); return; }
  const absentees = parseRolls(absenteeInput.value);
  if (pendingOverwrite) {
    commitAttendance(basics.date, basics.subject, basics.section, absentees, true);
    return;
  }
  commitAttendance(basics.date, basics.subject, basics.section, absentees, false);
});

async function commitAttendance(date, subject, section, absentees, overwrite) {
  const submit = document.getElementById("markSubmit");
  submit.disabled = true;
  try {
    const data = await fetchJson("/api/attendance", {
      method: "POST",
      body: JSON.stringify({ date, subject, section, absentee_rolls: absentees, overwrite }),
    });
    previewWrap.hidden = true;
    conflictBanner.hidden = true;
    pendingOverwrite = null;
    absenteeInput.value = "";
    markResult.hidden = false;
    markResult.className = "result";
    markResult.innerHTML = `<strong>Saved.</strong> Present ${data.present} &middot; Absent ${data.absent} &middot; New rows ${data.marked}${data.overwritten ? ` &middot; replaced ${data.overwritten}` : ""}`;
    toast("Attendance saved successfully.", "success");
    const pill = document.getElementById("shortage-pill");
    if (pill) pill.textContent = "Refreshing shortage count&hellip;";
  } catch (err) {
    if (err.status === 409) {
      conflictBanner.hidden = false;
      conflictDetail.textContent = err.body?.existing_rows ? `${err.body.existing_rows} student row(s) already recorded.` : "Session already exists.";
      pendingOverwrite = { date, subject, section, absentees };
      return;
    }
    toast(err.message || "Failed to save attendance.", "error");
  } finally {
    submit.disabled = false;
  }
}
