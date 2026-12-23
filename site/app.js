// Example snapshots of one release, in the order a collector would store them.
const SNAPSHOTS = [
  { at: [2025, 1, 5, 13, 30], label: "5 Jan, 13:30 UTC", forecast: "n/a", actual: "n/a", previous: "0.2%", isNew: null, note: "The release is on the calendar. No forecast has been published." },
  { at: [2025, 1, 6, 1, 30], label: "6 Jan, 01:30 UTC", forecast: "0.3%", actual: "n/a", previous: "0.2%", isNew: "forecast", note: "A forecast of 0.3% appears." },
  { at: [2025, 1, 6, 11, 30], label: "6 Jan, 11:30 UTC", forecast: "0.4%", actual: "n/a", previous: "0.2%", isNew: "forecast", note: "The forecast moves from 0.3% to 0.4% before the release." },
  { at: [2025, 1, 6, 13, 30], label: "6 Jan, 13:30 UTC", forecast: "0.4%", actual: "0.4%", previous: "0.2%", isNew: "actual", note: "The actual figure is published and matches the latest forecast." },
  { at: [2025, 1, 6, 13, 45], label: "6 Jan, 13:45 UTC", forecast: "0.4%", actual: "0.4%", previous: "0.3%", isNew: "previous", note: "The previous figure was revised from 0.2% to 0.3%. Both versions are kept." },
];

function initAsOf() {
  const range = document.getElementById("asof-range");
  const rows = document.querySelectorAll("#asof-ledger tr");

  const render = () => {
    const index = Number(range.value);
    const snapshot = SNAPSHOTS[index];
    range.setAttribute("aria-valuetext", snapshot.label);
    document.getElementById("asof-time").textContent = snapshot.label;
    document.getElementById("asof-note").textContent = snapshot.note;
    for (const field of ["forecast", "actual", "previous"]) {
      const cell = document.getElementById(`asof-${field}`);
      cell.textContent = snapshot[field];
      cell.classList.toggle("is-new", snapshot.isNew === field);
    }
    rows.forEach((row, i) => {
      const future = i > index;
      row.toggleAttribute("data-future", future);
      [...row.cells].slice(1).forEach((cell) => cell.setAttribute("aria-hidden", String(future)));
    });
    document.getElementById("asof-code").textContent =
      `engine.get_event_as_of("forex|101", datetime(${snapshot.at.join(", ")}, tzinfo=timezone.utc))`;
  };

  range.addEventListener("input", render);
  render();
}

function initTabs() {
  const tabs = [...document.querySelectorAll('[role="tab"]')];

  const select = (chosen) => {
    for (const tab of tabs) {
      const active = tab === chosen;
      tab.setAttribute("aria-selected", String(active));
      tab.tabIndex = active ? 0 : -1;
      document.getElementById(tab.getAttribute("aria-controls")).hidden = !active;
    }
  };

  tabs.forEach((tab, i) => {
    tab.addEventListener("click", () => select(tab));
    tab.addEventListener("keydown", (event) => {
      const target = {
        ArrowRight: tabs[(i + 1) % tabs.length],
        ArrowLeft: tabs[(i - 1 + tabs.length) % tabs.length],
        Home: tabs[0],
        End: tabs[tabs.length - 1],
      }[event.key];
      if (!target) return;
      event.preventDefault();
      select(target);
      target.focus();
    });
  });

  select(tabs[0]);
}

initAsOf();
initTabs();
