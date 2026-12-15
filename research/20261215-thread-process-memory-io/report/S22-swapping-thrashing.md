# S22 — Swapping, thrashing và quan hệ RAM–đĩa

## Mục tiêu học
- Giải thích được swap làm gì và khi nào nó trở thành thrashing.
- Đọc được các chỉ số PSI, vmstat và /proc/meminfo để chẩn đoán áp lực bộ nhớ.
- Điều chỉnh được swappiness và cấu hình swap/zswap/zram theo tính chất workload.

## Tiền đề
- S21 — Chính sách thay thế trang và working set: So sánh được LRU và clock theo tỉ lệ trượt trang và chi phí cài đặt; giải thích working set như chính sách giữ tập trang thường trú.

## Trực giác
Hãy hình dung RAM là mặt bàn làm việc và swap là ngăn kéo phụ. Khi bàn chật, bạn nhét bớt giấy tờ xuống ngăn kéo; khi cần lại, bạn lục chúng lên. Nếu giấy tờ đang dùng vừa đủ mặt bàn, ngăn kéo là cứu cánh. Nếu bạn cần nhiều hơn cả bàn lẫn ngăn kéo, bạn sẽ dành cả ngày lục ngăn kéo - đó chính là thrashing. Điểm cần giữ trong đầu: swap không làm máy nhanh hơn, nó chỉ đổi không gian lấy thời gian, và thời gian đó phải trả mỗi lần trang quay lại RAM. Vì vậy câu hỏi đúng không phải là có nên bật swap hay không, mà là swap đang mua không gian cho ai và trả giá bằng độ trễ nào.

## Cơ chế chi tiết

*Hai định nghĩa đi kèm nhau.* Swap là việc đưa trang ra thiết bị hoặc tệp swap để giải phóng RAM (swapon kích hoạt, swapoff tắt), còn thrashing là trạng thái mọi tác vụ non-idle cùng bị chặn bởi bộ nhớ, được PSI mô tả bằng mức full kéo dài [C-S22-001]. Định nghĩa thứ hai đáng chú ý vì nó không nói về số trang đã swap, mà về việc toàn bộ tác vụ đang chờ bộ nhớ - tức là hệ thống mất khả năng tiến triển hữu ích, không chỉ chậm.

*Reclaim theo watermark.* Kernel điều chỉnh reclaim theo watermark của zone: khi trang trống giảm, kswapd được đánh thức thu hồi bất đồng bộ, chạm ngưỡng min thì tiến trình xin bộ nhớ rơi vào direct reclaim; watermark_scale_factor tăng khoảng cách watermark để kswapd chạy sớm hơn [C-S22-003]. Cơ chế hai tầng này giải thích vì sao áp lực có thể âm ỉ một lúc rồi đột ngột chuyển sang direct reclaim: kswapd chạy nền để giữ vùng đệm, nhưng khi vùng đệm cạn, chính tiến trình đang xin trang phải tự đi thu hồi. Nhận định này chưa xác minh vì nguồn hiện có chưa được đối chiếu độc lập.

*Phát hiện thrashing.* Thrashing được phát hiện qua chỉ số áp lực: PSI memory xuất some/full với avg10/60/300, và full cao kéo dài là dấu hiệu thrashing; vmstat hiển thị si/so (swap in/out) và wa (I/O wait) để xác nhận [C-S22-002]. Ba cửa sổ avg10/60/300 cho biết mức áp lực trong 10 giây, 60 giây và 300 giây gần nhất, nên có thể phân biệt một đợt chậm thoáng qua với tình trạng kéo dài. Việc đối chiếu chéo với si/so và wa quan trọng vì PSI đo thời gian bị chặn, còn vmstat cho thấy hoạt động swap và chờ I/O cụ thể.

*Chẩn đoán bằng meminfo.* Chẩn đoán dựa trên /proc/meminfo (SwapTotal, SwapFree, SwapCached, Dirty, Writeback, Active/Inactive) và free(1) - công cụ đọc chính các trường đó để hiển thị bộ nhớ vật lý và swap [C-S22-004]. Trong đó SwapCached cho biết trang đã được nạp lại về RAM nhưng vẫn còn bản trên swap, còn Dirty và Writeback phản ánh lượng dữ liệu đang chờ ghi xuống đĩa. Nhóm chỉ số này bổ sung cho PSI: PSI nói mức đau, meminfo nói nguồn gốc. Nhận định này chưa xác minh vì nguồn hiện có chưa được đối chiếu độc lập.

