const labels = new Intl.NumberFormat("zh-CN", { maximumFractionDigits: 3 });
const format = (value, unit = "") =>
  typeof value === "number" && Number.isFinite(value)
    ? `${labels.format(value)}${unit ? " " + unit : ""}` : "—";

const styles = `
  [hidden] { display: none !important; }
  ha-card { padding: 16px; color: var(--primary-text-color); }
  header, .section-head { display: flex; align-items: center; justify-content: space-between; gap: 10px; }
  .identity { display: flex; align-items: center; gap: 10px; }
  .identity img { width: 38px; height: 38px; border-radius: 9px; }
  h2, h3, p { margin: 0; }
  h2 { font-size: 17px; line-height: 1.3; }
  h3 { font-size: 14px; font-weight: 650; }
  .muted, .metric span { color: var(--secondary-text-color); font-size: 12px; }
  .status { color: var(--secondary-text-color); background: var(--secondary-background-color); border-radius: 20px; padding: 3px 9px; font-size: 12px; }
  .metrics { display: grid; grid-template-columns: repeat(3, minmax(0,1fr)); gap: 8px; margin-top: 14px; }
  .metric, .panel { border: 1px solid var(--divider-color); border-radius: 12px; padding: 10px; }
  .metric strong { display: block; margin-top: 3px; font-size: 17px; overflow-wrap: anywhere; }
  .panel { margin-top: 12px; }
  select { padding: 4px; max-width: 100%; color: var(--primary-text-color); background: var(--card-background-color); border: 1px solid var(--divider-color); border-radius: 6px; }
  .scroll { overflow-x: auto; margin-block: 8px; }
  .bars { min-width: 28rem; display: grid; grid-auto-flow: column; grid-auto-columns: minmax(0,1fr); gap: 3px; }
  .day { cursor: pointer; border: 0; background: none; padding: 0; color: var(--secondary-text-color); display: grid; grid-template-rows: 64px auto; align-items: end; gap: 4px; text-align: center; font-size: 9px; }
  .bar { display: block; margin: 0 13%; border-radius: 3px 3px 1px 1px; background: var(--info-color, #168bc0); }
  .missing { background: var(--divider-color); }
  summary { cursor: pointer; font-weight: 650; }
  .bill { display: grid; grid-template-columns: repeat(2,minmax(0,1fr)); gap: 5px 12px; padding: 9px 0; border-bottom: 1px solid var(--divider-color); }
  .bill:last-child { border: 0; }
  .bill h3, .bill .reading { grid-column: 1 / -1; }
  .bill p { font-size: 13px; }
  footer { margin-top: 12px; }
  @media (max-width: 340px) { .metrics { grid-template-columns: repeat(2,minmax(0,1fr)); } }
`;

function node(tag, className = "", text = "") {
  const element = document.createElement(tag);
  element.className = className;
  element.textContent = text;
  return element;
}

class ShenzhenWaterCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
  }

  static getStubConfig(hass) {
    const sensors = Object.values(hass.states);
    const entity = sensors.find((state) => state.entity_id.startsWith("sensor.") &&
      Array.isArray(state.attributes.bills) &&
      (state.attributes.calendar || state.attributes.friendly_name?.includes("深圳水务")));
    return { entity: entity?.entity_id || "" };
  }

  static getConfigElement() {
    return document.createElement("shenzhen-water-card-editor");
  }

  setConfig(config) {
    if (config.entity && !config.entity.startsWith("sensor.")) {
      throw new Error("请选择「本期账单合计」传感器作为 entity");
    }
    this.config = config;
    this.render();
  }

  set hass(hass) {
    const unchanged = this._hass?.states[this.config?.entity] === hass.states[this.config?.entity] &&
      this._hass?.states[this.config?.refresh_entity] === hass.states[this.config?.refresh_entity];
    if (this._hass && unchanged) return;
    this._hass = hass;
    this.render();
  }

  getCardSize() { return 6; }

  render() {
    if (!this.config || !this._hass) return;
    const entity = this._hass.states[this.config.entity];
    const refresh = this._hass.states[this.config.refresh_entity];
    const attributes = entity?.attributes || {};
    const bills = Array.isArray(attributes.bills) ? attributes.bills : [];
    const latest = bills.at(-1);
    const card = node("ha-card");
    const header = node("header");
    const identity = node("div", "identity");
    const icon = node("img");
    icon.alt = "";
    icon.src = "/shenzhen_water_group/icon.png?v=1.2.0";
    const title = node("div");
    title.append(node("h2", "", this.config.title || "深圳水务"),
      node("p", "muted", latest?.month ? `最近账期 ${latest.month}` : "用水账单与日历"));
    identity.append(icon, title);
    header.append(identity);
    const ready = entity && entity.state !== "unavailable";
    header.append(node("span", "status",
      !this.config.entity ? "请选择账单实体" : !ready ? "数据暂不可用" : latest?.status || "账单"));
    card.append(header);

    if (ready) {
      const metrics = node("div", "metrics");
      for (const [label, value] of [
        ["当前应缴", format(latest?.due, "元")],
        ["账期用水", format(latest?.cubicMeters, "m³")],
        ["账单合计", format(latest?.totalCost, "元")],
      ]) {
        const metric = node("div", "metric");
        metric.append(node("span", "", label), node("strong", "", value));
        metrics.append(metric);
      }
      card.append(metrics, this.calendar(attributes.calendar), this.bills(bills));
    }
    if (refresh && Number.isFinite(Date.parse(refresh.state))) {
      card.append(node("footer", "muted",
        "最近成功刷新 · " + new Date(refresh.state).toLocaleString(this._hass.language)));
    }
    this.shadowRoot.replaceChildren(node("style", "", styles), card);
  }

  calendar(calendar = {}) {
    const panel = node("section", "panel");
    const heading = node("div", "section-head");
    heading.append(node("h3", "", "每日用水"));
    panel.append(heading);
    const months = Object.keys(calendar.months || {}).sort().reverse();
    if (!months.length) {
      const text = {
        unavailable: "用水日历暂不可用",
        no_meter: "未查到可用水表",
        unsupported_meter: "此户号暂无法读取单表日历",
        partial: "暂时未获取到日历数据",
      };
      panel.append(node("p", "muted", text[calendar.status] || "暂无每日用水记录"));
      return panel;
    }

    const month = months.includes(this.selectedMonth) ? this.selectedMonth : months[0];
    const select = node("select");
    select.setAttribute("aria-label", "用水月份");
    for (const value of months) {
      const option = node("option", "", value);
      option.value = value;
      select.append(option);
    }
    select.value = month;
    select.addEventListener("change", () => {
      this.selectedMonth = select.value;
      this.render();
      this.shadowRoot.querySelector("select")?.focus();
    });
    heading.append(select);

    const data = calendar.months[month];
    const rows = new Map(data.days.map((row) => [row.day, row]));
    const max = Math.max(1e-9, ...data.days.map((row) => row.quantity));
    const [year, monthNumber] = month.split("-").map(Number);
    const days = new Date(Date.UTC(year, monthNumber, 0)).getUTCDate();
    const scroller = node("div", "scroll");
    const bars = node("div", "bars");
    const value = node("p", "muted");
    value.setAttribute("aria-live", "polite");
    for (let day = 1; day <= days; day++) {
      const row = rows.get(day);
      const group = node("button", "day");
      group.type = "button";
      const bar = node("span", row ? "bar" : "bar missing");
      bar.style.height = row ? `${Math.max(3, 60 * row.quantity / max)}px` : "1px";
      group.title = row ? `${day} 日 · ${format(row.quantity)}${row.ladder ? " · 阶梯 " + row.ladder : ""}`
        : `${day} 日 · 无记录`;
      group.setAttribute("aria-label", group.title);
      group.addEventListener("click", () => { value.textContent = group.title; });
      group.append(bar, node("span", "", String(day)));
      bars.append(group);
    }
    scroller.append(bars);
    panel.append(scroller);
    const captions = [`${data.days.length} 天有记录`];
    if (data.loaded_date) captions.push(`加载日期 ${data.loaded_date}`);
    if (calendar.status === "unavailable" || calendar.month_status?.[month] === "stale") {
      captions.push("显示上次获取的数据");
    }
    value.textContent = captions.join(" · ");
    panel.append(value);
    return panel;
  }

  bills(bills) {
    const details = node("details", "panel");
    details.open = Boolean(this.detailsOpen);
    details.addEventListener("toggle", () => { this.detailsOpen = details.open; });
    details.append(node("summary", "", `账单与抄表明细（${bills.length} 期）`));
    for (const bill of [...bills].reverse()) {
      const row = node("article", "bill");
      row.append(node("h3", "", bill.month));
      for (const [label, field, unit] of [
        ["合计", "totalCost", "元"], ["用水", "cubicMeters", "m³"],
        ["水费", "waterCost", "元"], ["污水处理费", "sewageCost", "元"],
        ["垃圾处理费", "garbageCost", "元"], ["当前应缴", "due", "元"],
      ]) row.append(node("p", "", `${label} · ${format(bill[field], unit)}`));
      for (const reading of bill.readings || []) {
        if (reading.current != null) row.append(node("p", "reading muted",
          `${reading.currentDate || "抄表"} · ${format(reading.previous, "m³")} → ${format(reading.current, "m³")}`));
      }
      details.append(row);
    }
    return details;
  }
}

class ShenzhenWaterCardEditor extends HTMLElement {
  setConfig(config) { this.config = config; this.render(); }
  set hass(hass) {
    this._hass = hass;
    for (const picker of this.querySelectorAll("ha-entity-picker")) picker.hass = hass;
    if (!this.children.length) this.render();
  }

  render() {
    if (!this.config || !this._hass) return;
    const fields = [];
    for (const [key, label] of [["entity", "本期账单合计"], ["refresh_entity", "最近成功刷新（可选）"]]) {
      const picker = node("ha-entity-picker");
      picker.hass = this._hass;
      picker.label = label;
      picker.includeDomains = ["sensor"];
      picker.value = this.config[key] || "";
      picker.addEventListener("value-changed", (event) => {
        const config = { ...this.config, [key]: event.detail.value || "" };
        this.dispatchEvent(new CustomEvent("config-changed", { detail: { config }, bubbles: true, composed: true }));
      });
      fields.push(picker);
    }
    this.replaceChildren(...fields);
  }
}

if (!customElements.get("shenzhen-water-card")) {
  customElements.define("shenzhen-water-card", ShenzhenWaterCard);
  customElements.define("shenzhen-water-card-editor", ShenzhenWaterCardEditor);
  window.customCards = window.customCards || [];
  window.customCards.push({
    type: "shenzhen-water-card",
    name: "深圳水务",
    description: "查看每日用水、账单和抄表明细",
  });
}
