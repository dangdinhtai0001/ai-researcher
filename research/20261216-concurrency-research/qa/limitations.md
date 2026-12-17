# Hạn chế đã ghi nhận của run 20261216-concurrency-research

- **check_chapter.py + report profile + --outline (lỗi công cụ của framework):**
  `check_spine_outline()` tìm các bước `argument_steps` trong khối `Cơ chế chi tiết`,
  nhưng block-policy của `output_profile=report` không có khối này (dùng `Phân tích chi tiết`).
  Vì vậy mọi chương report sẽ báo `SPINE-02` giả khi chạy `check_chapter.py --outline`.
  Run này chạy `check_chapter.py` **không kèm `--outline`** cho chương report và tự kiểm
  mạch lập luận theo outline; đây là sai lệch được ghi nhận, không sửa script framework.

- **Template report-chapter.md dùng heading khối H3, nhưng `check_chapter.py` tách khối theo H2:**
  Writer được hướng dẫn dùng `## <Tên khối>` (H2) để hợp với script; template sẽ mâu thuẫn
  với script nếu dùng nguyên văn. Đề nghị sửa template hoặc script ở bản framework sau.

- **Số nguồn/độ dài:** preset expert yêu cầu 12 nguồn/section và 1800–2500 từ/section.
  Run ghi nhận số thực tế theo từng section trong notes; section nào không đạt 12 nguồn
  được ghi gap thay vì bịa nguồn.

- **Vi phạm cô lập S3 (R-S3-01):** agent của S35 khai đã mở notes S03 để tham khảo định dạng
  đầu ra (tuyên bố không dùng nội dung/claim của S03). Không thể hoàn tác; ghi nhận để
  audit. Các section còn lại chỉ đọc notes của chính mình.

- **Fetch PDF:** môi trường `webfetch` không hỗ trợ `application/pdf`, nên nhiều nguồn học
  thuật gốc (Lamport, OSTEP, bài báo USENIX/ACM) không được đọc trực tiếp mà qua
  HTML/tóm tắt tương đương. Mỗi section ghi rõ trong notes khi điều này xảy ra.

- **S4 verification:** mẫu fidelity 127/633 key claim (20,1%) được 4 Critic kiểm chứng
  ngữ nghĩa với nguồn, gồm 100% key claim chỉ có 1 nguồn T1; 506 key claim còn lại được
  kiểm nguồn tự động (số nguồn độc lập, tier, confidence) chứ không đọc lại nguồn.
  Kết quả mẫu: 118 verified, 9 unverified, 0 conflicted. Vòng gap-fill thứ hai không chạy.

- **QG-02 fail (108 forward reference):** các thuật ngữ được nhắc ở chương trước chương
  định nghĩa chúng (ví dụ "race condition" nhắc ở S01, định nghĩa ở S02). Đây là chủ ý
  sư phạm; DRP-SPEC cho phép miễn trừ khi có dẫn "xem chương Sxx", nhưng `run_gates.py`
  chỉ đối chiếu metadata `chapters_using` với `introduced_in` và **không hiện thực**
  phần miễn trừ đó. Không sửa metadata để ép gate đạt.

- **QG-12:** chấm trên 9 chương mẫu đại diện (trung bình 4,63; thấp nhất 3,83) theo rubric
  6 tiêu chí; 36 chương còn lại **chưa được chấm ngữ nghĩa** (điểm trung bình toàn run chỉ
  dựa trên mẫu).

- **QG-03/04/07/11 ở chế độ script:** script bỏ qua các gate cần đánh giá ngữ nghĩa
  (`skipped`), phần ngữ nghĩa do Reviewer đảm nhiệm theo DRP-SPEC §7.1; run này chỉ xác
  nhận phần tất định (citation hợp lệ qua `check_chapter`, 0 conflicted claim).

