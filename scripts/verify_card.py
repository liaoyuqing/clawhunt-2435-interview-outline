#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""校验排序卡：Markdown 表结构、PDF 页数与版式（A4、15mm 边距、字号、黑白、八行八空栏）。"""

import argparse
import pathlib
import re
import sys

import fitz

ROOT = pathlib.Path(__file__).resolve().parents[1]
MM = 72.0 / 25.4
MODULES = [
    "会员数据中台与 CRM",
    "知识库与 SOP 工作台",
    "资源对接与商机流转",
    "招商业务员工作台",
    "微信小程序会员端",
    "官网",
    "管理驾驶舱",
    "AI 辅助工具",
]
HEADER_EXPECT = ("模块", "排序位", "理由")
REASON_LIMIT = 40


def parse_card_md(path):
    text = pathlib.Path(path).read_text(encoding="utf-8")
    rows = []
    header = None
    in_table = False
    for raw in text.splitlines():
        line = raw.strip()
        if not line.startswith("|"):
            in_table = False
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if header is None:
            header = cells
            in_table = True
            continue
        if set("".join(cells)) <= set("-: "):
            continue
        if in_table:
            rows.append(cells)
    return header, rows


def gray_only(value):
    if isinstance(value, int):
        r, g, b = (value >> 16) & 255, (value >> 8) & 255, value & 255
        return r == g == b
    if value is None:
        return True
    return abs(value[0] - value[1]) < 0.02 and abs(value[1] - value[2]) < 0.02


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="校验排序卡")
    ap.add_argument("--card", default=str(ROOT / "card.md"))
    ap.add_argument("--pdf", default=str(ROOT / "card.pdf"))
    ap.add_argument("--pages", type=int, default=1)
    ap.add_argument("--report-dir", default=str(ROOT / "reports"))
    args = ap.parse_args()

    problems = []
    header, rows = parse_card_md(args.card)
    card_rows = len(rows)
    card_cols = len(header) if header else 0
    if card_rows != len(MODULES):
        problems.append("card.md 行数 " + str(card_rows) + " != " + str(len(MODULES)))
    if card_cols != 3:
        problems.append("card.md 列数 " + str(card_cols) + " != 3")
    if header and [h for h in header] != list(HEADER_EXPECT)[0:3] and not all(
            HEADER_EXPECT[i] in (header[i] if i < len(header) else "") for i in range(3)):
        problems.append("表头不是 模块/排序位/理由 三列：" + "|".join(header))
    md_modules = [r[0] for r in rows]
    for name in MODULES:
        if not any(name in m for m in md_modules):
            problems.append("card.md 缺模块：" + name)
    reason_cells = [r[2] if len(r) > 2 else "" for r in rows]
    over = [m for m, c in zip(md_modules, reason_cells) if len(c) > REASON_LIMIT]
    if over:
        problems.append("已有理由超过 40 字：" + "、".join(over))

    doc = fitz.open(args.pdf)
    page = doc[0]
    card_pages = doc.page_count
    if card_pages != args.pages:
        problems.append("PDF 页数 " + str(card_pages) + " != " + str(args.pages))

    w, h = page.rect.width, page.rect.height
    a4_ok = 1 if abs(w - 595.276) < 1.2 and abs(h - 841.89) < 1.2 else 0
    if not a4_ok:
        problems.append("页面尺寸不是 A4：" + str(round(w, 1)) + "x" + str(round(h, 1)))

    spans = []
    for block in page.get_text("dict")["blocks"]:
        for line in block.get("lines", []):
            for span in line.get("spans", []):
                if span["text"].strip():
                    spans.append(span)
    min_font = min(s["size"] for s in spans) if spans else 0.0
    if min_font < 9.0 - 0.05:
        problems.append("最小字号 " + str(round(min_font, 2)) + "pt < 9pt")
    not_gray_text = [s["text"] for s in spans if not gray_only(s["color"])]
    if not_gray_text:
        problems.append("存在彩色文字：" + "、".join(not_gray_text[:3]))

    page_text = page.get_text("text")
    reason_lines = page_text.count("第 1 行")
    if reason_lines != len(MODULES):
        problems.append("理由书写行 " + str(reason_lines) + " != " + str(len(MODULES)))
    missing = [m for m in MODULES if m not in page_text]
    if missing:
        problems.append("PDF 缺模块文字：" + "、".join(missing))

    drawings = page.get_drawings()
    not_gray = 0
    xs = set()
    rank_boxes = 0
    for d in drawings:
        for key in ("color", "fill"):
            if key in d and d[key] is not None and not gray_only(d[key]):
                not_gray += 1
        for item in d["items"]:
            if item[0] == "l":
                p1, p2 = item[1], item[2]
                if abs(p1.x - p2.x) < 0.2 and abs(p1.y - p2.y) > 200:
                    xs.add(round(p1.x, 1))
            elif item[0] == "re":
                r = item[1]
                if abs(r.width - 17.0) < 0.6 and abs(r.height - 17.0) < 0.6:
                    rank_boxes += 1
    if not_gray:
        problems.append("存在非灰度描边或填充：" + str(not_gray) + " 处")
    if rank_boxes != len(MODULES):
        problems.append("排序位空格 " + str(rank_boxes) + " != " + str(len(MODULES)))

    xs = sorted(xs)
    if len(xs) < 4:
        problems.append("未能识别出四列边界线：" + str(xs))
    col3_w = (xs[-1] - xs[-2]) if len(xs) >= 2 else 0.0
    capacity = int((col3_w - 20.0) / 9.0) * 2
    if capacity < REASON_LIMIT:
        problems.append("理由栏容量 " + str(capacity) + " 字 < 40 字")

    bbox = fitz.Rect(spans[0]["bbox"])
    for s in spans:
        bbox = bbox | fitz.Rect(s["bbox"])
    for d in drawings:
        bbox = bbox | d["rect"]
    margin_left = bbox.x0 / MM
    margin_right = (w - bbox.x1) / MM
    margin_top = bbox.y0 / MM
    margin_bottom = (h - bbox.y1) / MM
    margin_min = min(margin_left, margin_right, margin_top, margin_bottom)
    if margin_min < 15.0 - 0.5:
        problems.append("最小页边距 " + str(round(margin_min, 2)) + "mm < 15mm")

    line = ("card_pages " + str(card_pages)
            + ", card_size_a4 " + str(a4_ok)
            + ", card_rows " + str(card_rows)
            + ", card_cols " + str(card_cols)
            + ", card_reason_lines " + str(reason_lines)
            + ", rank_boxes " + str(rank_boxes)
            + ", margin_mm " + str(round(margin_min, 1))
            + ", min_font_pt " + str(round(min_font, 1))
            + ", gray_only " + str(0 if not_gray else 1)
            + ", reason_capacity_chars " + str(capacity))

    report_dir = pathlib.Path(args.report_dir)
    report_dir.mkdir(parents=True, exist_ok=True)
    (report_dir / "card-check.txt").write_text("\n".join([
        "# 排序卡校验（verify_card.py）",
        "输入：" + pathlib.Path(args.card).name + " / " + pathlib.Path(args.pdf).name,
        "",
        "[AC2] 8 模块排序题 + A4 一页可打印排序卡（边距 15mm、字号≥9pt、黑白可辨）",
        line,
        "页边距实测（mm）：左 " + str(round(margin_left, 1)) + " 右 " + str(round(margin_right, 1))
        + " 上 " + str(round(margin_top, 1)) + " 下 " + str(round(margin_bottom, 1)),
        "理由栏宽度（pt）：" + str(round(col3_w, 1)) + "，9pt 两行容量 " + str(capacity) + " 字",
        "",
    ]), encoding="utf-8", newline="\n")

    print(line)
    print("margins mm: left " + str(round(margin_left, 1)) + " right " + str(round(margin_right, 1))
          + " top " + str(round(margin_top, 1)) + " bottom " + str(round(margin_bottom, 1)))
    if problems:
        print("RESULT: FAIL")
        for p in problems:
            print("  - " + p)
        return 1
    print("RESULT: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
