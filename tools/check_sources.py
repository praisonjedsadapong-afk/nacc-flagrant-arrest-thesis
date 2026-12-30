#!/usr/bin/env python3
"""ตรวจแหล่งอ้างอิงของบทหนึ่ง ๆ ตามแนวทางเขียนบทที่ 2 (research-notes/ch2-rewrite-guidelines-2026-12-20.md)

ใช้: python3 -I tools/check_sources.py [draft/src/ch2.txt] [--pages N] [--by-heading]

อ่านเชิงอรรถ [[fn: ...]] [[fn#key: ...]] [[fnp: เหตุผล :: ข้อความ]] จากไฟล์ chN.txt
จัดประเภทด้วยกฎคำสำคัญ จึงเป็นค่าประมาณ ใช้ตรวจเบื้องต้นก่อนส่งงาน ไม่ใช่การนับด้วยมือ
- ตัวบท/ระหว่างประเทศ, ฎีกา, เว็บ, ต่างประเทศ (อักษรละติน) แยกออก
- "เรื่องเดียวกัน" นับเป็นแหล่งเดียวกับเชิงอรรถก่อนหน้า
- เชิงอรรถที่รวมหลายแหล่ง (คั่นด้วยอัฒภาคนอกวงเล็บ) นับทุกแหล่ง ความหนาแน่นนับเป็นรายเชิงอรรถ
- กุญแจแหล่งรอง = ชื่อผู้แต่งก่อน "," หรือ ". (" (ผู้แต่งเดียวกันหลายเล่มรวมเป็นหนึ่ง)
"""
import re
import sys
from collections import Counter, OrderedDict

LIMIT_SHARE = 0.27      # แหล่งรองแหล่งเดียวไม่เกินร้อยละ 27 ของเชิงอรรถแหล่งรอง
MIN_DISTINCT = 14       # แหล่งรองภาษาไทยที่ต่างกันอย่างน้อย (ค่าต่ำสุดของ 9 เล่ม)
TARGET_DISTINCT = 22    # มัธยฐานของ 9 เล่ม
DENSITY = (0.9, 2.4)    # เชิงอรรถต่อหน้า
COURT_CAP = 25          # คำพิพากษาไม่เกินนี้ (ตีความว่าทั้งเล่ม ดูบันทึกแนวทาง)

STATUTE = ("ประมวลกฎหมาย", "พระราชบัญญัติ", "รัฐธรรมนูญ", "ระเบียบ", "กติการะหว่างประเทศ",
           "อนุสัญญา", "ปฏิญญา", "ข้อบังคับ", "คำสั่ง")


def footnotes(text):
    """คืนรายการ (หัวข้อ, ข้อความเชิงอรรถ) ตามลำดับในไฟล์"""
    out, head = [], "(ก่อนหัวข้อแรก)"
    pat = re.compile(r"\[\[fnp?(?:#[\w+]+)?:(.*?)\]\]", re.S)
    pos = 0
    for line in text.splitlines(keepends=True):
        m = re.match(r"^(#{1,3}) (.*)", line)
        if m:
            head = m.group(2).strip()
        for f in pat.findall(line):
            out.append((head, f.split("::")[-1].strip()))
    # เชิงอรรถที่ข้ามบรรทัด (ไม่มีในไฟล์จริง แต่กันไว้)
    if not out:
        for f in pat.findall(text):
            out.append((head, f.split("::")[-1].strip()))
    return out


def split_sources(fn):
    """แยกแหล่งในเชิงอรรถเดียวที่อัฒภาคนอกวงเล็บ"""
    parts, depth, cur = [], 0, ""
    for ch in fn:
        depth += (ch == "(") - (ch == ")")
        if ch == ";" and depth <= 0:
            parts.append(cur.strip())
            cur = ""
        else:
            cur += ch
    parts.append(cur.strip())
    return [x for x in parts if x]


