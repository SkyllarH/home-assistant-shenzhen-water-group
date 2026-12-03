const amount = (value, unit) =>
  typeof value === "number" && Number.isFinite(value)
    ? `${new Intl.NumberFormat("zh-CN", { maximumFractionDigits: 3 }).format(value)} ${unit}`
    : "—";

class ShenzhenWaterCard extends HTMLElement {
  setConfig(config) {
    if (!config.entity?.startsWith("sensor.")) {
      throw new Error("请选择「本期账单合计」传感器作为 entity");
    }
    this.config = config;
  }

  getCardSize() {
    return 4;
  }

  set hass(hass) {
    if (!this.config) return;
    const billEntity = hass.states[this.config.entity];
    const refresh = hass.states[this.config.refresh_entity];
    const bills = Array.isArray(billEntity?.attributes.bills) ? billEntity.attributes.bills : [];
    const latest = bills.at(-1);
    const card = document.createElement("ha-card");
    card.header = this.config.title || "深圳水务";
    const content = document.createElement("div");
    content.style.cssText = "padding: 8px 16px 16px; display: grid; gap: 12px;";
    card.append(content);

    const add = (parent, label, value) => {
      const line = document.createElement("div");
      line.textContent = `${label} · ${value ?? "—"}`;
      parent.append(line);
    };

    if (!billEntity || billEntity.state === "unavailable") {
      add(content, "数据", "暂不可用");
    } else if (!latest) {
      add(content, "数据", "暂无账单");
    } else {
      add(content, "当前应缴", amount(latest.due, "元"));
      add(content, `${latest.month} 用水`, amount(latest.cubicMeters, "m³"));
      const readDates = (latest.readings || []).map((reading) => reading.currentDate).filter(Boolean);
      add(content, "本期抄表", readDates.sort().at(-1));
      const details = document.createElement("details");
      const summary = document.createElement("summary");
      summary.textContent = `账单及抄表明细（${bills.length} 期）`;
      details.open = this.querySelector("details")?.open ?? false;
      details.append(summary);
      for (const bill of [...bills].reverse()) {
        const section = document.createElement("section");
        section.style.marginTop = "12px";
        add(section, bill.month, amount(bill.totalCost, "元"));
        add(section, "用水", amount(bill.cubicMeters, "m³"));
        add(section, "水费 / 污水处理费 / 垃圾处理费",
          [bill.waterCost, bill.sewageCost, bill.garbageCost].map((item) => amount(item, "元")).join(" / "));
        for (const reading of bill.readings || []) {
          if (reading.current != null) add(section, reading.currentDate || "抄表", amount(reading.current, "m³"));
        }
        details.append(section);
      }
      content.append(details);
    }
    if (refresh && Number.isFinite(Date.parse(refresh.state))) {
      add(content, "最近成功刷新", new Date(refresh.state).toLocaleString(hass.language));
    }
    this.replaceChildren(card);
  }
}

if (!customElements.get("shenzhen-water-card")) {
  customElements.define("shenzhen-water-card", ShenzhenWaterCard);
  window.customCards = window.customCards || [];
  window.customCards.push({
    type: "shenzhen-water-card",
    name: "深圳水务",
    description: "查看当前应缴、账期用水和历史抄表",
  });
}
