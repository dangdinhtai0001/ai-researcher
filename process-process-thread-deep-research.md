
Nghiên cứu Chuyên sâu và Toàn diện về Quản lý Tiến trình và Luồng trong Hệ điều hành Linux


1. Tổng quan: Từ Chương trình đến Thực thể Đang chạy


1.1. Phân biệt Tiến trình (Process) và Luồng (Thread) trong Linux

Trong hệ điều hành Linux, việc hiểu rõ sự khác biệt giữa tiến trình và luồng là nền tảng để nắm bắt cách thức quản lý tài nguyên và thực thi chương trình ở cấp độ hệ thống. Về bản chất, một tiến trình là một thực thể thực thi độc lập của một chương trình. Khi một chương trình được khởi chạy, hệ điều hành sẽ tạo ra một tiến trình để quản lý nó. Ví dụ, khi bạn nhấp đúp vào biểu tượng trình duyệt web, một tiến trình mới sẽ được khởi tạo để chạy ứng dụng đó.1 Mỗi tiến trình hoạt động hoàn toàn độc lập với các tiến trình khác và được gán một không gian địa chỉ bộ nhớ riêng, đảm bảo rằng một lỗi trong tiến trình này không làm ảnh hưởng đến dữ liệu hoặc hoạt động của tiến trình khác.1
Ngược lại, một luồng là một đơn vị thực thi nằm bên trong một tiến trình.1 Một tiến trình có thể chứa một hoặc nhiều luồng, và mỗi luồng đại diện cho một luồng điều khiển duy nhất trong chương trình. Điều đặc biệt là các luồng trong cùng một tiến trình chia sẻ chung không gian địa chỉ bộ nhớ, các bộ mô tả tệp tin đang mở và các tài nguyên hệ thống khác.1 Việc chia sẻ tài nguyên này mang lại lợi thế về hiệu suất nhưng cũng đặt ra yêu cầu cao về lập trình để tránh xung đột dữ liệu giữa các luồng. Do cấu trúc này, luồng được coi là "nhẹ cân" (
lightweight) hơn so với tiến trình, bởi vì chúng tiêu tốn ít tài nguyên hơn khi tạo lập và chi phí cho việc chuyển đổi ngữ cảnh (context switching) giữa các luồng thấp hơn đáng kể so với giữa các tiến trình.1
Sự khác biệt cốt lõi về hiệu suất và mức tiêu thụ tài nguyên có thể được tóm tắt trong bảng sau:
Tiêu chí
Tiến trình (Process)
Luồng (Thread)
Định nghĩa
Thực thể thực thi độc lập với không gian địa chỉ riêng.
Một đơn vị thực thi bên trong một tiến trình, chia sẻ tài nguyên.
Overhead khi tạo
Cao, do cần cấp phát không gian địa chỉ bộ nhớ riêng và các tài nguyên khác.
Thấp, do chia sẻ tài nguyên với tiến trình cha.
Chi phí chuyển đổi ngữ cảnh
Cao, do phải lưu và nạp lại toàn bộ không gian địa chỉ và trạng thái của tiến trình.
Thấp, do chỉ cần lưu và nạp lại thanh ghi và stack riêng của luồng.
Chia sẻ tài nguyên
Không chia sẻ bộ nhớ và các tài nguyên hệ thống (trừ khi sử dụng cơ chế IPC).
Chia sẻ không gian bộ nhớ, các tệp tin đang mở và các tài nguyên khác.
Tính độc lập
Độc lập hoàn toàn với các tiến trình khác.
Phụ thuộc vào tiến trình cha, một lỗi trong luồng có thể ảnh hưởng đến toàn bộ tiến trình.
Bảo mật
Cao, do không gian bộ nhớ được cô lập.
Thấp hơn, do chia sẻ bộ nhớ có thể dẫn đến rủi ro về bảo mật nếu không được quản lý cẩn thận.
Ví dụ
Một trình duyệt web đang chạy.
Mỗi tab hoặc tác vụ tải trang trong trình duyệt.


1.2. Vòng đời và Các Trạng thái của Tiến trình

Một tiến trình trong hệ điều hành Linux trải qua một vòng đời với nhiều trạng thái khác nhau. Việc theo dõi các trạng thái này rất quan trọng để chẩn đoán và quản lý hiệu suất hệ thống. Các trạng thái chính của một tiến trình bao gồm:
Running (Đang chạy): Tiến trình đang được CPU thực thi hoặc đã sẵn sàng để được CPU cấp phát.
Waiting (Chờ): Tiến trình đã bị hệ điều hành tước quyền xử lý CPU và đang chờ một sự kiện nào đó xảy ra để có thể tiếp tục, chẳng hạn như chờ một thao tác nhập/xuất (I/O) hoàn thành hoặc một sự kiện cụ thể từ một tiến trình khác.5
Stopped (Tạm dừng): Tiến trình bị tạm dừng do một tín hiệu từ người dùng hoặc hệ thống, nhưng nó có thể được tiếp tục sau đó bằng các lệnh như fg (chạy lại ở chế độ tương tác) hoặc bg (chạy lại ở chế độ nền).6
Zombie (Xác sống): Đây là một trạng thái đặc biệt và thường là dấu hiệu của một vấn đề trong thiết kế chương trình. Một tiến trình zombie là một tiến trình đã hoàn thành việc thực thi nhưng mục mô tả tiến trình (process descriptor) của nó vẫn còn trong bộ nhớ. Hiện tượng này xảy ra khi tiến trình con đã kết thúc nhưng tiến trình cha của nó chưa gọi hàm wait() để thu thập mã trạng thái thoát và dọn dẹp tài nguyên.7 Mặc dù
zombie process không tiêu tốn tài nguyên CPU, nhưng nó vẫn chiếm một mục trong bảng tiến trình của hệ thống, và việc tích lũy quá nhiều tiến trình xác sống có thể gây ra lỗi.

