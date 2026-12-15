## S01 — Chương trình, tiến trình và luồng: các mô hình thực thi
- objective: Phân tích được khác biệt giữa chương trình, tiến trình và luồng theo đơn vị tài nguyên và đơn vị lập lịch.
- prerequisites: []
- maps_to: "Tiến trình và luồng"
- structural_sources: [https://pages.cs.wisc.edu/~remzi/OSTEP/, https://cs162.org/]
- kind: mechanism
- central_question: Tài nguyên nào thuộc về ai, và ai là đơn vị mà bộ lập lịch thực sự nhìn thấy?
- thesis: Vì kernel chỉ lập lịch task, mọi luồng phải là task; ranh giới tiến trình-luồng là mức chia sẻ tài nguyên chứ không phải hai loại thực thể.
- argument_steps: Ai là đơn vị mà bộ lập lịch nhìn thấy? -> Nếu mỗi luồng là task, kernel biểu diễn tiến trình nhiều luồng bằng gì? -> Tài nguyên nào thuộc về ai và mức chia sẻ do đâu quyết định? -> Ai nhìn thấy luồng: thư viện hay kernel? -> Nhiều tiến trình hay nhiều luồng: đánh đổi nào thắng?

## S04 — Luồng và các mô hình ánh xạ luồng–nhân
- objective: So sánh được các mô hình 1:1, N:1 và M:N theo khả năng song song và chi phí.
- prerequisites: [S01]
- maps_to: "Tiến trình và luồng"
- structural_sources: [https://pages.cs.wisc.edu/~remzi/OSTEP/, https://cs162.org/]
- kind: concept
- central_question: Mô hình ánh xạ nào cho song song thật với chi phí thấp?
- argument_steps: Chi phí của 1:1 nằm ở đâu? -> N:1 mất gì? -> M:N cần gì từ kernel?

## S06 — Tạo, hủy và chờ luồng
- objective: Áp dụng được join, detach và thứ tự hủy đúng để tránh tài nguyên treo.
- prerequisites: [S04]
- maps_to: "Tiến trình và luồng"
- structural_sources: [https://pages.cs.wisc.edu/~remzi/OSTEP/, https://cs162.org/]
- kind: mechanism
- central_question: Ai chịu trách nhiệm dọn tài nguyên của một luồng, và hủy luồng có an toàn không?
- thesis: join, detach và cancel trả lời ba câu hỏi khác nhau; hủy chỉ an toàn khi cleanup handler nhả khóa.
- argument_steps: Ba thao tác trả lời ba câu hỏi gì? -> Yêu cầu hủy được xử lý khi nào? -> Khóa đang giữ đi đâu khi luồng bị hủy? -> Detached hay joinable: đánh đổi gì? -> pthread và C++ khác nhau ở đâu?
