# 🚀 埃隆·马斯克 (Elon Musk) 全生命周期情报追踪、深度提炼与四端实时同步系统

### Elon Musk Full-Lifecycle OSINT, Claim-Tracking & Multi-End Knowledge Vault

> **单一数据源（SSOT）架构**：`本地工作目录 = Obsidian 专属双链库 = GitHub 公开仓库（3合1）` → 单向自动同步分发至 `飞书知识库 + 4 表多维表格中枢 + 每日 08:30 专属早报群`，并支持 **轻薄本 + NVIDIA 独显台式机 + GitHub Actions 云端** 三层算力协同。

---

## 一、核心交付与知识体系全景

1. **📊 全周期 GitHub 开源武器宝典（6-Sheet Excel）**
   - 文件：`GitHub_埃隆马斯克全渠道追踪与四端同步_全周期宝库全景图.xlsx`
   - 经 GitHub REST API (`GET /repos/{owner}/{repo}`) 实测核验（严格提取真实 `subscribers_count` 查看数，零编造、0 误取），涵盖 9 大核心方向精选开源库、42 个 P0/P1/P2 马斯克全渠道信源地图、30 个核验级 Awesome 导航母库与专题数据、28 条高级挖掘检索公式及三套梯度架构方案。
   - 一键刷新最新星标：
     ```powershell
     uv run --python 3.12 python scripts/mine_and_verify_github.py --refresh
     uv run --python 3.12 --with openpyxl python scripts/build_github_treasure_excel.py
     uv run --python 3.12 --with openpyxl python scripts/verify_excel_quality.py
     ```

2. **⚖️ 马斯克言行承诺追溯账本（Claim Tracker / Elon Time）**
   - 位于 `04_言行承诺追溯账本/埃隆马斯克预测与承诺追溯总表.md`（同步飞书多维表格），将马斯克历年口头时间表（FSD / 星舰 / Optimus / 2026 AGI / 1 万亿薪酬对赌 / 100GW 太空 AI 数据中心）与 SEC 财报、发射记录并排校验。

3. **🧠 人物全生命周期原子笔记库（1971–2026）**
   - `05_人物传记与第一性原理/1971-2026_马斯克全生命周期关键节点时间轴.md`
   - `05_人物传记与第一性原理/第一性原理_五步工作法与白痴指数实战案例集.md`
   - `05_人物传记与第一性原理/马斯克帝国六大公司战略协同与生态飞轮.md`
   - `05_人物传记与第一性原理/马斯克经典金句分类总库_创业_物理_工程_未来.md`

4. **⚡ 全渠道每日自动采集与 S/A/C 信号分级流水线**
   - `scripts/musk_osint_pipeline.py`：零 API Key 即可直连 **SEC EDGAR 官方监管 API**（Tesla `CIK 0001318605` & Elon Musk `CIK 0001494730`）、**Launch Library 2 SpaceX 发射 API** 与中英权威科技/航天 RSS，经去重与 S/A/C 信号过滤后写入 `01_每日高信号情报简报/` 与 `02_全渠道动态归档/`。
   - `.github/workflows/daily_musk_osint.yml`：每天北京时间 **08:30** 云端自动采集、版本化归档并支持 `FEISHU_WEBHOOK_URL` 自动推飞书群。

---

## 二、标准目录结构

```text
埃隆·马斯克 (Elon Musk)/
├── GitHub_埃隆马斯克全渠道追踪与四端同步_全周期宝库全景图.xlsx  # 6-Sheet API 真核验开源宝典
├── run_daily_sync.bat                                      # Windows 一键全链路同步启动器 (uv)
├── .github/workflows/daily_musk_osint.yml                  # GitHub Actions 每日 08:30 云端定时调度
├── 00_总控导航与MOC/                                        # Obsidian 首页总控台 & Dataview 看板
├── 01_每日高信号情报简报/                                    # 每日自动生成的 S/A 级高信号早报
├── 02_全渠道动态归档/                                        # SEC监管 / SpaceX发射 / X动态 / 权威新闻
├── 03_长访谈与播客逐字稿/                                    # 带说话人分离与时间戳的长访谈实录
├── 04_言行承诺追溯账本/                                      # Elon Time 预测与承诺 6 字段追踪总表
├── 05_人物传记与第一性原理/                                  # 1971-2026 时间轴、生态飞轮、方法论与金句
├── 06_视频策划与飞书历史原档/                                # 飞书历史原档全量备份与 B 站长视频框架
├── 99_泛科技灵感参考/                                        # 跨领域泛科技笔记归档
├── data/                                                   # API 核验 JSON、去重账本、飞书端点配置
└── scripts/                                                # 全套可复用采集、核验、Excel、飞书与 GPU 转写脚本
```

---

## 三、双机 + 云端三层算力使用指南

### 1. 日常轻薄本一键运行（Windows + `uv`）
双击根目录 `run_daily_sync.bat`，或在 PowerShell 运行：
```powershell
uv run --python 3.12 --with requests --with feedparser --with youtube-transcript-api python scripts/musk_osint_pipeline.py
```

### 2. 高配 NVIDIA 独显台式机运行长播客说话人分离（WhisperX + Pyannote）
在 NVIDIA 独显台式机 `git clone` 本仓库后，配置免费的 HuggingFace Token (`HF_TOKEN`) 并运行：
```powershell
uv run --python 3.12 --with yt-dlp --with whisperx python scripts/gpu_worker_whisperx_diarize.py `
  --url "https://www.youtube.com/watch?v=RSNuB9pj9P8" `
  --title "2026-01_Moonshots_173min_ElonMusk" `
  --git-push
```
转写完成并自动区分「主持人 vs 马斯克本人」后将自动 `git push`，轻薄本 Obsidian 即可零延迟拉取阅读！

### 3. 开启云端 GitHub Actions 免鉴权每日 08:30 推飞书群
在 GitHub 仓库 `Settings → Secrets and variables → Actions` 中新增 Secret `FEISHU_WEBHOOK_URL`（填入飞书群自定义机器人 Webhook 地址），即可在两台电脑全部关机时依然每天早 08:30 准时收到手机早报推送。
