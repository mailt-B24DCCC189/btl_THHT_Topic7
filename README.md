# BÁO CÁO BÀI TẬP LỚN: TÍCH HỢP HỆ THỐNG
## CHỦ ĐỀ 07: TÍCH HỢP THEO MÔ HÌNH MESSAGE QUEUE VÀ PUBLISH/SUBSCRIBE SỬ DỤNG RABBITMQ

- **Môn học:** Tích hợp hệ thống
- **Chủ đề 07:** Tích hợp theo mô hình Message Queue và Publish/Subscribe
- **Thư mục dự án:** thư mục gốc của repo (nơi có `requirements.txt`). Các lệnh bên dưới chạy từ thư mục này.
- **Môi trường thực tế:** Windows (PowerShell), RabbitMQ Server bản cài trên Windows (bật plugin `rabbitmq_management`), Python 3 (`.venv`), thư viện `pika==1.3.2`.

---

## I. Môi trường & Cấu hình Thực tế

### 1. Thông tin Node RabbitMQ Server & Broker
- **Phiên bản Broker:** xem ở góc trên trang Overview của Management UI (RabbitMQ và Erlang/OTP).
- **Cổng giao tiếp AMQP:** `5672` (Credential: `guest` / `guest`).
- **Management Plugin UI:** `http://localhost:15672` (Đã kích hoạt `rabbitmq_management`).
- **Lưu ý vận hành trên Windows:**
  Khi khởi động qua Windows Service có thể xảy ra lệch file cookie Erlang giữa thư mục cá nhân người dùng (`%USERPROFILE%\.erlang.cookie`) và môi trường dịch vụ hệ thống (`C:\Windows\System32\config\systemprofile\.erlang.cookie`). Để đảm bảo broker hoạt động chuẩn xác, có thể khởi động RabbitMQ trực tiếp dưới phiên user hiện tại bằng lệnh:
  ```powershell
  & "C:\Program Files\RabbitMQ Server\rabbitmq_server-<phiên-bản>\sbin\rabbitmq-server.bat"
  ```
  Giữ cửa sổ terminal này mở trong suốt quá trình chạy thử nghiệm.

### 2. Môi trường Python & Thư viện
- Dự án sử dụng môi trường ảo `.venv` (`python -m venv .venv`).
- Với Python cài từ python.org trên Windows, lệnh chạy Python trong môi trường ảo là `.\.venv\Scripts\python.exe` (Python của MSYS2 dùng `.\.venv\bin\python.exe`; Linux/macOS dùng `.venv/bin/python`).
- Nếu RabbitMQ đã chạy nhưng không vào được `http://localhost:15672`, bật plugin quản trị bằng PowerShell chạy quyền Administrator: `rabbitmq-plugins.bat enable rabbitmq_management`, sau đó `Restart-Service RabbitMQ`.
- Thư viện giao tiếp RabbitMQ AMQP: `pika==1.3.2` được cài đặt từ `requirements.txt`.

---

## II. Tổng quan Bài toán & Kiến thức Nền tảng Tích hợp

### 1. Đặt vấn đề Bài toán Tích hợp
Trong kiến trúc phần mềm đại học, khi một sinh viên hoàn tất thủ tục nhập học tại hệ thống Quản lý Đào tạo (**AcademicSystem**), sự kiện trung tâm `student.enrolled` phát sinh cần được truyền tới nhiều phân hệ và dịch vụ phụ thuộc:
- **Finance (Tài chính):** Tạo tài khoản công nợ & hóa đơn học phí.
- **Notification (Thông báo):** Gửi email thông báo nhập học & cấp tài khoản Portal/Email.
- **Analytics (Phân tích & Báo cáo):** Cập nhật chỉ số KPI & báo cáo thống kê tuyển sinh.
- **Audit (Kiểm toán hệ thống):** Ghi nhật ký kiểm toán độc lập (Audit Log).

Nếu sử dụng kết nối đồng bộ trực tiếp (HTTP REST direct call), hệ thống Đào tạo sẽ gặp rủi ro phụ thuộc chặt chẽ (tight coupling), nghẽn mạng khi số lượng sinh viên tăng đột biến, hoặc mất dữ liệu khi dịch vụ đích gặp sự cố.

