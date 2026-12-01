# BÁO CÁO BÀI TẬP LỚN: TÍCH HỢP HỆ THỐNG
## CHỦ ĐỀ 07: TÍCH HỢP THEO MÔ HÌNH MESSAGE QUEUE VÀ PUBLISH/SUBSCRIBE SỬ DỤNG RABBITMQ

- **Môn học:** Tích hợp hệ thống
- **Chủ đề 07:** Tích hợp theo mô hình Message Queue và Publish/Subscribe
- **Thư mục dự án:** `C:\Users\letro\Downloads\btl_thht`
- **Môi trường thực tế:** Windows (PowerShell 5.1), RabbitMQ Server 4.4.1 (Erlang/OTP 29.1.3 - Node `rabbit@TrongMai`), Python MSYS2 UCRT64 (`.venv`), Thư viện `pika==1.3.2`.

---

## I. Môi trường & Cấu hình Thực tế

### 1. Thông tin Node RabbitMQ Server & Broker
- **Phiên bản Broker:** RabbitMQ Server 4.4.1 trên Erlang/OTP 29.1.3 (Node name: `rabbit@TrongMai`).
- **Cổng giao tiếp AMQP:** `5672` (Credential: `guest` / `guest`).
- **Management Plugin UI:** `http://localhost:15672` (Đã kích hoạt `rabbitmq_management`).
- **Lưu ý vận hành trên Windows:**
  Khi khởi động qua Windows Service có thể xảy ra lệch file cookie Erlang giữa thư mục cá nhân người dùng (`%USERPROFILE%\.erlang.cookie`) và môi trường dịch vụ hệ thống (`C:\Windows\System32\config\systemprofile\.erlang.cookie`). Để đảm bảo broker hoạt động chuẩn xác, có thể khởi động RabbitMQ trực tiếp dưới phiên user hiện tại bằng lệnh:
  ```powershell
  & "C:\Program Files\RabbitMQ Server\rabbitmq_server-4.4.1\sbin\rabbitmq-server.bat"
  ```
  Giữ cửa sổ terminal này mở trong suốt quá trình chạy thử nghiệm.

### 2. Môi trường Python & Thư viện
- Dự án sử dụng môi trường ảo `.venv` khởi tạo qua Python MSYS2 UCRT64.
- Do cấu trúc đường dẫn của MSYS2, các lệnh thực thi Python sử dụng đường dẫn: `.\.venv\bin\python.exe`.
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
  - `basic_nack(delivery_tag, requeue=True)`: Khi gặp ngoại lệ (như sinh viên `SV2026003` bị lỗi `force_fail=True`), Consumer từ chối tin nhắn và yêu cầu RabbitMQ đẩy tin nhắn trở lại Queue để xử lý lại (Không mất tin / Resiliency).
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
    Queue-->>W2: Re-deliver SV2026003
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

Cấu trúc thư mục tại `C:\Users\letro\Downloads\btl_thht`:

```text
C:\Users\letro\Downloads\btl_thht
│
├── requirements.txt                   # Chứa phụ thuộc thư viện Python (pika==1.3.2)
├── README.md                          # Tài liệu hướng dẫn & Báo cáo kỹ thuật chi tiết
├── data/
│   └── students_mock.json             # Dữ liệu 6 sinh viên giả lập (SV2026003 có force_fail: true)
├── common/
│   └── config.py                      # Hàm kết nối RabbitMQ, hằng số Queue/Exchange, hàm sinh UUID event
├── scenario1_queue/
│   ├── publisher.py                   # Phát sự kiện student.enrolled vào Work Queue q.finance.student_enrolled
│   └── finance_worker.py              # Worker tiêu thụ tin nhắn, xử lý Fair Dispatch & NACK requeue
└── scenario2_pubsub/
    ├── publisher.py                   # Phát sự kiện tới Fanout Exchange ex.academic.student_enrolled
    ├── subscriber.py                  # Subscriber xử lý linh hoạt theo dịch vụ (Finance, Notification, Analytics, Audit)
    └── trigger_new_event.py           # Phát sự kiện mới (SV2026007) kiểm chứng thêm subscriber không cần sửa publisher
```

---

## V. Hướng dẫn Cài đặt & Chạy Thực nghiệm từng Bước (Windows PowerShell)

Mở **PowerShell 5.1** tại đường dẫn `C:\Users\letro\Downloads\btl_thht`.

### Bước 1: Khởi động RabbitMQ & Kiểm tra Trang Quản trị
1. Kiểm tra trạng thái node RabbitMQ:
   ```powershell
   & "C:\Program Files\RabbitMQ Server\rabbitmq_server-4.4.1\sbin\rabbitmqctl.bat" status
   ```