1.3. Góc nhìn của Kernel: Khái niệm "Task" và task_struct

Một điểm quan trọng ở cấp độ kernel là Linux không phân biệt rõ ràng giữa tiến trình và luồng theo cách mà các hệ điều hành khác làm. Thay vào đó, cả hai đều được kernel quản lý dưới một khái niệm thống nhất là "tác vụ" (task). Sự khác biệt chính là việc các tác vụ này có thể chia sẻ tài nguyên với nhau ở các mức độ khác nhau.9
Mỗi tác vụ trong kernel được mô tả bằng một cấu trúc dữ liệu trung tâm gọi là task_struct, được định nghĩa trong linux/sched.h.11 Cấu trúc này là trái tim của việc quản lý tiến trình và luồng, chứa tất cả các thông tin cần thiết về một tác vụ. Một số trường quan trọng của
task_struct bao gồm:
pid: Đây là ID của luồng, duy nhất trên toàn hệ thống.11
tgid (Task Group ID): Đây là ID của nhóm tác vụ, hay còn được gọi là ID của tiến trình.11 Mọi luồng thuộc cùng một tiến trình đều có chung
tgid.
task_struct *parent, list_head children, list_head sibling: Các trường này là các con trỏ và danh sách liên kết đôi, được sử dụng để duy trì cấu trúc cây phân cấp cha-con của các tiến trình.11
Cấu trúc task_struct phức tạp này cho phép kernel quản lý hiệu quả một hệ thống đa nhiệm, nơi các tiến trình và luồng được sắp xếp một cách có tổ chức, cho phép hệ thống dễ dàng điều hướng và quản lý các mối quan hệ giữa chúng.11

2. Cơ chế Quản lý Tiến trình và Luồng


2.1. Mô hình fork()-exec() truyền thống

Mô hình fork()-exec() là một cơ chế kinh điển trong các hệ điều hành giống Unix để tạo ra các tiến trình mới. Lệnh gọi hệ thống fork() đóng vai trò then chốt bằng cách tạo ra một bản sao gần như chính xác của tiến trình đang gọi nó.13 Tiến trình mới này được gọi là tiến trình con, và nó kế thừa không gian địa chỉ bộ nhớ, các bộ mô tả tệp tin, và các thuộc tính khác từ tiến trình cha.16
Một điểm cải tiến quan trọng trong Linux là việc tối ưu hóa fork() bằng kỹ thuật Copy-on-Write (CoW).19 Ban đầu, khi
fork() được gọi, kernel không sao chép toàn bộ bộ nhớ vật lý của tiến trình cha. Thay vào đó, cả tiến trình cha và con đều trỏ đến cùng một vùng bộ nhớ vật lý. Các trang bộ nhớ này được đánh dấu là chỉ đọc. Việc sao chép thực sự chỉ xảy ra khi một trong hai tiến trình cố gắng ghi dữ liệu vào một trang bộ nhớ dùng chung.16 Kỹ thuật này giúp giảm đáng kể chi phí bộ nhớ và thời gian tạo tiến trình, đặc biệt khi
fork() được sử dụng để tạo một tiến trình mới chỉ với mục đích thực thi một chương trình khác ngay sau đó.
Sau khi tiến trình con được tạo bằng fork(), nó thường sử dụng một trong các hàm thuộc họ exec() để tải và thực thi một chương trình mới.13 Lệnh
exec() không tạo ra một tiến trình mới mà thay thế hoàn toàn hình ảnh của tiến trình hiện tại bằng mã và dữ liệu của chương trình mới.17 Nếu
exec() thành công, nó sẽ không bao giờ trả về, vì tiến trình ban đầu đã bị thay thế. Do đó, mô hình fork() tạo bản sao và sau đó exec() thay thế là một cách hiệu quả để khởi chạy một chương trình mới từ một tiến trình đang tồn tại, chẳng hạn như từ một shell.

2.2. Lời gọi hệ thống clone() linh hoạt

Trong nhân Linux, các lệnh gọi hệ thống như fork() và pthread_create() (được sử dụng để tạo luồng) thực chất đều được xây dựng dựa trên một lời gọi hệ thống nền tảng duy nhất là clone().18 Lệnh
clone() là một công cụ cực kỳ linh hoạt cho phép lập trình viên kiểm soát chi tiết những tài nguyên nào sẽ được chia sẻ giữa tiến trình cha và tiến trình con.
Thông qua việc sử dụng các cờ (flags) như CLONE_NEWPID (tạo một không gian tên PID mới) hoặc CLONE_PARENT (làm cho tiến trình con có cùng cha với tiến trình gọi clone), clone() có thể mô phỏng hành vi của fork() (sao chép gần như tất cả tài nguyên) hoặc tạo ra một luồng (chia sẻ không gian địa chỉ bộ nhớ và nhiều tài nguyên khác).22 Khả năng kiểm soát này cũng là nền tảng cho việc triển khai các công nghệ container hiện đại, nơi các tiến trình được "cô lập" trong các không gian tên (
namespaces) riêng biệt để tạo môi trường ảo hóa nhẹ.24

2.3. Lập trình Đa luồng với POSIX Threads (pthreads)

