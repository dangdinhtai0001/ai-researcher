# QG-12 Rubric (đề xuất vận hành)

DRP-SPEC-001 §7 định nghĩa QG-12: điểm trung bình ≥ 4.0/5 trên rubric (thuật ngữ được giải thích, bước suy luận không nhảy, ví dụ vừa sức), không chương nào < 3, và tham chiếu Phụ lục D.6. Bản đặc tả nhận được không có D.6, nên rubric dưới đây là cách vận hành đề xuất, sẽ được thay khi D.6 có mặt.

## Thang điểm chung

| Điểm | Ý nghĩa |
|---|---|
| 5 | Xuất sắc — không cần sửa |
| 4 | Tốt — đạt, chỉ thiếu chi tiết nhỏ |
| 3 | Đạt tối thiểu — còn chỗ gây khó hiểu |
| 2 | Chưa đạt — người học phải suy đoán |
| 1 | Kém — sai hoặc không giải thích |

## Tiêu chí 1 — Thuật ngữ được giải thích trước khi dùng

- **5:** mọi thuật ngữ mới có định nghĩa hoặc mục glossary ngay lần đầu xuất hiện.
- **3:** phần lớn được giải thích; 1–2 thuật ngữ dùng trước nhưng có dẫn "xem chương Sxx".
- **1:** nhiều thuật ngữ chưa giải thích, người học mất mạch.

## Tiêu chí 2 — Bước suy luận không nhảy cóc

- **5:** mỗi bước nối được từ bước trước, có lý do hoặc bằng chứng.
- **3:** có 1–2 bước ngầm nhưng người học suy ra được.
- **1:** kết luận xuất hiện không có bước dẫn.

## Tiêu chí 3 — Ví dụ vừa sức với learner_level

- **5:** ví dụ đúng trình độ, có số liệu/trace khi depth ≥ 2, tăng dần độ khó.
- **3:** ví dụ đúng hướng nhưng một ví dụ quá phức tạp hoặc quá tầm thường.
- **1:** ví dụ lệch trình độ hoặc không minh họa cơ chế.

## Tiêu chí 4 — Trực giác và cơ chế khớp nhau

- **5:** ví von ở phần trực giác được cơ chế giải thích đầy đủ, không mâu thuẫn.
- **3:** trực giác hữu ích nhưng cơ chế dùng thuật ngữ/mô hình khác.
- **1:** trực giác và cơ chế mâu thuẫn.

## Tiêu chí 5 — Mạch lập luận xuyên khối

- **5:** câu hỏi trung tâm được đặt ra, trả lời trong Cơ chế và quay lại ở Tự kiểm tra; mỗi khối mở bằng câu nối với khối trước; tiểu mục Cơ chế là các bước lập luận, không là nhãn chủ đề.
- **3:** có câu hỏi trung tâm nhưng bị bỏ rơi ở 1–2 khối; hoặc cầu nối có nhưng hời hợt.
- **1:** các khối đứng rời; câu hỏi mở ra rồi không quay lại; Cơ chế là danh sách claim.

Với `output_profile=report`: thay "Cơ chế" bằng chuỗi luận điểm ở Tóm tắt điều hành → các nhánh Phân tích → Khuyến nghị. **5:** luận điểm được từng nhánh trả lời và khuyến nghị bám đúng phát hiện. **1:** luận điểm ở đầu không liên quan đến các nhánh hoặc khuyến nghị mâu thuẫn với phân tích.

## Tiêu chí 6 — Kinh tế khối và ví dụ là bằng chứng

- **5:** khối nào cũng có lý do; ví dụ có bối cảnh, trace, "Điều này cho thấy…" và phản chứng "Nếu đổi X thì…"; bẫy gắn cơ chế nằm gần cơ chế đó.
- **3:** đủ khối nhưng 1 khối thừa; ví dụ có phân tích một phần; bẫy còn bị dồn cuối chương.
- **1:** khối trang trí hoặc lặp; ví dụ chỉ minh họa không kết luận; bẫy tách hoàn toàn khỏi cơ chế.

Với `output_profile=report`: **5:** mỗi chương làm đúng một vai trò (scope/context/deep_dive/synthesis), không lặp lại toàn bộ báo cáo; deep dive có bảng so sánh cùng bộ tiêu chí và mục điểm nghẽn; synthesis có khuyến nghị theo mức ưu tiên; văn xuôi liên tục như báo cáo nghiên cứu. **1:** chương nào cũng có cùng bộ khối máy móc, bullet hóa thay vì lập luận, hoặc synthesis không có khuyến nghị.

## Quy tắc chấm

- Chấm từng chương, từng tiêu chí; ghi `evidence` (heading/đoạn) cho mọi điểm < 4.
- Điểm chương = trung bình 6 tiêu chí; QG-12 = trung bình các chương.
- Đạt khi trung bình ≥ 4.0 **và** không chương nào < 3.
- Không làm tròn lên, không chấm lại để ép đạt.
- `scripts/build_qa_report.py` tổng hợp và kiểm ngưỡng; Reviewer chỉ cung cấp điểm + notes.
- Khi nhiều lần chấm dao động, ghi cả hai và dùng trung vị; không chọn điểm cao hơn.
