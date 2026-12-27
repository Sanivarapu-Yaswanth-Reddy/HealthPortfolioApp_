"""Checks the finished PDFs: every line of code is there, no demo secrets, and the index points to the right pages.

    python -X utf8 dev/check_code_pdf.py <pdf> [<pdf> ...]
"""
import os
import re
import sys

import pymupdf

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import code_listing as L  # noqa: E402


def squeeze(x):
    return re.sub(r"\s+", "", x)


tree = L.load()
places, _ = L._places(tree)
rows = [r for _, fs in tree for _, runs in fs for _, c in runs for r in c.split("\n") if r.strip()]
for pdf in sys.argv[1:]:
    d = pymupdf.open(pdf)
    pages = [p.get_text() for p in d]
    body = "".join(squeeze(p.get_text(clip=pymupdf.Rect(0, 0, 595, 790))) for p in d)
    missing = [r for r in rows if squeeze(r) not in body]
    text = "".join(pages)
    shift = int(re.findall(r"^\s*(\d+)\s*$", d[0].get_text(clip=pymupdf.Rect(0, 790, 595, 842)), re.M)[-1]) - 1
    run = [re.findall(r"\d+", p.get_text(clip=pymupdf.Rect(0, 790, 595, 842))) for p in d]
    odd = [i + 1 for i, r in enumerate(run) if r != [str(i + 1 + shift)]]
    first = next(i for i, t in enumerate(pages) if re.search(rf"^{L.MAIN}\s*$", t, re.M) and "app.py" in t)
    index, lang, feature, bad, n = [], None, None, [], 0
    for t in pages[first:first + 4]:
        index += t.split("\n")
        if "app.yaml" in t:
            break
    short = {(la, f, L._short(p)): p for la, f, p in places}
    joined = "\n".join(index)
    for ln in re.findall(r"^(.*\S)\s*$", joined, re.M):
        m = re.match(r"^(\S.*?)[ .\t]{2,}([\d, ]+)$", ln)
        name = (m.group(1) if m else ln).strip()
        if name in L.LANGUAGES and m:
            lang = name
        elif name in L.STRUCTURE and not m:
            feature = name
        elif m and (lang, feature, name) in short:
            n += 1
            for pg in re.findall(r"\d+", m.group(2)):
                t = pages[int(pg) - 1 - shift]
                if not re.search(rf"^{re.escape(name)}\s*$", t, re.M) and not re.search(rf"^{re.escape(feature)}\s*$", t, re.M):
                    bad.append((lang, feature, name, pg))
    # every place where a feature's code starts must be among the pages listed for it
    listed, flat = L.read_index(pdf) if first < 6 else {}, [squeeze(t) for t in pages]
    for la, files in tree if listed else []:
        for path, runs in files:
            for feat, code in runs:
                at = {str(i + 1 + shift) for i, t in enumerate(flat) if squeeze(code.split("\n")[0])[:60] in t}
                if not at & set(re.findall(r"\d+", listed[la, feat, L._short(path)])):
                    bad.append(("place not listed", feat, path, sorted(at)[:3]))
    print(os.path.basename(pdf), len(d), "pages | rows", len(rows), "missing", len(missing), "| secrets",
          text.count("Demo1234") + text.count("DEMOCITY"), "| index entries", n, "of", len(places), "wrong", bad[:5],
          "| errors", text.count("Error!"),
          f"| printed pages {1 + shift}-{len(d) + shift}, misnumbered", odd)
    for m in missing[:4]:
        print("   ", m[:120])
