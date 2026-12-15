# Changelog

Mọi thay đổi của DRP Modular Skill Framework được ghi tại đây. Định dạng theo Semantic Versioning.

## [Unreleased]

### Added

- Script tất định cho 18 Skill (`scripts/*.py`) kèm `tests/test-cases.yaml`.
- `skills/AUDIT-deterministic-first.md`: phân loại tất định vs phán đoán và kết quả kiểm thử.
- `drp-citation-validator --check-urls`: kiểm HTTP status thật cho QG-04.
- `drp-quality-gates --enable-extended`: QG-13/QG-14 dạng opt-in (gate mở rộng).
- `drp-reviewer/references/qg12-rubric.md` và `templates/qg12-scores.json`.
- `drp-web-research/references/logging-contract.md`.
- `orchestrator/scripts/state_tool.py`: init/transition/validate/next theo state machine.
- `configs/block-policy.yaml`: khối bắt buộc của chương theo `output_profile`, `kind`, `depth_level`, `goal`, `study_aids`.
- Spine lập luận trong outline: `kind`, `central_question`, `thesis`, `argument_steps` (validate bởi `validate_outline.py`).
- `templates/writer-instructions.md`, `templates/report-chapter.md`, `templates/report-document.md`.
- `output_profile: learning | report` trong brief/config (mặc định `learning`).
- `citation_style: claim_id | numeric`; assembler đổi citation sang `[n]` và sinh "Tài liệu tham khảo" từ `claims.jsonl`.
- Assembler report rendering: đánh số chương/khối (`## N.`, `### N.k.`, `####`), bỏ meta comment, hoist Tóm tắt điều hành, không render Lộ trình học/Glossary ở report profile.
- `check_chapter.py`: kiểm mạch lập luận `SPINE-01`, `BRIDGE-01`, `MECH-01`, `PITFALL-01`, `EXAMPLE-01`, `SPINE-02`, và kiểm block policy/report profile.

### Changed

- `drp-writer` không còn dùng danh sách 8 khối cố định: khuôn chương theo §6.2 được vận hành hóa bằng `configs/block-policy.yaml` (khôi phục các mục so sánh, điều kiện biên, lịch sử, đối chiếu, vấn đề mở).
- QG-09 trong `run_gates.py` và `check_chapter.py` kiểm khối theo block policy thay vì 8 heading cố định.
- QG-12 rubric mở rộng từ 4 lên 6 tiêu chí: thêm "mạch lập luận xuyên khối" và "kinh tế khối".
- Report profile theo khung báo cáo Deep Research 6 phần; mỗi chương đảm nhận một vai trò (`scope`, `context`, `deep_dive`, `synthesis`) thay vì lặp lại toàn bộ báo cáo.
- Đếm từ dùng một quy ước tạm thời thống nhất ở các script đo độ dài/trích dẫn.
- SKILL.md của 18 Skill nêu script là nguồn quyết định pass/fail cho kiểm tra tất định.
- README: SH-06 mô tả đúng QG-13/QG-14 là opt-in, không phải gate bắt buộc.
- QG-13/QG-14 được phê duyệt: bỏ nhãn `proposed`; `--enable-proposed` đổi tên thành `--enable-extended` (alias cũ vẫn được nhận); khóa ví dụ `enabled_proposed_gates` đổi thành `enabled_extended_gates`.
- Đồng bộ với DRP-SPEC-001 v1.1.0: preset = Phụ lục B; mã ràng buộc C-01..C-08 đúng §3.5; QG-13/QG-14 mặc định bật (`--disable-extended` để tắt); QG-03 = 100%; SEC-08..SEC-10 được đưa vào `security-policy.yaml`; bỏ khai báo `missing_from_spec`.

### Fixed

- `run_gates.py`: QG-13/QG-14 ghi `skipped` khi chưa bật `--enable-extended`, khớp với Output Contract của SKILL.md; thêm self-test `extended_disabled_skipped`.
- `resolve_config.py`/`validate_plan.py`: bỏ phần trừ pool S1 khỏi C-03/C-06; C-07 theo bộ loại câu hỏi của depth/goal; C-08 là cảnh báo novice; ngưỡng độ dài tối thiểu theo depth thành cảnh báo `FW-01` (ngoài SPEC).
- `check_chapter.py`: bỏ qua kiểm tra argument cho profile `report`; nhãn "chưa xác minh" kiểm theo từng đoạn thay vì toàn chương.

## [1.0.0] - 2026-12-15

### Added

- Orchestrator Skill `drp-orchestrator` kèm `pipeline.yaml` và `state-machine.yaml`.
- 10 Stage Skills: `drp-intake`, `drp-cartographer`, `drp-planner`, `drp-researcher`, `drp-critic`, `drp-writer`, `drp-assembler`, `drp-reviewer`, `drp-publisher`, `drp-revision`.
- 8 Shared Skills: `drp-source-manager`, `drp-evidence-manager`, `drp-citation-validator`, `drp-web-research`, `drp-document-parser`, `drp-quality-gates`, `drp-glossary-manager`, `drp-artifact-manager`.
- Bộ schema hợp đồng: `brief`, `config`, `task`, `claim`, `source`, `artifact`.
- Bộ cấu hình: `presets.yaml` (theo Phụ lục B), `quality-gates.yaml` (QG-01..QG-14), `source-tiers.yaml`, `security-policy.yaml`.
- Template artifact: `brief.yaml`, `outline.md`, `research-notes.md`, `report.md`.
- Ví dụ brief `operating-system-internals`.

### Notes

- QG-13 và QG-14 là định nghĩa đề xuất (DEC-01), đánh dấu `proposed: true`.
- Preset lấy theo Phụ lục B làm nguồn chuẩn (DEC-02).
- `claims.jsonl` chỉ do Orchestrator ghi (DEC-03).
