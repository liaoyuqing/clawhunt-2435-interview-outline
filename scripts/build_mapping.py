#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""由 data/questions.json 生成 mapping.csv 与 mapping.md（30 行六列）。"""

import argparse
import csv
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
HEADER = ["题号", "所属部分", "题干摘要", "提问目的", "蓝图议题", "是否要求举例"]


def rows(data):
    part_by_no = {p["no"]: p for p in data["parts"]}
    out = []
    for q in data["questions"]:
        p = part_by_no[q["part"]]
        out.append([
            q["qid"],
            "第" + p["cn"] + "部分 " + p["name"],
            q["summary"],
            q["purpose"],
            q["topic"],
            "是" if q["example"] else "否",
        ])
    return out


def render_md(table):
    lines = ["# 题目与蓝图议题映射表", ""]
    lines.append("六列：题号、所属部分、题干摘要、提问目的、蓝图议题、是否要求举例；共 " + str(len(table)) + " 行，与提纲逐行对应。")
    lines.append("")
    lines.append("| " + " | ".join(HEADER) + " |")
    lines.append("| " + " | ".join(["---"] * len(HEADER)) + " |")
    for row in table:
        lines.append("| " + " | ".join(row) + " |")
    lines.append("")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description="生成映射表 csv 与 md")
    ap.add_argument("--data", default=str(ROOT / "data" / "questions.json"))
    ap.add_argument("--csv", default=str(ROOT / "mapping.csv"))
    ap.add_argument("--md", default=str(ROOT / "mapping.md"))
    args = ap.parse_args()
    with open(args.data, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    table = rows(data)
    csv_path = pathlib.Path(args.csv)
    with open(csv_path, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(HEADER)
        w.writerows(table)
    md_path = pathlib.Path(args.md)
    md_path.write_text(render_md(table), encoding="utf-8", newline="\n")
    print("MAPPING_WRITTEN rows=" + str(len(table)) + " csv_bytes=" + str(csv_path.stat().st_size) + " md_bytes=" + str(md_path.stat().st_size))
    return 0


if __name__ == "__main__":
    sys.exit(main())
