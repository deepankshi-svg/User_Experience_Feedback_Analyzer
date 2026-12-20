/* Emotion Analytics page logic */

let emotionBarChart = null;
let emotionDoughnutChart = null;
let featureEmotionChart = null;
let analyticsTrendsController = null;
let lastAnalyticsData = null;

document.addEventListener("DOMContentLoaded", () => {
  analyticsTrendsController = createEmotionTrendsController({
    canvasId: "analyticsTrendsChart",
    emptyStateId: "analyticsTrendsEmpty",
    wrapId: "analyticsTrendsWrap",
    pillsContainerId: "analyticsTrendPills",
    startDateId: "analyticsTrendStart",
    endDateId: "analyticsTrendEnd",
    rangeNoteId: "analyticsTrendsNote",
    applyBtnId: "analyticsTrendApply",
    resetBtnId: "analyticsTrendReset",
    selectAllBtnId: "analyticsTrendSelectAll",
    clearAllBtnId: "analyticsTrendClearAll",
  });

  loadAnalytics();

  document.getElementById("refreshAnalyticsBtn")?.addEventListener("click", () => {
    loadAnalytics(true);
  });

  window.addEventListener("ux:themechange", () => {
    if (lastAnalyticsData) renderAnalyticsCharts(lastAnalyticsData);
  });
});

async function loadAnalytics(showFeedback = false) {
  const loadingEl = document.getElementById("analyticsLoading");
  const emptyEl = document.getElementById("analyticsEmpty");
  const contentEl = document.getElementById("analyticsContent");

  loadingEl?.classList.remove("hidden");
  emptyEl?.classList.add("hidden");
  contentEl?.classList.add("hidden");

  try {
    const res = await fetch("/api/dashboard");
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "Failed to load analytics.");

    loadingEl?.classList.add("hidden");
    if (!data.total_feedback) {
      emptyEl?.classList.remove("hidden");
      return;
    }

    lastAnalyticsData = data;
    contentEl?.classList.remove("hidden");
    renderAnalytics(data);
    if (showFeedback) showToast("Analytics refreshed!", "success");
  } catch (err) {
    loadingEl?.classList.add("hidden");
    emptyEl?.classList.remove("hidden");
    showToast(err.message || "Error loading analytics", "error");
  }
}

