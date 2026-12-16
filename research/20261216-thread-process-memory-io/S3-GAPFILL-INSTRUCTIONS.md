# S3 Gap-fill Instructions — run 20261216-thread-process-memory-io

Bạn là DRP Researcher làm nhiệm vụ **gap-fill** cho đúng MỘT section. Mục tiêu: bổ sung nguồn
độc lập cho các key claim yếu để nâng confidence, không viết lại claim.

## Đọc gì

- `/tmp/opencode/gapfill/<section>.json`: danh sách claim mục tiêu, gồm `claim_id`, `text`,
  `confidence`, `independent_sources`, `sources` hiện có (url+tier) và `evidence_urls`
  do Critic đã kiểm chứng trước đó.
- `research/20261216-thread-process-memory-io/notes/<section>.claims.jsonl` và
  `notes/<section>.md` của chính section.
- Không đọc notes/claims của section khác.

## Việc phải làm

Với từng claim mục tiêu:

1. Fetch các `evidence_urls` (và tìm thêm chỉ khi cần). Xác nhận nguồn thực sự hỗ trợ nội dung
   claim. Ưu tiên T1 (man page man7.org, docs kernel.org, OSTEP, paper, RFC) và T2 (giáo trình,
   bài giảng đại học, tài liệu chính thức). T3 chỉ khi có tác giả rõ ràng.
2. Nguồn bổ sung phải **độc lập**: khác root domain với mọi nguồn hiện có của claim.
3. Nếu nguồn hỗ trợ claim và độc lập: thêm một object nguồn vào mảng `sources` của đúng dòng
   claim đó trong `<section>.claims.jsonl`:
   `{"url": "...", "tier": "T1|T2|T3", "accessed": "2026-12-16", "quote_words": 0}`
   - Giữ nguyên `claim_id`, `text`, `key`, thứ tự claim; không xóa nguồn cũ; không sửa claim khác.
   - Có thể cập nhật mục tương ứng trong `<section>.md` (số nguồn) nhưng không bắt buộc.
4. Nếu nguồn không hỗ trợ hoặc không độc lập: KHÔNG thêm, ghi chú lý do. Không bịa URL/tier.
5. Chỉ dùng URL đã fetch thật trong phiên này hoặc đã được Critic kiểm chứng.

## Ngân sách

Tối đa 6 searches + 6 fetches cho mỗi claim và 20 searches + 20 fetches cho cả section.

## Output

- Chỉ sửa 2 file: `notes/<section>.claims.jsonl`, `notes/<section>.md`.
- Cập nhật frontmatter notes: `searches_used`, `fetches_used` (cộng dồn), `sources_collected`,
  `open_gaps` (giảm nếu đã xử lý).
- Cuối cùng chạy validate (từ /home/dangdinhtai/workspace/draft/ai-researcher):

```
python3 drp-framework/skills/stages/drp-researcher/scripts/validate_notes.py \
  --notes research/20261216-thread-process-memory-io/notes/<section>.md \
  --claims research/20261216-thread-process-memory-io/notes/<section>.claims.jsonl \
  --section <section> \
  --config research/20261216-thread-process-memory-io/config.resolved.yaml \
  --budget-searches 20 --budget-fetches 20
```

Phải đạt `"status": "pass"`, 0 error. Trả lời cuối ≤ 8 dòng: section, số claim được bổ nguồn,
danh sách claim còn yếu, search/fetch đã dùng, validate pass/fail.