### 2. So sánh 2 Mô hình Tích hợp Bất đồng bộ với RabbitMQ

| Tiêu chí | Message Queue (Work Queue / Competing Consumers) | Publish / Subscribe (Fanout Exchange) |
| :--- | :--- | :--- |
| **Mục đích** | Chia tải công việc (Load Balancing) giữa các Worker xử lý cùng 1 loại nhiệm vụ. | Phát tán sự kiện (Broadcasting / Event Notification) tới nhiều hệ thống độc lập. |
| **Đơn vị nhận tin** | **Chỉ 1 Worker duy nhất** nhận được tin nhắn trong hàng đợi. | **Tất cả các Subscriber** có Queue liên kết (bind) đều nhận được bản sao tin nhắn. |
| **Độ phụ thuộc (Coupling)** | Các Worker độc lập nhưng xử lý chung 1 Queue công việc (`q.finance.student_enrolled`). | Hoàn toàn bất đồng bộ và hủy phụ thuộc (Decoupled). Publisher không biết ai đang lắng nghe. |
| **Mở rộng hệ thống** | Thêm Worker giúp tăng tốc độ xử lý hàng đợi. | Thêm Subscriber mới (như `Audit`) bằng cách bind Queue mới vào Exchange mà không sửa code Publisher. |

### 3. Giải thích Thuật ngữ & Cơ chế Cốt lõi
- **Producer (Publisher):** Tiến trình phát sinh sự kiện `student.enrolled` vào RabbitMQ.
- **Consumer (Subscriber / Worker):** Tiến trình nhận tin nhắn từ Queue để thực thi logic nghiệp vụ.
- **Channel:** Luồng giao tiếp ảo trên một kết nối TCP duy nhất giữa client `pika` và RabbitMQ Server.
- **Queue:** Hàng đợi lưu trữ tin nhắn bền vững (`durable=True`, `classic queue`) trên Broker.
- **Fanout Exchange:** Bộ điều hướng tin nhắn trong mô hình Pub/Sub. Bỏ qua routing key và sao chép toàn bộ tin nhắn tới tất cả các Queue đã bind vào nó.
- **Binding:** Mối liên kết giữa Exchange và Queue.
- **Cơ chế ACK / NACK (`requeue=True`):**
  - `basic_ack(delivery_tag)`: Xác nhận xử lý thành công, RabbitMQ an toàn xóa tin nhắn khỏi Queue.
  - `basic_nack(delivery_tag, requeue=True)`: Khi gặp lỗi tạm thời (như sinh viên `SV2026003` có `force_fail=True` ở lần giao đầu), Consumer từ chối tin nhắn và yêu cầu RabbitMQ đẩy tin nhắn trở lại Queue để xử lý lại (Không mất tin / Resiliency). Khi giao lại, RabbitMQ gắn cờ `redelivered=True`; worker dùng cờ này để biết đây là lần xử lý lại, nên worker nào nhận lại cũng xử lý được.
  - `basic_nack(delivery_tag, requeue=False)`: dùng cho message hỏng (không phải JSON, thiếu trường bắt buộc). Xử lý lại bao nhiêu lần cũng lỗi nên không requeue; RabbitMQ chuyển message sang dead-letter queue `q.finance.dlq` để người vận hành kiểm tra.
  - `basic_qos(prefetch_count=1)`: Phân phối công bằng (Fair Dispatch), đảm bảo mỗi Worker chỉ nhận tối đa 1 tin nhắn chưa ACK tại một thời điểm.

---

## III. Sơ đồ Kiến trúc & Luồng Dữ liệu

### 1. Kịch bản (i): Message Queue / Work Queue (Competing Consumers)

