# S32 — Backpressure trong event loop

<!-- drp-meta: profile=report kind=deep_dive -->

Trong một vòng lặp sự kiện, báo hiệu chậm lại không thể là một lệnh ngủ hay một khóa chờ: mọi thứ chạy trên cùng một thread, nên chặn thread là chặn luôn khả năng đọc tín hiệu chậm. Áp lực ngược ở đây là cơ chế lan tín hiệu từ consumer chậm ngược về producer để giữ lượng dữ liệu đệm hữu hạn thay vì để nó phình không kiểm soát [C-S32-001]. Khái niệm này có ba thành phần: tín hiệu nhu cầu của consumer, ngưỡng đệm hữu hạn và phản ứng dừng hoặc chờ của producer [C-S32-002]. Chương này trả lời câu hỏi trung tâm bằng cách lần theo tín hiệu đó từ consumer qua các lớp API, xuống tầng transport, rồi trở lại producer.

## Câu hỏi của nhánh

Làm sao báo hiệu chậm lại mà không chặn vòng lặp sự kiện?

## Phân tích chi tiết

### Stream pause/resume hoạt động dựa trên cơ chế nào?

Điểm khởi đầu là một hợp đồng rất nhỏ giữa hai đầu của luồng dữ liệu. Với Writable của Node, hàm ghi trả về false khi bộ đệm nội bộ đã đạt hoặc vượt ngưỡng `highWaterMark` sau khi nhận chunk; producer được kỳ vọng ngừng ghi cho tới khi sự kiện 'drain' phát ra [C-S32-004]. `pipe()` chính là bên thực hiện điệu nhảy đó thay người viết mã: tạm dừng Readable khi đích trả false, rồi phục hồi khi đích rút bớt bộ đệm [C-S32-005]. Ví dụ với Writable có `highWaterMark` 10 byte, chương trình mẫu in '>> wait drain' mỗi khi bộ đệm đầy và chỉ ghi tiếp sau sự kiện 'drain' [C-S32-012]. Khi cần an toàn hơn, `pipeline()` xử lý lỗi và dọn dẹp mọi stream trong chuỗi, trong khi `pipe()` để việc đó cho người viết mã [C-S32-030]. Điều quan trọng là không có thread nào bị chặn trong suốt quá trình: nguồn chỉ đơn giản là không được đọc thêm, còn vòng lặp vẫn chạy các callback khác.

Nhìn xuống tầng libuv sẽ thấy vì sao phải làm như vậy. Đọc stream là mô hình đẩy: `uv_read_start` khiến read callback được gọi lặp lại cho tới khi hết dữ liệu hoặc `uv_read_stop` được gọi [C-S32-006]. Vì I/O mạng chạy trên chính thread của vòng lặp và vòng lặp không thread-safe [C-S32-007], cách duy nhất để giảm tốc an toàn là ngừng đọc handle đó, chứ không phải ngủ trong callback rồi hy vọng kernel tự biết. Ở chiều ghi, các write request non-blocking được xếp hàng; thuộc tính `write_queue_size` cho biết lượng byte đang chờ gửi, còn `uv_try_write` trả `UV_EAGAIN` khi không gửi được ngay [C-S32-028].

Tuy nhiên, pause không có nghĩa là dừng sản xuất dữ liệu. Khi Readable bị áp lực ngược, thuộc tính `readableFlowing` chuyển thành false: việc phát sự kiện 'data' tạm dừng nhưng việc sinh dữ liệu vẫn tiếp tục và dữ liệu nằm trong bộ đệm nội bộ [C-S32-017]. Hàm `pause()` chỉ ngưng phát 'data' và thậm chí không có tác dụng nếu đang tồn tại listener 'readable'; `resume()` mới đưa stream trở lại flowing mode [C-S32-018]. Hệ quả là pause/resume chỉ là một giao thức hợp tác: nó hoạt động khi consumer kiểm tra trạng thái bộ đệm và producer tôn trọng tín hiệu, còn nếu một bên phớt lờ thì không có cơ chế cưỡng chế nào. Câu hỏi tiếp theo là làm sao mã hóa cùng tín hiệu đó bằng await.

