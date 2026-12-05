"""In số message đang nằm trong Dead Letter Queue và trong work queue."""
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from common.config import get_rabbitmq_connection, DLQ_NAME, WORK_QUEUE_NAME


def main():
    connection = get_rabbitmq_connection()
    channel = connection.channel()
    for name in (WORK_QUEUE_NAME, DLQ_NAME):
        info = channel.queue_declare(queue=name, passive=True)
        print(f"[queue] {name}: {info.method.message_count} message đang chờ (Ready)")
    connection.close()


if __name__ == "__main__":
    main()
