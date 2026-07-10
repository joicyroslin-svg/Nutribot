/* =============================================================================
   NutriBot v2 — Frontend Application
   Features: markdown render, toast system, copy buttons, skeleton loaders,
             chat timestamps, mobile bottom nav, scroll-spy
   ============================================================================= */
"use strict";

// ── State ──────────────────────────────────────────────────────────────────
const state = { chatHistory: [], memberCount: 0 };

// ── DOM helpers ────────────────────────────────────────────────────────────
const $  = id => document.getElementById(id);
const el = (tag, cls, html) => { const e = document.createElement(tag); if (cls) e.className = cls; if (html) e.innerHTML = html; return e; };

// ── Timestamp ──────────────────────────────────────────────────────────────
function fmtTime(d = new Date()) {
  return d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}
// Set welcome message time
const wt = $("welcomeTime");
if (wt) wt.textContent = fmtTime();

// ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
//  THEME
// ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
(function initTheme() {
  const saved = localStorage.getItem("nb-theme") || "light";
  document.documentElement.setAttribute("data-theme", saved);
  setThemeIcon(saved);
})();

function setThemeIcon(t) {
  const btn = $("themeToggle");
  if (btn) btn.innerHTML = t === "dark" ? '<i class="bi bi-sun-fill"></i>' : '<i class="bi bi-moon-stars-fill"></i>';
}

$("themeToggle").addEventListener("click", () => {
  const cur  = document.documentElement.getAttribute("data-theme") || "light";
  const next = cur === "dark" ? "light" : "dark";
  document.documentElement.setAttribute("data-theme", next);
  localStorage.setItem("nb-theme", next);
  setThemeIcon(next);
  toast(`Switched to ${next} mode`, "info");
});

// ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
//  TOAST SYSTEM
// ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
function toast(msg, type = "info", duration = 3000) {
  const icons = { success: "✅", error: "❌", info: "ℹ️" };
  const c = $("toastContainer");
  const t = el("div", `toast-item ${type}`, `<span>${icons[type] || "ℹ️"}</span><span>${msg}</span>`);
  c.appendChild(t);
  setTimeout(() => {
    t.style.animation = "toastOut .25s ease forwards";
    setTimeout(() => t.remove(), 260);
  }, duration);
}

// ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
//  LOADING OVERLAY
// ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
function showLoading(text = "NutriBot is thinking…") {
  $("loadingText").textContent = text;
  $("loadingOverlay").style.display = "flex";
}
function hideLoading() { $("loadingOverlay").style.display = "none"; }

// ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
//  SKELETON LOADER (for result boxes)
// ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
function skeletonHTML() {
  return `
    <div class="skeleton skel-line short"></div>
    <div class="skeleton skel-line full"></div>
    <div class="skeleton skel-line med"></div>
    <div class="skeleton skel-line full"></div>
    <div class="skeleton skel-line short"></div>
    <div class="skeleton skel-line full"></div>
    <div class="skeleton skel-line med"></div>`;
}

// ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
//  MARKDOWN RENDERER
// ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
function renderMarkdown(raw) {
  if (!raw) return "";
  let text = raw
    // code blocks
    .replace(/```[\s\S]*?```/g, m => `<pre><code>${m.slice(3, -3).replace(/^[a-z]+\n/, "").trim()}</code></pre>`)
    // bold
    .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
    // italic
    .replace(/\*(.+?)\*/g, "<em>$1</em>")
    // inline code
    .replace(/`([^`]+)`/g, "<code>$1</code>")
    // h3 → h5, h2 → h4, h1 → h4
    .replace(/^### (.+)$/gm, "<h6>$1</h6>")
    .replace(/^## (.+)$/gm,  "<h5>$1</h5>")
    .replace(/^# (.+)$/gm,   "<h4>$1</h4>")
    // horizontal rules
    .replace(/^---+$/gm, "<hr/>");

  // Process lines: convert bullet lists to <ul>
  const lines = text.split("\n");
  const out   = [];
  let inList  = false;

  for (const line of lines) {
    const isBullet = /^[\-\*•] /.test(line);
    const isNum    = /^\d+\. /.test(line);

    if (isBullet) {
      if (!inList) { out.push("<ul>"); inList = true; }
      out.push(`<li>${line.replace(/^[\-\*•] /, "")}</li>`);
    } else if (isNum) {
      if (!inList) { out.push("<ol>"); inList = true; }
      out.push(`<li>${line.replace(/^\d+\. /, "")}</li>`);
    } else {
      if (inList) { out.push(inList === true ? "</ul>" : "</ol>"); inList = false; }
      if (line.trim() === "" || line.startsWith("<h") || line.startsWith("<hr")) {
        out.push(line);
      } else if (line.trim()) {
        out.push(`<p>${line}</p>`);
      }
    }
  }
  if (inList) out.push("</ul>");
  return out.join("\n");
}

// ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
//  RESULT BOX HELPER
// ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
function showResult(containerId, htmlContent, showCopyBtn = true) {
  const c = $(containerId);
  c.innerHTML = "";
  c.style.display = "block";

  const box = el("div", "result-box");
  box.innerHTML = htmlContent;

  if (showCopyBtn) {
    const copyBtn = el("button", "result-copy-btn");
    copyBtn.innerHTML = '<i class="bi bi-clipboard me-1"></i>Copy';
    copyBtn.addEventListener("click", () => {
      navigator.clipboard.writeText(box.innerText).then(() => {
        copyBtn.innerHTML = '<i class="bi bi-check2 me-1"></i>Copied!';
        toast("Copied to clipboard", "success");
        setTimeout(() => { copyBtn.innerHTML = '<i class="bi bi-clipboard me-1"></i>Copy'; }, 2000);
      });
    });
    box.appendChild(copyBtn);
  }

  c.appendChild(box);
  box.scrollIntoView({ behavior: "smooth", block: "nearest" });
}

function showSkeleton(containerId) {
  const c = $(containerId);
  c.innerHTML = `<div class="result-box">${skeletonHTML()}</div>`;
  c.style.display = "block";
}

function showError(containerId, message) {
  const c = $(containerId);
  c.innerHTML = `<div class="result-box"><p style="color:var(--danger)">⚠️ ${message}</p></div>`;
  c.style.display = "block";
}

// ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
//  GENERIC API CALL
// ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
async function apiCall(endpoint, payload) {
  const res = await fetch(endpoint, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.error || `HTTP ${res.status}`);
  }
  return res.json();
}

// ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
//  CHAT
// ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
function getUserProfile() {
  return {
    age:    $("chatAge").value    || null,
    gender: $("chatGender").value || null,
    weight: $("chatWeight").value || null,
    height: $("chatHeight").value || null,
    goal:   $("chatGoal").value   || null,
  };
}

function appendMessage(role, rawContent, timestamp = fmtTime()) {
  const msgs = $("chatMessages");
  const isUser = role === "user";

  const wrapper = el("div", `message ${isUser ? "user-message" : "bot-message"}`);
  const avatar  = el("div", "msg-avatar", isUser ? "👤" : "🥗");
  const content = el("div", "msg-content");
  const bubble  = el("div", "msg-bubble");

  bubble.innerHTML = renderMarkdown(rawContent);

  // meta row: timestamp + copy
  const meta = el("div", "msg-meta");
  const ts   = el("span", "", timestamp);
  meta.appendChild(ts);

  if (!isUser) {
    const cpBtn = el("button", "copy-btn");
    cpBtn.innerHTML = '<i class="bi bi-clipboard"></i> copy';
    cpBtn.addEventListener("click", () => {
      navigator.clipboard.writeText(bubble.innerText).then(() => {
        cpBtn.innerHTML = '<i class="bi bi-check2"></i> copied';
        toast("Copied!", "success", 1500);
        setTimeout(() => { cpBtn.innerHTML = '<i class="bi bi-clipboard"></i> copy'; }, 2000);
      });
    });
    meta.appendChild(cpBtn);
  }

  content.appendChild(bubble);
  content.appendChild(meta);
  wrapper.appendChild(avatar);
  wrapper.appendChild(content);
  msgs.appendChild(wrapper);
  msgs.scrollTop = msgs.scrollHeight;
  return wrapper;
}

function showTyping() {
  const msgs = $("chatMessages");
  const w = el("div", "message bot-message");
  w.id = "typingIndicator";
  const av = el("div", "msg-avatar", "🥗");
  const co = el("div", "msg-content");
  const bu = el("div", "msg-bubble");
  bu.innerHTML = '<div class="typing-dots"><div class="typing-dot"></div><div class="typing-dot"></div><div class="typing-dot"></div></div>';
  co.appendChild(bu);
  w.appendChild(av);
  w.appendChild(co);
  msgs.appendChild(w);
  msgs.scrollTop = msgs.scrollHeight;
}
function removeTyping() { const e = $("typingIndicator"); if (e) e.remove(); }

async function sendChat() {
  const input = $("chatInput");
  const msg   = input.value.trim();
  if (!msg) return;

  input.value = "";
  input.style.height = "auto";

  appendMessage("user", msg);
  state.chatHistory.push({ role: "user", content: msg });
  showTyping();
  $("sendBtn").disabled = true;

  try {
    const data = await apiCall("/api/chat", {
      message: msg,
      context: { profile: getUserProfile(), history: state.chatHistory.slice(-8) },
    });
    removeTyping();
    appendMessage("bot", data.response);
    state.chatHistory.push({ role: "assistant", content: data.response });
  } catch (err) {
    removeTyping();
    appendMessage("bot", `⚠️ **Error:** ${err.message}`);
    toast(err.message, "error");
  } finally {
    $("sendBtn").disabled = false;
    input.focus();
  }
}

$("sendBtn").addEventListener("click", sendChat);
$("chatInput").addEventListener("keydown", e => {
  if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); sendChat(); }
});
$("chatInput").addEventListener("input", function () {
  this.style.height = "auto";
  this.style.height = Math.min(this.scrollHeight, 120) + "px";
});

// quick prompts
document.querySelectorAll(".qp-btn").forEach(btn => {
  btn.addEventListener("click", () => {
    $("chatInput").value = btn.dataset.q;
    sendChat();
  });
});

// ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
//  CALORIE ANALYSIS
// ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
$("analyzeBtn").addEventListener("click", async () => {
  const foods = $("foodInput").value.trim();
  if (!foods) { toast("Please enter some food items", "error"); return; }

  showSkeleton("calorieResult");
  try {
    const data = await apiCall("/api/calorie-analysis", { foods });
    showResult("calorieResult", renderMarkdown(data.analysis));

    // extract macros and update stat cards
    const t = data.analysis;
    const m = (r) => { const x = t.match(r); return x ? x[1] : null; };
    const cal  = m(/(\d{3,4})\s*(?:kcal|calories)/i);
    const prot = m(/protein[:\s]+(\d+)/i);
    const carb = m(/carb[s]?[:\s]+(\d+)/i);
    const fat  = m(/fat[s]?[:\s]+(\d+)/i);
    if (cal)  { $("statCalories").textContent = cal;       animateStat($("statCalories")); }
    if (prot) { $("statProtein").textContent  = prot + "g"; animateStat($("statProtein")); }
    if (carb) { $("statCarbs").textContent    = carb + "g"; animateStat($("statCarbs")); }
    if (fat)  { $("statFats").textContent     = fat  + "g"; animateStat($("statFats")); }
    toast("Analysis complete!", "success");
  } catch (err) {
    showError("calorieResult", err.message);
    toast(err.message, "error");
  }
});

function animateStat(el) {
  el.style.transform = "scale(1.3)";
  el.style.transition = "transform .3s ease";
  setTimeout(() => { el.style.transform = "scale(1)"; }, 300);
}

// ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
//  NUTRITION TIPS
// ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
$("tipsBtn").addEventListener("click", async () => {
  const cat = $("tipCategory").value;
  showSkeleton("tipsResult");
  try {
    const data = await apiCall("/api/nutrition-tips", { category: cat });
    showResult("tipsResult", renderMarkdown(data.tips));
    toast("Tips loaded!", "success");
  } catch (err) {
    showError("tipsResult", err.message);
    toast(err.message, "error");
  }
});

// ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
//  MEAL PLAN
// ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
$("generateMealPlan").addEventListener("click", async () => {
  showLoading("Building your 7-day meal plan…");
  showSkeleton("mealPlanResult");
  try {
    const data = await apiCall("/api/meal-plan", {
      age:          $("mpAge").value,
      gender:       $("mpGender").value,
      weight:       $("mpWeight").value,
      height:       $("mpHeight").value,
      goal:         $("mpGoal").value,
      activity:     $("mpActivity").value,
      restrictions: $("mpRestrictions").value,
    });
    showResult("mealPlanResult", renderMarkdown(data.meal_plan));
    toast("Meal plan ready!", "success");
    $("mealPlanResult").scrollIntoView({ behavior: "smooth", block: "start" });
  } catch (err) {
    showError("mealPlanResult", err.message);
    toast(err.message, "error");
  } finally {
    hideLoading();
  }
});

// ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
//  BMI
// ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
$("calcBmi").addEventListener("click", async () => {
  const weight = parseFloat($("bmiWeight").value);
  const height = parseFloat($("bmiHeight").value);
  if (!weight || !height) { toast("Please enter valid weight and height", "error"); return; }

  showLoading("Calculating BMI & generating advice…");
  try {
    const data = await apiCall("/api/bmi-advice", {
      weight, height, age: $("bmiAge").value, gender: $("bmiGender").value,
    });

    const colorMap = {
      "Underweight":   { border: "#60a5fa", bg: "#eff6ff" },
      "Normal weight": { border: "#34d399", bg: "#f0fdf4" },
      "Overweight":    { border: "#fbbf24", bg: "#fffbeb" },
      "Obese":         { border: "#f87171", bg: "#fef2f2" },
    };
    const colors = colorMap[data.category] || colorMap["Normal weight"];

    // update ring
    $("bmiValue").textContent    = data.bmi;
    $("bmiCategory").textContent = data.category;
    const ring = $("bmiRing");
    ring.style.borderColor = colors.border;
    ring.style.background  = colors.bg;
    $("bmiValue").style.color = colors.border;

    // marker
    const pct = Math.min(Math.max((data.bmi - 10) / 30, 0), 1) * 100;
    $("bmiMarker").style.left = pct + "%";

    $("bmiPlaceholder").style.display = "none";
    $("bmiDisplay").style.display = "block";

    showResult("bmiAdvice", renderMarkdown(data.advice));
    toast(`BMI: ${data.bmi} — ${data.category}`, data.category === "Normal weight" ? "success" : "info");
  } catch (err) {
    showError("bmiAdvice", err.message);
    toast(err.message, "error");
  } finally {
    hideLoading();
  }
});

// ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
//  FAMILY PLANNER
// ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
const avatarEmojis = ["👨", "👩", "🧓", "👴", "👵", "🧒", "👦", "👧", "🧑"];

function createMemberCard(index) {
  const card = el("div", "member-card");
  card.id = `member-${index}`;
  const emo = avatarEmojis[(index - 1) % avatarEmojis.length];
  card.innerHTML = `
    <button class="member-remove" onclick="removeMember(${index})" title="Remove member">
      <i class="bi bi-x-lg"></i>
    </button>
    <div class="member-header">
      <div class="member-avatar">${emo}</div>
      <span class="member-title">Member ${index}</span>
    </div>
    <div class="row g-2">
      <div class="col-6 col-md-3">
        <input type="text" class="form-control form-control-sm" placeholder="Name" id="m${index}-name">
      </div>
      <div class="col-6 col-md-2">
        <input type="number" class="form-control form-control-sm" placeholder="Age" id="m${index}-age">
      </div>
      <div class="col-6 col-md-2">
        <select class="form-select form-select-sm" id="m${index}-gender">
          <option value="">Gender</option>
          <option>Male</option><option>Female</option><option>Other</option>
        </select>
      </div>
      <div class="col-6 col-md-2">
        <select class="form-select form-select-sm" id="m${index}-relation">
          <option value="">Relation</option>
          <option>Self</option><option>Spouse</option><option>Parent</option>
          <option>Child</option><option>Grandparent</option><option>Sibling</option>
        </select>
      </div>
      <div class="col-12 col-md-3">
        <input type="text" class="form-control form-control-sm"
          placeholder="Health conditions" id="m${index}-conditions">
      </div>
      <div class="col-12">
        <input type="text" class="form-control form-control-sm"
          placeholder="Dietary restrictions (e.g. vegetarian, no gluten)" id="m${index}-restrictions">
      </div>
    </div>`;
  return card;
}

function addMember() {
  state.memberCount++;
  $("familyMembers").appendChild(createMemberCard(state.memberCount));
}
function removeMember(i) { const c = $(`member-${i}`); if (c) c.remove(); }

window.addMember   = addMember;
window.removeMember = removeMember;

// seed 2 default members
addMember(); addMember();

$("addMemberBtn").addEventListener("click", addMember);

$("generateFamilyPlan").addEventListener("click", async () => {
  const members = [];
  for (let i = 1; i <= state.memberCount; i++) {
    const nameEl = $(`m${i}-name`);
    if (!nameEl) continue;
    members.push({
      name:         nameEl.value || `Member ${i}`,
      age:          $(`m${i}-age`).value,
      gender:       $(`m${i}-gender`).value,
      relation:     $(`m${i}-relation`).value,
      conditions:   $(`m${i}-conditions`).value,
      restrictions: $(`m${i}-restrictions`).value,
    });
  }
  if (members.length === 0) { toast("Please add at least one family member", "error"); return; }

  showLoading("Creating family nutrition plan…");
  showSkeleton("familyPlanResult");
  try {
    const data = await apiCall("/api/family-plan", { members });
    showResult("familyPlanResult", renderMarkdown(data.family_plan));
    toast("Family plan ready!", "success");
    $("familyPlanResult").scrollIntoView({ behavior: "smooth", block: "start" });
  } catch (err) {
    showError("familyPlanResult", err.message);
    toast(err.message, "error");
  } finally {
    hideLoading();
  }
});

// ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
//  RECIPES
// ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
$("findRecipes").addEventListener("click", async () => {
  const ingredients = $("recipeIngredients").value.trim();
  if (!ingredients) { toast("Please enter some ingredients", "error"); return; }

  showLoading("Finding healthy recipes…");
  showSkeleton("recipesResult");
  try {
    const data = await apiCall("/api/healthy-recipe", {
      ingredients, preferences: $("recipePreferences").value,
    });
    showResult("recipesResult", renderMarkdown(data.recipes));
    toast("Recipes found!", "success");
    $("recipesResult").scrollIntoView({ behavior: "smooth", block: "start" });
  } catch (err) {
    showError("recipesResult", err.message);
    toast(err.message, "error");
  } finally {
    hideLoading();
  }
});

// ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
//  SMOOTH SCROLL (navbar + mobile nav links)
// ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
document.querySelectorAll('a[href^="#"]').forEach(link => {
  link.addEventListener("click", e => {
    const target = document.querySelector(link.getAttribute("href"));
    if (!target) return;
    e.preventDefault();
    const top = target.getBoundingClientRect().top + window.scrollY - 70;
    window.scrollTo({ top, behavior: "smooth" });
    // close mobile navbar if open
    const nc = document.querySelector("#navMenu");
    if (nc && nc.classList.contains("show")) nc.classList.remove("show");
  });
});

// ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
//  SCROLL SPY (desktop nav + mobile nav)
// ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
(function initScrollSpy() {
  const sectionIds = [
    "chat-section","dashboard-section","mealplan-section",
    "bmi-section","family-section","recipes-section",
  ];
  const desktopLinks = document.querySelectorAll("#navMenu .nav-link");
  const mobileLinks  = document.querySelectorAll(".mobile-nav-item");

  function setActive(id) {
    desktopLinks.forEach(l => l.classList.toggle("active", l.getAttribute("href") === `#${id}`));
    mobileLinks.forEach(l  => l.classList.toggle("active", l.getAttribute("href") === `#${id}`));
  }

  const observer = new IntersectionObserver(entries => {
    entries.forEach(e => { if (e.isIntersecting) setActive(e.target.id); });
  }, { rootMargin: "-50% 0px -50% 0px" });

  sectionIds.forEach(id => { const s = document.getElementById(id); if (s) observer.observe(s); });
})();
