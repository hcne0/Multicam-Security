import cv2
from ultralytics import YOLO
import requests  # pip install requests
import winsound
import threading
import time
import os

# --- TELEGRAM CONFIGURATION ---
TELEGRAM_BOT_TOKEN = "PASTE_YOUR_TOKEN_HERE" 
TELEGRAM_CHAT_ID = "PASTE_YOUR_CHAT_ID_HERE"

# --- SETTINGS ---
VIDEO_SOURCE = "test_video.mp4" # Use 0 for Webcam
ALERT_COOLDOWN = 10 
CONFIDENCE_LEVEL = 0.35 

print("Starting Telegram Security System...")
model = YOLO("yolov8n.pt") 
alarm_active = False
last_alert_time = 0

def send_telegram_alert(photo_path):
    """Sends the intruder photo to your Telegram."""
    print("🚀 Sending Telegram Photo...")
    try:
        url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendPhoto"
        with open(photo_path, 'rb') as f:
            data = {"chat_id": TELEGRAM_CHAT_ID, "caption": "🚨 INTRUDER DETECTED! 🚨"}
            files = {"photo": f}
            requests.post(url, data=data, files=files)
        print("✅ Telegram Sent Successfully!")
    except Exception as e:
        print(f"❌ Telegram Failed: {e}")

def play_alarm_sound():
    global alarm_active
    try:
        winsound.Beep(2500, 1000)
    except: pass
    alarm_active = False

def main():
    global alarm_active, last_alert_time
    
    # Handle webcam (int) or file (str)
    source = int(VIDEO_SOURCE) if str(VIDEO_SOURCE).isdigit() else VIDEO_SOURCE
    cap = cv2.VideoCapture(source)

    if not cap.isOpened():
        print(f"❌ Error: Cannot open source {source}")
        return

    while True:
        ret, frame = cap.read()
        if not ret: break

        frame = cv2.resize(frame, (1020, 600))
        results = model(frame, stream=True, conf=CONFIDENCE_LEVEL, verbose=False)
        person_detected = False

        for r in results:
            for box in r.boxes:
                if int(box.cls[0]) == 0:
                    person_detected = True
                    x1, y1, x2, y2 = map(int, box.xyxy[0])
                    cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 0, 255), 2)
                    cv2.putText(frame, "INTRUDER", (x1, y1-10), cv2.FONT_HERSHEY_SIMPLEX, 1, (0,0,255), 2)

        if person_detected:
            if (time.time() - last_alert_time) > ALERT_COOLDOWN:
                last_alert_time = time.time()
                
                # 1. Capture Photo
                img_name = "intruder_detected.jpg"
                cv2.imwrite(img_name, frame)
                
                # 2. Send via Telegram
                threading.Thread(target=send_telegram_alert, args=(img_name,)).start()
            
            if not alarm_active:
                alarm_active = True
                threading.Thread(target=play_alarm_sound).start()

        cv2.imshow("Security Feed", frame)
        if cv2.waitKey(1) & 0xFF == ord('q'): break

    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()