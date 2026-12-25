"""
Efek kamera pakai gestur tangan.
  Jempol ke bawah        -> Badai hujan
  Tangan bentuk hati     -> Love
  ILY pakai 2 tangan     -> Disco
Tekan Q atau ESC buat keluar. Tekan 1/2/3 buat tes efek tanpa gestur.

Install (Python 3.9 - 3.12):
  pip install mediapipe==0.10.21 opencv-contrib-python==4.11.0.86
"""
import math
import random
import time

import cv2
import numpy as np

DURASI = 6.0       # lama efek (detik)
TAHAN = 6          # gestur harus kebaca sekian frame berturut-turut
KAMERA = 0         # ganti 1 kalau kamera salah


def jarak(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def lurus(p, tip, pip):
    """Jari dianggap lurus kalau ujungnya lebih jauh dari pergelangan."""
    return jarak(p[tip], p[0]) > jarak(p[pip], p[0]) * 1.15


def jempol_bawah(p):
    ukuran = jarak(p[0], p[9])
    jari_nekuk = not any(lurus(p, t, t - 2) for t in (8, 12, 16, 20))
    ke_bawah = p[4][1] - p[2][1] > ukuran * 0.5
    return jari_nekuk and ke_bawah


def ily(p):
    jempol = jarak(p[4], p[9]) > jarak(p[0], p[9]) * 0.8
    return (jempol and lurus(p, 8, 6) and lurus(p, 20, 18)
            and not lurus(p, 12, 10) and not lurus(p, 16, 14))


def hati(a, b):
    ukuran = (jarak(a[0], a[9]) + jarak(b[0], b[9])) / 2
    telunjuk = jarak(a[8], b[8]) < ukuran * 0.6
    jempol = jarak(a[4], b[4]) < ukuran * 0.6
    jempol_di_bawah = (a[4][1] + b[4][1]) > (a[8][1] + b[8][1]) + ukuran * 0.6
    return telunjuk and jempol and jempol_di_bawah


def deteksi(tangan):
    if len(tangan) == 2:
        if hati(*tangan):
            return "LOVE"
        if all(ily(p) for p in tangan):
            return "DISCO"
    if any(jempol_bawah(p) for p in tangan):
        return "BADAI HUJAN"
    return None


def efek_hujan(img, t):
    h, w = img.shape[:2]
    img = cv2.convertScaleAbs(img, alpha=0.5)
    for _ in range(450):
        x, y = random.randrange(w), random.randrange(h)
        p = random.randint(10, 30)
        cv2.line(img, (x, y), (x - p // 5, y + p), (210, 200, 190), 1, cv2.LINE_AA)
    if random.random() < 0.05:  # kilat
        img = cv2.convertScaleAbs(img, alpha=1.3, beta=90)
    return img


def gambar_hati(img, x, y, s, warna):
    t = np.linspace(0, 2 * math.pi, 30)
    px = x + s * 16 * np.sin(t) ** 3 / 16
    py = y - s * (13 * np.cos(t) - 5 * np.cos(2 * t)
                  - 2 * np.cos(3 * t) - np.cos(4 * t)) / 16
    pts = np.column_stack((px, py)).astype(np.int32)
    cv2.fillPoly(img, [pts], warna, cv2.LINE_AA)
    cv2.polylines(img, [pts], True, (255, 235, 255), 1, cv2.LINE_AA)


def efek_love(img, t):
    h, w = img.shape[:2]
    pink = np.full_like(img, (180, 40, 255))
    img = cv2.addWeighted(img, 0.7, pink, 0.3, 0)
    rnd = random.Random(7)
    for _ in range(60):
        x0, y0 = rnd.random() * w, rnd.random() * h
        laju, s = rnd.uniform(50, 160), rnd.randint(8, 28)
        x = x0 + math.sin(t * 3 + x0) * 15
        y = (y0 - t * laju) % (h + 60) - 30
        warna = rnd.choice([(90, 40, 240), (180, 90, 255), (230, 170, 255)])
        gambar_hati(img, x, y, s, warna)
    return img


def efek_disco(img, t):
    h, w = img.shape[:2]
    lampu = np.zeros_like(img)
    bola = (w // 2, 50)
    for i in range(14):
        hsv = np.uint8([[[(i * 13 + int(t * 80)) % 180, 255, 255]]])
        warna = tuple(int(c) for c in cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)[0, 0])
        sudut = i / 14 * math.pi + math.sin(t * 2 + i) * 0.25
        ujung = (int(bola[0] + math.cos(sudut) * w * 1.5),
                 int(bola[1] + math.sin(sudut) * w * 1.5))
        cv2.line(lampu, bola, ujung, warna, 12, cv2.LINE_AA)
        titik = (random.randrange(w), random.randrange(h))
        cv2.circle(lampu, titik, random.randint(5, 14), warna, -1, cv2.LINE_AA)
    img = cv2.addWeighted(img, 0.75, lampu, 0.8, 0)
    cv2.circle(img, bola, 40, (170, 170, 170), -1, cv2.LINE_AA)
    for dx in range(-30, 31, 12):
        for dy in range(-30, 31, 12):
            if dx * dx + dy * dy < 1300:
                c = random.randint(120, 255)
                cv2.rectangle(img, (bola[0] + dx - 4, bola[1] + dy - 4),
                              (bola[0] + dx + 4, bola[1] + dy + 4), (c, c, c), -1)
    return img


EFEK = {"BADAI HUJAN": efek_hujan, "LOVE": efek_love, "DISCO": efek_disco}


def tulis(img, teks, y, warna):
    cv2.putText(img, teks, (10, y), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 0, 0), 3, cv2.LINE_AA)
    cv2.putText(img, teks, (10, y), cv2.FONT_HERSHEY_SIMPLEX, 0.55, warna, 1, cv2.LINE_AA)


def main():
    import mediapipe as mp

    cap = cv2.VideoCapture(KAMERA)
    if not cap.isOpened():
        raise SystemExit("Kamera nggak kebuka. Coba ganti KAMERA = 1.")

    aktif, mulai = None, 0.0
    calon, hitung = None, 0

    with mp.solutions.hands.Hands(max_num_hands=2, min_detection_confidence=0.6,
                                  min_tracking_confidence=0.5) as hands:
        while True:
            ok, img = cap.read()
            if not ok:
                break
            img = cv2.flip(img, 1)
            h, w = img.shape[:2]
            hasil = hands.process(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
            tangan = [[(l.x * w, l.y * h) for l in t.landmark]
                      for t in (hasil.multi_hand_landmarks or [])]

            g = deteksi(tangan)
            hitung = hitung + 1 if g and g == calon else 1
            calon = g
            sekarang = time.time()
            if g and hitung >= TAHAN and aktif is None:
                aktif, mulai = g, sekarang

            if aktif and sekarang - mulai > DURASI:
                aktif = None
            if aktif:
                img = EFEK[aktif](img, sekarang - mulai)
            else:  # titik di ujung jari
                for p in tangan:
                    for i in (4, 8, 12, 16, 20):
                        cv2.circle(img, (int(p[i][0]), int(p[i][1])), 6, (190, 255, 80), -1)

            tulis(img, "Thumbs down=Badai | Heart hands=Love | ILY 2 tangan=Disco",
                  22, (255, 255, 255))
            if aktif:
                tulis(img, f"Efek: {aktif} ({DURASI - (sekarang - mulai):.1f}s)",
                      46, (0, 165, 255))

            cv2.imshow("Efek Tangan", img)
            tombol = cv2.waitKey(1) & 0xFF
            if tombol in (27, ord("q")):
                break
            if tombol in (ord("1"), ord("2"), ord("3")):
                aktif, mulai = list(EFEK)[tombol - ord("1")], time.time()

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
