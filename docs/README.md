# 深圳水务使用指南

[返回项目首页](../README.md)

- [安装与更新](#安装与更新)
- [账户配置](#账户配置)
- [设备与仪表盘](#设备与仪表盘)
- [能源面板](#能源面板补录往期用水)
- [常见问题](#常见问题)
- [数据如何流转](#数据如何流转)

## 安装与更新

当前版本需要 **Home Assistant Core 2026.3.0 或更新版本**。

### Marketplace 或 HACS 自定义仓库

在 **设置 → Marketplace → 从链接添加** 中填入仓库地址。如果你的界面仍使用 HACS，打开 HACS 的「自定义仓库」，添加同一个地址。

[![在 Home Assistant Marketplace 打开深圳水务自定义仓库](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=SkyllarH&repository=home-assistant-shenzhen-water-group&category=integration)

1. 添加 `https://github.com/SkyllarH/home-assistant-shenzhen-water-group`，类别选「集成」。
2. 选版本并下载安装，按 HA 提示重启。
3. 以后通过相同入口或 HA 的「更新」页面升级。新版本发布后，可能要等一次更新检查才显示。

### 手动安装

1. 下载最新正式版的 **Source code (zip)** 并解压。[GitHub Releases](https://github.com/SkyllarH/home-assistant-shenzhen-water-group/releases/latest)
2. 把整个 `custom_components/shenzhen_water_group` 目录复制到 HA 配置目录的 `custom_components/`。确认 `manifest.json` 位于 `custom_components/shenzhen_water_group/`。
3. 重启 HA 后添加集成。手动升级时覆盖同一个目录，再重启。

已安装 `shenzhen_water_group` 的用户可直接升级，原配置和实体 ID 会沿用。早期完整 JSON 配置会自动迁移。旧域名 `shenzhen_water` 则是独立集成，迁移时先备份，重新配置起算日期和表底，并核对能源面板与自动化的实体引用。

## 账户配置

### 添加户号

先按下文取得六个配置值。在 **设置 → 设备与服务 → 添加集成** 搜索「深圳水务」，逐项填写。多个户号分别添加条目。

[![打开 Home Assistant 并配置深圳水务](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=shenzhen_water_group)

### 获取配置值

从同一条深圳水务用水日历请求获取下表字段。填写户号时保留开头的零。

| 配置 | 来源 |
| --- | --- |
| Utoken | 请求头 `Utoken` |
| OpenId | 请求头 `OpenId` |
| Tenant ID | 请求头 `tenantId` |
| Channel | 请求头 `Channel` |
| 户号 | 解码后的请求体 `customerCode` |
| GUID | 解码后的请求体 `guid` |

#### 在 iOS 和 macOS 上用 Surge

1. 在运行微信的设备上开启 Surge 的 HTTP 捕获，并确保微信流量经过 Surge。
2. 打开 **环水管家 → 用水日历**，选择对应户号和水表，等每日用水图加载完成。
3. 在 Surge 查找主机为 `szgk.sz-water.com.cn` 的 POST 请求。选择 `GetWaterUsageCalendarWaterMeterV20` 或 `GetWaterUsageCalendarV20`，导出完整的 `.surgearchive`。
4. 在浏览器选择归档目录，逐项复制提取结果到 HA。页面也支持选同一请求的 `model.json` 和 `request.dump`，或直接粘贴请求头与请求体。[打开用水日历提取工具](https://skyllarh.github.io/home-assistant-shenzhen-water-group/)

#### 备用方式 · 账单请求

手里只有账单明细、最新账单或账户详情的捕获记录时，到备用工具导入。同一条请求需包含会话头、单户号和 GUID。[打开账单抓包备用工具](https://skyllarh.github.io/home-assistant-shenzhen-water-group/water-session-backup.html)

### 修改配置或更新微信会话

在 **设置 → 设备与服务 → 深圳水务** 的条目菜单中选「重新配置」，更新同一户号的六项会话字段。HA 提示重新认证时，在对应表单填写新会话。改用另一个户号时，请另建配置条目。

| 选项 | 用途 |
| --- | --- |
| 用水起算日期 | 日历和抄表包含起算日当天。账单按整月统计，例如 7 月 15 日起算会从 8 月账期开始。 |
| 起始水表读数 | 填写起算时同一水表的实际表底。留空时取起算范围内最早可确认连续的单表读数。实体属性会显示所用日期。 |
| 刷新间隔 | 默认每 6 小时。可按设备页的「刷新深圳水务数据」立即更新。 |
| 抄表明细补查期数 | 默认最多补查最近 60 期。修改只影响明细查询。 |

## 设备与仪表盘

| 实体 | 显示内容 |
| --- | --- |
| 本期账单合计 | 最新一期合计。属性包含历史账单、费用、抄表明细和日历数据。 |
| 当前应缴、缴费状态 | 本期应缴金额和查询到的缴费状态。接口返回零元时显示 0。 |
| 最近日用水量 | 日历最后一个有记录的单日值，属性显示该日期和统计状态。 |
| 账单累计用水量、每日用水累计量 | 分别用账期和日历数据累计。每日实体需要启用每日统计。 |
| 最近成功刷新 | 上次账单查询成功的时间，以及账单和统计诊断。 |

### 深圳水务卡片

更新或安装后重启 HA 并刷新浏览器。打开 **编辑仪表盘 → 添加卡片**，选择 **深圳水务 · Shenzhen Water**。单户号自动识别，多户号可在卡片或编辑器里选择。

顶部显示当前待缴、最近一期用水和水费。卡片直接列出最近一期的费用与抄表明细，下面是可切换月份的每日用水图和折叠的往期账单。点某一天可查看用水量及阶梯。

<details>
<summary>使用 YAML 添加卡片</summary>

单户号可以自动识别账单实体：

```yaml
type: custom:shenzhen-water-card
```

若要固定户号，把 `entity` 填为对应设备的「本期账单合计」实体 ID。已添加的 `custom:shenzhen-water-dashboard` 也可继续使用。

</details>

## 能源面板补录往期用水

到 **设置 → 仪表盘 → 能源 → 水** 添加来源。**同一户号只选一个来源**，避免重复统计。

| 来源 | 适合 |
| --- | --- |
| 深圳水务 每日用水量 | 按原日期查看历史日用水。先在集成配置开启「导入每日用水统计（m³）」。 |
| 每日用水累计量 | 使用普通实体记录累计变化，从 Recorder 首次采样后开始。需要开启每日统计。 |
| 深圳水务 账期用水量 | 按完整账期回补历史，每期用量记在账期首日。 |
| 账单累计用水量 | 使用普通实体跟踪账单累计变化。 |
| 水表行度 | 跟踪同一水表的累计表底。先在集成配置启用并确认读数为 m³。 |

每日统计首次回补最近四个自然月中符合起算日期的已结束天数。零值保留，缺报日期跳过。账单和日历的实际历史范围以接口返回为准。更改起算日期后，在能源面板选择带新日期的统计来源。

## 常见问题

### 为什么 Home Assistant 提示重新认证？

从「环水管家」重新打开对应户号的用水日历，使用同一条新请求提取会话字段，再按 HA 提示更新。[查看会话更新步骤](#修改配置或更新微信会话)。

### 为什么在 Marketplace 搜不到深圳水务？

目前通过自定义仓库分发。请用上面的自定义仓库入口，或下载源码手动安装。

### 为什么卡片提示没有可视化编辑器？

重启 HA、刷新浏览器后，从卡片选择器重新添加。若旧资源仍抢先加载，可以把 YAML 类型换成 `custom:shenzhen-water-dashboard`。

### 为什么日历有空白，账单却正常？

用水日历和账单分别查询。日历目前只读取对应单块可查询水表的户号，以卡片上的数据加载日期为准。空白表示暂无记录，0 表示接口返回零用量。

### 为什么能源面板找不到每日用水？

启用「导入每日用水统计（m³）」后，选择「深圳水务 每日用水量」或「每日用水累计量」。如果仍不可见，用「开发者工具 → 统计」和「最近日用水量」属性中的 `statistic_id` 核对。 `statistics_status` 为 `disabled` 时未启用，为 `waiting` 时暂无可导入日期，为 `submitted` 时已提交 Recorder，为 `error` 时等待下次重试。累计实体也需要由 Recorder 生成统计后才会进入选择器。

## 数据如何流转

1. 提取工具在浏览器中解析归档，配置字段由你填入自己的 HA 实例。
2. 定时或手动刷新时，集成通过 HTTPS 直接查询深圳水务的账单、抄表和用水日历接口。
3. HA 在本地更新实体和卡片，并按选项将日用水或账期数据写入 Recorder。

反馈前请移除户号、令牌、表号、地址和其他个人信息。[隐私与数据存储](../README.md#隐私与数据存储)
