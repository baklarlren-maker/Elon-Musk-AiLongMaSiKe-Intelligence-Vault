# 内容治理、星级准入、YAML 规范与展示自检手册

> 本参考手册固化了本库吸收 `ruanyf/weekly`、`HelloGitHub`、`awesome-deep-learning-papers`、`Reading-Roadmap`、`BEPb/BEPb` 五家之长后的全部细节标准。

## 一、必填 7 字段 YAML Frontmatter 规范

所有位于 `wiki/`、`daily/`、`weekly/` 的 Markdown 文档顶部必须包含以下 7 个字段，否则 `scripts/lint_vault.py --strict` 直接拦截报错：

```yaml
---
title: "文档清晰标题"
date: "YYYY-MM-DD"
category: "每日内参 | 每周期刊 | 阅读路线图 | 殿堂经典 | 实体百科 | 言行追溯 | 商业战略 | 方法论 | 治理SOP"
stars: "⭐⭐⭐⭐⭐"   # 仅允许：⭐⭐⭐⭐⭐ / ⭐⭐⭐⭐ / ⭐⭐⭐
status: "verified"
source_raw: "raw/sec_edgar/YYYY-MM/xxx.xml"   # 须指向真实存在的本地 raw/ 或 data/ 文件，或合法人类可读 https:// 链接
tags:
  - elon-musk
---
```

## 二、必读星级与降噪门槛

| 评级 | 准入标准 | 落点 | 是否推送飞书群 |
| :--- | :--- | :--- | :---: |
| **`⭐⭐⭐⭐⭐` 必读基石** | 改写帝国格局/技术边界/资本结构的里程碑（如星舰全箭双回收、SpaceX 收购 xAI、Tesla 合并谈判 8-K、1 万亿业绩对赌） | `daily/` + `weekly/` + 回填 `wiki/entities/` & `wiki/claims/` | ✅ 置顶写透 |
| **`⭐⭐⭐⭐` 强推精读** | 实质性商业/产品/监管/军工动态（如 Cybercab 合同条款争议、Starshield 机密任务、深度长访谈精读） | `daily/` + `weekly/` + 飞书多维表格 | ✅ 卡片精读 |
| **`⭐⭐⭐` 选读参考** | 次级诉讼、补充观察、背景参考资料 | `weekly/` 或 `wiki/` 选读位 | ❌ 不刷群聊 |
| **C 级噪音（无星级）** | 单字推文回复、常规星链例行发射、高管常规小额交税 Form 4、无实质内容的水稿 | **仅沉降 `raw/`** | ❌ 严禁推送 |

## 三、三端视觉展示与降级 6 项交付自检清单

每次修改 `README.md`、海报、或 `feishu_export/` 后，必须逐条核验：
1. **事实优先**：展示层只增不改事实结论，不引入任何未经核实的数字或新断言。
2. **离线 / 飞书可读**：去掉外链徽章与 Mermaid 后，正文纯文字表格与 ASCII 流程图 100% 独立可读。
3. **徽章配文字**：每个徽章旁都有清晰中英文文字标签，不允许“只看图不识字”。
4. **语言徽章零虚构**：编程语言徽章仅标注仓内真实存在的文件后缀（`lint_vault.py` 自动核验）。
5. **公私仓红线**：本仓为 PUBLIC 仓，可启用 GitHub 公开统计徽章与双模式 `<picture>` 横幅；个人私有仓规范不混用。
6. **深浅双模式清晰**：自绘 SVG 分隔条使用中性高对比色，海报通过 `<picture media="(prefers-color-scheme: dark/light)">` 双适配。
