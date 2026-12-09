## สิ่งที่เปลี่ยน

<!-- หนึ่งถึงสองบรรทัด -->

## ผลกระทบ

- [ ] skill ที่เกี่ยวข้อง: ______
- [ ] เปลี่ยนกลไกหลัก (constraint / evidence tag / loop guard) — ต้องมีผู้ review
- [ ] มีการเพิ่ม fixture case ใน `tests/fixtures/cases.jsonl`
- [ ] ถ้าแตะ `skills/` แล้วรัน `python scripts/check_registry.py --update` และ commit `registry/skills.yaml`

## เหตุผล

<!-- ปัญหาคืออะไร ทำไมวิธีนี้ถึงได้ผล -->

## Checklist

- [ ] `python scripts/validate_repo.py` ผ่าน
- [ ] `python scripts/check_registry.py` ผ่าน
- [ ] `pytest -q` ผ่าน
- [ ] `SKILL.md` ไม่เกิน 500 บรรทัด
- [ ] ตัวเลขที่ยังไม่ได้ calibrate ทำเครื่องหมายไว้
- [ ] เพิ่มรายการใน `CHANGELOG.md` ใต้ Unreleased
