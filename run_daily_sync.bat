@echo off
chcp 65001 >nul
setlocal
cd /d "D:\Antigravity的项目工作存放文件夹\埃隆·马斯克 (Elon Musk)"

echo ============================================================
echo   埃隆·马斯克 (Elon Musk) V2 情报编纂、门禁体检与四端同步器
echo ============================================================

echo [1/5] 拉取 GitHub 远端最新同步内容...
git pull --rebase

echo [2/5] 执行 V2 编纂引擎（SEC XML解码 / 人类可读链接 / 同事件聚类）...
uv run --python 3.12 --with requests --with feedparser python "scripts\musk_osint_pipeline.py" --mode daily
if errorlevel 1 (
    echo [ERROR] 情报编纂失败，请检查网络或日志。
    pause
    exit /b 1
)

echo [3/5] 执行自动化写时门禁校验 (lint_vault.py --strict)...
uv run --python 3.12 python "scripts\lint_vault.py" --strict
if errorlevel 1 (
    echo [ERROR] 门禁校验未通过，已拦截推送！请先修复报错项。
    pause
    exit /b 1
)

echo [4/5] 同步精炼事件至飞书多维表格（含必读星级）、知识库与专属群...
if exist "scripts\feishu_sync_and_push.py" (
    uv run --python 3.12 --with requests python "scripts\feishu_sync_and_push.py"
)

echo [5/5] 推送本地最新 SSOT 归档至 GitHub 仓库...
git add -A
git diff --cached --quiet || (
    git commit -m "chore(daily): V2 curated Musk OSINT sync %date%"
    git push
)

echo ============================================================
echo   [DONE] 四端出版级闭环同步执行完成！
echo ============================================================
pause
