/* Dashboard page logic */

let dashDoughnutChart = null;
let dashTrendsController = null;
let lastDashboardData = null;

document.addEventListener("DOMContentLoaded", () => {
  dashTrendsController = createEmotionTrendsController({
    canvasId: "dashTrendsChart",
    emptyStateId: "dashTrendsEmpty",
    wrapId: "dashTrendsWrap",
    pillsContainerId: "dashTrendPills",
    startDateId: "dashTrendStart",
    endDateId: "dashTrendEnd",
    rangeNoteId: "dashTrendsNote",
    applyBtnId: "dashTrendApply",
    resetBtnId: "dashTrendReset",
    selectAllBtnId: "dashTrendSelectAll",
    clearAllBtnId: "dashTrendClearAll",
  });

  loadDashboard();

  document.getElementById("refreshDashboardBtn")?.addEventListener("click", () => {
    loadDashboard(true);
  });

  window.addEventListener("ux:themechange", () => {
    if (lastDashboardData) renderDoughnutChart(lastDashboardData);
  });
});

async function loadDashboard(showFeedback = false) {
  const loadingEl = document.getElementById("dashboardLoading");
  const emptyEl = document.getElementById("dashboardEmpty");
  const contentEl = document.getElementById("dashboardContent");

  loadingEl?.classList.remove("hidden");
  emptyEl?.classList.add("hidden");
  contentEl?.classList.add("hidden");

  try {
    const startVal = document.getElementById("dashTrendStart")?.value || "";
    const endVal = document.getElementById("dashTrendEnd")?.value || "";
    const params = new URLSearchParams();
    if (startVal) params.set("start_date", startVal);
    if (endVal) params.set("end_date", endVal);

    const res = await fetch(`/api/dashboard?${params.toString()}`);
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "Failed to load dashboard.");

    loadingEl?.classList.add("hidden");
    if (!data.total_feedback) {
      emptyEl?.classList.remove("hidden");
      return;
    }

    lastDashboardData = data;
    contentEl?.classList.remove("hidden");
    renderDashboard(data);
    if (showFeedback) showToast("Dashboard refreshed with latest data!", "success");
  } catch (err) {
    loadingEl?.classList.add("hidden");
    emptyEl?.classList.remove("hidden");
    showToast(err.message || "Error loading dashboard", "error");
  }
}

