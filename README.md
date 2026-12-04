# 深圳水务 · Home Assistant 集成

在 Home Assistant 查询「环水管家」水费账单、查看每日用水和抄表记录，并把用水量补录到能源面板。

[安装指南](docs/README.md#安装与更新) · [使用指南](docs/README.md) · [配置提取工具](https://skyllarh.github.io/home-assistant-shenzhen-water-group/) · [最新发布](https://github.com/SkyllarH/home-assistant-shenzhen-water-group/releases/latest)

[![贡献者](https://img.shields.io/github/contributors/SkyllarH/home-assistant-shenzhen-water-group?style=flat-square)](https://github.com/SkyllarH/home-assistant-shenzhen-water-group/graphs/contributors)
[![Forks](https://img.shields.io/github/forks/SkyllarH/home-assistant-shenzhen-water-group?style=flat-square)](https://github.com/SkyllarH/home-assistant-shenzhen-water-group/forks)
[![Stars](https://img.shields.io/github/stars/SkyllarH/home-assistant-shenzhen-water-group?style=flat-square)](https://github.com/SkyllarH/home-assistant-shenzhen-water-group/stargazers)
[![开放 Issues](https://img.shields.io/github/issues/SkyllarH/home-assistant-shenzhen-water-group?style=flat-square)](https://github.com/SkyllarH/home-assistant-shenzhen-water-group/issues)
[![MIT 许可证](https://img.shields.io/github/license/SkyllarH/home-assistant-shenzhen-water-group?style=flat-square)](LICENSE)
[![维护者 GitHub](https://img.shields.io/badge/GitHub-SkyllarH-181717?style=flat-square&logo=github)](https://github.com/SkyllarH)

## 目录

- [功能与支持范围](#功能与支持范围)
- [快速开始](#快速开始)
- [仪表盘与能源面板](#仪表盘与能源面板)
- [项目结构](#项目结构)
- [隐私与数据存储](#隐私与数据存储)
- [反馈与贡献](#反馈与贡献)
- [版本与许可](#版本与许可)

## 功能与支持范围

| 功能 | 支持范围 |
| --- | --- |
| 水费账单 | 最近账期、当前待缴、缴费状态、分项费用和抄表明细 |
| 用水日历 | 单水表户号，显示最近四个自然月的日用水量、阶梯和数据加载日期 |
| 能源面板 | 以日历日期或账期回补历史用水，也可选累计实体 |
| 会话获取 | 优先用用水日历抓包，账单抓包可走备用入口 |

## 快速开始

1. 准备 **Home Assistant Core 2026.3.0 或更新版本**，并确认能在「环水管家」微信小程序中查看自己的户号。
2. 通过 Marketplace 或 HACS 的自定义仓库安装，或者从 Release 下载源码手动安装。安装后重启 HA。[查看安装与更新步骤](docs/README.md#安装与更新)。
3. 从同一条用水日历请求获取 **Utoken、OpenId、Tenant ID、Channel、户号和 GUID**。只有账单请求时，可使用备用提取工具。[查看获取配置值的步骤](docs/README.md#获取配置值)。
4. 在 **设置 → 设备与服务 → 添加集成** 搜索「深圳水务」，逐项填写。多个户号分别添加配置条目。

[![在 Home Assistant Marketplace 打开深圳水务自定义仓库](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=SkyllarH&repository=home-assistant-shenzhen-water-group&category=integration)

## 仪表盘与能源面板

在仪表盘的卡片选择器添加「深圳水务 · Shenzhen Water」。卡片显示当前待缴、最近一期用水和水费、费用与抄表明细，以及可展开的往期账单。单水表户号还可按月查看每日用水。 [卡片添加步骤](docs/README.md#深圳水务卡片)

在能源面板中，可以按日历日期或账期回补历史用水，也可以用累计实体跟踪用量。同一户号只选择一个来源，避免重复计量。 [能源来源说明](docs/README.md#能源面板补录往期用水)

## 项目结构

| 位置 | 职责 |
| --- | --- |
| [`custom_components/shenzhen_water_group/`](custom_components/shenzhen_water_group/) | Home Assistant 集成、传感器、刷新按钮和界面语言资源 |
| [`config_flow.py`](custom_components/shenzhen_water_group/config_flow.py) | 添加户号、更新会话、调整统计设置 |
| [`api.py`](custom_components/shenzhen_water_group/api.py) 与 [`statistics.py`](custom_components/shenzhen_water_group/statistics.py) | 查询账单和日历，向 Recorder 提交用水统计 |
| [`www/`](custom_components/shenzhen_water_group/www/) | 深圳水务仪表盘卡片 |
| [`docs/`](docs/) 与 [`tools/`](tools/) | 使用指南、用水日历和账单请求的浏览器端提取工具 |

## 隐私与数据存储

- **配置与统计保存在 HA。** 户号和服务会话保存在配置条目内。用水缓存保存在集成本地存储，能源统计由 Recorder 保存。
- **查询直连深圳水务。** 自动刷新和手动查询通过 HTTPS 请求 `szgk.sz-water.com.cn`。集成没有自动日志上报。
- **提取工具在本机浏览器运行。** 归档和会话仅在浏览器内解析。分享报错时，请遮住户号、令牌、表号和地址。

项目用于 Home Assistant 自建环境的只读查询。请使用本人或获授权的户号。缴费金额、期限和结果以深圳水务官方渠道为准。上游接口或会话机制变化时，集成可能需要重新认证或更新。

## 反馈与贡献

反馈时请提供 HA Core 版本、集成版本、复现步骤和脱敏日志。欢迎通过 Pull Request 改进代码和文档，涉及配置、统计或卡片的行为变化时，请附验证方法。 [提交 Issue](https://github.com/SkyllarH/home-assistant-shenzhen-water-group/issues) · [查看 Pull Requests](https://github.com/SkyllarH/home-assistant-shenzhen-water-group/pulls)

## 版本与许可

安装版本及发布说明见 [GitHub Releases](https://github.com/SkyllarH/home-assistant-shenzhen-water-group/releases)，历次改动见 [CHANGELOG](CHANGELOG.md)。

项目代码和文档采用 [MIT 许可证](LICENSE)。原有上游版权声明、代码来源及深圳水务品牌图片的权利说明见 [NOTICE](NOTICE.md)。水务请求与账单解析参考了 [mintisan 的深圳水务实现](https://github.com/mintisan/home-assistant-shenzhen-utilities)，卡片布局参考了[前海供电集成](https://github.com/SkyllarH/home-assistant-shenzhen-qianhai-power)。

文档结构参考 [Best README Template](https://github.com/shaojintian/Best_README_template)。
