"""Xóa các queue của kịch bản Pub/Sub để chạy lại từ đầu (Audit lại ở trạng thái "chưa bind").

Chạy từ thư mục gốc repo:  python tools/reset_pubsub.py
"""
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from common.config import get_rabbitmq_connection

QUEUES = ["q.pubsub.finance", "q.pubsub.notification", "q.pubsub.analytics", "q.pubsub.audit"]


def main():
    connection = get_rabbitmq_connection()
    for queue in QUEUES:
        channel = connection.channel()
        try:
            result = channel.queue_delete(queue=queue)
            print(f"[reset] {queue}: đã xóa ({result.method.message_count} message)")
        except Exception as e:  # queue không tồn tại hoặc đang bị khóa
            print(f"[reset] {queue}: bỏ qua ({e})")
    connection.close()


if __name__ == "__main__":
    main()
