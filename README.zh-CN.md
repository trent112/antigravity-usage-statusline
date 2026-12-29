# antigravity-usage-statusline

[English](README.md) | [简体中文](README.zh-CN.md)

一个轻量、零第三方依赖的 **Antigravity CLI**（`agy`）状态栏插件，用于在终端底部常驻显示各模型剩余额度、重置倒计时、上下文窗口剩余比例以及刷新时间。

## 效果预览

脚本会根据终端宽度（`terminal_width - 2`）自动在 4 档布局间切换，避免窄窗口换行错乱：

```text
# 宽屏模式（含 4 格迷你进度条）
[Pro] Claude/GPT 5h:████ 98%(4h12m) W:███░ 76%(5d3h) | Gemini 5h:████ 100% | Ctx:84% | ↻10:52:18

# 标准模式（默认 ~100-135 列）
[Pro] Claude/GPT 5h:98%(4h12m) W:76%(5d3h) | Gemini 5h:100% | Ctx:84% | ↻10:52:18

# 紧凑模式（缩写模型名、时间精确到分）
[Pro] 3P 5h:98%(4h12m) W:76%(5d3h) | Gem 5h:100% | Ctx:84% | ↻10:52

# 超紧凑模式（隐藏 Ctx，超出时自动 ANSI 安全截断）
[Pro] 3P 5h:98%(4h12m) W:76%(5d3h) | Gem 5h:100% | ↻10:52
```

当刚启动或尚未拿到实时额度数据时，会自动回退读取本地缓存，并在套餐标签旁显示 `~` 标记（例如 `[Pro~]`）。

## 核心特性

- **零外部依赖**：纯 Python 3 标准库实现，无需 `pip install` 任何包。
- **4 档宽度自适应**：从宽屏进度条到窄屏紧凑显示逐级降级，兜底支持 ANSI 转义序列安全的 `…` 截断。
- **余量颜色分级**：
  - **绿色**：`>= 50%`
  - **黄色**：`20% – 49.9%`
  - **加粗红色**：`< 20%`
- **智能分组与降噪**：按模型家族（`Claude/GPT`、`Gemini` 等）与时间窗口（`5h` / `W` / `D` / `M`）分组排序；当某额度为 `100%` 且倒计时小于 1 分钟时自动隐藏冗余的 `(<1m)`。
- **原子化本地缓存**：将最近一次有效额度写入 `~/.gemini/antigravity-cli/plugin_data/usage-statusline/quota_cache.json`，重启后立即可见。
- **安全退出保障**：任意异常兜底退出码 `0`，避免触发 CLI 的连续失败自动禁用机制。
- **内置 Agent Skill**：附带 `skills/usage-statusline/SKILL.md`，让 AI 助手也了解如何管理与排查该状态栏。

## 环境要求

- [Antigravity CLI](https://antigravity.google/)（`agy`）
- Python 3.9+

## 快速安装

### 方式一：一键安装（推荐）

**Windows（PowerShell）：**

```powershell
irm https://raw.githubusercontent.com/trent112/antigravity-usage-statusline/main/scripts/install.ps1 | iex
```

**macOS / Linux / WSL（sh / bash / zsh）：**

```bash
curl -fsSL https://raw.githubusercontent.com/trent112/antigravity-usage-statusline/main/scripts/install.sh | sh
```

安装脚本会自动把插件安装到 `~/.gemini/config/plugins/usage-statusline/`，并安全地将 `"statusLine"` 合并写入 `~/.gemini/antigravity-cli/settings.json`（修改前会先生成 `.bak` 备份）。

### 方式二：手动安装

1. 将仓库克隆到 Antigravity 全局插件目录：

   ```bash
   git clone https://github.com/trent112/antigravity-usage-statusline.git ~/.gemini/config/plugins/usage-statusline
   ```

   Windows PowerShell：

   ```powershell
   git clone https://github.com/trent112/antigravity-usage-statusline.git "$env:USERPROFILE\.gemini\config\plugins\usage-statusline"
   ```

2. 运行本地安装脚本（`./scripts/install.sh` 或 `.\scripts\install.ps1`），或手动在 `~/.gemini/antigravity-cli/settings.json` 中添加 `"statusLine"`：

   ```json
   {
     "statusLine": {
       "type": "command",
       "command": "python3 ~/.gemini/config/plugins/usage-statusline/scripts/usage_statusline.py",
       "enabled": true,
       "stack_with_default": true
     }
   }
   ```

   > Windows 请将 `command` 改为：`python C:\\Users\\<你的用户名>\\.gemini\\config\\plugins\\usage-statusline\\scripts\\usage_statusline.py`。

3. 重启 `agy`，或在当前会话中执行 `/statusline on`。

## 常用 TUI 命令

在 Antigravity CLI 会话中可直接使用：

| 命令 | 说明 |
| :--- | :--- |
| `/statusline` | 切换状态栏显示/隐藏 |
| `/statusline on` / `/statusline off` | 开启或关闭自定义状态栏 |
| `/usage`（或 `/quota`） | 主动刷新后端额度数据 |
| `/statusline delete` | 删除自定义状态栏配置，恢复默认状态栏 |

## 自定义配置

编辑 `~/.gemini/antigravity-cli/settings.json` 中的 `"statusLine"` 字段：

- `"stack_with_default"`（布尔值，默认 `true`）：设为 `true` 时叠加显示在默认状态栏下方；设为 `false` 则替换默认状态栏。
- `"padding"`（整数，可选）：状态栏上方的空行数（如 `0`）。
- `"enabled"`（布尔值）：快速启用或停用，无需删除配置。

## 工作原理

1. Antigravity CLI 每次更新会话状态时（至少间隔 300ms），会通过 `stdin` 向 `scripts/usage_statusline.py` 传入包含 `quota`、`plan_tier`、`context_window` 和 `terminal_width` 的 JSON。
2. 脚本解析数据、持久化缓存有效额度，并根据当前终端宽度选择最合适的渲染档位输出单行 ANSI 状态文本。

本地调试示例：

```bash
echo '{"plan_tier":"Google AI Pro","terminal_width":140,"context_window":{"remaining_percentage":84},"quota":{"claude-5h":{"remaining_fraction":0.98,"reset_in_seconds":15120},"gemini-5h":{"remaining_fraction":1.0,"reset_in_seconds":10}}}' | python3 scripts/usage_statusline.py
```

## 卸载

1. 在 Antigravity CLI 中执行 `/statusline delete`（或手动删除 `~/.gemini/antigravity-cli/settings.json` 中的 `"statusLine"`）。
2. 删除 `~/.gemini/config/plugins/usage-statusline/` 与 `~/.gemini/antigravity-cli/plugin_data/usage-statusline/` 目录即可。

## 开源协议

[MIT](LICENSE)
