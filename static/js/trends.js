/* Reusable interactive "Emotion Trends Over Time" Chart.js module */

function createEmotionTrendsController(options) {
  const {
    canvasId,
    emptyStateId,
    wrapId,
    pillsContainerId,
    startDateId,
    endDateId,
    rangeNoteId,
    applyBtnId,
    resetBtnId,
    selectAllBtnId,
    clearAllBtnId,
  } = options;

  let chart = null;
  let lastTrendsData = null;
  let selectedEmotions = new Set(CORE_TREND_EMOTIONS);
  let showNeutral = false;

  const canvasEl = document.getElementById(canvasId);
  const emptyEl = document.getElementById(emptyStateId);
  const wrapEl = document.getElementById(wrapId);
  const pillsEl = document.getElementById(pillsContainerId);
  const startInput = document.getElementById(startDateId);
  const endInput = document.getElementById(endDateId);
  const rangeNoteEl = document.getElementById(rangeNoteId);

  function renderPills() {
    if (!pillsEl) return;
    const allEmotions = [...CORE_TREND_EMOTIONS, "Neutral"];
    pillsEl.innerHTML = allEmotions
      .map((emo) => {
        const isActive = emo === "Neutral" ? showNeutral : selectedEmotions.has(emo);
        const color = getEmotionColor(emo);
        return `
          <button
            type="button"
            class="emo-toggle-pill ${isActive ? "active" : ""}"
            data-emotion="${emo}"
            style="--pill-color:${color};"
          >
            <span class="dot"></span>
            ${emo}
          </button>
        `;
      })
      .join("");

    pillsEl.querySelectorAll(".emo-toggle-pill").forEach((btn) => {
      btn.addEventListener("click", () => {
        const emo = btn.dataset.emotion;
        if (emo === "Neutral") {
          showNeutral = !showNeutral;
        } else if (selectedEmotions.has(emo)) {
          selectedEmotions.delete(emo);
        } else {
          selectedEmotions.add(emo);
        }
        renderPills();
        if (lastTrendsData) renderChart(lastTrendsData);
      });
    });
  }

  function formatDisplayDate(iso) {
    const parts = String(iso).split("-");
    if (parts.length !== 3) return iso;
    const d = new Date(Number(parts[0]), Number(parts[1]) - 1, Number(parts[2]));
    return d.toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" });
  }

  function renderChart(trends) {
    lastTrendsData = trends;
    if (!canvasEl || !wrapEl || !emptyEl) return;

    const dates = trends?.dates || [];
    const activeEmotions = [
      ...CORE_TREND_EMOTIONS.filter((e) => selectedEmotions.has(e)),
      ...(showNeutral ? ["Neutral"] : []),
    ];

    if (rangeNoteEl) {
      if (!dates.length) {
        rangeNoteEl.textContent = trends?.min_date
          ? `No records in selected date range (available: ${trends.min_date} to ${trends.max_date}).`
          : "No timestamped feedback records yet.";
      } else if (dates.length === 1) {
        rangeNoteEl.textContent = `${trends.total_in_range} record(s) on ${dates[0]} • Add feedback on more dates to expand the timeline.`;
      } else {
        rangeNoteEl.textContent = `Showing ${trends.total_in_range} real record(s) across ${dates.length} date(s): ${dates[0]} to ${dates[dates.length - 1]}`;
      }
    }

    if (!dates.length || !activeEmotions.length) {
      wrapEl.classList.add("hidden");
      emptyEl.classList.remove("hidden");
      const titleEl = emptyEl.querySelector("h3");
      const descEl = emptyEl.querySelector("p");
      if (!dates.length) {
        if (titleEl) titleEl.textContent = "No Historical Trend Data Available";
        if (descEl) {
          descEl.textContent = trends?.min_date
            ? `No feedback records match the selected dates. Your real database records span from ${trends.min_date} to ${trends.max_date}.`
            : "Analyze individual feedback or upload a CSV file to start tracking real emotion trends over time. No fake data is generated.";
        }
      } else {
        if (titleEl) titleEl.textContent = "Select at Least One Emotion";
        if (descEl) descEl.textContent = "Click one or more emotion pills above to display them on the line graph.";
      }
      if (chart) {
        chart.destroy();
        chart = null;
      }
      return;
    }

    emptyEl.classList.add("hidden");
    wrapEl.classList.remove("hidden");

    const theme = getChartTheme();
    const dailyTotals = trends.daily_totals || [];

    const datasets = activeEmotions.map((emo) => {
      const color = getEmotionColor(emo);
      return {
        label: emo,
        data: (trends.series && trends.series[emo]) || [],
        borderColor: color,
        backgroundColor: color + "22",
        borderWidth: 2.5,
        pointRadius: dates.length <= 5 ? 5.5 : 3.5,
        pointHoverRadius: 7,
        pointBackgroundColor: theme.surfaceColor,
        pointBorderColor: color,
        pointBorderWidth: 2.2,
        tension: 0.28,
        fill: activeEmotions.length === 1,
      };
    });

    const ctx = canvasEl.getContext("2d");
    if (chart) chart.destroy();

    chart = new Chart(ctx, {
      type: "line",
      data: {
        labels: dates.map(formatDisplayDate),
        datasets,
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        interaction: {
          mode: "index",
          intersect: false,
        },
        plugins: {
          legend: {
            position: "bottom",
            labels: {
              color: theme.legendColor,
              usePointStyle: true,
              pointStyle: "circle",
              boxWidth: 9,
              padding: 14,
              font: { size: 11, weight: "600" },
            },
          },
          tooltip: {
            backgroundColor: theme.tooltipBg,
            titleColor: theme.tooltipText,
            bodyColor: theme.tooltipText,
            padding: 12,
            cornerRadius: 10,
            callbacks: {
              title: (items) => {
                const idx = items[0]?.dataIndex ?? 0;
                const tot = dailyTotals[idx] ?? 0;
                return `${items[0]?.label || ""} (${tot} record${tot === 1 ? "" : "s"})`;
              },
              label: (ctx) => ` ${ctx.dataset.label}: ${ctx.parsed.y} mention${ctx.parsed.y === 1 ? "" : "s"}`,
            },
          },
        },
        scales: {
          x: {
            title: {
              display: true,
              text: "Date",
              color: theme.tickColor,
              font: { size: 11, weight: "600" },
            },
            ticks: { color: theme.tickColor, font: { size: 11 } },
            grid: { color: theme.gridColor, drawBorder: false },
          },
          y: {
            beginAtZero: true,
            title: {
              display: true,
              text: "Emotion Mentions",
              color: theme.tickColor,
              font: { size: 11, weight: "600" },
            },
            ticks: {
              color: theme.tickColor,
              precision: 0,
              stepSize: 1,
              font: { size: 11 },
            },
            grid: { color: theme.gridColor },
          },
        },
      },
    });
  }

  async function fetchTrends() {
    const params = new URLSearchParams();
    if (startInput?.value) params.set("start_date", startInput.value);
    if (endInput?.value) params.set("end_date", endInput.value);

    try {
      const res = await fetch(`/api/trends?${params.toString()}`);
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Failed to load emotion trends.");
      renderChart(data);
    } catch (err) {
      showToast(err.message || "Error loading emotion trends", "error");
    }
  }

  // Bind controls
  renderPills();

  document.getElementById(applyBtnId)?.addEventListener("click", fetchTrends);
  startInput?.addEventListener("change", fetchTrends);
  endInput?.addEventListener("change", fetchTrends);

  document.getElementById(resetBtnId)?.addEventListener("click", () => {
    if (startInput) startInput.value = "";
    if (endInput) endInput.value = "";
    fetchTrends();
  });

  document.getElementById(selectAllBtnId)?.addEventListener("click", () => {
    selectedEmotions = new Set(CORE_TREND_EMOTIONS);
    renderPills();
    if (lastTrendsData) renderChart(lastTrendsData);
  });

  document.getElementById(clearAllBtnId)?.addEventListener("click", () => {
    selectedEmotions.clear();
    showNeutral = false;
    renderPills();
    if (lastTrendsData) renderChart(lastTrendsData);
  });

  // Preset buttons inside same container (optional)
  document.querySelectorAll(`[data-trend-preset="${canvasId}"]`).forEach((btn) => {
    btn.addEventListener("click", () => {
      const days = btn.dataset.days;
      if (!days || days === "all") {
        if (startInput) startInput.value = "";
        if (endInput) endInput.value = "";
      } else {
        const end = new Date();
        const start = new Date();
        start.setDate(end.getDate() - Number(days) + 1);
        const fmt = (d) => d.toISOString().slice(0, 10);
        if (startInput) startInput.value = fmt(start);
        if (endInput) endInput.value = fmt(end);
      }
      fetchTrends();
    });
  });

  window.addEventListener("ux:themechange", () => {
    if (lastTrendsData) renderChart(lastTrendsData);
  });

  return {
    updateFromData: renderChart,
    refresh: fetchTrends,
  };
}
