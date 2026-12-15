---
description: Xem trạng thái DRP run hiện tại
---
Run: $ARGUMENTS (run_id; để trống thì chọn thư mục mới nhất trong `research/`).

1. Đọc `research/<run_id>/run.state.json`.
2. Chạy `python drp-framework/orchestrator/scripts/state_tool.py validate --run-dir research/<run_id>`.
3. Chạy `python drp-framework/orchestrator/scripts/state_tool.py next --run-dir research/<run_id>`.
4. Báo cáo ngắn: status, stage hiện tại, gate đang chờ, stage ready, lỗi. Không tự chuyển trạng thái.