```mermaid
sequenceDiagram
    autonumber
    participant Publisher as Academic Publisher
    participant Queue as Queue: q.finance.student_enrolled
    participant W1 as Finance Worker-1
    participant W2 as Finance Worker-2

    Publisher->>Queue: Publish (student.enrolled: SV2026001 -> SV2026006)
    Queue-->>W1: Deliver SV2026001 (prefetch_count=1)
    W1->>Queue: basic_ack (Thành công)
    Queue-->>W2: Deliver SV2026002
    W2->>Queue: basic_ack (Thành công)
    Queue-->>W1: Deliver SV2026003 (force_fail=True, event_id: 9c965e10...)
    Note over W1: Gặp lỗi ngoại lệ khi xử lý SV2026003!
    W1->>Queue: basic_nack(requeue=True)
    Note over Queue: Đẩy SV2026003 trở lại Queue
    Queue-->>W2: Re-deliver SV2026003 (redelivered=true, worker nào cũng có thể nhận lại)
    W2->>Queue: basic_ack (Xử lý thành công sau khi Requeue)
```

**Sơ đồ khối Kịch bản (i):**
```text
+-----------------------+
|  Academic Publisher   |
+-----------+-----------+
            | (Publish message: student.enrolled)
            v
+--------------------------------------------+
|  Work Queue: q.finance.student_enrolled    | (durable=True, delivery_mode=2)
+--------------------+-----------------------+
                     |
         +-----------+-----------+ (prefetch_count=1)
         |                       |
         v                       v
+-----------------+     +-----------------+
| Finance Worker-1|     | Finance Worker-2|
+-----------------+     +-----------------+
```

---

### 2. Kịch bản (ii): Publish / Subscribe (Fanout Exchange)

```mermaid
flowchart TD
    Academic[Academic Publisher] -->|Broadcast event| FanoutExchange[Fanout Exchange:\nex.academic.student_enrolled]
    
    FanoutExchange -->|Binding 1| Q_Finance[q.pubsub.finance]
    FanoutExchange -->|Binding 2| Q_Notif[q.pubsub.notification]
    FanoutExchange -->|Binding 3| Q_Analytics[q.pubsub.analytics]
    FanoutExchange -->|Binding 4 - Mở rộng động| Q_Audit[q.pubsub.audit]
    
    Q_Finance --> Sub_Finance[Finance Subscriber]
    Q_Notif --> Sub_Notif[Notification Subscriber]
    Q_Analytics --> Sub_Analytics[Analytics Subscriber]
    Q_Audit --> Sub_Audit[Audit Subscriber]
```

---

## IV. Cấu trúc Thư mục Dự án

Cấu trúc thư mục của repo:

```text
btl_THHT_Topic7
│
├── requirements.txt                   # Chứa phụ thuộc thư viện Python (pika==1.3.2)
├── README.md                          # Tài liệu hướng dẫn & Báo cáo kỹ thuật chi tiết
├── .gitignore                         # Bỏ qua .venv, __pycache__, .idea, logs
├── tools/
│   └── verify_logs.py                 # Đọc logs/, kiểm tra mỗi event_id ACK đúng 1 lần (kịch bản i) và mọi subscriber nhận đủ (kịch bản ii)
├── logs/                              # Log do worker/subscriber ghi khi chạy (không commit)
├── evidence/                          # Ảnh chụp và log của lần chạy chính thức dùng cho báo cáo
├── data/
│   └── students_mock.json             # Dữ liệu 6 sinh viên giả lập (SV2026003 có force_fail: true)
├── common/
│   └── config.py                      # Hàm kết nối RabbitMQ, hằng số Queue/Exchange, hàm sinh UUID event
├── scenario1_queue/
│   ├── publisher.py                   # Phát sự kiện student.enrolled vào Work Queue q.finance.student_enrolled
│   └── finance_worker.py              # Worker: Fair Dispatch, NACK requeue lỗi tạm thời, message hỏng sang DLQ, ghi log
└── scenario2_pubsub/
    ├── publisher.py                   # Phát sự kiện tới Fanout Exchange ex.academic.student_enrolled
    ├── subscriber.py                  # Subscriber xử lý linh hoạt theo dịch vụ (Finance, Notification, Analytics, Audit)
    └── trigger_new_event.py           # Phát sự kiện mới (SV2026007) kiểm chứng thêm subscriber không cần sửa publisher
```

---

## V. Hướng dẫn Cài đặt & Chạy Thực nghiệm từng Bước (Windows PowerShell)

Mở **PowerShell** tại thư mục gốc của repo.

