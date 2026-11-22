"use strict";

// Web GUI (AI-WebGUI). All data goes through the Backend API (/api, contract API-RuleManagement 0.1.1).

const CATEGORIES = {
  hotel_information: {
    label: "Hotel information",
    fields: [
      { name: "title", label: "Title", type: "text" },
      { name: "text", label: "Text", type: "textarea" },
    ],
  },
  opening_hours: {
    label: "Opening hours",
    fields: [
      { name: "appliesTo", label: "Applies to", type: "text" },
      { name: "days", label: "Days", type: "days" },
      { name: "fromTime", label: "From", type: "time" },
      { name: "toTime", label: "To", type: "time" },
    ],
  },
  room_price: {
    label: "Room prices",
    fields: [
      { name: "roomType", label: "Room type", type: "text" },
      { name: "basePricePerNightEur", label: "Base price per night (EUR)", type: "number" },
    ],
  },
  event: {
    label: "Events",
    fields: [
      { name: "name", label: "Name", type: "text" },
      { name: "startDate", label: "Start date", type: "date" },
      { name: "endDate", label: "End date", type: "date" },
      { name: "description", label: "Description", type: "textarea", optional: true },
    ],
  },
  service: {
    label: "Services",
    fields: [
      { name: "name", label: "Name", type: "text" },
      { name: "description", label: "Description", type: "textarea", optional: true },
      { name: "available", label: "Available", type: "checkbox" },
      { name: "hoursOrSeason", label: "Hours or season", type: "text", optional: true },
    ],
  },
};

const DAYS = [["mon", "Mon"], ["tue", "Tue"], ["wed", "Wed"], ["thu", "Thu"], ["fri", "Fri"], ["sat", "Sat"], ["sun", "Sun"]];

class ApiError extends Error {
  constructor(problem) {
    super(problem.detail || problem.title);
    this.problem = problem;
  }
}

async function api(method, path, body) {
  const response = await fetch("/api" + path, {
    method,
    credentials: "same-origin",
    headers: body === undefined ? {} : { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (response.status === 204) return null;
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    if (response.status === 401 && document.body.dataset.page !== "login") {
      location.href = "/login";
    }
    throw new ApiError(data || { title: response.statusText, status: response.status });
  }
  return data;
}

function el(tag, attrs = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(attrs)) {
    if (value === undefined || value === null || value === false) continue;
    if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else if (key === "dataset") Object.assign(node.dataset, value);
    else node.setAttribute(key, value === true ? "" : value);
  }
  for (const child of children.flat()) {
    if (child !== null && child !== undefined) node.append(child instanceof Node ? child : String(child));
  }
  return node;
}

function formatTime(iso) {
  return iso ? new Date(iso).toLocaleString() : "–";
}

function showNotice(message, kind = "error") {
  const notice = document.getElementById("notice");
  notice.textContent = message;
  notice.className = kind;
  notice.hidden = false;
  clearTimeout(showNotice.timer);
  showNotice.timer = setTimeout(() => { notice.hidden = true; }, 6000);
}

function showFieldErrors(container, problem) {
  container.querySelectorAll(".field-error").forEach((node) => { node.textContent = ""; });
  const unmatched = [];
  for (const error of problem.errors || []) {
    const target = container.querySelector(`[data-error-for="${error.field.split(".")[0]}"]`);
    const text = error.businessRule ? `${error.message} (${error.businessRule})` : error.message;
    if (target) target.textContent = text;
    else unmatched.push(text);
  }
  return unmatched;
}

// --- session ---

let session = null;

async function initSession() {
  session = await api("GET", "/sessions/current");
  document.getElementById("main-nav").hidden = false;
  document.getElementById("whoami").textContent = `${session.username} (${session.role})`;
  const active = document.querySelector(`[data-nav="${document.body.dataset.page}"]`);
  if (active) active.setAttribute("aria-current", "page");
  document.querySelectorAll(".manager-only").forEach((node) => { node.hidden = !isManager(); });
}

function isManager() {
  return session !== null && session.role === "manager";
}

document.getElementById("logout").addEventListener("click", async () => {
  await api("DELETE", "/sessions/current").catch(() => null);
  location.href = "/login";
});

// --- login ---

async function initLogin() {
  const form = document.getElementById("login-form");
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const error = document.getElementById("login-error");
    error.hidden = true;
    try {
      await api("POST", "/sessions", { username: form.username.value, password: form.password.value });
      location.href = "/rules";
    } catch (failure) {
      error.textContent = failure.message;
      error.hidden = false;
    }
  });
}

// --- rules ---

const rulesState = { category: "hotel_information", rules: [], editing: null };