*Swappiness.* Swappiness là chi phí I/O tương đối giữa swap và paging filesystem, thang 0-200 (mặc định 60): giá trị thấp khiến kernel ưu tiên reclaim page cache, giá trị cao đẩy trang anon ra swap sớm hơn; với zram/zswap (I/O swap rẻ) nên cân nhắc giá trị trên 100 [C-S22-006]. Vì thang là tương đối, con số 60 không có nghĩa là 30% hay bất kỳ tỉ lệ tuyệt đối nào; nó chỉ là trọng số so sánh giữa hai loại chi phí. Khi swap nằm trên thiết bị nén trong RAM, chi phí I/O thực tế giảm mạnh, nên để swap tham gia nhiều hơn là hợp lý.

*OOM killer thay vì swap.* Nếu swap quá nhỏ hoặc swappiness quá thấp, kernel có thể chọn OOM killer thay vì swap hợp lý: OOM chỉ chạy khi không reclaim đủ, còn swappiness=0 trì hoãn swap đến khi free+file-backed pages dưới high watermark - đúng lúc áp lực đã nặng [C-S22-007]. Đây là nghịch lý của việc cố tránh swap bằng mọi giá: bớt swap I/O có thể đổi lấy việc một tiến trình bị giết. Nhận định này chưa xác minh vì nguồn hiện có chưa được đối chiếu độc lập.

*Ví dụ thrashing.* Nhiều tiến trình cùng có working set lớn làm tổng working set vượt RAM, chu kỳ fault-reclaim lặp lại và CPU bị đói; MGLRU ghi nhận điều này và có thể kích hoạt OOM killer khi không thể giữ working set trong min_ttl_ms [C-S22-005]. Đây là cùng cơ chế đã gặp ở chương S21, nhưng nhìn từ phía quan hệ RAM-đĩa: khi không đủ RAM cho working set, cả swap lẫn page cache đều trở thành nguồn I/O. Nhận định này chưa xác minh vì nguồn hiện có chưa được đối chiếu độc lập.

*Lịch sử.* Swapping có lịch sử từ UNIX/BSD (lệnh swapon xuất hiện từ 4.0BSD) với vùng swap trên đĩa; Linux thêm swap file (mkswap/swapon), rồi các tầng nén trong RAM - zram (block device nén) và zswap (compressed cache trước swap device) - nhằm giảm I/O swap [C-S22-008]. Hướng tiến hóa này nhất quán với một mục tiêu: giảm lượng I/O thật sự phải ra thiết bị lưu trữ. Nhận định lịch sử này chưa xác minh vì nguồn hiện có chưa được đối chiếu độc lập.

*Các dạng swap.* Swap file khác swap partition ở ràng buộc filesystem (cần preallocate, tránh file có hole, btrfs cần nocow, mkswap --file từ util-linux 2.41); zswap không phải vùng swap mà là cache nén trong RAM trước swap device, còn zram là block device nén trong RAM [C-S22-009]. Ba lựa chọn này khác nhau ở vị trí trên đường đi của trang: swap file/partition là đích cuối trên đĩa, zswap là lớp đệm nén trước đích đó, còn zram là đích nén hoàn toàn trong RAM. Nhận định này chưa xác minh vì nguồn hiện có chưa được đối chiếu độc lập.

*Vấn đề còn mở.* Quản lý bộ nhớ dưới áp lực vẫn mở: PSI định lượng stall (và có interface cgroup2), zswap/zram đánh đổi CPU lấy I/O, MGLRU còn tranh cãi, còn swappiness là knob thô cần thực nghiệm theo workload [C-S22-010]. Cùng một bộ tham số có thể đúng cho máy chủ chạy batch nhưng sai cho máy trạm tương tác, nên đo trước khi chỉnh là bắt buộc. Nhận định này chưa xác minh vì một phần nguồn là T3.

## Ví dụ

Một quy trình chẩn đoán áp lực bộ nhớ có thể đi theo bốn bước, mỗi bước dùng một nguồn số liệu khác nhau:

| Bước | Lệnh / tệp | Đọc gì | Ý nghĩa |
|---|---|---|---|
| 1 | /proc/pressure/memory | some/full với avg10/60/300 | full cao kéo dài là dấu hiệu thrashing [C-S22-002] |
| 2 | vmstat 1 | si, so, wa | swap in/out và I/O wait xác nhận hoạt động swap [C-S22-002] |
| 3 | /proc/meminfo, free | SwapTotal, SwapFree, SwapCached, Dirty, Writeback, Active/Inactive | nguồn gốc và trạng thái trang [C-S22-004] (chưa xác minh: nguồn chưa đối chiếu độc lập) |
| 4 | sysctl vm.swappiness | giá trị 0-200, mặc định 60 | mức ưu tiên swap so với page cache [C-S22-006] |

