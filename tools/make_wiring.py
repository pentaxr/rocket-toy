#!/usr/bin/env python3
"""ロケットのおもちゃの結線図（SVG）を作る。

使い方: python3 make_wiring.py wiring_diagram.svg
PNGにするときは、SVGをブラウザで開いてスクリーンショットを撮るか、
Inkscape などで書き出す。
"""
import sys

W, H = 1800, 1360
FONT = "'Hiragino Sans','Hiragino Kaku Gothic ProN','Yu Gothic','Meiryo','Noto Sans CJK JP','IPAGothic',sans-serif"

C5V = "#d32f2f"
CGND = "#222222"
CTX = "#ef6c00"
CRX = "#2e7d32"
CBUSY = "#7b1fa2"
CLED = "#1565c0"
CBTN = "#00838f"
CSPK = "#6d4c41"
CBAT = "#c62828"

out = []
def a(s): out.append(s)

def text(x, y, s, size=18, anchor="start", weight="normal", fill="#222", extra=""):
    a(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}" fill="{fill}" {extra}>{s}</text>')

def line(pts, color, w=4, dash=None):
    d = "M" + " L".join(f"{x},{y}" for x, y in pts)
    da = f' stroke-dasharray="{dash}"' if dash else ""
    a(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round"{da}/>')

def dot(x, y, color):
    a(f'<circle cx="{x}" cy="{y}" r="7" fill="{color}"/>')

def pin(x, y, color="#555"):
    a(f'<circle cx="{x}" cy="{y}" r="5" fill="#fff" stroke="{color}" stroke-width="2.5"/>')

def box(x, y, w, h, fill, stroke, r=10):
    a(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}" stroke-width="3"/>')

def resistor_h(x1, x2, y, label, bands, color):
    """横向きの抵抗（x1〜x2）。bands は色のリスト。"""
    bw = 70
    cx = (x1 + x2) / 2
    bx = cx - bw / 2
    line([(x1, y), (bx, y)], color)
    line([(bx + bw, y), (x2, y)], color)
    a(f'<rect x="{bx}" y="{y-13}" width="{bw}" height="26" rx="11" fill="#f3e0b5" stroke="#8d6e63" stroke-width="2"/>')
    for i, bc in enumerate(bands):
        bxx = bx + 14 + i * 13 + (6 if i == 3 else 0)
        a(f'<rect x="{bxx}" y="{y-13}" width="7" height="26" fill="{bc}"/>')
    text(cx, y - 20, label, 17, "middle", "bold", "#5d4037")

BAND = {"橙": "#f57c00", "茶": "#6d4c41", "黒": "#111", "赤": "#e53935", "金": "#c9a227"}
R330 = [BAND[c] for c in ("橙", "橙", "茶", "金")]
R1K = [BAND[c] for c in ("茶", "黒", "赤", "金")]

a(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{FONT}">')
a('<style>text{paint-order:stroke;stroke:#fff;stroke-width:4px;stroke-linejoin:round}</style>')
a(f'<rect width="{W}" height="{H}" fill="#ffffff"/>')

# ---------- タイトル ----------
text(40, 52, "ロケットのおもちゃ　結線図（配線図）", 34, weight="bold")
text(40, 88, "XIAO RP2040 ／ DFPlayer Mini ／ PL9823-F8 ×4 ／ スピーカー ／ 押しボタン ／ 電池（単4×3）＋スライドスイッチ　（firmware/rocket_toy/rocket_toy.ino に対応）", 17, fill="#555")
# 凡例
lx = 40; ly = 122
items = [(C5V, "5V（＋）"), (CGND, "GND（−）"), (CTX, "D6→RX（送信）"), (CRX, "TX→D7（受信）"),
         (CBUSY, "BUSY→D3"), (CLED, "LED信号"), (CBTN, "ボタン"), (CSPK, "スピーカー")]
for col, lab in items:
    line([(lx, ly), (lx + 34, ly)], col, 6)
    text(lx + 42, ly + 6, lab, 16)
    lx += 64 + len(lab) * 15
dot(lx + 10, ly, "#222"); text(lx + 24, ly + 6, "＝つながっている点", 16)
lx += 180
a(f'<path d="M{lx},{ly} h10 a10,10 0 0 1 20,0 h10" fill="none" stroke="#222" stroke-width="3"/>')
text(lx + 48, ly + 6, "＝交差しているだけ（つながない）", 16)

Y5 = 210     # 5Vライン
YG = 760     # GNDライン
X5R = 1250   # 5Vの右端（ここから下の LED へ）

# ---------- 5V ライン / GND ライン ----------
line([(150, Y5), (X5R, Y5), (X5R, 860)], C5V, 6)
text(300, Y5 - 12, "5V（＋）ライン　電源スイッチを入れると電池の＋がここに来る", 17, fill=C5V, weight="bold")
line([(60, YG), (1200, YG)], CGND, 6)
text(1195, YG + 26, "GND（−）ライン　すべてのGNDをここに集める", 17, "end", "bold", CGND)

# ---------- 電池ボックス ----------
bx, by = 80, 450
box(bx, by, 130, 190, "#fff8e1", "#8d6e63")
for i in range(3):
    yy = by + 20 + i * 55
    a(f'<rect x="{bx+25}" y="{yy}" width="80" height="40" rx="6" fill="#ffd54f" stroke="#8d6e63" stroke-width="2"/>')
    text(bx + 65, yy + 27, "単4", 15, "middle")
text(160, by + 214, "電池ボックス", 16, "middle", "bold")
text(160, by + 234, "BH-431-1A150", 13, "middle", fill="#555")
text(160, by + 252, "単4×3＝約4.5V", 13, "middle", fill="#555")
# ＋（赤線）→ スイッチ
line([(140, by), (140, 385)], CBAT, 5)
text(132, by - 10, "赤線（＋）", 15, "end", "bold", CBAT)
# − （黒線）→ GND
line([(100, by + 190), (100, YG)], CGND, 5)
text(110, YG - 12, "黒線（−）", 15, fill=CGND, weight="bold")
dot(100, YG, CGND)

# ---------- スライドスイッチ ----------
sx, sy = 95, 290
box(sx, sy, 110, 50, "#eceff1", "#546e7a", 6)
a(f'<rect x="{sx+20}" y="{sy+12}" width="30" height="26" rx="3" fill="#546e7a"/>')
text(sx + 55, sy - 30, "電源スイッチ", 16, "middle", "bold")
text(sx + 55, sy - 10, "SS-12D00-G5", 12, "middle", fill="#555")
for i, px in enumerate((sx + 20, sx + 55, sx + 90)):
    line([(px, sy + 50), (px, sy + 75)], "#78909c", 3)
    pin(px, sy + 75, "#546e7a")
text(160, 396, "中央＝電池の＋", 12, fill="#555")
text(160, 412, "端の1本＝5Vへ", 12, fill="#555")
text(160, 428, "残りの端は空き", 12, fill="#c62828")
line([(140, 385), (sx + 55, 385), (sx + 55, sy + 75)], CBAT, 5)  # 電池+ → 中央の足
line([(sx + 20, sy + 75), (sx + 20, sy + 68)], C5V, 4)
line([(sx + 20, sy + 62), (sx + 20, sy + 62)], C5V, 4)
# 端の足 → 5Vライン（左端）: スイッチの左を回って上へ
line([(sx + 20, sy + 75), (sx + 20 - 40, sy + 75), (sx - 20, Y5), (150, Y5)], C5V, 5)

# ---------- コンデンサ 470µF ----------
cx = 265
line([(cx, Y5), (cx, 440)], C5V, 4); dot(cx, Y5, C5V)
a(f'<rect x="{cx-22}" y="440" width="44" height="78" rx="8" fill="#263238" stroke="#111" stroke-width="2"/>')
a(f'<rect x="{cx+8}" y="440" width="12" height="78" fill="#90a4ae"/>')
text(cx - 11, 470, "＋", 18, "middle", "bold", "#fff")
text(cx + 14, 500, "−", 18, "middle", "bold", "#263238")
line([(cx, 518), (cx, YG)], CGND, 4); dot(cx, YG, CGND)
text(cx + 10, 545, "470µF", 16, "start", "bold")
text(cx + 10, 564, "電解", 12, fill="#555")
text(cx + 10, 580, "コンデンサ", 12, fill="#555")
text(cx + 10, 600, "長い足＝＋", 12, fill=C5V)
text(cx + 10, 616, "帯の側＝−", 12, fill=CGND)

# ---------- XIAO RP2040 ----------
XX, XY, XW, XH = 350, 290, 200, 380
box(XX, XY, XW, XH, "#e8f5e9", "#2e7d32")
a(f'<rect x="{XX+70}" y="{XY-14}" width="60" height="24" rx="5" fill="#b0bec5" stroke="#546e7a" stroke-width="2"/>')
text(XX + 100, XY + 30, "USB", 13, "middle", fill="#546e7a")
text(XX + 100, XY + 175, "Seeed", 18, "middle", "bold", "#1b5e20")
text(XX + 100, XY + 200, "XIAO", 26, "middle", "bold", "#1b5e20")
text(XX + 100, XY + 228, "RP2040", 20, "middle", "bold", "#1b5e20")
text(XX + 100, XY + 255, "（マイコン）", 14, "middle", fill="#555")
# 5V（上）
x5 = XX + 40
line([(x5, Y5), (x5, XY)], C5V, 5); dot(x5, Y5, C5V); pin(x5, XY + 20, C5V)
text(x5 + 12, XY + 26, "5V", 16, weight="bold", fill=C5V)
# GND（下）
line([(x5, XY + XH), (x5, YG)], CGND, 5); dot(x5, YG, CGND); pin(x5, XY + XH - 20, CGND)
text(x5 + 12, XY + XH - 14, "GND", 16, weight="bold")
# 右側のピン
RP = {"D6": 360, "D7": 440, "D3": 520, "D2": 590, "D1": 645}
labs = {"D6": "D6（TX）", "D7": "D7（RX）", "D3": "D3", "D2": "D2", "D1": "D1"}
for k, y in RP.items():
    pin(XX + XW, y, "#2e7d32")
    text(XX + XW - 12, y + 6, labs[k], 16, "end", "bold", "#1b5e20")

# ---------- DFPlayer Mini ----------
DX, DY, DW, DH = 840, 290, 200, 330
box(DX, DY, DW, DH, "#e3f2fd", "#1565c0")
text(DX + 100, DY + 150, "DFPlayer", 22, "middle", "bold", "#0d47a1")
text(DX + 100, DY + 176, "Mini", 22, "middle", "bold", "#0d47a1")
text(DX + 100, DY + 200, "（MP3再生）", 14, "middle", fill="#555")
a(f'<rect x="{DX+55}" y="{DY+225}" width="90" height="60" rx="4" fill="#cfd8dc" stroke="#78909c" stroke-width="2"/>')
text(DX + 100, DY + 252, "microSD", 14, "middle", fill="#37474f")
text(DX + 100, DY + 272, "/mp3/", 13, "middle", fill="#37474f")
# VCC（上）
xv = DX + 40
line([(xv, Y5), (xv, DY)], C5V, 5); dot(xv, Y5, C5V); pin(xv, DY + 20, C5V)
text(xv + 12, DY + 26, "VCC", 16, weight="bold", fill=C5V)
# GND（下）
line([(xv, DY + DH), (xv, YG)], CGND, 5); dot(xv, YG, CGND); pin(xv, DY + DH - 20, CGND)
text(xv + 12, DY + DH - 14, "GND", 16, weight="bold")
# 左のピン
DPIN = {"RX": 360, "TX": 440, "BUSY": 520}
for k, y in DPIN.items():
    pin(DX, y, "#1565c0")
    text(DX + 12, y + 6, k, 16, weight="bold", fill="#0d47a1")
# 右のピン
SP = {"SPK1": 400, "SPK2": 480}
for k, y in SP.items():
    pin(DX + DW, y, "#1565c0")
    text(DX + DW - 12, y + 6, k, 16, "end", "bold", "#0d47a1")

# XIAO ⇔ DFPlayer の信号線
x1, x2 = XX + XW, DX
resistor_h(x1, x2, RP["D6"], "1kΩ", R1K, CTX)
line([(x1, RP["D7"]), (x2, RP["D7"])], CRX)
resistor_h(x1, x2, RP["D3"], "1kΩ", R1K, CBUSY)
for k, col in (("D6", CTX), ("D7", CRX), ("D3", CBUSY)):
    pin(x1, RP[k], col); pin(x2, DPIN[{"D6": "RX", "D7": "TX", "D3": "BUSY"}[k]], col)
text((x1 + x2) / 2, RP["D7"] - 10, "抵抗なしで直結", 14, "middle", fill=CRX)
# 矢印のかわりの補足
text((x1 + x2) / 2, RP["D6"] + 32, "送信：D6 → RX（TXとRXは交差させる）", 13, "middle", fill=CTX)
text((x1 + x2) / 2, RP["D3"] + 32, "再生中の合図：BUSY → D3", 13, "middle", fill=CBUSY)

# ---------- スピーカー ----------
SX = 1110
a(f'<rect x="{SX}" y="405" width="30" height="70" fill="#bcaaa4" stroke="{CSPK}" stroke-width="3"/>')
a(f'<path d="M{SX+30},405 L{SX+75},370 L{SX+75},510 L{SX+30},475 Z" fill="#d7ccc8" stroke="{CSPK}" stroke-width="3"/>')
line([(DX + DW, SP["SPK1"]), (SX, SP["SPK1"]+15)], CSPK, 4)
line([(DX + DW, SP["SPK2"]), (SX, SP["SPK2"]-15)], CSPK, 4)
text(SX + 38, 360, "スピーカー", 17, "middle", "bold")
text(SX + 38, 535, "φ28 8Ω", 14, "middle", fill="#555")
text(SX + 38, 555, "線の向きは", 14, "middle", fill="#555")
text(SX + 38, 573, "どちらでもよい", 14, "middle", fill="#555")
text(SX + 38, 593, "線は約15cm", 14, "middle", fill="#555")

# ---------- D2 → 330Ω → LED（GND ラインを飛び越える） ----------
XD2 = 790
resistor_h(x1, XD2 - 40, RP["D2"], "330Ω", R330, CLED)
pin(x1, RP["D2"], CLED)
YLD = 820   # LED へ向かう横線
XLIN = 175
a(f'<path d="M{XD2-40},{RP["D2"]} L{XD2},{RP["D2"]} L{XD2},{YG-12} A12,12 0 0 1 {XD2},{YG+12} L{XD2},{YLD} L{XLIN},{YLD} L{XLIN},1060 L220,1060" '
  f'fill="none" stroke="{CLED}" stroke-width="4" stroke-linejoin="round" stroke-linecap="round"/>')
text(XD2 + 10, RP["D2"] + 6, "", 1)

# ---------- 押しボタン ----------
XB = 640
line([(x1, RP["D1"]), (XB, RP["D1"]), (XB, 680)], CBTN)
pin(x1, RP["D1"], CBTN)
line([(XB, 712), (XB, YG)], CGND, 4); dot(XB, YG, CGND)
# 押しボタン記号
a(f'<circle cx="{XB}" cy="680" r="5" fill="#fff" stroke="{CBTN}" stroke-width="3"/>')
a(f'<circle cx="{XB}" cy="712" r="5" fill="#fff" stroke="{CGND}" stroke-width="3"/>')
a(f'<path d="M{XB-22},671 L{XB-22},721" stroke="#455a64" stroke-width="4"/>')
a(f'<path d="M{XB-22},696 L{XB-40},696" stroke="#455a64" stroke-width="4"/>')
a(f'<rect x="{XB-52}" y="686" width="12" height="20" rx="3" fill="#455a64"/>')
text(XB + 12, 684, "NO", 14, weight="bold", fill=CBTN)
text(XB + 12, 717, "C", 14, weight="bold")
text(XB + 46, 684, "押しボタン", 14, weight="bold")
text(XB + 46, 702, "NOとCを使う", 12, fill="#555")
text(XB + 46, 718, "NCは使わない", 12, fill="#c62828")

# ---------- LED ×4（炎3＋本体1） ----------
YV = 880    # LED 用 5V
YLG = 1260  # LED 用 GND
line([(X5R, 860), (X5R, YV), (275, YV)], C5V, 6)
text(X5R - 10, YV - 12, "5V（上の5Vラインから）", 15, "end", "bold", C5V)
line([(60, YG), (60, YLG), (1150, YLG)], CGND, 6)
dot(60, YG, CGND)
text(80, YLG + 28, "GND（上のGNDラインから）", 15, weight="bold", fill=CGND)

LW, LH = 120, 130
LY = 995
names = ["炎LED1", "炎LED2", "炎LED3", "本体LED4"]
nums = ["0番", "1番", "2番", "3番"]
NL = len(names)
for i in range(NL):
    lx0 = 220 + i * 165 + (30 if i >= 3 else 0)
    fill = "#fff3e0" if i < 3 else "#f3e5f5"
    stroke = "#ef6c00" if i < 3 else "#8e24aa"
    box(lx0, LY, LW, LH, fill, stroke)
    a(f'<circle cx="{lx0+60}" cy="{LY+44}" r="18" fill="{"#ffcc80" if i<3 else "#e1bee7"}" stroke="{stroke}" stroke-width="2"/>')
    text(lx0 + 60, LY + 50, f"{i+1}", 18, "middle", "bold", stroke)
    text(lx0 + 60, LY + 82, names[i], 14, "middle", "bold")
    text(lx0 + 60, LY + 99, f"（プログラムの{nums[i]}）", 11, "middle", fill="#555")
    # VDD
    xv_ = lx0 + 55
    line([(xv_, YV), (xv_, LY)], C5V, 4); dot(xv_, YV, C5V); pin(xv_, LY + 12, C5V)
    text(xv_ + 9, LY + 18, "VDD", 12, weight="bold", fill=C5V)
    # GND
    line([(xv_, LY + LH), (xv_, YLG)], CGND, 4); dot(xv_, YLG, CGND); pin(xv_, LY + LH - 12, CGND)
    text(xv_ + 9, LY + LH - 6, "GND", 12, weight="bold")
    # DIN / DOUT
    yd = LY + 65
    pin(lx0, yd, CLED); pin(lx0 + LW, yd, CLED)
    text(lx0 + 4, yd - 14, "DIN", 11, weight="bold", fill=CLED)
    text(lx0 + LW - 4, yd - 14, "DOUT", 11, "end", "bold", CLED)
    if i < NL - 1:
        nx = 220 + (i + 1) * 165 + (30 if i + 1 >= 3 else 0)
        line([(lx0 + LW, yd), (nx, yd)], CLED, 4)
    else:
        text(lx0 + LW + 10, yd + 5, "何も", 13, fill="#c62828")
        text(lx0 + LW + 10, yd + 22, "つながない", 13, fill="#c62828")
# グループ表示
text(220 + 165, LY - 40 + 0, "", 1)
a(f'<path d="M220,{LY-30} h450" stroke="#ef6c00" stroke-width="3"/>')
text(445, LY - 40, "炎（エンジン3基）：ポッドのノズル真上に下向き", 14, "middle", "bold", "#ef6c00")
a(f'<path d="M745,{LY-30} h120" stroke="#8e24aa" stroke-width="3"/>')
text(815, LY - 58, "本体（窓の下の内壁）", 14, "start", "bold", "#8e24aa")
text(815, LY - 40, "白い紙を照らす", 14, "start", "bold", "#8e24aa")
text(707, LY + 92, "ここは", 12, "middle", fill=CLED)
text(707, LY + 108, "長めの線", 12, "middle", fill=CLED)
text(XLIN + 8, 845, "D2 → 330Ω → LED1のDIN（DOUT→次のDIN と数珠つなぎ）", 15, weight="bold", fill=CLED)

# ---------- 右側：見分け方・注意 ----------
PX = 1310
a(f'<line x1="{PX-20}" y1="150" x2="{PX-20}" y2="{H-30}" stroke="#ddd" stroke-width="2"/>')

# XIAO の実物のピン位置
text(PX, 180, "① XIAO の実物のピン位置（部品面を上、USBを上に）", 16, weight="bold")
bx0, by0 = PX + 150, 215
a(f'<rect x="{bx0}" y="{by0}" width="160" height="230" rx="12" fill="#e8f5e9" stroke="#2e7d32" stroke-width="3"/>')
a(f'<rect x="{bx0+50}" y="{by0-14}" width="60" height="26" rx="5" fill="#b0bec5" stroke="#546e7a" stroke-width="2"/>')
text(bx0 + 80, by0 + 118, "XIAO", 18, "middle", "bold", "#1b5e20")
text(bx0 + 80, by0 + 140, "RP2040", 15, "middle", "bold", "#1b5e20")
L = ["D0", "D1", "D2", "D3", "D4", "D5", "D6"]
R = ["5V", "GND", "3V3", "D10", "D9", "D8", "D7"]
use = {"D1": CBTN, "D2": CLED, "D3": CBUSY, "D6": CTX, "D7": CRX, "5V": C5V, "GND": CGND}
for j in range(7):
    yy = by0 + 30 + j * 30
    for nm, px, anc, tx in ((L[j], bx0, "end", bx0 - 14), (R[j], bx0 + 160, "start", bx0 + 174)):
        c = use.get(nm)
        a(f'<circle cx="{px}" cy="{yy}" r="7" fill="{c if c else "#fff"}" stroke="{c if c else "#9e9e9e"}" stroke-width="2.5"/>')
        text(tx, yy + 6, nm, 15, anc, "bold" if c else "normal", c if c else "#9e9e9e")
text(PX, by0 + 265, "色つき＝使うピン。灰色は使わない（3V3にはつながない）。", 14, fill="#555")

# 抵抗の見分け方
y0 = 520
text(PX, y0, "② 抵抗の見分け方（色の帯）", 16, weight="bold")
for k, (lab, bands, names_, note) in enumerate((
        ("330Ω", R330, "橙・橙・茶・金", "1本：D2 と LED1 の間"),
        ("1kΩ", R1K, "茶・黒・赤・金", "2本：D6–RX と BUSY–D3"))):
    yy = y0 + 40 + k * 62
    line([(PX, yy), (PX + 110, yy)], "#9e9e9e", 3)
    a(f'<rect x="{PX+20}" y="{yy-13}" width="70" height="26" rx="11" fill="#f3e0b5" stroke="#8d6e63" stroke-width="2"/>')
    for i, bc in enumerate(bands):
        a(f'<rect x="{PX+34+i*13+(6 if i==3 else 0)}" y="{yy-13}" width="7" height="26" fill="{bc}"/>')
    text(PX + 125, yy - 2, f"{lab}　{names_}", 16, weight="bold")
    text(PX + 125, yy + 18, note, 13, fill="#555")
text(PX, y0 + 160, "抵抗に向きはない。どちら向きに付けてもよい。", 14, fill="#555")

# PL9823 の足
y0 = 720
text(PX, y0, "③ LED（PL9823-F8）の4本の足", 16, weight="bold")
lx0 = PX + 30
a(f'<path d="M{lx0},{y0+95} L{lx0},{y0+45} A40,40 0 0 1 {lx0+80},{y0+45} L{lx0+80},{y0+95} Z" fill="#fafafa" stroke="#757575" stroke-width="2.5"/>')
a(f'<rect x="{lx0-6}" y="{y0+95}" width="92" height="10" fill="#e0e0e0" stroke="#757575" stroke-width="2"/>')
legs = [("DIN", 60, CLED), ("VDD", 75, C5V), ("GND", 95, CGND), ("DOUT", 60, CLED)]
for i, (nm, ln, c) in enumerate(legs):
    xx = lx0 + 10 + i * 20
    line([(xx, y0 + 105), (xx, y0 + 105 + ln)], "#9e9e9e", 4)
    text(xx, y0 + 105 + ln + 20, nm, 12, "middle", "bold", c)
text(PX + 160, y0 + 50, "・一番長い足が GND", 14, weight="bold")
text(PX + 160, y0 + 74, "・2番目に長い足が VDD（5V）", 14)
text(PX + 160, y0 + 98, "・並びは DIN・VDD・GND・DOUT", 14)
text(PX + 160, y0 + 122, "　（秋月のデータシートで確認）", 13, fill="#555")
text(PX + 160, y0 + 146, "・逆につなぐと壊れることがある", 14, fill="#c62828")

# 注意
y0 = 990
text(PX, y0, "④ 注意すること", 16, weight="bold")
notes = [
    ("USBで書き込むときは、", "必ず電源スイッチを OFF にする。", True),
    ("電池は単4を3本まで。", "4本は約6Vになり DFPlayer が壊れる。", True),
    ("コンデンサは長い足が＋、", "帯の側が−。逆につなぐと壊れる。", True),
    ("電源スイッチは中央の足と端の足1本だけ使う。", "接着剤がスイッチの中に入らないように。", True),
    ("DFPlayer 互換品はピンの位置が違うことがある。", "裏の印字の名前で合わせる。", False),
    ("図の部品の向き・並びは実物と違う。", "「どの名前のピン同士をつなぐか」を見る。", False),
    ("GND はすべて共通（電池−、XIAO、DFPlayer、", "LED×4、ボタンのC、コンデンサ−）。", False),
]
yy = y0 + 32
for l1, l2, red in notes:
    c = "#c62828" if red else "#333"
    text(PX, yy, "・" + l1, 14, fill=c, weight="bold" if red else "normal")
    text(PX + 14, yy + 19, l2, 14, fill=c, weight="bold" if red else "normal")
    yy += 46

a('</svg>')
open(sys.argv[1], "w", encoding="utf-8").write("\n".join(out))
