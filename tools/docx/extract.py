#!/usr/bin/env python3
"""สกัดเนื้อหาจาก draft/original.html เป็น JSON สำหรับ build.js (สร้างไฟล์ Word)

ใช้: python3 -I tools/docx/extract.py draft/original.html tools/pending.json out.json
ไม่แก้ไฟล์ต้นฉบับ อ่านอย่างเดียว
"""
import json
import re
import sys

from bs4 import BeautifulSoup, NavigableString

src, pending_path, out_path = sys.argv[1:4]
soup = BeautifulSoup(open(src, encoding="utf-8").read(), "html.parser")
pend = json.load(open(pending_path, encoding="utf-8"))
main = soup.find("main")
WS = re.compile(r"[ \t\r\n]+")


def runs(node, st=None):
    """แปลง inline element เป็นรายการ run: {t, b, i, m} หรือ {fn}"""
    st = st or {}
    out = []
    for ch in node.children:
        if isinstance(ch, NavigableString):
            t = WS.sub(" ", str(ch))
            if t:
                out.append({"t": t, **st})
            continue
        cls = ch.get("class") or []
        if ch.name == "sup" and "fnref" in cls:
            out.append({"fn": int(ch.get_text(strip=True))})
        elif ch.name in ("strong", "b"):
            out += runs(ch, {**st, "b": 1})
        elif ch.name in ("em", "i"):
            out += runs(ch, {**st, "i": 1})
        elif ch.name == "mark":
            out += runs(ch, {**st, "m": cls[0] if cls else "x"})
        elif ch.name == "a" and "back" in cls:
            continue
        else:
            out += runs(ch, st)
    return clean(out)


def clean(rs):
    """ตัดช่องว่างหัวท้าย รวม run ที่รูปแบบเหมือนกันติดกัน"""
    merged = []
    for r in rs:
        if merged and "t" in r and "t" in merged[-1] and \
                {k: v for k, v in r.items() if k != "t"} == {k: v for k, v in merged[-1].items() if k != "t"}:
            merged[-1]["t"] += r["t"]
        else:
            merged.append(dict(r))
    # ตัดหัว
    while merged and "t" in merged[0]:
        merged[0]["t"] = merged[0]["t"].lstrip(" ")
        if merged[0]["t"]:
            break
        merged.pop(0)
    # ตัดท้าย
    while merged and "t" in merged[-1]:
        merged[-1]["t"] = merged[-1]["t"].rstrip(" ")
        if merged[-1]["t"]:
            break
        merged.pop()
    return merged


def text(node):
    return WS.sub(" ", node.get_text()).strip()


def blocks_of(sec):
    out = []
    for el in sec.find_all(True, recursive=False):
        cls = el.get("class") or []
        if el.name == "div" and "folio" in cls:
            continue
        if el.name == "div" and "plan" in cls:
            continue
        if el.name == "div" and "cover" in cls:
            for c in el.find_all(True, recursive=False):
                cc = c.get("class") or []
                if c.name == "div" and "covgap" in cc:
                    out.append({"k": "gap"})
                else:
                    out.append({"k": cc[0], "r": runs(c)})
        elif el.name == "div" and "fld" in cls:
            out.append({"k": "fld", "vt": "vt" in cls,
                        "label": text(el.find(class_="fl")), "r": runs(el.find(class_="fv"))})
        elif el.name == "div" and "gap1" in cls:
            out.append({"k": "gap1"})
        elif el.name == "h2" and "chtitle" in cls:
            out.append({"k": "chtitle", "no": text(el.find(class_="chno")), "name": text(el.find(class_="chname"))})
        elif el.name == "h3":
            out.append({"k": "hA", "r": runs(el)})
        elif el.name == "h4":
            out.append({"k": "hB", "r": runs(el)})
        elif el.name == "h5":
            out.append({"k": "hC", "r": runs(el)})
        elif el.name == "p" and "li" in cls:
            out.append({"k": "li", "mk": text(el.find(class_="mk")), "r": runs(el.find(class_="tx"))})
        elif el.name == "p" and "quote" in cls:
            out.append({"k": "quote", "r": runs(el)})
        elif el.name == "p" and "bib" in cls:
            out.append({"k": "bib", "r": runs(el)})
        elif el.name == "p" and ("secheadctr" in cls or "secheadl" in cls):
            out.append({"k": cls[0], "r": runs(el)})
        elif el.name == "p" and "sig" in cls:
            out.append({"k": "sig", "r": runs(el)})
        elif el.name == "p" and "b" in cls:
            out.append({"k": "p", "r": runs(el)})
        else:
            raise SystemExit(f"ไม่รู้จัก element: {el.name} {cls}")
    return out


sections = []
for sec in main.find_all("section", recursive=False):
    cls = sec.get("class") or []
    sid = sec.get("id")
    first = sec.find(True, class_="chtitle")
    if "cover-sheet" in cls:
        sid = "cover%d" % (1 + sum(1 for s in sections if s["id"].startswith("cover")))
    elif first is not None:
        sid = first["id"]
    if sid in ("toc", "notes"):
        continue  # สารบัญสร้างใหม่เป็น field ใน Word; เชิงอรรถใช้ footnote จริง
    sections.append({"id": sid, "blocks": blocks_of(sec)})

footnotes = {}
for li in main.select("ol.fnlist li"):
    footnotes[int(li["id"].split("-")[1])] = runs(li)

# ลำดับเลขเชิงอรรถในเนื้อความต้องเป็น 1..N ต่อเนื่อง
refs = []
for s in sections:
    for b in s["blocks"]:
        for r in b.get("r", []):
            if "fn" in r:
                refs.append(r["fn"])
assert refs == list(range(1, len(refs) + 1)), "เลขเชิงอรรถในเนื้อความไม่เรียงต่อเนื่อง"
assert sorted(footnotes) == refs, "เชิงอรรถท้ายเล่มไม่ตรงกับที่อ้างในเนื้อความ"

tags_fn = {int(k): v for k, v in pend["footnotes"].items()}
tags_bib = dict(pend["bibliography"])

json.dump({"sections": sections, "footnotes": {str(k): v for k, v in footnotes.items()},
           "tags_fn": {str(k): v for k, v in tags_fn.items()}, "tags_bib": tags_bib},
          open(out_path, "w", encoding="utf-8"), ensure_ascii=False)
print("sections:", [s["id"] for s in sections])
print("footnotes:", len(footnotes), "tagged:", len(tags_fn), "bib tagged:", len(tags_bib))
