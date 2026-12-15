---
run_id: <run_id>
version: 1
generated_at: <iso-8601>
---

<!-- Mẫu outline.md theo DRP-SPEC-001 Phụ lục C.1. Không chứa nội dung kiến thức. -->

## S01 — <Tiêu đề section>
- objective: <một câu, mở đầu bằng động từ đo được: Giải thích được / So sánh được / Tính được / Mô tả được>
- prerequisites: []
- maps_to: "<mục in_scope tương ứng>"
- structural_sources: [<url nguồn cấu trúc>]

## S02 — <Tiêu đề section>
- objective: <...>
- prerequisites: [S01]
- maps_to: "<mục in_scope>"
- structural_sources: [<url>]

<!--
Quy tắc:
- Số section nằm trong max_sections.
- Đồ thị prerequisites là DAG; thứ tự section là topo hợp lệ.
- Mỗi in_scope ánh xạ tới >= 1 section.
- Section ngoài in_scope nhưng là tiền đề bắt buộc: maps_to "prerequisite-extra" + lý do.
- structural_sources >= 1 URL cho mỗi section.
-->
