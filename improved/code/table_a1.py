"""Read the list of AI skills (Table A1) from the paper's PDF, by word positions.

The table has two columns of (N, Skill); long names wrap onto a second line with no number. The list is never typed here.
"""
import os
import re
import sys
import unicodedata

import fitz  # PyMuPDF


def _lines(words, ytol=3.0):
    """Group words into lines by their top coordinate."""
    lines = []
    for w in sorted(words, key=lambda w: (round(w[1]), w[0])):
        if lines and abs(lines[-1][0] - w[1]) <= ytol:
            lines[-1][1].append(w)
        else:
            lines.append([w[1], [w]])
    return lines


def _table_pages(doc):
    pages = []
    for i, page in enumerate(doc):
        t = page.get_text()
        if re.search(r"Table A1\.", t) or re.search(r"Table A1\s+\S\s+Continued", t):
            pages.append(i)
    return pages


def read_table_a1(pdf_path):
    if not os.path.isfile(pdf_path):
        sys.exit("STOP: the paper's PDF is missing: " + pdf_path + ". Download the accepted manuscript from "
                 "https://lirias.kuleuven.be/retrieve/0d1a16de-e2c3-4a25-9d68-6a14ecac338b and save it under this name.")
    doc = fitz.open(pdf_path)
    pages = _table_pages(doc)
    if not pages:
        sys.exit("STOP: no page with 'Table A1.' in " + pdf_path)
    items = {}
    for p in pages:
        words = doc[p].get_text("words")
        # header row: words "N" "Skill" "N" "Skill"
        heads = [w for w in words if w[4] in ("N", "Skill")]
        hy = min(w[1] for w in heads if w[4] == "N")
        row = sorted([w for w in heads if abs(w[1] - hy) < 3], key=lambda w: w[0])
        if [w[4] for w in row] != ["N", "Skill", "N", "Skill"]:
            sys.exit(f"STOP: header of Table A1 not found on page {p + 1}")
        cols = [(row[0][0], row[1][0], row[2][0]), (row[2][0], row[3][0], 1e9)]  # (num x, skill x, end x)
        current = [None, None]
        for y, ws in _lines([w for w in words if w[1] > hy + 3]):
            texts = [w[4] for w in ws]
            if "Continued" in texts:
                break
            if len(texts) == 1 and texts[0].isdigit():
                continue  # the page number
            for c, (nx, sx, ex) in enumerate(cols):
                num = [w for w in ws if abs(w[0] - nx) < 6 and w[4].isdigit()]
                skill = [w[4] for w in sorted(ws, key=lambda w: w[0]) if sx - 3 <= w[0] < ex - 3]
                if num and skill:
                    n = int(num[0][4])
                    items[n] = unicodedata.normalize("NFKC", " ".join(skill))
                    current[c] = n
                elif skill and current[c] is not None:
                    items[current[c]] += " " + unicodedata.normalize("NFKC", " ".join(skill))
    nums = sorted(items)
    if nums != list(range(1, len(nums) + 1)):
        sys.exit("STOP: Table A1 numbering has a gap: " + str(nums))
    names = [items[n] for n in nums]
    if len({norm(s) for s in names}) != len(names):
        sys.exit("STOP: Table A1 has a repeated name")
    return names


def norm(s):
    return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", str(s))).strip().lower()


if __name__ == "__main__":
    for i, s in enumerate(read_table_a1(sys.argv[1]), 1):
        print(i, s, sep="\t")
