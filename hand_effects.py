"""
Hand Effects: efek kamera yang dikendalikan gestur tangan.
  Jempol ke bawah            -> tirai hujan
  Bentuk hati (2 tangan)     -> ledakan bunga pink
  Metal / rock (satu tangan) -> laser disco di belakang badan
Tombol: Q/ESC keluar, H tampil/sembunyikan garis tangan.

Install:  pip install mediapipe==0.10.21 opencv-python
"""
import math
import random
import time

import cv2
import mediapipe as mp
import numpy as np

CAMERA = 0          # ganti 1 / 2 kalau kamera tidak muncul
WIDTH, HEIGHT = 700, 525
HOLD = 0.8          # efek bertahan sekian detik setelah gestur hilang


def dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def one_hand_gesture(p):
    """p = 21 titik tangan dalam piksel."""
    palm = dist(p[0], p[9])
    up = [dist(p[t], p[0]) > dist(p[t - 2], p[0]) * 1.15 for t in (8, 12, 16, 20)]
    if up == [True, False, False, True]:
        return "disco"
    thumb_out = dist(p[4], p[17]) > dist(p[3], p[17]) * 1.1
    if not any(up) and thumb_out and p[4][1] > p[2][1] + 0.4 * palm:
        return "rain"
    return None


def heart_center(a, b):
    """Titik tengah hati kalau kedua tangan membentuk hati, selain itu None."""
    palm = (dist(a[0], a[9]) + dist(b[0], b[9])) / 2
    index_touch = dist(a[8], b[8]) < 0.7 * palm
    thumb_touch = dist(a[4], b[4]) < 0.7 * palm
    index_above = (a[8][1] + b[8][1]) < (a[4][1] + b[4][1]) - 0.6 * palm
    if index_touch and thumb_touch and index_above:
        pts = (a[8], b[8], a[4], b[4])
        return (sum(p[0] for p in pts) / 4, sum(p[1] for p in pts) / 4)
    return None


class Rain:
    """Tirai hujan: mulai dari atas lalu memenuhi layar."""

    def __init__(self):
        self.drops = []
        self.level = 0.0

    def new(self):
        near = random.random() < 0.2
        return [random.uniform(0, WIDTH), random.uniform(-220, -20),
                random.uniform(50, 190), random.uniform(22, 40), 4 if near else random.choice((1, 2))]

    def draw(self, frame, active):
        self.level = min(1.0, self.level + 0.08) if active else max(0.0, self.level - 0.08)
        if active:
            self.drops += [self.new() for _ in range(18) if len(self.drops) < 300]
        if not self.drops and not self.level:
            return frame
        if self.level:  # latar jadi pucat dan berkabut
            gray = cv2.cvtColor(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR)
            frame = cv2.addWeighted(frame, 1 - 0.5 * self.level, gray, 0.4 * self.level, 8 * self.level)
        layer = np.zeros_like(frame)
        for d in self.drops:
            x, y, length, speed, thick = d
            cv2.line(layer, (int(x), int(y)), (int(x), int(y + length)),
                     (245, 238, 235), thick, cv2.LINE_AA)
            d[1] += speed
        self.drops = [d for d in self.drops if d[1] < HEIGHT]
        layer = cv2.GaussianBlur(layer, (3, 9), 0)
        return cv2.addWeighted(frame, 1.0, layer, 0.65, 0)


def heart_shape(x, y, r):
    t = np.linspace(0, 2 * math.pi, 24)
    px = 16 * np.sin(t) ** 3
    py = -(13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t))
    return np.stack([x + px * r / 16, y + py * r / 16], 1).astype(np.int32)


