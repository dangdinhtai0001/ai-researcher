# S10 — Chuyển ngữ cảnh: cơ chế và chi phí

## Mục tiêu học
- Mô tả được chuỗi bước lưu và khôi phục trạng thái của một lần chuyển ngữ cảnh.
- Phân biệt được chuyển ngữ cảnh giữa hai luồng cùng tiến trình và giữa hai tiến trình khác nhau theo góc nhìn address space và TLB.
- Đánh giá được chi phí trực tiếp lẫn gián tiếp và chọn phép đo phù hợp.

## Tiền đề
- S05 — Dữ liệu kernel theo tiến trình và luồng: Mô tả được vai trò của PCB, TCB và bảng ánh xạ tài nguyên dùng chung.
- S08 — Các chính sách lập lịch cổ điển: So sánh được FIFO, SJF, round robin và MLFQ theo trade-off giữa đáp ứng và công bằng.

## Trực giác
Hãy hình dung mỗi tác vụ là một cuốn sách đang đọc dở. **Context switch** là động tác đánh dấu trang của cuốn hiện tại, đặt nó xuống, nhấc cuốn khác lên và mở đúng trang đã đánh dấu. Nếu hai cuốn nằm chung một kệ, mọi thứ rất nhanh: chỉ đổi cuốn sách. Nhưng nếu cuốn mới đến từ kệ khác, người đọc phải đổi cả hệ thống phân loại (address space), và mọi ghi chú đã chuẩn bị cho cuốn cũ có thể không còn dùng được (TLB, cache). Chi phí của một lần chuyển vì thế không nằm ở động tác đánh dấu trang, mà ở việc môi trường xung quanh có còn khớp hay không. Đây là lý do cùng một lệnh switch có thể rẻ với luồng cùng tiến trình nhưng đắt với tiến trình khác.

## Cơ chế chi tiết

### Chuỗi bước của một lần chuyển
Context switch là chuyển từ task đang chạy sang task khác, gồm: lưu user registers vào kernel stack của task cũ, lưu kernel stack pointer vào task_struct, (nếu cần) đổi address space qua CR3, nạp kernel stack pointer của task mới, khôi phục registers rồi iret về user mode; switch_to() do kiến trúc cung cấp và mặc định được gọi khi runqueue đang khóa [C-S10-001]. Chuỗi này cho thấy hai phần khác bản chất: phần bắt buộc với mọi lần chuyển (lưu và khôi phục ngữ cảnh thanh ghi, stack) và phần chỉ xảy ra khi đổi address space (CR3). Chính phần thứ hai tạo ra khác biệt lớn về chi phí.

Một điểm dễ bỏ sót: switch_to() mặc định được gọi khi runqueue đang khóa. Điều đó có nghĩa là trong suốt quá trình chuyển, các CPU khác muốn thao tác trên runqueue phải chờ, nên một lần chuyển quá dài không chỉ tốn thời gian của hai task liên quan mà còn chặn cả scheduler trên CPU đó. Đây là lý do các đoạn mã switch được tối ưu rất kỹ và tại sao chi phí chuyển ngữ cảnh là một phần của chi phí lập lịch chứ không chỉ là chi phí của riêng task.

### Đổi kernel stack trên x86_64
x86_64 có kernel stack riêng cho mỗi thread (THREAD_SIZE = 4 trang); switch_to() lưu RSP của task cũ vào thread_struct rồi nạp RSP của task mới, sau khi đổi stack thì các lệnh return/iret đọc khung trên stack mới; ngoài ra còn các stack chuyên dụng per-CPU (interrupt stack, IST cho NMI/double fault/MCE) [C-S10-002]. Điểm tinh tế là sau khi đổi RSP, mọi lệnh tiếp theo đọc dữ liệu từ stack mới, nên đoạn mã switch_to phải được viết rất cẩn thận: nó không được đọc biến cục bộ trên stack cũ sau thời điểm đổi.

### Cùng tiến trình hay khác tiến trình
Hai luồng cùng process chia sẻ address space (cùng mm) nên context switch giữa chúng không cần đổi CR3/page tables, chỉ đổi kernel stack và registers; hai process khác nhau phải đổi page tables (CR3), và khi PTI bật phải chuyển giữa bản user/kernel page table, tốn thêm CR3 write; PCID giúp giảm flush TLB khi đổi CR3 [C-S10-007]. Ba mức chi phí vì thế là: luồng cùng process (rẻ nhất), process khác nhưng PCID bật (đắt vừa), process khác khi không có PCID hoặc PTI bật (đắt nhất). Đây là nền tảng để hiểu vì sao các server ưu tiên thread pool thay vì tạo process cho mỗi kết nối.

