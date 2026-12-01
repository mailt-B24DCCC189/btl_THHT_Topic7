import sys
import os
import json

# Thêm thư mục gốc vào PYTHONPATH để import module common
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from common.config import get_rabbitmq_connection, FANOUT_EXCHANGE_NAME, load_mock_students, create_student_enrolled_event
import pika

def main():
    print("=" * 70)
    print(" [SCENARIO 2 - PUBLISH/SUBSCRIBE] ACADEMIC PUBLISHER")
    print("=" * 70)

    connection = get_rabbitmq_connection()
    channel = connection.channel()

    # Khai báo Fanout Exchange bền vững (durable=True)
    channel.exchange_declare(
        exchange=FANOUT_EXCHANGE_NAME,
        exchange_type='fanout',
        durable=True
    )

    students = load_mock_students()
    print(f"[*] Đã tải {len(students)} sinh viên từ mock data.")
    print(f"[*] Bắt đầu phát sự kiện tới Fanout Exchange '{FANOUT_EXCHANGE_NAME}'...\n")

    for student in students:
        event = create_student_enrolled_event(student)
        message_body = json.dumps(event, ensure_ascii=False)

        # Phát sự kiện tới Fanout Exchange (routing_key="" vì fanout gửi tới tất cả queue đã bind)
        channel.basic_publish(
            exchange=FANOUT_EXCHANGE_NAME,
            routing_key='',
            body=message_body.encode('utf-8'),
            properties=pika.BasicProperties(
                delivery_mode=2,  # Persistent message
                content_type='application/json'
            )
        )

        event_id = event["event_id"]
        student_id = student["student_id"]
        full_name = student["full_name"]

        print(f" [->] Broadcast | event_id={event_id} | Student: {student_id} - {full_name}")

    print("\n[+] Đã phát tất cả sự kiện tới Fanout Exchange thành công.")
    connection.close()

if __name__ == "__main__":
    main()
