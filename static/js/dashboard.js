/* Analytics Dashboard page logic */

let emotionBarChart = null;
let emotionDoughnutChart = null;
let featureEmotionChart = null;

document.addEventListener("DOMContentLoaded", () => {
  loadDashboard();
  document.getElementById("refreshDashboardBtn").addEventListener("click", () => {
    loadDashboard(true);
  });
});

async function loadDashboard(showFeedback = false) {
  const loadingEl = document.getElementById("dashboardLoading");
  const emptyEl = document.getElementById("dashboardEmpty");
  const contentEl = document.getElementById("dashboardContent");

  loadingEl.classList.remove("hidden");
  emptyEl.classList.add("hidden");
  contentEl.classList.add("hidden");

  try {
    const res = await fetch("/api/dashboard");
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "Failed to load dashboard.");

    loadingEl.classList.add("hidden");
    if (data.total_feedback === 0) {
      emptyEl.classList.remove("hidden");
      return;
    }

    contentEl.classList.remove("hidden");
    renderDashboard(data);
    if (showFeedback) showToast("Dashboard refreshed!", "success");
  } catch (err) {
    loadingEl.classList.add("hidden");
    emptyEl.classList.remove("hidden");
    showToast(err.message || "Error loading dashboard", "error");
  }
}

function renderDashboard(data) {
  // KPI cards
  document.getElementById("kpiTotal").textContent = data.total_feedback;
  document.getElementById("kpiSources").textContent =
    `${data.total_single_analyses} single • ${data.total_csv_uploads} CSV`;
  document.getElementById("kpiTopEmotion").textContent = data.top_emotion;
  document.getElementById("kpiPositiveNegative").textContent =
    `${data.positive_count} positive • ${data.negative_count} negative`;
  document.getElementById("kpiTopFeature").textContent = data.top_feature;
  document.getElementById("kpiMultiFeature").textContent =
    `${data.multi_feature_count} multi-feature comments`;

  const negRate = data.total_feedback
    ? ((data.negative_count / data.total_feedback) * 100).toFixed(1)
    : "0.0";
  document.getElementById("kpiNegativeRate").textContent = `${negRate}%`;

  const emotions = data.emotions || Object.keys(data.emotion_counts || {});
  const counts = emotions.map((e) => data.emotion_counts[e] || 0);
  const colors = emotions.map((e) => getEmotionColor(e));

  // Emotion Bar Chart
  const barCtx = document.getElementById("emotionBarChart").getContext("2d");
  if (emotionBarChart) emotionBarChart.destroy();
  emotionBarChart = new Chart(barCtx, {
    type: "bar",
    data: {
      labels: emotions,
      datasets: [
        {
          label: "Mentions",
          data: counts,
          backgroundColor: colors,
          borderRadius: 6,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: {
        y: { beginAtZero: true, ticks: { precision: 0 }, grid: { color: "#eef2f7" } },
        x: { grid: { display: false } },
      },
    },
  });

  // Emotion Doughnut Chart (hide zero slices for clarity)
  const nonZero = emotions
    .map((e, idx) => ({ emotion: e, count: counts[idx], color: colors[idx] }))
    .filter((item) => item.count > 0);

  const doughnutCtx = document.getElementById("emotionDoughnutChart").getContext("2d");
  if (emotionDoughnutChart) emotionDoughnutChart.destroy();
  emotionDoughnutChart = new Chart(doughnutCtx, {
    type: "doughnut",
    data: {
      labels: nonZero.map((x) => x.emotion),
      datasets: [
        {
          data: nonZero.map((x) => x.count),
          backgroundColor: nonZero.map((x) => x.color),
          borderWidth: 2,
          borderColor: "#ffffff",
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      cutout: "60%",
      plugins: {
        legend: {
          position: "bottom",
          labels: { boxWidth: 12, padding: 12, font: { size: 11 } },
        },
      },
    },
  });

  // Percentage tiles
  document.getElementById("emotionPctGrid").innerHTML = emotions
    .map((emo) => {
      const pct = Number(data.emotion_percentages[emo] || 0).toFixed(1);
      const cnt = data.emotion_counts[emo] || 0;
      return `
        <div class="pct-tile">
          ${emotionBadgeHtml(emo)}
          <div class="pct-val">${pct}%</div>
          <div class="pct-cnt">${cnt} mention${cnt === 1 ? "" : "s"}</div>
        </div>
      `;
    })
    .join("");

  // Feature-wise Emotion Stacked Bar Chart
  const featureMatrix = data.feature_emotion_matrix || {};
  const featureLabels = Object.keys(featureMatrix);
  const datasets = emotions
    .filter((emo) => featureLabels.some((feat) => (featureMatrix[feat][emo] || 0) > 0))
    .map((emo) => ({
      label: emo,
      data: featureLabels.map((feat) => featureMatrix[feat][emo] || 0),
      backgroundColor: getEmotionColor(emo),
      borderRadius: 3,
    }));

  const featCtx = document.getElementById("featureEmotionChart").getContext("2d");
  if (featureEmotionChart) featureEmotionChart.destroy();
  featureEmotionChart = new Chart(featCtx, {
    type: "bar",
    data: {
      labels: featureLabels,
      datasets,
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { position: "bottom", labels: { boxWidth: 12, padding: 14 } },
      },
      scales: {
        x: { stacked: true, grid: { display: false } },
        y: {
          stacked: true,
          beginAtZero: true,
          ticks: { precision: 0 },
          grid: { color: "#eef2f7" },
        },
      },
    },
  });

  // Frequently reported issues
  const issues = data.frequent_issues || [];
  const issuesEl = document.getElementById("issuesList");
  if (!issues.length) {
    issuesEl.innerHTML = `<div class="muted" style="padding:14px 0;">No recurring negative UX issues detected in the analyzed feedback yet.</div>`;
  } else {
    issuesEl.innerHTML = issues
      .map((issue) => {
        const examples = (issue.examples || [])
          .map((ex) => `<div class="issue-example">"${escapeHtml(ex)}"</div>`)
          .join("");
        return `
          <div class="issue-item">
            <div class="issue-item-top">
              <div class="flex-row">
                ${featureBadgeHtml(issue.feature)}
                ${emotionBadgeHtml(issue.dominant_emotion)}
              </div>
              <div class="flex-row">
                <span class="muted" style="font-size:0.78rem;">${issue.negative_count}/${issue.total_mentions} negative (${issue.negative_rate}%)</span>
                ${priorityBadgeHtml(issue.priority)}
              </div>
            </div>
            <p>${escapeHtml(issue.summary)}</p>
            ${examples}
          </div>
        `;
      })
      .join("");
  }

  // Improvement suggestions
  const suggestions = data.suggestions || [];
  document.getElementById("suggestionsList").innerHTML = suggestions
    .map(
      (s) => `
        <div class="issue-item">
          <div class="issue-item-top">
            <div class="flex-row">
              ${featureBadgeHtml(s.feature)}
              ${emotionBadgeHtml(s.dominant_emotion)}
            </div>
            ${priorityBadgeHtml(s.priority)}
          </div>
          <p>${escapeHtml(s.recommendation)}</p>
          ${s.affected_count ? `<div class="muted" style="font-size:0.75rem;margin-top:6px;">Affects ${s.affected_count} negative feedback mention(s).</div>` : ""}
        </div>
      `
    )
    .join("");
}
