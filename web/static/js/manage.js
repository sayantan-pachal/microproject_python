/* Manage page: student & subject CRUD via fetch API, inline create/edit
   modals, delete confirmation showing linked attendance rows. */

import { toast, fetchJson, showLoading, ConfirmModal } from "./app.js";

const confirmModal = new ConfirmModal({
  element: document.getElementById("deleteModal"),
  backdrop: document.getElementById("deleteModalBackdrop"),
});

let deleteTarget = null; // {kind, id, name}

async function loadStudents() {
  const body = document.getElementById("manageStudentsBody");
  const hint = document.getElementById("manageStudentsHint");
  showLoading(body, "Loading students&hellip;");
  try {
    const students = await fetchJson("/api/students");
    hint.hidden = students.length > 0;
    body.innerHTML = "";
    for (const s of students) {
      body.appendChild(studentRow(s));
    }
  } catch (err) {
    toast("Failed to load students: " + (err.message || "unknown error"), "error");
  }
}

function studentRow(s) {
  const tr = document.createElement("tr");
  tr.innerHTML = `
    <td><code>${escapeHtml(s.roll_no)}</code></td>
    <td>${escapeHtml(s.name)}</td>
    <td>${escapeHtml(s.section)}</td>
    <td>${escapeHtml(s.email || "&mdash;")}</td>
    <td class="num">
      <button class="btn btn-sm" type="button" data-action="edit" data-roll="${escapeHtml(s.roll_no)}" title="Edit">Edit</button>
      <button class="btn btn-sm" type="button" data-action="delete" data-roll="${escapeHtml(s.roll_no)}" data-name="${escapeHtml(s.name)}" title="Delete">Delete</button>
    </td>`;
  return tr;
}

async function loadSubjects() {
  const body = document.getElementById("manageSubjectsBody");
  const hint = document.getElementById("manageSubjectsHint");
  showLoading(body, "Loading subjects&hellip;");
  try {
    const subjects = await fetchJson("/api/subjects");
    hint.hidden = subjects.length > 0;
    body.innerHTML = "";
    for (const s of subjects) {
      body.appendChild(subjectRow(s));
    }
  } catch (err) {
    toast("Failed to load subjects: " + (err.message || "unknown error"), "error");
  }
}

function subjectRow(s) {
  const tr = document.createElement("tr");
  tr.innerHTML = `
    <td><code>${escapeHtml(s.code)}</code></td>
    <td>${escapeHtml(s.name)}</td>
    <td>${escapeHtml(s.faculty || "&mdash;")}</td>
    <td class="num">
      <button class="btn btn-sm" type="button" data-action="edit" data-code="${escapeHtml(s.code)}" title="Edit">Edit</button>
      <button class="btn btn-sm" type="button" data-action="delete" data-code="${escapeHtml(s.code)}" data-name="${escapeHtml(s.name)}" title="Delete">Delete</button>
    </td>`;
  return tr;
}

function escapeHtml(text) {
  const d = document.createElement("div"); d.textContent = text == null ? "" : String(text); return d.innerHTML;
}

/* ---------- tabs ---------- */
const tabStudents = document.getElementById("tabStudents");
const tabSubjects = document.getElementById("tabSubjects");
const panelStudents = document.getElementById("panelStudents");
const panelSubjects = document.getElementById("panelSubjects");

tabStudents.addEventListener("click", () => {
  tabStudents.classList.add("active"); tabSubjects.classList.remove("active");
  panelStudents.classList.remove("hidden"); panelSubjects.classList.add("hidden");
  loadStudents();
});
tabSubjects.addEventListener("click", () => {
  tabSubjects.classList.add("active"); tabStudents.classList.remove("active");
  panelSubjects.classList.remove("hidden"); panelStudents.classList.add("hidden");
  loadSubjects();
});

/* ---------- search ---------- */
document.getElementById("manageStudentSearch").addEventListener("input", (e) => {
  const q = e.target.value.toLowerCase();
  const rows = document.getElementById("manageStudentsBody").querySelectorAll("tr");
  let visible = 0;
  for (const tr of rows) {
    const match = tr.textContent.toLowerCase().includes(q);
    tr.hidden = !match;
    if (match) visible++;
  }
  document.getElementById("manageStudentsHint").hidden = visible > 0;
});
document.getElementById("manageSubjectSearch").addEventListener("input", (e) => {
  const q = e.target.value.toLowerCase();
  const rows = document.getElementById("manageSubjectsBody").querySelectorAll("tr");
  let visible = 0;
  for (const tr of rows) {
    const match = tr.textContent.toLowerCase().includes(q);
    tr.hidden = !match;
    if (match) visible++;
  }
  document.getElementById("manageSubjectsHint").hidden = visible > 0;
});

