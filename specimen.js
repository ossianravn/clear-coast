"use strict";

const byId = id => document.getElementById(id);
const hero = byId("hero-text");
const preview = byId("preview-text");
const preset = byId("preset");
const faces = byId("faces");
const stylesSize = byId("style-size");
const stylesRange = byId("style-range");
const under = byId("style-under");
const strike = byId("style-strike");
const scaleFace = byId("scale-face");

const blockWeight = byId("block-weight");
const weights = [
  [100, "Thin"], [200, "Extra Light"], [300, "Light"],
  [400, "Regular"], [500, "Medium"], [600, "Semi Bold"],
  [700, "Bold"], [800, "Extra Bold"], [900, "Black"]
];
const family = [];
for (const [weight, name] of weights) {
  blockWeight.add(new Option(weight + " · " + name, weight));
  const italicName = weight === 400 ? "Italic" : name + " Italic";
  family.push({ name, weight, italic: false }, { name: italicName, weight, italic: true });
}
const storageKey = "clear-coast.specimen.v1";
const saveStatus = byId("save-status");
let initialized = false;
let savePending = false;

const samples = {
  coast: hero.defaultValue,
  danish: "Langs kysten går en sti mellem klitterne og det åbne hav.",
  pangram: "The quick brown fox jumps over the lazy dog.",
  characters: "Ærø · Dvořák · Œuvre · Straße · Łódź · Þingvellir · Ĳssel · ½ · 25,50 €"
};

function fit(field) {
  // Measure at the current width and font, including any padding and borders.
  field.style.height = "auto";
  const border = field.offsetHeight - field.clientHeight;
  field.style.height = (field.scrollHeight + border) + "px";
}

function decoration(underline, strikethrough) {
  return [underline && "underline", strikethrough && "line-through"].filter(Boolean).join(" ") || "none";
}

function setFace(element, face) {
  element.style.fontWeight = face.weight;
  element.style.fontStyle = face.italic ? "italic" : "normal";
}

function makeElement(tag, className, text) {
  const el = document.createElement(tag);
  el.className = className;
  if (text !== undefined) el.textContent = text;
  return el;
}

for (const face of family) {
  const row = makeElement("section", "face");
  row.append(makeElement("h3", "face-label", face.name + " " + face.weight));
  const examples = makeElement("div", "examples");
  for (const label of ["Plain", "Underline", "Strikethrough"]) {
    const example = makeElement("div", "example");
    example.append(makeElement("span", "compare-label", label));
    const proof = makeElement("p", "proof");
    setFace(proof, face);
    if (label !== "Plain") {
      example.hidden = true;
      proof.style.textDecorationLine = decoration(label === "Underline", label === "Strikethrough");
    }
    example.append(proof);
    examples.append(example);
  }
  row.append(examples);
  faces.append(row);
  scaleFace.add(new Option(face.weight + " · " + face.name, face.name));
}

function syncSample(value, source) {
  // Leave the active field alone so typing, selection and undo stay native.
  if (hero !== source) hero.value = value;
  if (preview !== source) preview.value = value;
  const key = Object.keys(samples).find(key => samples[key] === value);
  preset.value = key || "custom";
  const lang = key === "danish" ? "da" : key ? "en" : "";
  for (const field of [hero, preview]) {
    field.lang = lang;
    fit(field);
  }
  faces.lang = lang;
  for (const proof of faces.querySelectorAll(".proof")) proof.textContent = value;
  scheduleSave();
}
hero.addEventListener("input", () => syncSample(hero.value, hero));
preview.addEventListener("input", () => syncSample(preview.value, preview));
preset.addEventListener("change", () => syncSample(samples[preset.value]));
byId("edit-sample").addEventListener("click", () => {
  hero.focus();
  hero.select();
});

function applyStyles() {
  const compare = document.querySelector('input[name="view"]:checked').value === "compare";
  faces.classList.toggle("compare", compare);
  byId("style-format").hidden = compare;
  for (const example of faces.querySelectorAll(".example:not(:first-child)")) example.hidden = !compare;
  faces.style.setProperty("--decoration", compare ? "none" : decoration(under.checked, strike.checked));
}
function setStylesSize(size) {
  stylesSize.value = size;
  stylesRange.value = size;
  stylesRange.setAttribute("aria-valuetext", size + " px");
  faces.style.setProperty("--style-size", size + "px");
  scheduleSave();
}

