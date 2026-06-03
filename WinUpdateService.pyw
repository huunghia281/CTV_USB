import telebot
import os
import time
import subprocess
import cv2
import psutil
import threading
import wmi
import pythoncom
from io import BytesIO

# --- CẤU HÌNH ---
TOKEN = '8796192201:AAEYBerFyqQQQEFxtVsMIxyH0JdAUqRFJxc'
YOUR_CHAT_ID = 6203273390 

# Thêm timeout lớn để "nhây" với wifi bệnh viện
bot = telebot.TeleBot(TOKEN, threaded=True, num_threads=10)

# 1. Hàm chụp ảnh và gửi (Dùng BytesIO để nhanh và không lỗi file)
def take_photo_and_send(chat_id):
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        bot.send_message(chat_id, "❌ Không mở được Webcam!")
        return

    time.sleep(2) # Chờ cam lấy nét và cân bằng sáng
    ret, frame = cap.read()
    cap.release()

    if ret:
        # Giảm chất lượng ảnh một chút (80%) để upload nhanh hơn trên Wifi yếu
        success, buffer = cv2.imencode('.jpg', frame, [int(cv2.IMWRITE_JPEG_QUALITY), 80])
        if success:
            photo_bytes = BytesIO(buffer)
            try:
                bot.send_photo(chat_id, photo_bytes, caption="📸 Kẻ vừa tác động vào máy đây sếp!", timeout=90)
            except Exception as e:
                bot.send_message(chat_id, f"❌ Lỗi gửi ảnh: {e}")
    else:
        bot.send_message(chat_id, "❌ Chụp ảnh thất bại!")

# 2. Hàm tắt màn hình (Dùng Popen để không gây treo script)
def turn_off_monitor():
    # Dùng lệnh ngắn gọn hơn để PowerShell không bị "nghĩ" quá lâu
    cmd = "powershell -WindowStyle Hidden -Command \"(Add-Type '[DllImport(\\\"user32.dll\\\")]public static extern int PostMessage(int hWnd, int hMsg, int wParam, int lParam);' -Name a -Passthru)::PostMessage(-1, 0x0112, 0xF170, 2)\""
    subprocess.Popen(cmd, shell=True)

# 3. Theo dõi sự kiện Mở Khóa (Unlock)
def watch_unlock():
    pythoncom.CoInitialize()
    c = wmi.WMI()
    watcher = c.watch_for(notification_type="Creation", wmi_class="Win32_NTLogEvent", EventCode=4801)
    while True:
        try:
            event = watcher()
            # Báo tin nhắn ngay lập tức
            bot.send_message(YOUR_CHAT_ID, "🔓 **CẢNH BÁO:** Máy tính vừa được mở khóa!", parse_mode='Markdown')
            # Chụp ảnh trong luồng riêng để Bot không bị khựng
            threading.Thread(target=take_photo_and_send, args=(YOUR_CHAT_ID,), daemon=True).start()
        except:
            pass

# 4. Thông báo khởi động
def startup_msg():
    time.sleep(20) # Chờ wifi bệnh viện ổn định
    try:
        bot.send_message(YOUR_CHAT_ID, "🚀 **Vệ sĩ PC đã Online!**\nMạng hiện tại: " + ("WiFi Bệnh Viện" if psutil.net_if_stats() else "Unknown"))
    except:
        pass

# --- XỬ LÝ LỆNH ---
@bot.message_handler(func=lambda message: message.chat.id == YOUR_CHAT_ID)
def handle_commands(message):
    if message.text == "🔒 Khóa & Tắt Màn Hình":
        bot.reply_to(message, "Đang khóa máy và tắt màn hình...")
        os.system("rundll32.exe user32.dll,LockWorkStation")
        time.sleep(2)
        turn_off_monitor()
        # Không cần thông báo hoàn tất ở đây vì lệnh đã đi rồi

    elif message.text == "📸 Chụp Webcam":
        # FIX TẠI ĐÂY: Gọi đúng tên hàm bạn đã định nghĩa ở trên
        threading.Thread(target=take_photo_and_send, args=(YOUR_CHAT_ID,), daemon=True).start()

    elif message.text == "📊 Tài nguyên":
        cpu = psutil.cpu_percent()
        ram = psutil.virtual_memory().percent
        bot.reply_to(message, f"📈 **Chỉ số:**\n🔹 CPU: {cpu}%\n🔹 RAM: {ram}%", parse_mode='Markdown')

    elif message.text == "/start":
        markup = telebot.types.ReplyKeyboardMarkup(resize_keyboard=True)
        markup.add("🔒 Khóa & Tắt Màn Hình")
        markup.add("📸 Chụp Webcam", "📊 Tài nguyên")
        bot.send_message(YOUR_CHAT_ID, "Bảng điều khiển của Nghĩa:", reply_markup=markup)

# Chạy các luồng
threading.Thread(target=startup_msg, daemon=True).start()
threading.Thread(target=watch_unlock, daemon=True).start()

print("Security Bot is Running on Hospital WiFi...")
bot.infinity_polling(timeout=10, long_polling_timeout=5)