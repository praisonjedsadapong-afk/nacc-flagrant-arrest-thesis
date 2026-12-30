#!/usr/bin/env python3
"""แปลงไฟล์ร่าง HTML เป็นหน้าเว็บแบบเรียบ (docs/index.html)
ใช้: python3 -I tools/make_page.py draft/original.html docs/index.html
- ตัดแถบข้าง สคริปต์ ฟอนต์ภายนอก คลาสทั้งหมด
- ใส่ป้าย (รอตรวจสอบ) ตาม tools/pending.json
"""
import sys, re, json, pathlib
from bs4 import BeautifulSoup

src, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
cfg = json.loads((pathlib.Path(__file__).parent / "pending.json").read_text(encoding="utf-8"))
soup = BeautifulSoup(src.read_text(encoding="utf-8"), "html.parser")
main = soup.find("main")

# ลบส่วนที่ไม่ใช้บนเว็บ
for sel in ["div.folio", "div.covgap", "div[class^=gap]"]:
    for t in main.select(sel): t.decompose()
toc = main.find(id="toc")
if toc: toc.decompose()
for t in main.find_all("colgroup"): t.decompose()
for t in main.select("a.back"): t.decompose()

def retag(el, name, prefix=None):
    el.name = name
    if prefix: el.insert(0, prefix)

for el in main.select("p.secheadctr"): retag(el, "h2")
for el in main.select("p.secheadl"): retag(el, "h3")
for el in main.select("h2.chtitle"):
    txt = " ".join(s.get_text(strip=True) for s in el.find_all("span"))
    el.clear(); el.string = txt
for el in main.select("div.fld"):
    lab, val = el.select_one(".fl"), el.select_one(".fv")
    el.clear(); b = soup.new_tag("strong"); b.string = lab.get_text() + ": "
    el.append(b); el.append(val.get_text()); el.name = "p"
for el in main.select("p.li"):
    mk, tx = el.select_one(".mk"), el.select_one(".tx")
    if mk and tx:
        t = soup.new_tag("span"); t.string = mk.get_text() + " "
        for c in list(tx.contents): t.append(c.extract())
        el.clear(); el.append(t); t.unwrap()
for el in main.select("p.quote"): 
    p = soup.new_tag("p")
    for c in list(el.contents): p.append(c.extract())
    el.clear(); el.name = "blockquote"; el.append(p)
for el in main.select("div.tw"): el.unwrap()
for el in main.select("div.cover"): el.unwrap()

# ป้ายรอตรวจสอบ
def tag(el, reason, before=None):
    s = soup.new_tag("span", attrs={"class": "pending"})
    s.string = f" (รอตรวจสอบ: {reason})"
    if before is not None: before.insert_after(s)
    else: el.append(s)

fns = {re.sub(r"\D", "", li["id"]): li for li in main.select("ol.fnlist li")}
marked = dict(cfg["footnotes"])
CPC_START = re.compile(r"\s*(ป\.วิ\.อาญา|ประมวลกฎหมายวิธีพิจารณาความอาญา)")
cpc_ok = set(cfg.get("cpc_verified", []))
cpc_fns = set()
for n, li in fns.items():          # เชิงอรรถ ป.วิ.อาญา: คำนวณเหตุผลจากมาตราที่ยังไม่ยืนยัน
    t = li.get_text()
    if not CPC_START.match(t): continue
    cpc_fns.add(n)
    secs = list(dict.fromkeys(re.findall(r"มาตรา\s*(\d+(?:/\d+)?)", t)))
    if "บัญชีแนบท้าย" in t: secs.append("บัญชีแนบท้าย")
    todo = [x for x in secs if x not in cpc_ok]
    explicit = marked.pop(n, None)   # เหตุผลที่ระบุเองใน pending.json ต่อท้ายเหตุผลอัตโนมัติ
    if todo:
        lab = lambda x: x if x == "บัญชีแนบท้าย" else "ม." + x
        done = [lab(x) for x in secs if x in cpc_ok]
        r = "ตัวบทจากเว็บเอกชน ยังไม่เทียบราชกิจจาฯ และยังไม่ยืนยันว่าเป็นฉบับแก้ไขล่าสุดหรือไม่"
        if done: r += "; ยืนยันแล้ว: " + ", ".join(done)
        marked[n] = r + "; ยังไม่ตรวจ: " + ", ".join(lab(x) for x in todo)
        if explicit: marked[n] += "; " + explicit
    elif explicit:
        marked[n] = explicit
