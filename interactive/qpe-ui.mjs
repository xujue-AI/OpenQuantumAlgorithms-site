// SPDX-License-Identifier: MIT
import { normalizePhase, qpeStatistics } from "./qpe-model.mjs";

const NS = "http://www.w3.org/2000/svg";
const phaseSlider = document.getElementById("phase");
const phaseNumber = document.getElementById("phase-number");
const bitsSelect = document.getElementById("bits");
const state = { phase: 0.3, bits: 5, selectedBin: null };
let current;

function element(name, attributes, text) {
  const node = document.createElementNS(NS, name);
  for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, value);
  if (text !== undefined) node.textContent = text;
  return node;
}

function decimal(value) {
  // Keep the shortest round-trip decimal. Fixed precision can turn a valid
  // phase just below one into the excluded endpoint, or hide a tiny phase.
  return value.toString();
}

function inspect(bin) {
  state.selectedBin = bin;
  const binary = bin.toString(2).padStart(current.bits, "0");
  document.getElementById("inspect").textContent =
    `Result ${binary}: phase ${bin}/${current.size} = ${decimal(bin / current.size)}, probability ${(100 * current.probabilities[bin]).toFixed(5)}%.`;
}

function draw(stats) {
  const chart = document.getElementById("chart");
  chart.replaceChildren();
  const title = element("title", { id: "chart-title" }, "Ideal QPE measurement probabilities");
  const description = element("desc", { id: "chart-description" },
    `Eigenphase ${decimal(stats.phase)}, ${stats.bits} phase qubits. A most likely result is ${stats.modeIndex}/${stats.size}, with probability ${(100 * stats.modeProbability).toFixed(3)} percent.`);
  chart.append(title, description);
  const left = 43, width = 702, top = 18, height = 184, bottom = top + height;
  for (const tick of [0, 0.5, 1]) {
    const y = bottom - height * tick;
    chart.append(element("line", { x1: left, x2: left + width, y1: y, y2: y, stroke: "var(--line)" }));
    chart.append(element("text", { x: left - 8, y: y + 4, "text-anchor": "end", fill: "var(--muted)", "font-size": 11 }, tick.toFixed(1)));
  }
  const barWidth = width / stats.size;
  for (let bin = 0; bin < stats.size; bin++) {
    const probability = stats.probabilities[bin];
    const bar = element("rect", {
      x: left + bin * barWidth + barWidth * 0.08,
      y: bottom - probability * height,
      width: barWidth * 0.84,
      height: probability * height,
      fill: bin === stats.modeIndex ? "var(--accent)" : "var(--bar)",
      "data-bin": bin,
    });
    bar.append(element("title", {}, `${bin.toString(2).padStart(stats.bits, "0")}: ${(100 * probability).toFixed(6)}%`));
    chart.append(bar);
  }
  const stride = Math.max(1, stats.size / 8);
  for (let bin = 0; bin < stats.size; bin += stride) {
    chart.append(element("text", {
      x: left + (bin + 0.5) * barWidth, y: bottom + 28,
      "text-anchor": "middle", fill: "var(--muted)", "font-size": 11,
      class: `x-tick${(bin / stride) % 2 ? " compact-hide" : ""}`,
    }, `${bin}/${stats.size}`));
  }
  chart.append(element("text", {
    x: left + width / 2, y: 272, "text-anchor": "middle", fill: "var(--muted)", "font-size": 12,
    class: "x-caption",
  }, "Measured phase y/2ᵇ"));
}

function update({ retainNumberInput = false } = {}) {
  current = qpeStatistics(state.phase, state.bits);
  document.getElementById("phase-label").value = decimal(current.phase);
  phaseSlider.value = Math.min(9999, Math.round(current.phase * 10000));
  phaseSlider.setAttribute("aria-valuetext", `${decimal(current.phase)} turns`);
  if (!retainNumberInput) phaseNumber.value = decimal(current.phase);
  document.getElementById("phase-error").textContent = "";
  phaseNumber.removeAttribute("aria-invalid");
  document.getElementById("estimate-binary").textContent = current.modeBinary;
  document.getElementById("estimate-fraction").textContent =
    `Most likely bin: ${current.modeIndex}/${current.size} = ${decimal(current.modeEstimate)}`;
  document.getElementById("peak").textContent = `${(100 * current.modeProbability).toFixed(3)}%`;
  document.getElementById("resolution").textContent = `1/${current.size}`;
  draw(current);
  const powers = document.getElementById("powers");
  powers.replaceChildren();
  for (const { wire, power } of current.schedule) {
    const badge = document.createElement("span");
    badge.className = "power";
    badge.append(document.createTextNode(`U${power === 1 ? "" : "^" + power}`));
    const label = document.createElement("small");
    label.textContent = `phase wire ${wire}`;
    badge.append(label);
    powers.append(badge);
  }
  document.getElementById("access").textContent =
    `${current.totalQueries} total controlled-U ${current.totalQueries === 1 ? "query" : "queries"}; the largest controlled power uses ${current.maxPower}. Circular error of the displayed bin: ${Number(current.circularError.toPrecision(8)).toString()} turns.`;
  const body = document.getElementById("probability-table");
  body.replaceChildren();
  for (let bin = 0; bin < current.size; bin++) {
    const row = document.createElement("tr");
    for (const value of [bin.toString(2).padStart(current.bits, "0"), decimal(bin / current.size), `${(100 * current.probabilities[bin]).toFixed(6)}%`]) {
      const cell = document.createElement("td");
      cell.textContent = value;
      row.append(cell);
    }
    body.append(row);
  }
  inspect(current.modeIndex);
  document.getElementById("summary").textContent =
    `Phase ${decimal(current.phase)}, ${current.bits} phase qubits. A most likely estimate is ${decimal(current.modeEstimate)} with ${(100 * current.modeProbability).toFixed(1)} percent probability.`;
}

phaseSlider.addEventListener("input", () => {
  state.phase = Number(phaseSlider.value) / 10000;
  update();
});
phaseNumber.addEventListener("input", () => {
  const phase = phaseNumber.valueAsNumber;
  if (!Number.isFinite(phase) || phase < 0 || phase >= 1) {
    document.getElementById("phase-error").textContent = "Enter a phase from 0 up to 1. Phase 1 coincides with 0.";
    phaseNumber.setAttribute("aria-invalid", "true");
    return;
  }
  state.phase = phase;
  update({ retainNumberInput: true });
});
phaseNumber.addEventListener("blur", () => {
  if (Number.isFinite(phaseNumber.valueAsNumber) && phaseNumber.valueAsNumber >= 0 && phaseNumber.valueAsNumber < 1) update();
});
bitsSelect.addEventListener("change", () => { state.bits = Number(bitsSelect.value); update(); });
document.getElementById("on-bin").addEventListener("click", () => {
  state.phase = normalizePhase(Math.round(state.phase * current.size) / current.size);
  update();
});
document.getElementById("half-bin").addEventListener("click", () => {
  state.phase = normalizePhase((Math.floor(state.phase * current.size) + 0.5) / current.size);
  update();
});
document.getElementById("near-wrap").addEventListener("click", () => { state.phase = 1 - 1 / (8 * current.size); update(); });
document.getElementById("chart").addEventListener("click", event => {
  const bar = event.target.closest("[data-bin]");
  if (bar) inspect(Number(bar.dataset.bin));
});
update();
