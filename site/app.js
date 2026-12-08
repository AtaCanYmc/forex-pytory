const DEMO_EVENTS = [
  { time: "2025-01-06 13:30", currency: "USD", event: "Core CPI m/m", impact: "high", actual: "0.4%", forecast: "0.3%", previous: "0.2%" },
  { time: "2025-01-06 14:00", currency: "EUR", event: "German Retail Sales m/m", impact: "medium", actual: "0.1%", forecast: "0.2%", previous: "-0.3%" },
  { time: "2025-01-06 15:00", currency: "USD", event: "ISM Manufacturing PMI", impact: "high", actual: "49.3", forecast: "48.4", previous: "48.4" },
  { time: "2025-01-06 16:00", currency: "GBP", event: "Services PMI", impact: "low", actual: "51.1", forecast: "51.4", previous: "50.8" }
];

const CODE_SNIPPETS = {
  python: `from forex_pytory.core.scraper import forex_factory_scraper

url = forex_factory_scraper.get_url(day=6, month=1, year=2025, timeline="day")
events = forex_factory_scraper.get_records(url, timezone="UTC")
for ev in events:
    print(ev.time, ev.currency, ev.event, ev.impact)`,
  async: `import asyncio
from forex_pytory.core.scraper import AsyncCalendarClient

async def main():
    client = AsyncCalendarClient(max_concurrency=4, cache_ttl=300)
    events = await client.get_records(source="forex", timezone="UTC", impacts=["high"])
    print(len(events))

asyncio.run(main())`,
  cli: `forex-scraper --source forex --start-date 2025-01-06 --end-date 2025-01-08 \\
  --timezone UTC --currency USD,EUR --impact high --output events.sqlite`,
  sqlite: `from forex_pytory.core.history import HistoricalQueryEngine
from forex_pytory.core.surprise import compute_historical_surprise_stats

engine = HistoricalQueryEngine("events.sqlite")
revs = engine.get_revisions("forex|101")
stats = compute_historical_surprise_stats("0.4%", "0.3%", [("0.2%", "0.1%"), ("0.3%", "0.1%")])`,
  mcp: `pip install "forex-pytory[mcp]"
PYTORY_MCP_NAMESPACE=ffcal forex-mcp`
};

const LIFECYCLE_STAGES = [
  { title: "STAGE 1: SCHEDULED", observed: "T-24h", forecast: "n/a", actual: "n/a", previous: "0.2%", changed: [], note: "Event scheduled in calendar. No forecast or actual published yet." },
  { title: "STAGE 2: FORECAST AVAILABLE", observed: "T-12h", forecast: "0.3%", actual: "n/a", previous: "0.2%", changed: ["forecast"], note: "Consensus forecast (0.3%) observed. Future actuals are not exposed." },
  { title: "STAGE 3: FORECAST UPDATED", observed: "T-2h", forecast: "0.4%", actual: "n/a", previous: "0.2%", changed: ["forecast"], note: "Forecast revised from 0.3% to 0.4%; new snapshot appended." },
  { title: "STAGE 4: ACTUAL OBSERVED", observed: "T+0m", forecast: "0.4%", actual: "0.4%", previous: "0.2%", changed: ["actual"], note: "Actual 0.4% observed by system (first observation, not necessarily provider original release)." },
  { title: "STAGE 5: PREVIOUS REVISED", observed: "T+15m", forecast: "0.4%", actual: "0.4%", previous: "0.3%", changed: ["previous"], note: "Previous figure revised from 0.2% to 0.3%; preserved in event_snapshots." },
  { title: "STAGE 6: SUBSEQUENT OBSERVATION", observed: "T+2h", forecast: "0.4%", actual: "0.4%", previous: "0.3%", changed: [], note: "Repeated identical observation deduplicated; point-in-time as_of queries remain deterministic." }
];