if cfg.get("propagate_ah_laew"):
    changed = True
    while changed:
        changed = False
        for n, li in fns.items():
            if n in marked or n in cpc_fns or n in cfg.get("cleared", {}): continue
            # เชิงอรรถหนึ่งอาจรวมหลายแหล่ง จึงดูเป็นรายผู้เขียน งานที่ผู้ใช้ยืนยันแล้วไม่รับป้ายต่อ
            for who, k in re.findall(r"([^;]+?), อ้างแล้วเชิงอรรถที่ (\d+)", li.get_text()):
                if k in marked and who.replace("↑", "").strip() not in cfg.get("verified_sources", []):
                    marked[n] = f"อ้างอิงต่อจากเชิงอรรถที่ {k} ซึ่งยังไม่ยืนยัน"; changed = True
                    break
for n, reason in marked.items():
    if n in fns: tag(fns[n], reason)
for sup in main.select("sup"):          # ป้ายในเนื้อหา: ต่อท้ายตัวเลขเชิงอรรถที่ยังรอตรวจ
    n = re.sub(r"\D", "", sup.get("id", ""))
    if n in marked: tag(None, marked[n], before=sup)
sec = main.find(id="biblio")
nb = 0
for p in sec.select("p.bib"):
    t = p.get_text().strip()
    for pre, why in cfg["bibliography"].items():
        if t.startswith(pre):
            tag(p, why); nb += 1; break

# ล้าง attribute ที่ไม่จำเป็น
KEEP = {"id", "href", "colspan", "rowspan", "class"}
for el in main.find_all(True):
    for a in list(el.attrs):
        if a not in KEEP: del el[a]
        elif a == "class" and "pending" not in el.get("class", []) and not (el.name == "div" and "plan" in el.get("class", [])) and not (el.name == "mark" and ("adv" in el.get("class", []) or "fix" in el.get("class", []) or "org" in el.get("class", []) or "own" in el.get("class", []))): del el[a]
for el in main.find_all(["section", "span"]):
    if el.name == "section" and not el.get("id"): el.unwrap()
    elif el.name == "span" and "pending" not in (el.get("class") or []): el.unwrap()

# สารบัญแบบสั้น (ไม่มีเลขหน้า)
nav = ['<button id="navbtn" type="button" aria-label="สารบัญ">☰ สารบัญ</button><nav id="sidenav"><p><strong>สารบัญ</strong></p><ul>']
# หัวข้อย่อยพับได้: เปิดถึงระดับ x.x ส่วน x.x.x และ x.x.x.x กดลูกศรเพื่อเปิด
items = []
for h in main.find_all(["h2", "h3", "h4", "h5"]):
    sid = h.get("id") or (h.parent.get("id") if h.name == "h2" and h.parent and h.parent.name == "section" else None)
    name = h.get_text(strip=True)
    if sid and name != "สารบัญ": items.append((int(h.name[1]), sid, name))
def branch(i, lv):
    out = []
    while i < len(items) and items[i][0] >= lv:
        l, sid, name = items[i]; j, kids = i + 1, ""
        if j < len(items) and items[j][0] > l: j, kids = branch(j, items[j][0])
        a = f'<a href="#{sid}">{name}</a>'
        out.append(f'<li><details{" open" if l == 2 else ""}><summary>{a}</summary><ul>{kids}</ul></details></li>' if kids else f"<li>{a}</li>")
        i = j
    return i, "".join(out)
nav.append(branch(0, 2)[1])
nav.append("</ul></nav>")

