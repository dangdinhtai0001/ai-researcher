# S01 — <Tiêu đề chương>

<!-- drp-meta: profile=report kind=<scope|context|deep_dive|synthesis> -->
<!-- Mẫu chương cho output_profile=report (báo cáo Deep Research).

     HÌNH THỨC THEO CÁC BÁO CÁO MẪU:
     - Mở đầu bằng đoạn dẫn ngay dưới tiêu đề (không heading), nối từ chương trước.
     - Văn xuôi liên tục: mỗi tiểu mục 2-5 đoạn. Không bullet hóa nội dung phân tích;
       bullet chỉ dùng cho danh sách ngắn (khuyến nghị, checklist).
     - Bảng đặt cạnh lập luận, có caption "Bảng: ..." ngay trên bảng.
     - Citation [C-Sxx-nnn] đặt ngay sau mệnh đề có claim; Assembler đổi thành [n]
       và sinh "Tài liệu tham khảo" ở cuối tài liệu.
     - Không tự đánh số chương/mục: Assembler đánh số (## N., ### N.k., #### ...).
     - Không dùng Mục tiêu học, Trực giác, Tự kiểm tra, Sai lầm thường gặp, Đọc thêm.

     BÁO CÁO GỒM 6 PHẦN Ở CẤP TÀI LIỆU (assembler ghép):
       1. Tóm tắt điều hành      (kind=synthesis)
       2. Phạm vi & Phương pháp  (kind=scope)
       3. Bối cảnh & Tổng quan  (kind=context)
       4. Phân tích chuyên sâu  (kind=deep_dive, 2-4 nhánh)
       5. Tổng hợp & Khuyến nghị (kind=synthesis)
       6. Tài liệu tham khảo     (assembler sinh từ citation)
     Khối bắt buộc theo configs/block-policy.yaml, profile report. -->

## Khối cho kind=scope

### Khối: Mục tiêu & câu hỏi
Đoạn mở: báo cáo trả lời câu hỏi gì, cho ai, trong phạm vi nào (thời gian, thị trường, đối tượng, công nghệ).
Đoạn tiếp: câu hỏi chính và các câu hỏi con, ưu tiên câu hỏi con nào.

### Khối: Nguồn dữ liệu
Đoạn văn (không bullet): tài liệu web công khai, báo cáo ngành, tài liệu nội bộ/file đính kèm; tier, ngày truy cập, tiêu chí chọn nguồn.

### Khối: Cách tiếp cận & hạn chế
Đoạn văn: cách đối chiếu nguồn, độ trễ dữ liệu, điểm cần kiểm chứng thêm, và điều báo cáo KHÔNG trả lời được.

## Khối cho kind=context

### Khối: Hiện trạng
Đoạn văn: quy mô, động lực chính, các bên tham gia tiêu biểu. Số liệu có citation.

### Khối: Xu hướng & biến động
Đoạn văn: thay đổi mới nhất đang tác động đến chủ đề, mốc thời gian nếu có.

### Khối: Hệ quả cho câu hỏi chính
Đoạn văn: bối cảnh này thu hẹp hay mở rộng câu hỏi chính ở đâu.

## Khối cho kind=deep_dive

### Khối: Câu hỏi của nhánh
Một câu hỏi cụ thể mà nhánh này trả lời (không lặp lại câu hỏi chung).

### Khối: Phân tích chi tiết
#### <Khía cạnh 1 — tiêu đề mang nội dung, không phải nhãn chủ đề>
Đoạn 1: lập luận mở, nêu cơ chế và bằng chứng [C-...].
Đoạn 2: số liệu/trace, đối chiếu, phản biện nếu có.
Đoạn 3: điều rút ra và câu hỏi chuyển sang khía cạnh sau.

#### <Khía cạnh 2>
...

### Khối: Bảng so sánh hoặc ma trận
Bảng: So sánh các phương án theo cùng bộ tiêu chí.

| Tiêu chí | Phương án A | Phương án B | Phương án C |
|---|---|---|---|
| ... | ... | ... | ... |

Đoạn sau bảng: tiêu chí nào quyết định và vì sao.

### Khối: Điểm nghẽn & rủi ro
Đoạn văn: vấn đề thực tế dễ gặp khi triển khai; rủi ro nào là giả định chưa kiểm chứng.

### Khối: Điều chỉnh nhận thức
Đoạn văn: điều gì trong hiểu biết trước đây phải sửa sau nhánh này; câu hỏi nào vẫn mở.

## Khối cho kind=synthesis

### Khối: Tóm tắt điều hành
Ba đến năm ý trả lời thẳng câu hỏi chính, phát hiện nổi bật, kết luận sơ bộ.

Luận điểm: ...

### Khối: Trade-off
Đoạn văn: cái được và cái mất giữa các hướng tiếp cận, kèm điều kiện áp dụng.

### Khối: Khuyến nghị hành động
#### Ngay lập tức
#### Ngắn hạn
#### Dài hạn

### Khối: Câu hỏi mở / bước tiếp theo
Đoạn văn: việc cần test thực tế hoặc đào sâu thêm.
