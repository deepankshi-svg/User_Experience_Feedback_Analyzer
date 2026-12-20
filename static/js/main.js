/* Shared frontend utilities, theme manager, and Chart.js helpers */

const EMOTION_COLORS = {
  Joy: "#10b981",
  Trust: "#14b8a6",
  Fear: "#8b5cf6",
  Surprise: "#0ea5e9",
  Sadness: "#3b82f6",
  Disgust: "#ec4899",
  Anger: "#ef4444",
  Anticipation: "#f59e0b",
  Neutral: "#64748b",
};

const CORE_TREND_EMOTIONS = [
  "Joy",
  "Trust",
  "Fear",
  "Surprise",
  "Sadness",
  "Disgust",
  "Anger",
  "Anticipation",
];

function escapeHtml(value) {
  const str = String(value ?? "");
  return str
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function emotionBadgeClass(emotion) {
  const key = String(emotion || "Neutral").toLowerCase();
  return `badge emo-${key}`;
}

function emotionBadgeHtml(emotion) {
  return `<span class="${emotionBadgeClass(emotion)}">${escapeHtml(emotion)}</span>`;
}

function featureBadgeHtml(feature) {
  return `<span class="badge badge-feature">${escapeHtml(feature)}</span>`;
}

function priorityBadgeHtml(priority) {
  const key = String(priority || "Low").toLowerCase();
  return `<span class="badge badge-priority-${key}">${escapeHtml(priority)}</span>`;
}

function sentimentBadgeHtml(sentiment) {
  const key = String(sentiment || "Neutral").toLowerCase();
  return `<span class="badge badge-sentiment-${key}">${escapeHtml(sentiment)}</span>`;
}

function getEmotionColor(emotion) {
  return EMOTION_COLORS[emotion] || "#4f46e5";
}

function getChartTheme() {
  const isDark = document.documentElement.getAttribute("data-theme") === "dark";
  return {
    isDark,
    gridColor: isDark ? "rgba(148, 163, 184, 0.14)" : "rgba(148, 163, 184, 0.22)",
    tickColor: isDark ? "#94a3b8" : "#64748b",
    legendColor: isDark ? "#cbd5e1" : "#334155",
    surfaceColor: isDark ? "#121a2f" : "#ffffff",
    tooltipBg: isDark ? "#1e293b" : "#0f172a",
    tooltipText: "#f8fafc",
  };
}

function applyTheme(theme) {
  const normalized = theme === "dark" ? "dark" : "light";
  document.documentElement.setAttribute("data-theme", normalized);
  try {
    localStorage.setItem("ux_theme", normalized);
  } catch (e) {}

  const label = document.getElementById("themeToggleLabel");
  if (label) {
    label.textContent = normalized === "dark" ? "Dark Mode" : "Light Mode";
  }

  document.querySelectorAll("[data-theme-choice]").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.themeChoice === normalized);
  });

  window.dispatchEvent(new CustomEvent("ux:themechange", { detail: { theme: normalized } }));
}

function toggleTheme() {
  const current = document.documentElement.getAttribute("data-theme") || "light";
  applyTheme(current === "dark" ? "light" : "dark");
}

function showToast(message, type = "info") {
  let container = document.getElementById("toastContainer");
  if (!container) {
    container = document.createElement("div");
    container.id = "toastContainer";
    container.className = "toast-container";
    document.body.appendChild(container);
  }
  const toast = document.createElement("div");
  toast.className = `toast ${type}`;
  toast.textContent = message;
  container.appendChild(toast);
  setTimeout(() => {
    toast.style.opacity = "0";
    toast.style.transform = "translateY(8px)";
    toast.style.transition = "opacity 0.25s ease, transform 0.25s ease";
    setTimeout(() => toast.remove(), 270);
  }, 3100);
}

// Initialize theme, mobile drawer, and global handlers
document.addEventListener("DOMContentLoaded", () => {
  const saved = document.documentElement.getAttribute("data-theme") || "light";
  applyTheme(saved);

  document.getElementById("themeToggleBtn")?.addEventListener("click", toggleTheme);
  document.getElementById("mobileThemeToggle")?.addEventListener("click", toggleTheme);

  const sidebar = document.getElementById("sidebar");
  const overlay = document.getElementById("sidebarOverlay");
  const toggleBtn = document.getElementById("menuToggle");

  function closeSidebar() {
    sidebar?.classList.remove("open");
    overlay?.classList.remove("show");
  }

  toggleBtn?.addEventListener("click", () => {
    sidebar?.classList.toggle("open");
    overlay?.classList.toggle("show");
  });

  overlay?.addEventListener("click", closeSidebar);
});
