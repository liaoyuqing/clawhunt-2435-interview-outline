#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""生成模块优先级排序卡：card.md（可编辑版）与 card.pdf（A4 单页打印版）。"""

import argparse
import pathlib
import sys

from reportlab.lib.colors import Color, black
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.pdfgen import canvas

ROOT = pathlib.Path(__file__).resolve().parents[1]
FONT = "STSong-Light"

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

TIPS = [
    "排序位填 1–8，1 为第一期最优先，8 为最后；八个排序位不得重复、不得留空。",
    "理由一栏每行不超过 40 字，只写最关键的一句；写不下就删字，不要附页。",
    "判断依据是「谁在等这个数据、谁要用这个流程」，不必按开发工作量排。",
    "本卡为黑白打印设计，只用线框与序号区分，不依赖颜色。",
]

COL_MM = (62, 24, 94)
MARGIN_MM = 15
HEADER_H = 34.0
ROW_H = 60.0
BODY_PT = 10.5
SMALL_PT = 9.0




def rel(path):
    p = pathlib.Path(path).resolve()
    try:
        return str(p.relative_to(ROOT))
    except ValueError:
        return p.name

def render_md():
    lines = ["# 模块优先级排序卡（A4 · 一页）", ""]
    lines.append("访谈题号 Q29 · 八个模块按第一期上线优先级排序 · 黑白打印，不需要正反面")
    lines.append("")
    lines.append("## 填写说明")
    lines.append("")
    for i, tip in enumerate(TIPS, 1):
        lines.append(str(i) + ". " + tip)
    lines.append("")
    lines.append("## 排序卡")
    lines.append("")
    lines.append("| 模块 | 排序位（1–8） | 理由（不超过 40 字） |")
    lines.append("| --- | --- | --- |")
    for name in MODULES:
        lines.append("| " + name + " |  |  |")
    lines.append("")
    lines.append("## 卡片抬头")
    lines.append("")
    lines.append("- 填写人：")
    lines.append("- 日期：")
    lines.append("- 是否愿意按此顺序排第一期：是 / 否，需要调整")
    lines.append("")
    return "\n".join(lines)