Cần nhấn mạnh rằng khác biệt giữa ba mức này không chỉ là vài chục cycle: đổi CR3 còn kéo theo TLB mất hiệu lực một phần, nên chi phí thật sự nằm ở các truy cập bộ nhớ đầu tiên sau khi chuyển. Một process vừa được nạp page table mới sẽ có hàng loạt TLB miss trong những microsecond đầu, và đó là lý do các workload nhạy cảm thường cố gắng giữ các luồng phối hợp trong cùng một process.

### Chi phí trực tiếp và gián tiếp
Chuyển ngữ cảnh thường xuyên giảm độ trễ đáp ứng nhưng tốn chi phí: PTI ghi nhận mỗi lần vào/ra kernel phải ghi CR3 tốn khoảng hàng trăm cycle, và mitigation Spectre có thể kèm flush BTB/RSB hay IBPB khi chuyển process; quantum SCHED_RR mặc định 100 ms cho thấy kernel chấp nhận ít chuyển hơn để giữ thông lượng [C-S10-004] (chưa xác minh: mới có một nguồn độc lập). Con số hàng trăm cycle chỉ là phần nổi: cả cache dữ liệu lẫn TLB đều bị ảnh hưởng, và phần chìm này thường lớn hơn phần đo được trực tiếp.

### Đo chuyển ngữ cảnh
Có nhiều mức quan sát: vmstat báo cs (context switch/giây) và in (interrupt/giây); /proc/<pid>/status có voluntary_ctxt_switches và nonvoluntary_ctxt_switches; getrusage có ru_nvcsw/ru_nivcsw; perf_event_open đếm PERF_COUNT_SW_CONTEXT_SWITCHES hoặc ghi PERF_RECORD_SWITCH khi đặt bit context_switch [C-S10-003] (chưa xác minh: mới có một nguồn T1). Phân biệt voluntary và nonvoluntary rất quan trọng: chuyển tự nguyện thường là chờ I/O hoặc khóa, còn chuyển không tự nguyện là bị scheduler lấy CPU.

Chọn mức đo nào phụ thuộc câu hỏi. Nếu cần biết toàn hệ thống đang chuyển ngữ cảnh bao nhiêu lần mỗi giây, vmstat là đủ. Nếu cần biết một process cụ thể bị preempt hay tự nguyện nhường CPU, đọc /proc/<pid>/status và getrusage. Nếu cần biết một lần chuyển cụ thể xảy ra khi nào và giữa hai task nào, phải dùng perf với PERF_RECORD_SWITCH vì chỉ nó ghi lại từng sự kiện thay vì tổng hợp.

### Cạm bẫy: chỉ đếm số lần chuyển
Chỉ đếm số lần chuyển (cs, nvcsw) là bỏ qua chi phí gián tiếp: PTI làm mất global pages nên TLB miss nhiều hơn sau chuyển, và tài liệu TLB nói phải cân bằng giữa invlpg và refill TLB; do đó đo thời gian thuần trong switch_to sẽ đánh giá thấp chi phí thực [C-S10-005] (chưa xác minh: mới có một nguồn độc lập). Muốn đánh giá đúng, cần đo cả thời gian chạy lẫn các bộ đếm TLB/cache miss trước và sau khi tăng tần suất chuyển.

### Lịch sử: từ hardware switch tới software switch
Linux 0.x–1.x dùng hardware context switch qua ljmp tới TSS; từ 2.2 (1999) chuyển sang software switch (đổi ESP/EIP rồi gọi __switch_to bằng C); x86_64 (2.6) dùng chung mô hình software, và PTI/PCID từ thời Meltdown thêm thao tác CR3 vào đường vào/ra kernel [C-S10-006] (chưa xác minh: có nguồn T3). Mô hình software chuyển nhiều logic vào C thay vì để phần cứng làm, đổi lại dễ bảo trì và tối ưu theo từng kiến trúc.

Lịch sử này giải thích vì sao các tài liệu cũ mô tả context switch rất khác tài liệu hiện đại: hardware switch để CPU tự lưu trạng thái qua TSS, còn software switch để kernel chủ động quyết định lưu gì và khi nào. Sự chuyển đổi năm 1999 là bước ngoặt vì từ đó kernel có thể tối ưu theo từng kiến trúc, nhưng cũng có nghĩa là chi phí chuyển ngữ cảnh trở thành thứ phải đo thay vì suy ra từ tài liệu phần cứng.

