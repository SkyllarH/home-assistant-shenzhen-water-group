(() => {
  const labels = new Intl.NumberFormat("zh-CN", { maximumFractionDigits: 3 });
  const format = (value, unit = "") =>
    typeof value === "number" && Number.isFinite(value)
      ? `${labels.format(value)}${unit ? " " + unit : ""}` : "—";

  const styles = `
    [hidden] { display: none !important; }
    ha-card { padding: 20px; overflow: hidden; color: var(--primary-text-color); }
    header, footer, .section-head, .balance-row { display: flex; align-items: center; justify-content: space-between; gap: 10px; }
    .identity { display: flex; align-items: center; gap: 10px; }
    .identity img { width: 38px; height: 38px; object-fit: contain; }
    h2, h3, p { margin: 0; }
    h2 { font-size: 20px; line-height: 1.2; }
    h3 { font-size: 14px; font-weight: 650; }
    .muted, .metric span { color: var(--secondary-text-color); font-size: 12px; }
    .balance { margin-top: 18px; padding: 16px; border-radius: 14px; background: color-mix(in srgb, var(--primary-color) 11%, var(--card-background-color)); }
    .amount { font-size: clamp(23px, 5vw, 32px); line-height: 1.25; font-weight: 650; overflow-wrap: anywhere; }
    .status { border-radius: 100px; font-size: 12px; font-weight: 600; padding: 4px 9px; text-align: center; background: var(--card-background-color); }
    .metrics { display: grid; grid-template-columns: repeat(3, minmax(0,1fr)); gap: 12px; margin: 16px 0; }
    .panel { border: 1px solid var(--divider-color); border-radius: 12px; padding: 10px; }
    .metric strong { display: block; margin-top: 4px; font-size: 15px; overflow-wrap: anywhere; }
    .panel { margin-top: 16px; }
    .trend { border: 0; border-top: 1px solid var(--divider-color); border-radius: 0; padding: 13px 0 0; }
    select { padding: 4px; max-width: 100%; color: var(--primary-text-color); background: var(--card-background-color); border: 1px solid var(--divider-color); border-radius: 6px; }
    .scroll { overflow-x: auto; margin-block: 8px; }
    .bars { min-width: 28rem; display: grid; grid-auto-flow: column; grid-auto-columns: minmax(0,1fr); gap: 3px; }
    .day { cursor: pointer; border: 0; background: none; padding: 0; color: var(--secondary-text-color); display: grid; grid-template-rows: 64px auto; align-items: end; gap: 4px; text-align: center; font-size: 9px; }
    .bar { display: block; margin: 0 13%; border-radius: 3px 3px 1px 1px; background: color-mix(in srgb, var(--primary-color) 52%, var(--card-background-color)); }
    .missing { background: var(--divider-color); }
    summary { cursor: pointer; font-weight: 650; }
    .bill { display: grid; grid-template-columns: repeat(2,minmax(0,1fr)); gap: 5px 12px; padding: 9px 0; border-bottom: 1px solid var(--divider-color); }
    .bill:last-child { border: 0; }
    .bill h3, .bill .reading { grid-column: 1 / -1; }
    .bill p { font-size: 13px; }
    footer { margin-top: 15px; flex-wrap: wrap; }
    footer button { font: inherit; color: var(--primary-text-color); border: 1px solid var(--divider-color); border-radius: 10px; padding: 7px 10px; background: var(--card-background-color); cursor: pointer; }
    @media (max-width: 340px) { .metrics { grid-template-columns: repeat(2,minmax(0,1fr)); } }
  `;

  function node(tag, className = "", text = "") {
    const element = document.createElement(tag);
    element.className = className;
    element.textContent = text;
    return element;
  }

  function waterAccounts(hass) {
    return Object.entries(hass?.states || {}).filter(([entity, state]) =>
      entity.startsWith("sensor.") && Array.isArray(state.attributes?.bills) &&
      (Object.hasOwn(state.attributes, "calendar") ||
        state.attributes.friendly_name?.includes("深圳水务")));
  }

  function entitySelect(accounts, selected, placeholder) {
    const select = node("select");
    for (const [id, name] of [["", placeholder], ...accounts]) {
      const option = node("option", "", name);
      option.value = id;
      select.append(option);
    }
    select.value = selected || "";
    return select;
  }

  class ShenzhenWaterCard extends HTMLElement {
    static currentLayout = true;
    constructor() {
      super();
      this.attachShadow({ mode: "open" });
    }

    static getStubConfig() { return {}; }

    static getConfigElement() {
      return document.createElement("shenzhen-water-card-editor");
    }

    setConfig(config) {
      if (config.entity && (typeof config.entity !== "string" || !config.entity.startsWith("sensor."))) {
        throw new Error("请选择「本期账单合计」传感器作为 entity");
      }
      this.config = config;
      this.render();
    }

    set hass(hass) {
      this._hass = hass;
      const signature = [hass.language, this.config?.entity, this.config?.refresh_entity,
        hass.states[this.config?.entity], hass.states[this.config?.refresh_entity],
        ...waterAccounts(hass).map(([, state]) => state)];
      if (!this.lastStates || signature.length !== this.lastStates.length ||
          signature.some((value, index) => value !== this.lastStates[index])) {
        this.lastStates = signature;
        this.render();
      }
    }

    getCardSize() { return 6; }

    render() {
      if (!this.config || !this._hass) return;
      const accounts = waterAccounts(this._hass);
      const selected = this.config.entity || this.account || (accounts.length === 1 ? accounts[0][0] : "");
      const entity = this._hass.states[selected];
      const refresh = this._hass.states[this.config.refresh_entity];
      const attributes = entity?.attributes || {};
      const bills = Array.isArray(attributes.bills) ? attributes.bills : [];
      const latest = bills.at(-1);
      const card = node("ha-card");
      const header = node("header");
      const identity = node("div", "identity");
      const icon = node("img");
      icon.alt = "";
      icon.src = "/shenzhen_water_group/icon.png?v=1.2.3";
      const title = node("div");
      title.append(node("h2", "", this.config.title || "深圳水务"),
        node("p", "muted", latest?.month ? `最近账期 ${latest.month}` : "用水账单与日历"));
      identity.append(icon, title);
      header.append(identity);
      const ready = entity && entity.state !== "unavailable";
      if (selected && !ready) header.append(node("span", "status", "数据暂不可用"));
      card.append(header);
      if (!this.config.entity && accounts.length > 1) {
        const selector = entitySelect(accounts.map(([id, state]) =>
          [id, state.attributes.friendly_name || id]), selected, "选择户号");
        selector.setAttribute("aria-label", "选择户号");
        selector.addEventListener("change", () => {
          this.account = selector.value;
          this.selectedMonth = undefined;
          this.render();
        });
        card.append(selector);
      } else if (!selected) {
        card.append(node("p", "muted", "请先添加深圳水务集成，或在编辑器中选择本期账单合计。"));
      }

      if (ready) {
        const balance = node("div", "balance");
        const balanceRow = node("div", "balance-row");
        balanceRow.append(node("b", "amount", format(latest?.due, "元")));
        if (latest?.status) balanceRow.append(node("span", "status", latest.status));
        balance.append(node("small", "muted", "当前待缴"), balanceRow);
        const metrics = node("div", "metrics");
        for (const [label, value] of [
          ["最近一期用水", format(latest?.cubicMeters, "m³")],
          ["最近一期水费", format(latest?.totalCost, "元")],
          ["累计已出账用水", format(attributes.billing_cumulative_volume, "m³")],
        ]) {
          const metric = node("div", "metric");
          metric.append(node("span", "", label), node("strong", "", value));
          metrics.append(metric);
        }
        card.append(
          balance, metrics, this.latestBill(latest),
          this.calendar(attributes.calendar, attributes.billing_start_date),
          this.bills(bills.slice(0, -1), attributes.billing_start_date),
        );
      }
      const refreshed = refresh?.state || attributes.last_refresh;
      const device = this._hass.entities?.[selected]?.device_id;
      const refreshButton = device && Object.entries(this._hass.entities).find(([id, entry]) =>
        id.startsWith("button.") && entry.device_id === device && entry.platform === "shenzhen_water_group" &&
        this._hass.states[id] && this._hass.states[id].state !== "unavailable"
      )?.[0];
      const footer = node("footer", "muted");
      if (Number.isFinite(Date.parse(refreshed))) footer.append(node("small", "",
        "上次成功刷新 · " + new Date(refreshed).toLocaleString(this._hass.language)));
      if (refreshButton) {
        const button = node("button", "", this.refreshing ? "正在刷新…" : "刷新账单");
        button.type = "button";
        button.disabled = this.refreshing;
        button.addEventListener("click", async () => {
          if (this.refreshing) return;
          this.refreshing = true;
          this.render();
          try {
            await this._hass.callService("button", "press", {}, { entity_id: refreshButton });
          } catch {
            // Home Assistant displays the service error.
          } finally {
            this.refreshing = false;
            this.render();
          }
        });
        footer.append(button);
      }
      if (footer.children.length) card.append(footer);
      this.shadowRoot.replaceChildren(node("style", "", styles), card);
    }

    calendar(calendar = {}, startDate) {
      const panel = node("section", "panel trend");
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
          before_start: "尚未到起算日期",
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
      const firstDay = startDate?.slice(0, 7) === month ? Number(startDate.slice(8)) : 1;
      for (let day = firstDay; day <= days; day++) {
        const row = rows.get(day);
        const group = node("button", "day");
        group.type = "button";
        const bar = node("span", row ? "bar" : "bar missing");
        bar.style.height = row ? `${Math.max(3, 60 * row.quantity / max)}px` : "1px";
        group.title = row ? `${day} 日 · ${format(row.quantity, "m³")}${row.ladder ? " · 阶梯 " + row.ladder : ""}`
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

    latestBill(latest) {
      const section = node("section", "panel");
      section.append(node("h3", "", "最近一期账单明细"));
      section.append(latest ? this.billRow(latest) : node("p", "muted", "起算范围内暂无账单"));
      return section;
    }

    bills(bills, startDate) {
      const details = node("details", "panel");
      details.open = Boolean(this.detailsOpen);
      details.addEventListener("toggle", () => { this.detailsOpen = details.open; });
      const scope = startDate ? `自 ${startDate} 起` : "未设置起算日期";
      details.append(node("summary", "", `历史账单 · ${scope}`));
      if (!bills.length) details.append(node("p", "muted", "没有更早的账单"));
      for (const bill of [...bills].reverse()) details.append(this.billRow(bill));
      return details;
    }

    billRow(bill) {
      const row = node("article", "bill");
      row.append(node("h3", "", bill.month));
      for (const [label, field, unit] of [
        ["合计", "totalCost", "元"], ["用水", "cubicMeters", "m³"],
        ["水费", "waterCost", "元"], ["污水处理费", "sewageCost", "元"],
        ["垃圾处理费", "garbageCost", "元"], ["当前待缴", "due", "元"],
        ["历史欠款", "arrears", "元"], ["本期违约金", "lateFee", "元"],
      ]) row.append(node("p", "", `${label} · ${format(bill[field], unit)}`));
      for (const reading of bill.readings || []) {
        if (reading.current == null) continue;
        const value = format(reading.current, "m³");
        const meter = reading.previous == null ? value : `${format(reading.previous, "m³")} → ${value}`;
        row.append(node("p", "reading muted", `${reading.currentDate || "抄表"} · ${meter}`));
      }
      return row;
    }
  }

  class ShenzhenWaterCardEditor extends HTMLElement {
    constructor() {
      super();
      this.attachShadow({ mode: "open" });
      this.config = {};
    }

    setConfig(config) { this.config = config; this.render(); }

    set hass(hass) {
      const options = this.options(hass);
      this._hass = hass;
      const signature = JSON.stringify(options);
      if (this.optionsSignature !== signature) {
        this.optionsSignature = signature;
        this.render(options);
      }
    }

    options(hass) {
      const options = waterAccounts(hass).map(([id, state]) => [id, state.attributes.friendly_name || id]);
      const refresh = Object.entries(hass?.states || {}).filter(([id, state]) => id.startsWith("sensor.") &&
        (Object.hasOwn(state.attributes || {}, "last_refresh_ok") ||
          state.attributes?.friendly_name?.includes("最近成功刷新")));
      return [options, refresh.map(([id, state]) => [id, state.attributes.friendly_name || id])];
    }

    render(options = this.options(this._hass)) {
      const style = node("style", "", `
        :host { display: grid; gap: 14px; }
        label { display: grid; gap: 6px; }
        select { width: 100%; color: var(--primary-text-color); background: var(--card-background-color);
          font: inherit; padding: 8px; border: 1px solid var(--divider-color); border-radius: 8px; }
      `);
      const fields = [];
      for (const [index, key, label, placeholder] of [
        [0, "entity", "账单实体", "自动选择（单户号）"],
        [1, "refresh_entity", "刷新时间实体", "不显示（可选）"],
      ]) {
        const wrapper = node("label");
        const current = this.config[key];
        const entries = [...options[index]];
        if (current && !entries.some(([id]) => id === current)) entries.push([current, current]);
        const select = entitySelect(entries, current, placeholder);
        select.addEventListener("change", () => {
          const config = { ...this.config };
          if (select.value) config[key] = select.value;
          else delete config[key];
          this.config = config;
          this.dispatchEvent(new CustomEvent("config-changed", { detail: { config }, bubbles: true, composed: true }));
        });
        wrapper.append(node("span", "", label), select);
        fields.push(wrapper);
      }
      this.shadowRoot.replaceChildren(style, ...fields);
    }
  }

  const cardType = "shenzhen-water-card";
  const freshCardType = "shenzhen-water-dashboard";
  if (!customElements.get("shenzhen-water-card-editor")) {
    customElements.define("shenzhen-water-card-editor", ShenzhenWaterCardEditor);
  }
  if (!customElements.get(cardType)) {
    customElements.define(cardType, ShenzhenWaterCard);
  }
  if (!customElements.get(freshCardType)) {
    customElements.define(freshCardType, class extends ShenzhenWaterCard {});
  }
  window.customCards ||= [];
  const pickerType = customElements.get(cardType)?.currentLayout ? cardType : freshCardType;
  if (!window.customCards.some((card) => card.type === pickerType && card.name === "深圳水务 · Shenzhen Water")) {
    window.customCards.push({
      type: pickerType,
      name: "深圳水务 · Shenzhen Water",
      description: "查看每日用水、账单和抄表明细",
      preview: true,
      documentationURL: "https://github.com/SkyllarH/home-assistant-shenzhen-water-group/blob/main/docs/README.md",
    });
  }
})();