### Await trên consumer chậm tạo áp lực ra sao?

`await` biến áp lực ngược thành điểm treo của coroutine thay vì điểm xoay vòng bận; điểm chung của các mô hình hiện đại là áp lực ngược bất đồng bộ, không chặn, nên producer giảm tốc bằng cách chờ tín hiệu chứ không chặn thread [C-S32-003]. Trong asyncio, transport gọi `pause_writing()` khi bộ đệm ghi chạm high watermark và `resume_writing()` khi bộ đệm xuống dưới low watermark; `writer.drain()` chờ đúng chu kỳ đó trước khi cho ghi tiếp [C-S32-008]. Ở chiều đọc, `pause_reading()` ngăn `data_received()` được gọi tới khi `resume_reading()` [C-S32-009]. Vì await trả quyền điều khiển về vòng lặp, các tác vụ khác vẫn chạy được trong lúc bộ đệm rút xuống.

Node cung cấp cùng ý tưởng dưới dạng async iterator: consumer kiểm soát luồng bằng cách await chunk kế tiếp, nên thân vòng lặp chậm sẽ làm nguồn chậm theo [C-S32-025]. Web Streams thì diễn đạt tín hiệu bằng một con số: `desiredSize` bằng `highWaterMark` trừ tổng kích thước các chunk đang xếp hàng; giá trị nhỏ hơn hoặc bằng 0 là áp lực ngược, và `pull()` chỉ được gọi khi giá trị này dương [C-S32-013]. `pipeTo()` lan `desiredSize` từ ultimate sink ngược chuỗi ống về underlying source, còn `tee()` gộp tín hiệu của cả hai nhánh [C-S32-014]. Như vậy consumer chậm nhất quyết định nhịp của toàn chuỗi.

Có một cạm bẫy tinh vi: await chỉ thực sự nhường vòng lặp khi đối tượng được chờ còn đang chờ. Trong asyncio, `drain()` trả về ngay khi bộ đệm dưới high watermark mà không nhường event loop, nên một vòng lặp `write()` rồi `await drain()` liên tục vẫn có thể làm đói tác vụ khác; cần `await asyncio.sleep(0)` để thực sự nhường [C-S32-026]. Nói cách khác, await là điều kiện cần của áp lực ngược bất đồng bộ, nhưng không tự động là điểm nhường nếu promise đã sẵn sàng.

### Vì sao buffer không giới hạn trong loop đặc biệt nguy hiểm?

Nguy hiểm bắt đầu từ một hiểu lầm phổ biến về `highWaterMark`: đây là ngưỡng, không phải giới hạn cứng. Nó quyết định khi nào stream thôi hỏi thêm dữ liệu, chứ không bảo đảm một trần bộ nhớ [C-S32-015]. Nếu producer bỏ qua tín hiệu, Node vẫn tiếp tục đệm mọi chunk đến khi cạn bộ nhớ rồi hủy tiến trình; với socket TCP mà peer không đọc, hành vi ghi khi chưa drain có thể là lỗ hổng bị khai thác từ xa [C-S32-016].

Số liệu từ hướng dẫn của Node cho thấy mức độ chênh lệch: RSS tối đa khoảng 87,81 MB khi tôn trọng giá trị trả về của `write()`, so với khoảng 1,52 GB khi bỏ qua nó, cho cùng một tác vụ nén [C-S32-010]. Bộ thu gom rác cũng chạy khoảng 75 lần mỗi phút ở trường hợp đầu và khoảng 36 lần ở trường hợp sau [C-S32-011]. Điều này cho thấy vòng xoáy dương tính: bộ đệm phình làm mỗi lần quét GC đắt hơn, GC chiếm nhiều thời gian của thread hơn, vòng lặp phục vụ I/O ít hơn, dữ liệu đến lại càng phải đệm nhiều hơn. Nếu consumer nằm ở một thread khác, buffer vô hạn vẫn dẫn tới OOM nhưng vòng lặp không bị bóp nghẹt ngay lập tức; cái nguy hiểm đặc thù ở event loop là tăng trưởng bộ nhớ và đói vòng lặp củng cố lẫn nhau.

