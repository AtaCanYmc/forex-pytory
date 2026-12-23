let ALL_RECORDS = [];

function setStatus(text, isError = false) {
  const status = document.getElementById("dataset-status");
  status.textContent = text;
  status.toggleAttribute("data-error", isError);
}

function describeManifest(manifest) {
  const updated = new Date(manifest.generated_at);
  const when = Number.isNaN(updated.getTime())
    ? "at an unknown time"
    : `on ${updated.toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" })}`;
  const count = manifest.record_count ?? 0;
  const kind =
    manifest.dataset_type === "demonstration"
      ? "Example data, not live figures."
      : "Collected from the source calendars.";
  const stale = manifest.stale ? " The last collection failed, so this is older data." : "";
  return `${kind} ${count} ${count === 1 ? "release" : "releases"}, generated ${when}.${stale}`;
}

function showDetail(record, row) {
  document.querySelectorAll("#t-tbody tr").forEach((tr) => tr.removeAttribute("data-selected"));
  row.setAttribute("data-selected", "");
  document.getElementById("d-title").textContent = record.event || "Unnamed event";
  const list = document.getElementById("d-list");
  list.textContent = "";
  const fields = [
    ["Series", record.indicator_id || "Not matched to a known series"],
    ["Surprise", record.surprise_absolute || "Not available"],
    ["Direction", record.surprise_directional || "Not defined for this series"],
    ["Observed", record.observed_at || "Unknown"],
    ["Event key", record.event_key || "None"],
  ];
  for (const [term, value] of fields) {
    const dt = document.createElement("dt");
    const dd = document.createElement("dd");
    dt.textContent = term;
    dd.textContent = value;
    list.append(dt, dd);
  }
  document.getElementById("t-detail").hidden = false;
}

function renderRows() {
  const query = document.getElementById("t-search").value.trim().toLowerCase();
  const curr = document.getElementById("t-currency").value;
  const imp = document.getElementById("t-impact").value;
  const tbody = document.getElementById("t-tbody");
  tbody.textContent = "";
  document.getElementById("t-detail").hidden = true;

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
    td.textContent = ALL_RECORDS.length ? "No releases match these filters." : "No releases to show.";
    tr.appendChild(td);
    tbody.appendChild(tr);
    return;
  }

  for (const r of filtered) {
    const tr = document.createElement("tr");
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
      if (idx === 3) {
        const button = document.createElement("button");
        button.type = "button";
        button.className = "row-button";
        button.textContent = val;
        button.addEventListener("click", () => showDetail(r, tr));
        td.appendChild(button);
      } else {
        td.textContent = val;
      }
      if (idx === 4) td.className = `impact-${val}`;
      tr.appendChild(td);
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
    setStatus(describeManifest(manifest));
    renderRows();
  } catch (err) {
    ALL_RECORDS = [];
    setStatus(`The dataset could not be loaded (${err.message}). Reload the page to try again.`, true);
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
