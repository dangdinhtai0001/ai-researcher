---
name: drp-quality-gates
description: Measure QG-01 through QG-14 deterministically and route failures by type
version: 1.0.0
---

# Purpose

Thực thi quality gate theo định nghĩa chuẩn: đo từng chỉ số, so ngưỡng, ghi kết quả có evidence, phân loại lỗi và đề xuất stage chịu trách nhiệm. Script chạy trước, chấm bằng LLM sau (R-S6-01).

# Scope

Trong phạm vi: đo các QG tất định được (QG-01/02/05/06/08/09/10 và subset QG-13/QG-14); bàn giao QG-03/04/07/11/12 cho thành phần phụ trách; QG-13/QG-14 phần ngữ nghĩa do Reviewer/Critic; trạng thái `pass|fail|error|skipped`; `qa/gates.json`; routing theo loại lỗi.

Ngoài phạm vi: sửa nội dung, phê duyệt phát hành, chấm cảm tính thay rubric, thay đổi claim.

# When to Use

- Tại G1: QG-01 (phủ outline).
- Tại S6: toàn bộ QG.
- Sau S7: chạy lại trên chương đổi + chương tham chiếu.
- Kiểm toán độc lập một run.

# When Not to Use

- Khi chưa có artifact cần đo.
- Khi cần sửa chương.
- Khi cần quyết định phát hành (G2).

# Required Inputs

```yaml
run_id: 20261215-os-internals
artifacts:
  outline: outline.md
  report: report/
  claims: claims.jsonl
  glossary: glossary.yaml
  sources: sources.jsonl
thresholds: configs/quality-gates.yaml
config: {depth_level: 3, words_per_section: [1200, 1600], learner_level: novice}
```

# Optional Inputs

```yaml
extended_gates: [QG-13, QG-14]   # mặc định bật; tắt bằng --disable-extended
previous_results: qa/gates.json
sample_seed: 42
```

# Dependencies

| Thành phần | Vai trò |
|---|---|
| `drp-citation-validator` | Số đo QG-03/04/10 |
| `drp-source-manager` | Số đo QG-06 |
| `drp-glossary-manager` | Số đo QG-02 |
| `drp-artifact-manager` | Ghi kết quả |
| `drp-reviewer` | Chấm QG-12 |
| `scripts/run_gates.py` | Đo QG-01/02/05/06/08/09/10/13/14 (subset tất định); đánh dấu delegated cho QG cần LLM/mạng |

**Script tất định:** chạy `python scripts/run_gates.py --run-dir research/<run_id> --out qa/gates.json`. Gate cần LLM hoặc mạng luôn là `skipped` + `delegated_to`, không bao giờ `pass`. Không hardcode ngưỡng ngoài `configs/quality-gates.yaml`.

# Execution Procedure

1. **Nạp định nghĩa gate** từ `quality-gates.yaml`: `{id, metric, threshold, method, scope, required}`.
2. **Chạy script cho các QG đo được** (QG-01/02/05/06/08/09/10/13/14), mỗi chương hoặc toàn tài liệu theo `scope`.
3. **QG-12:** bàn giao rubric 1–5 cho Reviewer; ghi kết quả Reviewer trả về.
4. **QG-13:** kiểm thành phần bắt buộc theo `depth_level` (§3.2), ghi `evidence` heading/vị trí; Reviewer xác nhận ngữ nghĩa.
5. **QG-14:** đo subset tất định (claim trong chương truy vết được về `claims.jsonl`, mẫu câu chứa khẳng định); Critic (full) hoặc Reviewer qua cache thực hiện đối chiếu fidelity >= 20% key claim với snapshot tại locator.
6. **Gán trạng thái:** `pass` khi đo được và đạt; `fail` khi đo được và không đạt; `error` khi không đo được; `skipped` khi không áp dụng/không bật.
7. **Không làm tròn lên.** Giá trị sát ngưỡng phải ghi chính xác.
8. **Routing** theo bảng loại lỗi (thiếu bằng chứng → S3/S4; nội dung → S5; citation → S5/validator; cấu trúc → S5A; độ sâu → S3/S5; fidelity → S4/S5; trình độ → S5).
9. **Xuất `qa/gates.json`** và fragment cho `qa/report.json`.

# Output Contract

```json
{
  "run_id": "20261215-os-internals",
  "measured_at": "2026-12-15T15:00:00Z",
  "gates": [
    {"id": "QG-03", "scope": "S04", "status": "fail", "threshold": ">=95% paragraph; 100% key", "measured": "91% paragraph", "evidence": "report/S04-x.md:88,120", "routed_to": ["S5", "drp-citation-validator"]},
    {"id": "QG-13", "scope": "S02", "status": "skipped", "reason": "extended gates disabled (--disable-extended)"}
  ],
  "summary": {"total": 12, "pass": 9, "fail": 2, "error": 1, "skipped": 2}
}
```

# Quality Criteria

- 100% gate áp dụng được đo hoặc ghi `error`/`skipped` có lý do.
- Không `pass` khi thiếu số đo.
- Tái lập được với cùng artifact, threshold và seed.
- Mỗi `fail` có evidence định vị được.
- Routing đúng loại lỗi, không route toàn bộ.
- Ngưỡng lấy từ config, không hardcode.

# Constraints and Prohibitions

- KHÔNG ĐƯỢC miễn trừ gate hoặc tự phê duyệt.
- KHÔNG ĐƯỢC hardcode ngưỡng trong script khi config đã có.
- KHÔNG ĐƯỢC bỏ qua gate script để chấm LLM.
- KHÔNG ĐƯỢC sửa artifact để gate đạt.
- KHÔNG ĐƯỢC đánh dấu `pass` khi tool lỗi.

# Failure Handling

| Tình huống | Xử lý |
|---|---|
| Không đo được | `error`, chặn phát hành, báo Orchestrator |
| Thiếu threshold | Lỗi cấu hình, dừng |
| Artifact thiếu | `error` cho gate liên quan, route về stage sản sinh |
| Số đo dao động (QG-12) | Ghi rubric + evidence, dùng trung vị nhiều lần nếu có |
| QG-13/14 tắt bằng `--disable-extended` | `skipped`, không chặn; mặc định không tắt |
| Sample LLM không tái lập | Ghi seed, chạy lại với cùng seed |

# Examples

QG-05 trên toàn tài liệu: 120 key claim, 6 claim gắn nhãn "chưa xác minh" = 5% → đạt sát ngưỡng; 1 claim confidence 0.62 không nhãn → fail, evidence `C-S11-004`, route S3/S4. QG-13 chưa bật → `skipped`.