### Các hệ sinh thái khác nhau mã hóa tín hiệu chậm lại ra sao?

Các hệ sinh thái đồng ý về nguyên tắc nhưng khác nhau ở nơi đặt tín hiệu. Node streams và Web Streams có API khác nhau và không tương thích trực tiếp; Node cung cấp `toWeb`/`fromWeb` để chuyển đổi, còn async iterator dùng được cho cả hai [C-S32-019]. Ở Node, tín hiệu nằm ở giá trị trả về của hàm ghi; ở Web Streams, tín hiệu nằm ở thuộc tính `desiredSize` của controller, và một underlying sink có thể báo áp lực ngược bằng promise chưa hoàn tất trả về từ `write()`, promise mà `pipeTo()` sẽ chờ [C-S32-029]. Ở asyncio, tín hiệu nằm ở watermark của transport và ở coroutine `drain()` [C-S32-008].

Reactive Streams chọn cách tường minh hơn: Subscriber báo nhu cầu bằng `request(n)`, và Publisher không được phát nhiều `onNext` hơn tổng nhu cầu đã nhận [C-S32-020]. Vì nhu cầu là cộng dồn, Subscriber luôn biết chặn trên P − B − N phần tử có thể đến, với P là số đã yêu cầu, B là số đang đệm và N là số đã xử lý [C-S32-021]. Akka Streams hiểu đây là chế độ đẩy-kéo động: đẩy khi subscriber nhanh, kéo khi subscriber chậm, với bộ đệm hữu hạn và không chặn thread [C-S32-022].

Điểm chung của bốn cách là: tín hiệu luôn được biểu diễn bằng một đại lượng hữu hạn (boolean, số byte còn chỗ, hoặc số phần tử được yêu cầu), producer phải chủ động kiểm tra, và bộ đệm phải có biên [C-S32-013][C-S32-020][C-S32-022]. Điểm khác biệt là ai khởi xướng (đẩy kèm credit hay kéo theo nhu cầu), tín hiệu nằm ở đâu (giá trị trả về, sự kiện, promise hay controller), và độ hạt (byte hay phần tử).

### Từ pipe của Unix đến desiredSize của Web Streams: ý tưởng đã tiến hóa thế nào?

Áp lực ngược không phải phát minh của JavaScript. Đó là tên gọi chung cho điều khiển luồng: Unix pipe và TCP socket là những ví dụ có trước Node, nơi tốc độ nguồn đẩy có thể được điều chỉnh qua cửa sổ TCP [C-S32-024]. Điều Node thêm vào là một mô hình lập trình thống nhất cho các luồng dữ liệu bất đồng bộ trong cùng một thread.

Lịch sử của Node streams minh họa quá trình trưởng thành đó qua bốn thế hệ: Streams 0 dùng `read`/`write` và `util.pump`; Streams 1 gắn với v0.4.0 năm 2011, có class Stream và `pipe()`; Streams 2 gắn với v0.10.0 năm 2012, có Readable/Writable/Duplex/Transform; và Streams 3 gắn với v0.11.5 năm 2013, bỏ chế độ cũ [C-S32-023]. Mỗi thế hệ kéo áp lực ngược từ chỗ ngầm hiểu trong `pipe()` về phía một giao diện tường minh hơn, để cuối cùng Web Streams chuẩn hóa nó thành `desiredSize` và Reactive Streams chuẩn hóa nó thành nhu cầu của Subscriber [C-S32-013][C-S32-020].

Xu hướng chung là chuyển quyết định từ thư viện sang ứng dụng. Với nguồn có thể ép tốc độ, ứng dụng chỉ cần chờ. Với nguồn không thể ép tốc độ như đồng hồ hay chuyển động chuột, publisher buộc phải chọn đệm hoặc bỏ phần tử để tôn trọng chặn trên của nhu cầu [C-S32-027]. Đây là lý do các API hiện đại phơi bày ngưỡng và kích thước hàng đợi thay vì che giấu chúng.

## Bảng so sánh hoặc ma trận

Bảng: Bốn cách mã hóa tín hiệu áp lực ngược trong vòng lặp sự kiện

