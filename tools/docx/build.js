// สร้างไฟล์ Word (.docx) ของสารนิพนธ์จาก JSON ที่ extract.py สกัดไว้
// ใช้: node tools/docx/build.js thesis.json out.docx clean|marked [ch1..ch5]
//   ถ้าระบุ ch1..ch5 จะสร้างเฉพาะบทนั้น (เลขหน้าเริ่ม 1; เลขเชิงอรรถต้องตั้งต่อด้วย numstart.py)
//   clean  = ฉบับสะอาด ไม่มีไฮไลต์และป้ายรอตรวจสอบ
//   marked = ฉบับทำงาน มีไฮไลต์สีตามแหล่ง (เขียว=ผู้วิจัยเขียนเอง ส้ม=อ้างถึงผ่านเล่มอื่น ฟ้า=ส่วนเจตนารมณ์ที่ผู้ใช้ทำไฮไลต์)
//            และป้าย [รอตรวจสอบ: เหตุผล] ที่เชิงอรรถ/บรรณานุกรมที่ยังไม่ยืนยัน (พื้นเหลือง)
// รูปแบบตามคู่มือ SPU: A4, ขอบ บน/ซ้าย 1.5 นิ้ว ล่าง/ขวา 1 นิ้ว, Angsana New 16 pt, เชิงอรรถ 14 pt,
// ชื่อบท 20 pt หนา กลาง, หัวข้อหลัก 18 pt หนา, หัวข้อรอง 16 pt หนา, เลขหน้ามุมบนขวา (โรมันส่วนต้น อารัมภบท/หน้าแรกของบทไม่พิมพ์เลข)
const fs = require("fs");
const D = require("docx");
const {
  Document, Packer, Paragraph, TextRun, FootnoteReferenceRun, AlignmentType, HeadingLevel, PageNumber, Header,
  TableOfContents, NumberFormat, ShadingType, SectionType, TabStopType, Tab,
} = D;

const [, , jsonPath, outPath, mode, onlyChapter] = process.argv;
if (!jsonPath || !outPath || !["clean", "marked"].includes(mode) || (onlyChapter && !/^ch[1-5]$/.test(onlyChapter))) {
  console.error("ใช้: node build.js thesis.json out.docx clean|marked [ch1..ch5]");
  process.exit(1);
}
const marked = mode === "marked";
const data = JSON.parse(fs.readFileSync(jsonPath, "utf8"));

const FONT = "Angsana New";
const SHADE = { own: "D9EAD3", org: "FCE5CD", adv: "DDEBF7" };
const THAI_TITLE = data.sections[0].blocks[0].r[0].t;
const J = AlignmentType.THAI_DISTRIBUTE;

// ---------- run ----------
function mkRuns(rs, base = {}) {
  return rs.map((r) => {
    if (r.fn) return new FootnoteReferenceRun(r.fn);
    const o = { text: r.t, font: FONT, ...base };
    if (r.b) o.bold = true;
    if (r.i) o.italics = true;
    if (marked && r.m) o.shading = { type: ShadingType.CLEAR, fill: SHADE[r.m] || "EEEEEE", color: "auto" };
    return new TextRun(o);
  });
}
const tagRun = (reason, size) =>
  new TextRun({ text: ` [รอตรวจสอบ: ${reason}]`, font: FONT, size, shading: { type: ShadingType.CLEAR, fill: "FFFF00", color: "auto" } });

// ---------- เชิงอรรถจริง ----------
const footnotes = {};
let usedFn = null;
if (onlyChapter) {
  usedFn = new Set();
  for (const b of data.sections.find((x) => x.id === onlyChapter).blocks) for (const r of b.r || []) if (r.fn) usedFn.add(String(r.fn));
}
for (const [n, rs] of Object.entries(data.footnotes)) {
  if (usedFn && !usedFn.has(n)) continue;
  const kids = mkRuns([{ t: " " }, ...rs], { size: 28 });
  if (marked && data.tags_fn[n]) kids.push(tagRun(data.tags_fn[n], 28));
  footnotes[n] = { children: [new Paragraph({ spacing: { after: 40 }, children: kids })] };
}

// ---------- ส่วนประกอบหน้า ----------
const pageHeader = () =>
  new Header({
    children: [new Paragraph({ alignment: AlignmentType.RIGHT, children: [new TextRun({ children: [PageNumber.CURRENT], font: FONT, size: 32 })] })],
  });
const blankHeader = () => new Header({ children: [new Paragraph({ children: [] })] });