async function initRules() {
  await initSession();
  const requested = new URLSearchParams(location.search).get("category");
  if (CATEGORIES[requested]) rulesState.category = requested;
  renderTabs();
  await loadRules();
  document.getElementById("add-rule").addEventListener("click", () => openRuleDialog(null));
  document.getElementById("rule-save").addEventListener("click", saveRule);
  document.querySelectorAll("#rule-dialog [data-close]").forEach((button) =>
    button.addEventListener("click", () => document.getElementById("rule-dialog").close()));
}

function renderTabs() {
  const tabs = document.getElementById("category-tabs");
  tabs.replaceChildren(...Object.entries(CATEGORIES).map(([key, category]) =>
    el("a", { href: `/rules?category=${key}`, "aria-current": key === rulesState.category ? "page" : null },
      category.label)));
}

async function loadRules() {
  rulesState.rules = await api("GET", `/rules?category=${rulesState.category}`);
  renderRules();
}

function formatValue(field, value) {
  if (value === undefined || value === null || value === "") return "–";
  if (field.type === "days") return value.map((day) => DAYS.find(([key]) => key === day)[1]).join(", ");
  if (field.type === "checkbox") return value ? "Available" : "Not available";
  if (field.type === "number") return `${Number(value).toFixed(2)} €`;
  if (field.type === "date") return new Date(value + "T00:00:00").toLocaleDateString();
  return value;
}

function renderRules() {
  const category = CATEGORIES[rulesState.category];
  const table = document.getElementById("rules-table");
  const header = el("tr", {}, category.fields.map((field) => el("th", {}, field.label)), el("th", {}, "Last change"),
    isManager() ? el("th", {}) : null);
  const rows = rulesState.rules.map((rule) => el("tr", {},
    category.fields.map((field) => el("td", {}, formatValue(field, rule[field.name]))),
    el("td", { class: "muted" }, `${rule.lastModifiedBy}, ${formatTime(rule.lastModifiedAt)}`),
    isManager() ? el("td", { class: "actions" },
      el("button", { class: "outline small", onclick: () => openRuleDialog(rule) }, "Edit"),
      el("button", { class: "secondary outline small", onclick: () => deleteRule(rule) }, "Delete")) : null));
  table.replaceChildren(el("thead", {}, header), el("tbody", {}, rows));
  document.getElementById("rules-empty").hidden = rulesState.rules.length > 0;
}

function buildField(field, value) {
  const label = field.optional ? `${field.label} (optional)` : field.label;
  const error = el("small", { class: "field-error", dataset: { errorFor: field.name } });
  if (field.type === "days") {
    const boxes = DAYS.map(([key, text]) => el("label", { class: "inline" },
      el("input", { type: "checkbox", name: "days", value: key, checked: (value || []).includes(key) }), text));
    return el("fieldset", {}, el("legend", {}, label), el("div", { class: "days" }, boxes), error);
  }
  if (field.type === "checkbox") {
    return el("fieldset", {}, el("label", {},
      el("input", { type: "checkbox", role: "switch", name: field.name, checked: value === undefined ? true : value }),
      field.label), error);
  }
  const attrs = { name: field.name };
  const input = field.type === "textarea"
    ? el("textarea", attrs, value ?? "")
    : el("input", { ...attrs, type: field.type, step: field.type === "number" ? "0.01" : null, value: value ?? "" });
  return el("label", {}, label, input, error);
}

function openRuleDialog(rule) {
  rulesState.editing = rule;
  const category = CATEGORIES[rulesState.category];
  document.getElementById("rule-dialog-title").textContent =
    rule ? `Edit – ${category.label}` : `Add – ${category.label}`;
  document.getElementById("rule-form").replaceChildren(
    ...category.fields.map((field) => buildField(field, rule ? rule[field.name] : undefined)));
  document.getElementById("rule-form-error").hidden = true;
  document.getElementById("rule-dialog").showModal();
}

function readRuleForm() {
  const form = document.getElementById("rule-form");
  const content = { category: rulesState.category };
  for (const field of CATEGORIES[rulesState.category].fields) {
    if (field.type === "days") {
      content.days = [...form.querySelectorAll('input[name="days"]:checked')].map((box) => box.value);
    } else if (field.type === "checkbox") {
      content[field.name] = form.elements[field.name].checked;
    } else {
      const raw = form.elements[field.name].value;
      if (raw === "" && field.optional) continue;
      content[field.name] = field.type === "number" && raw !== "" && !Number.isNaN(Number(raw)) ? Number(raw) : raw;
    }
  }
  return content;
}

