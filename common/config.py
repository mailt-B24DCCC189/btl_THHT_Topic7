import os
import json
import uuid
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