const A4 = { width: 11906, height: 16838 };
// บน/ซ้าย 1.5 นิ้ว ล่าง/ขวา 1 นิ้ว; เลขหน้าห่างขอบบน 1 นิ้ว
const MARGIN = { top: 2160, left: 2160, bottom: 1440, right: 1440, header: 1440, footer: 720 };

// ---------- block -> paragraph ----------
function build(blocks, ctx = {}) {
  const out = [];
  let pendingGap = 0;
  for (const b of blocks) {
    const r = b.r || [];
    switch (b.k) {
      case "gap": pendingGap = ctx.gap || 2300; break;
      case "covt": out.push(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: pendingGap, after: 200 }, children: mkRuns(r, { size: 40, bold: true }) })); pendingGap = 0; break;
      case "covn": out.push(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: pendingGap }, children: mkRuns(r, { size: 40 }) })); pendingGap = 0; break;
      case "covf": out.push(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: pendingGap }, children: mkRuns(r, { size: 32, bold: true }) })); pendingGap = 0; break;
      case "fld": {
        const kids = [new TextRun({ text: b.label, font: FONT, size: 32, bold: !b.vt }), new TextRun({ children: [new Tab()], font: FONT, size: 32 }), ...mkRuns(r, { size: 32 })];
        out.push(new Paragraph({ tabStops: [{ type: TabStopType.LEFT, position: 3600 }], indent: { left: 3600, hanging: 3600 }, children: kids }));
        break;
      }
      case "secheadctr": out.push(new Paragraph({ heading: HeadingLevel.HEADING_1, alignment: AlignmentType.CENTER, spacing: { after: 520 }, children: mkRuns(r, { size: 36, bold: true }) })); break;
      case "secheadl": out.push(new Paragraph({ spacing: { before: 360 }, keepNext: true, children: mkRuns(r, { size: 32, bold: true }) })); break;
      case "chtitle": out.push(new Paragraph({ heading: HeadingLevel.HEADING_1, alignment: AlignmentType.CENTER, spacing: { before: 720, after: 600 }, children: [new TextRun({ text: `${b.no} ${b.name}`, font: FONT, size: 40, bold: true })] })); break;
      case "hA": out.push(new Paragraph({ heading: HeadingLevel.HEADING_2, children: mkRuns(r, { size: 36, bold: true }) })); break;
      case "hB": out.push(new Paragraph({ heading: HeadingLevel.HEADING_3, children: mkRuns(r, { size: 32, bold: true }) })); break;
      case "hC": out.push(new Paragraph({ heading: HeadingLevel.HEADING_4, children: mkRuns(r, { size: 32, bold: true }) })); break;
      case "p": out.push(new Paragraph({ alignment: J, indent: { firstLine: 720 }, children: mkRuns(r, { size: 32 }) })); break;
      case "li": out.push(new Paragraph({ alignment: J, tabStops: [{ type: TabStopType.LEFT, position: 1440 }], indent: { left: 1440, hanging: 360 }, children: [new TextRun({ text: b.mk, font: FONT, size: 32 }), new TextRun({ children: [new Tab()], font: FONT, size: 32 }), ...mkRuns(r, { size: 32 })] })); break;
      case "quote": out.push(new Paragraph({ alignment: J, indent: { left: 1440, right: 720 }, children: mkRuns(r, { size: 32 }) })); break;
      case "bib": {
        const kids = mkRuns(r, { size: 32 });
        if (marked) {
          const full = r.map((x) => x.t || "").join("");
          for (const [prefix, reason] of Object.entries(data.tags_bib)) {
            if (full.startsWith(prefix)) { kids.push(tagRun(reason, 32)); break; }
          }
        }
        out.push(new Paragraph({ alignment: J, indent: { left: 634, hanging: 634 }, children: kids }));
        break;
      }
      case "sig": out.push(new Paragraph({ indent: { left: 3456 }, children: mkRuns(r, { size: 32 }) })); break;
      case "gap1": out.push(new Paragraph({ children: [] })); break;
      default: throw new Error("block ไม่รู้จัก: " + b.k);
    }
  }
  return out;
}

// ---------- ประกอบ section ----------
const sections = [];
const secOf = (id) => data.sections.find((s) => s.id === id);
const numbered = (format, start, first) => ({
  type: SectionType.NEXT_PAGE,
  titlePage: !!first,
  page: { size: A4, margin: MARGIN, pageNumbers: start ? { start, formatType: format } : { formatType: format } },
});

