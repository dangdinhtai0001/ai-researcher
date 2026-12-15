# DRP project instructions

- Ngôn ngữ tài liệu và phản hồi: tiếng Việt; giữ thuật ngữ kỹ thuật tiếng Anh khi cần.
- Nguồn nghiệp vụ: `DRP-SPEC-001` (quy trình Deep Research) và `DRP-PROP-001` (kiến trúc Skill).
- Bộ skill nằm trong `drp-framework/`; OpenCode discover qua `opencode.json`.
- Ưu tiên script tất định trong `scripts/` hơn suy đoán của LLM. Không báo pass khi script chưa đo.
- Trước khi sửa script, chạy self-test:
  `python <script> --self-test`.
- Artifact của một run nằm trong `research/<run_id>/`; `claims.jsonl` chỉ Orchestrator ghi.
- Không tự ý sửa hai tài liệu nguồn DRP-SPEC/DRP-PROP; ghi nhận mâu thuẫn thay vì sao chép chúng vào Skill.