POSIX Threads, hay pthreads, là một API tiêu chuẩn hóa trong các hệ điều hành tương tự Unix để lập trình đa luồng. Việc sử dụng pthreads cho phép một tiến trình tận dụng các lợi thế của đa luồng, chẳng hạn như nâng cao hiệu suất trên các hệ thống đa lõi hoặc cải thiện khả năng phản hồi của ứng dụng.25 Thư viện cung cấp các hàm cốt lõi để tạo, quản lý và đồng bộ hóa các luồng một cách hiệu quả.12
Các hàm cơ bản nhất bao gồm:
pthread_create(): Hàm này được sử dụng để tạo một luồng mới. Nó nhận một con trỏ đến một biến pthread_t để lưu ID của luồng mới, các thuộc tính của luồng, một con trỏ hàm đến thủ tục mà luồng sẽ thực thi, và một đối số duy nhất cho hàm đó.25
pthread_join(): Hàm này cho phép một luồng đợi sự kết thúc của một luồng khác. Việc sử dụng pthread_join() là rất quan trọng để đảm bảo rằng tiến trình chính không kết thúc trước khi các luồng con của nó hoàn thành công việc, tránh các lỗi không mong muốn.27
pthread_exit(): Hàm này cho phép một luồng tự kết thúc một cách rõ ràng. Khi được gọi, nó sẽ chấm dứt luồng gọi mà không làm ảnh hưởng đến các luồng khác trong cùng một tiến trình.27

Bảng So sánh Hệ thống Lời gọi Tạo Tiến trình

Việc hiểu mối quan hệ giữa các lời gọi hệ thống này là chìa khóa để nắm bắt kiến trúc quản lý tiến trình của Linux. Bảng dưới đây tổng hợp các đặc điểm chính của chúng:
Tiêu chí
fork()
exec()
clone()
pthread_create()
Mục đích
Tạo một bản sao của tiến trình cha để tạo tiến trình con.
Thay thế chương trình hiện tại của một tiến trình bằng một chương trình mới.
Lời gọi hệ thống nền tảng để tạo các thực thể thực thi linh hoạt.
Tạo một luồng mới theo tiêu chuẩn POSIX.
Cơ chế
Sử dụng Copy-on-Write (CoW) để tạo bản sao không gian địa chỉ bộ nhớ.
Tải một binary mới vào không gian bộ nhớ hiện có của tiến trình.
Tùy chỉnh việc chia sẻ tài nguyên thông qua các cờ.
Sử dụng clone() với các cờ chia sẻ bộ nhớ và tài nguyên.
Chia sẻ tài nguyên
Ban đầu chia sẻ, nhưng được sao chép khi ghi.
Không chia sẻ; thay thế hoàn toàn hình ảnh tiến trình.
Có thể chia sẻ hoặc sao chép tùy theo cờ.
Chia sẻ không gian bộ nhớ, tệp tin, và các tài nguyên khác.
PID
Tiến trình con nhận một PID mới, duy nhất.
Không thay đổi PID của tiến trình.
Có thể tạo PID mới hoặc chia sẻ PID với tiến trình cha.
Luồng nhận một ID luồng duy nhất, nhưng chia sẻ PID của tiến trình cha.
Lời gọi nền tảng
Sử dụng clone() với các cờ sao chép bộ nhớ và tài nguyên.
Là một lời gọi hệ thống độc lập.
Lời gọi hệ thống trực tiếp mà fork() và pthread_create() sử dụng.
Là một hàm thư viện chuẩn, được triển khai dựa trên clone().


3. Cơ chế Lập lịch Tiến trình (Process Scheduling)


3.1. Các Chính sách Lập lịch trong Linux

Bộ lập lịch của Linux kernel chịu trách nhiệm quyết định tiến trình nào sẽ được cấp CPU để thực thi tại một thời điểm nhất định.29 Linux cung cấp một số chính sách lập lịch khác nhau, mỗi chính sách được tối ưu hóa cho các loại tác vụ cụ thể.30 Các chính sách này bao gồm:
SCHED_NORMAL (hay SCHED_OTHER): Đây là chính sách mặc định, được sử dụng cho hầu hết các tác vụ thông thường. Thuật toán chính đằng sau chính sách này là Bộ lập lịch Hoàn toàn Công bằng (Completely Fair Scheduler - CFS).30
SCHED_BATCH: Chính sách này dành cho các tác vụ không quan trọng về thời gian, chạy ngầm, được tối ưu hóa để tăng thông lượng hệ thống. Các tác vụ này có thể chạy với mức ưu tiên thấp hơn để giảm thiểu ảnh hưởng đến các tác vụ tương tác khác.30
SCHED_IDLE: Chính sách này được sử dụng cho các tác vụ nhàn rỗi, có mức ưu tiên cực thấp. Chúng chỉ chạy khi hệ thống không còn tác vụ nào khác để thực thi.30
Các chính sách Thời gian Thực: Linux cũng hỗ trợ lập lịch thời gian thực với các chính sách như SCHED_FIFO (First-In, First-Out) và SCHED_RR (Round-Robin), dành cho các ứng dụng có yêu cầu thời gian nghiêm ngặt, nơi sự chậm trễ có thể gây ra hậu quả nghiêm trọng.30

3.2. CFS: Bộ lập lịch Hoàn toàn Công bằng

