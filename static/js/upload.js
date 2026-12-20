/* CSV Upload & Batch Analysis page logic (with upload progress bar) */

let selectedFile = null;
let lastBatchRows = [];
let lastBatchCounts = null;
let batchEmotionChart = null;

document.addEventListener("DOMContentLoaded", () => {
  const dropzone = document.getElementById("dropzone");
  const browseFileBtn = document.getElementById("browseFileBtn");
  const fileInput = document.getElementById("csvFileInput");
  const fileSelectedBar = document.getElementById("fileSelectedBar");
  const selectedFileName = document.getElementById("selectedFileName");
  const selectedFileMeta = document.getElementById("selectedFileMeta");
  const columnPickerWrap = document.getElementById("columnPickerWrap");
  const textColumnSelect = document.getElementById("textColumnSelect");
  const removeFileBtn = document.getElementById("removeFileBtn");
  const uploadAnalyzeBtn = document.getElementById("uploadAnalyzeBtn");
  const uploadBtnText = document.getElementById("uploadBtnText");
  const errorBox = document.getElementById("uploadError");
  const successBox = document.getElementById("uploadSuccess");
  const batchSearchInput = document.getElementById("batchSearchInput");
  const progressWrap = document.getElementById("uploadProgressWrap");
  const progressLabel = document.getElementById("uploadProgressLabel");
  const progressPct = document.getElementById("uploadProgressPct");
  const progressFill = document.getElementById("uploadProgressFill");

  function showError(msg) {
    errorBox.textContent = msg;
    errorBox.classList.remove("hidden");
    successBox.classList.add("hidden");
  }

  function clearAlerts() {
    errorBox.classList.add("hidden");
    successBox.classList.add("hidden");
  }

  function resetSelection() {
    selectedFile = null;
    fileInput.value = "";
    fileSelectedBar.classList.add("hidden");
    columnPickerWrap.classList.add("hidden");
    progressWrap.classList.add("hidden");
    textColumnSelect.innerHTML = "";
    clearAlerts();
  }

  browseFileBtn?.addEventListener("click", (e) => {
    e.stopPropagation();
    fileInput.click();
  });

  dropzone.addEventListener("click", () => fileInput.click());
  dropzone.addEventListener("keydown", (e) => {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      fileInput.click();
    }
  });

  ["dragenter", "dragover"].forEach((evt) => {
    dropzone.addEventListener(evt, (e) => {
      e.preventDefault();
      dropzone.classList.add("dragover");
    });
  });

  ["dragleave", "drop"].forEach((evt) => {
    dropzone.addEventListener(evt, (e) => {
      e.preventDefault();
      dropzone.classList.remove("dragover");
    });
  });

  dropzone.addEventListener("drop", (e) => {
    const file = e.dataTransfer?.files?.[0];
    if (file) handleFileSelection(file);
  });

  fileInput.addEventListener("change", () => {
    const file = fileInput.files?.[0];
    if (file) handleFileSelection(file);
  });

  removeFileBtn.addEventListener("click", resetSelection);

  window.addEventListener("ux:themechange", () => {
    if (lastBatchCounts) renderBatchChart(lastBatchCounts);
  });

  async function handleFileSelection(file) {
    clearAlerts();
    if (!file.name.toLowerCase().endsWith(".csv")) {
      showError("Invalid file type. Please choose a .csv file.");
      return;
    }
    if (file.size === 0) {
      showError("The selected CSV file is empty.");
      return;
    }
    if (file.size > 5 * 1024 * 1024) {
      showError("File exceeds the 5 MB upload limit.");
      return;
    }

    selectedFile = file;
    selectedFileName.textContent = file.name;
    selectedFileMeta.textContent = `${(file.size / 1024).toFixed(1)} KB — inspecting columns...`;
    fileSelectedBar.classList.remove("hidden");

    const formData = new FormData();
    formData.append("file", file);

    try {
      const res = await fetch("/api/upload/preview", { method: "POST", body: formData });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Could not preview CSV columns.");

      selectedFileMeta.textContent = `${data.row_count} rows • ${data.columns.length} column(s) • Auto-detected: "${data.suggested_column}"`;
      textColumnSelect.innerHTML = data.columns
        .map(
          (col) =>
            `<option value="${escapeHtml(col)}" ${col === data.suggested_column ? "selected" : ""}>${escapeHtml(col)}</option>`
        )
        .join("");
      columnPickerWrap.classList.remove("hidden");
    } catch (err) {
      showError(err.message);
      resetSelection();
    }
  }

  uploadAnalyzeBtn.addEventListener("click", () => {
    if (!selectedFile) return;
    clearAlerts();

    uploadAnalyzeBtn.disabled = true;
    uploadBtnText.innerHTML = `<span class="spinner"></span> Analyzing...`;
    progressWrap.classList.remove("hidden");
    progressFill.classList.remove("indeterminate");
    progressFill.style.width = "0%";
    progressLabel.textContent = "Uploading CSV file...";
    progressPct.textContent = "0%";

    const formData = new FormData();
    formData.append("file", selectedFile);
    if (textColumnSelect.value) {
      formData.append("text_column", textColumnSelect.value);
    }

    const xhr = new XMLHttpRequest();
    xhr.open("POST", "/api/upload", true);

    xhr.upload.onprogress = (e) => {
      if (e.lengthComputable) {
        const pct = Math.round((e.loaded / e.total) * 100);
        progressFill.style.width = `${pct}%`;
        progressPct.textContent = `${pct}%`;
        if (pct >= 100) {
          progressLabel.textContent = "Running ML emotion analysis on feedback rows...";
          progressPct.textContent = "Processing";
          progressFill.classList.add("indeterminate");
        }
      }
    };

    xhr.onload = () => {
      uploadAnalyzeBtn.disabled = false;
      uploadBtnText.textContent = "Analyze CSV";
      progressFill.classList.remove("indeterminate");

      let data = {};
      try {
        data = JSON.parse(xhr.responseText || "{}");
      } catch (e) {
        data = { error: "Unexpected response from server." };
      }

      if (xhr.status >= 200 && xhr.status < 300) {
        progressFill.style.width = "100%";
        progressLabel.textContent = `Completed — ${data.total_analyzed} record(s) analyzed`;
        progressPct.textContent = "100%";
        successBox.innerHTML = `Analyzed <strong>${data.total_analyzed}</strong> feedback rows from <code>${escapeHtml(data.filename)}</code> (column: <code>${escapeHtml(data.text_column)}</code>) and saved them to History.`;
        successBox.classList.remove("hidden");
        renderBatchResults(data);
        showToast(`Analyzed ${data.total_analyzed} rows successfully!`, "success");
      } else {
        progressWrap.classList.add("hidden");
        showError(data.error || "CSV analysis failed.");
        showToast("CSV upload failed", "error");
      }
    };

    xhr.onerror = () => {
      uploadAnalyzeBtn.disabled = false;
      uploadBtnText.textContent = "Analyze CSV";
      progressWrap.classList.add("hidden");
      showError("Network error occurred while uploading the CSV file.");
      showToast("CSV upload failed", "error");
    };

    xhr.send(formData);
  });

  batchSearchInput.addEventListener("input", () => {
    const q = batchSearchInput.value.trim().toLowerCase();
    const filtered = !q
      ? lastBatchRows
      : lastBatchRows.filter(
          (r) =>
            r.feedback_text.toLowerCase().includes(q) ||
            r.primary_emotion.toLowerCase().includes(q) ||
            r.features.some((f) => f.toLowerCase().includes(q))
        );
    renderBatchTable(filtered);
  });
});

