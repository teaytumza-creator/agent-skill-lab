# ที่มาที่ไปของเอกสารชุดนี้

คลังนี้เริ่มจากเอกสารที่ผู้เขียนสกัดออกมาจากกระบวนการคิดของตัวเอง (reverse engineering ความคิด) เพื่อให้ที่มาของเอกสารโปร่งใส และเพื่อให้ผู้อ่านรู้ว่าอะไรคือสิ่งที่ **ทำงานได้จริง** อะไรคือ **ศัพท์เชิงแนวคิด** และอะไรคือ **ยังไม่ได้ทำ**

## แหล่งที่มา

| แหล่ง | เนื้อหา | สถานะในคลังนี้ |
|---|---|---|
| เอกสารออกแบบฉบับ A (Claude Sonnet 1.1) | วงจรคิดที่มีหลักฐาน, evidence tag, loop guard, การเลื่อนสถานะ pattern | นำมาเป็นแกนของ `epistemic-reasoning` |
| เอกสารออกแบบฉบับ B (GPT Luna Max 1.1) | การแยกชั้นข้อมูล, ขอบเขตความเชื่อถือ, สัญญา registry API | นำมาเป็นโครงสร้างชั้นและ policy |
| `แบบที่ 2` | แนวคิด node เป็นส่วนที่แยกทำงานได้ ประกอบเป็น mesh, mapping ที่มองเห็นได้ทั้ง latent/intent/structure, pruning ที่ตัดทิ้งเฉพาะสาขาที่เป็นไปไม่ได้และเก็บสาขาที่ยังเป็นไปได้, งบค้นหาแบบ dynamic equilibrium, การแปลง concept → implement → practice | นำมาเป็น `cognitive-mesh` |
| `Invariance is` | category theory, GCN/hyperbolic, attractor points, disentangled vectors, hypergraph, multi-scale attention, fractal geometry, axioms | เก็บเป็น **ศัพท์เชิงแนวคิด** ใน `references/fundamentals.md` และ `docs/scope.md` |

## สามระดับที่ต้องแยกให้ชัด

### 1. ทำงานได้จริง (implemented)

- `nodes/prune.py`, `nodes/mapping.py`, `nodes/equilibrium.py`, `nodes/compose.py` — สคริปต์จริง รันได้ ทดสอบได้ ผลลัพธ์เป็นตัวเลขที่ตรวจซ้ำได้
- `scripts/validate_skill.py`, `scripts/validate_repo.py`, `scripts/check_registry.py` — ตัวตรวจของ repo
- `registry/skills.yaml` + checksum — ลงทะเบียนและตรวจความถูกต้องของไฟล์

### 2. ศัพท์เชิงแนวคิด (vocabulary)

- mapping บนสามแกน latent / intent / structure
- coverage, support, mismatch
- dynamic equilibrium ของงบค้นหา
- pruning ที่รักษา "probability in possibility"
- category theory, attractor point, hyperedge, multi-scale attention

ศัพท์เหล่านี้ช่วยให้คุยและออกแบบได้ชัด **แต่ไม่ใช่กลไกที่ระบบทำงานเอง** การเขียนคำเหล่านี้ลงใน prompt ไม่ได้ทำให้เกิดกลไกดังกล่าว

### 3. อยู่นอกขอบเขต (out of scope)

- สถาปัตยกรรมภายในของโมเดล: GCN, hyperbolic space, multi-scale attention, gradient descent ที่ฝังใน prompt
- การเปลี่ยนน้ำหนักโมเดล, การสร้างความจำถาวร, การฝึก
- การรับรองว่าคำตอบถูก

เหตุผลที่แยกออกมา: ผู้เขียนเองระบุว่าเอกสารกรอบของแนวคิดนั้น "ยาวและยากเกินไป" และยังไม่เคยใช้งานจริง การเอาสิ่งที่ยังไม่ได้ทดสอบมาปนกับสิ่งที่ทำงานได้จริง จะทำให้คลังนี้โกหกับตัวเอง

## กติกาที่ใช้ตัดสิน

1. ถ้าตรวจสอบยาก → ต้องมีคนหรือ runtime ที่ตรวจได้ ถ้าไม่มี อย่าเรียกว่า "ทำงานได้"
2. ถ้าตัวเลขไม่ได้ calibrate → ทำเครื่องหมาย `[I]` และอย่าใช้เป็นค่าคงที่
3. ถ้ากลไกต้องมี runtime เฉพาะ → บอกว่าต้องมี runtime แบบนั้น และให้ทางเลือกที่ทำได้ตอนนี้
4. ทุกครั้งที่เพิ่มแนวคิดจากเอกสารใหม่ ให้ระบุว่าอยู่ระดับใด: implemented, vocabulary, หรือ out of scope