Cách đọc bảng này: nếu bước 1 cho thấy full cao kéo dài, bước 2 có si/so lớn và wa cao, bước 3 cho thấy SwapFree giảm mạnh kèm Dirty/Writeback tăng, thì hệ thống đang vừa thiếu RAM vừa đẩy I/O xuống đĩa - đúng mô tả thrashing. Nếu full thấp nhưng wa cao, vấn đề nằm ở I/O chứ không phải bộ nhớ. Nếu SwapFree còn nhiều mà OOM killer vẫn chạy, hãy xem lại swappiness và kích thước swap theo cảnh báo ở mục OOM [C-S22-007] (chưa xác minh: nguồn chưa đối chiếu độc lập). Cuối cùng, đừng quên rằng các cửa sổ avg10/60/300 trả lời ba câu hỏi khác nhau: một đợt nén ghi ngắn sẽ làm avg10 nhảy nhưng avg300 phẳng, còn thrashing thật sự kéo cả ba lên.

Ví dụ thứ hai là lựa chọn cấu hình swap: trên máy có zram hoặc zswap, I/O swap rẻ hơn nhiều so với đĩa, nên mức swappiness trên 100 là đáng cân nhắc [C-S22-006]. Ngược lại, nếu swap là phân vùng trên đĩa quay chậm, đẩy nhiều trang anon ra swap sớm chỉ làm tăng wa. Cùng một tham số, hai kết luận khác nhau - vì chi phí I/O phía sau khác nhau. Phần so sánh này dựa trên các nhận định chưa xác minh về loại swap [C-S22-009].

Ví dụ thứ ba là chuẩn bị swap file đúng cách trên filesystem thông thường: tạo file đã preallocate thay vì file thưa có hole, tránh đặt trên btrfs mà không bật nocow, rồi dùng mkswap --file (từ util-linux 2.41) trước khi swapon [C-S22-009]. Làm sai thứ tự hoặc sai loại file có thể khiến swap không kích hoạt được hoặc hoạt động kém, dù các bước nhìn qua có vẻ đúng. Quy trình này chưa xác minh vì nguồn hiện có chưa được đối chiếu độc lập.

## Sai lầm thường gặp
- Coi swap là RAM miễn phí: swap chỉ giải phóng RAM bằng cách đẩy trang ra thiết bị, và mỗi lần quay lại là một lần chờ I/O [C-S22-001].
- Đặt swappiness=0 để không bao giờ swap: điều này trì hoãn swap đến khi áp lực đã nặng và dễ dẫn tới OOM killer thay vì swap hợp lý [C-S22-007] (chưa xác minh: nguồn chưa đối chiếu độc lập).
- Đo thrashing bằng dung lượng RAM trống: thrashing được mô tả bởi mức full kéo dài của PSI, không phải bởi một con số free [C-S22-001] [C-S22-002].
- Bỏ qua các tầng nén: zswap và zram làm thay đổi hoàn toàn chi phí I/O của swap, nên kinh nghiệm cấu hình trên đĩa không chuyển thẳng sang được [C-S22-006] [C-S22-009] (chưa xác minh: nguồn chưa đối chiếu độc lập).
- Coi swap file và swap partition là thay thế nhau tùy tiện: swap file có ràng buộc riêng về preallocate, hole và nocow trên btrfs, và công cụ mkswap tương ứng chỉ có từ một phiên bản util-linux nhất định [C-S22-009] (chưa xác minh: nguồn chưa đối chiếu độc lập).
- Đặt swap trên đĩa chậm rồi tăng swappiness: chi phí I/O tương đối sẽ đẩy nhiều trang anon ra thiết bị chậm, làm wa tăng thay vì giảm [C-S22-006] [C-S22-002].

## Tự kiểm tra
1. Nhớ lại: Swap và thrashing được định nghĩa khác nhau thế nào? (xem mục Hai định nghĩa đi kèm nhau)
2. Vận dụng: PSI hiển thị full cao kéo dài, vmstat có si/so lớn. Bạn kiểm tra gì tiếp theo trong /proc/meminfo để xác nhận? (xem mục Chẩn đoán bằng meminfo)
3. Nhớ lại / Vận dụng: Vì sao swappiness=0 có thể dẫn tới OOM killer thay vì swap? (xem mục OOM killer thay vì swap)
4. Vận dụng: Máy dùng zram - bạn sẽ cân nhắc swappiness như thế nào và vì sao? (xem mục Swappiness)

## Đọc thêm
- Pressure Stall Information — https://docs.kernel.org/accounting/psi.html
- sysctl vm (swappiness, watermark_scale_factor) — https://docs.kernel.org/admin-guide/sysctl/vm.html
- zswap — https://docs.kernel.org/admin-guide/mm/zswap.html
