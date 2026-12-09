# สถาปัตยกรรมและที่มาของไฟล์

คลังนี้เกิดจากเอกสารออกแบบสามชุด — `claude sonnet GitHub 1.1` (เรียกว่า **ฉบับ A**) และ `gpt luna max update 1.1` (เรียกว่า **ฉบับ B**) ซึ่งผู้เขียนได้สกัดออกมาจากกระบวนการคิดของตัวเองแล้วทดสอบในงานจริง รวมกับเอกสารแนวคิดที่มาทีหลัง (`แบบที่2.pdf` เรื่อง node/modular mesh และ `Invariance is.pdf` เรื่องศัพท์เชิงโครงสร้าง) ซึ่งนำมาเป็น skill ที่สาม `cognitive-mesh`

การรวมไฟล์จากสองแบบมีเงื่อนไข: ต้องตอบคำถามว่า "ไฟล์นี้ **ดี** อย่างไร" ได้ก่อน มิฉะนั้นคลังจะกลายเป็นการรวมทั้งสองฉบับเข้าด้วยกันโดยไม่ได้ตัดสินใจอะไร

## Rubric ที่ใช้ตัดสิน

เกณฑ์ห้าข้อ ใช้กับทุกไฟล์ในทั้งสองฉบับ

| # | เกณฑ์ | ถามว่า | ถ้าไม่ผ่าน |
|---|---|---|---|
| 1 | **หน้าที่ชัด** | ไฟล์นี้มีงานเดียวที่ชัดเจนไหม อ่านแล้วรู้ไหมว่ามันทำอะไร | รวมกับไฟล์อื่นหรือตัดทิ้ง |
| 2 | **ตรวจสอบได้จริง** | มีคนหรือ CI ตรวจมันได้ไหม ไม่ใช่แค่ "ควรจะดี" | เขียนใหม่ให้ตรวจได้ หรือตัดทิ้ง |
| 3 | **ไม่ซ้ำ** | มีไฟล์อื่นทำหน้าที่เดียวกันไหม | รวมเข้าด้วยกัน เลือกแบบที่ชัดกว่า |
| 4 | **ไม่สร้างความดูกเกินจริง** | มันทำให้เอเจนต์ดูมีวินัยขึ้นจริงไหม หรือแค่ทำให้ดูเหมือนมีกลไก | ตัดกลไกปลอมออก เหลือเฉพาะที่ทำงานได้จริง |
| 5 | **เสื่อมเงียบแต่ให้ตรวจได้** | ถ้ามันเสื่อมเงียบ ๆ ใครจะรู้ | เพิ่มการตรวจ หรือไม่เก็บไว้เลย |

เกณฑ์ข้อ 4 ตัดสินใจกรณีที่ฉบับ B ชอบมากกว่า: `nodes.yaml` และ `tests.yaml` อธิบายโครงสร้างได้ดี แต่ไม่มี runtime ใดรันมันได้ การเขียนชื่อ MCTS หรือ "mesh" ลงใน prompt ไม่ทำให้กลไกนั้นเกิดขึ้น — เอกสารทั้งสองฉบับก็ยอมรับเรื่องนี้ ดู `docs/scope.md`

## ตัดสินใจรายไฟล์