// ปก (ไม่พิมพ์เลขหน้า)
for (const id of ["cover1", "cover2"]) {
  sections.push({ properties: { type: SectionType.NEXT_PAGE, page: { size: A4, margin: MARGIN } }, children: build(secOf(id).blocks, { gap: id === "cover1" ? 1500 : 3000 }) });
}
// ส่วนต้น เลขโรมัน (บทคัดย่อไทย = I)
const front = ["abs-th", "abs-en", "ack"];
front.forEach((id, i) => {
  sections.push({
    properties: numbered(NumberFormat.UPPER_ROMAN, i === 0 ? 1 : 0, false),
    headers: { default: pageHeader() },
    children: build(secOf(id).blocks),
  });
});
// สารบัญ (field: ใน Word ให้กดอัปเดตเมื่อเปิดไฟล์)
sections.push({
  properties: numbered(NumberFormat.UPPER_ROMAN, 0, false),
  headers: { default: pageHeader() },
  children: [
    new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 520 }, children: [new TextRun({ text: "สารบัญ", font: FONT, size: 36, bold: true })] }),
    new TableOfContents("สารบัญ", { hyperlink: true, headingStyleRange: "1-3" }),
  ],
});
// บทที่ 1-5 เลขอารบิก หน้าแรกของบทไม่พิมพ์เลข นับต่อเนื่อง
["ch1", "ch2", "ch3", "ch4", "ch5"].forEach((id, i) => {
  sections.push({
    properties: numbered(NumberFormat.DECIMAL, i === 0 ? 1 : 0, true),
    headers: { default: pageHeader(), first: blankHeader() },
    children: build(secOf(id).blocks),
  });
});
// บรรณานุกรม และประวัติผู้เขียน: หน้าแรกไม่พิมพ์เลข นับต่อเนื่อง
for (const id of ["biblio", "vita"]) {
  sections.push({
    properties: numbered(NumberFormat.DECIMAL, 0, true),
    headers: { default: pageHeader(), first: blankHeader() },
    children: build(secOf(id).blocks),
  });
}

if (onlyChapter) {
  sections.length = 0;
  sections.push({
    properties: numbered(NumberFormat.DECIMAL, 1, true),
    headers: { default: pageHeader(), first: blankHeader() },
    children: build(secOf(onlyChapter).blocks),
  });
  const refs = [...usedFn].map(Number);
  if (refs.length) console.log("FIRSTFN", Math.min(...refs));
}

const doc = new Document({
  creator: "สารนิพนธ์",
  title: THAI_TITLE,
  description: (onlyChapter ? onlyChapter + " " : "") + (marked ? "ฉบับทำงาน (มีไฮไลต์และป้ายรอตรวจสอบ)" : "ฉบับสะอาด"),
  features: { updateFields: true },
  footnotes,
  styles: {
    default: {
      document: { run: { font: FONT, size: 32, language: { value: "en-US", bidirectional: "th-TH" } }, paragraph: { spacing: { after: 0, line: 240 } } },
      heading1: { run: { font: FONT, size: 40, bold: true }, paragraph: { spacing: { before: 0, after: 0 }, keepNext: true, outlineLevel: 0 } },
      heading2: { run: { font: FONT, size: 36, bold: true }, paragraph: { spacing: { before: 540, after: 0 }, keepNext: true, outlineLevel: 1 } },
      heading3: { run: { font: FONT, size: 32, bold: true }, paragraph: { spacing: { before: 0, after: 0 }, indent: { firstLine: 720 }, keepNext: true, outlineLevel: 2 } },
      heading4: { run: { font: FONT, size: 32, bold: true }, paragraph: { spacing: { before: 0, after: 0 }, indent: { firstLine: 1080 }, keepNext: true, outlineLevel: 3 } },
    },
    paragraphStyles: [
      { id: "TOC1", name: "toc 1", basedOn: "Normal", next: "Normal", run: { font: FONT, size: 32 }, paragraph: { spacing: { before: 60, after: 0 } } },
      { id: "TOC2", name: "toc 2", basedOn: "Normal", next: "Normal", run: { font: FONT, size: 32 }, paragraph: { spacing: { before: 0, after: 0 }, indent: { left: 360 } } },
    ],
  },
  sections,
});

Packer.toBuffer(doc).then((buf) => {
  fs.writeFileSync(outPath, buf);
  console.log("เขียน", outPath, buf.length, "bytes");
});
