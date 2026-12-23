---
name: bigseller-daily-export
description: 在有权限的 BigSeller 简体中文账号下下载近 30 天商品 SKU 销量和当前库存 Excel，适用于 WorkBuddy 的定时下载。
---

使用 [README.md](README.md) 的首次登录步骤初始化专用浏览器会话。每天在本目录执行 `.\.venv\Scripts\python.exe scripts/export_bigseller.py`。

脚本退出码为 0 且终端列出销量和库存两个可读的 Excel 文件时才报告成功。失败时报告具体步骤，提示使用 `--setup` 恢复过期登录。避免将历史文件误报为此次结果。范围为下载，不修改 BigSeller 数据或同步到 Lark。
