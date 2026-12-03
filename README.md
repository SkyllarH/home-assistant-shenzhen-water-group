# 深圳水务 · Shenzhen Water

为 Home Assistant 读取「环水管家」的水费账单、用水日历和抄表记录。可以在仪表盘查看应缴金额、每日用水和账单明细，在能源面板查看用水统计。

[通过 HACS 添加深圳水务](https://my.home-assistant.io/redirect/hacs_repository/?owner=SkyllarH&repository=home-assistant-shenzhen-water-group&category=integration) · [打开配置提取工具](https://skyllarh.github.io/home-assistant-shenzhen-water-group/) · [完整使用指南](docs/README.md)

## 快速开始

1. 在 HACS「自定义仓库」添加 `SkyllarH/home-assistant-shenzhen-water-group`，类别选「集成」。下载后重启 Home Assistant。
2. 在「环水管家」打开对应户号的用水日历，用 Surge 导出抓包，再用上方工具提取六个配置字段。
3. 在 HA 的「设置 → 设备与服务 → 添加集成」搜索「深圳水务」。配置完成后，在仪表盘添加「深圳水务 · Shenzhen Water」。

Home Assistant Core 版本要求为 2026.3 或以上。集成域名为 `shenzhen_water_group`。手动安装、会话更新、卡片配置和能源面板设置见使用指南。

## 功能

| 功能 | 可查看的数据 |
| --- | --- |
| 水费账单 | 最近账期、当前待缴、账单合计、缴费状态、分项费用及欠款 |
| 用水日历 | 单水表户号最近四个自然月的每日用水、记录日期及阶梯 |
| 抄表记录 | 抄表日期、前后表读数、账期用量及按表底计算的累计用量 |
| 能源面板 | 每日用水统计、历史账期用水统计和水表行度等用水来源 |

## 项目来源

这个独立集成受到 [mintisan 的 Home Assistant Shenzhen Utilities](https://github.com/mintisan/home-assistant-shenzhen-utilities) 启发，并沿用了其中部分深圳水务接口代码。项目按我的实际使用需求扩展了用水日历、能源统计、配置工具和仪表盘，卡片样式参照我的前海供电集成。[来源与许可](NOTICE.md) · [MIT 许可证](LICENSE) · [更新记录](CHANGELOG.md)
