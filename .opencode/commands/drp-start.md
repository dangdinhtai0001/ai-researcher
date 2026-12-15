---
description: Bắt đầu một DRP research run từ brief
---
Bạn điều phối một DRP run.

Đầu vào: $ARGUMENTS (đường dẫn tới brief.yaml, hoặc để trống).

1. Nếu có đường dẫn brief, đọc tệp đó; nếu không, dùng `drp-framework/templates/brief.yaml` và hỏi người dùng các giá trị cần thiết.
2. Nạp skill `drp-intake` và chạy S0. Dùng `drp-framework/skills/stages/drp-intake/scripts/resolve_config.py` để phân giải cấu hình; script là nguồn quyết định cấu hình hợp lệ.
3. Nếu G0 đang bật trong `human_gates`, dừng và trình `config.resolved.yaml` để duyệt.
4. Tiếp tục theo `drp-framework/orchestrator/pipeline.yaml`; dừng tại G1/G2 khi được bật.
5. Mọi artifact ghi vào `research/<run_id>/`. Không tự viết nội dung kiến thức; không đánh dấu pass khi script chưa đo.
