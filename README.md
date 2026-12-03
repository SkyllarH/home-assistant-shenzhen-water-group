# 深圳水务 · Shenzhen Water

适用于 Home Assistant 的非官方深圳水务集成。在仪表盘查看「环水管家」的水费账单、每日用水和抄表记录，也可把用水量加入能源面板。

[在 HACS 中打开](https://my.home-assistant.io/redirect/hacs_repository/?owner=SkyllarH&repository=home-assistant-shenzhen-water-group&category=integration) · [提取配置](https://skyllarh.github.io/home-assistant-shenzhen-water-group/) · [使用指南](docs/README.md) · [版本下载](https://github.com/SkyllarH/home-assistant-shenzhen-water-group/releases)

## 快速开始

1. **安装集成。** 在 HACS 自定义仓库添加 `SkyllarH/home-assistant-shenzhen-water-group`，类别选「集成」。下载后重启 Home Assistant。
2. **获取配置。** 在「环水管家」打开用水日历，用 Surge 导出归档，再用网页工具提取六个字段。[配置步骤](docs/README.md#获取配置)
3. **添加户号。** 在 **设置 → 设备与服务 → 添加集成** 搜索「深圳水务」。配置成功后，可在仪表盘添加「深圳水务 · Shenzhen Water」卡片。

需要 Home Assistant Core **2026.3 或以上**。集成域名为 `shenzhen_water_group`。[手动安装与升级](docs/README.md#安装与升级)

## 能看什么

| 功能 | 数据 |
| --- | --- |
| 水费账单 | 当前待缴、缴费状态、最近一期明细和历史账单 |
| 每日用水 | 单水表户号最近四个自然月的日用水量、阶梯及数据加载日期 |
| 抄表记录 | 抄表日期、前后表读数和按起始表底计算的累计用水 |
| 能源面板 | 可回补历史的每日或账期统计，以及累计用水实体 |

## 致谢与许可

最初参考了 [mintisan 的深圳水务实现](https://github.com/mintisan/home-assistant-shenzhen-utilities)，之后按我的实际需求扩展了用水日历、能源统计和配置工具。卡片沿用我在 [前海供电](https://github.com/SkyllarH/home-assistant-shenzhen-qianhai-power) 项目中的设计。

[来源与许可](NOTICE.md) · [MIT 许可证](LICENSE) · [更新记录](CHANGELOG.md)