function renderBatchResults(data) {
  document.getElementById("uploadResultsSection").classList.remove("hidden");
  document.getElementById("batchTotal").textContent = data.total_analyzed;
  document.getElementById("batchSkipped").textContent = `${data.skipped_empty} empty row(s) skipped`;
  document.getElementById("batchTopEmotion").textContent = data.summary.top_emotion;
  document.getElementById("batchTopFeature").textContent = data.summary.top_feature;
  document.getElementById("batchSentimentSplit").textContent =
    `${data.summary.positive_count} / ${data.summary.negative_count} / ${data.summary.neutral_count}`;

  document.getElementById("downloadCsvBtn").href = data.download_url;

  lastBatchRows = data.results || [];
  lastBatchCounts = data.summary.emotion_counts || {};
  renderBatchTable(lastBatchRows);
  renderBatchChart(lastBatchCounts);
}

function renderBatchChart(emotionCounts) {
  const canvas = document.getElementById("batchEmotionChart");
  if (!canvas) return;
  const theme = getChartTheme();
  const labels = Object.keys(emotionCounts);
  const values = Object.values(emotionCounts);
  const colors = labels.map((e) => getEmotionColor(e));

  if (batchEmotionChart) batchEmotionChart.destroy();
  batchEmotionChart = new Chart(canvas.getContext("2d"), {
    type: "bar",
    data: {
      labels,
      datasets: [
        {
          label: "Detected Emotion Count",
          data: values,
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
        y: { beginAtZero: true, ticks: { precision: 0, color: theme.tickColor }, grid: { color: theme.gridColor } },
        x: { ticks: { color: theme.tickColor }, grid: { display: false } },
      },
    },
  });
}

function renderBatchTable(rows) {
  const tbody = document.getElementById("batchResultsBody");
  if (!rows.length) {
    tbody.innerHTML = `<tr><td colspan="6" style="text-align:center;color:var(--text-muted);padding:24px;">No rows match your search.</td></tr>`;
    return;
  }

  tbody.innerHTML = rows
    .map((row) => {
      const emoBadges = (row.detected_emotions || []).map(emotionBadgeHtml).join(" ");
      const featMap = (row.feature_emotions || [])
        .map(
          (fe) =>
            `<span class="badge badge-feature" style="margin:2px 2px 2px 0;">${escapeHtml(fe.feature)}: ${escapeHtml(fe.emotion)}</span>`
        )
        .join("");

      return `
        <tr>
          <td>${row.row}</td>
          <td class="text-clip">${escapeHtml(row.feedback_text)}</td>
          <td>${emotionBadgeHtml(row.primary_emotion)}</td>
          <td><strong>${Number(row.primary_probability).toFixed(1)}%</strong></td>
          <td>${emoBadges}</td>
          <td>${featMap}</td>
        </tr>
      `;
    })
    .join("");
}