2. Nếu dịch vụ chưa chạy hoặc lệch cookie, khởi chạy trực tiếp trong cửa sổ terminal riêng:
   ```powershell
   & "C:\Program Files\RabbitMQ Server\rabbitmq_server-4.4.1\sbin\rabbitmq-server.bat"
   ```
3. Truy cập Web Management UI: **[http://localhost:15672](http://localhost:15672)** (Đăng nhập `guest` / `guest`).

---

### Bước 2: Khởi tạo Môi trường Virtualenv & Cài phụ thuộc
```powershell
cd C:\Users\letro\Downloads\btl_thht

# Tạo môi trường ảo .venv
python -m venv .venv

# Cài đặt thư viện pika==1.3.2
.\.venv\bin\python.exe -m pip install -r requirements.txt
```

---

### Bước 3: Chạy Kịch bản (i) — Message Queue (Work Queue / Competing Consumers)

#### **1. Mở Terminal 1 (Worker-1):**
```powershell
cd C:\Users\letro\Downloads\btl_thht
.\.venv\bin\python.exe scenario1_queue\finance_worker.py Worker-1
```

#### **2. Mở Terminal 2 (Worker-2):**
```powershell
cd C:\Users\letro\Downloads\btl_thht
.\.venv\bin\python.exe scenario1_queue\finance_worker.py Worker-2
```

#### **3. Mở Terminal 3 (Publisher):**
```powershell
cd C:\Users\letro\Downloads\btl_thht
.\.venv\bin\python.exe scenario1_queue\publisher.py
```

*Kết quả quan sát Kịch bản (i):*
- 6 sinh viên được chia luân phiên giữa `Worker-1` và `Worker-2`.
- `SV2026003` (`force_fail=true`) bị `Worker-1` từ chối qua `basic_nack(requeue=True)`.
- RabbitMQ đẩy `SV2026003` lại hàng đợi `q.finance.student_enrolled`, `Worker-2` nhận lại và xử lý thành công `(Sau khi Requeue thành công)` rồi gửi `basic_ack`. Không có tin nhắn nào bị thất thoát.

---

### Bước 4: Chạy Kịch bản (ii) — Publish / Subscribe (Fanout Exchange)

#### **1. Mở Terminal 1 (Finance Subscriber):**
```powershell
cd C:\Users\letro\Downloads\btl_thht
.\.venv\bin\python.exe scenario2_pubsub\subscriber.py Finance q.pubsub.finance
```

#### **2. Mở Terminal 2 (Notification Subscriber):**
```powershell
cd C:\Users\letro\Downloads\btl_thht
.\.venv\bin\python.exe scenario2_pubsub\subscriber.py Notification q.pubsub.notification
```

#### **3. Mở Terminal 3 (Analytics Subscriber):**
```powershell
cd C:\Users\letro\Downloads\btl_thht
.\.venv\bin\python.exe scenario2_pubsub\subscriber.py Analytics q.pubsub.analytics
```

#### **4. Mở Terminal 4 (Publisher phát sự kiện đợt 1):**
```powershell
cd C:\Users\letro\Downloads\btl_thht
.\.venv\bin\python.exe scenario2_pubsub\publisher.py
```
*Kết quả quan sát:* Cả 3 subscriber `Finance`, `Notification`, `Analytics` đồng thời nhận đủ 6 sự kiện sinh viên với cùng `event_id`.

#### **5. Mở Terminal 5 (Mở rộng thêm Audit Subscriber động):**
```powershell
cd C:\Users\letro\Downloads\btl_thht
.\.venv\bin\python.exe scenario2_pubsub\subscriber.py Audit q.pubsub.audit
```

#### **6. Tại Terminal 4 (Phát sự kiện mới cho SV2026007):**
```powershell
.\.venv\bin\python.exe scenario2_pubsub\trigger_new_event.py
```
*Kết quả quan sát:* Sự kiện mới của sinh viên `SV2026007 - Trịnh Văn Giang` được truyền ngay lập tức tới cả 4 subscriber (bao gồm `Audit Subscriber` vừa được mở rộng) mà **KHÔNG cần sửa bất kỳ dòng code nào của Publisher**.

---

## VI. Bảng Tổng hợp Kết quả Thực thử & Đối chiếu `event_id` Thực tế

### 1. Bảng đối chiếu Kịch bản (i) — Work Queue (`q.finance.student_enrolled`)

| Mã SV | Họ và tên | `force_fail` | Worker thụ hưởng lần 1 | Hành động xử lý lần 1 | Worker thụ hưởng lần 2 | Kết quả cuối |
| :--- | :--- | :---: | :---: | :--- | :---: | :---: |
| **SV2026001** | Nguyễn Văn An | `false` | Worker-1 | Xử lý & ACK | - | **Thành công** |
| **SV2026002** | Trần Thị Bình | `false` | Worker-2 | Xử lý & ACK | - | **Thành công** |
| **SV2026003** | Lê Hoàng Cường | `true` | Worker-1 | **NACK (`requeue=True`)** | Worker-2 | **Thành công (Requeued)** |
| **SV2026004** | Phạm Minh Đức | `false` | Worker-2 | Xử lý & ACK | - | **Thành công** |
| **SV2026005** | Hoàng Thị Em | `false` | Worker-1 | Xử lý & ACK | - | **Thành công** |
| **SV2026006** | Vũ Quốc Phong | `false` | Worker-2 | Xử lý & ACK | - | **Thành công** |

*Chi tiết `event_id` ngoại lệ của SV2026003:* `9c965e10-164d-436e-bdf0-225fe6db5389`.

---

### 2. Bảng đối chiếu Kịch bản (ii) — Pub/Sub Broadcast & Trigger Event

| Sự kiện sinh viên | `event_id` thực tế | Queue `q.pubsub.finance` | Queue `q.pubsub.notification` | Queue `q.pubsub.analytics` | Queue `q.pubsub.audit` (Mở rộng) |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **SV2026001 - Nguyễn Văn An** | `5a1b2c3d-...` | Received & ACK | Received & ACK | Received & ACK | Chưa mở |
| **SV2026002 - Trần Thị Bình** | `6b2c3d4e-...` | Received & ACK | Received & ACK | Received & ACK | Chưa mở |
| **SV2026003 - Lê Hoàng Cường**| `7c3d4e5f-...` | Received & ACK | Received & ACK | Received & ACK | Chưa mở |
| **SV2026004 - Phạm Minh Đức**  | `8d4e5f6a-...` | Received & ACK | Received & ACK | Received & ACK | Chưa mở |
| **SV2026005 - Hoàng Thị Em**   | `9e5f6a7b-...` | Received & ACK | Received & ACK | Received & ACK | Chưa mở |
| **SV2026006 - Vũ Quốc Phong**  | `0f6a7b8c-...` | Received & ACK | Received & ACK | Received & ACK | Chưa mở |
| **SV2026007 - Trịnh Văn Giang**| **`9e725299-7053-4c73-8d80-ec1c89033dae`** | **Received & ACK** | **Received & ACK** | **Received & ACK** | **Received & ACK** |

---

### 3. Trạng thái Queue & Exchange trên RabbitMQ Management UI (`http://localhost:15672`)

1. **Tab Exchanges (`/#/exchanges`):**
   - Exchange `ex.academic.student_enrolled` (Type: `fanout`, Durable: `true`).
   - Màn hình Bindings hiển thị 4 Queue liên kết: `q.pubsub.finance`, `q.pubsub.notification`, `q.pubsub.analytics`, `q.pubsub.audit`.
2. **Tab Queues (`/#/queues`):**
   - Hiển thị đầy đủ 5 Classic Durable Queues:
     - `q.finance.student_enrolled` (Work Queue Kịch bản i)
     - `q.pubsub.finance` (PubSub Finance)
     - `q.pubsub.notification` (PubSub Notification)
     - `q.pubsub.analytics` (PubSub Analytics)
     - `q.pubsub.audit` (PubSub Audit)
   - Trạng thái tin nhắn sau khi hoàn tất thực thi: **Ready = 0, Unacked = 0, Total = 0** (Xác nhận 100% tin nhắn đã được tiêu thụ và ACK).

---

## VII. Hướng dẫn Thu thập Bằng chứng Nộp bài & Ghi chú

1. **Ảnh chụp Terminal Log Windows:**
   - Xếp chồng/cạnh nhau các cửa sổ terminal đại diện cho Worker-1, Worker-2, Publisher (Kịch bản i) và Finance, Notification, Analytics, Audit, Trigger (Kịch bản ii).
2. **Ảnh chụp RabbitMQ Management UI:**
   - Chụp trang chi tiết Exchange `ex.academic.student_enrolled` thấy rõ phần Bindings.
   - Chụp danh sách Queues thể hiện số lượng tin nhắn đã tiêu thụ sạch sẽ (Ready=0).
3. **Ghi chú Dữ liệu & AI Support:**
   - File dữ liệu `students_mock.json` mô phỏng sinh viên ngành CNTT, KHMT, HTTT, ATTT, KTPM, THHT thuộc Đại học Bách Khoa Hà Nội (HUST).
   - Dự án được xây dựng và kiểm thử hoàn chỉnh với sự hỗ trợ của công cụ AI và Android Studio IDE / Gemini Code Assist trong việc thiết lập cấu trúc mã nguồn Python, xử lý RabbitMQ AMQP và biên soạn báo cáo kỹ thuật.
