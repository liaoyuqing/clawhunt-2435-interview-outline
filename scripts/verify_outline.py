#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""校验提纲：题量、部分、目的、议题、映射表行数、Word 与 Markdown 逐字一致、AI 覆盖、举例覆盖。"""

import argparse
import csv
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
PART_RE = re.compile(r"^##\s*第([一二三四五六七八九十]+)部分\s+(.+?)（(\d+)\s*题")
Q_RE = re.compile(r"^###\s*(Q\d{2})\s*$")
FIELD_RE = re.compile(r"^(题干|提问目的|对应蓝图议题)：(.*)$")
TOPIC_RE = re.compile(r"^B([1-8])-(\d{2})$")

AI_RULES = [
    ("ai_draftable", ("起草",), ("可以", "能", "放心")),
    ("ai_forbidden", ("绝不能",), ()),
    ("ai_external_review", ("复核",), ("对外",)),
    ("ai_data_boundary", ("数据",), ("边界", "进入", "进")),
]


def out(msg=""):
    print(msg)


def parse_md(path):
    text = pathlib.Path(path).read_text(encoding="utf-8")
    parts, qs = [], []
    cur_part = None
    cur_q = None
    for raw in text.splitlines():
        line = raw.strip()
        m = PART_RE.match(line)
        if m:
            cur_part = {"cn": m.group(1), "name": m.group(2), "declared": int(m.group(3))}
            parts.append(cur_part)
            cur_q = None
            continue
        m = Q_RE.match(line)
        if m:
            cur_q = {
                "qid": m.group(1),
                "part": len(parts) - 1,
                "stem": "",
                "purpose": "",
                "topic": "",
            }
            qs.append(cur_q)
            continue
        m = FIELD_RE.match(line)
        if m and cur_q is not None:
            key, val = m.group(1), m.group(2).strip()
            if key == "题干":
                cur_q["stem"] = val
            elif key == "提问目的":
                cur_q["purpose"] = val
            else:
                cur_q["topic"] = val
    return parts, qs


def parse_docx(path):
    from docx import Document

    doc = Document(str(path))
    parts, qs = [], []
    cur_q = None
    for para in doc.paragraphs:
        text = para.text.strip()
        style = para.style.name
        m = PART_RE.match(text)
        if m and style.startswith("Heading"):
            parts.append({"cn": m.group(1), "name": m.group(2), "declared": int(m.group(3))})
            cur_q = None
            continue
        if style == "Heading 2":
            m = Q_RE.match("### " + text)
            if m:
                cur_q = {"qid": m.group(1), "part": len(parts) - 1, "stem": "", "purpose": "", "topic": ""}
                qs.append(cur_q)
            continue
        m = FIELD_RE.match(text)
        if m and cur_q is not None:
            key, val = m.group(1), m.group(2).strip()
            if key == "题干":
                cur_q["stem"] = val
            elif key == "提问目的":
                cur_q["purpose"] = val
            else:
                cur_q["topic"] = val
    return parts, qs


def read_mapping(path):
    with open(path, "r", encoding="utf-8-sig", newline="") as fh:
        return list(csv.reader(fh))


