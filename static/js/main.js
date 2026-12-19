/* Shared frontend utilities for User Experience Feedback Analyzer */

const EMOTION_COLORS = {
  Joy: "#eab308",
  Trust: "#10b981",
  Fear: "#8b5cf6",
  Surprise: "#0ea5e9",
  Sadness: "#3b82f6",
  Disgust: "#ec4899",
  Anger: "#ef4444",
  Anticipation: "#f97316",
  Neutral: "#94a3b8",
};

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

function getEmotionColor(emotion) {
  return EMOTION_COLORS[emotion] || "#2563eb";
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
    toast.style.transition = "opacity 0.25s ease";
    setTimeout(() => toast.remove(), 260);
  }, 3200);
}

// Mobile sidebar drawer toggle
document.addEventListener("DOMContentLoaded", () => {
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
