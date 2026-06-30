const canvas = document.querySelector(".viewer-canvas");
const diagram = document.querySelector(".viewer-diagram");
const controls = Array.from(document.querySelectorAll("[data-view-mode]"));
let currentMode = "fit";

function setActive(mode) {
  controls.forEach((button) => button.classList.toggle("active", button.dataset.viewMode === mode));
}

function intrinsicRatio() {
  if (!diagram || !diagram.naturalWidth || !diagram.naturalHeight) {
    return 0.75;
  }
  return diagram.naturalHeight / diagram.naturalWidth;
}

function applyMode(mode) {
  if (!canvas || !diagram) {
    return;
  }
  currentMode = mode;
  const ratio = intrinsicRatio();
  const availableWidth = Math.max(320, canvas.clientWidth - 32);
  const availableHeight = Math.max(240, canvas.clientHeight - 32);
  let width = availableWidth;
  if (mode === "fit") {
    width = Math.min(availableWidth, availableHeight / ratio);
  } else if (mode === "width") {
    width = availableWidth;
  } else {
    width = Math.max(320, diagram.naturalWidth * (Number(mode) / 100));
  }
  diagram.style.width = `${Math.round(width)}px`;
  diagram.style.height = "auto";
  setActive(mode);
}

if (diagram && diagram.complete) {
  applyMode(currentMode);
} else if (diagram) {
  diagram.addEventListener("load", () => applyMode(currentMode), {once: true});
}

window.addEventListener("resize", () => applyMode(currentMode));
controls.forEach((button) => button.addEventListener("click", () => applyMode(button.dataset.viewMode)));