def draw(c):
    w, h = A4
    m = MARGIN_MM * mm
    left = m
    right = w - m
    x_cols = [left]
    for width in COL_MM:
        x_cols.append(x_cols[-1] + width * mm)
    assert abs((x_cols[-1] - left) - (right - left)) < 0.6, "table width mismatch"

    y = h - m
    c.setFillColor(black)
    c.setStrokeColor(black)
    c.setFont(FONT, 17)
    y -= 20
    c.drawString(left, y, "模块优先级排序卡")
    c.setFont(FONT, 10)
    y -= 16
    c.drawString(left, y, "访谈题号 Q29 · 八个模块按第一期上线优先级排序 · A4 单页，黑白打印")

    y -= 18
    c.setFont(FONT, SMALL_PT)
    for i, tip in enumerate(TIPS, 1):
        c.drawString(left, y, str(i) + ". " + tip)
        y -= 13

    y -= 8
    table_top = y
    table_bottom = table_top - HEADER_H - ROW_H * len(MODULES)

    c.setFillColor(Color(0.86, 0.86, 0.86))
    c.rect(left, table_top - HEADER_H, right - left, HEADER_H, stroke=0, fill=1)
    c.setFillColor(black)
    c.setStrokeColor(black)
    c.setLineWidth(1.0)

    c.setFont(FONT, BODY_PT)
    heads = (("模块", ""), ("排序位", "（1–8）"), ("理由（不超过 40 字）", ""))
    for i, label in enumerate(heads):
        cx = (x_cols[i] + x_cols[i + 1]) / 2.0
        if label[1]:
            c.setFont(FONT, BODY_PT)
            c.drawCentredString(cx, table_top - 15.0, label[0])
            c.setFont(FONT, SMALL_PT)
            c.drawCentredString(cx, table_top - 28.0, label[1])
        else:
            c.setFont(FONT, BODY_PT)
            c.drawCentredString(cx, table_top - HEADER_H / 2.0 - 3.6, label[0])

    for r, name in enumerate(MODULES):
        row_top = table_top - HEADER_H - r * ROW_H
        row_mid = row_top - ROW_H / 2.0

        c.setFillColor(black)
        c.setFont(FONT, BODY_PT)
        c.drawString(x_cols[0] + 8, row_mid - 3.6, str(r + 1) + ". " + name)

        box = 17.0
        cx = (x_cols[1] + x_cols[2]) / 2.0
        c.setLineWidth(0.9)
        c.rect(cx - box / 2.0, row_mid - box / 2.0, box, box, stroke=1, fill=0)

        rx0 = x_cols[2] + 10
        rx1 = x_cols[3] - 10
        l1 = row_top - 24.0
        l2 = row_top - 46.0
        c.setStrokeColor(Color(0.60, 0.60, 0.60))
        c.setLineWidth(0.5)
        c.line(rx0, l1, rx1, l1)
        c.line(rx0, l2, rx1, l2)
        c.setStrokeColor(black)
        c.setFillColor(Color(0.45, 0.45, 0.45))
        c.setFont(FONT, SMALL_PT)
        c.drawString(rx0, l1 + 3.0, "第 1 行")
        c.drawString(rx0, l2 + 3.0, "第 2 行")
        c.setFillColor(black)

    c.setLineWidth(1.0)
    c.setStrokeColor(black)
    for i in range(len(COL_MM) + 1):
        c.line(x_cols[i], table_top, x_cols[i], table_bottom)
    for r in range(len(MODULES) + 2):
        yy = table_top - HEADER_H - (r - 1) * ROW_H if r else table_top
        c.setLineWidth(1.0 if r in (0, 1, len(MODULES) + 1) else 0.6)
        c.line(left, yy, right, yy)
    c.setLineWidth(1.0)
    c.rect(left, table_bottom, right - left, HEADER_H + ROW_H * len(MODULES), stroke=1, fill=0)

    y = table_bottom - 28
    c.setFont(FONT, 10)
    c.drawString(left, y, "填写人：" + "_" * 14)
    c.drawString(left + 220, y, "日期：" + "_" * 10)
    y -= 22
    c.drawString(left, y, "是否愿意按此顺序排第一期：    □ 是        □ 否，需要调整")
    y -= 22
    c.setFont(FONT, SMALL_PT)
    c.drawString(left, y, "说明：排序位填 1–8 且不得重复；理由每行不超过 40 字；本卡单页打印，不需要正反面。")

    c.setFont(FONT, SMALL_PT)
    c.drawRightString(right, m + 8, "第 1 页 / 共 1 页")


def main():
    ap = argparse.ArgumentParser(description="生成排序卡 md 与 pdf")
    ap.add_argument("--md", default=str(ROOT / "card.md"))
    ap.add_argument("--pdf", default=str(ROOT / "card.pdf"))
    ap.add_argument("--preview", default=str(ROOT / "evidence" / "card-preview.png"))
    args = ap.parse_args()

    pdfmetrics.registerFont(UnicodeCIDFont(FONT))
    md_path = pathlib.Path(args.md)
    md_path.write_text(render_md(), encoding="utf-8", newline="\n")

    pdf_path = pathlib.Path(args.pdf)
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    c = canvas.Canvas(str(pdf_path), pagesize=A4, invariant=1)
    c.setTitle("模块优先级排序卡")
    c.setAuthor("交付团队")
    c.setSubject("访谈题号 Q29 的 A4 单页排序卡")
    draw(c)
    c.showPage()
    c.save()

    prev = pathlib.Path(args.preview)
    prev.parent.mkdir(parents=True, exist_ok=True)
    try:
        import fitz

        with fitz.open(str(pdf_path)) as doc:
            pix = doc[0].get_pixmap(dpi=150)
            pix.save(str(prev))
        preview_note = "preview=" + rel(prev) + " bytes=" + str(prev.stat().st_size)
    except Exception as exc:  # pragma: no cover
        preview_note = "preview_skipped=" + repr(exc)

    print("CARD_WRITTEN md=" + rel(md_path) + " md_bytes=" + str(md_path.stat().st_size)
          + " pdf=" + rel(pdf_path) + " pdf_bytes=" + str(pdf_path.stat().st_size) + " " + preview_note)
    return 0


if __name__ == "__main__":
    sys.exit(main())