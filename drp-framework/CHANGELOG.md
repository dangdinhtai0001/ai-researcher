# Changelog

Mọi thay đổi của DRP Modular Skill Framework được ghi tại đây. Định dạng theo Semantic Versioning.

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