Completely Fair Scheduler (CFS) là bộ lập lịch mặc định trong Linux kernel kể từ phiên bản 2.6.23.29 CFS được thiết kế để đảm bảo rằng tất cả các tiến trình đều nhận được một phần thời gian xử lý công bằng, mô phỏng một CPU lý tưởng, nơi tất cả các tác vụ chạy song song với tốc độ bằng nhau.30
Nguyên tắc hoạt động cốt lõi của CFS dựa trên khái niệm thời gian chạy ảo (vruntime).30
vruntime là thước đo thời gian mà một tiến trình đã chạy trên CPU. Bộ lập lịch CFS luôn chọn tiến trình có vruntime thấp nhất để thực thi tiếp theo. Điều này đảm bảo rằng các tiến trình bị "đói" CPU nhất sẽ luôn được ưu tiên, từ đó duy trì sự công bằng giữa tất cả các tác vụ có thể chạy.30 Khi một tiến trình được cấp CPU,
vruntime của nó sẽ tăng lên, và nó sẽ dần di chuyển sang phải trong cấu trúc dữ liệu của bộ lập lịch, nhường chỗ cho các tiến trình khác có vruntime thấp hơn.32
Để quản lý và chọn tiến trình một cách hiệu quả, CFS sử dụng cấu trúc dữ liệu cây đỏ-đen (Red-Black Tree) thay vì các hàng đợi truyền thống.30 Cây đỏ-đen là một cây tìm kiếm nhị phân tự cân bằng, cho phép CFS lưu trữ tất cả các tác vụ có thể chạy và sắp xếp chúng theo thứ tự tăng dần của
vruntime một cách nhanh chóng.30 Điều này giúp bộ lập lịch có thể tìm thấy tác vụ "đói" CPU nhất (nút ngoài cùng bên trái của cây) chỉ trong thời gian
O(logn), nơi n là số lượng tác vụ, bất kể số lượng tiến trình là bao nhiêu.32
Một khía cạnh tinh tế của CFS là cách nó xử lý mức độ ưu tiên của tiến trình, được thể hiện qua giá trị nice. Giá trị nice không trực tiếp xác định thứ tự ưu tiên, mà hoạt động như một "hệ số suy giảm" (decay factor) ảnh hưởng đến tốc độ tăng của vruntime.32 Một tác vụ có giá trị
nice thấp (tức là ưu tiên cao hơn) sẽ có vruntime tăng chậm hơn, giúp nó duy trì vị trí ở phía bên trái của cây và được chọn để thực thi thường xuyên hơn so với các tác vụ có giá trị nice cao.32

4. Giao tiếp giữa các Tiến trình (Inter-Process Communication - IPC)


4.1. Tổng quan và các mô hình IPC cơ bản

Trong một hệ thống đa nhiệm, việc các tiến trình cần trao đổi thông tin và đồng bộ hóa hoạt động là một yêu cầu tất yếu. Giao tiếp giữa các tiến trình (IPC) là tập hợp các cơ chế và kỹ thuật cho phép điều này.34 Các mô hình IPC có thể được phân loại thành hai nhóm chính:
Message Passing (Truyền tin) và Shared Memory (Bộ nhớ chia sẻ).35

4.2. Phân tích các cơ chế IPC phổ biến

Pipes (Đường ống): Là một cơ chế truyền tin đơn giản, cho phép giao tiếp một chiều giữa các tiến trình có quan hệ cha-con.34 Dữ liệu được ghi vào một đầu của đường ống và được đọc từ đầu kia.
Named Pipe (FIFO - First-In, First-Out) là một dạng mở rộng của đường ống, cho phép các tiến trình không liên quan có thể giao tiếp với nhau thông qua một tệp tin đặc biệt trong hệ thống tệp.34
Message Queues (Hàng đợi tin nhắn): Cho phép các tiến trình gửi và nhận các gói dữ liệu có cấu trúc, được gọi là tin nhắn.34 Mỗi tin nhắn có thể được gán một mức ưu tiên, và các tin nhắn được lưu trữ trong một hàng đợi được quản lý bởi kernel. Các tiến trình có thể truy cập hàng đợi này thông qua một ID duy nhất.37
Shared Memory (Bộ nhớ chia sẻ): Đây là một trong những phương thức IPC nhanh nhất. Nó cho phép các tiến trình chia sẻ một vùng bộ nhớ chung. Bằng cách ánh xạ cùng một vùng bộ nhớ vật lý vào không gian địa chỉ của nhiều tiến trình, dữ liệu có thể được trao đổi mà không cần sao chép, loại bỏ chi phí hệ thống.34 Tuy nhiên, vì các tiến trình có thể truy cập và sửa đổi dữ liệu đồng thời, mô hình này đòi hỏi phải có các cơ chế đồng bộ hóa để tránh tình trạng xung đột và đảm bảo tính toàn vẹn của dữ liệu.39

4.3. Các cơ chế Đồng bộ hóa: Mutex và Semaphore

Để quản lý quyền truy cập vào các tài nguyên dùng chung và tránh xung đột dữ liệu, các cơ chế đồng bộ hóa như mutex và semaphore là không thể thiếu.40
Semaphore: Về cơ bản, một semaphore là một biến đếm được đồng bộ hóa, được sử dụng để quản lý quyền truy cập vào một tập hợp các tài nguyên. Nó cho phép một số lượng nhất định các luồng hoặc tiến trình truy cập vào tài nguyên đồng thời.40 Ví dụ, nếu có 4 tài nguyên giống hệt nhau,
semaphore có thể được khởi tạo với giá trị là 4. Mỗi khi một tiến trình yêu cầu tài nguyên, giá trị semaphore sẽ giảm đi 1. Khi một tiến trình giải phóng tài nguyên, giá trị đó sẽ tăng lên.40
Mutex (Mutual Exclusion): Mutex là một cơ chế khóa nhị phân, được thiết kế để đảm bảo chỉ có một luồng duy nhất được phép truy cập vào một vùng mã quan trọng (critical section) tại một thời điểm.40
Mutex có thể được ví như một chiếc chìa khóa duy nhất cho một tài nguyên. Bất kỳ luồng nào muốn truy cập vào tài nguyên đó đều phải lấy được chìa khóa, và sau khi sử dụng xong, nó phải trả lại.40
Điểm khác biệt tinh tế nhưng quan trọng giữa hai cơ chế này là quyền sở hữu (ownership).40 Một
mutex phải được giải phóng bởi chính luồng đã khóa nó. Nếu một luồng khác cố gắng giải phóng một mutex, đó là một hành vi không xác định. Ngược lại, một semaphore không có khái niệm quyền sở hữu; một luồng có thể giải phóng một semaphore mà nó không hề khóa.40

Bảng So Sánh Mutex và Semaphore

