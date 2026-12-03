# Home Assistant 深圳水务集成

这是一个独立发布的非官方深圳水务集成。深圳水务客户端、会话转换工具及其相关代码基于 mintisan 的 Home Assistant Shenzhen Utilities 项目中的深圳水务实现。随项目保留上游版权声明及完整 [MIT 许可证](LICENSE)。继承的代码与本项目的改动列在 [NOTICE.md](NOTICE.md)。[上游 GitHub 仓库](https://github.com/mintisan/home-assistant-shenzhen-utilities)

适用于当前使用「环水管家」会话的深圳水务集成。按 Home Assistant Core 2026.3 及后续版本的接口编写。HA 集成域名为 `shenzhen_water_group`，此源码版本为 `1.2.1`。

## 安装与使用

[在 Home Assistant 中打开 HACS 仓库](https://my.home-assistant.io/redirect/hacs_repository/?owner=SkyllarH&repository=home-assistant-shenzhen-water-group&category=integration)

也可在 HACS 的「自定义仓库」中添加 `SkyllarH/home-assistant-shenzhen-water-group`，类别选「集成」。安装步骤、会话更新、仪表盘卡片和能源面板配置见 [使用指南](docs/README.md)。

## 可查看的数据

- 最近账期、账单合计、当前应缴、缴费状态、分项费用、历史欠款及违约金。
- 账期用水量、抄表日期和行度（有效单表明细）、账单累计用量及历史账期统计。
- 单表户号最近四个自然月的每日用水日历及最近日用水量。
- 最近成功刷新、缺少明细的账期和历史账单数量。

## 发布与许可证

公开仓库和源码压缩包请随附完整的 `LICENSE` 和 `NOTICE.md`，保留上游版权声明。此发布包仅包含深圳水务集成及其工具。组件的 `brand/` 随附用户提供的深圳水务图标与 Logo。标志素材按权利人的授权使用。
