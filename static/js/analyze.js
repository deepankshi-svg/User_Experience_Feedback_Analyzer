/* Individual Feedback Analysis page logic */

let analyzeProbChart = null;
let lastAnalysisResult = null;

document.addEventListener("DOMContentLoaded", () => {
  const form = document.getElementById("analyzeForm");
  const input = document.getElementById("feedbackInput");
  const charCount = document.getElementById("charCount");
  const clearBtn = document.getElementById("clearBtn");
  const analyzeBtn = document.getElementById("analyzeBtn");
  const analyzeBtnText = document.getElementById("analyzeBtnText");
  const errorBox = document.getElementById("analyzeError");
  const placeholder = document.getElementById("analyzePlaceholder");
  const loadingState = document.getElementById("analyzeLoadingState");
  const resultSummary = document.getElementById("analyzeResultSummary");
  const detailsSection = document.getElementById("analyzeDetailsSection");

  input.addEventListener("input", () => {
    charCount.textContent = `${input.value.length} / 5000 characters`;
  });

  clearBtn.addEventListener("click", () => {
    input.value = "";
    charCount.textContent = "0 / 5000 characters";
    errorBox.classList.add("hidden");
    input.focus();
  });

  document.querySelectorAll(".sample-chip").forEach((chip) => {
    chip.addEventListener("click", () => {
      input.value = chip.dataset.sample || "";
      charCount.textContent = `${input.value.length} / 5000 characters`;
      errorBox.classList.add("hidden");
    });
  });

  document.getElementById("askAssistantBtn")?.addEventListener("click", () => {
    if (lastAnalysisResult) {
      window.UXAssistant?.setAnalysisContext(lastAnalysisResult);
      window.UXAssistant?.ask("Explain why this feedback got these emotion scores and probabilities.");
    }
  });

  window.addEventListener("ux:themechange", () => {
    if (lastAnalysisResult) renderProbChart(lastAnalysisResult);
  });

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const text = input.value.trim();
    errorBox.classList.add("hidden");

    if (text.length < 3) {
      errorBox.textContent = "Please enter at least 3 characters of feedback before analyzing.";
      errorBox.classList.remove("hidden");
      return;
    }

    analyzeBtn.disabled = true;
    analyzeBtnText.innerHTML = `<span class="spinner"></span> Analyzing...`;
    placeholder.classList.add("hidden");
    resultSummary.classList.add("hidden");
    detailsSection.classList.add("hidden");
    loadingState.classList.remove("hidden");

    try {
      const response = await fetch("/api/analyze", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ feedback: text }),
      });

      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.error || "Analysis failed.");
      }

      lastAnalysisResult = data;
      window.UXAssistant?.setAnalysisContext(data);
      loadingState.classList.add("hidden");
      renderAnalysisResult(data);
      showToast("Feedback analyzed and saved to History!", "success");
    } catch (err) {
      loadingState.classList.add("hidden");
      placeholder.classList.remove("hidden");
      errorBox.textContent = err.message || "Could not connect to the backend server.";
      errorBox.classList.remove("hidden");
      showToast("Analysis failed", "error");
    } finally {
      analyzeBtn.disabled = false;
      analyzeBtnText.textContent = "Analyze Feedback";
    }
  });
});

