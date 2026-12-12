import sys
d=open(sys.argv[1],encoding='utf-8').read()
c3,c5=sys.argv[2],sys.argv[3]
def blk(a,b):
    i=d.index(a); return d[i:d.index(b,i)].strip()
intro=blk('ผู้วิจัยเลือกศึกษากฎหมายของฝรั่งเศสและสิงคโปร์','\n\nเชิงอรรถใหม่ 1')
rep=blk('ทั้งนี้ หน้า Légifrance ของ article 53','\n\nไม่มีเชิงอรรถใหม่')
s=open(c3,encoding='utf-8').read()
h='### 3.2.1 กฎหมายฝรั่งเศส'
assert s.count(h)==1
i=s.index(h); j=s.rfind('## 3.2 ',0,i)
seg=s[j:i]
assert seg.strip().count('\n')==0, repr(seg)
s=s[:i]+intro+'\n\n'+s[i:]
a='และแปลถ้อยคำเอง\n'
assert s.count(a)==1
s=s.replace(a,'และแปลถ้อยคำเอง '+rep+'\n')
open(c3,'w',encoding='utf-8').write(s)
t=open(c5,encoding='utf-8').read()
o='ตัวบทฝรั่งเศสตรวจจาก Légifrance ฉบับที่ใช้บังคับ ณ วันที่ระบุในเชิงอรรถ ผู้วิจัยแปลถ้อยคำเอง'
assert t.count(o)==1
t=t.replace(o,o+' และบทบัญญัติของประมวลกฎหมายวิธีพิจารณาความอาญาฝรั่งเศสที่ศึกษาจะถูกยกเลิกตั้งแต่วันที่ 1 มกราคม ค.ศ. 2029 ซึ่งผู้วิจัยยังไม่ได้ศึกษาบทบัญญัติที่จะใช้แทน')
open(c5,'w',encoding='utf-8').write(t)
print('ok')
