---
description: Chạy kiểm tra tất định trên một DRP run
---
Run: $ARGUMENTS (run_id; để trống thì chọn thư mục mới nhất trong `research/`).

1. Chạy `python drp-framework/skills/shared/drp-quality-gates/scripts/run_gates.py --run-dir research/<run_id> --out qa/gates.json`.
2. Chạy `python drp-framework/skills/shared/drp-citation-validator/scripts/validate_citations.py --run-dir research/<run_id> --out qa/citation-report.json`.
3. Tóm tắt gate fail/error và routing. Không sửa nội dung; đề xuất stage cần chạy lại.
