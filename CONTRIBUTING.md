# การมีส่วนร่วม

ขอบคุณที่สนใจช่วยทำให้ skill ในคลังนี้ดีขึ้น

## เส้นทางการเสนอ skill หรือการแก้ไข

1. เปิด issue ด้วย template `skill_proposal` ระบุ problem, input/output, failure case และหลักฐานว่าการเปลี่ยนมีผลจริง
2. แตก branch แล้วแก้ไข
3. เพิ่มหรือแก้ `tests/fixtures/cases.jsonl` อย่างน้อยหนึ่งกรณีที่เกี่ยวกับการเปลี่ยน
4. รันการตรวจในเครื่อง:

   ```bash
   python scripts/validate_repo.py
   python scripts/check_registry.py
   pytest -q
   ```

5. ถ้าเปลี่ยนไฟล์ใน `skills/` ให้รัน `python scripts/check_registry.py --update` แล้ว commit `registry/skills.yaml` ด้วย
6. เพิ่มรายการใน `CHANGELOG.md` ใต้หัวข้อ Unreleased
7. เปิด pull request แล้วเลือก checklist ใน template

## เกณฑ์การรับ

- ต้องแยก "สิ่งที่พิสูจน์ได้" ออกจาก "สิ่งที่เป็นอุปมา" ให้ชัด — ดู `docs/scope.md`
- ตัวเลขที่ยังไม่ได้ calibrate ต้องทำเครื่องหมายไว้ ไม่ใช่เขียนเป็นค่าคงที่เฉลี่ย
- อย่าเพิ่มข้อกำหนดในรูป `ALWAYS`/`NEVER` — เขียนเหตุผลแทน ดู `references/*` ของแต่ละ skill
- ไฟล์ใน `skills/` ต้องไม่มี `README.md`, `CHANGELOG.md`, `install.sh`, `.env` หรือ `.gitignore` ปะปน
- `SKILL.md` ต้องไม่เกิน 500 บรรทัด รายละเอียดที่ไม่ได้ใช้ทุกครั้งต้องแยกไป `references/`

## Review

- ผู้ดูแลที่ระบุใน `CODEOWNERS` เป็นผู้ตรวจการเปลี่ยนแปลงที่แตะกลไกหลัก (constraint, evidence tag, loop guard)
- การเปลี่ยนที่กระทบ `registry/skills.yaml` ต้องมาพร้อม checksum ที่อัปเดตแล้ว
