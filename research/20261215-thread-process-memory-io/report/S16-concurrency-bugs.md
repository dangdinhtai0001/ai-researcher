# S16 — Lỗi đồng thời thường gặp

## Mục tiêu học

- Xác định được lost wakeup, TOCTOU và tranh chấp khóa trong một đoạn mã đồng thời cụ thể.
- Phân tích được vì sao mẫu access() cộng open() tạo khe hở bảo mật và openat2() thu hẹp khe hở đó.
- Đánh giá được đánh đổi giữa khóa thô và khóa mịn theo mức tranh chấp thực tế.

## Tiền đề

- S14 — Biến điều kiện, semaphore và monitor: Áp dụng được condition variable hoặc semaphore để giải quyết bài toán producer–consumer.
- S15 — Deadlock và các chiến lược xử lý: Trình bày được bốn điều kiện Coffman, cách phòng tránh hoặc phát hiện deadlock và cơ chế priority inheritance/priority ceiling.

## Trực giác

Hãy hình dung lỗi đồng thời như ba kiểu tai nạn quanh cùng một cánh cửa. Kiểu thứ nhất: người bảo vệ hét lên mở cửa trong khi người cần vào còn đang đi trên hành lang; tín hiệu đã phát mà không ai nhận, người đó đến nơi thì cửa im lìm. Kiểu thứ hai: nhân viên kiểm tra vé cho bạn rồi mới mở cổng, nhưng giữa hai bước có kẻ đổi tấm vé; bạn được mở cổng bằng thứ chưa từng được kiểm. Kiểu thứ ba: cả tòa nhà chỉ có một cửa quay, ai cũng muốn qua, người thua phải chờ hoặc quay tại chỗ. Ba kiểu này không phải lỗi hiếm gặp mà là ba họ lỗi lặp lại khắp mã nhiều luồng, mỗi họ đòi một cách phòng thủ khác nhau.

## Cơ chế chi tiết

Lost wakeup. Khi một luồng chờ trên condition variable, thứ tự giữa thao tác ngủ và thao tác phát tín hiệu quyết định sống còn của nó. Lost wakeup là lỗi khi tín hiệu signal/broadcast được gửi trước khi luồng chờ thực sự ngủ trên condition variable, nên tín hiệu bị mất và luồng chờ ngủ vô hạn; OSTEP khuyến nghị giữ mutex khi signal và kiểm tra điều kiện bằng vòng while [C-S16-001]. Nguyên nhân gốc là signal chỉ đánh thức ai đang ngủ tại đúng thời điểm phát, nó không ghi nhớ sự kiện cho người đến sau.

Ví dụ kinh điển trong OSTEP làm cơ chế hiện rõ: luồng cha chờ biến done khác 0; nếu luồng con đặt done = 1 và signal trước khi cha kịp gọi wait thì signal không có ai nhận, cha ngủ mãi; cách sửa là dùng biến trạng thái, kiểm tra bằng while và signal khi đang giữ khóa [C-S16-006]. Biến trạng thái đóng vai trò bộ nhớ của sự kiện, vòng while buộc luồng thức dậy kiểm tra lại sự thật thay vì tin vào tín hiệu, còn giữ khóa khi signal bịt khe giữa lúc kiểm tra và lúc ngủ.

TOCTOU. Lỗi check-then-act xuất hiện khi quyết định được chốt ở một thời điểm nhưng tài nguyên được dùng ở thời điểm khác. TOCTOU (time-of-check to time-of-use) là lớp lỗi như vậy: quyết định dựa trên trạng thái tại thời điểm kiểm tra nhưng tài nguyên có thể bị thay đổi trước khi dùng, tương ứng với khái niệm *atomicity violation* mà Lu và cộng sự định nghĩa là vùng mã được định nguyên tử nhưng không được thực thi nguyên tử [C-S16-002].

Biểu hiện kinh điển nằm ở lớp file: access() kiểm tra quyền bằng real UID/GID (và capability của tiến trình gọi), trong khi open() kiểm tra bằng effective ID; khoảng thời gian giữa hai lời gọi cho phép kẻ tấn công thay đường dẫn hoặc symlink để open() mở đối tượng khác với đối tượng đã kiểm tra, nên man page cảnh báo đây là lỗ hổng bảo mật và khuyến nghị tránh mẫu code này [C-S16-004]. Điểm tinh tế là hai lời gọi còn không kiểm tra cùng một đại lượng: real ID so với effective ID, nên ngay cả khi không có kẻ tấn công, kết luận của access() cũng không bảo chứng cho quyết định của open().

API hiện đại thu hẹp khe hở bằng cách dời quyết định vào bên trong thao tác: openat2() giảm TOCTOU bằng cách phân giải đường dẫn nguyên tử với các ràng buộc RESOLVE_BENEATH, RESOLVE_IN_ROOT, RESOLVE_NO_SYMLINKS, RESOLVE_NO_MAGICLINKS hoặc RESOLVE_NO_XDEV, thay vì kiểm tra tách rời rồi mới mở [C-S16-005]. Nguyên tắc chung là thay câu hỏi rồi hành động bằng hành động kèm ràng buộc khiến câu trả lời không thể đổi giữa chừng.

