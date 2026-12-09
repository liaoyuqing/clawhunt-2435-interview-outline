#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""反向对照：故意破坏产物，确认三个校验脚本会变红（不是永远打印 PASS）。"""

import pathlib
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]


def run(cmd, cwd):
    proc = subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True, encoding="utf-8")
    return proc.returncode, (proc.stdout or "") + (proc.stderr or "")


def case_outline(tmp):
    src = tmp / "outline.md"
    text = (ROOT / "outline.md").read_text(encoding="utf-8")
    target = "提问目的：识别价值锚点，为续约动作和会员分层找到真实依据。"
    assert target in text, "反向对照组未命中，提纲文本可能已改动"
    src.write_text(text.replace(target, "提问目的："), encoding="utf-8")
    shutil.copy(ROOT / "outline.docx", tmp / "outline.docx")
    shutil.copy(ROOT / "mapping.csv", tmp / "mapping.csv")
    code, output = run([sys.executable, str(ROOT / "scripts" / "verify_outline.py"),
                        "--src", str(src), "--docx", str(tmp / "outline.docx"),
                        "--map", str(tmp / "mapping.csv"), "--report-dir", str(tmp / "r1")], ROOT)
    line = [l for l in output.splitlines() if l.startswith("[AC1]")]
    return code, line[0] if line else output.strip().splitlines()[-1:]


def case_card(tmp):
    src = tmp / "card.md"
    lines = (ROOT / "card.md").read_text(encoding="utf-8").splitlines()
    kept = [l for l in lines if not l.startswith("| 官网 |")]
    src.write_text("\n".join(kept) + "\n", encoding="utf-8")
    shutil.copy(ROOT / "card.pdf", tmp / "card.pdf")
    code, output = run([sys.executable, str(ROOT / "scripts" / "verify_card.py"),
                        "--card", str(src), "--pdf", str(tmp / "card.pdf"),
                        "--pages", "1", "--report-dir", str(tmp / "r2")], ROOT)
    first = [l for l in output.splitlines() if l.startswith("card_pages")]
    return code, first[0] if first else output.strip().splitlines()[-1:]


def case_topics(tmp):
    src = tmp / "mapping.csv"
    text = (ROOT / "mapping.csv").read_text(encoding="utf-8-sig")
    broken = text.replace(",B2-04,", ",B9-99,")
    assert broken != text, "反向对照组未命中，映射表文本可能已改动"
    src.write_text(broken, encoding="utf-8-sig")
    shutil.copy(ROOT / "mapping.md", tmp / "mapping.md")
    shutil.copy(ROOT / "outline.md", tmp / "outline.md")
    code, output = run([sys.executable, str(ROOT / "scripts" / "verify_topics.py"),
                        "--map", str(src), "--md", str(tmp / "mapping.md"),
                        "--src", str(tmp / "outline.md"), "--report-dir", str(tmp / "r3")], ROOT)
    first = [l for l in output.splitlines() if l.startswith("mapping_rows")]
    return code, first[0] if first else output.strip().splitlines()[-1:]


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="negctl-"))
    out = ["# 反向对照：故意打坏产物后校验必须变红", ""]
    ok = True
    for name, fn, needle in (
        ("提纲删掉一道题的提问目的", case_outline, "purpose_filled 29/30"),
        ("排序卡删掉一行模块", case_card, "card_rows 7"),
        ("映射表把议题编号改成体系外编号", case_topics, "topics_unique"),
    ):
        code, line = fn(tmp)
        text = line if isinstance(line, str) else str(line)
        passed = code != 0
        ok = ok and passed
        out.append("- 场景：" + name)
        out.append("  退出码：" + str(code) + "（期望非 0）")
        out.append("  判据行：" + text)
        out.append("")
    shutil.rmtree(tmp, ignore_errors=True)
    report_dir = ROOT / "reports"
    report_dir.mkdir(parents=True, exist_ok=True)
    (report_dir / "negative-control.txt").write_text("\n".join(out), encoding="utf-8", newline="\n")
    print("\n".join(out))
    print("RESULT: " + ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())