// Accept intermediate input while a number is being typed. Restore a valid value on blur.
function bindSize(input, update, current) {
  input.addEventListener("input", () => {
    if (input.value && input.validity.valid) update(input.valueAsNumber);
  });
  input.addEventListener("change", () => {
    const n = input.valueAsNumber;
    update(Number.isFinite(n) ? Math.max(+input.min, Math.min(+input.max, Math.round(n))) : current());
  });
}
bindSize(stylesSize, setStylesSize, () => +stylesRange.value);
stylesRange.addEventListener("input", () => setStylesSize(+stylesRange.value));
for (const control of [under, strike, ...document.querySelectorAll('input[name="view"]')]) {
  control.addEventListener("change", () => {
    applyStyles();
    scheduleSave();
  });
}
byId("reset-styles").addEventListener("click", () => {
  document.querySelector('input[name="view"][value="all"]').checked = true;
  under.checked = false;
  strike.checked = false;
  syncSample(samples.coast);
  setStylesSize(48);
  applyStyles();
});
function applyScaleFace() {
  setFace(document.querySelector(".scale-grid"), family[scaleFace.selectedIndex]);
}
scaleFace.addEventListener("change", () => {
  applyScaleFace();
  scheduleSave();
});

const blocks = byId("blocks");
const kind = byId("block-kind");
const blockSize = byId("block-size");
const leading = byId("leading");
const ink = byId("ink");
const align = byId("align");
const tones = ["italic", "underline", "strike"];
const blockDefaults = {
  Heading: { size: 36, leading: 1.15 },
  Paragraph: { size: 21, leading: 1.5 },
  Caption: { size: 15, leading: 1.35 }
};
const textBlocks = [];
let selected;
let nextId = 1;

function drawBlock(block) {
  const { field, format } = block;
  setFace(field, format);
  field.setAttribute("aria-label", format.kind + " text block " + block.id);
  field.placeholder = "Type a " + format.kind.toLowerCase() + "…";
  field.style.fontSize = format.size + "px";
  field.style.lineHeight = format.leading;
  field.style.textAlign = format.align;
  field.style.color = format.ink;
  field.style.textDecorationLine = decoration(format.underline, format.strike);
  fit(field);
}

function syncToolbar() {
  const { format } = selected;
  byId("remove-block").disabled = blocks.childElementCount < 2;
  kind.value = format.kind;
  blockSize.value = format.size;
  byId("smaller").disabled = format.size <= +blockSize.min;
  byId("larger").disabled = format.size >= +blockSize.max;
  leading.value = format.leading;
  align.value = format.align;
  ink.value = format.ink;
  blockWeight.value = format.weight;
  for (const tone of tones) byId("block-" + tone).setAttribute("aria-pressed", format[tone]);
}
function selectBlock(block) {
  if (selected === block) return;
  if (selected) selected.row.classList.remove("active");
  selected = block;
  block.row.classList.add("active");
  syncToolbar();
  scheduleSave();
}
function updateBlock(changes) {
  Object.assign(selected.format, changes);
  drawBlock(selected);
  syncToolbar();
  scheduleSave();
}

function validSize(value, input, fallback) {
  return Number.isInteger(value) && value >= +input.min && value <= +input.max ? value : fallback;
}

function hasOption(select, value) {
  if (typeof value !== "string" && typeof value !== "number") return false;
  return Array.from(select.options).some(option => option.value === String(value));
}

function addBlock(value, format = {}) {
  const row = makeElement("div", "block");
  const field = makeElement("textarea", "block-text");
  field.rows = 1;
  field.spellcheck = false;
  field.setAttribute("aria-describedby", "block-help");
  field.value = value;
  row.append(field);
  blocks.append(row);
  const type = hasOption(kind, format.kind) ? format.kind : "Paragraph";
  const defaults = blockDefaults[type];
  const block = {
    id: nextId++, row, field,
    format: {
      kind: type, weight: hasOption(blockWeight, format.weight) ? Number(format.weight) : 400,
      italic: format.italic === true,
      underline: format.underline === true, strike: format.strike === true,
      size: validSize(format.size, blockSize, defaults.size),
      leading: hasOption(leading, format.leading) ? Number(format.leading) : defaults.leading,
      align: hasOption(align, format.align) ? format.align : "left",
      ink: typeof format.ink === "string" && /^#[0-9a-f]{6}$/i.test(format.ink) ? format.ink : "#18212b"
    }
  };
  textBlocks.push(block);
  field.addEventListener("focus", () => selectBlock(block));
  field.addEventListener("input", () => {
    fit(field);
    scheduleSave();
  });
  row.addEventListener("click", () => field.focus());
  drawBlock(block);
  return block;
}