Tiêu chí
Mutex
Semaphore
Mục đích
Đảm bảo độc quyền truy cập vào một tài nguyên hoặc vùng mã.
Kiểm soát quyền truy cập vào một nhóm tài nguyên, cho phép số lượng giới hạn truy cập đồng thời.
Bản chất
Là một khóa nhị phân, có hai trạng thái: đã khóa hoặc đã mở khóa.
Là một biến đếm được đồng bộ hóa.
Quyền sở hữu
Có quyền sở hữu. Luồng khóa mutex phải là luồng duy nhất có thể mở khóa nó.
Không có quyền sở hữu. Bất kỳ luồng nào cũng có thể giải phóng một semaphore.
Khả năng đồng bộ hóa
Chặn các luồng khác khi một luồng đã vào vùng mã quan trọng.
Tín hiệu cho các luồng rằng một tài nguyên đã sẵn sàng hoặc đã được giải phóng.
Lợi thế chính
Đảm bảo sự toàn vẹn của dữ liệu một cách chặt chẽ.
Linh hoạt hơn trong các kịch bản cần quản lý một nhóm tài nguyên chung.


5. Công cụ và Kỹ thuật Quản lý Thực tiễn


5.1. Giám sát Tiến trình với các công cụ dòng lệnh

Các quản trị viên hệ thống và nhà phát triển thường sử dụng các công cụ dòng lệnh để giám sát và chẩn đoán hiệu suất của hệ thống.
ps (process status): Cung cấp một "ảnh chụp nhanh" (snapshot) các tiến trình đang hoạt động tại thời điểm lệnh được gọi.42 Lệnh này rất hữu ích khi bạn cần xem nhanh trạng thái của một hoặc nhiều tiến trình cụ thể mà không cần cập nhật liên tục. Ví dụ,
ps aux sẽ liệt kê tất cả các tiến trình đang chạy trên hệ thống cùng với thông tin về việc sử dụng CPU và bộ nhớ của chúng.45
top (table of processes): Cung cấp một giao diện tương tác và cập nhật theo thời gian thực, hiển thị danh sách các tiến trình được sắp xếp theo mức độ tiêu thụ tài nguyên.42
top cho phép người dùng theo dõi liên tục các tiến trình đang chiếm nhiều tài nguyên nhất và thực hiện các hành động trực tiếp như kill hoặc renice ngay trong giao diện.45
htop: Là một phiên bản cải tiến của top, cung cấp một giao diện thân thiện và trực quan hơn nhiều.47
htop cho phép cuộn danh sách tiến trình theo chiều dọc và ngang, hỗ trợ chuột, và hiển thị các tiến trình dưới dạng cây, giúp dễ dàng nhận biết mối quan hệ cha-con.47

5.2. Điều khiển Tiến trình và Độ ưu tiên

Gửi tín hiệu (kill, pkill, pgrep):
kill: Lệnh này được sử dụng để gửi một tín hiệu đến một tiến trình bằng ID của nó (PID).50 Mặc định,
kill gửi tín hiệu SIGTERM (số 15), yêu cầu tiến trình tự kết thúc một cách an toàn, cho phép nó dọn dẹp tài nguyên trước khi thoát.52
pkill/pgrep: Đây là các công cụ tiện lợi khi bạn không biết PID của tiến trình. pgrep sẽ tìm kiếm và trả về PID của các tiến trình có tên phù hợp với mẫu đã cho, trong khi pkill sẽ gửi tín hiệu trực tiếp đến các tiến trình đó bằng tên của chúng.51
SIGTERM vs. SIGKILL: Sự khác biệt giữa SIGTERM (15) và SIGKILL (9) rất quan trọng trong khắc phục sự cố. SIGTERM có thể bị một tiến trình bỏ qua, nhưng SIGKILL sẽ chấm dứt tiến trình ngay lập tức và không thể bị chặn hay bỏ qua.52
SIGKILL chỉ nên được sử dụng khi SIGTERM không có tác dụng.
Điều chỉnh độ ưu tiên (nice, renice):
nice: Dùng để khởi động một tiến trình mới với một giá trị ưu tiên (nice value) cụ thể.54 Giá trị
nice của một tiến trình nằm trong khoảng từ -20 đến 19, với giá trị càng thấp (âm) thì độ ưu tiên càng cao.30
renice: Cho phép bạn thay đổi giá trị nice của một tiến trình đang chạy.54 Một điểm quan trọng là chỉ người dùng
superuser (root) mới có quyền giảm giá trị nice (tức là tăng độ ưu tiên) của một tiến trình.56

5.3. Quản lý Tài nguyên với cgroups (Control Groups)

cgroups (control groups) là một tính năng mạnh mẽ của Linux kernel cho phép nhóm các tiến trình lại với nhau để quản lý, giới hạn và cô lập việc sử dụng các tài nguyên hệ thống như CPU, bộ nhớ, và I/O.24
cgroups là nền tảng cốt lõi của các công nghệ ảo hóa cấp hệ điều hành hiện đại như container (Docker, Kubernetes).24
Một cải tiến kiến trúc quan trọng là sự chuyển đổi từ cgroups v1 sang cgroups v2.60
cgroups v1 sử dụng nhiều hệ thống phân cấp riêng biệt cho mỗi loại tài nguyên, dẫn đến sự phức tạp và khó khăn trong việc phối hợp giữa các bộ điều khiển tài nguyên khác nhau.62 Ngược lại,
cgroups v2 cung cấp một hệ thống phân cấp duy nhất, nơi tất cả các bộ điều khiển tài nguyên được gắn kết, giúp việc quản lý trở nên nhất quán và hiệu quả hơn.60 Theo mặc định, các bản phân phối Linux hiện đại thường đã kích hoạt
cgroups v2.62

Bảng So Sánh Các Công cụ Giám sát Tiến trình