| ไฟล์ | ที่มา | ตัดสิน | เหตุผล |
|---|---|---|---|
| `skills/*/SKILL.md` | A + B | รวม | A ให้วงจรที่ตรวจสอบได้ (constraint card, evidence tag, loop guard) B ให้ขอบเขตความเชื่อถือและ output contract — ทั้งคู่จำเป็น |
| `references/constraints.md` | A | เก็บจาก A | ตาราง tier + constraint card ชัดกว่า ไม่ซ้ำกับไฟล์อื่น |
| `references/evidence-and-calibration.md` | A | เก็บจาก A | evidence tag + เพดาน confidence + การรับมือ pushback — หัวใจของฉบับ A |
| `references/loop-guard.md` | A | เก็บจาก A | fingerprint + trigger + กฎ reframe หนึ่งครั้ง ไม่มีใน B |
| `references/outcome-promotion.md` | A | เก็บจาก A | ลำดับ candidate → verified → SOP → prototype + held-out set ไม่มีใน B |
| `references/search-control.md` | A | เก็บจาก A | โหมด manual/scripted + novelty slot + งบค้นหา |
| `references/structure-mapping.md` | A | เก็บจาก A | ตาราง entities/relations/invariants/mismatches ใช้ร่วมกับ B ได้ |
| `references/hierarchy-heuristic.md` | A | เก็บจาก A | ลำดับชั้นเอกสาร + การตรวจการตัดถ้าง — ป้องกันคำสั่งฝังในเนื้อหา |
| `references/epistemic-loop.md` | A | เก็บจาก A | รายละเอียดขั้นตอน + run record template |
| `references/epistemic-ledger.md` | B | เก็บจาก B | ต่างจาก run record ของ A: เป็นบันทึกข้ามรอบ |
| `references/learning-loop.md` | B | เก็บจาก B | ขั้นตอนจากบทเรียนเป็น pattern — เติมช่องว่างของ A |
| `references/method-selection.md` | B | เก็บจาก B | เงื่อนไขการใช้ MCTS + bounded adaptive effort |
| `scripts/bounded_search.py` | A | เก็บจาก A | โค้ดที่รันได้จริง ต่างจากการอ้างถึงกลไกลอย ๆ |
| `assets/run_record.schema.yaml` | A | เก็บจาก A | สัญญาของ artifact ที่แต่ละรอบต้องทิ้งไว้ |
| `skill.yaml / nodes.yaml / tests.yaml` | B | เก็บจาก B | แยกชั้นข้อมูลออกจากคำสั่ง + ให้ CI ตรวจโครงสร้างได้ |
| `registry/skills.yaml + schema.json` | A + B | รวม | A มี checksum, B มีสัญญา API — เก็บทั้งคู่ |
| `scripts/validate_skill.py` | A | เก็บจาก A | ตัวตรวจระดับ skill ที่ละเอียดกว่า |
| `scripts/validate_repo.py` | B | เก็บจาก B | ตัวตรวจระดับ repo ที่ครอบคลุม fixture, registry, ADR |
| `scripts/check_registry.py` | A | เก็บจาก A | checksum guard |
| `api/openapi.yaml` | B | เก็บจาก B | สัญญา registry — ระบุชัดว่ายังไม่มี server |
| `tests/eval/ablation.yaml` | A | เก็บจาก A | แผนวัดว่ากลไกไหน "ได้ผลจริง" |
| `docs/scope.md` | A + B | รวม | ขอบเขตที่ไม่ขัดกับสถาปัตยกรรมโมเดล (เรื่องที่ทั้งสองฉบับตกลงกัน) |
| `docs/analogies.md` | A | เก็บจาก A | กฎที่อุปมาเป็นภาพอธิบาย ไม่ใช่หลักฐาน |
| `docs/adr/*` | ทั้งสอง | เขียนใหม่ | ADR ต้องเป็นการตัดสินใจของ repo นี้ ไม่ใช่คัดลอกจากต้นฉบับ |
| `CODEOWNERS / SECURITY.md / CODE_OF_CONDUCT.md` | A + B | รวม | ข้อกำหนดมาตรฐานของ repo สาธารณะ |
| `scripts/validate_repo.py` เดิมของ B (ตรวจ registry กับ skills) | B | รวมเข้า validate_repo.py | คนละหน้าที่จริง |

## สิ่งที่ตัดทิ้ง

- ไฟล์ซ้ำระหว่างสองฉบับที่ทำหน้าที่เดียวกัน เช่น registry ที่มีทั้งแบบ A และ B — เหลือแบบเดียวที่ตรวจสอบได้
- ตัวเลข threshold ที่ไม่ได้ calibrate — ย้ายไปเป็นค่าเริ่มต้นที่ทำเครื่องหมาย `[I]` ไว้ ดู `docs/scope.md`
- การอ้างถึงสถาปัตยกรรมโมเดล (GCN, hyperbolic space, multi-scale attention) ในฐานะกลไกของ skill — ย้ายไปเป็น **ขอบเขต** ที่ชัดเจน ดู `docs/scope.md`

## Skill ที่ 3: cognitive-mesh

