#!/usr/bin/env bash
# สร้างไฟล์ Word ของสารนิพนธ์ทั้งเล่ม (2 ฉบับ) ลง draft/word/
#   thesis-clean.docx  = ฉบับสะอาด (ไม่มีไฮไลต์/ป้ายรอตรวจสอบ)
#   thesis-marked.docx = ฉบับทำงาน (มีไฮไลต์สีตามแหล่ง + ป้าย [รอตรวจสอบ: ...])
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
