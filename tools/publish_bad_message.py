"""Gửi 2 message HỎNG vào work queue để minh họa Dead Letter Queue.

Chạy từ thư mục gốc repo (khi đã có ít nhất 1 worker đang chạy):
    python tools/publish_bad_message.py
"""
import os
import sys

import pika

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from common.config import get_rabbitmq_connection, declare_work_queue, WORK_QUEUE_NAME

BAD_BODIES = [
    b"day-khong-phai-json {",             # không parse được JSON
    b'{"event_id": "bad-001"}',           # JSON hợp lệ nhưng thiếu trường "data"
]


def main():
    connection = get_rabbitmq_connection()
    channel = connection.channel()
    declare_work_queue(channel)
    for body in BAD_BODIES:
        channel.basic_publish(
            exchange="",
            routing_key=WORK_QUEUE_NAME,
            body=body,
            properties=pika.BasicProperties(delivery_mode=2),
        )
        print(f"[bad] đã gửi message hỏng: {body!r}")
    connection.close()


if __name__ == "__main__":
    main()
