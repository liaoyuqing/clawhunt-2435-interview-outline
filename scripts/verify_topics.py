#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""校验题目与蓝图议题映射表：30 行六列、议题编号成体系、举例标记、与提纲逐字一致。"""

import argparse
import csv
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
HEADER = ["题号", "所属部分", "题干摘要", "提问目的", "蓝图议题", "是否要求举例"]
TOPIC_RE = re.compile(r"^B([1-8])-(\d{2})$")
Q_RE = re.compile(r"^###\s*(Q\d{2})\s*$")
FIELD_RE = re.compile(r"^(题干|提问目的|对应蓝图议题)：(.*)$")


def parse_outline(path):
    data = {}
    cur = None
    for raw in pathlib.Path(path).read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        m = Q_RE.match(line)
        if m:
            cur = m.group(1)
            data.setdefault(cur, {"stem": "", "purpose": "", "topic": ""})
            continue
        m = FIELD_RE.match(line)
        if m and cur:
            key, val = m.group(1), m.group(2).strip()
            if key == "题干":
                data[cur]["stem"] = val
            elif key == "提问目的":
                data[cur]["purpose"] = val
            else:
                data[cur]["topic"] = val
    return data


def parse_md_table(path):
    rows, header = [], None
    for raw in pathlib.Path(path).read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line.startswith("|"):
            if header is not None and rows:
                break
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if header is None:
            header = cells
            continue
        if set("".join(cells)) <= set("-: "):
            continue
        rows.append(cells)
    return header, rows


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="校验映射表")
    ap.add_argument("--map", default=str(ROOT / "mapping.csv"))
    ap.add_argument("--md", default=str(ROOT / "mapping.md"))
    ap.add_argument("--src", default=str(ROOT / "outline.md"))
    ap.add_argument("--report-dir", default=str(ROOT / "reports"))
    args = ap.parse_args()

    problems = []
    with open(args.map, "r", encoding="utf-8-sig", newline="") as fh:
        table = list(csv.reader(fh))
    header = table[0] if table else []
    rows = table[1:]
    mapping_rows = len(rows)
    mapping_cols = len(header)

    if header != HEADER:
        problems.append("表头不符：" + "|".join(header))
    if mapping_cols != 6:
        problems.append("列数 " + str(mapping_cols) + " != 6")
    if mapping_rows != 30:
        problems.append("行数 " + str(mapping_rows) + " != 30")
    widths = sorted({len(r) for r in rows})
    if widths != [6]:
        problems.append("存在非 6 列的数据行：" + str(widths))

    qids = [r[0] for r in rows]
    expect_qids = ["Q" + str(i).zfill(2) for i in range(1, 31)]
    if qids != expect_qids:
        problems.append("题号不是 Q01–Q30 顺序")

    topics = [r[4] for r in rows]
    bad_pattern = [t for t in topics if not TOPIC_RE.match(t)]
    if bad_pattern:
        problems.append("议题编号格式不符：" + "、".join(bad_pattern))
    topics_unique = len(set(topics))
    if topics_unique != 30:
        problems.append("议题编号唯一数 " + str(topics_unique) + " != 30")

    parts = sorted({int(TOPIC_RE.match(t).group(1)) for t in topics if TOPIC_RE.match(t)})
    if parts != [1, 2, 3, 4, 5, 6, 7, 8]:
        problems.append("议题未覆盖 B1–B8：" + str(parts))
    for p in range(1, 9):
        seq = [int(TOPIC_RE.match(t).group(2)) for t in topics
               if TOPIC_RE.match(t) and int(TOPIC_RE.match(t).group(1)) == p]
        if not seq:
            problems.append("B" + str(p) + " 无议题")
            continue
        if seq != list(range(1, len(seq) + 1)):
            problems.append("B" + str(p) + " 议题序号不连续：" + str(seq))
    topic_by_part = {}
    for t in topics:
        m = TOPIC_RE.match(t)
        if m:
            topic_by_part.setdefault(int(m.group(1)), []).append(t)
    b7 = topic_by_part.get(7, [])
    b8 = topic_by_part.get(8, [])
    if not (b7 and b8 and "B7-01" in b7 and "B8-04" in b8):
        problems.append("AI 部分与结尾部分议题未按 B7/B8 编号")

    flags = [r[5] for r in rows]
    bad_flags = [f for f in flags if f not in ("是", "否")]
    if bad_flags:
        problems.append("举例列取值异常：" + "、".join(sorted(set(bad_flags))))
    example_qids = [q for q, f in zip(qids, flags) if f == "是"]
    if len(example_qids) < 3:
        problems.append("举例行 " + str(len(example_qids)) + " < 3")

    outline = parse_outline(args.src)
    topic_match = 0
    purpose_match = 0
    for r in rows:
        q = r[0]
        ref = outline.get(q)
        if not ref:
            problems.append("提纲中缺 " + q)
            continue
        if ref["topic"] == r[4]:
            topic_match += 1
        else:
            problems.append(q + " 议题与提纲不一致：" + r[4] + " vs " + ref["topic"])
        if ref["purpose"] == r[3]:
            purpose_match += 1
        else:
            problems.append(q + " 提问目的与提纲不一致")

    md_header, md_rows = parse_md_table(args.md)
    md_consistent = 1
    if md_header != HEADER:
        md_consistent = 0
        problems.append("mapping.md 表头不符")
    elif len(md_rows) != mapping_rows:
        md_consistent = 0
        problems.append("mapping.md 行数 " + str(len(md_rows)) + " != csv " + str(mapping_rows))
    else:
        for a, b in zip(rows, md_rows):
            if a != b:
                md_consistent = 0
                problems.append("mapping.md 与 csv 内容不一致：" + a[0])
                break

    line = ("mapping_rows " + str(mapping_rows)
            + ", mapping_cols " + str(mapping_cols)
            + ", topics_unique " + str(topics_unique)
            + ", parts_covered " + str(len(parts))
            + ", topic_pattern_ok " + str(sum(1 for t in topics if TOPIC_RE.match(t))) + "/30"
            + ", example_rows " + str(len(example_qids))
            + ", example_qids " + "/".join(example_qids)
            + ", outline_topic_match " + str(topic_match) + "/30"
            + ", outline_purpose_match " + str(purpose_match) + "/30"
            + ", md_csv_consistent " + str(md_consistent))

    report_dir = pathlib.Path(args.report_dir)
    report_dir.mkdir(parents=True, exist_ok=True)
    (report_dir / "topics-check.txt").write_text("\n".join([
        "# 映射表校验（verify_topics.py）",
        "输入：" + pathlib.Path(args.map).name + " / " + pathlib.Path(args.md).name + " / " + pathlib.Path(args.src).name,
        "",
        "[映射] 30 行六列，议题编号成体系且与提纲逐字一致",
        line,
        "议题分布：" + "、".join("B" + str(p) + "=" + str(len(topic_by_part.get(p, []))) for p in range(1, 9)),
        "",
    ]), encoding="utf-8", newline="\n")

    print(line)
    if problems:
        print("RESULT: FAIL")
        for p in problems:
            print("  - " + p)
        return 1
    print("RESULT: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
