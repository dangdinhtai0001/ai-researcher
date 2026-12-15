# Audit: Deterministic-first cho `drp-framework/skills`

| Trường | Giá trị |
|---|---|
| Ngày | 2026-12-15 |
| Phạm vi | 18 Skill trong `skills/stages/` và `skills/shared/` |
| Tiêu chí | DRP-PROP-001 §5.2, §5.4, §10.1; DRP-SPEC-001 (R-Sx, C-xx, QG-xx, SEC-xx) |
| Kết quả | 18/18 Skill có script tất định + `tests/test-cases.yaml`; 18/18 self-test pass |

## 1. Nguyên tắc phân loại

- **Tất định → script:** cùng input cho cùng output, không cần hiểu ngữ nghĩa: schema, đếm, so ngưỡng, đồ thị, hash, merge, kế toán ngân sách, trạng thái, canonical URL, trích citation, kiểm heading.
- **Phán đoán → LLM:** chọn nguồn cấu trúc, đặt câu hỏi nghiên cứu, đánh giá nguồn, trích claim, giải thích mâu thuẫn, viết chương, chấm rubric.
- **Quy tắc:** script quyết định pass/fail của mọi tiêu chí đo được; LLM chỉ làm phần cần ngữ nghĩa và diễn giải kết quả script. Không script nào được đánh dấu `pass` khi chưa đo.

## 2. Kết quả theo Skill

| Skill | Tất định → script | Phần còn lại cho LLM | File kèm theo |
|---|---|---|---|
| `drp-intake` | Khóa hợp lệ, precedence, C-01..C-09, T_est, run_id slug | Diễn giải lỗi, quyết định G0 | `scripts/resolve_config.py`, tests |
| `drp-cartographer` | Trường bắt buộc, DAG, topo, số section, phủ in_scope | Chọn nguồn cấu trúc, tổng hợp outline, viết objective | `scripts/validate_outline.py`, tests |
| `drp-planner` | Số/loại câu hỏi, task id, ngân sách 80%, glossary seed | Sinh câu hỏi, chọn key question, chọn thuật ngữ | `scripts/validate_plan.py`, tests |
| `drp-researcher` | Claim schema, quota nguồn, domain, tier, trích dẫn, ngân sách | Tìm nguồn, đánh giá nguồn, trích claim | `scripts/validate_notes.py`, tests |
| `drp-critic` | Verdict, confidence tái lập, key coverage, gap schema | Đánh giá mâu thuẫn, quyết định tìm nguồn phản bác | `scripts/validate_reviews.py`, tests |
| `drp-writer` | Khuôn chương, độ dài, citation, nhãn, trích dẫn, glossary | Viết nội dung, ví dụ, giải thích | `scripts/check_chapter.py`, tests |
| `drp-assembler` | Đủ/trùng chương, thứ tự, front matter, glossary, nguồn, manifest | Xử lý cảnh báo, nội dung đặc biệt | `scripts/assemble_report.py`, tests |
| `drp-reviewer` | Gộp gate + rubric, ngưỡng QG-12, routing | Chấm QG-12 (4 tiêu chí) | `scripts/build_qa_report.py`, `references/qg12-rubric.md`, `templates/qg12-scores.json`, tests |
| `drp-publisher` | Gate, QG/limitation, định dạng, magic bytes, chương, manifest | Diễn giải hạn chế, soạn lưu ý | `scripts/validate_export.py`, tests |
| `drp-revision` | Closure ảnh hưởng, rerun set, semver, gate | Diễn giải yêu cầu mơ hồ, chọn nội dung sửa | `scripts/impact_analysis.py`, tests |
| `drp-source-manager` | Canonical URL, khử trùng, tier/T4, thời sự, thống kê | Xác định tier khi nguồn chưa rõ | `scripts/normalize_sources.py`, tests |
| `drp-evidence-manager` | Merge shard, confidence, trạng thái, merge report | Xử lý xung đột ngữ nghĩa | `scripts/merge_claims.py`, tests |
| `drp-citation-validator` | Citation, nguồn, nhãn, trích dẫn, `as_of`, HTTP status (`--check-urls`) | Đánh giá ngữ nghĩa citation (mẫu) | `scripts/validate_citations.py`, tests |
| `drp-web-research` | Ngân sách, retry/backoff, circuit breaker, finalize | Chọn truy vấn/chiến lược | `scripts/budget_ledger.py`, `references/logging-contract.md`, tests |
| `drp-document-parser` | Trích HTML/MD/JSON/XML, boilerplate, hash, giới hạn | Chất lượng nội dung, PDF/OCR | `scripts/extract_text.py`, tests |
| `drp-quality-gates` | Đo QG-01/02/05/06/08/09/10; QG-13/14 opt-in (`--enable-extended`); delegate phần còn lại | QG-12 rubric | `scripts/run_gates.py`, tests |
| `drp-glossary-manager` | Trùng term/alias, định nghĩa thiếu, forward ref, bold lạ | Chọn canonical term, viết định nghĩa từ claim | `scripts/check_glossary.py`, tests |
| `drp-artifact-manager` | Init tree, version/hash, write scope, checkpoint, resume, verify | Xử lý xung đột phức tạp | `scripts/artifact_tool.py`, tests |

