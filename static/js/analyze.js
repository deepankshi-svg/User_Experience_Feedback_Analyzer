/* Individual Feedback Analysis page logic */

let analyzeProbChart = null;

document.addEventListener("DOMContentLoaded", () => {
  const form = document.getElementById("analyzeForm");
  const input = document.getElementById("feedbackInput");
  const charCount = document.getElementById("charCount");
  const clearBtn = document.getElementById("clearBtn");
  const analyzeBtn = document.getElementById("analyzeBtn");
  const analyzeBtnText = document.getElementById("analyzeBtnText");
  const errorBox = document.getElementById("analyzeError");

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

      renderAnalysisResult(data);
      showToast("Feedback analyzed and saved to History!", "success");
    } catch (err) {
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

  const detectedContainer = document.getElementById("detectedEmotionsList");
  detectedContainer.innerHTML = (data.detected_emotions || [])
    .map((emo) => emotionBadgeHtml(emo))
    .join("");

  const fallbackNote = document.getElementById("fallbackNote");
  if (data.below_threshold_fallback) {
    fallbackNote.classList.remove("hidden");
  } else {
    fallbackNote.classList.add("hidden");
  }

  const featuresContainer = document.getElementById("detectedFeaturesList");
  featuresContainer.innerHTML = (data.features || [])
    .map((feat) => featureBadgeHtml(feat))
    .join("");

  document.getElementById("savedNote").textContent =
    `Saved to SQLite history as Record #${data.id}. Dashboard and History are updated automatically.`;

  // Render Chart.js horizontal bar chart
  const labels = Object.keys(data.probabilities || {});
  const values = Object.values(data.probabilities || {});
  const colors = labels.map((emo) => getEmotionColor(emo));

  const ctx = document.getElementById("analyzeProbChart").getContext("2d");
  if (analyzeProbChart) analyzeProbChart.destroy();

  analyzeProbChart = new Chart(ctx, {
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
          callbacks: {
            label: (context) => ` ${context.parsed.x.toFixed(2)}%`,
          },
        },
      },
      scales: {
        x: {
          beginAtZero: true,
          max: 100,
          grid: { color: "#eef2f7" },
          ticks: { callback: (v) => `${v}%` },
        },
        y: {
          grid: { display: false },
        },
      },
    },
  });

  // Render progress bars with thresholds
  const thresholds = data.thresholds || {};
  const barsHtml = labels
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
          <strong style="text-align:right;font-size:0.84rem;">${pct.toFixed(1)}%</strong>
          <div class="prob-threshold" title="Tuned validation threshold">
            ${passed ? '<span style="color:#059669;font-weight:700;">&#10003;</span> ' : ""}≥ ${thPct}%
          </div>
        </div>
      `;
    })
    .join("");
  document.getElementById("probBarsList").innerHTML = barsHtml;

  // Render Feature-to-Emotion mapping cards
  const mappings = data.feature_emotions || [];
  const mappingsHtml = mappings
    .map((item) => {
      const keywords = (item.matched_keywords || []).length
        ? `Matched keywords: ${item.matched_keywords.map(escapeHtml).join(", ")}`
        : "No specific feature keyword matched";
      const clauseText = item.clause
        ? `<div class="issue-example" style="margin-top:8px;">"${escapeHtml(item.clause)}"</div>`
        : "";
      const scopeLabel =
        item.scope === "clause" ? "Clause-level emotion match" : "Overall feedback emotion";
      return `
        <div class="feature-map-card">
          <div class="fm-header">
            <span class="fm-name">${escapeHtml(item.feature)}</span>
            ${emotionBadgeHtml(item.emotion)}
          </div>
          <div class="muted" style="font-size:0.78rem;">
            Confidence: <strong>${Number(item.probability).toFixed(1)}%</strong> &bull; ${scopeLabel}
          </div>
          <div class="fm-meta">${keywords}</div>
          ${clauseText}
        </div>
      `;
    })
    .join("");
  document.getElementById("featureMappingsGrid").innerHTML = mappingsHtml;
}
