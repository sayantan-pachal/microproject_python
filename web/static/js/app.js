/* Shared UI toolkit: toast stack, custom confirmation modal, custom
   dropdown component, fetch helpers. No alert/confirm/prompt, no native
   <select> used as a primary control. */

const toastContainer = document.getElementById("toast-container");

/** Show a toast notification. type: 'success' | 'warning' | 'error' */
export function toast(message, type = "success", duration = 4000) {
  const el = document.createElement("div");
  el.className = `toast ${type}`;
  el.setAttribute("role", "alert");
  el.setAttribute("aria-live", "polite");
  el.innerHTML = `<span>${escapeHtml(message)}</span>
    <button class="btn btn-sm" style="padding:2px 8px;font-size:0.75rem;margin-left:8px;background:transparent;border:none;color:inherit;" aria-label="Dismiss">&times;</button>`;
  const dismiss = el.querySelector("button");
  dismiss.addEventListener("click", () => closeToast(el));
  toastContainer.appendChild(el);
  requestAnimationFrame(() => el.classList.remove("fade-out"));
  const timer = setTimeout(() => closeToast(el), duration);
  el._timer = timer;
  return el;
}

function closeToast(el) {
  if (el._timer) clearTimeout(el._timer);
  el.classList.add("fade-out");
  el.addEventListener("transitionend", () => el.remove(), { once: true });
}

/** Minimal inline SVG spinner shown during fetches. */
export function showLoading(target, label = "Loading&hellip;") {
  target.innerHTML = `
    <div class="loading" style="display:flex;flex-direction:column;align-items:center;gap:8px;padding:24px;color:var(--text-muted);">
      <svg class="spinner" viewBox="0 0 24 24" aria-hidden="true">
        <circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" stroke-width="3" stroke-dasharray="56.55" stroke-dashoffset="0" style="animation:spin 1s linear infinite"/>
      </svg>
      <span>${label}</span>
    </div>`;
}

/** Escape text for safe insertion. */
export function escapeHtml(text) {
  const div = document.createElement("div");
  div.textContent = text == null ? "" : String(text);
  return div.innerHTML;
}

/** Fetch JSON with consistent error handling. */
export async function fetchJson(input, init = {}) {
  const headers = { "Content-Type": "application/json", ...(init.headers || {}) };
  const res = await fetch(input, { ...init, headers });
  let body;
  const ct = res.headers.get("content-type") || "";
  if (ct.includes("application/json")) {
    body = await res.json();
  } else {
    const text = await res.text();
    body = text ? { error: text } : null;
  }
  if (!res.ok) {
    const err = (body && body.error) || `Request failed (${res.status})`;
    const e = new Error(err);
    e.status = res.status;
    e.body = body;
    throw e;
  }
  return body;
}

/* ---------------------------------------------------------------- Dropdown
   Reusable custom dropdown: keyboard-navigable (arrows/Enter/Esc),
   click-outside to close, ARIA attributes. Replaces native <select> as the
   primary control. */
export class CustomDropdown {
  constructor({ element, valueField, displayField, listField,
                options = null, onChange, placeholder = "Select\u2026" }) {
    this.element = element;
    this.valueField = valueField;
    this.displayField = displayField;
    this.listField = listField;
    this.placeholder = placeholder;
    this.onChange = onChange;
    this.selected = null;
    this.highlight = -1;

    this.display = element.querySelector(displayField);
    this.list = element.querySelector(listField);
    this.valueInput = element.querySelector(valueField);

    if (Array.isArray(options)) {
      this.options = options;
    } else {
      // Hydrate from server-rendered <li role="option" data-value="..."> items.
      this.options = Array.from(this.list.querySelectorAll("[role=option]")).map((el) => ({
        value: el.dataset.value,
        label: el.textContent.trim(),
      }));
      if (this.display.textContent.trim()) {
        this.placeholder = this.display.textContent.trim();
      }
    }

    this.display.addEventListener("click", (e) => {
      e.stopPropagation();
      this.toggle();
    });
    this.element.addEventListener("keydown", (e) => this.onKeyDown(e));
    this.list.addEventListener("mousedown", (e) => {
      const optEl = e.target.closest("[role=option]");
      if (optEl) {
        e.preventDefault();
        this.selectOption(optEl);
      }
    });
    document.addEventListener("click", (e) => {
      if (!this.element.contains(e.target)) this.close();
    });
    this.render();
  }

  setOptions(options) {
    this.options = options;
    this.render();
    if (this.selected && !options.find(o => o.value === this.selected.value)) {
      this.selected = null;
      this.valueInput.value = "";
      this.display.textContent = this.placeholder;
      this.display.setAttribute("aria-label", this.placeholder);
      if (this.onChange) this.onChange(null);
    }
  }

  setValue(value, trigger = false) {
    const opt = this.options.find(o => o.value == value) || null;
    this.selected = opt;
    if (opt) {
      this.valueInput.value = opt.value;
      this.display.textContent = opt.label;
      this.display.setAttribute("aria-label", opt.label);
    } else {
      this.valueInput.value = "";
      this.display.textContent = this.placeholder;
      this.display.setAttribute("aria-label", this.placeholder);
    }
    if (trigger && this.onChange) this.onChange(opt);
  }

  getValue() { return this.selected ? this.selected.value : null; }

  render() {
    this.list.innerHTML = "";
    for (const opt of this.options) {
      const li = document.createElement("li");
      li.role = "option";
      li.dataset.value = opt.value;
      li.textContent = opt.label;
      if (this.selected && opt.value == this.selected.value) {
        li.className = "selected";
        this.highlight = this.options.indexOf(opt);
      }
      this.list.appendChild(li);
    }
  }

