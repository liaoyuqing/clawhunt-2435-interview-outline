#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""由 data/questions.json 生成 outline.docx（提纲 Word 版，与 outline.md 同源）。"""

import argparse
import json
import pathlib
import sys

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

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

def set_east_asia(style, latin, east, size):
    style.font.name = latin
    style.font.size = Pt(size)
    rpr = style.element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = rpr.makeelement(qn("w:rFonts"), {})
        rpr.append(rfonts)
    rfonts.set(qn("w:ascii"), latin)
    rfonts.set(qn("w:hAnsi"), latin)
    rfonts.set(qn("w:eastAsia"), east)


def build(data, out):
    doc = Document()
    sec = doc.sections[0]
    sec.top_margin = Cm(2.2)
    sec.bottom_margin = Cm(2.2)
    sec.left_margin = Cm(2.4)
    sec.right_margin = Cm(2.4)

    set_east_asia(doc.styles["Normal"], "Calibri", "宋体", 10.5)
    set_east_asia(doc.styles["Heading 1"], "Calibri", "黑体", 15)
    set_east_asia(doc.styles["Heading 2"], "Calibri", "黑体", 12)
    set_east_asia(doc.styles["Title"], "Calibri", "黑体", 20)
    for s in ("Heading 1", "Heading 2", "Title"):
        doc.styles[s].font.color.rgb = RGBColor(0, 0, 0)

    t = doc.add_paragraph("管理层访谈提纲：转型目标、指标与数字化期望", style="Title")
    t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sub = doc.add_paragraph("半结构化访谈 · 8 个部分 · 30 题 · 建议时长 60–90 分钟")
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER

    doc.add_heading("使用说明", level=1)
    for item in HOWTO:
        doc.add_paragraph(item, style="List Bullet")

    doc.add_heading("编号规则", level=1)
    for name, text in RULES:
        p = doc.add_paragraph()
        r = p.add_run(name + "：")
        r.bold = True
        p.add_run(text)

    for part in data["parts"]:
        plist = [q for q in data["questions"] if q["part"] == part["no"]]
        doc.add_heading(
            "第" + part["cn"] + "部分 " + part["name"] + "（" + str(len(plist)) + " 题，约 " + str(MINUTES[part["no"]]) + " 分钟）",
            level=1,
        )
        for q in plist:
            doc.add_heading(q["qid"], level=2)
            doc.add_paragraph("题干：" + q["stem"])
            doc.add_paragraph("提问目的：" + q["purpose"])
            doc.add_paragraph("对应蓝图议题：" + q["topic"])

    doc.add_heading("附：模块优先级排序题", level=1)
    doc.add_paragraph(
        "排序题见 Q29。访谈时把一页排序卡（card.md / card.pdf）交给受访者，请其独立填写"
        "八个模块的排序位（1 为第一期最优先，8 为最后）与每题不超过 40 字的理由，填完后当场收回。"
    )

    doc.add_heading("附：蓝图议题索引", level=1)
    table = doc.add_table(rows=1, cols=3)
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    head = table.rows[0].cells
    for i, name in enumerate(("议题编号", "议题名称", "对应题号")):
        head[i].text = name
        for run in head[i].paragraphs[0].runs:
            run.bold = True
    for q in data["questions"]:
        row = table.add_row().cells
        row[0].text = q["topic"]
        row[1].text = q["topicName"]
        row[2].text = q["qid"]

    doc.core_properties.title = "管理层访谈提纲"
    doc.core_properties.author = "交付团队"
    doc.core_properties.comments = "8 个部分 30 题，含提问目的与蓝图议题编号"
    doc.save(str(out))


def main():
    ap = argparse.ArgumentParser(description="生成 outline.docx")
    ap.add_argument("--data", default=str(ROOT / "data" / "questions.json"))
    ap.add_argument("--out", default=str(ROOT / "outline.docx"))
    args = ap.parse_args()
    with open(args.data, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    out = pathlib.Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    build(data, out)
    print("DOCX_WRITTEN " + rel(out) + " bytes=" + str(out.stat().st_size))
    return 0


if __name__ == "__main__":
    sys.exit(main())