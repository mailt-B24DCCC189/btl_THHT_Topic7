import sys
import os
import json
import time

# Thêm thư mục gốc vào PYTHONPATH để import module common
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from common.config import get_rabbitmq_connection, WORK_QUEUE_NAME
import pika

# Lưu danh sách các event_id đã từng bị nack (fail lần đầu) để xử lý thành công ở lần requeue
FAILED_ATTEMPTS = set()

def main():
    worker_name = sys.argv[1] if len(sys.argv) > 1 else "Worker-1"

    print("=" * 70)
    print(f" [SCENARIO 1 - WORK QUEUE] FINANCE WORKER: {worker_name}")
    print("=" * 70)

    connection = get_rabbitmq_connection()
    channel = connection.channel()

    # Đảm bảo queue đã tồn tại
    channel.queue_declare(queue=WORK_QUEUE_NAME, durable=True)

    # Phân phối công bằng: Mỗi worker chỉ nhận tối đa 1 message tại một thời điểm
    channel.basic_qos(prefetch_count=1)

    def callback(ch, method, properties, body):
        try:
            payload = json.loads(body.decode('utf-8'))
            event_id = payload.get("event_id")
            student = payload.get("data", {})
            student_id = student.get("student_id")
            full_name = student.get("full_name")
            tuition_fee = student.get("tuition_fee", 0)
            force_fail = student.get("force_fail", False)

            print(f"\n[{worker_name}] [<--] Received event_id={event_id} | Student: {student_id} - {full_name}")

            # Mô phỏng kiểm tra điều kiện ngoại lệ (force_fail = True ở lần xử lý đầu tiên)
            if force_fail and event_id not in FAILED_ATTEMPTS:
                FAILED_ATTEMPTS.add(event_id)
                print(f"[{worker_name}] [EXCEPT] Gặp ngoại lệ khi xử lý SV {student_id} (force_fail=True)!")
                print(f"[{worker_name}] [EXCEPT] Thực hiện basic_nack(requeue=True) để đẩy tin nhắn trở lại queue...")
                time.sleep(1)
                # Đẩy tin nhắn trở lại queue để worker khác hoặc chính worker này nhận lại
                ch.basic_nack(delivery_tag=method.delivery_tag, requeue=True)
                return

            # Mô phỏng thời gian xử lý nghiệp vụ tài chính
            print(f"[{worker_name}] [...] Đang tính toán công nợ và khởi tạo hóa đơn học phí...")
            time.sleep(1.5)

            retry_note = " (Sau khi Requeue thành công)" if force_fail else ""
            print(f"[{worker_name}] [SUCCESS] Đã tạo hóa đơn {tuition_fee:,} VNĐ cho SV {student_id} ({full_name}){retry_note}")
            print(f"[{worker_name}] [ACK] Gọi basic_ack | event_id={event_id}")
            ch.basic_ack(delivery_tag=method.delivery_tag)

        except Exception as e:
            print(f"[{worker_name}] [ERROR] Lỗi hệ thống ngoài dự kiến: {e}")
            ch.basic_nack(delivery_tag=method.delivery_tag, requeue=True)

    # Đăng ký nhận tin nhắn với auto_ack=False
    channel.basic_consume(
        queue=WORK_QUEUE_NAME,
        on_message_callback=callback,
        auto_ack=False
    )

    print(f"[*] [{worker_name}] Đang chờ tin nhắn từ queue '{WORK_QUEUE_NAME}'. Để thoát nhấn CTRL+C.\n")
    try:
        channel.start_consuming()
    except KeyboardInterrupt:
        print(f"\n[*] [{worker_name}] Dừng nhận tin nhắn.")
        channel.stop_consuming()
    finally:
        connection.close()

if __name__ == "__main__":
    main()
