import sys
import os
import json

# Thêm thư mục gốc vào PYTHONPATH để import module common
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from common.config import get_rabbitmq_connection, WORK_QUEUE_NAME, load_mock_students, create_student_enrolled_event
import pika

def main():
    print("=" * 70)
    print(" [SCENARIO 1 - WORK QUEUE] ACADEMIC PUBLISHER")
    print("=" * 70)

    connection = get_rabbitmq_connection()
    channel = connection.channel()

    # Khai báo queue bền vững (durable=True)
    channel.queue_declare(queue=WORK_QUEUE_NAME, durable=True)

    students = load_mock_students()
    print(f"[*] Đã tải {len(students)} sinh viên từ mock data.")
    print(f"[*] Bắt đầu gửi sự kiện vào queue '{WORK_QUEUE_NAME}'...\n")

    for student in students:
        event = create_student_enrolled_event(student)
        message_body = json.dumps(event, ensure_ascii=False)

        # Gửi tin nhắn bền vững (delivery_mode=2)
        channel.basic_publish(
            exchange='',
            routing_key=WORK_QUEUE_NAME,
            body=message_body.encode('utf-8'),
            properties=pika.BasicProperties(
                delivery_mode=2,  # Lưu tin nhắn xuống đĩa cứng (persistent)
                content_type='application/json'
            )
        )

        event_id = event["event_id"]
        student_id = student["student_id"]
        full_name = student["full_name"]
        force_fail = student.get("force_fail", False)
        fail_flag_str = " [TEST FORCE_FAIL]" if force_fail else ""

        print(f" [->] Published | event_id={event_id} | Student: {student_id} - {full_name}{fail_flag_str}")

    print("\n[+] Đã phát toàn bộ sự kiện thành công.")
    connection.close()

if __name__ == "__main__":
    main()
