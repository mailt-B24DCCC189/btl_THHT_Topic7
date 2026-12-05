import sys
import os
import json
import time

# Thêm thư mục gốc vào PYTHONPATH để import module common
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from common.config import get_rabbitmq_connection, declare_work_queue, get_logger, WORK_QUEUE_NAME

# Thời gian giả lập xử lý nghiệp vụ (giây). Tăng lên khi demo "worker chết giữa chừng":
#   PowerShell: $env:PROCESS_SECONDS=8
PROCESS_SECONDS = float(os.environ.get("PROCESS_SECONDS", "1.5"))


def main():
    worker_name = sys.argv[1] if len(sys.argv) > 1 else "Worker-1"
    log = get_logger(worker_name)

    print("=" * 70)
    print(f" [SCENARIO 1 - WORK QUEUE] FINANCE WORKER: {worker_name}")
    print("=" * 70)

    connection = get_rabbitmq_connection()
    channel = connection.channel()

    # Khai báo work queue kèm dead-letter queue (giống publisher)
    declare_work_queue(channel)

    # Phân phối công bằng: mỗi worker chỉ nhận tối đa 1 message chưa ACK
    channel.basic_qos(prefetch_count=1)

    def callback(ch, method, properties, body):
        # 1. Message hỏng (không phải JSON, thiếu trường bắt buộc):
        #    xử lý lại bao nhiêu lần cũng lỗi -> requeue=False để RabbitMQ chuyển sang DLQ.
        try:
            payload = json.loads(body.decode("utf-8"))
            event_id = payload["event_id"]
            student = payload["data"]
            student_id = student["student_id"]
        except (ValueError, KeyError, TypeError):
            log.info("worker=%s | event=? | student=? | action=DLQ | reason=invalid_message", worker_name)
            ch.basic_nack(delivery_tag=method.delivery_tag, requeue=False)
            return

        log.info("worker=%s | event=%s | student=%s | action=RECEIVED | redelivered=%s",
                 worker_name, event_id, student_id, method.redelivered)

        try:
            # 2. Lỗi tạm thời giả lập: chỉ lỗi ở lần giao đầu tiên.
            #    RabbitMQ tự gắn redelivered=True khi giao lại, nên worker nào nhận lại cũng xử lý được.
            if student.get("force_fail") and not method.redelivered:
                time.sleep(1)
                log.info("worker=%s | event=%s | student=%s | action=NACK_REQUEUE | reason=force_fail",
                         worker_name, event_id, student_id)
                ch.basic_nack(delivery_tag=method.delivery_tag, requeue=True)
                return

            # 3. Xử lý bình thường
            time.sleep(PROCESS_SECONDS)
            tuition_fee = student.get("tuition_fee", 0)
            log.info("worker=%s | event=%s | student=%s | action=ACK | invoice=%s",
                     worker_name, event_id, student_id, f"{tuition_fee:,}")
            ch.basic_ack(delivery_tag=method.delivery_tag)

        except Exception as e:  # lỗi ngoài dự kiến, coi là tạm thời -> requeue
            log.info("worker=%s | event=%s | student=%s | action=NACK_REQUEUE | reason=%s",
                     worker_name, event_id, student_id, e)
            ch.basic_nack(delivery_tag=method.delivery_tag, requeue=True)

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
