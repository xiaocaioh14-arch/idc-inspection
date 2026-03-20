# IDC Inspection Report Generator

Claude Code skill：将 IDC/POP 机房现场巡检的碎片化口语描述，自动整理为带状态标记（绿色/橙色/红色）的正式巡检报告 PDF。

## 目录结构

```
├── skills/idc-inspection/
│   ├── SKILL.md                # Skill 定义（Claude Code 使用）
│   ├── scripts/
│   │   └── generate_pdf.py     # Markdown → PDF 转换脚本
│   └── evals/
│       ├── evals.json          # 功能评估用例
│       └── trigger_eval.json   # 触发词评估用例
└── templates/
    ├── IDC机房巡检清单（todolist）.md   # 巡检清单模板（Markdown）
    └── IDC机房巡检清单（todolist）.pdf  # 巡检清单模板（PDF）
```

## 使用方式

1. 将 `skills/idc-inspection/` 目录复制到 `~/.claude/skills/` 下
2. 在 Claude Code 中口述机房巡检情况，自动触发生成报告

## 巡检清单

`templates/` 目录下提供了 42 项检查项的现场巡检清单，按 G1（基础设施）、G2（运营软资产）、G3（商务与协同）三个维度组织，可打印携带到现场使用。

## 状态标记

报告中使用四级状态标记，PDF 渲染为彩色胶囊徽标：

- `{OK}` / `{OK:描述}` → 🟢 绿色，达标
- `{WARN}` / `{WARN:描述}` → 🟡 橙色，需关注
- `{RISK}` / `{RISK:描述}` → 🔴 红色，有风险
- `{NA}` / `{NA:描述}` → ⚪ 灰色，未获取