def classify(fn, prev):
    s = fn.replace("//", "").strip()
    if s.startswith(("เรื่องเดียวกัน", "Id.", "Ibid")):
        return prev if prev else ("อื่น", "?")
    if s.startswith("คำพิพากษา") or s.startswith("ศาลฎีกา"):
        return ("ฎีกา", s[:40])
    if s.startswith(STATUTE):
        return ("ตัวบท", s[:30])
    if "(ออนไลน์)" in s or "เข้าถึงได้จาก" in s:
        return ("เว็บ", s[:30])
    if re.match(r"^[A-Za-z]", s):
        return ("ต่างประเทศ", s[:30])
    m = re.match(r"^(.+?)(?:,|\. ?\(|\. ?[\"“])", s)
    key = (m.group(1) if m else s[:25]).strip()
    return ("แหล่งรอง", key)


def main(argv):
    path = "draft/src/ch2.txt"
    pages, by_head = None, False
    it = iter(argv)
    for a in it:
        if a == "--pages":
            pages = float(next(it))
        elif a == "--by-heading":
            by_head = True
        else:
            path = a
    text = open(path, encoding="utf-8").read()
    fns = footnotes(text)
    rows, prev = [], None
    for head, fn in fns:
        for src in split_sources(fn):
            c = classify(src, prev)
            prev = c
            rows.append((head, c))
    n = len(fns)
    cat = Counter(c[0] for _, c in rows)
    print(f"ไฟล์: {path}")
    print(f"เชิงอรรถทั้งหมด {n} รายการ อ้าง {len(rows)} ครั้ง | " + " | ".join(f"{k} {v}" for k, v in cat.most_common()))
    sec = [c[1] for _, c in rows if c[0] == "แหล่งรอง"]
    cnt = Counter(sec)
    print(f"อ้างแหล่งรอง {len(sec)} ครั้ง จาก {len(cnt)} แหล่ง")
    ok = True
    if sec:
        top, tn = cnt.most_common(1)[0]
        share = tn / len(sec)
        flag = "เกินเกณฑ์" if share > LIMIT_SHARE else "ผ่าน"
        print(f"แหล่งที่อ้างมากสุด: {top} {tn}/{len(sec)} = {share:.0%} (เกณฑ์ไม่เกิน {LIMIT_SHARE:.0%}) {flag}")
        ok &= share <= LIMIT_SHARE
        print(f"แหล่งรองที่ต่างกัน {len(cnt)} (ขั้นต่ำ {MIN_DISTINCT} เป้าหมาย {TARGET_DISTINCT}) "
              + ("ผ่าน" if len(cnt) >= MIN_DISTINCT else "ยังไม่ถึงขั้นต่ำ"))
        ok &= len(cnt) >= MIN_DISTINCT
        print("งบต่อแหล่งที่เหลือได้ (ไม่เกิน 27% ของจำนวนแหล่งรองปัจจุบัน): "
              f"{int(LIMIT_SHARE * len(sec))} รายการ")
        for k, v in cnt.most_common():
            print(f"  {v:3d}  {k}")
    else:
        print("ยังไม่มีเชิงอรรถแหล่งรอง")
        ok = False
    courts = cat.get("ฎีกา", 0)
    print(f"คำพิพากษา {courts} รายการในไฟล์นี้ (เพดาน {COURT_CAP} ถ้านับทั้งเล่ม ดูบันทึกแนวทาง)")
    if pages:
        d = n / pages
        print(f"ความหนาแน่น {n}/{pages:g} = {d:.2f} รายการต่อหน้า (ช่วง {DENSITY[0]}-{DENSITY[1]}) "
              + ("ผ่าน" if DENSITY[0] <= d <= DENSITY[1] else "นอกช่วง"))
        ok &= DENSITY[0] <= d <= DENSITY[1]
    if by_head:
        print("\nรายหัวข้อ (แหล่งรองที่ต่างกัน / เชิงอรรถ):")
        per = Counter(h for h, _ in fns)
        g = OrderedDict()
        for head, c in rows:
            g.setdefault(head, []).append(c)
        for head, cs in g.items():
            keys = {c[1] for c in cs if c[0] == "แหล่งรอง"}
            print(f"  {len(keys):2d} / {per[head]:3d}  {head[:60]}  {', '.join(sorted(keys))[:90]}")
    print("\nสรุป:", "ผ่านทุกเกณฑ์ที่ตรวจได้" if ok else "มีเกณฑ์ที่ยังไม่ผ่านหรือยังไม่มีข้อมูล")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
