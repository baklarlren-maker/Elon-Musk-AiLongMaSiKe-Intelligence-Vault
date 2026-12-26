# AGENTS.md — 埃隆·马斯克 (Elon Musk) 情报库治理内核与门禁红线

> **工作组板块**：埃隆·马斯克 (Elon Musk) 全生命周期情报追踪与四端同步样板间  
> **仓库属性**：**公开专题库（PUBLIC）** — `https://github.com/baklarlren-maker/Elon-Musk-AiLongMaSiKe-Intelligence-Vault`  
> **本地 SSOT 路径**：当前仓库根目录（已全量消除本机路径硬编码，Obsidian 直接打开本目录，不另存副本）  
> **项目专属技能（Antigravity 自动发现）**：[`.agents/skills/elon-musk-osint-vault/SKILL.md`](.agents/skills/elon-musk-osint-vault/SKILL.md)  
> **新机/双机落地手册**：[`新机迁移与双机落地指南.md`](新机迁移与双机落地指南.md)

---

## 一、三层内容分流铁律（严禁混放）

| 层级目录 | 角色定位 | 记录什么 | 绝对禁令 |
| :--- | :--- | :--- | :--- |
| **`raw/`** | **只读原始证据库**（Append-Only） | SEC 原始 XML/HTM、Launch Library 2 原始 JSON、RSS 抓取快照、长访谈未删减逐字稿、飞书历史原档、海报/SVG 静态资产 | 绝不直接推送到飞书群必读；绝不在首页平铺原件 |
| **`wiki/`** | **常青高密度认知层**（人读 + 双链） | 星级阅读路线图（`roadmap/`）、六大公司活体百科（`entities/`）、言行承诺追溯账本（`claims/`）、第一性原理与生态分析（`analyses/`）、治理规范（`sop/`） | 必须带完整 YAML 头与 `source_raw` 溯源；禁止裸 API 链接；禁止未提炼的万字逐字稿直塞 |
| **`daily/` & `weekly/`** | **期刊化高可读内参层**（倒序归档） | `daily/YYYY-MM-DD.md`（仅在出现 S 级真事件时生成，宁缺毋滥）；`weekly/issue-NNN.md`（每周汇编一期阮一峰周刊式深度期刊） | 禁止机器字段堆砌与同事件重复刷屏；每条必须写透“发生了什么+核心数字+战略/承诺影响+人类可读链接” |

---

## 二、必读星级准入标准（融合 Reading-Roadmap & awesome-papers）

- **`⭐⭐⭐⭐⭐` 必读基石**：决定马斯克商业帝国底层逻辑、历史转折点或长期战略承诺的关键档案（如星舰全箭双回收、SpaceX 收购 xAI、特斯拉 1 万亿美元 12 阶对赌、第一性原理总览）。
- **`⭐⭐⭐⭐` 强推精读**：具有实质商业/技术/监管影响的重大事件、SEC 真金白银大额股权变动、核心产品里程碑或深度长访谈精炼。
- **`⭐⭐⭐` 选读参考**：有价值的行业观察、次级动态、诉讼/舆论进展与补充研究资料。
- **C 级噪音（无星级）**：单字推文互动（True/Interesting/💯）、常规星链例行发射、高管常规小额交税 Form 4 —— **仅沉淀于 `raw/`，绝不升入 `daily/`、`weekly/` 或飞书群推送**。

---

## 三、三端同源与降级铁律

1. **GitHub `README.md`（公开仓主门面）**：启用公开仓统计徽章、Mermaid + ASCII 双图、真实后缀技术栈矩阵、星级必读入口、自动回写的最近 10 期倒序索引；深浅双模式采用 `<picture>` 自适应或中性高对比配色。
2. **Obsidian Vault**：直接打开本地目录，用 `[[双链]]`、Dataview 与引用块阅读；外链徽章离线不显示属正常，文字标签必须独立可读。
3. **飞书（知识库 + 多维表格 + 情报群）**：
   - **严格降级**：飞书文档绝不放外链 SVG 徽章（转为纯文字矩阵表）和 Mermaid（保留 ASCII 流程图 + 内嵌高清 PNG 横幅）。
   - **移动直读**：飞书群早报写透 3 句话核心叙事（事件定性 + 核心数据 + 承诺联动 + 人类可读链接），点开群聊不跳外链即可读懂全貌。

---

## 四、写时自动化门禁（Lint）

每次写入 `wiki/`、`daily/`、`weekly/` 或更新 `README.md` 后，必须执行：

```powershell
uv run --python 3.12 python scripts/lint_vault.py --strict
```

门禁必须返回 **`0 ERROR`** 方可提交 Git 或推送飞书。
