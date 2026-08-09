import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import cv2
from ultralytics import YOLO
import requests
from playsound import playsound
import threading
import time
import os

# --- GLOBAL VARIABLES ---
running = False
alarm_active = False
location_alert_times = {} 
ALERT_COOLDOWN = 10 

print("Loading AI Model...")
model = YOLO("yolov8n.pt") 

# --- AUDIO & TELEGRAM FUNCTIONS ---
def play_alarm_sound(alarm_path):
    global alarm_active
    if os.path.exists(alarm_path):
        try: playsound(alarm_path)
        except: pass
    alarm_active = False

def send_telegram(token, chat_id, location_name, photo_path):
    try:
        url = f"https://api.telegram.org/bot{token}/sendPhoto"
        with open(photo_path, 'rb') as f:
            caption = f"🚨 INTRUDER at {location_name}! 🚨"
            requests.post(url, data={"chat_id": chat_id, "caption": caption}, files={"photo": f})
        print(f"✅ Telegram sent for {location_name}")
    except Exception as e:
        print(f"❌ Telegram Error: {e}")

# --- CORE LOGIC ---
def monitor_camera(source, loc_name, token, chat_id, alarm_path):
    global running, alarm_active, location_alert_times
    
    # Handle Numeric vs File Source
    if str(source).isdigit(): 
        source = int(source)
    
    cap = cv2.VideoCapture(source)
    if not cap.isOpened(): 
        print(f"❌ Fail: {loc_name}")
        return

    while running:
        ret, frame = cap.read()
        if not ret: break
        
        frame = cv2.resize(frame, (640, 480))
        results = model(frame, stream=True, conf=0.35, verbose=False)
        person_detected = False

        for r in results:
            for box in r.boxes:
                if int(box.cls[0]) == 0:
                    person_detected = True
                    x1, y1, x2, y2 = map(int, box.xyxy[0])
                    cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 0, 255), 2)
                    cv2.putText(frame, "INTRUDER", (x1, y1-10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0,0,255), 2)

        if person_detected:
            curr = time.time()
            last = location_alert_times.get(loc_name, 0)
            
            if (curr - last) > ALERT_COOLDOWN:
                location_alert_times[loc_name] = curr
                fname = f"alert_{loc_name}.jpg"
                cv2.imwrite(fname, frame)
                threading.Thread(target=send_telegram, args=(token, chat_id, loc_name, fname)).start()
            
            if not alarm_active:
                alarm_active = True
                threading.Thread(target=play_alarm_sound, args=(alarm_path,)).start()

        cv2.imshow(f"Cam: {loc_name}", frame)
        if cv2.waitKey(1) & 0xFF == ord('q'): break
    cap.release(); cv2.destroyAllWindows()

# --- GUI LOGIC ---
def add_cam():
    if entry_name.get() and entry_src.get():
        tree.insert("", "end", values=(entry_name.get(), entry_src.get()))
        # Do not clear source automatically so user can re-use it if needed, or clear it:
        entry_name.delete(0, "end"); entry_src.delete(0, "end")
    else:
        messagebox.showwarning("Error", "Name and Source are required.")

def remove_cam():
    for s in tree.selection(): tree.delete(s)

def start_all():
    global running
    if running: return
    token = entry_token.get().strip(); chat_id = entry_id.get().strip()
    
    if not token or not chat_id: 
        messagebox.showerror("Error", "Telegram details missing!"); return
    
    # Check if camera list is empty
    if not tree.get_children():
        messagebox.showwarning("Error", "Please add at least one camera.")
        return

    running = True
    btn_start.config(state="disabled", bg="gray"); btn_stop.config(state="normal", bg="red")
    
    for item in tree.get_children():
        vals = tree.item(item)['values']
        threading.Thread(target=monitor_camera, args=(vals[1], vals[0], token, chat_id, entry_alarm.get()), daemon=True).start()

def stop_all():
    global running; running = False
    btn_start.config(state="normal", bg="green"); btn_stop.config(state="disabled", bg="gray")

def browse_file(entry_widget): 
    f = filedialog.askopenfilename() 
    if f: 
        entry_widget.delete(0,"end")
        entry_widget.insert(0,f)

# --- UI BUILD ---
root = tk.Tk(); root.title("Multi-Cam Telegram Security"); root.geometry("600x650")

# 1. Telegram Settings
frame_conf = tk.LabelFrame(root, text="Telegram Settings", padx=10, pady=10)
frame_conf.pack(fill="x", padx=10)
tk.Label(frame_conf, text="Bot Token:").grid(row=0, column=0)
entry_token = tk.Entry(frame_conf, width=40); entry_token.grid(row=0, column=1)
tk.Label(frame_conf, text="Chat ID:").grid(row=1, column=0)
entry_id = tk.Entry(frame_conf, width=40); entry_id.grid(row=1, column=1)

# 2. General Settings
frame_gen = tk.LabelFrame(root, text="General", padx=10, pady=5)
frame_gen.pack(fill="x", padx=10)
tk.Label(frame_gen, text="Alarm File:").pack(side="left")
entry_alarm = tk.Entry(frame_gen, width=30); entry_alarm.insert(0, "alarm.mp3"); entry_alarm.pack(side="left", padx=5)
tk.Button(frame_gen, text="Browse", command=lambda: browse_file(entry_alarm)).pack(side="left")

# 3. Add Camera Section (UPDATED)
frame_add = tk.LabelFrame(root, text="Add Camera", padx=10, pady=5)
frame_add.pack(fill="x", padx=10)

tk.Label(frame_add, text="Name:").pack(side="left")
entry_name = tk.Entry(frame_add, width=15)
entry_name.pack(side="left", padx=5)

tk.Label(frame_add, text="Source:").pack(side="left")
entry_src = tk.Entry(frame_add, width=15)
entry_src.pack(side="left", padx=5)

# --- NEW BROWSE BUTTON HERE ---
tk.Button(frame_add, text="Browse", command=lambda: browse_file(entry_src)).pack(side="left", padx=2)
# ------------------------------

tk.Button(frame_add, text="+ Add", bg="#d1e7dd", command=add_cam).pack(side="left", padx=10)

# 4. Camera List
tree = ttk.Treeview(root, columns=("n","s"), show="headings", height=5)
tree.heading("n", text="Name"); tree.heading("s", text="Source")
tree.pack(fill="both", expand=True, padx=10, pady=5)
tk.Button(root, text="Remove Selected", command=remove_cam).pack()

# 5. Controls
btn_start = tk.Button(root, text="START SYSTEM", bg="green", fg="white", font=("bold", 12), command=start_all)
btn_start.pack(fill="x", padx=20, pady=5)
btn_stop = tk.Button(root, text="STOP SYSTEM", bg="gray", fg="white", font=("bold", 12), command=stop_all, state="disabled")
btn_stop.pack(fill="x", padx=20, pady=5)

root.mainloop()