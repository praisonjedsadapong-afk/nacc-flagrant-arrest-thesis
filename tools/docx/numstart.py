#!/usr/bin/env python3
"""ตั้งเลขเชิงอรรถเริ่มต้นของไฟล์ Word รายบท (ให้เลขตรงกับเล่มรวม เพื่อให้ "อ้างแล้วเชิงอรรถที่ N" ยังถูก)
ใช้: python3 -I tools/docx/numstart.py file.docx N
"""
import re
import shutil
import sys
import zipfile

path, n = sys.argv[1], int(sys.argv[2])
tmp = path + ".tmp"
with zipfile.ZipFile(path) as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
    for item in zin.infolist():
        data = zin.read(item.filename)
        if item.filename == "word/document.xml":
            x = data.decode("utf-8")
            assert x.count("<w:sectPr>") == 1 and "<w:footnotePr>" not in x
            x = x.replace("<w:type w:val=\"nextPage\"/>", f'<w:footnotePr><w:numStart w:val="{n}"/></w:footnotePr><w:type w:val="nextPage"/>', 1)
            assert f'w:numStart w:val="{n}"' in x
            data = x.encode("utf-8")
        zout.writestr(item, data)
shutil.move(tmp, path)
