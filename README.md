# B站评论机器人

一个基于 bilibili-api 的自动评论机器人，用于在 B 站搜索指定关键词的视频并自动发送评论。

## 功能特点

- 🔍 **智能搜索**：支持按关键词搜索视频，支持多关键词轮换
- 📅 **时间范围搜索**：可按时间范围分批搜索，绕过 B 站 1000 个视频的限制
- 🏷️ **标签过滤**：自动检查视频标签，只评论相关视频
- 💬 **评论轮换**：支持多条评论内容轮换发送
- ⏡ **并发控制**：使用信号量控制并发请求数，避免触发 API 限制
- 📝 **日志记录**：完整的日志记录，方便调试和监控
- 💾 **状态保存**：自动保存已评论视频，避免重复评论

## 安装

### 1. 克隆仓库

```bash
git clone https://github.com/你的用户名/sora_comment_bot.git
cd sora_comment_bot
```

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 配置

复制配置文件示例：

```bash
cp config.example.json config.json
```

编辑 `config.json`，填入你的 B 站 Cookie 信息：

```json
{
    "sessdata": "你的SESSDATA",
    "bili_jct": "你的bili_jct",
    "keyword": "春日野穹",
    "backup_keywords": ["穹妹", "kasuganosora"],
    "comment_templates": [
        "In solitude, where we are least alone"
    ]
}
```

### 4. 获取 B 站 Cookie

1. 登录 B 站
2. 按 F12 打开开发者工具
3. 切换到 "Application" 或 "应用程序" 标签
4. 在左侧找到 "Cookies" → "https://www.bilibili.com"
5. 找到 `SESSDATA` 和 `bili_jct` 的值

## 使用方法

### 基本使用

```bash
python sora_comment_bot.py
```

### 使用配置文件

```bash
python sora_comment_bot.py --config config.json
```

### 命令行参数

```bash
python sora_comment_bot.py --sessdata "你的SESSDATA" --bili_jct "你的bili_jct"
```

## 配置说明

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `keyword` | string | "春日野穹" | 主搜索关键词 |
| `backup_keywords` | list | ["穹妹", "kasuganosora"] | 备用搜索关键词 |
| `comment_templates` | list | ["In solitude..."] | 评论内容模板（轮换使用） |
| `max_pages` | int | 10 | 最大搜索页数 |
| `page_size` | int | 20 | 每页视频数量 |
| `min_request_interval` | int | 3 | 最小请求间隔（秒） |
| `max_request_interval` | int | 8 | 最大请求间隔（秒） |
| `comment_interval` | int | 60 | 评论间隔（秒） |
| `monitor_interval` | int | 600 | 监控间隔（秒） |
| `enable_time_range_search` | bool | true | 是否启用时间范围搜索 |
| `time_range_months` | int | 6 | 搜索的时间范围（月数） |
| `max_concurrent_requests` | int | 3 | 最大并发请求数 |

## 注意事项

⚠️ **重要提示**：

1. **Cookie 安全**：不要将包含 Cookie 的配置文件上传到公开仓库
2. **API 限制**：B 站有 API 调用限制，请合理设置请求间隔
3. **评论规范**：请遵守 B 站社区规范，不要发送垃圾评论
4. **账号安全**：频繁操作可能导致账号被限制，请谨慎使用

## 项目结构

```
sora_comment_bot/
├── sora_comment_bot.py    # 主程序
├── config.example.json     # 配置文件示例
├── requirements.txt        # 依赖列表
├── README.md              # 项目说明
└── .gitignore             # Git 忽略文件
```

## 运行时生成的文件

- `commented_videos.json` - 已评论视频记录
- `luoxi_bot.log` - 运行日志

## 许可证

MIT License

## 免责声明

本项目仅供学习和研究使用，使用者需自行承担使用风险。请遵守 B 站的用户协议和社区规范，不要用于任何违规或违法用途。
