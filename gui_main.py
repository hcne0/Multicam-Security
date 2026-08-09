import tkinter as tk
from tkinter import filedialog, messagebox
import cv2
from ultralytics import YOLO
import requests
import winsound
import threading
import time
import os

# --- GLOBAL VARIABLES ---
running = False
alarm_active = False
last_alert_time = 0
ALERT_COOLDOWN = 10 

print("Loading AI Model...")
model = YOLO("yolov8n.pt") 

def play_alarm_sound(alarm_path):
    global alarm_active
    try:
        if alarm_path.endswith(".wav"):
             winsound.PlaySound(alarm_path, winsound.SND_FILENAME)
        else:
             winsound.Beep(2500, 1000)
    except: pass
    alarm_active = False

def send_telegram(token, chat_id, photo_path):
    try:
        url = f"https://api.telegram.org/bot{token}/sendPhoto"
        with open(photo_path, 'rb') as f:
            data = {"chat_id": chat_id, "caption": "🚨 SECURITY ALERT: Intruder Detected!"}
            files = {"photo": f}
            requests.post(url, data=data, files=files)
        print("✅ Telegram Sent!")
    except Exception as e:
        print(f"❌ Error: {e}")

def run_detection(video_source, token, chat_id, alarm_path):
    global running, alarm_active, last_alert_time
    
    if str(video_source).isdigit(): video_source = int(video_source)
    cap = cv2.VideoCapture(video_source)
    
    if not cap.isOpened():
        messagebox.showerror("Error", "Cannot open camera.")
        running = False
        return

    while running:
        ret, frame = cap.read()
        if not ret: break

        frame = cv2.resize(frame, (1020, 600))
        results = model(frame, stream=True, conf=0.35, verbose=False)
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
                # Save & Send
                img_name = "alert.jpg"
                cv2.imwrite(img_name, frame)
                threading.Thread(target=send_telegram, args=(token, chat_id, img_name)).start()
            
            if not alarm_active:
                alarm_active = True
                threading.Thread(target=play_alarm_sound, args=(alarm_path,)).start()

        cv2.imshow("Security Monitor", frame)
        if cv2.waitKey(1) & 0xFF == ord('q'): break

    cap.release()
    cv2.destroyAllWindows()
    running = False
    btn_start.config(state=tk.NORMAL)
    btn_stop.config(state=tk.DISABLED)
    lbl_status.config(text="Stopped", fg="red")

# --- GUI ---
def start_system():
    global running
    token = entry_token.get()
    chat_id = entry_id.get()
    src = entry_cam.get()
    
    if not token or not chat_id:
        messagebox.showwarning("Error", "Please enter Token and Chat ID")
        return

    running = True
    btn_start.config(state=tk.DISABLED); btn_stop.config(state=tk.NORMAL)
    lbl_status.config(text="ARMED", fg="green")
    threading.Thread(target=run_detection, args=(src, token, chat_id, entry_alarm.get()), daemon=True).start()

def stop_system():
    global running; running = False
    lbl_status.config(text="Stopping...", fg="orange")

def browse_file(entry):
    f = filedialog.askopenfilename()
    if f: entry.delete(0, tk.END); entry.insert(0, f)

root = tk.Tk(); root.title("Telegram Security AI"); root.geometry("500x500")

tk.Label(root, text="Telegram Bot Token:").pack(pady=2)
entry_token = tk.Entry(root, width=50); entry_token.pack()

tk.Label(root, text="Telegram Chat ID:").pack(pady=2)
entry_id = tk.Entry(root, width=50); entry_id.pack()

tk.Label(root, text="Camera Source (0 for Webcam):").pack(pady=2)
frame_c = tk.Frame(root); frame_c.pack()
entry_cam = tk.Entry(frame_c, width=30); entry_cam.insert(0, "0"); entry_cam.pack(side="left")
tk.Button(frame_c, text="Browse", command=lambda: browse_file(entry_cam)).pack(side="left")

tk.Label(root, text="Alarm File:").pack(pady=2)
frame_a = tk.Frame(root); frame_a.pack()
entry_alarm = tk.Entry(frame_a, width=30); entry_alarm.insert(0, "alarm.mp3"); entry_alarm.pack(side="left")
tk.Button(frame_a, text="Browse", command=lambda: browse_file(entry_alarm)).pack(side="left")

tk.Label(root, text="---").pack(pady=10)
btn_start = tk.Button(root, text="START", bg="green", fg="white", command=start_system)
btn_start.pack(fill="x", padx=20, pady=5)
btn_stop = tk.Button(root, text="STOP", bg="red", fg="white", command=stop_system, state="disabled")
btn_stop.pack(fill="x", padx=20, pady=5)
lbl_status = tk.Label(root, text="Ready", fg="blue"); lbl_status.pack()

root.mainloop()