/* ---------- student CRUD ---------- */
document.getElementById("btnAddStudent").addEventListener("click", () => openStudentModal());
document.getElementById("studentCancel").addEventListener("click", () => closeStudentModal());
document.getElementById("studentModalClose").addEventListener("click", () => closeStudentModal());
document.getElementById("studentModalBackdrop").addEventListener("click", () => closeStudentModal());

function openStudentModal(s = null) {
  const modal = document.getElementById("studentModal");
  const form = document.getElementById("studentForm");
  form.reset();
  document.getElementById("studentFormId").value = "";
  document.getElementById("studentModalTitle").textContent = s ? "Edit Student" : "Add Student";
  document.getElementById("studentFormError").hidden = true;
  if (s) {
    document.getElementById("studentFormId").value = s.roll_no;
    document.getElementById("stuRoll").value = s.roll_no;
    document.getElementById("stuRoll").readOnly = true;
    document.getElementById("stuName").value = s.name;
    document.getElementById("stuSection").value = s.section;
    document.getElementById("stuEmail").value = s.email || "";
  } else {
    document.getElementById("stuRoll").readOnly = false;
  }
  modal.hidden = false;
  modal.classList.add("open");
  document.getElementById("studentModalBackdrop").classList.add("open");
}

function closeStudentModal() {
  const modal = document.getElementById("studentModal");
  modal.hidden = true;
  modal.classList.remove("open");
  document.getElementById("studentModalBackdrop").classList.remove("open");
}

document.getElementById("studentForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const id = document.getElementById("studentFormId").value;
  const roll = document.getElementById("stuRoll").value.trim().toUpperCase();
  const name = document.getElementById("stuName").value.trim();
  const section = document.getElementById("stuSection").value.trim().toUpperCase();
  const email = document.getElementById("stuEmail").value.trim() || null;
  const errorEl = document.getElementById("studentFormError");
  errorEl.hidden = true;

  if (!roll || !name || !section) {
    errorEl.textContent = "Roll number, name and section are required."; errorEl.hidden = false; return;
  }

  try {
    if (id) {
      await fetchJson(`/api/students/${id}`, { method: "PUT", body: JSON.stringify({ roll_no: roll, name, section, email }) });
    } else {
      await fetchJson("/api/students", { method: "POST", body: JSON.stringify({ roll_no: roll, name, section, email }) });
    }
    closeStudentModal();
    toast(id ? "Student updated." : "Student added.", "success");
    loadStudents();
  } catch (err) {
    errorEl.textContent = err.message || "Failed to save student."; errorEl.hidden = false;
  }
});

/* ---------- subject CRUD ---------- */
document.getElementById("btnAddSubject").addEventListener("click", () => openSubjectModal());
document.getElementById("subjectCancel").addEventListener("click", () => closeSubjectModal());
document.getElementById("subjectModalClose").addEventListener("click", () => closeSubjectModal());
document.getElementById("subjectModalBackdrop").addEventListener("click", () => closeSubjectModal());

function openSubjectModal(s = null) {
  const modal = document.getElementById("subjectModal");
  const form = document.getElementById("subjectForm");
  form.reset();
  document.getElementById("subjectFormId").value = "";
  document.getElementById("subjectModalTitle").textContent = s ? "Edit Subject" : "Add Subject";
  document.getElementById("subjectFormError").hidden = true;
  if (s) {
    document.getElementById("subjectFormId").value = s.code;
    document.getElementById("subCode").value = s.code;
    document.getElementById("subCode").readOnly = true;
    document.getElementById("subName").value = s.name;
    document.getElementById("subFaculty").value = s.faculty || "";
  } else {
    document.getElementById("subCode").readOnly = false;
  }
  modal.hidden = false;
  modal.classList.add("open");
  document.getElementById("subjectModalBackdrop").classList.add("open");
}