CSS = """body{font-family:"TH Sarabun New","Angsana New","Sarabun",serif;font-size:20px;line-height:1.5;max-width:46rem;margin:1rem auto;padding:0 1rem;color:#000;background:#fff}
h2{font-size:1.3em;margin:1.6em 0 .4em}h3{font-size:1.15em;margin:1.2em 0 .3em}h4{font-size:1.05em;margin:1em 0 .2em}h5{font-size:1em;margin:.9em 0 .2em}
p{margin:.5em 0;text-align:justify}blockquote{margin:.5em 0 .5em 2em}
table{border-collapse:collapse;margin:.8em 0;width:100%}th,td{border:1px solid #000;padding:.2em .4em;vertical-align:top}
sup a{text-decoration:none}.pending{background:#ffe27a}mark.adv{background:#bfe3ff;color:inherit}.clean mark.adv{background:none}mark.fix{background:#ff9b9b;color:inherit}mark.org{background:#ffc078;color:inherit}.clean mark.org{background:none}mark.own{background:#b9f0b9;color:inherit}.clean mark.own{background:none}.clean mark.fix{background:none}.clean .pending{display:none}.plan{background:#eef3fb;border-left:4px solid #6b8ccf;padding:.4em .9em;margin:.6em 0;font-size:.88em;line-height:1.5;text-indent:0}.plan p{margin:.25em 0;text-indent:0}.plan del{color:#777}.clean .plan{display:none}.tools{user-select:none;border:1px solid #999;padding:.5em;margin:0 0 1em;font-size:.85em;font-family:sans-serif}.tools button{font:inherit;padding:.3em .8em;cursor:pointer}@media print{.tools,#sidenav,#navbtn,.plan{display:none}}#sidenav{position:fixed;top:0;left:0;bottom:0;width:15rem;overflow-y:auto;background:#f6f6f6;border-right:1px solid #ccc;padding:.5rem .8rem;font-size:.8em;line-height:1.35;z-index:10;box-sizing:border-box}#sidenav ul{list-style:none;padding:0;margin:0}#sidenav ul ul{padding-left:.8em}#sidenav summary{cursor:pointer}#sidenav li{margin:.35em 0}#sidenav a{text-decoration:none;color:#00e}#sidenav a:hover{text-decoration:underline}#navbtn{display:none;position:fixed;top:.5rem;left:.5rem;z-index:11;font:16px sans-serif;padding:.4em .7em;background:#fff;border:1px solid #999;border-radius:4px;cursor:pointer}[id]{scroll-margin-top:3rem}@media (min-width:1000px){body{margin-left:17rem}}@media (max-width:999px){#navbtn{display:block}#sidenav{transform:translateX(-100%);transition:transform .2s;padding-top:3rem;box-shadow:2px 0 8px rgba(0,0,0,.2)}body.navopen #sidenav{transform:none}body{padding-top:2.5rem}}"""
TOOLS = ('<div class="tools"><button id="cl" type="button">ซ่อนป้าย (รอตรวจสอบ) — สำหรับ copy ลง Word</button> '
         '<span>ป้ายสีเหลืองคือแหล่งที่ยังไม่ยืนยัน กดปุ่มเพื่อซ่อนก่อน copy; กดอีกครั้งเพื่อแสดง</span><br><span>สร้างหน้าเมื่อ ' + __import__("datetime").datetime.utcnow().strftime("%Y-%m-%d %H:%M") + ' UTC</span></div>\n'
         '<script>var b=document.getElementById("cl");b.onclick=function(){var c=document.body.classList.toggle("clean");'
         'b.textContent=c?"แสดงป้าย (รอตรวจสอบ)":"ซ่อนป้าย (รอตรวจสอบ) — สำหรับ copy ลง Word"};'
         'document.addEventListener("DOMContentLoaded",function(){var n=document.getElementById("navbtn");n.onclick=function(){document.body.classList.toggle("navopen")};'
         'document.querySelectorAll("#sidenav a").forEach(function(a){a.addEventListener("click",function(){document.body.classList.remove("navopen")})})});</script>\n')
title = soup.title.get_text()
html = (f'<!doctype html>\n<html lang="th"><head><meta charset="utf-8">'
        f'<meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<meta name="robots" content="noindex,nofollow"><title>{title}</title><style>{CSS}</style></head><body>\n'
        + TOOLS + "".join(nav) + "\n" + main.decode_contents() + "\n</body></html>\n")
html = re.sub(r"\n{2,}", "\n", html)
out.write_text(html, encoding="utf-8")
print(f"wrote {out} {len(html):,} chars | footnotes tagged {len([n for n in marked if n in fns])}/{len(fns)} | bibliography tagged {nb}")