function renderDashboard(data) {
  const sp = data.sentiment_percentages || { positive: 0, negative: 0, neutral: 0 };

  document.getElementById("kpiTotal").textContent = data.total_feedback;
  document.getElementById("kpiSources").textContent =
    `${data.total_single_analyses} single • ${data.total_csv_uploads} CSV`;

  document.getElementById("kpiPositive").textContent = data.positive_count;
  document.getElementById("kpiPositivePct").textContent = `${sp.positive.toFixed(1)}% share (Joy, Trust)`;
  document.getElementById("kpiPositiveBar").style.width = `${Math.min(sp.positive, 100)}%`;

  document.getElementById("kpiNegative").textContent = data.negative_count;
  document.getElementById("kpiNegativePct").textContent = `${sp.negative.toFixed(1)}% share (Sad, Anger, etc.)`;
  document.getElementById("kpiNegativeBar").style.width = `${Math.min(sp.negative, 100)}%`;

  document.getElementById("kpiNeutral").textContent = data.neutral_count;
  document.getElementById("kpiNeutralPct").textContent = `${sp.neutral.toFixed(1)}% share (Neutral, etc.)`;
  document.getElementById("kpiNeutralBar").style.width = `${Math.min(sp.neutral, 100)}%`;

  const topEmo = data.top_emotion || "N/A";
  const topPct = Number(data.emotion_percentages?.[topEmo] || 0);
  const topCnt = data.emotion_counts?.[topEmo] || 0;
  document.getElementById("kpiTopEmotion").textContent = topEmo;
  document.getElementById("kpiTopEmotionMeta").textContent =
    `${topCnt} mention${topCnt === 1 ? "" : "s"} (${topPct.toFixed(1)}% of all)`;
  document.getElementById("kpiTopEmotionBar").style.width = `${Math.min(topPct, 100)}%`;

  // Update interactive Emotion Trends Line Graph
  dashTrendsController?.updateFromData(data.trends);

  // Render doughnut + horizontal distribution bars
  renderDoughnutChart(data);

  const emotions = data.emotions || Object.keys(data.emotion_counts || {});
  const sortedEmotions = [...emotions].sort(
    (a, b) => (data.emotion_counts[b] || 0) - (data.emotion_counts[a] || 0)
  );
  const distBarsEl = document.getElementById("dashDistBars");
  if (distBarsEl) {
    distBarsEl.innerHTML = sortedEmotions
      .map((emo) => {
        const cnt = data.emotion_counts[emo] || 0;
        const pct = Number(data.emotion_percentages[emo] || 0);
        return `
          <div class="dist-bar-item">
            <div>${emotionBadgeHtml(emo)}</div>
            <div class="prob-bar-track">
              <div class="prob-bar-fill" style="width:${Math.min(pct, 100)}%;background:${getEmotionColor(emo)};"></div>
            </div>
            <div class="dist-bar-meta">${pct.toFixed(1)}% (${cnt})</div>
          </div>
        `;
      })
      .join("");
  }

  // Recent Feedback Activity
  const recentEl = document.getElementById("dashRecentActivity");
  const recent = data.recent_activity || [];
  if (recentEl) {
    if (!recent.length) {
      recentEl.innerHTML = `<div class="muted">No recent activity yet.</div>`;
    } else {
      recentEl.innerHTML = recent
        .map(
          (rec) => `
            <div class="activity-item">
              <div style="min-width:0;flex:1;">
                <div class="activity-text">${escapeHtml(rec.feedback_text)}</div>
                <div class="activity-meta">
                  ${emotionBadgeHtml(rec.primary_emotion)}
                  <span class="badge badge-source">${escapeHtml(rec.source)}</span>
                  <span>${escapeHtml(rec.created_at)}</span>
                </div>
              </div>
              <strong style="font-size:0.84rem;color:var(--primary);white-space:nowrap;">${Number(rec.primary_probability).toFixed(0)}%</strong>
            </div>
          `
        )
        .join("");
    }
  }

  // Top UX Issues
  const issues = (data.frequent_issues || []).slice(0, 3);
  const issuesEl = document.getElementById("dashIssuesList");
  if (issuesEl) {
    if (!issues.length) {
      issuesEl.innerHTML = `<div class="muted" style="padding:12px 0;">No recurring negative UX issues detected in the analyzed feedback yet.</div>`;
    } else {
      issuesEl.innerHTML = issues
        .map(
          (issue) => `
            <div class="issue-item">
              <div class="issue-item-top">
                <div class="flex-row">
                  ${featureBadgeHtml(issue.feature)}
                  ${emotionBadgeHtml(issue.dominant_emotion)}
                </div>
                ${priorityBadgeHtml(issue.priority)}
              </div>
              <p>${escapeHtml(issue.summary)}</p>
              <div class="muted" style="font-size:0.74rem;margin-top:6px;">
                ${issue.negative_count}/${issue.total_mentions} negative mentions (${issue.negative_rate}%)
              </div>
            </div>
          `
        )
        .join("");
    }
  }

  // Recommended Improvements
  const suggestions = (data.suggestions || []).slice(0, 3);
  const suggEl = document.getElementById("dashSuggestionsList");
  if (suggEl) {
    suggEl.innerHTML = suggestions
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
          </div>
        `
      )
      .join("");
  }
}

function renderDoughnutChart(data) {
  const canvas = document.getElementById("dashDoughnutChart");
  if (!canvas) return;
  const theme = getChartTheme();
  const emotions = data.emotions || Object.keys(data.emotion_counts || {});
  const nonZero = emotions
    .map((e) => ({ emotion: e, count: data.emotion_counts[e] || 0, color: getEmotionColor(e) }))
    .filter((item) => item.count > 0);

  if (dashDoughnutChart) dashDoughnutChart.destroy();
  dashDoughnutChart = new Chart(canvas.getContext("2d"), {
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
      cutout: "66%",
      plugins: {
        legend: {
          display: false,
        },
        tooltip: {
          backgroundColor: theme.tooltipBg,
          titleColor: theme.tooltipText,
          bodyColor: theme.tooltipText,
          padding: 10,
          cornerRadius: 8,
        },
      },
    },
  });
}