async function saveRule() {
  const formError = document.getElementById("rule-form-error");
  formError.hidden = true;
  const content = readRuleForm();
  const editing = rulesState.editing;
  try {
    if (editing) await api("PUT", `/rules/${editing.id}`, { ...content, version: editing.version });
    else await api("POST", "/rules", content);
    document.getElementById("rule-dialog").close();
    showNotice(editing ? "Rule changed." : "Rule added.", "success");
    await loadRules();
  } catch (failure) {
    const problem = failure.problem || {};
    const unmatched = problem.status === 422 ? showFieldErrors(document.getElementById("rule-form"), problem) : [];
    if (problem.status !== 422 || unmatched.length) {
      formError.textContent = unmatched.length ? unmatched.join(" ") : failure.message;
      formError.hidden = false;
    }
  }
}

async function deleteRule(rule) {
  const first = CATEGORIES[rule.category].fields[0].name;
  if (!confirm(`Delete "${rule[first]}"? This cannot be undone; the change history keeps its last value.`)) return;
  try {
    await api("DELETE", `/rules/${rule.id}?version=${rule.version}`);
    showNotice("Rule deleted.", "success");
  } catch (failure) {
    showNotice(failure.message);
  }
  await loadRules();
}

// --- pricing settings ---

let pricingVersion = null;

async function initPricing() {
  await initSession();
  const form = document.getElementById("pricing-form");
  if (!isManager()) form.querySelectorAll("input").forEach((input) => { input.disabled = true; });
  await loadPricing();
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const error = document.getElementById("pricing-error");
    error.hidden = true;
    const number = (input) => (input.value === "" ? null : Number(input.value));
    try {
      await api("PUT", "/pricing-settings", {
        eventPricingWindowDays: number(form.eventPricingWindowDays),
        maximumEventPriceIncreasePercent: number(form.maximumEventPriceIncreasePercent),
        version: pricingVersion,
      });
      showNotice("Event pricing saved.", "success");
      await loadPricing();
    } catch (failure) {
      const problem = failure.problem || {};
      const unmatched = problem.status === 422 ? showFieldErrors(form, problem) : [];
      if (problem.status !== 422 || unmatched.length) {
        error.textContent = unmatched.length ? unmatched.join(" ") : failure.message;
        error.hidden = false;
      }
    }
  });
}

async function loadPricing() {
  const settings = await api("GET", "/pricing-settings");
  const form = document.getElementById("pricing-form");
  form.eventPricingWindowDays.value = settings.eventPricingWindowDays;
  form.maximumEventPriceIncreasePercent.value = settings.maximumEventPriceIncreasePercent;
  form.querySelectorAll(".field-error").forEach((node) => { node.textContent = ""; });
  pricingVersion = settings.version;
  document.getElementById("pricing-meta").textContent = settings.lastModifiedBy
    ? `Last changed by ${settings.lastModifiedBy}, ${formatTime(settings.lastModifiedAt)}.`
    : "Starting values: no price increase until the manager sets them.";
}

// --- change history ---

const ACTIONS = { created: "Created", updated: "Changed", deleted: "Deleted" };
const META_FIELDS = new Set(["id", "version", "lastModifiedBy", "lastModifiedAt", "category"]);

function describeRule(entry) {
  const value = entry.newValue || entry.oldValue || {};
  if (entry.category === "pricing_settings") return "Event pricing";
  const category = CATEGORIES[entry.category];
  const name = category ? value[category.fields[0].name] : entry.ruleId;
  return `${category ? category.label : entry.category}: ${name}`;
}

function describeChange(entry) {
  if (entry.action !== "updated") return entry.action === "created" ? "new rule" : "rule removed";
  const changes = [];
  for (const key of new Set([...Object.keys(entry.oldValue), ...Object.keys(entry.newValue)])) {
    if (META_FIELDS.has(key)) continue;
    const before = JSON.stringify(entry.oldValue[key] ?? "–");
    const after = JSON.stringify(entry.newValue[key] ?? "–");
    if (before !== after) changes.push(`${key}: ${before} → ${after}`);
  }
  return changes.join("; ") || "no visible change";
}

async function initHistory() {
  await initSession();
  const entries = await api("GET", "/change-history-entries");
  document.querySelector("#history-table tbody").replaceChildren(...entries.map((entry) => el("tr", {},
    el("td", {}, formatTime(entry.changedAt)),
    el("td", {}, entry.changedBy),
    el("td", {}, ACTIONS[entry.action]),
    el("td", {}, describeRule(entry)),
    el("td", { class: "change" }, describeChange(entry)))));
  document.getElementById("history-empty").hidden = entries.length > 0;
}

// --- start ---

const PAGES = { login: initLogin, rules: initRules, pricing: initPricing, history: initHistory };
PAGES[document.body.dataset.page]().catch((failure) => {
  if (!(failure instanceof ApiError && failure.problem.status === 401)) showNotice(failure.message);
});