| Tiêu chí | Node streams | Web Streams | asyncio | Reactive Streams / Akka |
|---|---|---|---|---|
| Tín hiệu báo đầy | `write()` trả false [C-S32-004] | `desiredSize` ≤ 0 [C-S32-013] | watermark và `drain()` [C-S32-008] | `request(n)` / demand [C-S32-020] |
| Ngưỡng | `highWaterMark` [C-S32-015] | `highWaterMark` theo queuing strategy [C-S32-013] | high/low watermark [C-S32-008] | số phần tử theo nhu cầu [C-S32-021] |
| Phản ứng của producer | tạm dừng nguồn, chờ 'drain' [C-S32-005] | chờ `writer.ready` hoặc ngừng `pull()` [C-S32-013] | `await drain()` hoặc `pause_reading()` [C-S32-008] | ngừng phát `onNext` [C-S32-020] |
| Lan ngược trong chuỗi | `pipe()`/`pipeline()` [C-S32-005] | `pipeTo()` [C-S32-014] | transport báo protocol [C-S32-008] | `request(n)` theo chuỗi [C-S32-020] |
| Cách quan sát | `readableLength`, `writableLength` [C-S32-015] | `desiredSize` [C-S32-013] | `get_write_buffer_size()` [C-S32-008] | P − B − N [C-S32-021] |

Tiêu chí quyết định khi chọn công cụ là ai khởi xướng tín hiệu và tín hiệu nằm ở đâu. Nếu toàn bộ pipeline chạy trong một vòng lặp sự kiện, Node streams hoặc async iterator là lựa chọn tự nhiên vì tín hiệu nằm ngay trong luồng điều khiển; nếu cần một hợp đồng đi qua nhiều thread, mô hình demand của Reactive Streams rõ ràng hơn [C-S32-020][C-S32-019].

## Điểm nghẽn & rủi ro

Rủi ro lớn nhất không phải là chậm mà là cạn bộ nhớ trong im lặng: bỏ qua tín hiệu khiến Node đệm tới khi hủy tiến trình, và với socket TCP mà phía xa không đọc, đó có thể là lỗ hổng bị khai thác từ xa [C-S32-016]. Nguy cơ này không được xóa bởi `highWaterMark`, vì ngưỡng không phải trần bộ nhớ [C-S32-015]. Một rủi ro thứ hai là ảo tưởng về await: `drain()` dưới ngưỡng trả về ngay mà không nhường vòng lặp, nên code trông đúng vẫn có thể làm đói I/O [C-S32-026]. Thứ ba, với nguồn không thể ép tốc độ, mọi giải pháp đều phải chọn đệm hoặc bỏ dữ liệu, và lựa chọn đó thường không được ghi thành chính sách rõ ràng [C-S32-027]. Các con số benchmark được nêu ở trên đến từ một hướng dẫn trên một máy cụ thể, nên không nên ngoại suy tuyệt đối sang workload khác; điều kiểm chứng được là hướng của hiệu ứng, không phải độ lớn chính xác.

## Điều chỉnh nhận thức

Hiểu biết trước đây nên được sửa ở ba điểm. Thứ nhất, tạm dừng Readable không dừng việc sinh dữ liệu: dữ liệu vẫn tiếp tục vào bộ đệm nội bộ, nên một nguồn nhanh có thể vẫn phình bộ nhớ dù đã pause [C-S32-017]. Thứ hai, await không đồng nghĩa với nhường vòng lặp; nó chỉ nhường khi đối tượng được chờ chưa sẵn sàng, còn nếu không thì code tiếp tục chạy ngay [C-S32-026]. Thứ ba, áp lực ngược không phải thuộc tính của riêng stream mà là một hợp đồng giữa producer và consumer: async iterator trao quyền kiểm soát cho consumer, nhưng chỉ khi thân vòng lặp thực sự chờ công việc của nó [C-S32-025]. Câu hỏi còn mở là làm sao kiểm thử và quan sát một cách end-to-end rằng tín hiệu thực sự lan hết chuỗi, nhất là khi các hệ sinh thái vẫn không tương thích trực tiếp với nhau [C-S32-019].
