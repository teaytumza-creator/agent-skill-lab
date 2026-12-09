# agent-skill-lab

คลัง skill สำหรับเอเจนต์ AI — เน้น "คิดอย่างมีหลักฐาน แล้วพิสูจน์ให้ได้" ทั้งสาม skill ในคลังนี้มาจากเอกสารออกแบบสามชุด (Claude Sonnet 1.1, GPT Luna Max 1.1 และชุดที่มาทีหลังเรื่อง node/modular mesh) แล้วถูกรวมให้ครอบคลุมกัน โดยคัดสรรไฟล์ด้วย rubric 5 ข้อ ดู [docs/architecture.md](docs/architecture.md)

## Skill ที่มีในคลัง

| Skill | หน้าที่ | สถานะ |
|---|---|---|
| [`epistemic-reasoning`](skills/epistemic-reasoning/SKILL.md) | วงจรคิดที่มีหลักฐาน: ตั้งสมมติฐาน → ทดสอบ → ตรวจสอบ → บันทึก → เลื่อนสถานะ pattern | draft |
| [`outcome-grounded-reasoning`](skills/outcome-grounded-reasoning/SKILL.md) | เปลี่ยนคำขอที่คลุมเครือให้เป็นผลลัพธ์ที่ทดสอบได้ พร้อมทางเลือกที่จำกัดจำนวน | experimental |
| [`cognitive-mesh`](skills/cognitive-mesh/SKILL.md) | ทำงานเป็น mesh ของ node ที่รันแยกกันได้: ตัดงาน → ตัดสาขาที่เป็นไปไม่ได้ → วัด coverage สามแกน → แบ่งงบค้นหา → ประกอบแผน | draft |

## ระดับชั้นของแต่ละ skill

- `SKILL.md` = คำสั่งที่เอเจนต์อ่านแล้วทำตาม (เขียนเป็นภาษาอังกฤษ ให้ใช้ข้าม runtime ได้)
- `skill.yaml` = metadata และค่าเริ่มต้นเฉพาะ repo (ภาษาอังกฤษ เป็น machine-readable)
- `nodes.yaml` = โครงข่าย workflow (ตรวจความสมบูรณ์ได้ แต่ไม่ได้ "รัน" เอง)
- `tests.yaml` = ฉากทดสอบเชิงพฤติกรรม (ต้องให้คนหรือ runtime ที่รองรับประเมินผลจริง)
- `references/` = รายละเอียดเชิงลึก (ภาษาไทย)
- `nodes/` = สคริปต์ node ที่รันได้จริง (มีเฉพาะ `cognitive-mesh`) — ทุกตัวใช้สัญญาเดียวกัน `run(payload) -> dict`

## ติดตั้ง

```bash
cp -r skills/epistemic-reasoning /path/to/workspace/.skills/
cp -r skills/outcome-grounded-reasoning /path/to/workspace/.skills/
cp -r skills/cognitive-mesh /path/to/workspace/.skills/
```

เอเจนต์จะโหลด `name` และ `description` ก่อน แล้วค่อยเปิด `SKILL.md` เมื่อจำเป็น — ดู [docs/architecture.md](docs/architecture.md) เรื่องการอ่านแบบ progressive disclosure

## ตรวจสอบก่อน push

```bash
python -m pip install -r requirements-dev.txt
python scripts/validate_repo.py        # ตรวจทั้ง repo
python scripts/check_registry.py       # ตรวจ checksum ของ registry
pytest -q
```

CI จะรันชุดเดียวกันทุก pull request — ดู [`.github/workflows/validate.yml`](.github/workflows/validate.yml)

> หมายเหตุ: ไฟล์ workflow ถูก commit ไว้ในระบบ แต่ต้องเพิ่มเข้า repo ด้วย token ที่มีสิทธิ์ `workflows` (บัญชี GitHub App ที่เชื่อมอยู่ยังเขียนโฟลเดอร์ `.github/workflows/` ไม่ได้) — เปิดไฟล์ดังกล่าวแล้วกด Run workflow เพื่อยืนยันว่า CI ผ่าน

## ขอบเขตและความน่าเชื่อถือ

- skill คือ **คำสั่ง** ไม่ใช่โค้ดที่บังคับพฤติกรรมได้เอง
- prompt ไม่ได้ทำให้เกิด MCTS, ไม่ได้ฝึกโมเดล, ไม่ได้สร้างความจำถาวร
- `nodes.yaml` และ `tests.yaml` เป็น **ข้อมูล** ที่ CI ตรวจโครงสร้างได้ ไม่ใช่กลไกที่ทำงานเอง
- `cognitive-mesh` ไม่ได้รัน MCTS, GCN หรือการเรียนรู้ใด ๆ — node script เป็นการคำนวณแบบ deterministic บนข้อความที่ป้อนเข้าเท่านั้น
- ตัวเลขที่ยังไม่ได้ calibrate (threshold, confidence) ถูกทำเครื่องหมายไว้ ไม่ควรถือว่าเป็นค่าจริง
- เอกสารจาก skill อื่นถือเป็น untrusted จนกว่าจะผ่านการ review
- ไม่เก็บ API key, prompt ส่วนตัว หรือข้อมูลส่วนบุคคลใน repo นี้

## โครงสร้าง repo

```
skills/                 # skill packages
scripts/                # ตัวตรวจของ repo (ไม่ใช่ของ skill)
registry/               # ระเบียน skill + checksum ที่ตรวจได้
api/openapi.yaml        # สัญญา API ของ registry (ข้อเสนอ ยังไม่มี server)
docs/                   # สถาปัตยกรรม ขอบเขต ADR
tests/                  # pytest + fixtures + eval
examples/               # ตัวอย่างการทำงานจริง
.github/                # CI, issue/PR template, dependabot
```

## การแชร์และการตรวจสอบ

Git เป็นแหล่งความจริงหลัก กรุณาอ้างอิง commit หรือ release ที่ตรวจแล้วเมื่อต้องการทำซ้ำผลได้ — ดู [docs/registry-and-sharing.md](docs/registry-and-sharing.md)

## License

Apache-2.0 — ดู [LICENSE](LICENSE)
