---
name: elon-musk-osint-vault
description: >-
  埃隆·马斯克 (Elon Musk) 全生命周期开源情报追踪、SEC/航天实测解码、出版级内参/周刊编纂、
  GitHub 宝库 Excel 刷新、台式机 NVIDIA GPU 长播客说话人分离，以及 GitHub/Obsidian/飞书三端同步的完整作业技能。
  凡是在本专项文件夹内执行日常情报更新、编纂《马斯克观察周刊》、更新六大公司活体百科与承诺账本、
  推送飞书多维表格/知识库/群早报、刷新 6-Sheet 开源宝库 Excel、运行门禁体检或新电脑接管环境配置时，必须激活并严格遵循本技能。
---

# 埃隆·马斯克 (Elon Musk) 情报中枢专项技能 (`elon-musk-osint-vault`)

> **定位**：把本专项仓库打造成跨设备、跨新聊天窗口**零衰减稳定输出**的自治情报工程底座。任何新电脑的 Antigravity 打开本文件夹后，严格按本技能与根目录 [`AGENTS.md`](../../../AGENTS.md) 执行，即可与原始开发窗口保持 100% 一致的架构品味、数据真实性与交付质量。

---

## 一、绝对红线（任何机器、任何窗口不可违背）

1. **零编造绝对铁律**：所有 SEC 股数/价格/条款、SpaceX 发射任务详情、GitHub 星标/真实查看数（`subscribers_count`）、媒体报道与马斯克原话，必须来自实时抓取并沉淀在 `raw/` 或 `data/` 的原始证据，严禁凭记忆估算或捏造。
2. **三层内容物理隔离（Raw ≠ Wiki ≠ 期刊）**：
   - `raw/`：只读原始证据库（Append-Only），存 SEC XML/HTM、Launch Library 2 原始 JSON、RSS 快照、未删减长播客逐字稿、历史原档、静态视觉资产；**绝不直推飞书群或平铺首页**。
   - `wiki/`：高密度常青认知层（星级路线图 `roadmap/`、六大公司活体百科 `entities/`、言行承诺账本 `claims/`、第一性原理与生态分析 `analyses/`、治理规范 `sop/`）；全部必须带 7 字段 YAML 头与真实 `source_raw` 溯源。
   - `daily/` & `weekly/`：双轨出版级动态层。`daily/YYYY-MM-DD.md` 仅在出现 `⭐⭐⭐⭐` 及以上真事件时生成（无大事则静默不灌水）；`weekly/issue-NNN.md` 按阮一峰周刊节奏汇总，并自动回写 `README.md` 倒序索引。
3. **零裸 API 链接与真解码铁律**：
   - 严禁向人类展示 `ll.thespacedevs.com/2.2.0/launch/...` 等机器 JSON 接口！必须提取 `infoURLs` / `vidURLs`（SpaceX 官网 / YouTube / X 直播）或 `spacelaunchnow.me/launch/<slug>/`。
   - 严禁堆砌未解析的 SEC Form 4 单号！必须下载原始 XML/HTM 并解析出发行人、交易日、交易类型、股数、价格、变动后持股及脚注实质，翻译成清晰中文再入场；常规高管小额交税 Form 4 直接沉降 `raw/`。
   - 同事件多源报道必须聚类去重为 1 张 30 秒可读透的 HelloGitHub 式卡片，绝不刷屏。
4. **Windows 环境与公开仓隐私红线**：
   - 本仓库为 **PUBLIC 公开仓**（`baklarlren-maker/Elon-Musk-AiLongMaSiKe-Intelligence-Vault`），**严禁把任何 API Key、Token、私人邮箱/手机号或无关私有项目内容写入仓库文件**（密钥仅放 `.env` 且被 `.gitignore` 忽略）。
   - Windows 下严禁裸调 `python`（可能撞 Windows Store 空壳），统一使用 `uv run --python 3.12 --with <依赖> python ...`。
   - **项目绝对隔离**：严禁把其他项目/IP/工作组的术语或文件混入本目录。

---

## 二、标准作业流程（6 大核心能力）

### 流程 A：新机 / 新窗口首次接管体检（换机器第一步）
在新电脑打开本目录后，先同步最新代码并跑一键体检器（自动识别是否为 NVIDIA 独显台式机）：