### Bước 1: Khởi động RabbitMQ & Kiểm tra Trang Quản trị
1. Kiểm tra trạng thái node RabbitMQ:
   ```powershell
   & "C:\Program Files\RabbitMQ Server\rabbitmq_server-<phiên-bản>\sbin\rabbitmqctl.bat" status
   ```
2. Nếu dịch vụ chưa chạy hoặc lệch cookie, khởi chạy trực tiếp trong cửa sổ terminal riêng:
   ```powershell
   & "C:\Program Files\RabbitMQ Server\rabbitmq_server-<phiên-bản>\sbin\rabbitmq-server.bat"
   ```
3. Truy cập Web Management UI: **[http://localhost:15672](http://localhost:15672)** (Đăng nhập `guest` / `guest`).

---

### Bước 2: Khởi tạo Môi trường Virtualenv & Cài phụ thuộc
```powershell
cd <thư-mục-repo>

# Tạo môi trường ảo .venv
python -m venv .venv

# Cài đặt thư viện pika==1.3.2
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

---

### Bước 3: Chạy Kịch bản (i) — Message Queue (Work Queue / Competing Consumers)

#### **1. Mở Terminal 1 (Worker-1):**
```powershell
cd <thư-mục-repo>
.\.venv\Scripts\python.exe scenario1_queue\finance_worker.py Worker-1
```

#### **2. Mở Terminal 2 (Worker-2):**
```powershell
cd <thư-mục-repo>
.\.venv\Scripts\python.exe scenario1_queue\finance_worker.py Worker-2
```

#### **3. Mở Terminal 3 (Publisher):**
```powershell
cd <thư-mục-repo>
.\.venv\Scripts\python.exe scenario1_queue\publisher.py
```

*Kết quả quan sát Kịch bản (i):*
- 6 sinh viên được chia luân phiên giữa `Worker-1` và `Worker-2`.
- `SV2026003` (`force_fail=true`) bị `Worker-1` từ chối qua `basic_nack(requeue=True)`.
- RabbitMQ đẩy `SV2026003` lại hàng đợi `q.finance.student_enrolled`. Một worker (Worker-1 hoặc Worker-2, tùy RabbitMQ) nhận lại với `redelivered=True`, xử lý thành công rồi gửi `basic_ack`. Không có tin nhắn nào bị thất thoát. Worker nào nhận lại thì xem trong `logs/Worker-*.log`.

---

### Bước 4: Chạy Kịch bản (ii) — Publish / Subscribe (Fanout Exchange)

#### **1. Mở Terminal 1 (Finance Subscriber):**
```powershell
cd <thư-mục-repo>
.\.venv\Scripts\python.exe scenario2_pubsub\subscriber.py Finance q.pubsub.finance
```

#### **2. Mở Terminal 2 (Notification Subscriber):**
```powershell
cd <thư-mục-repo>
.\.venv\Scripts\python.exe scenario2_pubsub\subscriber.py Notification q.pubsub.notification
```

#### **3. Mở Terminal 3 (Analytics Subscriber):**
```powershell
cd <thư-mục-repo>
.\.venv\Scripts\python.exe scenario2_pubsub\subscriber.py Analytics q.pubsub.analytics
```

#### **4. Mở Terminal 4 (Publisher phát sự kiện đợt 1):**
```powershell
cd <thư-mục-repo>
.\.venv\Scripts\python.exe scenario2_pubsub\publisher.py
```
*Kết quả quan sát:* Cả 3 subscriber `Finance`, `Notification`, `Analytics` đồng thời nhận đủ 6 sự kiện sinh viên với cùng `event_id`.

#### **5. Mở Terminal 5 (Mở rộng thêm Audit Subscriber động):**
```powershell
cd <thư-mục-repo>
.\.venv\Scripts\python.exe scenario2_pubsub\subscriber.py Audit q.pubsub.audit
```

#### **6. Tại Terminal 4 (Phát sự kiện mới cho SV2026007):**
```powershell
.\.venv\Scripts\python.exe scenario2_pubsub\trigger_new_event.py
```
*Kết quả quan sát:* Sự kiện mới của sinh viên `SV2026007 - Trịnh Văn Giang` được truyền ngay lập tức tới cả 4 subscriber (bao gồm `Audit Subscriber` vừa được mở rộng) mà **KHÔNG cần sửa bất kỳ dòng code nào của Publisher**.

---

## VI. Bảng Tổng hợp Kết quả Thực thử & Đối chiếu `event_id` Thực tế

### 1. Kết quả Kịch bản (i) — Work Queue (`q.finance.student_enrolled`)

> Bảng này lấy từ `evidence/logs_kich_ban_1/Worker-1.log` và `Worker-2.log` (lần chạy `chay_lai_kich_ban_1.bat`, 05/12/2026). Chạy `python tools/verify_logs.py 1` để kiểm tra mỗi `event_id` được ACK đúng 1 lần.

| Mã SV | `event_id` (đủ 36 ký tự) | Worker nhận lần 1 | Hành động lần 1 | Worker nhận lại (`redelivered=True`) | Kết quả cuối |
| :--- | :--- | :---: | :--- | :---: | :---: |
| SV2026001 | `821a6bba-e541-4e83-92b7-da9aeb103003` | Worker-1 | ACK | — | ACK bởi Worker-1 |
| SV2026002 | `751cfbe6-2f58-4f10-8a8e-89108256412a` | Worker-2 | ACK | — | ACK bởi Worker-2 |
| SV2026003 (`force_fail`) | `07fbbd1b-a1b8-477c-a90d-189ac9ba1da3` | Worker-1 | NACK (`requeue=True`) | Worker-1 (`redelivered=True`) | ACK bởi Worker-1 |
| SV2026004 | `b44512dd-45a7-4850-a6f9-5b1eada14329` | Worker-2 | ACK | — | ACK bởi Worker-2 |
| SV2026005 | `7e572902-5892-438a-bc81-726037820b9d` | Worker-2 | ACK | — | ACK bởi Worker-2 |
| SV2026006 | `900f9c26-e763-45a3-9427-1ec32409812e` | Worker-1 | ACK | — | ACK bởi Worker-1 |

---

### 2. Kết quả Kịch bản (ii) — Pub/Sub Broadcast & Trigger Event

> Lấy từ `evidence/logs_kich_ban_2/sub-*.log` (lần chạy `chay_kich_ban_2.bat`, 05/12/2026; ô ghi giờ ACK `hh:mm:ss`). Chạy `python tools/verify_logs.py 2` để kiểm tra mọi subscriber nhận đủ cùng tập `event_id`. Audit chỉ nhận SV2026007 vì queue `q.pubsub.audit` chỉ được bind vào exchange sau đợt phát đầu (xem mục X).

| Sinh viên | `event_id` (đủ 36 ký tự) | Finance | Notification | Analytics | Audit (mở rộng) |
| :--- | :--- | :---: | :---: | :---: | :---: |
| SV2026001 | `b5d55334-80d3-4167-8d7f-e2a6bb15b002` | ACK 22:50:01 | ACK 22:50:01 | ACK 22:50:01 | Chưa mở |
| SV2026002 | `282fc4a8-b05e-4df6-8c41-d7f3f86506bc` | ACK 22:50:02 | ACK 22:50:02 | ACK 22:50:02 | Chưa mở |
| SV2026003 | `41002b6a-dbef-4364-b0d0-916f09d0a3ee` | ACK 22:50:03 | ACK 22:50:03 | ACK 22:50:03 | Chưa mở |
| SV2026004 | `43c05c4e-763f-4e29-bf91-0940022f046e` | ACK 22:50:04 | ACK 22:50:04 | ACK 22:50:04 | Chưa mở |
| SV2026005 | `5f0f0d7e-0a62-4986-8392-1083bad223bb` | ACK 22:50:04 | ACK 22:50:04 | ACK 22:50:04 | Chưa mở |
| SV2026006 | `cc77d63c-1c8a-4aec-8af9-72170317e65c` | ACK 22:50:05 | ACK 22:50:05 | ACK 22:50:05 | Chưa mở |
| SV2026007 | `034e3014-0182-4c69-907e-0186f7a89df6` | ACK 22:50:18 | ACK 22:50:18 | ACK 22:50:18 | ACK 22:50:18 |

---

### 3. Trạng thái Queue & Exchange trên RabbitMQ Management UI (`http://localhost:15672`)

1. **Tab Exchanges (`/#/exchanges`, ảnh `evidence/anh/ui_exchange_bindings.jpg`):**
   - Exchange `ex.academic.student_enrolled` (Type: `fanout`, Durable: `true`).
   - Màn hình Bindings hiển thị 4 Queue liên kết: `q.pubsub.finance`, `q.pubsub.notification`, `q.pubsub.analytics`, `q.pubsub.audit`.
2. **Tab Queues (`/#/queues`):**
   - Hiển thị đầy đủ 6 Classic Durable Queues (ảnh `evidence/anh/ui_queues.jpg`):
     - `q.finance.dlq` (Dead Letter Queue, giữ 2 message hỏng từ tình huống lỗi, Ready = 2)
     - `q.finance.student_enrolled` (Work Queue Kịch bản i)
     - `q.pubsub.finance` (PubSub Finance)
     - `q.pubsub.notification` (PubSub Notification)
     - `q.pubsub.analytics` (PubSub Analytics)
     - `q.pubsub.audit` (PubSub Audit)
   - Trạng thái tin nhắn sau khi hoàn tất thực thi: **Ready = 0, Unacked = 0, Total = 0** ở 5 queue nghiệp vụ (xác nhận 100% tin nhắn đã được tiêu thụ và ACK); riêng `q.finance.dlq` còn 2 message hỏng chờ người vận hành xử lý.

---

## VII. Hướng dẫn Thu thập Bằng chứng Nộp bài & Ghi chú

1. **Ảnh chụp Terminal Log Windows:**
   - Xếp chồng/cạnh nhau các cửa sổ terminal đại diện cho Worker-1, Worker-2, Publisher (Kịch bản i) và Finance, Notification, Analytics, Audit, Trigger (Kịch bản ii).
2. **Ảnh chụp RabbitMQ Management UI:**
   - Chụp trang chi tiết Exchange `ex.academic.student_enrolled` thấy rõ phần Bindings.
   - Chụp danh sách Queues thể hiện số lượng tin nhắn đã tiêu thụ sạch sẽ (Ready=0).
3. **Ghi chú Dữ liệu & AI Support:**
   - File dữ liệu `students_mock.json` là dữ liệu giả lập (email dùng tên miền giả `example.edu.vn`), không chứa dữ liệu cá nhân thật.
   - Dự án được xây dựng và kiểm thử hoàn chỉnh với sự hỗ trợ của công cụ AI và Android Studio IDE / Gemini Code Assist trong việc thiết lập cấu trúc mã nguồn Python, xử lý RabbitMQ AMQP và biên soạn báo cáo kỹ thuật. Claude (Anthropic) được dùng để rà soát mã nguồn, bổ sung xử lý lỗi (DLQ), ghi log và script kiểm chứng; nhóm đã tự chạy lại và kiểm tra kết quả.

---

## VIII. Tình huống lỗi bổ sung và cách chạy lại

Trước mỗi lần chạy chính thức, xóa thư mục `logs/` để log không bị ghi nối với lần chạy cũ. Mỗi tình huống ghi log trong `logs/` và chụp ảnh vào `evidence/`.

| Tình huống | Cách thực hiện | Kết quả mong đợi |
| :--- | :--- | :--- |
| Lỗi tạm thời (`force_fail`) | Chạy bình thường kịch bản (i); SV2026003 bị NACK lần đầu | Log có `NACK_REQUEUE`, sau đó `RECEIVED redelivered=True` và `ACK` |
| Worker chết giữa chừng | Đặt `$env:PROCESS_SECONDS=8`, chạy 2 worker và publisher; khi Worker-1 in `RECEIVED`, bấm Ctrl+C trước khi nó ACK | Message được giao lại cho worker còn lại với `redelivered=True`, không mất tin |
| Message hỏng | Trên Management UI, tab Queues, chọn `q.finance.student_enrolled`, mục Publish message, gửi payload `abc` | Log `action=DLQ`; `q.finance.dlq` có 1 message (Ready = 1); worker vẫn chạy tiếp |
| Subscriber tạm ngừng | Tắt Notification (Ctrl+C), chạy publisher kịch bản (ii), bật lại Notification | Notification nhận đủ các event đã chờ trong queue durable |
| Thêm subscriber mới | Bật Audit sau đợt phát đầu, chạy `trigger_new_event.py` | Audit nhận SV2026007, không cần sửa code publisher |

### Kết quả thực thử các tình huống lỗi (05/12/2026)

Chạy tự động bằng các file `.bat` ở thư mục gốc; log gốc và ảnh nằm trong `evidence/`.

| Tình huống | File chạy | Kết quả thực tế | Bằng chứng |
| :--- | :--- | :--- | :--- |
| Worker chết giữa chừng | `chay_loi_1_worker_chet.bat` | Worker-A nhận SV2026001 rồi bị tắt trước khi ACK; Worker-B nhận lại với `redelivered=True`. Cả 6 event được ACK đúng 1 lần (`verify_logs.py 1`: ĐẠT) | `evidence/logs_loi_1_worker_chet/`, `evidence/anh/loi1_*.jpg` |
| Message hỏng | `chay_loi_2_message_hong.bat` | Gửi 2 message hỏng (JSON sai cú pháp, JSON thiếu `data`). Worker ghi `action=DLQ`; `q.finance.dlq` có 2 message, work queue về 0, worker vẫn chạy | `evidence/logs_loi_2_dlq/`, `evidence/anh/loi2_*.jpg` |
| Subscriber tạm ngừng | `chay_loi_3_subscriber_tat.bat` | Notification tắt lúc publisher phát 6 event. Khi bật lại, nó nhận đủ 6 event (ACK khoảng 10 giây sau Finance và Analytics). `verify_logs.py 2`: ĐẠT | `evidence/logs_loi_3_subscriber_tat/`, `evidence/anh/loi3_*.jpg` |

### Xử lý message trong dead-letter queue

Message ở `q.finance.dlq` là message mà worker từ chối vì không thể xử lý (khác với lỗi tạm thời đã được requeue). Người vận hành xem nội dung trên Management UI (queue `q.finance.dlq`, mục Get messages), sửa nguyên nhân (ví dụ lỗi định dạng ở hệ thống gửi), rồi publish lại message đã sửa vào `q.finance.student_enrolled`.

## IX. Ghi log và kiểm chứng tự động

- Worker ghi `logs/Worker-<n>.log`, subscriber ghi `logs/sub-<Service>.log`. Mỗi dòng gồm thời điểm, tên worker hoặc service, `event_id`, mã sinh viên và hành động (`RECEIVED`, `ACK`, `NACK_REQUEUE`, `DLQ`).
- `python tools/verify_logs.py 1` đếm số lần ACK của từng `event_id` trong log các worker: kịch bản (i) đạt khi mỗi `event_id` được ACK đúng 1 lần, tức một message trong queue chỉ do một worker xử lý thành công.
- `python tools/verify_logs.py 2` kiểm tra Finance, Notification, Analytics cùng nhận đủ một tập `event_id`, mỗi event ACK đúng 1 lần.
- Lệnh trả về mã thoát 0 khi đạt và 1 khi không đạt.

## X. Thảo luận

**Vì sao Audit không nhận 6 sự kiện đầu?** Fanout exchange chỉ sao chép message vào các queue đã được bind tại thời điểm publish. Queue `q.pubsub.audit` chỉ được tạo và bind khi Audit subscriber khởi động, sau đợt phát đầu, nên các sự kiện trước đó không được sao chép vào queue này. Đây là hành vi đúng của Pub/Sub, không phải lỗi.

**Xử lý lặp (at-least-once).** RabbitMQ đảm bảo giao ít nhất một lần. Nếu worker xử lý xong nhưng chết trước khi gửi ACK, message được giao lại và có thể bị xử lý hai lần (ví dụ tạo hóa đơn hai lần). Trong demo này bước xử lý chỉ ghi log nên không gây hậu quả. Hệ thống thật cần consumer idempotent: lưu `event_id` đã xử lý và bỏ qua event đã gặp, hoặc dùng khóa duy nhất theo `event_id` ở cơ sở dữ liệu.
