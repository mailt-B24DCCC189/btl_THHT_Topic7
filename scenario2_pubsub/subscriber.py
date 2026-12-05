import sys
import os
import json
import time

# Thêm thư mục gốc vào PYTHONPATH để import module common
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from common.config import get_rabbitmq_connection, get_logger, FANOUT_EXCHANGE_NAME

# Định nghĩa hành động nghiệp vụ mặc định cho các dịch vụ
SERVICE_ACTIONS = {
    "Finance": "Tạo tài khoản công nợ & hóa đơn học phí",
    "Notification": "Gửi email thông báo nhập học & cấp tài khoản Portal/Email",
    "Analytics": "Cập nhật chỉ số KPI & báo cáo thống kê tuyển sinh",
    "Audit": "Ghi nhật ký kiểm toán hệ thống (Audit Log)"
}


def main():
    if len(sys.argv) < 2:
        print("Cú pháp: python subscriber.py <ServiceName> [QueueName]")
        print("Ví dụ : python subscriber.py Finance q.pubsub.finance")
        sys.exit(1)

    service_name = sys.argv[1]
    queue_name = sys.argv[2] if len(sys.argv) > 2 else f"q.pubsub.{service_name.lower()}"
    log = get_logger(f"sub-{service_name}")

    print("=" * 70)
    print(f" [SCENARIO 2 - PUB/SUB] SUBSCRIBER: {service_name.upper()}")
    print(f" [Queue Name]: {queue_name}")
    print("=" * 70)

    connection = get_rabbitmq_connection()
    channel = connection.channel()

    # 1. Khai báo Exchange
    channel.exchange_declare(
        exchange=FANOUT_EXCHANGE_NAME,
        exchange_type='fanout',
        durable=True
    )

    # 2. Khai báo Queue riêng cho Subscriber
    channel.queue_declare(queue=queue_name, durable=True)

    # 3. Bind Queue vào Fanout Exchange
    channel.queue_bind(exchange=FANOUT_EXCHANGE_NAME, queue=queue_name)

    channel.basic_qos(prefetch_count=1)

    action_desc = SERVICE_ACTIONS.get(service_name, "Xử lý nghiệp vụ chung")

    def callback(ch, method, properties, body):
        # Message hỏng: không xử lý lại được, bỏ qua (queue pub/sub không cấu hình DLQ)
        try:
            payload = json.loads(body.decode('utf-8'))
            event_id = payload["event_id"]
            student = payload["data"]
            student_id = student["student_id"]
        except (ValueError, KeyError, TypeError):
            log.info("service=%s | event=? | student=? | action=DROP | reason=invalid_message", service_name)
            ch.basic_nack(delivery_tag=method.delivery_tag, requeue=False)
            return

        try:
            log.info("service=%s | event=%s | student=%s | action=RECEIVED | task=%s",
                     service_name, event_id, student_id, action_desc)
            time.sleep(0.8)

            log.info("service=%s | event=%s | student=%s | action=ACK", service_name, event_id, student_id)
            ch.basic_ack(delivery_tag=method.delivery_tag)

        except Exception as e:
            log.info("service=%s | event=%s | student=%s | action=NACK_REQUEUE | reason=%s",
                     service_name, event_id, student_id, e)
            ch.basic_nack(delivery_tag=method.delivery_tag, requeue=True)

    channel.basic_consume(
        queue=queue_name,
        on_message_callback=callback,
        auto_ack=False
    )

    print(f"[*] [{service_name}] Đã bind queue '{queue_name}' vào exchange '{FANOUT_EXCHANGE_NAME}'. Đang chờ sự kiện...\n")
    try:
        channel.start_consuming()
    except KeyboardInterrupt:
        print(f"\n[*] [{service_name}] Dừng subscriber.")
        channel.stop_consuming()
    finally:
        connection.close()


if __name__ == "__main__":
    main()