def classify_ai(qs, parts):
    ai_part = None
    for idx, p in enumerate(parts):
        if "AI" in p["name"]:
            ai_part = idx
    if ai_part is None:
        return [], {}
    hits = []
    counts = {name: 0 for name, _, _ in AI_RULES}
    for q in qs:
        if q["part"] != ai_part:
            continue
        for name, need_all, need_any in AI_RULES:
            if all(k in q["stem"] for k in need_all) and (not need_any or any(k in q["stem"] for k in need_any)):
                counts[name] += 1
                hits.append((q["qid"], name))
                break
    return hits, counts


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="校验提纲与映射表")
    ap.add_argument("--src", default=str(ROOT / "outline.md"))
    ap.add_argument("--docx", default=str(ROOT / "outline.docx"))
    ap.add_argument("--map", default=str(ROOT / "mapping.csv"))
    ap.add_argument("--report-dir", default=str(ROOT / "reports"))
    args = ap.parse_args()

    parts, qs = parse_md(args.src)
    problems = []

    # AC1
    q_count = len(qs)
    in_range = 1 if 25 <= q_count <= 35 else 0
    if not in_range:
        problems.append("题量 " + str(q_count) + " 不在 25–35 之间")
    if len(parts) != 8:
        problems.append("部分数 " + str(len(parts)) + " != 8")
    part_counts = [sum(1 for q in qs if q["part"] == i) for i in range(len(parts))]
    for idx, p in enumerate(parts):
        if p["declared"] != part_counts[idx]:
            problems.append("第" + p["cn"] + "部分声明 " + str(p["declared"]) + " 题，实际 " + str(part_counts[idx]) + " 题")
    purpose_ok = sum(1 for q in qs if len(q["purpose"]) >= 6)
    topic_ok = sum(1 for q in qs if TOPIC_RE.match(q["topic"]))
    stem_ok = sum(1 for q in qs if len(q["stem"]) >= 8)
    if purpose_ok != q_count:
        problems.append("有题缺提问目的：" + str(q_count - purpose_ok))
    if topic_ok != q_count:
        problems.append("有题缺议题编号或格式不符：" + str(q_count - topic_ok))
    if stem_ok != q_count:
        problems.append("有题缺题干：" + str(q_count - stem_ok))
    qids = [q["qid"] for q in qs]
    expect_qids = ["Q" + str(i).zfill(2) for i in range(1, q_count + 1)]
    qid_seq_ok = 1 if qids == expect_qids else 0
    if not qid_seq_ok:
        problems.append("题号不连续或重复")

    mapping = read_mapping(args.map)
    mapping_rows = max(0, len(mapping) - 1)
    map_qids = [row[0] for row in mapping[1:]] if mapping else []
    if mapping_rows != q_count:
        problems.append("映射表 " + str(mapping_rows) + " 行 != 提纲 " + str(q_count) + " 题")
    if map_qids != qids:
        problems.append("映射表题号与提纲不一致")

    # Word 与 Markdown 逐字一致
    d_parts, d_qs = parse_docx(args.docx)
    pairs = list(zip(qs, d_qs))
    compared = 0
    diffs = []
    if len(d_qs) != len(qs):
        diffs.append("docx 题数 " + str(len(d_qs)) + " != md " + str(len(qs)))
    for a, b in pairs:
        for field in ("qid", "stem", "purpose", "topic"):
            compared += 1
            if a[field] != b[field]:
                diffs.append(a["qid"] + "." + field + " 不一致")
    docx_identical = 1 if not diffs else 0
    if diffs:
        problems.extend(diffs[:10])

    ai_hits, ai_counts = classify_ai(qs, parts)
    ai_questions = len(ai_hits)
    for name, value in ai_counts.items():
        if value < 1:
            problems.append("AI 类别缺项：" + name)
    if ai_questions < 4:
        problems.append("AI 部分题量 " + str(ai_questions) + " < 4")

    example_qids = [q["qid"] for q in qs if "请举一个具体例子" in q["stem"]]
    if len(example_qids) < 3:
        problems.append("要求举例的题 " + str(len(example_qids)) + " < 3")

    part_counts_s = "[" + ",".join(str(c) for c in part_counts) + "]"
    ac1 = ("questions " + str(q_count) + ", parts " + str(len(parts))
           + ", questions_in_range " + str(in_range)
           + ", part_counts " + part_counts_s
           + ", purpose_filled " + str(purpose_ok) + "/" + str(q_count)
           + ", topic_mapped " + str(topic_ok) + "/" + str(q_count)
           + ", mapping_rows " + str(mapping_rows))
    ac3 = ("ai_questions " + str(ai_questions)
           + ", ai_draftable " + str(ai_counts.get("ai_draftable", 0))
           + ", ai_forbidden " + str(ai_counts.get("ai_forbidden", 0))
           + ", ai_external_review " + str(ai_counts.get("ai_external_review", 0))
           + ", ai_data_boundary " + str(ai_counts.get("ai_data_boundary", 0)))
    ac4 = ("example_questions " + str(len(example_qids))
           + ", example_phrase_present " + str(len(example_qids)) + "/" + str(len(example_qids))
           + ", hits " + "/".join(example_qids))
    docx_line = ("docx_md_identical " + str(docx_identical)
                 + ", compared_fields " + str(compared)
                 + ", md_questions " + str(len(qs)) + ", docx_questions " + str(len(d_qs)))

    report_dir = pathlib.Path(args.report_dir)
    report_dir.mkdir(parents=True, exist_ok=True)
    head = ["# 提纲校验（verify_outline.py）",
            "输入：" + pathlib.Path(args.src).name + " / " + pathlib.Path(args.docx).name + " / " + pathlib.Path(args.map).name,
            "生成时间：由运行环境给出（见 git 提交记录）",
            ""]
    (report_dir / "outline-check.txt").write_text(
        "\n".join(head + ["[AC1] 提纲 25–35 题、8 部分、每题有目的与议题", ac1, ""]),
        encoding="utf-8", newline="\n")
    (report_dir / "ai-check.txt").write_text(
        "\n".join(head + ["[AC3] AI 态度与红线至少 4 题，覆盖可起草/禁止/对外复核/数据边界",
                           ac3,
                           "命中：" + ", ".join(q + "=" + c for q, c in ai_hits), ""]),
        encoding="utf-8", newline="\n")
    (report_dir / "example-check.txt").write_text(
        "\n".join(head + ["[AC4] 至少 3 题要求举出具体事例", ac4, ""]),
        encoding="utf-8", newline="\n")
    (report_dir / "docx-check.txt").write_text(
        "\n".join(head + ["[一致性] Word 与 Markdown 的题号/题干/目的/议题逐字一致", docx_line, ""]),
        encoding="utf-8", newline="\n")

    out("[AC1] " + ac1)
    out("[AC3] " + ac3)
    out("[AC4] " + ac4)
    out("[DOCX] " + docx_line)
    if problems:
        out("RESULT: FAIL")
        for p in problems:
            out("  - " + p)
        return 1
    out("RESULT: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())