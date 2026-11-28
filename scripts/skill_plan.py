#!/usr/bin/env python3
"""find-skills 计划校验与渲染（仅标准库）。

用法：
  python3 skill_plan.py validate --plan work/plan.json
  python3 skill_plan.py validate --plan work/plan.final.json --final
  python3 skill_plan.py render  --plan work/plan.final.json --out out/plan.md

退出码：0 无 error（可有 warning）；1 有 error；2 文件不可解析。
"""
import argparse
import json
import re
import sys

VAGUE = ["做好", "优化好", "完善", "搞定", "处理一下", "弄好", "nice", "good", "better"]
COVERAGE = {"覆盖", "部分", "缺口", "full", "partial", "gap"}


def load(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:  # noqa: BLE001
        print(f"[error] 无法解析 {path}: {e}")
        sys.exit(2)


def get_subtasks(doc):
    for key in ("subtasks", "tasks"):
        if isinstance(doc.get(key), list):
            return doc[key]
    return []


def check_cycle(ids, edges):
    seen, stack, bad = set(), set(), []
    def dfs(n):
        if n in stack:
            bad.append(n)
            return
        if n in seen:
            return
        seen.add(n)
        stack.add(n)
        for m in edges.get(n, []):
            dfs(m)
        stack.discard(n)
    for i in ids:
        dfs(i)
    return bad


def validate_base(doc):
    errors, warns = [], []
    if not doc.get("goal"):
        errors.append("缺少 goal")
    subs = get_subtasks(doc)
    if not subs:
        errors.append("缺少 subtasks")
        return errors, warns
    n = len(subs)
    if n > 5:
        warns.append(f"子任务 {n} 个，超过 5 个上限，考虑合并")
    if n > 8:
        errors.append(f"子任务 {n} 个，超过 8 个，应改写为分阶段项目计划")
    ids, edges = [], {}
    for s in subs:
        sid = s.get("id") or "<无 id>"
        ids.append(sid)
        for f in ("goal", "deliverable"):
            if not s.get(f):
                errors.append(f"{sid}: 缺少 {f}")
        acc = s.get("acceptance") or []
        if not acc:
            errors.append(f"{sid}: acceptance 为空")
        for a in acc:
            if len(str(a).strip()) < 4 or any(v in str(a) for v in VAGUE):
                errors.append(f"{sid}: acceptance 不可判定 →「{a}」")
        if not (s.get("capability") or []):
            errors.append(f"{sid}: capability 为空")
        if not (s.get("seed_query") or []):
            warns.append(f"{sid}: seed_query 为空，F4 需手写查询")
        edges[sid] = s.get("depends_on") or []
    for sid, deps in edges.items():
        for d in deps:
            if d not in ids:
                errors.append(f"{sid}: depends_on 指向不存在的 {d}")
    cyc = check_cycle(ids, edges)
    if cyc:
        errors.append(f"依赖存在环：{cyc}")
    if len([i for i in ids if ids.count(i) > 1]):
        errors.append("存在重复 id")
    return errors, warns


def validate_final(doc):
    errors, warns = [], []
    subs = get_subtasks(doc)
    for s in subs:
        sid = s.get("id", "<无 id>")
        p = s.get("primary") or {}
        if not p:
            errors.append(f"{sid}: 缺少 primary 候选")
        else:
            for f in ("name", "evidence_url", "score"):
                if f not in p:
                    errors.append(f"{sid}: primary 缺少 {f}")
            if not str(p.get("evidence_url", "")).startswith("http"):
                errors.append(f"{sid}: evidence_url 不是链接")
            if not p.get("why"):
                warns.append(f"{sid}: primary 未写 why")
        cov = s.get("coverage")
        if cov not in COVERAGE:
            errors.append(f"{sid}: coverage 必须是 覆盖/部分/缺口")
        if cov == "缺口" and not (s.get("fallback") or "").strip():
            errors.append(f"{sid}: coverage=缺口 但无 fallback 降级说明")
        if len(s.get("alternates") or []) < 1 and cov != "缺口":
            warns.append(f"{sid}: 只有一个候选，未给备选")
        for alt in s.get("alternates") or []:
            if not alt.get("name"):
                errors.append(f"{sid}: alternates 项缺 name")
    for c in doc.get("conflicts") or []:
        if not c.get("resolution"):
            errors.append(f"冲突 {c.get('type')}: 缺 resolution")
        if not c.get("impact"):
            errors.append(f"冲突 {c.get('type')}: 缺 impact")
    for h in doc.get("handoffs") or []:
        for f in ("from", "to", "artifact", "gate"):
            if not h.get(f):
                errors.append(f"交接 {h.get('from')}->{h.get('to')}: 缺 {f}")
    return errors, warns


def render(doc):
    subs = get_subtasks(doc)
    lines = [f"# 技能编排计划：{doc.get('goal', '未命名')}", ""]
    lines.append(f"- 子任务：{len(subs)}｜技能：{len(subs)} 主选 + "
                 f"{sum(len(s.get('alternates') or []) for s in subs)} 备选")
    lines.append("")
    lines.append("| 子任务 | 产物 | 主选技能 | 安装量 | 覆盖 | 备选 |")
    lines.append("| --- | --- | --- | --- | --- | --- |")
    for s in subs:
        p = s.get("primary") or {}
        alts = "、".join(a.get("name", "?") for a in (s.get("alternates") or [])) or "—"
        lines.append("| {} {} | {} | {} | {} | {} | {} |".format(
            s.get("id", ""), s.get("goal", "")[:24], (s.get("deliverable") or "")[:18],
            p.get("name", "—"), p.get("installs", "—"), s.get("coverage", "—"), alts))
    stages = (doc.get("stages") or [])
    if stages:
        lines += ["", "## 执行阶段", ""]
        for st in stages:
            lines.append(f"- 阶段 {st.get('stage')}：{' / '.join(st.get('parallel') or [])}")
    conf = doc.get("conflicts") or []
    if conf:
        lines += ["", "## 冲突与取舍", ""]
        for c in conf:
            lines.append(f"- **{c.get('type')}**（{', '.join(c.get('between') or [])}）→ "
                         f"{c.get('resolution')}；影响：{c.get('impact')}")
    hand = doc.get("handoffs") or []
    if hand:
        lines += ["", "## 交接点", ""]
        for h in hand:
            lines.append(f"- {h.get('from')} → {h.get('to')}：`{h.get('artifact')}`，"
                         f"门槛：{h.get('gate')}")
    cmds = doc.get("install_commands") or []
    if cmds:
        lines += ["", "## 安装", "", "```bash", *cmds, "```"]
    risks = doc.get("risks") or []
    if risks:
        lines += ["", "## 风险与缺口", ""]
        for r in risks:
            lines.append(f"- {r}")
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    v = sub.add_parser("validate")
    v.add_argument("--plan", required=True)
    v.add_argument("--final", action="store_true")
    r = sub.add_parser("render")
    r.add_argument("--plan", required=True)
    r.add_argument("--out", required=True)
    a = ap.parse_args()

    doc = load(a.plan)
    if a.cmd == "validate":
        errors, warns = validate_base(doc)
        if a.final:
            e2, w2 = validate_final(doc)
            errors += e2
            warns += w2
        for w in warns:
            print(f"[warn] {w}")
        for e in errors:
            print(f"[error] {e}")
        if errors:
            print(f"\n结果：{len(errors)} error / {len(warns)} warn")
            return 1
        print(f"\n结果：通过（{len(warns)} warn）")
        return 0
    text = render(doc)
    with open(a.out, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"已写入 {a.out}（{len(text)} 字符）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
