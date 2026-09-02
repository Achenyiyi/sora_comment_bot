<div align="center">

# Sora Comment Bot

**基于 bilibili-api-python 的 B 站关键词视频自动评论机器人**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.8%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20Linux%20%7C%20macOS-lightgrey)](https://github.com/Achenyiyi/sora_comment_bot)
[![Async](https://img.shields.io/badge/asyncio-async%2Fawait-464646?logo=python&logoColor=white)](https://docs.python.org/3/library/asyncio.html)

<img src="assets/cover.jpg" alt="Sora Comment Bot 封面：机器人评论区实拍" width="720"/>

</div>

---

## 📖 简介

Sora Comment Bot 是一个异步的 B 站自动评论机器人。它按关键词搜索 B 站视频，对视频标签进行二次过滤后，向匹配的视频发送评论，并以固定间隔循环监控新投稿。

典型用途：在你关注的某个主题（如特定虚拟主播 / 角色）的新视频下自动发送应援评论，持续值守、不重不漏。

## ✨ 功能特性

- 🔍 **关键词搜索**：主关键词 + 备用关键词依次尝试，自动切换到有结果的关键词
- 📅 **时间范围分批搜索**：按月拆分时间区间分别搜索，绕过 B 站单关键词 1000 个结果的限制
- 🏷️ **标签二次过滤**：发送评论前检查视频标签，只对标签包含关键词的视频评论，避免误评
- 💬 **多模板评论轮换**：多条评论文本按序轮换发送，降低内容重复率
- 🔁 **重复评论防护**：本地持久化已评论视频 ID（`commented_videos.json`），重启后不重复评论；对 B 站 `12051` 重复评论错误码自动收录去重
- ⏡ **频率与并发控制**：请求间隔随机化 + 信号量限制并发，降低触发风控的概率
- 📝 **完整日志**：同时输出到控制台和 `luoxi_bot.log`，每轮任务输出成功 / 跳过 / 失败统计

## 🔄 工作流程

```mermaid
flowchart LR
    A[按关键词搜索视频] --> B[按月拆分时间范围分批搜索]
    B --> C{已评论过?}
    C -- 是 --> D[跳过]
    C -- 否 --> E{标签包含关键词?}
    E -- 否 --> D
    E -- 是 --> F[轮换模板发送评论]
    F --> G[记录到已评论集合]
    G --> H[随机延迟后处理下一个]
    H --> I[本轮统计并等待下一轮监控]
```

## 📦 安装

> 建议 Python 3.8 及以上版本。

```bash
# 1. 克隆仓库
git clone https://github.com/Achenyiyi/sora_comment_bot.git
cd sora_comment_bot

# 2. 创建并激活虚拟环境（可选但推荐）
python -m venv .venv
# Windows
.venv\Scripts\activate
# Linux / macOS
source .venv/bin/activate

# 3. 安装依赖
pip install -r requirements.txt
```

## 🔑 配置

### 1. 配置登录凭据

在脚本同目录下创建 `cookies.json`（**切勿提交到 Git**，已被 `.gitignore` 忽略）：

```json
{
    "SESSDATA": "你的SESSDATA",
    "bili_jct": "你的bili_jct",
    "ac_time_value": "你的ac_time_value（可选）"
}
```

**获取方式**：

1. 浏览器登录 B 站，按 `F12` 打开开发者工具
2. 切换到 **Application（应用）** 标签 → 左侧 **Cookies** → `https://www.bilibili.com`
3. 找到并复制 `SESSDATA`、`bili_jct`、`ac_time_value` 的值

> `ac_time_value` 为可选，提供后 bilibili-api 支持在 Cookie 失效时自动刷新。

### 2. 配置运行参数

复制示例配置并按需修改：

```bash
cp config.example.json config.json
```

> 未创建 `config.json` 时，程序使用内置默认值运行。

## 🚀 使用

```bash
python sora_comment_bot.py
```

启动后机器人进入持续监控循环：搜索 → 逐个过滤并评论 → 输出本轮统计 → 等待 `monitor_interval` 秒后开始下一轮。按 `Ctrl+C` 可随时停止。

## ⚙️ 配置项说明

| 配置项 | 类型 | 默认值 | 说明 |
|--------|------|--------|------|
| `keyword` | string | `"春日野穹"` | 主搜索关键词 |
| `backup_keywords` | list | `["穹妹", "kasuganosora"]` | 备用关键词，主关键词无结果时依次尝试；标签过滤时与主关键词一并检查 |
| `comment_templates` | list | `["In solitude, where we are least alone"]` | 评论内容模板列表，按序轮换使用 |
| `max_pages` | int | `10` | 每个搜索范围的最大翻页数 |
| `page_size` | int | `20` | 搜索每页返回的视频数 |
| `min_request_interval` | int | `3` | 相邻视频处理的最小随机延迟（秒） |
| `max_request_interval` | int | `8` | 相邻视频处理的最大随机延迟（秒） |
| `comment_interval` | int | `60` | 评论发送成功后的等待时间（秒） |
| `monitor_interval` | int | `600` | 两轮搜索之间的监控间隔（秒） |
| `enable_time_range_search` | bool | `true` | 是否启用按月拆分的时间范围搜索模式 |
| `time_range_months` | int | `6` | 时间范围搜索覆盖的月数 |
| `max_concurrent_requests` | int | `3` | 信号量控制的最大并发处理数 |
| `commented_videos_file` | string | `"commented_videos.json"` | 已评论视频 ID 的持久化文件名 |

> 说明：视频搜索固定按发布时间倒序（最新优先）；日志文件固定为脚本目录下的 `luoxi_bot.log`。

## 📁 项目结构

```
sora_comment_bot/
├── sora_comment_bot.py      # 主程序（搜索、过滤、评论、监控循环）
├── config.example.json      # 运行参数示例配置
├── cookies.json             # 登录凭据（自行创建，不入库）
├── assets/
│   └── cover.jpg            # README / 社交分享封面图
├── requirements.txt         # 依赖列表
├── README.md                # 项目说明
├── LICENSE                  # MIT 许可证
└── .gitignore               # Git 忽略规则
```

**运行时自动生成的文件**（均已加入 `.gitignore`）：

| 文件 | 说明 |
|------|------|
| `config.json` | 你的本地运行参数 |
| `commented_videos.json` | 已评论视频 ID 集合，用于去重 |
| `luoxi_bot.log` | 运行日志 |

## ❓ 常见问题

<details>
<summary><b>提示"未提供完整的登录凭据"怎么办？</b></summary>

检查脚本同目录下是否存在 `cookies.json`，且字段名严格为 `SESSDATA`、`bili_jct`（区分大小写）。凭据不完整时程序仍可启动，但无法发送评论。
</details>

<details>
<summary><b>遇到 412 错误 / 请求被拦截？</b></summary>

这是 B 站风控拦截，通常由请求频率过高或 Cookie 不完整引起。可尝试：调大 `min_request_interval` / `max_request_interval` / `comment_interval`，或更换网络环境后重新获取 Cookie。
</details>

<details>
<summary><b>日志里出现错误码 12051？</b></summary>

表示该视频已有相同评论。机器人会自动将该视频加入已评论集合，后续不再尝试，无需处理。
</details>

<details>
<summary><b>Cookie 会过期吗？</b></summary>

会。`SESSDATA` 具有有效期，过期后需重新从浏览器获取。提供 `ac_time_value` 可借助 bilibili-api 的刷新机制延长凭据有效性。
</details>

## ⚠️ 注意事项

1. **凭据安全**：`cookies.json` 包含账号登录态，请妥善保管，切勿分享或提交到仓库
2. **风控风险**：B 站对高频请求和频繁发评有风控机制，请保守设置各项间隔，频繁操作可能导致评论失败、账号被暂时限制
3. **合理使用**：请遵守 B 站用户协议与社区规范，勿将本工具用于刷屏、垃圾营销等行为

## 📄 许可证

本项目基于 [MIT License](LICENSE) 开源。

## 🙌 免责声明

本项目仅供学习与技术交流使用。使用者应自行承担因使用本工具产生的一切风险与后果，作者不对任何账号限制、数据丢失或其他损失负责。