Tiêu chí
ps
top
htop
Tính năng
Ảnh chụp nhanh các tiến trình. Hữu ích cho việc kiểm tra nhanh và scripting.
Giao diện tương tác hiển thị theo thời gian thực. Sắp xếp theo mức độ sử dụng tài nguyên.
Giao diện tương tác, thân thiện hơn với người dùng. Hỗ trợ chuột và hiển thị cây tiến trình.
Thời gian thực
Không. Chỉ hiển thị dữ liệu tại thời điểm lệnh được gọi.
Có. Tự động cập nhật dữ liệu liên tục.
Có. Tự động cập nhật dữ liệu liên tục với các tùy chọn tùy chỉnh.
Giao diện
Dòng lệnh đơn giản, đầu ra dạng bảng.
Dạng bảng trên màn hình, có thể tương tác.
Dạng bảng màu sắc, trực quan, dễ đọc, có thể cuộn.
Khả năng quản lý
Không thể quản lý trực tiếp. Cần kết hợp với các lệnh khác như kill hoặc renice.
Cho phép kill và renice tiến trình trực tiếp trong giao diện.
Cho phép kill, renice và các hành động khác dễ dàng hơn nhiều với phím chức năng.
Độ phức tạp
Thấp, dễ sử dụng cho các tác vụ đơn giản.
Trung bình, đòi hỏi người dùng phải làm quen với các phím tắt.
Trung bình-Thấp, dễ dàng hơn top nhờ giao diện trực quan và các phím tắt được hiển thị.


6. Kịch bản Khắc phục sự cố và Ứng dụng nâng cao


6.1. Chẩn đoán và xử lý sự cố tiến trình

Xử lý tiến trình bị treo: Để xử lý một chương trình không phản hồi, người dùng có thể sử dụng ps hoặc top để tìm PID của nó.45 Sau đó, dùng lệnh
kill <PID> để gửi tín hiệu SIGTERM, yêu cầu chương trình kết thúc một cách an toàn.52 Nếu tiến trình vẫn không phản hồi,
kill -9 <PID> sẽ gửi tín hiệu SIGKILL, buộc nó phải chấm dứt ngay lập tức.52
Dọn dẹp tiến trình Zombie: Zombie process là một vấn đề phổ biến nhưng thường bị hiểu lầm. Chúng không tiêu tốn tài nguyên CPU nhưng là dấu hiệu của một tiến trình cha không xử lý đúng cách trạng thái kết thúc của tiến trình con.8 Cách duy nhất để xóa một tiến trình zombie là khiến tiến trình cha của nó gọi
wait() để thu thập trạng thái thoát của tiến trình con, có thể thực hiện bằng cách gửi tín hiệu SIGCHLD đến tiến trình cha.8 Nếu cách đó không hiệu quả, giải pháp cuối cùng là kết thúc tiến trình cha, điều này sẽ làm cho các tiến trình zombie trở thành "trẻ mồ côi" và được tiến trình
init (PID 1) tự động dọn dẹp.8
Phân tích nâng cao: Đối với các vấn đề phức tạp hơn, các công cụ như strace có thể được sử dụng để theo dõi các lệnh gọi hệ thống mà một tiến trình thực hiện, giúp chẩn đoán các tiến trình bị treo khi đang chờ một lệnh gọi chặn.64
gdb (GNU Debugger) là một công cụ mạnh mẽ khác để phân tích sâu hơn các vấn đề trong không gian người dùng bằng cách xem xét ngăn xếp cuộc gọi của ứng dụng.64

7. Kết luận và Triển vọng Tương lai

