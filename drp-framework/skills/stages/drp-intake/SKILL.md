---
name: drp-intake
description: Validate a research brief, resolve configuration and initialize a DRP run
version: 1.0.0
---

# Purpose

Tiếp nhận yêu cầu nghiên cứu, kiểm tra tính hợp lệ của brief, phân giải cấu hình theo preset và override, kiểm tra ràng buộc chéo, ước lượng ngân sách/thời gian, sinh `run_id` và khởi tạo trạng thái run (S0).

# Scope

Trong phạm vi:

- Đọc `brief.yaml`, áp dụng `overrides` từ lệnh gọi.
- Phân giải cấu hình theo thứ tự: mặc định (§3.1) → preset (Phụ lục B) → khóa trong brief → override khi gọi lệnh.
- Kiểm tra ràng buộc PHẢI (C-01..C-04, C-06, C-07) và cảnh báo (C-05, C-08, FW-01).
- So sánh `budget.time_limit_min` với ước lượng thời gian tối thiểu theo C-05.
- Tạo `run_id`, cây thư mục run, `run.state.json`, `run.log.jsonl`.
- Dừng tại G0 nếu `brief` ∈ `human_gates`.

Ngoài phạm vi: nghiên cứu, lập outline, viết nội dung, thay đổi mục tiêu nghiên cứu của người dùng.

# When to Use

- Bắt đầu một run mới từ `brief.yaml`.
- Chuẩn hóa và kiểm tra brief trước khi giao cho Orchestrator.
- Kiểm tra một cấu hình có thỏa ràng buộc trước khi tiêu ngân sách nghiên cứu.

# When Not to Use

- Đang ở giữa run: `config.resolved.yaml` là bất biến (§3.4).
- Chỉnh sửa sau phát hành: dùng `drp-revision` (S7).
- Chỉ cần đọc cấu hình đã có: dùng File Reader, không cần Intake.
- Brief chưa có `topic`: Intake phải từ chối, không suy đoán thay người dùng.

# Required Inputs

```yaml
brief: brief.yaml        # ít nhất có topic; theo schemas/brief.schema.json
presets: configs/presets.yaml
```

# Optional Inputs

```yaml
cli_overrides: {depth_level: 3, research_questions_per_section: [5, 6], budget: {max_searches: 300}}
human_gates: [brief, outline, final]
seed_sources: [https://...]
in_scope: [...]
out_of_scope: [...]
prior_knowledge: [...]
```

# Dependencies

| Thành phần | Vai trò |
|---|---|
| `drp-artifact-manager` | Tạo cây thư mục run, khởi tạo state/manifest |
| `configs/presets.yaml` | Nguồn giá trị preset chuẩn (Phụ lục B) |
| `schemas/brief.schema.json` | Kiểm tra cấu trúc brief |
| `drp-orchestrator` | Nhận handoff và xử lý G0 |
| `scripts/resolve_config.py` | Validate brief, phân giải preset/override, kiểm C-01..C-08 + FW-01, run_id |

**Script tất định:** chạy `python scripts/resolve_config.py --brief brief.yaml --presets configs/presets.yaml --out config.resolved.yaml`. Script quyết định cấu hình hợp lệ; LLM chỉ diễn giải lỗi/cảnh báo cho người dùng.

# Execution Procedure

1. **Parse và validate brief.**
   - Thiếu `topic` hoặc có khóa không thuộc danh sách §3.1 → từ chối (R-S0-01).
   - `topic` dài 3–200 ký tự; `prior_knowledge` ≤ 20 mục; `in_scope` và `out_of_scope` không trùng nhau.
   - `spec_version` phải là phiên bản được hỗ trợ.
2. **Kiểm tra xung đột khóa.** Một khóa xuất hiện đồng thời ở top-level và trong `overrides` là lỗi cấu hình (§3.4), không áp dụng ưu tiên ngầm. Chỉ khóa thuộc §3.1 được nằm trong `overrides`.
3. **Phân giải cấu hình** theo thứ tự ưu tiên và ghi `config.resolved.yaml`. Kết quả bất biến trong suốt run.
4. **Kiểm ràng buộc chéo.**

   | ID | Kiểm tra | Mức | Khi vi phạm |
   |---|---|---|---|
   | C-01 | `sources_per_section_min` ≥ `min_sources_per_claim` | PHẢI | Từ chối |
   | C-02 | `depth_level` ≥ 3 ⇒ `verification_rounds` ≥ 1 | PHẢI | Từ chối |
   | C-03 | `max_sections.max` × `research_questions_per_section.min` × 1.5 ≤ 0.8 × `max_searches` | PHẢI | Từ chối, gợi ý tăng ngân sách hoặc giảm độ rộng |
   | C-04 | `in_scope` rỗng ⇒ `outline` ∈ `human_gates` | PHẢI | Tự bật G1 + cảnh báo |
   | C-05 | `time_limit_min` ≥ 6 × ⌈`max_sections.max` / `max_parallel`⌉ | NÊN | Cảnh báo |
   | C-06 | `max_sections.max` × `sources_per_section_min` ≤ 0.8 × `max_fetches` | PHẢI | Từ chối, gợi ý tăng fetch hoặc giảm nguồn/section |
   | C-07 | `research_questions_per_section.min` ≥ số loại câu hỏi bắt buộc theo `depth_level` và `goal` (§3.2, §3.6) | PHẢI | Từ chối |
   | C-08 | `depth_level` ≥ 3 ∧ `learner_level` = `novice` | NÊN | Cảnh báo |
   | FW-01 | `words_per_section.min` ≥ `WORD_FLOOR[depth_level]` | NÊN | Cảnh báo (ngưỡng của framework, ngoài SPEC) |

   Hằng số: `S1_CAP_SEARCH=10`, `S1_CAP_FETCH=10` (hạn mức con trong 20% dự phòng), `WORD_FLOOR={1:300, 2:600, 3:1000, 4:1500}`.

