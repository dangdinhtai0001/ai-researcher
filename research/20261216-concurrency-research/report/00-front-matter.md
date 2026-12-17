# Race condition, deadlock (4 điều kiện), lock ordering, atomic vs mutex, memory model/reordering, thread pool, event loop, backpressure và vì sao code async vẫn có race

- **Run:** `20261216-concurrency-research`
- **Phiên bản:** 1.0.0
- **Ngày:** 2026-12-17
- **Mục tiêu:** understand
- **Trong phạm vi:** race condition, deadlock (4 điều kiện Coffman), lock ordering, atomic vs mutex, memory model và reordering, thread pool, event loop, backpressure, vì sao code async vẫn có race
- **Ngoài phạm vi:** —

## Tóm tắt điều hành
- Điểm hội tụ: race, deadlock, async race và backpressure là các kiểu thất bại của cùng một mô hình gồm trạng thái chia sẻ, bất biến, thứ tự quan sát được và tài nguyên hữu hạn [C-S45-026].
- Race condition rộng hơn data race: cái sau có định nghĩa hình thức bằng happens-before, cái trước là phụ thuộc của tính đúng vào thời điểm [C-S45-001] [C-S45-002]; và chương trình không có data race vẫn có thể sai [C-S45-016].
- Deadlock được đọc như một chu trình trong thứ tự chờ; áp thứ tự khóa toàn cục là biện pháp tĩnh rẻ nhất để phá chu trình [C-S45-007], còn try-lock đổi deadlock lấy nguy cơ livelock [C-S45-015].
- Code async không miễn nhiễm: await là điểm xen kẽ và primitive asyncio không thread-safe [C-S45-027]; tài nguyên hữu hạn buộc phải có backpressure và hàng đợi có giới hạn [C-S45-028] [C-S45-014].

Luận điểm: Nắm bốn khái niệm trạng thái chia sẻ, bất biến, thứ tự và tài nguyên hữu hạn thì mọi mô hình đồng thời đều đọc được, vì mỗi lỗi là một cách để một trong bốn khái niệm đó bị vi phạm [C-S45-026].

## Mục lục

1. Đồng thời là gì: khi thứ tự thực thi trở thành biến số
2. Race condition: định nghĩa, critical section và điều kiện cần
3. Data race khác race condition ở đâu
4. Atomicity: từ chỉ thị phần cứng đến giao dịch logic
5. Mutex: loại trừ tương hỗ và vòng đời khóa
6. Atomic vs mutex: chi phí, bảo đảm và lựa chọn
7. Memory model: sequential consistency và happens-before
8. Reordering: trình biên dịch và CPU được phép đổi thứ tự gì
9. Memory ordering trong thực hành: relaxed, acquire, release, seq_cst
10. Visibility và cache coherence: vì sao dữ liệu "cũ" vẫn đọc được
11. Deadlock: định nghĩa bằng chu trình chờ
12. Bốn điều kiện Coffman
13. Phá deadlock: prevention, avoidance, detection, recovery
14. Lock ordering: thứ tự toàn cục phá chu trình chờ
15. Lock ordering trong thực tế: khóa lồng, try-lock và timeout
16. Deadlock không do mutex: thread pool, message passing, database
17. Thread pool: kiến trúc và vòng đời
18. Kích thước thread pool: CPU-bound, I/O-bound và Little's law
19. Work stealing và fork-join
20. Hàng đợi task: bounded, unbounded, blocking và non-blocking
21. Backpressure: định nghĩa và Little's law
22. Cơ chế backpressure: bounded queue, credit, rate limit, load shedding
23. Cạn thread pool và deadlock tài nguyên ẩn
24. Backpressure thất bại: hàng đợi vô hạn, OOM và độ trễ bùng nổ
25. Event loop: kiến trúc reactor và vòng lặp sự kiện
26. Event loop của Node.js: phase, microtask, macrotask
27. Từ callback đến async/await: continuation như state machine
28. Vì sao async vẫn có race: await là điểm interleaving
29. Các race async điển hình: check-then-act, lost update, TOCTOU
30. Critical section quanh await: async mutex và hàng đợi
31. Event loop bị chặn: CPU-bound và I/O đồng bộ
32. Backpressure trong event loop
33. Cancellation, timeout và race khi hủy
34. Khi event loop có nhiều thread: async đa luồng
35. Chẩn đoán race condition: công cụ và chiến lược
36. Chẩn đoán deadlock: lockdep, thread dump, timeout
37. Case study: race trong bộ đếm của web server
38. Case study: deadlock chuyển tiền giữa hai tài khoản
39. Case study: cạn thread pool trong production
40. Case study: backpressure trong pipeline streaming
41. So sánh mô hình đồng thời: Java, Go, Rust, JavaScript/Python
42. Checklist thiết kế đồng thời an toàn
43. Hiệu năng: contention, false sharing và độ hạt của khóa
44. Vấn đề mở: cancellation, structured concurrency và memory model cho async
45. Tổng hợp: mô hình tư duy đồng thời và lộ trình học tiếp

## Báo cáo hạn chế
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
