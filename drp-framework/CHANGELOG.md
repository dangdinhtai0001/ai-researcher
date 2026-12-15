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

### Changed

- Đếm từ dùng một quy ước tạm thời thống nhất ở các script đo độ dài/trích dẫn.
- SKILL.md của 18 Skill nêu script là nguồn quyết định pass/fail cho kiểm tra tất định.
- README: SH-06 mô tả đúng QG-13/QG-14 là opt-in, không phải gate bắt buộc.
- QG-13/QG-14 được phê duyệt: bỏ nhãn `proposed`; `--enable-proposed` đổi tên thành `--enable-extended` (alias cũ vẫn được nhận); khóa ví dụ `enabled_proposed_gates` đổi thành `enabled_extended_gates`.
- Đồng bộ với DRP-SPEC-001 v1.1.0: preset = Phụ lục B; mã ràng buộc C-01..C-08 đúng §3.5; QG-13/QG-14 mặc định bật (`--disable-extended` để tắt); QG-03 = 100%; SEC-08..SEC-10 được đưa vào `security-policy.yaml`; bỏ khai báo `missing_from_spec`.

### Fixed

- `run_gates.py`: QG-13/QG-14 ghi `skipped` khi chưa bật `--enable-extended`, khớp với Output Contract của SKILL.md; thêm self-test `extended_disabled_skipped`.
- `resolve_config.py`/`validate_plan.py`: bỏ phần trừ pool S1 khỏi C-03/C-06; C-07 theo bộ loại câu hỏi của depth/goal; C-08 là cảnh báo novice; ngưỡng độ dài tối thiểu theo depth thành cảnh báo `FW-01` (ngoài SPEC).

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