Tranh chấp khóa. Lock contention là tình trạng nhiều luồng cùng tranh một khóa, khiến luồng thua phải spin-wait hoặc ngủ; OSTEP đánh giá khóa theo ba trục: loại trừ tương hỗ, công bằng và hiệu năng (không tranh chấp, tranh chấp, trên nhiều CPU) [C-S16-003]. Ba trục này giải thích vì sao một khóa đúng đắn vẫn có thể là khóa tồi: nó giữ được loại trừ nhưng mất công bằng, hoặc mất hiệu năng khi tranh chấp.

Khóa thô (coarse-grained) dễ lập luận và ít nguy cơ sai thứ tự khóa hơn, nhưng làm giảm mức đồng thời vì nhiều luồng phải xếp hàng trên cùng một khóa; khóa mịn tăng song song nhưng đòi hỏi quy ước thứ tự khóa chặt chẽ để tránh deadlock [C-S16-007] (chưa xác minh: chỉ tổng hợp từ tài liệu T1, chưa có đo đạc độc lập). Ở tầng kernel, mutex tối ưu trường hợp không tranh chấp bằng fastpath cmpxchg, thử optimistic spinning ở midpath khi chủ khóa đang chạy, và chỉ ngủ ở slowpath; thiết kế này đánh đổi độ phức tạp lấy hiệu năng khi tranh chấp [C-S16-008] (chưa xác minh: hai nguồn T1 nhưng chưa đối chiếu độc lập). Các loại khóa kernel được chia theo khả năng ngủ, cục bộ CPU và quay; sleeping lock không được lồng trong spinning lock, nên lựa chọn khóa thô hay mịn còn bị ràng buộc bởi ngữ cảnh thực thi [C-S16-009] (chưa xác minh: chỉ có một nguồn T1).

Phân loại triệu chứng. Ba khái niệm hay bị gộp chung nhưng nhìn vào ba thứ khác nhau. Deadlock là các luồng chờ nhau theo chu trình nên không luồng nào tiến được; livelock là các luồng vẫn chạy và thử lại (ví dụ trylock lặp) nhưng không ai tiến, khác deadlock ở chỗ không bị treo hẳn [C-S16-012] (chưa xác minh: chỉ có một nguồn T1). Data race được định nghĩa ở mức ngôn ngữ: hai truy cập bộ nhớ xung đột (cùng địa chỉ, ít nhất một là ghi), xảy ra đồng thời ở các luồng khác nhau và ít nhất một là plain access; triệu chứng là kết quả không xác định chứ không nhất thiết treo như deadlock [C-S16-013] (chưa xác minh: hai nguồn T1 nhưng chưa kiểm chứng độc lập). Nói ngắn: deadlock nhìn đồ thị chờ, livelock nhìn tiến triển, data race nhìn truy cập bộ nhớ.

Mẫu double-checked locking. Mẫu này (kiểm tra nhanh không khóa rồi kiểm tra lại dưới khóa) sai khi lần kiểm tra đầu đọc biến chia sẻ trong lúc luồng khác có thể đang khởi tạo ghi giá trị: đó là atomicity violation hoặc order violation, vì giả định nguyên tử giữa check và use không được thực thi; cách sửa bền vững là dùng condition variable hoặc khóa cho toàn bộ chuỗi kiểm tra-khởi tạo [C-S16-010] (chưa xác minh: hai nguồn T1 là tài liệu hướng dẫn, chưa có thực nghiệm độc lập).

Bức tranh thực nghiệm. Lu và cộng sự (ASPLOS 2008) phân tích các bug đồng thời đã được tìm và sửa trong MySQL, Apache, Mozilla và OpenOffice: tổng cộng 105 bug, trong đó 74 non-deadlock và 31 deadlock; khoảng 97% bug non-deadlock là atomicity violation hoặc order violation [C-S16-011] (chưa xác minh: chỉ có nguồn T1 tóm tắt trong OSTEP). Con số này đáng nhớ vì nó nói rằng phần lớn lỗi không phải deadlock mà là những lỗi khó thấy hơn: mã trông đúng thứ tự nhưng không được thực thi nguyên tử, hoặc sai thứ tự nhìn thấy giữa các luồng.

Công cụ phát hiện. KCSAN dùng sampling và soft watchpoint nên phân tích không toàn diện (có thể bỏ sót, tức false negative), chậm khoảng 5 lần khi khởi động trên hệ 8 CPU, và chỉ mô hình hóa được một phần quy tắc memory ordering của LKMM; phương án happens-before như KTSAN cần shadow memory lớn (khoảng 4 trang metadata cho mỗi trang bộ nhớ) và dễ false positive nếu thiếu hiểu biết về primitive đồng bộ [C-S16-014] (chưa xác minh: chỉ có một nguồn T1). OSTEP nhận định khi công cụ kiểm tra tự động phát triển, chúng nên tập trung vào atomicity violation và order violation vì đây là phần lớn bug non-deadlock gặp trong triển khai thực tế [C-S16-015] (chưa xác minh: chỉ có một nguồn T1).

