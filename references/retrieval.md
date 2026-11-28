# 检索与解析细则

## 一、查询构造

每个子任务 2–3 条查询，三条不同视角：

| 视角 | 模板 | 示例 |
| --- | --- | --- |
| 能力 | `<capability> <限定>` | `spreadsheet financial modeling` |
| 产物 | `<产物> <格式/场景>` | `pdf form filling`、`pptx deck design` |
| 触发 | `<用户会说的动作词> <领域词>` | `pr review`、`release notes`、`changelog` |

规则：

- 2–4 个词，空格分隔，不用整句。整句会被当成长尾，命中率明显下降。
- 英文优先（生态主体是英文），中文需求先翻译能力词再查；必要时中英各一条。
- 同义词轮换：`deploy/deployment/ci-cd`、`chart/visualization/vega`、`docs/readme/changelog`。
- 专有名词保留原名：`figma`、`lark`、`notion`、`playwright`、`vercel`。
- 加限定词提升精度：格式（`docx`）、平台（`feishu`）、阶段（`review`）。

## 二、四通道与命令

```bash
# 主通道：注册表检索，输出含安装量与 skills.sh 链接
npx skills find "query"
npx skills find "query" --owner vercel      # 锁定可信来源
npx skills find "query" --page 2 -L 20       # 翻页/加量（视版本支持）

# 仓库枚举：不安装即看所有技能名与描述
npx skills add owner/repo --list
npx skills add owner/repo --list --json     # 机器可读

# 单技能试用：只生成提示词，不落地
npx skills use owner/repo@skill

# 网页兜底
# https://skills.sh/ 搜索页与排行榜、skillleaderboard、awesome-claude-skills、
# 以及本机 general_search / anysearch search
```

仓库枚举的常见可信来源：

| 来源 | 特点 |
| --- | --- |
| `anthropics/skills` | 官方，文档处理类强（docx/pdf/pptx/xlsx） |
| `vercel-labs/agent-skills` | 官方，前端/React/设计规范 |
| `microsoft/skills` 及厂商官方仓库 | 云与工具链 |
| `open.feishu.cn@lark-doc` 等平台官方 | 平台集成（飞书、Notion） |
| `ComposioHQ/awesome-claude-skills` | 社区策展，覆盖面广、质量参差 |

## 三、`npx skills find` 输出长什么样

纯文本、带 ANSI 色。可解析的稳定信息是两行一组：

```
owner/repo@skill-name 13.4K installs
└ https://skills.sh/owner/repo/skill-name
```

解析要点：

- 安装量单位是 `K`/`M`，`854.8K` = 854,800；评分时统一换算成整数。
- `└` 行给的是技能页 URL，也是 `evidence_url`。
- 没有 `--json` 选项，所以**必须落盘原始文本**，不要只摘名字（安装量是 F6 的输入）。
- 输出可能有重名技能来自不同仓库，保留 `owner/repo` 全名，不做去重合并。

## 四、原始输出落盘规范

```
work/raw/T1-1.txt     T1 第 1 条查询的完整输出
work/raw/T1-2.txt
work/raw/_web-T3.txt  网页兜底检索的摘要
```

每个文件首行写元信息，便于回溯：

```
# query: spreadsheet financial modeling | channel: npx-skills-find | at: 2026-11-28
```

## 五、常见失败与处置

| 现象 | 原因 | 处置 |
| --- | --- | --- |
| 0 结果 | 词太长/太窄/拼错 | 降为 2 词；换同义词；去掉限定词 |
| 结果全不相关 | 词多义（`design`、`model`） | 加产物限定（`design system`、`financial model`） |
| 全是同一仓库 | 该词被某仓库垄断 | 换视角词，或用 `--owner` 扫其他来源 |
| 只有 <100 installs | 生态确无成熟技能 | 标 `low-confidence`，主选降级为通用能力 |
| CLI 不可用 | 无 node/网络 | 转网页检索并在交付标注 |
