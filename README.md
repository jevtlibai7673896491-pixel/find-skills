# find-skills

把「找一个 skill」升级为「按子任务配一组技能」的 Agent Skill。

## 它解决什么

原版 `find-skills`（vercel-labs 同源版本）是一条线性流程：一条关键词 → 一次检索 → 推荐一个技能。真实任务往往是多产物的（调研 + 核验 + 成文 + 交付），单查询只能命中其中一块。

本版把流程换成 **分解 → 检索 → 打分 → 组合 → 验证**：

| 环节 | 做什么 |
| --- | --- |
| F1 需求归一 | 抽 goal / deliverable / constraints / must_use / out_of_scope |
| F2 任务分解 | 拆成 3–5 个原子子任务，每个必须有可判定的 `acceptance` |
| F3 Skill-Aware 再分解 | 先粗检索，再用真实技能名/产物修正粒度 |
| F4 查询扩展 | 每个子任务 2–3 条查询，能力/产物/触发三视角 |
| F5 多通道检索 | `npx skills find` → `--owner` → 仓库 `--list` → 网页兜底 |
| F6 七维评分 | 覆盖/触发/流行/来源/安全/组合/许可，含安全红线 |
| F7 组合编排 | DAG、覆盖矩阵、冲突取舍、交接 schema |
| F8 缺口处置 | 换词 → 合并 → 备选 → 通用能力 → 自建 |
| F9 安装验证 | `--list` 先看、`use` 试用、装后核对触发词 |
| F10 交付 | 一张覆盖表 + 安装命令 + 风险 |

单点小需求走快速通道 F1b，不强行拆分。

## 安装

```bash
npx skills add jevtlibai7673896491-pixel/find-skills -g -y
```

或手动放到技能目录：`~/.agents/skills/find-skills/`。

## 目录

```
SKILL.md                  主流程 F1–F10
references/
├── decomposition.md      原子性判据、粒度标尺、能力类目、Skill-Aware 迭代
├── retrieval.md          查询模板、四通道命令、输出解析、失败处置
├── scoring.md            七维评分卡、红线、分级、证据格式
└── composition.md        DAG、六类冲突、交接 schema、覆盖矩阵
scripts/skill_plan.py     validate / render（仅标准库，无第三方依赖）
examples/demo-plan.json   一个完整编排计划示例（4 子任务 / 4 主选 + 4 备选）
```

## 校验

```bash
python3 scripts/skill_plan.py validate --plan examples/demo-plan.json --final
python3 scripts/skill_plan.py render   --plan examples/demo-plan.json --out plan.md
```

`validate` 会拦下：缺字段、验收写「弄好」「优化好」这类不可判定表述、依赖成环、覆盖缺口没有降级说明、冲突没有取舍。

## 设计依据

- Agent Skills 规范：`SKILL.md` + YAML frontmatter，`name` ≤64 字符、`description` ≤1024 字符且写清「做什么 + 何时用」。
- 组合式技能路由（SkillWeaver, arXiv:2606.18051）：真实任务需组合多个技能，**分解质量是第一瓶颈**；检索反馈的迭代分解可显著提升子任务与技能的匹配率。
- 公共技能安全审计：带脚本的技能需按红线审查，安装量不能作为唯一质量证据。

## License

MIT，见 LICENSE。