function renderLifecycle(idx) {
  const s = LIFECYCLE_STAGES[idx];
  document.getElementById("lifecycle-stage-title").textContent = s.title;
  document.getElementById("lifecycle-note").textContent = s.note;
  document.getElementById("v-observed").textContent = s.observed;
  document.getElementById("v-forecast").textContent = s.forecast;
  document.getElementById("v-actual").textContent = s.actual;
  document.getElementById("v-previous").textContent = s.previous;
  ["forecast", "actual", "previous"].forEach((k) => {
    document.getElementById(`m-${k}`).classList.toggle("changed", s.changed.includes(k));
  });
}

function renderCalendar() {
  const query = document.getElementById("filter-search").value.trim().toLowerCase();
  const curr = document.getElementById("filter-currency").value;
  const imp = document.getElementById("filter-impact").value;
  const tbody = document.getElementById("calendar-tbody");
  const filtered = DEMO_EVENTS.filter(
    (ev) =>
      (curr === "ALL" || ev.currency === curr) &&
      (imp === "ALL" || ev.impact === imp) &&
      (!query || ev.event.toLowerCase().includes(query))
  );
  document.getElementById("results-count").textContent = `Showing ${filtered.length} of ${DEMO_EVENTS.length}`;
  if (!filtered.length) {
    tbody.innerHTML = `<tr><td colspan="7" style="text-align:center;color:var(--text-muted);padding:24px;">No matching events.</td></tr>`;
    return;
  }
  tbody.innerHTML = filtered
    .map(
      (ev) => `<tr>
        <td class="mono-num">${ev.time}</td>
        <td class="mono-num">${ev.currency}</td>
        <td>${ev.event}</td>
        <td class="impact-${ev.impact}">${ev.impact}</td>
        <td class="mono-num">${ev.actual}</td>
        <td class="mono-num">${ev.forecast}</td>
        <td class="mono-num">${ev.previous}</td>
      </tr>`
    )
    .join("");
}

function initTabs() {
  const display = document.getElementById("code-display");
  const buttons = document.querySelectorAll(".tab-btn");
  const copyBtn = document.getElementById("copy-code-btn");
  let activeKey = "python";

  const selectTab = (key) => {
    activeKey = key;
    display.textContent = CODE_SNIPPETS[key];
    buttons.forEach((b) => {
      const isMatch = b.dataset.tab === key;
      b.classList.toggle("active", isMatch);
      b.setAttribute("aria-selected", String(isMatch));
    });
  };

  buttons.forEach((btn) => btn.addEventListener("click", () => selectTab(btn.dataset.tab)));
  copyBtn.addEventListener("click", async () => {
    await navigator.clipboard.writeText(CODE_SNIPPETS[activeKey]);
    copyBtn.textContent = "Copied";
    setTimeout(() => { copyBtn.textContent = "Copy"; }, 1500);
  });

  selectTab("python");
}

document.addEventListener("DOMContentLoaded", () => {
  document.getElementById("filter-search").addEventListener("input", renderCalendar);
  document.getElementById("filter-currency").addEventListener("change", renderCalendar);
  document.getElementById("filter-impact").addEventListener("change", renderCalendar);
  document.getElementById("clear-filters-btn").addEventListener("click", () => {
    document.getElementById("filter-search").value = "";
    document.getElementById("filter-currency").value = "ALL";
    document.getElementById("filter-impact").value = "ALL";
    renderCalendar();
  });
  const scrubber = document.getElementById("lifecycle-scrubber");
  scrubber.addEventListener("input", (e) => renderLifecycle(Number(e.target.value)));
  renderLifecycle(0);
  renderCalendar();
  initTabs();

  if ("IntersectionObserver" in window) {
    const obs = new IntersectionObserver(
      (entries) => entries.forEach((e) => e.target.classList.toggle("is-active", e.isIntersecting)),
      { threshold: 0.35 }
    );
    document.querySelectorAll("#ecosystem .arch-card").forEach((c) => obs.observe(c));
  }
});
