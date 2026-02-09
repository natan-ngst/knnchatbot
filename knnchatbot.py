import json
import tkinter as tk
from sklearn.neighbors import KNeighborsClassifier
from sklearn.feature_extraction.text import CountVectorizer
from gtts import gTTS
from playsound import playsound
import os
import uuid
import speech_recognition as sr
from PIL import Image, ImageTk
import threading
import re
from datetime import datetime

# ================= MEMORY & CONTEXT =================
user_name = None
last_topic = None

# ================= TTS =================
def speak_async(text):
    def run():
        try:
            filename = f"tts_{uuid.uuid4()}.mp3"
            tts = gTTS(text=text, lang="id")
            tts.save(filename)
            playsound(filename)
            os.remove(filename)
        except:
            pass
    threading.Thread(target=run, daemon=True).start()

# ================= HITUNG =================
def hitung_matematika(text):
    pola = r'(\d+)\s*(\+|\-|\*|x|kali|/|bagi)\s*(\d+)'
    cocok = re.search(pola, text.lower())

    if cocok:
        a = float(cocok.group(1))
        op = cocok.group(2)
        b = float(cocok.group(3))

        if op == '+': return f"Hasilnya adalah {a + b}"
        if op == '-': return f"Hasilnya adalah {a - b}"
        if op in ['*','x','kali']: return f"Hasilnya adalah {a * b}"
        if op in ['/','bagi']: return "Tidak bisa dibagi nol." if b == 0 else f"Hasilnya adalah {a / b}"

    return None

# ================= NAMA =================
def deteksi_nama(text):
    global user_name
    pola = r"(nama saya|saya bernama|saya adalah)\s+([a-zA-Z ]+)"
    cocok = re.search(pola, text.lower())

    if cocok:
        user_name = cocok.group(2).title()
        return f"Halo {user_name}, senang berkenalan denganmu 😄"

    if "siapa nama saya" in text.lower():
        return f"Nama kamu adalah {user_name}" if user_name else "Kamu belum menyebutkan namamu."

    return None

# ================= WAKTU =================
def deteksi_waktu(text):
    sekarang = datetime.now()

    if "jam" in text.lower():
        return f"Sekarang jam {sekarang.strftime('%H:%M:%S')}"

    if "tanggal" in text.lower() or "hari ini" in text.lower():
        return f"Hari ini {sekarang.strftime('%A, %d %B %Y')}"

    return None

# ================= CONTEXT =================
def deteksi_context(text):
    global last_topic

    if "jadwal" in text.lower():
        last_topic = "jadwal"

    if "tugas" in text.lower():
        last_topic = "tugas"

    if "kapan" in text.lower() and last_topic == "jadwal":
        return "Jadwal konsultasi dosen hari Selasa dan Kamis pukul 10.00–12.00."

    return None

# ================= LOAD DATA =================
with open("chatbot_data.json", "r", encoding="utf-8") as f:
    data = json.load(f)

questions = [d["question"] for d in data]
answers = [d["answer"] for d in data]

vectorizer = CountVectorizer()
X = vectorizer.fit_transform(questions)

model = KNeighborsClassifier(n_neighbors=1)
model.fit(X, answers)

def get_response(text):
    vec = vectorizer.transform([text])
    return model.predict(vec)[0]

# ================= WINDOW =================
root = tk.Tk()
root.title("AI Chatbot Akademik")
root.geometry("380x640")
root.configure(bg="#f5f6fa")
root.resizable(False, False)

# ================= HEADER =================
header = tk.Frame(root, bg="#3f5efb", height=90)
header.pack(fill=tk.X)

bot_logo = ImageTk.PhotoImage(Image.open("avatar_bot.png").resize((50, 50)))
tk.Label(header, image=bot_logo, bg="#3f5efb").pack(pady=20)

# ================= CHAT =================
canvas = tk.Canvas(root, bg="#f5f6fa", highlightthickness=0)
canvas.pack(fill=tk.BOTH, expand=True)

chat_frame = tk.Frame(canvas, bg="#f5f6fa")
chat_window = canvas.create_window((0, 0), window=chat_frame, anchor="nw")

def resize_chat_frame(event):
    canvas.itemconfig(chat_window, width=event.width)

canvas.bind("<Configure>", resize_chat_frame)

bot_avatar = ImageTk.PhotoImage(Image.open("avatar_bot.png").resize((36, 36)))
user_avatar = ImageTk.PhotoImage(Image.open("avatar_user.png").resize((36, 36)))

def scroll_update():
    canvas.update_idletasks()
    canvas.configure(scrollregion=canvas.bbox("all"))
    canvas.yview_moveto(1)

# ================= BUBBLE =================
def bot_bubble(text):
    frame = tk.Frame(chat_frame, bg="#f5f6fa")
    frame.pack(fill=tk.X, pady=6)
    tk.Label(frame, image=bot_avatar, bg="#f5f6fa").pack(side=tk.LEFT, padx=(12,6))
    bubble = tk.Label(frame, text=text, bg="#e4e6eb", fg="#333",
                      font=("Segoe UI", 10), wraplength=220, justify="left",
                      padx=12, pady=8)
    bubble.pack(side=tk.LEFT)
    scroll_update()
    root.after(50, lambda: speak_async(text))

def user_bubble(text):
    frame = tk.Frame(chat_frame, bg="#f5f6fa")
    frame.pack(fill=tk.X, pady=6)
    bubble = tk.Label(frame, text=text, bg="#3f5efb", fg="white",
                      font=("Segoe UI", 10), wraplength=220, justify="left",
                      padx=12, pady=8)
    bubble.pack(side=tk.RIGHT, padx=(0,6))
    tk.Label(frame, image=user_avatar, bg="#f5f6fa").pack(side=tk.RIGHT, padx=(0,12))
    scroll_update()

# ================= SEND =================
def send_text(text):
    if not text.strip():
        return

    user_bubble(text)

    for func in [hitung_matematika, deteksi_nama, deteksi_waktu, deteksi_context]:
        hasil = func(text)
        if hasil:
            bot_bubble(hasil)
            return

    bot_bubble(get_response(text.lower()))

def send(event=None):
    text = entry.get()
    entry.delete(0, tk.END)
    send_text(text)

# ================= MIC =================
recognizer = sr.Recognizer()

def speak_input():
    bot_bubble("Silakan bicara...")
    try:
        with sr.Microphone() as source:
            recognizer.adjust_for_ambient_noise(source, duration=0.5)
            audio = recognizer.listen(source, timeout=5, phrase_time_limit=7)
        text = recognizer.recognize_google(audio, language="id-ID")
        send_text(text)
    except:
        bot_bubble("Maaf, suara tidak jelas.")

# ================= INITIAL =================
bot_bubble("Halo, saya AI Chatbot Akademik. Siapa nama kamu?")

# ================= INPUT =================
input_bar = tk.Frame(root, bg="white", height=60)
input_bar.pack(fill=tk.X)

entry = tk.Entry(input_bar, font=("Segoe UI", 11), bd=0)
entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=10, pady=15)
entry.bind("<Return>", send)

tk.Button(input_bar, text="🎤", bg="#3f5efb", fg="white",
          font=("Segoe UI", 12), bd=0, command=speak_input).pack(side=tk.RIGHT, padx=5)

tk.Button(input_bar, text="➤", bg="#3f5efb", fg="white",
          font=("Segoe UI", 12, "bold"), bd=0, command=send).pack(side=tk.RIGHT, padx=5)

root.mainloop()
