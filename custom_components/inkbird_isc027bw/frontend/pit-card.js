(() => {
  const tag = "inkbird-pit-card";
  if (customElements.get(tag)) return;

  const suffixes = {
    grill: ["sensor", "grill_temperature"],
    target: ["number", "grill_setpoint"],
    fan: ["switch", "fan_control"],
    output: ["sensor", "fan_output"],
    low: ["sensor", "grill_low_alarm_threshold"],
    high: ["sensor", "grill_high_alarm_threshold"],
    meat1: ["sensor", "meat_1_temperature"],
    meat2: ["sensor", "meat_2_temperature"],
    meat3: ["sensor", "meat_3_temperature"],
    alarm1: ["sensor", "meat_1_alarm_threshold"],
    alarm2: ["sensor", "meat_2_alarm_threshold"],
    alarm3: ["sensor", "meat_3_alarm_threshold"],
    probeTarget1: ["number", "meat_1_target"],
    probeTarget2: ["number", "meat_2_target"],
    probeTarget3: ["number", "meat_3_target"],
    connect: ["button", "connect"],
  };

  const probeMarkup = [1, 2, 3].map((probe) => `
        <div class="probe"><span class="label">Meat ${probe}</span><strong class="value" id="meat${probe}"></strong><span class="hint" id="alarm${probe}"></span>
          <form data-probe="${probe}" hidden>
            <input id="probe-target${probe}" aria-label="Meat ${probe} target" type="number" required>
            <button type="submit" aria-label="Set Meat ${probe} target">Set</button>
          </form></div>`).join("");

  const template = document.createElement("template");
  template.innerHTML = `
    <style>
      :host { display: block; margin: 16px; }
      ha-card {
        --pit-accent:#ffab70; --pit-muted:#c4bbb4;
        background: radial-gradient(ellipse at 0 0,#4b3024 0,transparent 55%),#211e1c;
        color:#fff7ee; border:1px solid #544438; border-radius:20px; padding:20px;
        font: inherit; overflow:hidden;
      }
      * { box-sizing:border-box; }
      header, .main, .fan { display:flex; align-items:center; justify-content:space-between; gap:14px; }
      h2 { margin:0; font-size:19px; font-weight:650; letter-spacing:-.02em; }
      header ha-icon { color:var(--pit-accent); }
      .main { margin:22px 0 16px; align-items:flex-end; flex-wrap:wrap; }
      .label,.hint { display:block; color:var(--pit-muted); font-size:12px; }
      .pit-temp { margin:3px 0; font-size:clamp(34px,8vw,54px); font-weight:700; line-height:1; }
      .pit-temp,.value { font-variant-numeric:tabular-nums; }
      .target label { margin-bottom:5px; }
      .target div { display:flex; gap:6px; }
      input,button {
        min-height:38px; border:1px solid #6d5647; border-radius:8px; background:#302925;
        color:inherit; font:inherit; padding:5px 9px;
      }
      input { width:78px; }
      button { cursor:pointer; }
      button:hover:enabled { border-color:var(--pit-accent); }
      button:focus-visible,input:focus-visible { outline:2px solid var(--pit-accent); outline-offset:2px; }
      button:disabled,input:disabled { opacity:.58; cursor:default; }
      .apply { color:#241810; background:var(--pit-accent); font-weight:700; }
      .probes { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:6px; }
      .probe { background:#302925; border-radius:10px; padding:9px; min-width:0; }
      .value { display:block; margin:4px 0; font-size:clamp(14px,3.3vw,22px); font-weight:650; }
      .probe form { display:flex; flex-wrap:wrap; gap:4px; margin-top:6px; }
      .probe input { width:100%; min-width:0; }
      .probe button { width:100%; }
      .fan { margin-top:16px; }
      .fan-readout { flex:1; min-width:0; }
      .fan-switch { display:flex; align-items:center; gap:8px; cursor:pointer; }
      .fan-switch input {
        appearance:none; position:relative; width:40px; height:24px; min-height:0;
        margin:0; padding:0; border-radius:999px; cursor:inherit;
      }
      .fan-switch input::before {
        content:""; position:absolute; top:3px; left:3px; width:16px; height:16px;
        background:#fff7ee; border-radius:50%;
      }
      .fan-switch input:checked { background:var(--pit-accent); }
      .fan-switch input:checked::before { left:19px; background:#241810; }
      progress { width:100%; height:7px; accent-color:var(--pit-accent); display:block; margin-top:7px; }
      .presets { display:flex; flex-wrap:wrap; justify-content:center; gap:6px; margin:0 0 10px; }
      .presets button { min-height:34px; padding:5px 12px; }
      .presets button.active { background:var(--pit-accent); color:#241810; border-color:#fff7ee; box-shadow:0 0 0 2px rgba(255,171,112,.5); font-weight:700; }
      .spin { display:inline-block; width:11px; height:11px; margin-right:7px; vertical-align:-1px; border:2px solid currentColor; border-right-color:transparent; border-radius:50%; animation:pit-spin .8s linear infinite; }
      @keyframes pit-spin { to { transform:rotate(360deg); } }
      .editor { display:grid; grid-template-columns:repeat(auto-fit,minmax(120px,1fr)); gap:10px; margin:0 0 14px; padding:12px; background:#302925; border:1px solid #6d5647; border-radius:12px; }
      .editor .wide, .editor .actions { grid-column:1 / -1; }
      .editor .actions { display:flex; justify-content:flex-end; gap:8px; }
      .field { display:flex; flex-direction:column; gap:4px; font-size:12px; color:var(--pit-muted); }
      .field input { width:100%; }
      .presets button.confirm { border-color:var(--pit-accent); color:var(--pit-accent); }
      .presets button[data-dismiss] { background:transparent; border-style:dashed; color:var(--pit-muted); }
      .chart { margin-top:16px; }
      .chart svg { display:block; width:100%; height:auto; }
      .chart .key { display:flex; flex-wrap:wrap; justify-content:center; text-align:center; gap:6px 18px; margin-top:10px; font-size:16px; color:var(--pit-muted); }
      .chart .key b { font-weight:650; }
      .status { margin:12px 0 0; color:var(--pit-accent); font-size:12px; }
      #connect { width:100%; margin-top:12px; }
      [hidden] { display:none !important; }
    </style>
    <ha-card>
      <header><h2 id="title"></h2><ha-icon icon="mdi:grill"></ha-icon></header>
      <div class="main">
        <div><span class="label">Grill</span><div class="pit-temp" id="grill"></div>
          <span class="hint" id="limits"></span></div>
        <form class="target">
          <label class="label" for="target" id="target-label">Setpoint</label>
          <div><input id="target" type="number" required><button type="submit" class="apply">Set</button></div>
        </form>
      </div>
      <div class="presets" id="presets" hidden></div>
      <form class="editor" id="editor" hidden>
        <label class="field wide">Name<input name="name" maxlength="40" required></label>
        <label class="field">Grill °F<input name="grill" type="number" step="1" required></label>
        <label class="field">Meat 1 °F<input name="m1" type="number" step="1"></label>
        <label class="field">Meat 2 °F<input name="m2" type="number" step="1"></label>
        <label class="field">Meat 3 °F<input name="m3" type="number" step="1"></label>
        <div class="actions"><button type="submit" class="apply">Save preset</button><button type="button" id="editor-cancel">Cancel</button></div>
      </form>
      <div class="probes">${probeMarkup}
      </div>
      <div class="fan">
        <div class="fan-readout"><span class="label" id="output"></span><progress aria-label="Fan output" max="100"></progress></div>
        <label class="fan-switch"><span class="label">Automatic fan</span><input id="fan" type="checkbox" role="switch"></label>
      </div>
      <div class="chart" hidden>
        <svg viewBox="0 0 960 360" preserveAspectRatio="xMidYMid meet" role="img" aria-label="Grill temperature and fan history"></svg>
        <div class="key"></div>
      </div>
      <p class="status" role="status"></p>
      <button type="button" id="connect" hidden>Connect</button>
    </ha-card>`;

  class InkbirdPitCard extends HTMLElement {
    constructor() {
      super();
      this.attachShadow({ mode: "open" }).append(template.content.cloneNode(true));
      this.root = this.shadowRoot;
      this.input = this.root.getElementById("target");
      this.root.querySelector("form").addEventListener("submit", (event) => {
        event.preventDefault();
        if (this.input.disabled || !this.input.checkValidity()) return;
        this.run("number", "set_value", this.entities.target, { value: Number(this.input.value) });
      });
      for (const form of this.root.querySelectorAll("[data-probe]")) {
        form.addEventListener("submit", (event) => {
          event.preventDefault();
          const input = form.querySelector("input");
          if (input.disabled || !input.checkValidity()) return;
          this.run("number", "set_value", this.entities["probeTarget" + form.dataset.probe],
            { value: Number(input.value) });
        });
      }
      const presets = this.root.getElementById("presets");
      let pressTimer = null;
      const cancelPress = () => { clearTimeout(pressTimer); pressTimer = null; };
      presets.addEventListener("pointerdown", (event) => {
        this.longPressFired = false;
        cancelPress();
        const button = event.target.closest("button[data-preset]");
        if (!button || button.disabled) return;
        const id = button.dataset.preset;
        pressTimer = setTimeout(() => {
          this.longPressFired = true;
          this.editPreset(id);
        }, 600);
      });
      for (const type of ["pointerup", "pointerleave", "pointercancel"]) presets.addEventListener(type, cancelPress);
      presets.addEventListener("contextmenu", (event) => {
        if (event.target.closest("button[data-preset]")) event.preventDefault();
      });
      presets.addEventListener("click", (event) => {
        if (this.longPressFired) { this.longPressFired = false; return; }
        const button = event.target.closest("button");
        if (!button) return;
        if (button.hasAttribute("data-update")) this.updatePreset(button.dataset.update);
        else if (button.hasAttribute("data-dismiss")) { this.dismissedKey = this.currentSettingsKey(); this.refresh(); }
        else if (button.dataset.preset) this.applyPreset(button.dataset.preset);
      });
      this.root.getElementById("editor").addEventListener("submit", (event) => {
        event.preventDefault();
        this.saveEdit();
      });
      this.root.getElementById("editor-cancel").addEventListener("click", () => this.closeEditor());
      this.root.getElementById("fan").addEventListener("change", (event) => {
        const requested = event.currentTarget.checked;
        this.run("switch", requested ? "turn_on" : "turn_off", this.entities.fan);
      });
      this.root.getElementById("connect").addEventListener("click", () => {
        this.start();
      });
    }

    static getStubConfig() { return { title: "Pit dashboard" }; }
    getCardSize() { return 7; }

    setConfig(config) {
      this.config = config;
      this.refresh();
    }

    set hass(hass) {
      this.home = hass;
      this.refresh();
    }

    connectedCallback() {
      this.armConnect = true;
      this.refresh();
      this.loadChart();
      this.loadPresets();
      this.presetTimer = setInterval(() => this.loadPresets(), 30000);
      this.timer = setInterval(() => this.refresh(), 5000);
      this.chartTimer = setInterval(() => this.loadChart(), 60000);
    }

    disconnectedCallback() { clearInterval(this.timer); clearInterval(this.chartTimer); clearInterval(this.presetTimer); }

    presetEntities() {
      return (this.presetState?.slots || [])
        .map((slot, index) => (slot && slot.name ? String(index + 1) : null))
        .filter(Boolean);
    }

    presetData(id) {
      return this.presetState?.slots?.[Number(id) - 1] || {};
    }

    async loadPresets() {
      if (!this.home || this.presetLoading) return;
      this.presetLoading = true;
      try {
        this.presetState = await this.home.callWS({ type: "inkbird_isc027bw/presets/list" });
      } catch (error) {
        this.error = error?.message || "Presets could not be loaded.";
      } finally {
        this.presetLoading = false;
        this.refresh();
      }
    }

    renderPresets() {
      const box = this.root.getElementById("presets");
      const ids = this.presetEntities();
      if (!this.home || !ids.length) { box.hidden = true; return; }
      const busy = !!this.pending || !this.entities?.target;
      const esc = (text) => String(text).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
      const buttons = ids
        .filter((id) => this.presetData(id).name)
        .map((id) => `<button type="button" data-preset="${id}" class="${this.presetActive(id) ? "active" : ""}" ${busy ? "disabled" : ""}>${this.pending && this.applying === id ? '<span class="spin"></span>' : ""}${esc(this.presetData(id).name)}</button>`)
        .join("");
      const drift = this.driftPreset();
      const confirm = drift
        ? `<button type="button" class="confirm" data-update="${drift}" ${busy ? "disabled" : ""}>Update ${esc(this.presetData(drift).name)} to these temps</button>`
          + `<button type="button" data-dismiss ${busy ? "disabled" : ""}>Not now</button>`
        : "";
      box.innerHTML = buttons + confirm;
      box.hidden = false;
    }

    presetProbes(preset) {
      const targets = [preset.m1, preset.m2, preset.m3].map((v) => (v === undefined ? null : v));
      const defined = targets.filter((v) => v !== null);
      if (defined.length !== 1) return targets;
      // A single temperature applies to every probe that is plugged in.
      const active = [1, 2, 3].filter((i) => Number.isFinite(Number(this.entities?.["meat" + i]?.state)));
      if (!active.length) return targets;
      return [1, 2, 3].map((i) => (active.includes(i) ? defined[0] : null));
    }

    currentSettingsKey() {
      const e = this.entities || {};
      return JSON.stringify([e.target?.state, e.probeTarget1?.state, e.probeTarget2?.state, e.probeTarget3?.state]);
    }

    driftPreset() {
      const chosen = this.presetState?.active;
      if (!chosen || !this.presetEntities().includes(chosen)) return null;
      if (!Number.isFinite(Number(this.entities?.target?.state))) return null;
      if (this.presetActive(chosen)) return null;
      if (this.dismissedKey === this.currentSettingsKey()) return null;
      return chosen;
    }

    presetActive(id) {
      const chosen = this.presetState?.active;
      if (chosen && chosen !== id) return false;
      const preset = this.presetData(id);
      const close = (entity, value) => value === null || value === undefined
        || Math.abs(Number(entity?.state) - Number(value)) < 0.5;
      const e = this.entities || {};
      const probes = this.presetProbes(preset);
      return close(e.target, preset.grill) && close(e.probeTarget1, probes[0])
        && close(e.probeTarget2, probes[1]) && close(e.probeTarget3, probes[2]);
    }

    numberOrNull(entity) {
      const value = Number(entity?.state);
      return Number.isFinite(value) ? value : null;
    }

    async applyPreset(id) {
      const preset = this.presetData(id);
      if (!preset.name || this.pending) return;
      const probes = this.presetProbes(preset);
      const steps = [
        ["target", preset.grill],
        ["probeTarget1", probes[0]],
        ["probeTarget2", probes[1]],
        ["probeTarget3", probes[2]],
      ];
      this.applying = id;
      this.dismissedKey = null;
      this.pending = true;
      this.error = "";
      this.refresh();
      try {
        for (const [key, value] of steps) {
          const entity = this.entities?.[key];
          if (!entity || value === null || value === undefined) continue;
          const min = Number(entity.attributes.min ?? -Infinity);
          const max = Number(entity.attributes.max ?? Infinity);
          const clamped = Math.min(Math.max(Number(value), min), max);
          await this.home.callService("number", "set_value", { entity_id: entity.entity_id, value: clamped });
        }
        this.presetState = await this.home.callWS({ type: "inkbird_isc027bw/presets/activate", slot: Number(id) });
      } catch (error) {
        this.error = error?.message || "The preset could not be applied.";
      } finally {
        this.pending = false;
        this.refresh();
      }
    }

    async storePreset(id, value) {
      this.presetState = await this.home.callWS({
        type: "inkbird_isc027bw/presets/save",
        slot: Number(id),
        preset: value,
      });
    }

    async writePreset(slot, name) {
      const value = {
        name,
        grill: this.numberOrNull(this.entities.target),
        m1: this.numberOrNull(this.entities.probeTarget1),
        m2: this.numberOrNull(this.entities.probeTarget2),
        m3: this.numberOrNull(this.entities.probeTarget3),
      };
      try {
        await this.storePreset(slot, value);
        this.error = "";
        this.dismissedKey = null;
      } catch (error) {
        this.error = error?.message || "The preset could not be saved.";
      }
      this.refresh();
    }

    async updatePreset(slot) {
      if (!this.home || !this.presetEntities().includes(slot)) return;
      await this.writePreset(slot, this.presetData(slot).name);
    }

    editPreset(id) {
      if (this.pending || !this.presetEntities().includes(id)) return;
      const data = this.presetData(id);
      const form = this.root.getElementById("editor");
      this.editing = id;
      form.elements.name.value = data.name || "";
      form.elements.grill.value = data.grill ?? "";
      form.elements.m1.value = data.m1 ?? "";
      form.elements.m2.value = data.m2 ?? "";
      form.elements.m3.value = data.m3 ?? "";
      form.hidden = false;
      this.error = "";
      form.elements.name.focus();
      this.refresh();
    }

    closeEditor() {
      this.editing = null;
      this.root.getElementById("editor").hidden = true;
      this.refresh();
    }

    async saveEdit() {
      const id = this.editing;
      if (!id || !this.home) return;
      const f = this.root.getElementById("editor").elements;
      const name = String(f.name.value || "").trim().slice(0, 40);
      const read = (el) => {
        const text = String(el.value || "").trim();
        return text === "" ? null : Number(text);
      };
      const value = { name, grill: read(f.grill), m1: read(f.m1), m2: read(f.m2), m3: read(f.m3) };
      const numbers = [value.grill, value.m1, value.m2, value.m3];
      if (!name || !Number.isFinite(value.grill) || numbers.some((v) => v !== null && !Number.isFinite(v))) {
        this.error = "Name and grill temperature are required, and temps must be numbers.";
        this.refresh();
        return;
      }
      try {
        await this.storePreset(id, value);
        this.error = "";
        this.closeEditor();
      } catch (error) {
        this.error = error?.message || "The preset could not be saved.";
        this.refresh();
      }
    }

    chartEntities() {
      return ["grill", "meat1", "meat2", "meat3", "target", "output"]
        .map((key) => this.entities?.[key]?.entity_id)
        .filter(Boolean);
    }

    async loadChart() {
      const ids = this.chartEntities();
      if (!this.home || !ids.length || this.chartLoading) return;
      this.chartLoading = true;
      this.chartAt = Date.now();
      this.chartError = "";
      try {
        const end = new Date();
        const start = new Date(end.getTime() - 12 * 3600 * 1000);
        const result = await this.home.callWS({
          type: "history/history_during_period",
          start_time: start.toISOString(),
          end_time: end.toISOString(),
          entity_ids: ids,
          minimal_response: true,
          no_attributes: true,
          significant_changes_only: false,
        });
        this.chart = { result, start: start.getTime(), end: end.getTime() };
      } catch (error) {
        this.chart = null;
        this.chartError = error?.message || "History could not be loaded.";
      } finally {
        this.chartLoading = false;
        this.drawChart();
      }
    }

    chartPoints(entityId) {
      const rows = this.chart?.result?.[entityId] || [];
      const points = [];
      for (const row of rows) {
        const value = parseFloat(row.s ?? row.state);
        if (!Number.isFinite(value)) continue;
        const ts = row.lu !== undefined ? row.lu * 1000 : new Date(row.last_changed || row.last_updated).getTime();
        points.push([ts, value]);
      }
      return points;
    }

    drawChart() {
      const box = this.root.querySelector(".chart");
      const svg = box.querySelector("svg");
      const note = (text) => {
        svg.innerHTML = "";
        box.querySelector(".key").textContent = text;
        box.hidden = false;
      };
      if (!this.entities) return;
      if (!this.chart) { note(this.chartError || "Loading history…"); return; }
      const e = this.entities;
      const series = [
        { id: e.grill?.entity_id, color: "#ff4d4d", width: 2.4 },
        { id: e.meat1?.entity_id, color: "#f5f5f5", width: 1.6 },
        { id: e.meat2?.entity_id, color: "#ff9f43", width: 1.6 },
        { id: e.meat3?.entity_id, color: "#ffd166", width: 1.6 },
        { id: e.target?.entity_id, color: "#f5f5f5", width: 1.4, dash: true },
      ].filter((s) => s.id).map((s) => ({ ...s, points: this.chartPoints(s.id) }));
      const fan = e.output?.entity_id ? this.chartPoints(e.output.entity_id) : [];
      if (!series.some((s) => s.points.length) && !fan.length) { note("No history yet for the grill and fan."); return; }

      const W = 960, H = 360, left = 64, right = 12, top = 14, bottom = 34;
      const plotW = W - left - right, plotH = H - top - bottom;
      const { start, end } = this.chart;
      const xOf = (ts) => left + ((ts - start) / (end - start)) * plotW;

      const values = series.flatMap((s) => s.points.map((p) => p[1]));
      const yMin = 0;
      const yMax = Math.max(100, Math.ceil((Math.max(...values, 100) * 1.06) / 25) * 25);
      const yOf = (v) => top + (1 - Math.min(Math.max(v, yMin), yMax) / yMax) * plotH;

      const path = (points, yFn) => points
        .map(([ts, v], i) => `${i ? "L" : "M"}${xOf(ts).toFixed(1)},${yFn(v).toFixed(1)}`).join(" ");

      let markup = "";
      for (let i = 0; i <= 4; i++) {
        const py = top + (plotH * i) / 4;
        const v = Math.round(yMax - (yMax * i) / 4);
        markup += `<line x1="${left}" x2="${W - right}" y1="${py.toFixed(1)}" y2="${py.toFixed(1)}" stroke="rgba(255,247,238,0.1)"/>`;
        markup += `<text x="${left - 6}" y="${(py + 4).toFixed(1)}" text-anchor="end" fill="#c4bbb4" font-size="20">${v}</text>`;
      }
      const step = 3 * 3600 * 1000;
      for (let t = Math.ceil(start / step) * step; t <= end; t += step) {
        const d = new Date(t);
        markup += `<text x="${xOf(t).toFixed(1)}" y="${H - 6}" text-anchor="middle" fill="#c4bbb4" font-size="20">${d.getHours()}:00</text>`;
      }
      if (fan.length) {
        const base = (top + plotH).toFixed(1);
        const pts = fan.map(([ts, v]) => `${xOf(ts).toFixed(1)},${yOf(v).toFixed(1)}`);
        markup += `<polygon points="${xOf(fan[0][0]).toFixed(1)},${base} ${pts.join(" ")} ${xOf(fan[fan.length - 1][0]).toFixed(1)},${base}" fill="#4ea8de" fill-opacity="0.22"/>`;
        markup += `<path d="${path(fan, yOf)}" fill="none" stroke="#4ea8de" stroke-width="1.6"/>`;
      }
      for (const s of series) {
        if (!s.points.length) continue;
        markup += `<path d="${path(s.points, yOf)}" fill="none" stroke="${s.color}" stroke-width="${s.width}"${s.dash ? ' stroke-dasharray="5 4"' : ""}/>`;
      }
      svg.innerHTML = markup;

      const reading = (entity, unit) => Number.isFinite(Number(entity?.state)) ? `${Number(entity.state).toFixed(1)}${unit}` : "—";
      const key = [
        ["#ff4d4d", "Grill", reading(e.grill, "°")],
        ["#f5f5f5", "Meat 1", reading(e.meat1, "°")],
        ["#ff9f43", "Meat 2", reading(e.meat2, "°")],
        ["#ffd166", "Meat 3", reading(e.meat3, "°")],
        ["#f5f5f5", "Set", reading(e.target, "°")],
        ["#4ea8de", "Fan", Number.isFinite(Number(e.output?.state)) ? `${e.output.state}%` : "—"],
      ];
      box.querySelector(".key").innerHTML = key
        .map(([color, name, value]) => `<span><b style="color:${color}">${name}</b> ${value}</span>`).join("");
      box.hidden = false;
    }

    resolve(key) {
      const override = this.config.entities?.[key];
      if (override) return this.home.states[override];
      const [domain, suffix] = suffixes[key];
      const ids = Object.keys(this.home.states).filter((id) => {
        if (!id.startsWith(domain + ".") || !id.endsWith("_" + suffix)) return false;
        if (this.config.device_id) return this.home.entities?.[id]?.device_id === this.config.device_id;
        return id.includes("inkbird_isc_027bw") || id.includes("inkbird_isc027bw");
      });
      return ids.length === 1 ? this.home.states[ids[0]] : undefined;
    }

    temperature(entity) {
      if (!entity || !Number.isFinite(Number(entity.state))) return "—";
      return `${Number(entity.state).toFixed(1)} ${entity.attributes.unit_of_measurement ?? ""}`.trim();
    }

    fillNumber(input, entity, enabled) {
      const value = Number(entity?.state);
      const attrs = entity?.attributes ?? {};
      input.min = attrs.min ?? "";
      input.max = attrs.max ?? "";
      input.step = "any";
      if (this.root.activeElement !== input) input.value = Number.isFinite(value) ? String(value) : "";
      input.disabled = !enabled;
    }

    refresh() {
      if (!this.config || !this.home) return;
      this.entities = Object.fromEntries(Object.keys(suffixes).map((key) => [key, this.resolve(key)]));
      const e = this.entities;
      const text = (id, value) => { this.root.getElementById(id).textContent = value; };
      text("title", this.config.title || "Pit dashboard");
      text("grill", this.temperature(e.grill));
      text("limits", `Low ${this.temperature(e.low)} · High ${this.temperature(e.high)}`);
      for (const index of [1, 2, 3]) {
        text("meat" + index, this.temperature(e["meat" + index]));
        text("alarm" + index, `Alarm ${this.temperature(e["alarm" + index])}`);
      }

      const output = Number(e.output?.state);
      text("output", Number.isFinite(output) ? `Fan output · ${output}%` : "Fan output · —");
      this.root.querySelector("progress").value = Number.isFinite(output) ? output : 0;
      const fan = this.root.getElementById("fan");
      const fanKnown = ["on", "off"].includes(e.fan?.state);
      fan.checked = e.fan?.state === "on";

      const control = e.target?.attributes;
      const reportedAt = control?.temperature_reported_at;
      const temperatureFresh = typeof reportedAt === "number" && Date.now() / 1000 - reportedAt <= 120;
      const ready = control?.settings_ready && temperatureFresh;
      for (const form of this.root.querySelectorAll("[data-probe]")) {
        const entity = e["probeTarget" + form.dataset.probe];
        const input = form.querySelector("input");
        form.hidden = !entity;
        this.fillNumber(input, entity, ready && !this.pending && entity?.state !== "unavailable");
        form.querySelector("button").disabled = input.disabled;
      }
      const targetKnown = Number.isFinite(Number(e.target?.state));
      text("target-label", `Setpoint ${e.target?.attributes.unit_of_measurement ?? ""}`.trim());
      this.fillNumber(this.input, e.target, ready && targetKnown && !this.pending);
      this.root.querySelector(".apply").disabled = this.input.disabled;
      fan.disabled = !ready || !fanKnown || !!this.pending;

      const linked = !!control?.connected;
      const connecting = !!control?.connecting;
      const connect = this.root.getElementById("connect");
      connect.hidden = linked || connecting || !e.connect || !e.grill;
      connect.disabled = !!this.pending || !!this.starting;
      if (this.armConnect && e.connect && e.grill && !linked && !connecting && !this.pending) {
        this.armConnect = false;
        this.start();
      }

      this.renderPresets();
      if (!this.chart && !this.chartLoading && Date.now() - (this.chartAt || 0) > 30000) this.loadChart();
      this.drawChart();

      const status = this.root.querySelector(".status");
      status.textContent = this.error || (this.pending ? "Waiting for controller…" : !e.grill
        ? "Select one Inkbird using device_id or entity overrides."
        : !e.target || !e.fan ? "Setpoint or fan control entity unavailable."
        : connecting ? "Connecting…"
        : !linked ? "Controller is off."
        : e.target.attributes.last_known
          ? "Showing last known settings. To unlock controls, toggle the fan on the grill, then toggle it back."
          : !control?.settings_ready ? "To unlock controls, toggle the fan on the grill, then toggle it back."
          : !temperatureFresh ? "Waiting for a recent temperature reading." : "");
      status.hidden = !status.textContent;
    }

    async start() {
      const entity = this.entities?.connect;
      if (!entity || this.starting || this.entities.target?.attributes.connecting) return;
      this.starting = true;
      this.error = "";
      try {
        await this.home.callService("button", "press", { entity_id: entity.entity_id });
      } catch (error) {
        this.error = error?.message || "Could not connect.";
      } finally {
        this.starting = false;
        this.refresh();
      }
    }

    async run(domain, service, entity, data = {}) {
      if (this.pending || !entity) return;
      this.pending = true;
      this.error = "";
      this.refresh();
      try {
        await this.home.callService(domain, service, { ...data, entity_id: entity.entity_id });
      } catch (error) {
        this.error = error?.message || "The controller did not confirm the change.";
      } finally {
        this.pending = false;
        this.refresh();
      }
    }
  }

  customElements.define(tag, InkbirdPitCard);
  window.customCards ??= [];
  window.customCards.push({
    type: tag,
    name: "Inkbird Pit Dashboard",
    description: "Grill temperature, meat probes, setpoint, and fan control",
  });
})();