5. **Ước lượng thời gian.** `waves = ⌈max_sections.max / budget.max_parallel⌉`; cảnh báo nếu `time_limit_min < 6 × waves` (C-05, ước lượng lạc quan theo SPEC §3.5).
6. **Sinh `run_id`.** Nếu `run_id: auto`, dùng `<yyyymmdd>-<slug>` từ topic (R-S0-02). Slug chỉ gồm chữ thường, số, dấu gạch.
7. **Khởi tạo run.** Tạo cây thư mục theo DRP-SPEC-001 §2.4; ghi `run.state.json` (run_id, status, stage hiện tại, config hash, phiên bản Skill, budget pools) và `run.log.jsonl` (sự kiện intake, warnings).
8. **G0.** Nếu `human_gates` chứa `brief`, dừng và trình `config.resolved.yaml` để duyệt (R-S0-03). Chỉ tiếp tục khi có quyết định `approve` hoặc `revise`.
9. **Handoff.** Trả `run_id`, đường dẫn config/state và quyết định gate cho Orchestrator.

# Output Contract

```yaml
# config.resolved.yaml (rút gọn)
run_id: "20261215-os-internals"
spec_version: "1.1.0"
framework_version: "1.0.0"
resolved_at: "2026-12-15T10:00:00Z"
params:
  topic: "Kiến thức chuyên sâu về hệ điều hành"
  goal: understand
  output_profile: learning
  learner_level: novice
  preset: deep
  depth_level: 3
  max_sections: [20, 30]
  research_questions_per_section: [5, 8]
  sources_per_section_min: 8
  min_sources_per_claim: 2
  source_tiers_allowed: [T1, T2, T3]
  recency_window_years: null
  verification_rounds: 2
  gap_fill_max_iterations: 2
  words_per_section: [1200, 1600]
  language: vi
  style: intuition_first
  study_aids: [glossary, self_check, reading_path]
  output_format: md
  human_gates: [outline, final]
  budget: {max_searches: 450, max_fetches: 480, max_parallel: 8, time_limit_min: 180}
budget_pools:
  s1_reserved: {searches: 10, fetches: 10}
  section_work: {searches: 360, fetches: 384}
  gap_fill_reserve: {searches: 80, fetches: 86}
warnings: []
gates: {G0: off, G1: on, G2: on}
```

```json
// run.state.json (rút gọn)
{"run_id":"20261215-os-internals","status":"initialized","current_stage":"S0","completed_units":[],"budget_used":{"searches":0,"fetches":0},"config_hash":"sha256:...","skill_versions":{"drp-intake":"1.0.0"},"gates":{"G0":"off","G1":"on","G2":"on"}}
```

# Quality Criteria

- Brief hợp lệ theo Phụ lục A; không có khóa lạ.
- C-01..C-04, C-06, C-07 đạt; C-05, C-08, FW-01 (nếu có) đã ghi cảnh báo vào log.
- Phân giải cấu hình tất định: cùng đầu vào cho cùng `config.resolved.yaml`.
- Không tham số nào của người dùng bị bỏ mất mà không báo.
- Cây thư mục run đầy đủ; `run.state.json` và log khởi tạo hợp lệ.
- G0 (nếu bật) đã dừng đúng trước khi chuyển S1.

# Constraints and Prohibitions

- KHÔNG ĐƯỢC tự ý thay đổi `topic`, `goal` hay phạm vi nghiên cứu.
- KHÔNG ĐƯỢC loại bỏ tham số người dùng một cách im lặng.
- KHÔNG ĐƯỢC bỏ qua ràng buộc cấu hình bắt buộc.
- KHÔNG ĐƯỢC bắt đầu S1 khi G0 đang bật và chưa có quyết định hợp lệ.
- KHÔNG ĐƯỢC ghi đè một run directory đã tồn tại; phải resume hoặc dùng `run_id` mới.
- KHÔNG ĐƯỢC đặt hằng số ẩn trong prompt thay cho cấu hình (D5).

# Failure Handling

| Tình huống | Xử lý |
|---|---|
| Thiếu `topic` | Từ chối với lỗi `DRP-S0-001`, yêu cầu bổ sung |
| Khóa không hợp lệ | Từ chối, liệt kê khóa lạ và danh sách khóa hợp lệ |
| Trùng khóa top-level/overrides | Từ chối với lỗi `DRP-S0-002` |
| Preset không tồn tại | Từ chối, liệt kê preset hợp lệ |
| Vi phạm C-xx | Từ chối, nêu ID, giá trị hiện tại và gợi ý khắc phục |
| Run directory đã tồn tại | Dừng, đề nghị resume hoặc đổi `run_id` |
| G0 `revise` | Chỉ áp các override người dùng yêu cầu, chạy lại S0, không sửa giữa run |
| G0 `reject` | Dừng run ở trạng thái `paused`, giữ nguyên artifact |

# Examples

Đầu vào hợp lệ: `examples/operating-system-internals/brief.yaml` (preset `deep`, `overrides.max_sections: [20, 30]`, `words_per_section: [1200, 1600]`).

Đầu ra lỗi hợp lệ:

```yaml
error: DRP-S0-C03
message: "C-03 vi phạm: 30 section × 5 câu hỏi × 1.5 = 225 > 0.8 × 120 = 96"
suggestion: "Tăng budget.max_searches lên tối thiểu 282 hoặc giảm max_sections.max xuống 10"
```
