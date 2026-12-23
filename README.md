# BigSeller 每日导出

把每天进后台点两次导出的工作交给 WorkBuddy。每天保存两份独立的 Excel，方便备份、补货分析和后续处理。

Export rolling 30-day SKU sales and current BigSeller inventory to separate Excel files using WorkBuddy or Python.

每天保存 BigSeller 的过去 30 天销量和当前库存，生成两份 Excel。销量按商品 SKU 汇总，组合 SKU 按子 SKU 统计。当前定位基于 BigSeller 简体中文网页。

## Windows 快速开始

在仓库根目录打开 PowerShell，安装依赖并打开专用浏览器窗口登录 BigSeller。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m playwright install chromium
.\.venv\Scripts\python.exe scripts/export_bigseller.py --setup
```

首次登录请在浏览器内完成。若账号有多家店，先在专用窗口核对当前店铺和导出范围。后续运行会在后台使用保存在本机的专用浏览器会话。

```powershell
.\.venv\Scripts\python.exe scripts/export_bigseller.py
```

每次成功生成一个新的 `output/` 子目录，包含两份 Excel。可用 `--output` 指定位置，用 `--profile` 隔离浏览器会话。若用已安装的 Chrome，可传入 `--browser-channel chrome`。

## WorkBuddy

将本仓库放到固定路径。给每日任务提供 [SKILL.md](SKILL.md) 的内容，并把运行目录配置为仓库根目录。先手动运行一次，检查退出码和两个导出文件，再开启每日计划。计划任务使用与首次登录相同的 Windows 用户和浏览器会话，不要同时运行多个实例。电脑关机时，本机任务不会运行。

本项目只下载报表。浏览器会话和报表均留在本机，`.gitignore` 已排除默认路径。不要提交自定义位置的浏览器档案或报表。BigSeller 改版后，页面定位可能需要更新。
