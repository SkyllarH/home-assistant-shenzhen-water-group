# 深圳水务 · Home Assistant 集成

在 Home Assistant 查询「环水管家」水费账单、查看每日用水和抄表记录，并把用水量补录到能源面板。

## 卡片预览

仪表盘卡片「深圳水务 · Shenzhen Water」顶部显示当前待缴金额、最近一期用水和水费。最近一期明细直接列出，往期账单从配置的起算日期开始折叠显示。单水表户号可以按月切换每日用水图。

[查看仪表盘卡片的添加与使用方法](docs/README.md#深圳水务卡片)

## 为什么写这个集成

我想在同一个仪表盘上核对水费、抄表和每天用了多少水，也想在能源面板回看往期用量。这个项目从 [mintisan 的深圳水务实现](https://github.com/mintisan/home-assistant-shenzhen-utilities) 得到启发，再按我的需求加入用水日历、能源统计和配置提取工具。卡片沿用我在 [前海供电](https://github.com/SkyllarH/home-assistant-shenzhen-qianhai-power) 项目中的布局。

## 安装与使用

> **版本要求** · Home Assistant Core **2026.3 或更新版本**。

1. **通过 Marketplace 公开目录（待收录）**

   收录后，可以在 **设置 → Marketplace** 直接搜索「深圳水务」。
2. **通过 Marketplace 或 HACS 自定义仓库（当前可用）**

   添加仓库 `SkyllarH/home-assistant-shenzhen-water-group`，类别选「集成」。安装完成后，按提示重启 HA。
3. **下载源码手动安装（备用）**

   从最新正式版下载 **Source code (zip)**，将 `custom_components/shenzhen_water_group` 复制到 HA 配置目录的 `custom_components/`，然后重启。[GitHub Releases](https://github.com/SkyllarH/home-assistant-shenzhen-water-group/releases/latest)

[![在 Home Assistant Marketplace 打开深圳水务自定义仓库](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=SkyllarH&repository=home-assistant-shenzhen-water-group&category=integration)

[查看完整安装与更新步骤](docs/README.md#安装与更新) · [版本变更记录](CHANGELOG.md)

## 配置方法

在 **设置 → 设备与服务 → 添加集成** 搜索「深圳水务」。从同一条「环水管家」请求取得 **Utoken、OpenId、Tenant ID、Channel、户号和 GUID**，依次填入 HA。每个户号分别添加配置条目。

[用 Surge 获取配置值](docs/README.md#获取配置值) · [打开配置提取工具](https://skyllarh.github.io/home-assistant-shenzhen-water-group/) · [添加仪表盘卡片](docs/README.md#深圳水务卡片)

## 支持范围

| 功能 | 支持范围 |
| --- | --- |
| 水费账单 | 最近账期、当前待缴、缴费状态、分项费用和抄表明细 |
| 用水日历 | 单水表户号，显示最近四个自然月的日用水量、阶梯和数据加载日期 |
| 能源面板 | 以日历日期或账期回补历史用水，也可选累计实体 |
| 会话获取 | 优先用用水日历抓包，账单抓包可走备用入口 |

## 隐私与数据存储

- **配置与统计保存在 HA。** 户号和服务会话保存在配置条目内。用水缓存保存在集成本地存储，能源统计由 Recorder 保存。
- **查询直连深圳水务。** 自动刷新和手动查询通过 HTTPS 请求 `szgk.sz-water.com.cn`。集成没有自动日志上报。
- **提取工具在本机浏览器运行。** 归档和会话仅在浏览器内解析。分享报错时，请遮住户号、令牌、表号和地址。

## 反馈

提交问题时请提供 Home Assistant Core 版本、集成版本、复现步骤和脱敏后的错误日志。[提交 GitHub Issue](https://github.com/SkyllarH/home-assistant-shenzhen-water-group/issues)

## 使用范围与免责

项目用于 Home Assistant 自建环境的只读查询。请使用本人或获授权的户号。缴费金额、期限和结果以深圳水务官方渠道为准。上游接口或会话机制变化时，集成可能需要重新认证或更新。

## 开源许可与第三方权利

项目代码及文档使用 MIT 许可，上游代码和第三方标识的权利说明见许可文件。[MIT 许可证](LICENSE) · [第三方权利与许可声明](NOTICE.md)