Báo cáo này đã cung cấp một cái nhìn toàn diện về quản lý tiến trình và luồng trong hệ điều hành Linux, từ nền tảng lý thuyết cho đến các ứng dụng thực tiễn. Việc hiểu rõ sự khác biệt giữa tiến trình và luồng, cũng như cách kernel Linux xử lý chúng thông qua khái niệm "tác vụ" và cấu trúc task_struct, là rất quan trọng. Các cơ chế tạo tiến trình và luồng như fork()-exec() và clone() đã được tối ưu hóa đáng kể bằng kỹ thuật Copy-on-Write và đóng vai trò nền tảng trong kiến trúc hệ thống.
Cơ chế lập lịch mặc định của Linux, Completely Fair Scheduler (CFS), đại diện cho một bước tiến vượt bậc trong việc phân bổ tài nguyên CPU một cách công bằng. Bằng cách sử dụng red-black tree và khái niệm vruntime, CFS đảm bảo rằng tất cả các tác vụ đều nhận được một phần thời gian xử lý xứng đáng, ngay cả khi chúng có các giá trị nice khác nhau.
Các cơ chế giao tiếp giữa các tiến trình (IPC) như pipe, message queue và shared memory cung cấp các phương tiện đa dạng để các tiến trình hợp tác. Tương tự, việc nắm vững các cơ chế đồng bộ hóa như mutex và semaphore là cần thiết để đảm bảo tính toàn vẹn của dữ liệu trong môi trường đa luồng. Cuối cùng, các công cụ dòng lệnh như ps, top, htop và các lệnh điều khiển như kill, pkill, nice và renice là những vũ khí không thể thiếu đối với mọi quản trị viên hệ thống hoặc nhà phát triển.
Nhìn về phía trước, sự phát triển liên tục của Linux kernel, đặc biệt là các cải tiến trong cgroups v2, tiếp tục củng cố vai trò của nó như một nền tảng mạnh mẽ và hiệu quả cho các ứng dụng hiện đại. Việc hiểu sâu sắc các nguyên lý này không chỉ giúp tối ưu hóa hiệu suất mà còn là chìa khóa để làm chủ các công nghệ tiên tiến như container và điện toán đám mây.
Works cited
Sự khác nhau giữa Process và Thread - techmaster3, accessed August 24, 2025, https://techmaster.vn/posts/33604/su-khac-nhau-giua-process-va-thread
Processes vs Threads - Viblo, accessed August 24, 2025, https://viblo.asia/p/processes-vs-threads-naQZR7Xvlvx
Threads vs. Processes: How They Work Within Your Program, accessed August 24, 2025, https://www.backblaze.com/blog/whats-the-diff-programs-processes-and-threads/
Thread in Operating System - GeeksforGeeks, accessed August 24, 2025, https://www.geeksforgeeks.org/operating-systems/thread-in-operating-system/
Tổng quan về hệ điều hành thời gian thực RTOS - Khuê Nguyễn Creator, accessed August 24, 2025, https://khuenguyencreator.com/tong-quan-ve-he-dieu-hanh-thoi-gian-thuc-rtos/
HỆ ĐIỀU HÀNH LINUX (Quản lý tiến trình) - CTU, accessed August 24, 2025, https://www.cit.ctu.edu.vn/~dtnghi/linux/6-quan_ly_tien_trinh.pdf
Bài 3: XỬ LÝ TIẾN TRÌNH TRONG LINUX - Operating System, HUTECH, accessed August 24, 2025, https://hutechos.weebly.com/uploads/1/6/9/3/16936172/bai_3.pdf
Linux: Terminating a Zombie Process in Linux Environments | Dell US, accessed August 24, 2025, https://www.dell.com/support/kbdoc/en-us/000019108/terminating-a-zombie-process-in-linux-environments
Task vs. Process in Linux | Pure Storage Blog, accessed August 24, 2025, https://blog.purestorage.com/purely-technical/task-vs-process-in-linux/
Well, yes, the difference between a "process" and a "thread" under Linux is that... | Hacker News, accessed August 24, 2025, https://news.ycombinator.com/item?id=43648848
Linux kernel threads and processes management : task_struct ..., accessed August 24, 2025, https://cylab.be/blog/347/linux-kernel-threads-and-processes-management-task-struct
Kernel task_struct | Alex XU, accessed August 24, 2025, https://alex-xjk.github.io/post/taskstruct/
Quản lý tiến trình trong Unix/Linux - Stringee, accessed August 24, 2025, https://stringee.com/vi/blog/post/quan-ly-tien-trinh-trong-unix-linux
Quản lý Process - Viblo, accessed August 24, 2025, https://viblo.asia/p/quan-ly-process-bJzKmovXl9N
The fork() System Call - Csl.mtu.edu, accessed August 24, 2025, https://www.csl.mtu.edu/cs4411.ck/www/NOTES/process/fork/create.html
Fork System Call in Operating System - GeeksforGeeks, accessed August 24, 2025, https://www.geeksforgeeks.org/operating-systems/fork-system-call-in-operating-system/
The fork-exec idiom in Linux - Educative.io, accessed August 24, 2025, https://www.educative.io/blog/fork-exec-linux
4 Fork and Exec - Computer Science from the Bottom Up, accessed August 24, 2025, https://bottomupcs.com/ch05s04.html
What is copy-on-write (CoW)? How does CoW optimize memory usage? - Lenovo, accessed August 24, 2025, https://www.lenovo.com/us/en/glossary/what-is-cow/
Copy-on-write - Wikipedia, accessed August 24, 2025, https://en.wikipedia.org/wiki/Copy-on-write
Fork vs Clone on 2.6 Kernel Linux - Unix & Linux Stack Exchange, accessed August 24, 2025, https://unix.stackexchange.com/questions/199686/fork-vs-clone-on-2-6-kernel-linux
linux - The difference between fork(), vfork(), exec() and clone() - Stack Overflow, accessed August 24, 2025, https://stackoverflow.com/questions/4856255/the-difference-between-fork-vfork-exec-and-clone
clone() — Create a child process - IBM, accessed August 24, 2025, https://www.ibm.com/docs/en/zos/3.1.0?topic=functions-clone-create-child-process
cgroups - Wikipedia, accessed August 24, 2025, https://en.wikipedia.org/wiki/Cgroups
Linux Tutorial: POSIX Threads, accessed August 24, 2025, https://www.cs.cmu.edu/afs/cs/academic/class/15492-f07/www/pthreads.html
POSIX Threads in OS - Tutorialspoint, accessed August 24, 2025, https://www.tutorialspoint.com/posix-threads-in-os
Thread Management Functions in C - GeeksforGeeks, accessed August 24, 2025, https://www.geeksforgeeks.org/thread-functions-in-c-c/
pthread_join() — Wait for a thread to end - IBM, accessed August 24, 2025, https://www.ibm.com/docs/en/zos/2.4.0?topic=functions-pthread-join-wait-thread-end
Linux | PDF - Scribd, accessed August 24, 2025, https://www.scribd.com/document/887255952/Linux
Linux kernel schedulers - Real-time Ubuntu documentation, accessed August 24, 2025, https://documentation.ubuntu.com/real-time/latest/explanation/schedulers/
Completely fair Scheduler (CFS) and Brain Fuck Scheduler (BFS) - GeeksforGeeks, accessed August 24, 2025, https://www.geeksforgeeks.org/operating-systems/completely-fair-scheduler-cfs-and-brain-fuck-scheduler-bfs/
Inside the Linux 2.6 Completely Fair Scheduler - IBM Developer, accessed August 24, 2025, https://developer.ibm.com/tutorials/l-completely-fair-scheduler/
OS Linux - Scheduling in 3.x Kernels, accessed August 24, 2025, https://gcallah.github.io/OperatingSystems/LinuxScheduling.pdf
What Is Inter-Process Communication In Linux? - Scaler Topics, accessed August 24, 2025, https://www.scaler.com/topics/ipc-in-linux/
Inter Process Communication (IPC) - GeeksforGeeks, accessed August 24, 2025, https://www.geeksforgeeks.org/operating-systems/inter-process-communication-ipc/
GIAO TIẾP GIỮA CÁC TIẾN TRÌNH TRONG LINUX, accessed August 24, 2025, https://hutechos.weebly.com/uploads/1/6/9/3/16936172/bai_4.pdf
sysvipc(7) - Linux manual page - man7.org, accessed August 24, 2025, https://man7.org/linux/man-pages/man7/svipc.7.html
Lệnh ipcs trong Linux - TIDADIGI, accessed August 24, 2025, https://tidadigi.com/linux-commands/ipcs-command-in-linux/
Beej's Guide to Interprocess Communication, accessed August 24, 2025, https://beej.us/guide/bgipc/html/
c - pthreads mutex vs semaphore - Stack Overflow, accessed August 24, 2025, https://stackoverflow.com/questions/2065747/pthreads-mutex-vs-semaphore
Is there a reason to use a mutex over a binary_semaphore ? : r/cpp - Reddit, accessed August 24, 2025, https://www.reddit.com/r/cpp/comments/1lcznhy/is_there_a_reason_to_use_a_mutex_over_a_binary/
Tìm hiểu về Process trong Linux - Bizfly Cloud, accessed August 24, 2025, https://bizflycloud.vn/tin-tuc/tim-hieu-ve-process-trong-linux-20210430234059408.htm
What is the difference between ps and top command? - Unix & Linux Stack Exchange, accessed August 24, 2025, https://unix.stackexchange.com/questions/62176/what-is-the-difference-between-ps-and-top-command
Chapter 24. System Monitoring Tools | Deployment Guide | Red Hat Enterprise Linux | 6, accessed August 24, 2025, https://docs.redhat.com/en/documentation/red_hat_enterprise_linux/6/html/deployment_guide/ch-system_monitoring_tools
Hướng dẫn quản lý tiến trình đang hoạt động trên Linux, accessed August 24, 2025, https://helpdesk.inet.vn/knowledgebase/huong-dan-quan-ly-tien-trinh-dang-hoat-dong-tren-linux
Tổng hợp 30 câu lệnh quản trị hệ thống trong Linux cần phải nhớ - LANIT, accessed August 24, 2025, https://lanit.com.vn/tong-hop-cau-lenh-quan-tri-he-thong-trong-linux.html
htop(1) - Linux manual page - man7.org, accessed August 24, 2025, https://man7.org/linux/man-pages/man1/pcp-htop.1.html
htop Command: Tutorial & Examples - CleverUptime, accessed August 24, 2025, https://cleveruptime.com/docs/commands/htop
Giám sát tiến trình máy chủ Linux bằng HTOP - Helpdesk iNET, accessed August 24, 2025, https://helpdesk.inet.vn/blog/giam-sat-tien-trinh-may-chu-linux-bang-htop
Quản lý các tiến trình trong Linux - Admin Viet Nam, accessed August 24, 2025, https://adminvietnam.org/quan-ly-cac-tien-trinh-trong-linux/4093/
Kill process linux và 4 vấn đề liên quan - Knowledge Base, accessed August 24, 2025, https://kb.pavietnam.vn/kill-process-linux-va-4-van-de-lien-quan.html
Cách chấm dứt các quá trình không phản hồi trong Linux với kill và ..., accessed August 24, 2025, https://funix.edu.vn/chia-se-kien-thuc/cach-cham-dut-cac-qua-trinh-khong-phan-hoi-trong-linux-voi-kill-va-pkill/
Cách kill các chương trình không phản hồi trong Linux ..., accessed August 24, 2025, https://quantrimang.com/cong-nghe/cach-kill-cac-chuong-trinh-khong-phan-hoi-trong-linux-163718
www.liquidweb.com, accessed August 24, 2025, https://www.liquidweb.com/blog/prioritize-processes-with-the-linux-nice-and-renice-commands/#:~:text=The%20nice%20command%20can%20be,less%20than%20they%20used%20to.
Nice and Renice Command in Linux with Examples - GeeksforGeeks, accessed August 24, 2025, https://www.geeksforgeeks.org/linux-unix/nice-and-renice-command-in-linux-with-examples/
Cách thay đổi mức độ ưu tiên của quy trình trong Linux với nice và renice - FUNiX, accessed August 24, 2025, https://funix.edu.vn/chia-se-kien-thuc/cach-thay-doi-muc-do-uu-tien-cua-quy-trinh-trong-linux-voi-nice-va-renice/
Linux commands: How to manipulate process priority - Red Hat, accessed August 24, 2025, https://www.redhat.com/en/blog/manipulate-process-priority
Introduction to Control Groups · Linux Inside - 0xax, accessed August 24, 2025, https://0xax.gitbooks.io/linux-insides/content/Cgroups/linux-cgroups-1.html
Linux Virtualization : Resource throttling using cgroups - GeeksforGeeks, accessed August 24, 2025, https://www.geeksforgeeks.org/linux-unix/linux-virtualization-resource-throttling-using-cgroups/
cgroups(7) - Linux manual page - man7.org, accessed August 24, 2025, https://man7.org/linux/man-pages/man7/cgroups.7.html
cgroup v1 to v2 Migration in Kubernetes - Chkk, accessed August 24, 2025, https://www.chkk.io/blog/cgroup-v1-to-v2-migration-in-kubernetes
About Control Groups - Oracle Help Center, accessed August 24, 2025, https://docs.oracle.com/en/operating-systems/oracle-linux/9/systemd/ControlGroups.html
Best way to kill Zombie and D state processes in linux - Server Fault, accessed August 24, 2025, https://serverfault.com/questions/250294/best-way-to-kill-zombie-and-d-state-processes-in-linux
Troubleshooting a stuck process - Josh Mcguigan, accessed August 24, 2025, https://www.joshmcguigan.com/blog/troubleshooting-stuck-process/
