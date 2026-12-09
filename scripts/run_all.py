#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""一键重建全部产物并跑完三套校验与反向对照，把真实输出写进 reports/test-log.txt。"""

import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
PY = sys.executable

STEPS = [
    ("build_outline.py", ["--out", "outline.md"]),
    ("build_mapping.py", ["--csv", "mapping.csv", "--md", "mapping.md"]),
    ("build_card.py", ["--md", "card.md", "--pdf", "card.pdf"]),
    ("build_docx.py", ["--out", "outline.docx"]),
    ("verify_outline.py", ["--src", "outline.md", "--docx", "outline.docx", "--map", "mapping.csv"]),
    ("verify_card.py", ["--card", "card.md", "--pdf", "card.pdf", "--pages", "1"]),
    ("verify_topics.py", ["--map", "mapping.csv", "--md", "mapping.md", "--src", "outline.md"]),
    ("negative_control.py", []),
]


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    lines = ["# 全流程实跑日志（scripts/run_all.py）", ""]
    failures = 0
    total = len(STEPS)
    for idx, (script, extra) in enumerate(STEPS, 1):
        cmd = [PY, "scripts/" + script] + extra
        proc = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8")
        code = proc.returncode
        if code != 0:
            failures += 1
        lines.append("[" + str(idx) + "/" + str(total) + "] python scripts/" + script + " " + " ".join(extra))
        lines.append("  EXIT=" + str(code))
        body = ((proc.stdout or "") + (proc.stderr or "")).strip().splitlines()
        for row in body:
            lines.append("  " + row.replace(str(ROOT) + "\\", "").replace(str(ROOT), "."))
        lines.append("")
    lines.append("汇总：" + str(total - failures) + "/" + str(total) + " 步 EXIT=0"
                 + ("" if failures == 0 else "，失败 " + str(failures) + " 步"))
    lines.append("")
    text = "\n".join(lines)
    report_dir = ROOT / "reports"
    report_dir.mkdir(parents=True, exist_ok=True)
    (report_dir / "test-log.txt").write_text(text, encoding="utf-8", newline="\n")
    print(text)
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    sys.exit(main())