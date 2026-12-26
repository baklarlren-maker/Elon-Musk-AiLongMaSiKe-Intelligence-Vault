# 操作与版本演进时间线 (`log.md`，倒序)

> 记录本工作组每次架构升级、重大数据核验、门禁变更与三端同步交付，最新记录在最上方。

---

## 2026-12-26（跨机迁移收尾与项目专属 SKILL.md 固化）
- **项目专属技能沉淀**：在 Antigravity 原生工作区自动发现路径新建 `.agents/skills/elon-musk-osint-vault/SKILL.md` 及 3 份渐进式 `references/` 手册，实现新电脑/新窗口零衰减稳定输出。
- **全脚本跨机去硬编码**：清除 8 个 Python 脚本与 `run_daily_sync.bat` 中全部 `C:\Users\56437` / `D:\Antigravity` 硬编码，统一改为动态路径解析（`Path(__file__)` + `%~dp0` + `%APPDATA%` 自动探测）；同步修正 `gpu_worker_whisperx_diarize.py` 原始逐字稿落点至 `raw/transcripts/`。
- **新增一键环境体检与落地手册**：上线 `scripts/check_machine_env.py`（自动识别 NVIDIA 独显台式机、核验工具链并支持 `--register-obsidian`）及《`新机迁移与双机落地指南.md`》，并更新 `README.md` 与 `AGENTS.md`。

## 2026-12-23（V2 出版级样板间全面重构）
- **目录与治理重构**：按《统一治理与三端装修总纲》无损迁移全部资产至 `raw/ · wiki/ · daily/ · weekly/ · templates/ · feishu_export/ · scripts/` 标准目录树，确立 `AGENTS.md` 与 `wiki/sop/内容记录与呈现SOP.md`。
- **SEC 实测 XML/HTML 解码**：抓取并解析 5 份 `sec.gov` 原始文件存入 `raw/sec_edgar/2026-12/`，实锤解码：① 2026-12-21 马斯克向 Invest America / Trump Accounts 赠与 1,000 万股 `SPCX`；② 2026-12-07 Tesla 8-K 终止与 SpaceX 合并谈判；③ 2026-06-17 SpaceX 收购 xAI（2026-02-02）与 1 拆 5 拆股及 Tesla 3.04 亿股期权行权。
- **消除裸 API 链接与内容聚类**：重构 `scripts/musk_osint_pipeline.py` V2 编纂引擎，彻底封杀 `ll.thespacedevs.com/2.2.0/` 裸 JSON 链接，新增多源同事件聚类、SEC XML 自动解码、`weekly/` 自动编纂与 `README.md` 索引自动回写。
- **样板间常青层落地**：建成 `wiki/roadmap/` 星级路线图与殿堂 Top 30、六大公司 `wiki/entities/` 活体百科、创刊第 001 期 `weekly/issue-001.md`、精读 `daily/2026-12-23.md`、`templates/` 3 套样板间模板与 `scripts/lint_vault.py` 写时门禁。
- **飞书清洗重灌与公开个人主页上线**：清空飞书多维表格 34 条 v1 脏数据并增补 `必读星级` 与 `状态` 字段；按附件 2 飞书降级规范重写总控首页与创刊早报；向专属群重发 3 分钟直读版创刊内参；新建并上线个人主页 `baklarlren-maker/baklarlren-maker`。

## 2026-12-23（V1 系统初始化与 GitHub 宝库挖掘）
- 初始化本地 Obsidian Vault、回拉 11 篇飞书历史文档、通过 GitHub API 实测核验 262 个仓库（0 例 `Watchers==Stars` 误取）并产出 6-Sheet《全周期宝库全景图.xlsx》（177 核心库 + 42 信源 + 28 公式 + 317 动态公式）。
- 首次建库推送至 `baklarlren-maker/Elon-Musk-AiLongMaSiKe-Intelligence-Vault` 并打通飞书 4 表多维表格与专属群。
