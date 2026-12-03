# 来源、许可与修改记录

## 上游来源

- 上游作者及仓库所有者为 mintisan。「home-assistant-shenzhen-water-group」基于原仓库的深圳水务部分独立发布，是非官方 Home Assistant 集成。[mintisan/home-assistant-shenzhen-utilities](https://github.com/mintisan/home-assistant-shenzhen-utilities)
- 继承的部分包括水务请求和会话续期逻辑、账单及抄表解析、会话转换工具，以及部分文档。上游水务代码和工具采用 MIT，完整许可和原版权声明见 [LICENSE](LICENSE) 与组件目录里的许可副本。[上游许可说明](https://github.com/mintisan/home-assistant-shenzhen-utilities/blob/main/LICENSE)
- 上游南方电网和深圳燃气组件未包含在本发布包中，它们各自遵循上游所列许可证。

## 本项目的修改

- 将独立集成域名和组件目录统一为 `shenzhen_water_group`，更新本机会话工具路径。
- 扩充 HA 实体，包括本期账单合计、当前应缴、缴费状态、分项费用和抄表明细，并为实体配置对应图标。
- 增加账单统计起始日期、手填或自动选择起始表读数、个人累计用水量与水表行度。
- 增加历史账期用量导入、账单累计用水量及能源面板接入。起算日期变更时停用旧实体并保留统计。
- 增加手动刷新、最近成功刷新诊断、明细补查设置和更新会话入口，补充安装与升级文档。
- 移除独立 Dashboard 导出文件与相关安装步骤。

## 图片与商标

组件 `brand/` 随附用户提供的深圳水务集团图标和标志。项目代码的 MIT 许可仅覆盖可依 MIT 分发的代码和文档，第三方标志、图片和商标的使用按权利人的授权执行。
