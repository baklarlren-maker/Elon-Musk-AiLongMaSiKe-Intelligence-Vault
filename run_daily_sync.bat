@echo off
chcp 65001 >nul
setlocal
cd /d "D:\Antigravity的项目工作存放文件夹\埃隆·马斯克 (Elon Musk)"

echo ============================================================
echo   埃隆·马斯克 (Elon Musk) 全渠道情报一键采集与四端同步器
echo ============================================================

echo [1/4] 拉取 GitHub 远端最新同步内容...
git pull --rebase

echo [2/4] 执行今日全渠道高信号情报采集与 S/A/C 分级...
uv run --python 3.12 --with requests --with feedparser --with youtube-transcript-api python "scripts\musk_osint_pipeline.py"
if errorlevel 1 (
    echo [ERROR] 情报采集失败，请检查网络或日志。
    pause
    exit /b 1
)

echo [3/4] 同步今日高信号情报至飞书多维表格、知识库与专属情报群...
if exist "scripts\feishu_sync_and_push.py" (
    uv run --python 3.12 --with requests python "scripts\feishu_sync_and_push.py"
)

echo [4/4] 推送本地最新 Obsidian 归档至 GitHub 仓库...
git add -A
git diff --cached --quiet || (
    git commit -m "chore(daily): sync Elon Musk OSINT intelligence %date%"
    git push
)

echo ============================================================
echo   [DONE] 四端同步闭环执行完成！
echo ============================================================
pause