function closeSubjectModal() {
  const modal = document.getElementById("subjectModal");
  modal.hidden = true;
  modal.classList.remove("open");
  document.getElementById("subjectModalBackdrop").classList.remove("open");
}

document.getElementById("subjectForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const id = document.getElementById("subjectFormId").value;
  const code = document.getElementById("subCode").value.trim().toUpperCase();
  const name = document.getElementById("subName").value.trim();
  const faculty = document.getElementById("subFaculty").value.trim() || null;
  const errorEl = document.getElementById("subjectFormError");
  errorEl.hidden = true;
  if (!code || !name) { errorEl.textContent = "Code and name are required."; errorEl.hidden = false; return; }
  try {
    if (id) {
      await fetchJson(`/api/subjects/${id}`, { method: "PUT", body: JSON.stringify({ code, name, faculty }) });
    } else {
      await fetchJson("/api/subjects", { method: "POST", body: JSON.stringify({ code, name, faculty }) });
    }
    closeSubjectModal();
    toast(id ? "Subject updated." : "Subject added.", "success");
    loadSubjects();
  } catch (err) {
    errorEl.textContent = err.message || "Failed to save subject."; errorEl.hidden = false;
  }
});

/* ---------- delete handling ---------- */
document.getElementById("manageStudentsBody").addEventListener("click", onTableClick);
document.getElementById("manageSubjectsBody").addEventListener("click", onTableClick);

async function onTableClick(e) {
  const btn = e.target.closest("button[data-action]");
  if (!btn) return;
  const action = btn.getAttribute("data-action");
  const roll = btn.getAttribute("data-roll");
  const code = btn.getAttribute("data-code");
  const name = btn.getAttribute("data-name");

  if (action === "edit") {
    if (roll) {
      const s = await fetchJson(`/api/students/${roll}`);
      openStudentModal({
        roll_no: s.roll_no, name: s.name, section: s.section, email: s.email,
      });
    } else if (code) {
      const s = await fetchJson(`/api/subjects/${code}`);
      openSubjectModal({ code: s.code, name: s.name, faculty: s.faculty || "" });
    }
    return;
  }

  if (action === "delete") {
    const kind = roll ? "student" : "subject";
    const id = roll || code;
    deleteTarget = { kind, id, name };
    const confirmed = await confirmModal.show({
      title: `Delete ${kind}?`,
      message: `Are you sure you want to delete ${escapeHtml(name || id)} (${escapeHtml(id)})?`,
      confirmLabel: "Delete",
    });
    if (!confirmed) return;
    try {
      if (kind === "student") {
        const res = await fetchJson(`/api/students/${id}`, { method: "DELETE" });
        if (res.linked_rows) {
          await confirmDeleteCascade(kind, id, res.linked_rows);
        } else {
          toast("Student deleted.", "success");
          loadStudents();
        }
      } else {
        const res = await fetchJson(`/api/subjects/${id}`, { method: "DELETE" });
        if (res.linked_rows) {
          await confirmDeleteCascade(kind, id, res.linked_rows);
        } else {
          toast("Subject deleted.", "success");
          loadSubjects();
        }
      }
    } catch (err) {
      if (err.status === 409 && err.body && err.body.linked_rows) {
        await confirmDeleteCascade(kind, id, err.body.linked_rows);
      } else {
        toast(err.message || "Delete failed.", "error");
      }
    }
  }
}

async function confirmDeleteCascade(kind, id, linkedRows) {
  const confirmed = await confirmModal.show({
    title: `Delete ${kind} and linked records?`,
    message: `${escapeHtml(deleteTarget?.name || id)} has ${linkedRows} linked attendance record(s) that will be removed too.`,
    confirmLabel: "Delete & Cascade",
  });
  if (!confirmed) return;
  try {
    if (kind === "student") {
      await fetchJson(`/api/students/${id}?cascade=true`, { method: "DELETE" });
      toast("Student and linked records deleted.", "success");
      loadStudents();
    } else {
      await fetchJson(`/api/subjects/${id}?cascade=true`, { method: "DELETE" });
      toast("Subject and linked records deleted.", "success");
      loadSubjects();
    }
  } catch (err) {
    toast(err.message || "Cascade delete failed.", "error");
  }
}

loadStudents();