## Ví dụ

Ví dụ 1 — lost wakeup. Đoạn mã sai dưới đây dùng if thay vì while và phát tín hiệu khi chưa chắc cha đang ngủ:

```
parent:                          child:
  lock(m)                          lock(m)
  if (done == 0)                   done = 1
      wait(c, m)   // ngủ         signal(c)   // không ai nhận
  unlock(m)                        unlock(m)
```

Trace thời gian: cha kiểm tra done bằng 0, chưa kịp ngủ thì con chạy, đặt done bằng 1, phát signal vào hư không, rồi cha mới ngủ; cha ngủ mãi vì không còn ai đánh thức [C-S16-006]. Bản sửa đổi cả ba chi tiết:

```
parent:                          child:
  lock(m)                          lock(m)
  while (done == 0)                done = 1
      wait(c, m)                   signal(c)
  unlock(m)                        unlock(m)
```

So sánh hai phiên bản: ở bản sai, điều kiện được đọc đúng một lần trước khi ngủ, nên nếu nó đổi trong khe giữa đọc và ngủ thì quyết định đã lỗi thời; ở bản đúng, điều kiện được đọc lại sau mỗi lần thức dậy, còn tín hiệu được phát trong vùng khóa nên không thể chen vào giữa lúc kiểm tra và lúc ngủ [C-S16-006]. Đây là lý do OSTEP khuyến nghị giữ mutex khi signal và dùng while: hai thói quen nhỏ này loại bỏ toàn bộ lớp lost wakeup mà không cần thêm cơ chế nào [C-S16-001].

Ví dụ 2 — TOCTOU trên đường dẫn. Một chương trình kiểm tra rồi mở file:

```
T0: access(path, W_OK)      -> OK, dựa trên real UID
T1: kẻ tấn công thay path bằng symlink trỏ nơi khác
T2: open(path, O_WRONLY)    -> mở đối tượng khác, dựa trên effective ID
```

Khoảng giữa T0 và T2 chính là khe hở: quyết định ở T0 không còn mô tả đối tượng được mở ở T2 [C-S16-004]. openat2() với RESOLVE_NO_SYMLINKS hoặc RESOLVE_BENEATH buộc phân giải đường dẫn tuân ràng buộc ngay trong lời gọi mở, nên không còn khoảng để thay đổi [C-S16-005]. Điểm đáng chú ý là cách sửa không phải khóa chặt hơn hay kiểm tra kỹ hơn, mà là gộp kiểm tra và sử dụng thành một thao tác nguyên tử do kernel thực hiện.

## Sai lầm thường gặp

- Dùng if thay vì while quanh cond_wait, hoặc phát signal khi không giữ khóa: đây chính là hai điều kiện nuôi lost wakeup [C-S16-001].
- Kiểm tra rồi mới hành động trên đường dẫn hoặc tài nguyên chia sẻ mà không có thao tác nguyên tử, ví dụ access() rồi open() [C-S16-004].
- Tin rằng khóa mịn luôn nhanh hơn khóa thô: khi tranh chấp cao, chi phí quản lý nhiều khóa có thể lớn hơn lợi ích song song thu được [C-S16-003].
- Kết luận race đã hết vì chạy lại vài lần thấy sạch: lỗi đồng thời không tất định, một lần chạy sạch không chứng minh điều gì (xem thêm chương S15 về deadlock).
- Coi deadlock là dạng duy nhất của lỗi đồng thời: phần lớn bug non-deadlock là atomicity hoặc order violation [C-S16-011] (chưa xác minh: chỉ có nguồn T1).

## Tự kiểm tra

1. Nhớ lại: Ba trục OSTEP dùng để đánh giá một khóa là gì? (Đáp án: loại trừ tương hỗ, công bằng, hiệu năng ở ba tình huống không tranh chấp, tranh chấp và nhiều CPU — mục Cơ chế chi tiết.)
2. Vận dụng: Một chương trình gọi access() rồi open() trên đường dẫn do người dùng cung cấp. Kẻ tấn công làm được gì trong khoảng giữa hai lời gọi? (Đáp án: thay đường dẫn hoặc symlink để open() mở đối tượng khác đối tượng đã kiểm tra.)
3. Nhớ lại: Phân biệt deadlock và livelock. (Đáp án: deadlock chờ nhau theo chu trình, treo hẳn; livelock vẫn chạy và thử lại nhưng không tiến.)
4. Vận dụng: Vì sao phải dùng while chứ không phải if quanh cond_wait? (Đáp án: luồng thức dậy phải kiểm tra lại điều kiện thật, vì tín hiệu có thể bị mất hoặc điều kiện có thể đã đổi bởi luồng khác.)

## Đọc thêm

- OSTEP, Condition Variables: https://pages.cs.wisc.edu/~remzi/OSTEP/threads-cv.pdf
- OSTEP, Common Concurrency Problems: https://pages.cs.wisc.edu/~remzi/OSTEP/threads-bugs.pdf
- man-pages, access(2): https://man7.org/linux/man-pages/man2/access.2.html
- man-pages, openat2(2): https://man7.org/linux/man-pages/man2/openat2.2.html