byId("add-block").addEventListener("click", () => addBlock("").field.focus());
byId("remove-block").addEventListener("click", () => {
  const row = selected.row;
  const neighbor = row.previousElementSibling || row.nextElementSibling;
  textBlocks.splice(textBlocks.indexOf(selected), 1);
  row.remove();
  neighbor.querySelector("textarea").focus();
});
kind.addEventListener("change", () => updateBlock({ kind: kind.value, ...blockDefaults[kind.value] }));
blockWeight.addEventListener("change", () => updateBlock({ weight: +blockWeight.value }));
for (const tone of tones) {
  byId("block-" + tone).addEventListener("click", () => updateBlock({ [tone]: !selected.format[tone] }));
}
bindSize(blockSize, size => updateBlock({ size }), () => selected.format.size);
byId("smaller").addEventListener("click", () => updateBlock({ size: selected.format.size - 1 }));
byId("larger").addEventListener("click", () => updateBlock({ size: selected.format.size + 1 }));
leading.addEventListener("change", () => updateBlock({ leading: +leading.value }));
align.addEventListener("change", () => updateBlock({ align: align.value }));
ink.addEventListener("input", () => updateBlock({ ink: ink.value }));

const navLinks = [...document.querySelectorAll("nav a")];
const header = document.querySelector(".masthead");
function markSection() {
  const threshold = header.offsetHeight + 45;
  let current = navLinks[0];
  for (const link of navLinks) {
    if (document.querySelector(link.hash).getBoundingClientRect().top <= threshold) current = link;
  }
  if (window.innerHeight + window.scrollY >= document.documentElement.scrollHeight - 2) current = navLinks.at(-1);
  for (const link of navLinks) {
    if (link === current) link.setAttribute("aria-current", "location");
    else link.removeAttribute("aria-current");
  }
}
function fitAll() {
  for (const field of document.querySelectorAll("textarea")) fit(field);
  markSection();
}
function reportSave(message) {
  if (saveStatus.textContent !== message) saveStatus.textContent = message;
}

function scheduleSave() {
  // A single action can update several controls. Save their final values together.
  if (!initialized || savePending) return;
  savePending = true;
  queueMicrotask(() => {
    savePending = false;
    const draft = {
      sample: hero.value, size: +stylesRange.value, compare: faces.classList.contains("compare"),
      underline: under.checked, strike: strike.checked, scale: scaleFace.value,
      selected: textBlocks.indexOf(selected),
      blocks: textBlocks.map(({ field, format }) => ({ text: field.value, format }))
    };
    try {
      localStorage.setItem(storageKey, JSON.stringify(draft));
      reportSave("Saved in this browser");
    } catch {
      reportSave("Couldn’t save these edits. Copy your text before refreshing.");
    }
  });
}

function readDraft() {
  try {
    return JSON.parse(localStorage.getItem(storageKey)) || {};
  } catch {
    return {};
  }
}

function restoreDraft() {
  const draft = readDraft();
  const savedBlocks = Array.isArray(draft.blocks)
    ? draft.blocks.filter(block => typeof block?.text === "string") : [];
  if (savedBlocks.length) {
    for (const block of savedBlocks) addBlock(block.text, block.format || {});
  } else {
    addBlock("Notes from the shoreline", { kind: "Heading" });
    addBlock("The path bends around a low dune and the sea comes into view. By the harbour wall, a small blue boat lifts with each wave. We sit on the warm stone and listen.");
    addBlock("Field notes from the North Sea, late August.", { kind: "Caption" });
  }
  const index = Number.isInteger(draft.selected) ? draft.selected : 0;
  selectBlock(textBlocks[index] || textBlocks[0]);
  syncSample(typeof draft.sample === "string" ? draft.sample : samples.coast);
  setStylesSize(validSize(draft.size, stylesSize, 48));
  under.checked = draft.underline === true;
  strike.checked = draft.strike === true;
  const view = draft.compare === true ? "compare" : "all";
  document.querySelector('input[name="view"][value="' + view + '"]').checked = true;
  applyStyles();
  scaleFace.value = hasOption(scaleFace, draft.scale) ? draft.scale : "Regular";
  applyScaleFace();
  if (savedBlocks.length) reportSave("Saved in this browser");
  initialized = true;
}

restoreDraft();
markSection();
window.addEventListener("scroll", markSection, { passive: true });
window.addEventListener("resize", fitAll);
document.fonts.addEventListener("loadingdone", fitAll);
document.fonts.ready.then(fitAll);
