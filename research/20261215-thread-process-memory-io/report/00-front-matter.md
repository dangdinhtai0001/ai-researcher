# Thread, process, RAM/disk, CPU scheduling, context switch, virtual memory, I/O blocking vs non-blocking, quản lý bộ nhớ và vòng đời tài nguyên (rò rỉ, nghẽn khi tải tăng)

- **Run:** `20261215-thread-process-memory-io`
- **Phiên bản:** 1.0.0
- **Ngày:** 2026-12-15
- **Mục tiêu:** understand
- **Người học:** intermediate
- **Trong phạm vi:** (Cartographer đề xuất)
- **Ngoài phạm vi:** —

## Cách đọc tài liệu
Đọc theo thứ tự ở bảng lộ trình học. Mỗi chương gồm mục tiêu, tiền đề, trực giác, cơ chế, ví dụ, sai lầm thường gặp, tự kiểm tra và đọc thêm. Citation dạng `[C-Sxx-nnn]` trỏ tới claim trong hệ thống bằng chứng của run.

## Báo cáo hạn chế
# Báo cáo hạn chế — run `20261215-thread-process-memory-io`

Bản tài liệu 40 chương này đã qua S0–S6 nhưng còn các hạn chế dưới đây. Người đọc cần biết
trước khi dùng cho mục đích học tập hoặc ra quyết định.

## 1. QG-05 — Key claim chưa xác minh vượt ngưỡng (fail)

Ngưỡng: ≤ 5% key claim gắn nhãn. Thực đo: **10/142 = 7,0%** key claim có nhãn
**"chưa xác minh"** vì các nguồn hiện có chỉ đạt tier T3 (confidence 0.5–0.7, chưa đạt 0.8):

| Claim | Section | Confidence |
|---|---|---|
| C-S20-004 | S20 | 0.5 |
| C-S29-002 | S29 | 0.6 |
| C-S29-009 | S29 | 0.6 |
| C-S29-012 | S29 | 0.6 |
| C-S36-001 | S36 | 0.7 |
| C-S36-002 | S36 | 0.7 |
| C-S36-003 | S36 | 0.6 |
| C-S40-001 | S40 | 0.7 |
| C-S40-002 | S40 | 0.6 |
| C-S40-006 | S40 | 0.6 |

Các claim này được trình bày kèm nhãn "chưa xác minh" và lý do trong chương tương ứng.
Một vòng gap-fill (còn 2 vòng verification ngân sách) có thể nâng các nguồn T3 thành T1/T2
khi chạy tiếp.

## 2. Gap mở từ nghiên cứu

- `G-S40-001` (insufficient_sources): "phương pháp gated" chưa tìm được nguồn đáng tin
  trong ngân sách của section S40.
- 10 gap `low_confidence` tương ứng bảng trên (xem `gaps.yaml`).

Gap-fill đã được **hoãn** (ghi log `gap_fill_deferred`), không chạy vòng lặp S3–S4 bổ sung.

## 3. Quality gate chưa đo đầy đủ (delegated/partial)

- **QG-03** (phủ citation ngữ nghĩa): phần cấu trúc đạt qua `check_chapter.py` (100% key claim
  được trích, mọi citation tồn tại); phần mẫu ngữ nghĩa LLM chưa thực hiện.
- **QG-04** (liên kết URL): chưa kiểm HTTP thực tế cho 332 URL nguồn (cần network adapter).
- **QG-11** (chất lượng tự kiểm): mới kiểm hiện diện theo QG-09, chưa chấm chất lượng câu hỏi.
- **QG-14** (fidelity nguồn–claim): script mới kiểm subset truy vết; mẫu ≥ 20% key claim
  đối chiếu snapshot tại locator chưa thực hiện đầy đủ.

## 4. Chấm QG-12

Trung bình **4,49/5**, thấp nhất **4,0** (không chương nào < 3) → đạt ngưỡng, nhưng là đánh giá
một lần của Reviewer agent, chưa có nhiều lần chấm độc lập. Các điểm yếu nhất quán là thuật ngữ
chuyên ngành dùng tại chỗ chưa gloss (S09, S10, S11, S32, S36).

## 5. Khác

- 3 chương S17, S28, S30 đã được sửa vòng 1 vì QG-13; các chương khác giữ nguyên.
- Tài liệu không thay thế tư vấn chuyên môn cho quyết định vận hành production.
