#!/usr/bin/env bash
# สร้างไฟล์ Word ของสารนิพนธ์ทั้งเล่ม (2 ฉบับ) ลง draft/word/
#   thesis-clean.docx  = ฉบับสะอาด (ไม่มีไฮไลต์/ป้ายรอตรวจสอบ)
#   thesis-marked.docx = ฉบับทำงาน (มีไฮไลต์สีตามแหล่ง + ป้าย [รอตรวจสอบ: ...])
# และไฟล์รายบท draft/word/chapters/thesis-ch{1..5}-{clean,marked}.docx
#   (เลขหน้าเริ่ม 1 ทุกไฟล์; เลขเชิงอรรถตรงกับเล่มรวม)
# ต้องมี: python3 + beautifulsoup4, node + docx (npm)
set -euo pipefail
cd "$(dirname "$0")/../.."
OUT=draft/word
mkdir -p "$OUT"
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
python3 -I tools/docx/extract.py draft/original.html tools/pending.json "$TMP/thesis.json"
for m in clean marked; do
  node tools/docx/build.js "$TMP/thesis.json" "$OUT/thesis-$m.docx" "$m"
  (zip -d "$OUT/thesis-$m.docx" '*/' >/dev/null 2>&1 || true)   # ตัด folder entry ในไฟล์ zip
done

CH="$OUT/chapters"
mkdir -p "$CH"
for c in ch1 ch2 ch3 ch4 ch5; do
  for m in clean marked; do
    f="$CH/thesis-$c-$m.docx"
    first=$(node tools/docx/build.js "$TMP/thesis.json" "$f" "$m" "$c" | sed -n 's/^FIRSTFN //p')
    if [ -n "$first" ] && [ "$first" != "1" ]; then python3 -I tools/docx/numstart.py "$f" "$first"; fi
    (zip -d "$f" '*/' >/dev/null 2>&1 || true)
  done
done
