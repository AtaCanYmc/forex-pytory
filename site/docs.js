// Shared by the landing page and the generated documentation pages.
function addCopyButton(container, source) {
  if (!navigator.clipboard) return;
  const button = document.createElement("button");
  button.type = "button";
  button.className = "copy";
  button.textContent = "Copy";
  button.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(source.textContent.trimEnd());
      button.textContent = "Copied";
    } catch {
      button.textContent = "Copy failed";
    }
    setTimeout(() => { button.textContent = "Copy"; }, 1600);
  });
  container.appendChild(button);
}

document.querySelectorAll(".codehilite, .tab-panel, .install").forEach((block) => {
  addCopyButton(block, block.querySelector("code"));
});

const docsNav = document.querySelector(".docs-nav");
if (docsNav) {
  const narrow = window.matchMedia("(max-width: 800px)");
  const sync = () => { docsNav.open = !narrow.matches; };
  narrow.addEventListener("change", sync);
  sync();
}
