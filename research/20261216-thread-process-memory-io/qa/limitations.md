# Báo cáo hạn chế — run 20261216-thread-process-memory-io

- **QG-04 (một phần):** kiểm HTTP status của toàn bộ URL nguồn chạy ở chế độ nền; kết quả chi tiết nằm trong `qa/citation-report-urls.json`. Phần index (100% citation có trong `99-sources.md`) đã đạt.
- **QG-11:** không áp dụng cho `output_profile=report` vì báo cáo không có khối "Tự kiểm tra"; sự hiện diện khối đã được QG-09 kiểm.
- **6 key claim vẫn `unverified` sau gap-fill:** C-S18-018, C-S18-023, C-S24-001, C-S24-002, C-S24-004, C-S24-046 (1,7% key claim, dưới ngưỡng 5% của QG-05). Chúng được trình bày kèm nhãn "chưa xác minh" và lý do trong chương tương ứng. Gap còn mở trong `gaps.yaml`.
- **138 non-key claim `unverified`:** không đủ nguồn độc lập để nâng confidence; nếu được trích trong chương thì đã gắn nhãn.
- **7 mâu thuẫn biểu kiến đã `resolved`** (khác phạm vi/phiên bản), **0 mâu thuẫn mở**.
- **Ngân sách:** S14 dùng 22 fetch (19 của task gốc + 3 gap-fill) nằm trong pool dự phòng gap-fill, không vượt tổng ngân sách run.
- **S3 gap-fill:** 20 key claim yếu được rà lại; 14 claim được nâng confidence ≥ 0,8, 6 claim còn lại vẫn yếu.

- **Bản vá công cụ tại S6A:** `validate_export.py` (drp-publisher) không nhận heading chương đã đánh số `## N. Title` của report profile; đã vá tối thiểu để ánh xạ số thứ tự về outline (không sửa nội dung tài liệu). Warnings còn lại: W-GLOSSARY/W-SOURCES (report profile dùng `Tài liệu tham khảo` thay Glossary/Nguồn).