function renderAnalytics(data) {
  analyticsTrendsController?.updateFromData(data.trends);
  renderAnalyticsCharts(data);

  const emotions = data.emotions || Object.keys(data.emotion_counts || {});
  const sorted = [...emotions].sort(
    (a, b) => (data.emotion_counts[b] || 0) - (data.emotion_counts[a] || 0)
  );

  // Percentage tiles ranked descending
  document.getElementById("emotionPctGrid").innerHTML = sorted
    .map((emo, idx) => {
      const pct = Number(data.emotion_percentages[emo] || 0).toFixed(1);
      const cnt = data.emotion_counts[emo] || 0;
      return `
        <div class="pct-tile">
          <div style="display:flex;justify-content:space-between;align-items:center;">
            ${emotionBadgeHtml(emo)}
            <span class="muted" style="font-size:0.68rem;">#${idx + 1}</span>
          </div>
          <div class="pct-val">${pct}%</div>
          <div class="pct-cnt">${cnt} mention${cnt === 1 ? "" : "s"}</div>
        </div>
      `;
    })
    .join("");

  // Feedback comparison: single vs CSV
  const sc = data.source_comparison || {
    single: { total: 0, positive: 0, negative: 0, neutral: 0 },
    csv: { total: 0, positive: 0, negative: 0, neutral: 0 },
  };
  const compEl = document.getElementById("sourceComparisonGrid");
  if (compEl) {
    compEl.innerHTML = [
      { key: "single", title: "Individual Analyses", data: sc.single },
      { key: "csv", title: "CSV Batch Uploads", data: sc.csv },
    ]
      .map((item) => {
        const tot = item.data.total || 0;
        const pPct = tot ? ((item.data.positive / tot) * 100).toFixed(1) : 0;
        const nPct = tot ? ((item.data.negative / tot) * 100).toFixed(1) : 0;
        const uPct = tot ? ((item.data.neutral / tot) * 100).toFixed(1) : 0;
        return `
          <div class="comparison-card">
            <h4>
              <span>${item.title}</span>
              <span class="badge badge-feature">${tot} record${tot === 1 ? "" : "s"}</span>
            </h4>
            <div class="stacked-mini-bar">
              <div style="width:${pPct}%;background:var(--positive);" title="Positive ${pPct}%"></div>
              <div style="width:${uPct}%;background:var(--neutral);" title="Neutral/Other ${uPct}%"></div>
              <div style="width:${nPct}%;background:var(--negative);" title="Negative ${nPct}%"></div>
            </div>
            <div style="display:flex;justify-content:space-between;font-size:0.78rem;flex-wrap:wrap;gap:6px;">
              <span style="color:var(--positive-dark);font-weight:600;">Positive: ${item.data.positive} (${pPct}%)</span>
              <span style="color:var(--neutral);font-weight:600;">Neutral: ${item.data.neutral} (${uPct}%)</span>
              <span style="color:var(--negative-dark);font-weight:600;">Negative: ${item.data.negative} (${nPct}%)</span>
            </div>
          </div>
        `;
      })
      .join("");
  }

  // Historical Emotion Analysis Table
  const daily = data.trends?.daily_sentiment || [];
  const histBody = document.getElementById("historicalTableBody");
  if (histBody) {
    if (!daily.length) {
      histBody.innerHTML = `<tr><td colspan="6" style="text-align:center;color:var(--text-muted);padding:20px;">No historical records available.</td></tr>`;
    } else {
      histBody.innerHTML = daily
        .map(
          (row) => `
            <tr>
              <td><strong>${escapeHtml(row.date)}</strong></td>
              <td>${row.total}</td>
              <td><span style="color:var(--positive-dark);font-weight:600;">${row.positive}</span></td>
              <td><span style="color:var(--negative-dark);font-weight:600;">${row.negative}</span></td>
              <td><span style="color:var(--neutral);font-weight:600;">${row.neutral}</span></td>
              <td>${emotionBadgeHtml(row.top_emotion)}</td>
            </tr>
          `
        )
        .join("");
    }
  }

  // Issues & suggestions
  const issues = data.frequent_issues || [];
  const issuesEl = document.getElementById("issuesList");
  if (!issues.length) {
    issuesEl.innerHTML = `<div class="muted" style="padding:12px 0;">No recurring negative UX issues detected yet.</div>`;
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
                <span class="muted" style="font-size:0.75rem;">${issue.negative_count}/${issue.total_mentions} neg (${issue.negative_rate}%)</span>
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
          ${s.affected_count ? `<div class="muted" style="font-size:0.74rem;margin-top:6px;">Affects ${s.affected_count} negative feedback mention(s).</div>` : ""}
        </div>
      `
    )
    .join("");
}

function renderAnalyticsCharts(data) {
  const theme = getChartTheme();
  const emotions = data.emotions || Object.keys(data.emotion_counts || {});
  const counts = emotions.map((e) => data.emotion_counts[e] || 0);
  const colors = emotions.map((e) => getEmotionColor(e));

  // Bar Chart
  const barCtx = document.getElementById("emotionBarChart")?.getContext("2d");
  if (barCtx) {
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
            borderRadius: 7,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { display: false },
          tooltip: { backgroundColor: theme.tooltipBg, cornerRadius: 8 },
        },
        scales: {
          y: {
            beginAtZero: true,
            ticks: { precision: 0, color: theme.tickColor },
            grid: { color: theme.gridColor },
          },
          x: {
            ticks: { color: theme.tickColor },
            grid: { display: false },
          },
        },
      },
    });
  }

  // Doughnut Chart
  const nonZero = emotions
    .map((e, i) => ({ emotion: e, count: counts[i], color: colors[i] }))
    .filter((item) => item.count > 0);
  const doughnutCtx = document.getElementById("emotionDoughnutChart")?.getContext("2d");
  if (doughnutCtx) {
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
            borderColor: theme.surfaceColor,
            hoverOffset: 6,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        cutout: "62%",
        plugins: {
          legend: {
            position: "bottom",
            labels: { color: theme.legendColor, boxWidth: 11, padding: 12, font: { size: 11 } },
          },
          tooltip: { backgroundColor: theme.tooltipBg, cornerRadius: 8 },
        },
      },
    });
  }

  // Feature-wise stacked bar chart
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

  const featCtx = document.getElementById("featureEmotionChart")?.getContext("2d");
  if (featCtx) {
    if (featureEmotionChart) featureEmotionChart.destroy();
    featureEmotionChart = new Chart(featCtx, {
      type: "bar",
      data: { labels: featureLabels, datasets },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: {
            position: "bottom",
            labels: { color: theme.legendColor, boxWidth: 11, padding: 14 },
          },
          tooltip: { backgroundColor: theme.tooltipBg, cornerRadius: 8 },
        },
        scales: {
          x: {
            stacked: true,
            ticks: { color: theme.tickColor },
            grid: { display: false },
          },
          y: {
            stacked: true,
            beginAtZero: true,
            ticks: { precision: 0, color: theme.tickColor },
            grid: { color: theme.gridColor },
          },
        },
      },
    });
  }
}