class Flowers:
    """Air mancur hati dan bunga pink yang naik dari bentuk hati."""
    COLORS = [(203, 140, 255), (220, 175, 255), (180, 105, 255), (240, 215, 255)]

    def __init__(self):
        self.items = []

    def spawn(self, c, n=3):
        for _ in range(n):
            life = random.randint(25, 50)
            self.items.append([c[0] + random.uniform(-14, 14), c[1] - 8,
                               random.uniform(-1.4, 1.4), random.uniform(-7, -2.5),
                               random.uniform(5, 13), random.uniform(0, 6.3), life,
                               random.choice(self.COLORS), random.random() < 0.55])

    def draw(self, frame):
        if not self.items:
            return frame
        glow = np.zeros_like(frame)
        for f in self.items:
            x, y, vx, vy, r, rot, life, color, is_heart = f
            r = r * min(1.0, life / 15)
            if is_heart:
                pts = heart_shape(x, y, r)
                cv2.fillPoly(frame, [pts], color, cv2.LINE_AA)
                cv2.fillPoly(glow, [pts], color)
            else:
                for k in range(5):
                    a = rot + k * 2 * math.pi / 5
                    c = (int(x + math.cos(a) * r * 0.65), int(y + math.sin(a) * r * 0.65))
                    cv2.circle(frame, c, max(1, int(r * 0.5)), color, -1, cv2.LINE_AA)
                    cv2.circle(glow, c, max(1, int(r * 0.7)), color, -1)
                cv2.circle(frame, (int(x), int(y)), max(1, int(r * 0.3)), (255, 245, 255), -1)
            f[0] += vx + math.sin(life * 0.3) * 0.8
            f[1] += vy
            f[3] += 0.07
            f[5] += 0.12
            f[6] -= 1
        self.items = [f for f in self.items if f[6] > 0]
        return cv2.add(frame, cv2.GaussianBlur(glow, (0, 0), 7) // 4)


DISCO_HUES = [22, 38, 70, 90, 108]  # kuning, lime, hijau, toska, biru
STARS = [(random.randrange(WIDTH), random.randrange(HEIGHT), random.random() * 6) for _ in range(90)]


def disco(frame, mask, t, level):
    """Sinar neon di belakang badan, warna berganti halus, plus glow di tepi badan."""
    step = t / 0.8
    i = int(step) % len(DISCO_HUES)
    a, b = DISCO_HUES[i], DISCO_HUES[(i + 1) % len(DISCO_HUES)]
    hue = int(a + ((b - a + 90) % 180 - 90) * (step % 1)) % 180
    color = tuple(int(v) for v in cv2.cvtColor(np.uint8([[[hue, 210, 255]]]), cv2.COLOR_HSV2BGR)[0, 0])

    lasers = np.zeros_like(frame)
    ox, oy = WIDTH // 2, int(HEIGHT * 0.5)
    for k in range(13):
        ang = k * 2 * math.pi / 13 + t * 0.35
        end = (int(ox + math.cos(ang) * WIDTH), int(oy + math.sin(ang) * WIDTH))
        side = (int(-math.sin(ang) * 16), int(math.cos(ang) * 16))
        beam = np.array([(ox, oy), (end[0] + side[0], end[1] + side[1]),
                         (end[0] - side[0], end[1] - side[1])])
        cv2.fillConvexPoly(lasers, beam, color, cv2.LINE_AA)
        cv2.line(lasers, (ox, oy), end, (215, 255, 255) if hue < 45 else (255, 255, 220), 2, cv2.LINE_AA)

    bg = cv2.addWeighted(frame, 0.2, np.full_like(frame, color), 0.18, 0)
    bg = cv2.add(bg, cv2.add(cv2.GaussianBlur(lasers, (0, 0), 14), cv2.GaussianBlur(lasers, (0, 0), 2)))
    for x, y, phase in STARS:
        if math.sin(t * 5 + phase) > 0:
            cv2.circle(bg, (x, y), 1 if phase < 4 else 2, (255, 255, 255), -1, cv2.LINE_AA)

    alpha = cv2.GaussianBlur(mask, (9, 9), 0)[..., None]
    out = frame * alpha + bg * (1 - alpha)
    rim = np.clip(cv2.GaussianBlur(mask, (0, 0), 9) - mask, 0, 1)[..., None]
    out = np.clip(out + rim * np.float32(color) * 1.6, 0, 255)
    return cv2.addWeighted(out.astype(np.uint8), level, frame, 1 - level, 0)


def draw_skeleton(frame, p, connections):
    pts = [(int(x), int(y)) for x, y in p]
    for a, b in list(connections) + [(0, 9), (0, 13), (1, 5)]:
        cv2.line(frame, pts[a], pts[b], (235, 240, 255), 1, cv2.LINE_AA)
    for i, q in enumerate(pts):
        cv2.circle(frame, q, 4 if i in (4, 8, 12, 16, 20) else 2, (255, 255, 255), -1, cv2.LINE_AA)


def main():
    cap = cv2.VideoCapture(CAMERA)
    if not cap.isOpened():
        raise SystemExit("Kamera tidak bisa dibuka. Coba ubah CAMERA jadi 1.")

    mp_hands = mp.solutions.hands
    hands = mp_hands.Hands(max_num_hands=2, min_detection_confidence=0.6,
                           min_tracking_confidence=0.5)
    selfie = mp.solutions.selfie_segmentation.SelfieSegmentation(model_selection=1)
    rain, flowers = Rain(), Flowers()
    until = {"rain": 0, "disco": 0}
    show_hands = True
    level = 0.0

    while True:
        ok, frame = cap.read()
        if not ok:
            break
        h0, w0 = frame.shape[:2]  # potong ke 4:3 supaya tidak gepeng
        cw, ch = min(w0, h0 * 4 // 3), min(h0, w0 * 3 // 4)
        x0, y0 = (w0 - cw) // 2, (h0 - ch) // 2
        frame = cv2.flip(cv2.resize(frame[y0:y0 + ch, x0:x0 + cw], (WIDTH, HEIGHT)), 1)
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        result = hands.process(rgb)
        now = time.time()

        found = result.multi_hand_landmarks or []
        points = [[(l.x * WIDTH, l.y * HEIGHT) for l in h.landmark] for h in found]

        center = heart_center(*points) if len(points) == 2 else None
        if center:
            flowers.spawn(center)
        else:
            for p in points:
                g = one_hand_gesture(p)
                if g:
                    until[g] = now + HOLD

        level = min(1.0, level + 0.15) if now < until["disco"] else max(0.0, level - 0.1)
        if level:
            frame = disco(frame, selfie.process(rgb).segmentation_mask, now, level)
        frame = rain.draw(frame, now < until["rain"])
        frame = flowers.draw(frame)

        if show_hands:
            for p in points:
                draw_skeleton(frame, p, mp_hands.HAND_CONNECTIONS)

        cv2.imshow("Hand Effects", frame)
        key = cv2.waitKey(1) & 0xFF
        if key in (ord("q"), 27):
            break
        if key == ord("h"):
            show_hands = not show_hands

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
