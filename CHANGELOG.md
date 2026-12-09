# Changelog

ทุกการเปลี่ยนแปลงที่มีนัยสำคัญจะถูกบันทึกไว้ที่นี่ รูปแบบอ้างอิง [Keep a Changelog](https://keepachangelog.com/th/1.1.0/) และ [Semantic Versioning](https://semver.org/spec/v2.0.0.html)

## [Unreleased]

### Added
- รวม skill สองชุดจากเอกสารออกแบบสองฉบับเข้าเป็นคลังเดียว พร้อมบันทึกเหตุผลของการคัดสรรใน `docs/architecture.md`
- `skills/epistemic-reasoning` — วงจรคิดที่มีหลักฐาน พร้อม constraint card, evidence tag, loop guard และการเลื่อนสถานะ pattern
- `skills/outcome-grounded-reasoning` — กรอบงานเปลี่ยนคำขอคลุมเครอให้เป็นผลลัพธ์ที่ทดสอบได้ พร้อม ledger และการเลือกวิธี
- ตัวตรวจระดับ repo: `scripts/validate_repo.py`, `scripts/validate_skill.py`, `scripts/check_registry.py`
- `registry/skills.yaml` + `registry/schema.json` พร้อม checksum ที่ CI ตรวจได้
- `tests/` พร้อม pytest, fixtures และแผน ablation
- `skills/cognitive-mesh` — skill ที่สาม: ทำงานเป็น mesh ของ node ที่รันแยกกันได้ พร้อมสคริปต์จริง 4 ตัว (prune, mapping, equilibrium, compose) และ references ภาษาไทย 5 ไฟล์
- `tests/test_mesh_nodes.py` — เทสต์สัญญา `run(payload) -> dict` ของ node script ทุกตัว
- ADR 0004 — เหตุผลที่ skill ที่สามแยกเป็น modular node mesh แทนการรวมเข้ากับสองตัวเดิม

## [0.1.0] - ยังไม่เผยแพร่

### Added
- โครงสร้าง repo เริ่มต้นจากเอกสารออกแบบสองฉบับ
