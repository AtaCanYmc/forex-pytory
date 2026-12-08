let ALL_RECORDS = [];

function setStatus(text) {
  document.getElementById("dataset-status").textContent = text;
}

function renderRows() {
  const query = document.getElementById("t-search").value.trim().toLowerCase();
  const curr = document.getElementById("t-currency").value;
  const imp = document.getElementById("t-impact").value;
  const tbody = document.getElementById("t-tbody");
  tbody.textContent = "";

  const filtered = ALL_RECORDS.filter(
    (r) =>
      (curr === "ALL" || r.currency === curr) &&
      (imp === "ALL" || r.impact === imp) &&
      (!query || (r.event || "").toLowerCase().includes(query))
  );

  document.getElementById("t-count").textContent = `Showing ${filtered.length} of ${ALL_RECORDS.length}`;

  if (!filtered.length) {
    const tr = document.createElement("tr");
    const td = document.createElement("td");
    td.colSpan = 8;
    td.textContent = "No matching events in dataset.";
    td.style.textAlign = "center";
    td.style.padding = "24px";
    tr.appendChild(td);
    tbody.appendChild(tr);
    return;
  }

  for (const r of filtered) {
    const tr = document.createElement("tr");
    tr.style.cursor = "pointer";
    const cells = [
      r.scheduled_time || "n/a",
      r.provider || "n/a",
      r.currency || "n/a",
      r.event || "n/a",
      r.impact || "n/a",
      r.actual || "n/a",
      r.forecast || "n/a",
      r.previous || "n/a",
    ];
    cells.forEach((val, idx) => {
      const td = document.createElement("td");
      td.textContent = val;
      if (idx === 0 || idx === 2 || idx >= 5) td.className = "mono-num";
      if (idx === 4) td.className = `impact-${val}`;
      tr.appendChild(td);
    });
    tr.addEventListener("click", () => {
      document.getElementById("t-detail").style.display = "block";
      document.getElementById("d-title").textContent = r.event || "Event";
      document.getElementById("d-key").textContent = r.indicator_id || "UNRESOLVED";
      document.getElementById("d-meta").textContent =
        `Provider: ${r.provider || "n/a"} | Observed: ${r.observed_at || "n/a"} | Surprise: ${r.surprise_absolute || "n/a"}`;
    });
    tbody.appendChild(tr);
  }
}

async function loadDataset() {
  try {
    const mResp = await fetch("./data/manifest.json");
    if (!mResp.ok) throw new Error(`Manifest HTTP ${mResp.status}`);
    const manifest = await mResp.json();
    if (!manifest || manifest.schema_version !== "1.0.0") {
      throw new Error("Incompatible manifest schema version");
    }
    const dsPath = String(manifest.dataset_path || "calendar/latest.json");
    if (!dsPath.startsWith("calendar/") || dsPath.includes("..")) {
      throw new Error("Invalid dataset path in manifest");
    }
    const staleNote = manifest.stale ? " [STALE DATASET]" : "";
    const outcome = manifest.collection_outcome || "UNKNOWN";
    setStatus(
      `Type: ${manifest.dataset_type || "unknown"} | Outcome: ${outcome}${staleNote} | Updated: ${manifest.generated_at || "unknown"} | Records: ${manifest.record_count ?? 0}`
    );

    const cResp = await fetch(`./data/${dsPath}`);
    if (!cResp.ok) throw new Error(`Dataset HTTP ${cResp.status}`);
    const rawBuf = await cResp.arrayBuffer();
    if (manifest.dataset_checksum && window.crypto && window.crypto.subtle) {
      const hashBuf = await window.crypto.subtle.digest("SHA-256", rawBuf);
      const hex = Array.from(new Uint8Array(hashBuf))
        .map((b) => b.toString(16).padStart(2, "0"))
        .join("");
      if (hex !== manifest.dataset_checksum) {
        throw new Error("Dataset SHA-256 checksum mismatch");
      }
    }
    const payload = JSON.parse(new TextDecoder().decode(rawBuf));
    if (
      manifest.generation_id &&
      payload.generation_id &&
      payload.generation_id !== manifest.generation_id
    ) {
      throw new Error("Dataset generation_id mismatch");
    }
    ALL_RECORDS = Array.isArray(payload.records) ? payload.records : [];
    if (typeof manifest.record_count === "number" && ALL_RECORDS.length !== manifest.record_count) {
      throw new Error("Dataset record_count mismatch");
    }

    const currSelect = document.getElementById("t-currency");
    const currencies = [...new Set(ALL_RECORDS.map((r) => r.currency).filter(Boolean))].sort();
    for (const c of currencies) {
      const opt = document.createElement("option");
      opt.value = c;
      opt.textContent = c;
      currSelect.appendChild(opt);
    }
    renderRows();
  } catch (err) {
    setStatus(`Dataset unavailable: ${err.message}`);
    renderRows();
  }
}

document.addEventListener("DOMContentLoaded", () => {
  document.getElementById("t-search").addEventListener("input", renderRows);
  document.getElementById("t-currency").addEventListener("change", renderRows);
  document.getElementById("t-impact").addEventListener("change", renderRows);
  document.getElementById("t-clear").addEventListener("click", () => {
    document.getElementById("t-search").value = "";
    document.getElementById("t-currency").value = "ALL";
    document.getElementById("t-impact").value = "ALL";
    renderRows();
  });
  loadDataset();
});
