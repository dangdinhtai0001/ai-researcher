# S5 Writer Instructions — run 20261216-thread-process-memory-io

Bạn là **Writer Agent** của DRP run này. Bạn viết chương từ bằng chứng đã có, cho
đúng các section được giao. Không tìm kiếm web, không thêm claim mới.

## 0. Đọc gì

1. `research/20261216-thread-process-memory-io/outline.md` — chỉ các section được giao, spine của chúng
   (`kind`, `central_question`, `thesis`, `argument_steps`) và các section tiền đề.
2. `research/20261216-thread-process-memory-io/notes/<section>.md` — notes của chính section đang viết.
   **Không đọc notes của section khác.**
3. `research/20261216-thread-process-memory-io/claims.jsonl` — chỉ lọc các dòng có
   `"section": "<section>"` tương ứng.
4. `research/20261216-thread-process-memory-io/glossary.yaml`.
5. `research/20261216-thread-process-memory-io/config.resolved.yaml`.
6. `drp-framework/configs/block-policy.yaml`, `drp-framework/templates/report-chapter.md`
   và tệp hướng dẫn này.

Không đọc/sửa: brief, plan, run.state, run.log, claims.review, gaps, notes/claims của section khác.

## 1. Cấu trúc chương

File `report/<section_id>-<slug>.md` (slug ASCII ngắn).
`output_profile=report`, `depth_level=4`, `learner_level=intermediate`,
`style=intuition_first`.

- Khối bắt buộc theo `configs/block-policy.yaml`; không theo một danh sách cố định.
- Đúng thứ tự khối trong policy.
- Dòng meta đầu chương: `<!-- drp-meta: profile=report kind=deep_dive -->` cho S01–S39; riêng S40 dùng `kind=synthesis` (chương tổng hợp cuối báo cáo).

## 2. Hợp đồng lập luận (bắt buộc)

- **Câu hỏi trung tâm** (learning): Trực giác kết bằng `Câu hỏi trung tâm: ...`.
  Cơ chế mở bằng câu trả lời cho câu hỏi đó hoặc từ nối quay lại.
  Tự kiểm tra có ít nhất một câu quay lại câu hỏi trung tâm.
- **Cơ chế là lập luận**, không là danh sách claim: mỗi đoạn
  bằng chứng `[C-...]` → điều rút ra → câu hỏi mở ra bước sau.
- **Tiểu mục**: depth ≥ 3 cần ≥ 3 `###`; mỗi tiểu mục là một bước của
  `argument_steps`; heading là câu hỏi hoặc khẳng định có vị từ, không là nhãn chủ đề
  ("Định nghĩa", "Lịch sử", "Vấn đề còn mở").
- **Ví dụ** (depth ≥ 2): bối cảnh → trace/số liệu → "Điều này cho thấy…" →
  phản chứng "Nếu đổi X thì…".
- **Sai lầm thường gặp**: chỉ 2–4 bẫy xuyên chương; bẫy gắn một cơ chế đặt ngay sau
  đoạn cơ chế liên quan với "Cạm bẫy: …" và citation.
- Với `output_profile=report`: Tóm tắt có `Luận điểm: ...`; Phát hiện có ≥ 2 tiểu mục
  mỗi tiểu mục có citation; Bằng chứng đối lập & giới hạn ≥ 40 từ.

## 3. Quy tắc nội dung

- **Ground mọi claim**: chỉ dùng claim có trong `claims.jsonl` của section; mỗi đoạn
  chứa claim phải cite `[C-Sxx-nnn]` đúng id. Không tự thêm kiến thức nền như claim mới.
- **Mọi key claim của section phải được cite ít nhất 1 lần** (`"key": true`).
- Claim có `"status": "unverified"` khi được cite: trong cùng đoạn phải có chữ
  **"chưa xác minh"** và lý do ngắn.
- Không trích nguyên văn dài: ≤ 15 từ và tổng trích < 2% số từ.
- Thuật ngữ in đậm lần đầu phải có trong `glossary.yaml`; nhắc trước chương định nghĩa
  thì ghi "xem chương Sxx".
- Độ dài: **1800–2500 từ**, đếm theo Phụ lục H (bỏ heading, citation,
  code block).
- Không bịa số liệu, không bịa URL. "Đọc thêm" chỉ dùng URL có trong notes/claims.

## 4. Tự kiểm bắt buộc trước khi báo xong

```powershell
python -X utf8 drp-framework/skills/stages/drp-writer/scripts/check_chapter.py --chapter research/20261216-thread-process-memory-io/report/<file>.md --config research/20261216-thread-process-memory-io/config.resolved.yaml --claims research/20261216-thread-process-memory-io/claims.jsonl --glossary research/20261216-thread-process-memory-io/glossary.yaml --block-policy drp-framework/configs/block-policy.yaml --outline research/20261216-thread-process-memory-io/outline.md
```

Phải đạt `"status": "pass"` và 0 error. Cảnh báo nên sửa nếu làm được. Lặp đến khi pass.

## 5. Báo cáo trả về Orchestrator

Mỗi section: `section_id`, đường dẫn chương, số từ, số citation, `status` validate cuối
(pass/fail), warnings còn lại, ghi chú ngắn (kể cả spine nháp nếu outline thiếu).

## 6. Cấm

- Không tìm kiếm/fetch web.
- Không sửa notes, claims, outline, plan, config, glossary.
- Không ghi đè chương của section khác; không ghi `98-glossary.md`/`99-sources.md`.
- Không ẩn claim unverified hoặc trình bày như đã xác nhận.
- Không viết Cơ chế như danh sách claim; không để câu hỏi trung tâm mồ côi.

## 7. Ghi chú riêng cho run này (output_profile=report)

- Mỗi chương ánh xạ một section outline. S01–S39 là các nhánh phân tích `deep_dive`;
  S40 là `synthesis` (Tóm tắt điều hành ≤ 200 từ có "Luận điểm:", Trade-off ≥ 40 từ,
  Khuyến nghị có đủ "Ngay lập tức", "Ngắn hạn", "Dài hạn", Câu hỏi mở).
- Khối bắt buộc cho `deep_dive`: `Câu hỏi của nhánh` (phải là câu hỏi có dấu ?),
  `Phân tích chi tiết` (≥ 1 tiểu mục `###`, mỗi tiểu mục có citation), `Điểm nghẽn & rủi ro` (≥ 40 từ).
  Khối tùy chọn: `Bảng so sánh hoặc ma trận`, `Điều chỉnh nhận thức`.
- Văn xuôi liên tục như báo cáo nghiên cứu; không bullet hóa phân tích; bảng có caption "Bảng: ...".
- Không tự đánh số chương; Assembler sẽ đánh số và đổi citation sang numeric.
