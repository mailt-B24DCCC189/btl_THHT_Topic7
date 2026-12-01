import sys
import os
import json

# Thêm thư mục gốc vào PYTHONPATH để import module common
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from common.config import get_rabbitmq_connection, FANOUT_EXCHANGE_NAME, create_student_enrolled_event
import pika

def main():
    print("=" * 70)
    print(" [SCENARIO 2 - PUB/SUB] TRIGGER NEW EVENT (Sinh viên mới: SV2026007)")
    print("=" * 70)

    connection = get_rabbitmq_connection()
    channel = connection.channel()

    # Khai báo Fanout Exchange
    channel.exchange_declare(
        exchange=FANOUT_EXCHANGE_NAME,
        exchange_type='fanout',
        durable=True
    )

    # Giả lập 1 sinh viên mới nhập học
    new_student = {
        "student_id": "SV2026007",
        "full_name": "Trịnh Văn Giang",
        "major": "Khoa học dữ liệu",
        "tuition_fee": 18000000,
        "email": "giang.tv2026007@sis.hust.edu.vn",
        "force_fail": False
    }

    event = create_student_enrolled_event(new_student)
    message_body = json.dumps(event, ensure_ascii=False)

    channel.basic_publish(
        exchange=FANOUT_EXCHANGE_NAME,
        routing_key='',
        body=message_body.encode('utf-8'),
        properties=pika.BasicProperties(
            delivery_mode=2,
            content_type='application/json'
        )
    )

    event_id = event["event_id"]
    print(f" [->] Triggered New Event | event_id={event_id} | Student: SV2026007 - Trịnh Văn Giang")
    print(" [i] Tất cả các Subscriber đang kết nối (bao gồm Audit Subscriber mới thêm) sẽ nhận được bản sao của sự kiện này!\n")

    connection.close()

if __name__ == "__main__":
    main()