```powershell
git pull --rebase
uv run --python 3.12 python scripts/check_machine_env.py
# 如需将本目录自动注册到新电脑 Obsidian Vault 列表：
uv run --python 3.12 python scripts/check_machine_env.py --register-obsidian
```

若 `git push` 在代理环境下报 `schannel: SEC_E_UNTRUSTED_ROOT`，执行：`git config http.sslBackend openssl`。

### 流程 B：日常真事件精读 & 每周《马斯克观察周刊》编纂
1. 执行 V2 编纂引擎抓取最新 SEC / SpaceX / RSS 原始信号并沉降 `raw/`：
   ```powershell
   uv run --python 3.12 --with requests --with feedparser python scripts/musk_osint_pipeline.py --mode daily
   ```
2. 人工 / Agent 精编升维（严格对照 `templates/daily-briefing-template.md` 与 `templates/weekly-issue-template.md`）：
   - 对 `⭐⭐⭐⭐⭐` 必读基石事件，按「一句话亮点 → 来龙去脉与实质 → 战略意义与承诺联动 → 人类可读原文 → 底层证据锚」写透；
   - **同步回填活体百科与承诺账本**：涉及六大公司格局或历史承诺的重大进展，同步更新 `wiki/entities/<公司>_活体百科.md`、`wiki/claims/埃隆马斯克预测与承诺追溯总表.md` 及 `data/seed_claims_and_quotes.json`；
   - 运行索引回写更新首页最近 10 期列表：
     ```powershell
     uv run --python 3.12 --with requests --with feedparser python scripts/musk_osint_pipeline.py --mode index-only
     ```

### 流程 C：写时自动化门禁（提交与推送前必跑）
每次改动 `wiki/`、`daily/`、`weekly/`、`feishu_export/` 或 `README.md` 后必须执行，返回 **`0 ERROR`** 方可提交或同步飞书：

```powershell
uv run --python 3.12 python scripts/lint_vault.py --strict
```

### 流程 D：飞书三端同步（星级多维表格 + 严格降级文档 + 3 分钟直读群报）
- 详见参考手册：[references/feishu-and-github-ops.md](./references/feishu-and-github-ops.md)。
- **降级铁律**：飞书文档绝不放 `img.shields.io` 外链徽章（改纯文字表）与 Mermaid（保留 ASCII 图 + 高清 PNG 横幅）。
- **日常增量推送**：
  ```powershell
  uv run --python 3.12 --with requests python scripts/feishu_sync_and_push.py
  ```
- **群消息可读标准**：必须包含「事件定性 + 发生了什么与核心数字 + 战略/承诺联动 + 人类可读链接」，确保点开手机飞书不跳外链即可读懂全貌。

### 流程 E：刷新《GitHub 全周期 177 库宝库全景图.xlsx》
如需刷新所有收录仓库的最新 Stars / Forks / 真实 Watchers（`subscribers_count`）或新增开源黑马库：

```powershell
uv run --python 3.12 --with requests python scripts/mine_and_verify_github.py
uv run --python 3.12 --with openpyxl python scripts/build_github_treasure_excel.py
uv run --python 3.12 --with openpyxl python scripts/verify_excel_quality.py
```

### 流程 F：NVIDIA 独显台式机长播客说话人分离（重算力专属）
- 详见参考手册：[references/desktop-gpu-whisperx-playbook.md](./references/desktop-gpu-whisperx-playbook.md)。
- 在台式机运行 `scripts/gpu_worker_whisperx_diarize.py`：原始逐字稿入 `raw/transcripts/`，严禁直接塞进 `wiki/`；提炼出结构化精读卡与新承诺后写入 `wiki/` 与 `weekly/`，再 `git push` 自动回流轻薄本与飞书。

---

## 三、渐进式参考手册索引（按需读取）

- **内容分级、YAML 规范、6 项展示自检与门禁细则**：[references/content-governance-and-lint.md](./references/content-governance-and-lint.md)
- **飞书端点台账、Node 直调 `lark-cli` 避坑指南与 GitHub 双仓规范**：[references/feishu-and-github-ops.md](./references/feishu-and-github-ops.md)
- **台式机 NVIDIA GPU 长播客 WhisperX 说话人分离与双机协同 SOP**：[references/desktop-gpu-whisperx-playbook.md](./references/desktop-gpu-whisperx-playbook.md)
