import os
import json
import uuid
import logging
from datetime import datetime, timezone
import pika

# Cấu hình kết nối RabbitMQ
RABBITMQ_HOST = os.environ.get("RABBITMQ_HOST", "localhost")
RABBITMQ_PORT = int(os.environ.get("RABBITMQ_PORT", 5672))
RABBITMQ_USER = os.environ.get("RABBITMQ_USER", "guest")
RABBITMQ_PASS = os.environ.get("RABBITMQ_PASS", "guest")

# Định nghĩa các Tên Queue và Exchange dùng chung
WORK_QUEUE_NAME = "q.finance.student_enrolled"
FANOUT_EXCHANGE_NAME = "ex.academic.student_enrolled"

# Dead-letter queue cho message hỏng, và thư mục ghi log
DLX_NAME = "ex.dlx"
DLQ_NAME = "q.finance.dlq"
LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "logs")

def get_rabbitmq_connection():
    """Khởi tạo và trả về kết nối RabbitMQ (pika)."""
    credentials = pika.PlainCredentials(RABBITMQ_USER, RABBITMQ_PASS)
    parameters = pika.ConnectionParameters(
        host=RABBITMQ_HOST,
        port=RABBITMQ_PORT,
        credentials=credentials
    )
    return pika.BlockingConnection(parameters)

def get_rabbitmq_channel(connection=None):
    """Khởi tạo channel từ connection."""
    if connection is None or connection.is_closed:
        connection = get_rabbitmq_connection()
    return connection.channel()

def load_mock_students(filepath=None):
    """Đọc dữ liệu sinh viên giả lập từ file JSON."""
    if filepath is None:
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        filepath = os.path.join(base_dir, "data", "students_mock.json")

    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)

def create_student_enrolled_event(student_data):
    """
    Sinh payload sự kiện student.enrolled chuẩn hóa.
    Bao gồm: event_id (UUID), occurred_at (ISO timestamp), source, data.
    """
    return {
        "event_id": str(uuid.uuid4()),
        "event_type": "student.enrolled",
        "occurred_at": datetime.now(timezone.utc).isoformat(),
        "source": "AcademicSystem",
        "data": student_data
    }

def declare_work_queue(channel):
    """Khai báo work queue kèm dead-letter queue. Publisher và worker đều gọi hàm này."""
    channel.exchange_declare(exchange=DLX_NAME, exchange_type="direct", durable=True)
    channel.queue_declare(queue=DLQ_NAME, durable=True)
    channel.queue_bind(queue=DLQ_NAME, exchange=DLX_NAME, routing_key="finance")
    channel.queue_declare(
        queue=WORK_QUEUE_NAME,
        durable=True,
        arguments={
            "x-dead-letter-exchange": DLX_NAME,
            "x-dead-letter-routing-key": "finance",
        },
    )

def get_logger(name):
    """Logger vừa in màn hình vừa ghi file logs/<name>.log."""
    os.makedirs(LOG_DIR, exist_ok=True)
    logger = logging.getLogger(name)
    if not logger.handlers:
        logger.setLevel(logging.INFO)
        fmt = logging.Formatter("%(asctime)s | %(message)s")
        file_handler = logging.FileHandler(os.path.join(LOG_DIR, f"{name}.log"), encoding="utf-8")
        stream_handler = logging.StreamHandler()
        for h in (file_handler, stream_handler):
            h.setFormatter(fmt)
            logger.addHandler(h)
    return logger