  open() {
    if (this.list.hidden === false) return;
    this.list.hidden = false;
    this.element.setAttribute("aria-expanded", "true");
    this.display.setAttribute("aria-expanded", "true");
    if (this.highlight >= 0) this.highlightOption(this.highlight);
  }

  close() {
    this.list.hidden = true;
    this.element.setAttribute("aria-expanded", "false");
    this.display.setAttribute("aria-expanded", "false");
    this.highlight = -1;
    this.render();
  }

  toggle() { this.list.hidden ? this.open() : this.close(); }

  highlightOption(index) {
    const options = this.list.querySelectorAll("[role=option]");
    options.forEach((o, i) => {
      o.classList.toggle("highlighted", i === index);
      if (i === index) o.scrollIntoView({ block: "nearest" });
    });
    this.highlight = index;
  }

  selectOption(el) {
    const value = el.dataset.value;
    const opt = this.options.find(o => o.value == value);
    this.selected = opt;
    this.valueInput.value = opt ? opt.value : "";
    this.display.textContent = opt ? opt.label : this.placeholder;
    this.display.setAttribute("aria-label", opt ? opt.label : this.placeholder);
    this.close();
    if (this.onChange) this.onChange(opt);
  }

  onKeyDown(e) {
    if (this.list.hidden === false) {
      const options = this.list.querySelectorAll("[role=option]");
      if (e.key === "Escape") { e.preventDefault(); this.close(); return; }
      if (e.key === "Enter") { e.preventDefault(); if (this.highlight >= 0) this.selectOption(options[this.highlight]); return; }
      if (e.key === "ArrowDown") { e.preventDefault(); this.highlightOption((this.highlight + 1) % options.length); return; }
      if (e.key === "ArrowUp") { e.preventDefault(); this.highlightOption((this.highlight - 1 + options.length) % options.length); return; }
    } else {
      if (e.key === "Enter" || e.key === " " || e.key === "ArrowDown") {
        e.preventDefault(); this.open(); return;
      }
    }
  }
}

/* ---------------------------------------------------------------- Modal
   Reusable custom confirmation modal. */
export class ConfirmModal {
  constructor({ element, backdrop }) {
    this.element = element;
    this.backdrop = backdrop;
    this.titleEl = element.querySelector("#deleteModalTitle");
    this.messageEl = element.querySelector("#deleteMessage");
    this.linkedEl = element.querySelector("#deleteLinked");
    this.cancelBtn = element.querySelector("#deleteCancel");
    this.confirmBtn = element.querySelector("#deleteConfirm");
    this.closeBtn = element.querySelector("#deleteModalClose");
    this.resolve = null;

    this.cancelBtn.addEventListener("click", () => this.hide(false));
    this.closeBtn.addEventListener("click", () => this.hide(false));
    this.confirmBtn.addEventListener("click", () => this.hide(true));
    this.backdrop.addEventListener("click", () => this.hide(false));
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && !this.element.hidden) this.hide(false);
    });
  }

  show({ title = "Confirm action", message, linked, confirmLabel = "Delete" } = {}) {
    this.titleEl.textContent = title;
    this.messageEl.textContent = message;
    this.linkedEl.textContent = linked || "";
    this.linkedEl.hidden = !linked;
    this.confirmBtn.textContent = confirmLabel;
    this.element.hidden = false;
    this.backdrop.classList.add("open");
    this.element.classList.add("open");
    return new Promise((resolve) => { this.resolve = resolve; });
  }

  hide(value) {
    this.element.hidden = true;
    this.backdrop.classList.remove("open");
    this.element.classList.remove("open");
    if (this.resolve) { const r = this.resolve; this.resolve = null; r(!!value); }
  }
}

/* ------------------------------------------------------ Shared shell init
   Updates the top-bar shortage badge via /api/summary and wires the
   Export Report popover dropdown on every page. */
export async function refreshShortagePill() {
  const pill = document.getElementById("shortage-pill");
  if (!pill) return;
  try {
    const summary = await fetchJson("/api/summary");
    const count = Number(summary.shortage_count || 0);
    if (count === 0) {
      pill.textContent = "All students ≥ 75%";
      pill.classList.remove("bad");
      pill.classList.add("ok");
    } else {
      pill.textContent = `${count} below 75%`;
      pill.classList.remove("ok");
      pill.classList.add("bad");
    }
  } catch (_err) {
    pill.textContent = "Status unavailable";
    pill.classList.remove("ok", "bad");
  }
}

function initExportDropdown() {
  const wrapper = document.getElementById("exportDropdown");
  const trigger = document.getElementById("exportTrigger");
  const menu = document.getElementById("exportMenu");
  if (!wrapper || !trigger || !menu) return;

  const setOpen = (open) => {
    menu.hidden = !open;
    menu.classList.toggle("open", open);
    trigger.setAttribute("aria-expanded", open ? "true" : "false");
  };

  setOpen(false);

  trigger.addEventListener("click", (e) => {
    e.stopPropagation();
    setOpen(!menu.classList.contains("open"));
  });

  menu.addEventListener("click", () => {
    setOpen(false);
  });

  document.addEventListener("click", (e) => {
    if (!wrapper.contains(e.target)) setOpen(false);
  });

  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") setOpen(false);
  });
}

refreshShortagePill();
initExportDropdown();