## 3. Quy ước script

- Vị trí: `<skill>/scripts/<tool>.py`; test: `<skill>/tests/test-cases.yaml`.
- CLI: input path + `--out` + `--self-test`.
- Exit: `0` pass/allow, `1` fail/deny, `2` input error.
- Report JSON: `{tool, skill, status, checked, errors[], warnings[]}`; mỗi lỗi có `code`, `message`, `location`.
- Phụ thuộc: Python 3.10+, chỉ stdlib; `PyYAML` cho artifact YAML (ghi rõ trong docstring).
- Không gọi mạng, không sửa artifact gốc, không hardcode ngưỡng đã có trong config.
- Mọi SKILL.md đã nêu script là nguồn quyết định pass/fail cho kiểm tra tất định.

## 4. Những gì không thể thay bằng script

| Việc | Lý do | Kiểm soát hiện tại |
|---|---|---|
| Viết chương | Cần ngôn ngữ và sư phạm | `check_chapter.py` + QG-09/10/12 |
| Chọn nguồn cấu trúc | Cần hiểu ngữ nghĩa chủ đề | `validate_outline.py` + G1 |
| Trích claim | Cần đọc hiểu tài liệu | `validate_notes.py` + Critic |
| Giải quyết mâu thuẫn | Cần đánh giá ngữ nghĩa | `validate_reviews.py` + `conflicted` giữ cả hai nguồn |
| Chấm QG-12 | Rubric chất lượng | `references/qg12-rubric.md` + ngưỡng script |
| Kiểm HTTP/URL | Cần network adapter | QG-04 delegated, không bao giờ pass khống |
| Parse PDF/DOCX, export | Cần engine ngoài | Báo lỗi rõ, không giả lập |

## 5. Giới hạn đã biết

- QG-04: `validate_citations.py --check-urls` kiểm HTTP thật (urllib; timeout là lỗi, không pass); self-test dùng HTTP server localhost, chạy thật cần môi trường có mạng.
- QG-13/QG-14: gate mở rộng đã phê duyệt, opt-in (`run_gates.py --enable-extended`, alias `--enable-proposed`), gắn `partial: true`; khi chưa bật thì ghi `skipped` (không pass); phần ngữ nghĩa còn lại do Reviewer xác nhận (DEC-01).
- Rubric QG-12 là đề xuất vận hành vì Phụ lục D.6 không có trong bản đặc tả nhận được; khung điểm ở `templates/qg12-scores.json`.
- Đếm từ: quy ước tạm thời đã được hiện thực thống nhất ở `run_gates`, `check_chapter`, `validate_citations` và `assemble_report`; vẫn phải thay khi có H.1.
- Orchestrator runtime: đã có `orchestrator/scripts/state_tool.py` cho trạng thái, chuyển trạng thái và ready stage; phần lập lịch và dispatch agent vẫn cần runtime thật (ngoài phạm vi `skills/`).

## 6. Truy vết DRP-PROP-001 §10.1

| Tiêu chí kiểm thử Skill | Được đáp ứng bởi |
|---|---|
| Input validation | JSON Schema + `resolve_config.py`, các validator |
| Output schema | `schemas/*.json` + validator từng artifact |
| Scope compliance | `artifact_tool.py` write scope + SEC-03 |
| Artifact ownership | `artifact_tool.py`, write scope trong `pipeline.yaml` |
| Quality criteria | `run_gates.py` + validator từng Skill |
| Failure handling | exit code 0/1/2 + bảng Failure Handling trong SKILL.md |
| Reproducibility | `config_hash`, SHA-256 manifest, script tất định |

## 7. Chạy lại kiểm thử

```powershell
Get-ChildItem skills -Recurse -Filter *.py |
  Where-Object { $_.DirectoryName -like '*\scripts' } |
  ForEach-Object { python $_.FullName --self-test }
```

Kết quả kiểm tra ngày 2026-12-15: 18 script, 0 fail.