เอกสารสองฉบับที่มาทีหลังไม่ได้อธิบาย "วงจรคิด" แบบเดิม แต่อธิบาย **โครงสร้างของงานว่าเป็น mesh ของ node** จึงได้ skill ที่แยกออกมาเป็น `cognitive-mesh` — ดู ADR 0004

### ตัดสินใจรายไฟล์

| ไฟล์ | ที่มา | ตัดสิน | เหตุผล |
|---|---|---|---|
| `skills/cognitive-mesh/SKILL.md` | แบบที่ 2 | รวม | กรอบเจ็ดขั้น frame → decompose → prune → map → equilibrium → compose → verify ที่อ่านแล้วทำตามได้ |
| `nodes/prune.py` | แบบที่ 2 | เก็บ | ตัดสาขาที่ทำไม่ได้ พร้อมเหตุผลประจำสาขา — เกณฑ์ข้อ 2 ผ่าน เพราะเป็นโค้ดที่รันและทดสอบได้จริง |
| `nodes/mapping.py` | แบบที่ 2 | เก็บ | วัด coverage สามแกนและชี้ target ที่ไม่มี source รองรับ |
| `nodes/equilibrium.py` | แบบที่ 2 | เก็บ | แบ่งงบค้นหาตามความไม่แน่นอนและความยากที่จะย้อนกลับ พร้อม reserve |
| `nodes/compose.py` | แบบที่ 2 | เก็บ | เรียง node ตาม dependency และจับวงจร/dependency ขาด |
| `references/fundamentals.md` | ทั้งสอง | รวม | สัญญาของ node และ invariant ที่ห้ามละเมิด |
| `references/methodology.md` | แบบที่ 2 | เก็บ | รายละเอียดขั้นตอนที่ SKILL.md สรุปไว้ |
| `references/cognitive-maths.md` | แบบที่ 2 | เก็บ | นิยาม latent/intent/structure, coverage, support และ dynamic equilibrium |
| `references/epistemology-maths.md` | Invariance is | เก็บ | evidence tag, invariance, falsification, ledger — เชื่อมภาษาของฉบับ A |
| `references/provenance.md` | ทั้งสอง | เขียนใหม่ | ระบุให้ชัดว่าอะไร implemented อะไรเป็นแค่ศัพท์ และอะไรอยู่นอกขอบเขต |
| category theory, attractor point, hypergraph | Invariance is | เก็บเป็นศัพท์ | ไม่มีการคำนวณที่ตรวจสอบได้ — เกณฑ์ข้อ 2 ไม่ผ่าน จึงไม่ทำเป็นกลไก |
| hyperbolic space, multi-scale attention, GCN | Invariance is | ตัดทิ้งในฐานะกลไก | อยู่นอกขอบเขตของ skill ดู `docs/scope.md` |

### ทำไมถึงเป็น skill แยก

`cognitive-mesh` ตอบคำถามคนละข้อกับอีกสอง skill: อีกสองตัวคุม **วิธีคิดและการตรวจหลักฐาน** ส่วนตัวนี้คุม **โครงสร้างของงาน** — เมื่อรวมเข้าด้วยกัน entrypoint จะยาวเกินไปและบังคับให้โหลด reference ที่ไม่เกี่ยว (ADR 0003 ใช้หลักการเดียวกัน)

## โครงสร้างชั้นของแต่ละ skill

```
SKILL.md      คำสั่งที่เอเจนต์อ่าน (อังกฤษ)
skill.yaml    metadata และค่าเริ่มต้นของ repo (อังกฤษ)
nodes.yaml    โครงข่าย workflow (อังกฤษ) — CI ตรวจโครงสร้าง ไม่ได้รันเอง
tests.yaml    ฉากทดสอบเชิงพฤติกรรม (อังกฤษ)
references/   รายละเอียดเชิงลึก (ไทย)
scripts/      เครื่องมือที่ skill เรียกใช้เอง (ถ้ามี)
```

ทุกชั้นต้องทำงานได้ด้วย `SKILL.md` เพียงอย่างเดียว — ไฟล์อื่นเป็นส่วนเสริมที่ runtime บางตัวไม่อ่าน
