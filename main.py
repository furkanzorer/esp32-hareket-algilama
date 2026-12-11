import cv2
import serial
import time
import subprocess
import webbrowser
from datetime import datetime
from tinydb import TinyDB

# --- AYARLAR ---
PORT = "COM6"
BAUD = 9600
ACILACAK_URL = "https://www.google.com"
CHROME_BEKLEME_SURESI = 30


esp = serial.Serial(PORT, BAUD, timeout=1)
time.sleep(2)

db = TinyDB("veritabani.json")


def chrome_ac(url):
    """Windows'ta doğrudan Chrome'u açar, bulamazsa varsayılan tarayıcıyı kullanır."""
    try:
        subprocess.Popen(["cmd", "/c", "start", "chrome", url])
    except Exception:
        webbrowser.open(url)



cap = cv2.VideoCapture(0)
ret, kare1 = cap.read()
gri1 = cv2.cvtColor(kare1, cv2.COLOR_BGR2GRAY)
gri1 = cv2.GaussianBlur(gri1, (21, 21), 0)

onceki_durum = False
son_chrome_zamani = 0

print("Sistem hazır. Çıkmak için 'q', son kayıtları görmek için 'r' tuşuna basın.")

while True:
    ret, kare2 = cap.read()
    if not ret:
        break

    gri2 = cv2.cvtColor(kare2, cv2.COLOR_BGR2GRAY)
    gri2 = cv2.GaussianBlur(gri2, (21, 21), 0)

   
    fark = cv2.absdiff(gri1, gri2)
    _, esik = cv2.threshold(fark, 25, 255, cv2.THRESH_BINARY)
    hareket_miktari = cv2.countNonZero(esik)

    hareket_var = hareket_miktari > 5000

    
    if hareket_var != onceki_durum:
        zaman = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        if hareket_var:
            esp.write(b"1")
            db.insert({"zaman": zaman, "durum": "Hareket Algilandi", "led": "ACIK"})
            print(f"[{zaman}] Hareket ALGILANDI -> LED AÇIK")

            
            simdi = time.time()
            if simdi - son_chrome_zamani > CHROME_BEKLEME_SURESI:
                chrome_ac(ACILACAK_URL)
                son_chrome_zamani = simdi
                print(f"[{zaman}] Chrome açıldı -> {ACILACAK_URL}")
        else:
            esp.write(b"0")
            db.insert({"zaman": zaman, "durum": "Hareket Yok", "led": "KAPALI"})
            print(f"[{zaman}] Hareket YOK -> LED KAPALI")

        onceki_durum = hareket_var

    
    yazi = "HAREKET VAR" if hareket_var else "SABIT"
    renk = (0, 0, 255) if hareket_var else (0, 255, 0)
    cv2.putText(kare2, yazi, (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 1, renk, 2)

    cv2.imshow("Hareket Algilama", kare2)
    gri1 = gri2

    tus = cv2.waitKey(30) & 0xFF
    if tus == ord("q"):
        break
    elif tus == ord("r"):
        print("\n--- Son 5 Kayıt ---")
        for kayit in db.all()[-5:]:
            print(kayit)
        print("-------------------\n")


esp.write(b"0")
esp.close()
cap.release()
cv2.destroyAllWindows()
