"""Xóa message còn tồn trong work queue và DLQ trước mỗi lần chạy chính thức.

Chạy từ thư mục gốc repo:  python tools/purge_queues.py
Lưu ý: message đang ở trạng thái Unacked (worker đang giữ) chỉ xóa được sau khi worker đã tắt.
"""
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from common.config import get_rabbitmq_connection, declare_work_queue, WORK_QUEUE_NAME, DLQ_NAME


def main():
    connection = get_rabbitmq_connection()
    channel = connection.channel()
    declare_work_queue(channel)
    for queue in (WORK_QUEUE_NAME, DLQ_NAME):
        result = channel.queue_purge(queue)
        print(f"[purge] {queue}: đã xóa {result.method.message_count} message")
    connection.close()


if __name__ == "__main__":
    main()
