#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""由 data/questions.json 生成 outline.md（提纲 Markdown 版，单一数据源）。"""

import argparse
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]

MINUTES = {1: 8, 2: 11, 3: 11, 4: 11, 5: 8, 6: 9, 7: 9, 8: 10}

HOWTO = [
    "适用对象：客户管理层（总经理、分管副总、业务线负责人），一对一或小范围访谈。",
    "建议时长 60–90 分钟：开场 5 分钟说明用途与记录方式，主体 77 分钟，收尾 8 分钟确认下一步。",
    "每部分开头先用一句话把上一部分的结论复述给受访者，再进入下一部分，保持半结构化的连贯。",
    "每题都带「提问目的」，追问时以目的为准，不必逐字念题干；时间紧张时压缩追问，不压缩题号。",
    "要求举例的题（Q07、Q11、Q15、Q30）不要用「能不能说个例子」带过，要追问到时间、对象、后果三要素。",
    "全程只记录虚构的测试情境与被访者的公开表述，不记录任何真实个人信息与企业名称。",
]

RULES = [
    ("题号规则", "Q01–Q30 两位补零，按部分顺序连续编排，不跳号、不重号；题号一经发出即为稳定标识，修订时只增不换。"),
    ("议题编号规则", "B{部分序号}-{部分内序号}，如 B1-01 表示第一部分第 1 个议题；每个议题对应唯一一道题，是蓝图阶段回收结论的最小单位。"),
    ("映射规则", "mapping.csv 与 mapping.md 按题号顺序登记每一道题；题干、提问目的、议题编号与提纲逐字一致。"),
]




def rel(path):
    p = pathlib.Path(path).resolve()
    try:
        return str(p.relative_to(ROOT))
    except ValueError:
        return p.name

def load(path):
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def render(data):
    parts = data["parts"]
    qs = data["questions"]
    lines = []
    lines.append("# 管理层访谈提纲：转型目标、指标与数字化期望")
    lines.append("")
    lines.append("半结构化访谈 · 8 个部分 · 30 题 · 建议时长 60–90 分钟")
    lines.append("")
    lines.append("## 使用说明")
    lines.append("")
    for item in HOWTO:
        lines.append("- " + item)
    lines.append("")
    lines.append("## 编号规则")
    lines.append("")
    for name, text in RULES:
        lines.append("- **" + name + "**：" + text)
    lines.append("")
    for p in parts:
        plist = [q for q in qs if q["part"] == p["no"]]
        lines.append("## 第" + p["cn"] + "部分 " + p["name"] + "（" + str(len(plist)) + " 题，约 " + str(MINUTES[p["no"]]) + " 分钟）")
        lines.append("")
        for q in plist:
            lines.append("### " + q["qid"])
            lines.append("")
            lines.append("题干：" + q["stem"])
            lines.append("")
            lines.append("提问目的：" + q["purpose"])
            lines.append("")
            lines.append("对应蓝图议题：" + q["topic"])
            lines.append("")
    lines.append("## 附：模块优先级排序题")
    lines.append("")
    lines.append("排序题见 Q29。访谈时把一页排序卡（card.md / card.pdf）交给受访者，请其独立填写")
    lines.append("八个模块的排序位（1 为第一期最优先，8 为最后）与每题不超过 40 字的理由，填完后当场收回。")
    lines.append("")
    lines.append("## 附：蓝图议题索引")
    lines.append("")
    lines.append("| 议题编号 | 议题名称 | 对应题号 |")
    lines.append("| --- | --- | --- |")
    for q in qs:
        lines.append("| " + q["topic"] + " | " + q["topicName"] + " | " + q["qid"] + " |")
    lines.append("")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description="生成 outline.md")
    ap.add_argument("--data", default=str(ROOT / "data" / "questions.json"))
    ap.add_argument("--out", default=str(ROOT / "outline.md"))
    args = ap.parse_args()
    data = load(args.data)
    text = render(data)
    out = pathlib.Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8", newline="\n")
    print("OUTLINE_WRITTEN " + rel(out) + " lines=" + str(text.count("\n")))
    return 0


if __name__ == "__main__":
    sys.exit(main())