### Vấn đề mở: PTI, PCID và Spectre
Vấn đề mở: tài liệu PTI còn ghi future work như tránh ghi CR3 nếu giá trị không đổi và cho bật/tắt PTI lúc chạy; với PCID, kernel phải flush cả user lẫn kernel TLB entries, và chi phí IBPB/STIBP cho Spectre v2 vẫn là đánh đổi bảo mật-hiệu năng [C-S10-008] (chưa xác minh: cần đối chiếu thêm nguồn độc lập). Nói cách khác, chi phí chuyển ngữ cảnh ngày nay phụ thuộc cả cấu hình bảo mật, không chỉ kiến trúc phần cứng.

## Ví dụ
Xét hai kịch bản trên cùng một máy. Kịch bản 1: thread A và thread B của cùng một process thay phiên nhau. Lần chuyển chỉ gồm lưu registers vào kernel stack của A, lưu RSP vào thread_struct của A, nạp RSP của B, khôi phục registers của B rồi iret [C-S10-001] [C-S10-002]; address space không đổi nên không có CR3 write [C-S10-007]. Kịch bản 2: process A chuyển sang process B. Thêm bước đổi page tables qua CR3; nếu PTI bật, còn phải chuyển giữa bản page table user và kernel, tốn thêm một lần ghi CR3 khoảng hàng trăm cycle [C-S10-004] [C-S10-007] (chưa xác minh: mới có một nguồn độc lập), chưa kể flush BTB/RSB hoặc IBPB khi Spectre mitigation được bật [C-S10-004].

Đo hai kịch bản này: chạy `vmstat 1` để xem cs toàn hệ thống, đọc `voluntary_ctxt_switches`/`nonvoluntary_ctxt_switches` trong /proc/<pid>/status cho từng process, và dùng perf để đếm PERF_COUNT_SW_CONTEXT_SWITCHES [C-S10-003] (chưa xác minh: mới có một nguồn T1). Kết quả kỳ vọng là cùng một con số cs nhưng thời gian CPU tăng khác nhau: kịch bản 2 thường tốn nhiều hơn vì TLB và page table phải làm lại. Nếu chỉ nhìn cs, hai kịch bản trông giống hệt nhau, đúng như cạm bẫy đã nêu [C-S10-005] (chưa xác minh: mới có một nguồn độc lập).

## Sai lầm thường gặp
- Đếm số lần chuyển ngữ cảnh rồi kết luận về chi phí, bỏ qua TLB và cache miss.
- Đo thời gian thuần trong switch_to và coi đó là toàn bộ chi phí.
- Cho rằng mọi lần chuyển đều đắt như nhau, trong khi chuyển giữa hai luồng cùng process không đổi CR3.
- Bật PTI hoặc Spectre mitigation rồi so sánh hiệu năng với số liệu cũ mà không ghi lại cấu hình.
- Đánh giá độ trễ đáp ứng bằng CPU time thay vì thời gian thực.

## Tự kiểm tra
1. Nhớ lại: một context switch gồm những bước chính nào?
   Đáp án: lưu registers và kernel stack pointer của task cũ, (nếu cần) đổi CR3, nạp stack pointer task mới, khôi phục registers, iret [C-S10-001].
2. Vận dụng: vì sao chuyển giữa hai luồng cùng process rẻ hơn giữa hai process?
   Đáp án: cùng address space nên không cần đổi CR3/page tables, chỉ đổi stack và registers [C-S10-007].
3. Nhớ lại: PTI thêm chi phí gì vào mỗi lần vào/ra kernel?
   Đáp án: ghi CR3 để chuyển giữa page table user và kernel, khoảng hàng trăm cycle [C-S10-004] (chưa xác minh: mới có một nguồn độc lập).
4. Vận dụng: muốn đánh giá đúng chi phí chuyển ngữ cảnh cần đo thêm gì ngoài cs?
   Đáp án: TLB miss, cache miss và thời gian thực, vì chi phí gián tiếp lớn hơn phần trực tiếp [C-S10-005] (chưa xác minh: mới có một nguồn độc lập).

## Đọc thêm
- Kernel stacks: https://docs.kernel.org/arch/x86/kernel-stacks.html
- Page Table Isolation: https://docs.kernel.org/arch/x86/pti.html
- TLB: https://docs.kernel.org/arch/x86/tlb.html
- Spectre: https://docs.kernel.org/admin-guide/hw-vuln/spectre.html
- sched-arch: https://docs.kernel.org/scheduler/sched-arch.html