function renderAnalysisResult(data) {
  document.getElementById("analyzePlaceholder").classList.add("hidden");
  document.getElementById("analyzeResultSummary").classList.remove("hidden");
  document.getElementById("analyzeDetailsSection").classList.remove("hidden");

  document.getElementById("primaryEmotionText").textContent = data.primary_emotion;
  document.getElementById("primaryProbText").textContent = `${Number(data.primary_probability).toFixed(1)}%`;

  const interp = data.interpretation || {};
  document.getElementById("sentimentBadgeWrap").innerHTML = sentimentBadgeHtml(interp.sentiment || "Neutral");
  document.getElementById("confidenceLabelText").textContent = interp.confidence_label || "";
  document.getElementById("interpretationText").textContent =
    interp.summary || "Emotion prediction generated from the trained TF-IDF + Logistic Regression model.";

  document.getElementById("detectedEmotionsList").innerHTML = (data.detected_emotions || [])
    .map((emo) => emotionBadgeHtml(emo))
    .join("");

  const fallbackNote = document.getElementById("fallbackNote");
  fallbackNote.classList.toggle("hidden", !data.below_threshold_fallback);

  // Top 3 most prominent emotions
  const top3 = Object.entries(data.probabilities || {}).slice(0, 3);
  const rankLabels = ["#1 Top Signal", "#2 Secondary", "#3 Tertiary"];
  document.getElementById("prominentEmotionsGrid").innerHTML = top3
    .map(
      ([emo, val], idx) => `
        <div class="prominent-card">
          <div class="rank">${rankLabels[idx] || `#${idx + 1}`}</div>
          ${emotionBadgeHtml(emo)}
          <div class="score">${Number(val).toFixed(1)}%</div>
        </div>
      `
    )
    .join("");

  document.getElementById("detectedFeaturesList").innerHTML = (data.features || [])
    .map((feat) => featureBadgeHtml(feat))
    .join("");

  document.getElementById("savedNote").textContent =
    `Saved as Record #${data.id} in SQLite history.`;

  renderProbChart(data);

  // Probability bars with tuned thresholds
  const thresholds = data.thresholds || {};
  const labels = Object.keys(data.probabilities || {});
  document.getElementById("probBarsList").innerHTML = labels
    .map((emo) => {
      const pct = Number(data.probabilities[emo] || 0);
      const thPct = Math.round(Number(thresholds[emo] ?? 0.5) * 100);
      const passed = (data.threshold_matched_emotions || []).includes(emo);
      return `
        <div class="prob-row">
          <div>${emotionBadgeHtml(emo)}</div>
          <div class="prob-bar-track">
            <div class="prob-bar-fill" style="width:${Math.min(pct, 100)}%;background:${getEmotionColor(emo)};"></div>
          </div>
          <strong style="text-align:right;font-size:0.83rem;">${pct.toFixed(1)}%</strong>
          <div class="prob-threshold" title="Tuned validation threshold">
            ${passed ? '<span style="color:var(--positive-dark);font-weight:700;">&#10003;</span> ' : ""}≥ ${thPct}%
          </div>
        </div>
      `;
    })
    .join("");

  // Feature-to-emotion mapping cards
  const mappings = data.feature_emotions || [];
  document.getElementById("featureMappingsGrid").innerHTML = mappings
    .map((item) => {
      const keywords = (item.matched_keywords || []).length
        ? `Matched keywords: ${item.matched_keywords.map(escapeHtml).join(", ")}`
        : "No specific feature keyword matched";
      const clauseText = item.clause
        ? `<div class="issue-example" style="margin-top:8px;">"${escapeHtml(item.clause)}"</div>`
        : "";
      const scopeLabel = item.scope === "clause" ? "Clause-level match" : "Overall feedback emotion";
      return `
        <div class="feature-map-card">
          <div class="fm-header">
            <span class="fm-name">${escapeHtml(item.feature)}</span>
            ${emotionBadgeHtml(item.emotion)}
          </div>
          <div class="muted" style="font-size:0.77rem;">
            Probability: <strong>${Number(item.probability).toFixed(1)}%</strong> &bull; ${scopeLabel}
          </div>
          <div class="fm-meta">${keywords}</div>
          ${clauseText}
        </div>
      `;
    })
    .join("");
}

function renderProbChart(data) {
  const canvas = document.getElementById("analyzeProbChart");
  if (!canvas) return;
  const theme = getChartTheme();
  const labels = Object.keys(data.probabilities || {});
  const values = Object.values(data.probabilities || {});
  const colors = labels.map((emo) => getEmotionColor(emo));

  if (analyzeProbChart) analyzeProbChart.destroy();
  analyzeProbChart = new Chart(canvas.getContext("2d"), {
    type: "bar",
    data: {
      labels,
      datasets: [
        {
          label: "Probability (%)",
          data: values,
          backgroundColor: colors,
          borderRadius: 6,
          barThickness: 20,
        },
      ],
    },
    options: {
      indexAxis: "y",
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          backgroundColor: theme.tooltipBg,
          cornerRadius: 8,
          callbacks: {
            label: (context) => ` ${context.parsed.x.toFixed(2)}%`,
          },
        },
      },
      scales: {
        x: {
          beginAtZero: true,
          max: 100,
          grid: { color: theme.gridColor },
          ticks: { color: theme.tickColor, callback: (v) => `${v}%` },
        },
        y: {
          grid: { display: false },
          ticks: { color: theme.tickColor },
        },
      },
    },
  });
}
