/* Feedback History page logic */

let historyDebounce = null;

document.addEventListener("DOMContentLoaded", () => {
  const searchInput = document.getElementById("historySearch");
  const emotionFilter = document.getElementById("emotionFilter");
  const featureFilter = document.getElementById("featureFilter");
  const sourceFilter = document.getElementById("sourceFilter");
  const resetBtn = document.getElementById("resetFiltersBtn");
  const closeModalBtn = document.getElementById("closeModalBtn");
  const modal = document.getElementById("detailModal");

  searchInput.addEventListener("input", () => {
    clearTimeout(historyDebounce);
    historyDebounce = setTimeout(loadHistory, 220);
  });

  [emotionFilter, featureFilter, sourceFilter].forEach((el) => {
    el.addEventListener("change", loadHistory);
  });

  resetBtn.addEventListener("click", () => {
    searchInput.value = "";
    emotionFilter.value = "";
    featureFilter.value = "";
    sourceFilter.value = "";
    loadHistory();
  });

  closeModalBtn.addEventListener("click", () => modal.classList.remove("open"));
  modal.addEventListener("click", (e) => {
    if (e.target === modal) modal.classList.remove("open");
  });

  loadHistory();
});

async function loadHistory() {
  const params = new URLSearchParams({
    search: document.getElementById("historySearch").value.trim(),
    emotion: document.getElementById("emotionFilter").value,
    feature: document.getElementById("featureFilter").value,
    source: document.getElementById("sourceFilter").value,
  });

  const countLabel = document.getElementById("historyCountLabel");
  const emptyEl = document.getElementById("historyEmpty");
  const tableWrap = document.getElementById("historyTableWrap");
  const tbody = document.getElementById("historyTableBody");

  try {
    const res = await fetch(`/api/history?${params.toString()}`);
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "Failed to load history.");

    const records = data.records || [];
    countLabel.textContent = `Showing ${records.length} stored record${records.length === 1 ? "" : "s"}`;

    if (!records.length) {
      emptyEl.classList.remove("hidden");
      tableWrap.classList.add("hidden");
      return;
    }

    emptyEl.classList.add("hidden");
    tableWrap.classList.remove("hidden");

    tbody.innerHTML = records
      .map((rec) => {
        const feats = (rec.features || []).map(featureBadgeHtml).join(" ");
        const truncated =
          rec.feedback_text.length > 110
            ? rec.feedback_text.slice(0, 110) + "..."
            : rec.feedback_text;

        return `
          <tr>
            <td style="white-space:nowrap;font-size:0.8rem;color:#475569;">${escapeHtml(rec.created_at)}</td>
            <td><span class="badge badge-source">${escapeHtml(rec.source)}</span></td>
            <td class="text-clip">${escapeHtml(truncated)}</td>
            <td>${emotionBadgeHtml(rec.primary_emotion)}</td>
            <td><strong>${Number(rec.primary_probability).toFixed(1)}%</strong></td>
            <td>${feats}</td>
            <td style="text-align:right;white-space:nowrap;">
              <button type="button" class="btn btn-secondary btn-sm" onclick="viewHistoryDetail(${rec.id})">View</button>
              <button type="button" class="btn btn-danger-ghost btn-sm" onclick="deleteHistoryRecord(${rec.id})">Delete</button>
            </td>
          </tr>
        `;
      })
      .join("");
  } catch (err) {
    countLabel.textContent = "Failed to load records.";
    showToast(err.message || "Error loading history", "error");
  }
}

async function viewHistoryDetail(id) {
  const modal = document.getElementById("detailModal");
  const modalMeta = document.getElementById("modalMeta");
  const modalBody = document.getElementById("modalBody");

  modalMeta.textContent = `Record #${id}`;
  modalBody.innerHTML = `<div style="text-align:center;padding:24px;"><div class="spinner blue"></div></div>`;
  modal.classList.add("open");

  try {
    const res = await fetch(`/api/history/${id}`);
    const rec = await res.json();
    if (!res.ok) throw new Error(rec.error || "Record not found.");

    modalMeta.textContent = `Record #${rec.id} • ${rec.created_at} • Source: ${rec.source.toUpperCase()}${rec.filename ? ` (${rec.filename})` : ""}`;

    const probsHtml = Object.entries(rec.probabilities || {})
      .map(
        ([emo, val]) => `
          <div class="prob-row" style="grid-template-columns:110px 1fr 60px;">
            <div>${emotionBadgeHtml(emo)}</div>
            <div class="prob-bar-track">
              <div class="prob-bar-fill" style="width:${Math.min(Number(val), 100)}%;background:${getEmotionColor(emo)};"></div>
            </div>
            <strong style="text-align:right;font-size:0.82rem;">${Number(val).toFixed(1)}%</strong>
          </div>
        `
      )
      .join("");

    const featMapHtml = (rec.feature_emotions || [])
      .map(
        (fe) => `
          <div class="feature-map-card" style="padding:10px 12px;">
            <div class="fm-header" style="margin-bottom:4px;">
              <span class="fm-name" style="font-size:0.85rem;">${escapeHtml(fe.feature)}</span>
              ${emotionBadgeHtml(fe.emotion)}
            </div>
            <div class="muted" style="font-size:0.74rem;">${Number(fe.probability).toFixed(1)}% &bull; ${fe.scope === "clause" ? "Clause match" : "Overall"}</div>
          </div>
        `
      )
      .join("");

    modalBody.innerHTML = `
      <div class="alert alert-info" style="display:block;">
        <div class="form-label" style="font-size:0.76rem;color:#1e40af;margin-bottom:4px;">Feedback Text</div>
        <div style="color:#0f172a;font-size:0.94rem;">${escapeHtml(rec.feedback_text)}</div>
      </div>

      <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;margin-bottom:14px;">
        <div>
          <span class="muted" style="font-size:0.78rem;">Detected Emotions:</span><br>
          <div class="flex-row" style="margin-top:4px;">
            ${(rec.detected_emotions || []).map(emotionBadgeHtml).join("")}
          </div>
        </div>
        <div style="text-align:right;">
          <span class="muted" style="font-size:0.78rem;">Primary Emotion</span><br>
          <strong style="font-size:1.15rem;">${escapeHtml(rec.primary_emotion)} (${Number(rec.primary_probability).toFixed(1)}%)</strong>
        </div>
      </div>

      <div class="form-label" style="margin-top:14px;margin-bottom:8px;">Feature-Emotion Mapping</div>
      <div class="feature-map-grid" style="margin-bottom:16px;">${featMapHtml}</div>

      <div class="form-label" style="margin-bottom:6px;">All 9 Emotion Probabilities</div>
      ${probsHtml}
    `;
  } catch (err) {
    modalBody.innerHTML = `<div class="alert alert-error">${escapeHtml(err.message)}</div>`;
  }
}

async function deleteHistoryRecord(id) {
  if (!confirm(`Delete feedback record #${id} from history?`)) return;
  try {
    const res = await fetch(`/api/history/${id}`, { method: "DELETE" });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "Delete failed.");
    showToast(`Record #${id} deleted.`, "success");
    loadHistory();
  } catch (err) {
    showToast(err.message || "Could not delete record", "error");
  }
}
