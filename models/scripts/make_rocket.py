"""ずんぐりかわいいロケット (v2) 全高約200mm / エンジン3基で自立
単位 mm / Z上向き / 炎の接地面が z=0
パーツ:
  rocket_upper.stl  : ノーズ＋上部胴体（丸窓、スピーカー、マイコン、MP3モジュール）
  rocket_lower.stl  : 下部胴体＋エンジンポッド×3（電池、ボタン丸窓、LED×3、電源SW）
  rocket_flame.stl  : 炎（半透明素材で3個印刷。脚を兼ねる）
"""
import math
import numpy as np
import manifold3d as m3
from manifold3d import Manifold, CrossSection
from scipy.interpolate import PchipInterpolator
import trimesh

SEG = 128
WALL = 2.0
CLR = 0.2

# ---- 胴体の外形 (z, 半径) ----
BODY_PTS = [(30, 10.0), (35, 16.5), (45, 23.5), (60, 27.8), (84, 29.0), (114, 27.6), (148, 22.5)]
Z_NOSE0, Z_TIP = 148.0, 200.0
Z_SPLIT = 132.0     # 上下の分割位置
SLEEVE_H = 6.0
SCREW_Z = Z_SPLIT + 6.5   # 皿もみ(φ6.2)が分割面の縁に掛からない高さ
PAD_H = 1.3               # ビス座（上部の外側に盛る）

# ---- エンジンポッド ----
POD_N = 3
POD_RC = 30.5        # 機軸からの距離
POD_R = 10.8         # ポッドの最大半径
POD_ANGLES = [60, 180, 300]
Z_POD_BOT = 32.0     # ポッド円筒の下端
Z_POD_CYL = 62.0
POD_DOME = 16.0
Z_EXIT = 26.0        # ノズル出口
BORE_R = 5.9         # ノズル内径（炎のペグが入る）
LEDGE_R = 4.15       # LED受けの穴（8mm砲弾型LED PL9823-F8 用 φ8.3）
Z_LEDGE = 33.0

FLAME_TILT = 0.0      # 炎の傾き（0 = まっすぐ下）
LIFT = 6.0           # 炎を長くするため本体を持ち上げる量
FLAME_L = 37.0
PEG_L = 6.5

# 丸窓（正面 0°、貫通穴）
WIN_Z = 100.0
WIN_D = 23.0         # 窓の穴径
WIN_RING_OD = 31.0   # 枠の外径
WIN_PLATE_D = 28.0   # 内側に貼る透明板の径

# 押しボタン：ELECPUPY 19mm ステンレス押しボタン（M19×1、頭φ21.9、六角ナット二面幅25）
BTN_Z = 112.0
BTN_ANG = 180.0      # 窓の真裏
BTN_HOLE_D = 19.3    # 取付穴 19mm + クリアランス
BOSS_R0 = 19.0       # 台座の根元半径
BOSS_R1 = 16.5       # 台座の天面半径（φ33、ボタン頭φ21.9が乗る）
BOSS_H = 4.5         # 胴体表面からの盛り上がり
PANEL_T = 4.0        # ボタンを締める板厚（製品の最大 6mm 以内）
NUT_R = 15.5         # 内側のナット逃げ（六角ナット対角 約28.9mm + 余裕）


def r_body(z):
    zs, rs = zip(*BODY_PTS)
    if z <= Z_NOSE0:
        return float(PchipInterpolator(zs, rs)(z))
    t = (z - Z_NOSE0) / (Z_TIP - Z_NOSE0)
    return BODY_PTS[-1][1] * max(1 - t ** 2.3, 0) ** 0.55


def profile(off=0.0, z0=30.0, z1=Z_TIP, n=220):
    pts = [(0, z0 + (off if off else 0))]
    for z in np.linspace(z0, z1, n):
        r = r_body(z) - off
        if r <= 0.3:
            break
        pts.append((r, z if not off or z > z0 else z0 + off))
    pts.append((0, pts[-1][1]))
    return pts


def revolve(pts):
    return Manifold.revolve(CrossSection([pts]), SEG)


def cyl(r, z0, z1, x=0, y=0, seg=SEG):
    return Manifold.cylinder(z1 - z0, r, r, seg).translate([x, y, z0])


def box(x0, x1, y0, y1, z0, z1):
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def polar(a, rc):
    return rc * math.cos(math.radians(a)), rc * math.sin(math.radians(a))


def radial_solid(rfun, s0, s1, ns=60, nth=SEG):
    """局所Z軸に沿って r(theta, s) を定義した閉じた立体 (z = -s 方向に伸びる)"""
    ss = np.linspace(s0, s1, ns)
    th = np.linspace(0, 2 * np.pi, nth, endpoint=False)
    verts = [(rfun(t, s) * math.cos(t), rfun(t, s) * math.sin(t), -s) for s in ss for t in th]
    verts += [(0, 0, -s0), (0, 0, -s1)]
    vt, vb = len(verts) - 2, len(verts) - 1
    tris = []
    for i in range(ns - 1):
        for j in range(nth):
            a, b = i * nth + j, i * nth + (j + 1) % nth
            c, d = a + nth, b + nth
            tris += [(a, d, b), (a, c, d)]
    last = (ns - 1) * nth
    for j in range(nth):
        tris.append((vt, j, (j + 1) % nth))
        tris.append((vb, last + (j + 1) % nth, last + j))
    mesh = m3.Mesh(vert_properties=np.array(verts, np.float32), tri_verts=np.array(tris, np.uint32))
    man = Manifold(mesh)
    if man.volume() < 0:
        raise RuntimeError("winding")
    return man


# ================= 胴体 =================
body = revolve(profile())
# 装飾バンド（塗り分けの目安）
for z in (66.0, Z_NOSE0):
    body += revolve([(r_body(z) - 1, z - 1.6), (r_body(z) + 0.7, z - 1.6), (r_body(z) + 0.7, z + 1.6), (r_body(z) - 1, z + 1.6)])
# 底の平面（スライドスイッチ取付）
body = body ^ box(-60, 60, -60, 60, 30.0, 300)
void_body = revolve(profile(WALL, 30.0 + WALL))
void_body += cyl(9.0, 30.0 + WALL, 36.0)   # 底板を厚さ2mmにそろえる（スライドスイッチのつまみが外に出る厚み）
# ノーズ部は面の傾きが大きく、半径方向オフセットだと先端の肉が薄くなる（約0.3mm）。
# z>150 だけ、外形を法線方向に WALL 分オフセットした空洞に置き換えて肉厚を均一にする。
_p = profile()
_poly = _p + [(-r, z) for r, z in reversed(_p[1:-1])]
_cs = CrossSection([_poly]).offset(-WALL, m3.JoinType.Round, 2.0, 64) ^ CrossSection.square([60, 400]).translate([0, -100])
void_body = void_body ^ (box(-60, 60, -60, 60, 0, 150.0) + Manifold.revolve(_cs, SEG))


def porthole(z, ang, od, idr, h=1.5):
    """丸窓の枠（外向きに張り出したリング）"""
    rr = r_body(z)
    ring = Manifold.cylinder(h + 10, od / 2, od / 2, SEG) - Manifold.cylinder(h + 12, idr / 2, idr / 2, SEG).translate([0, 0, -1])
    ring = ring.rotate([0, 90, 0]).translate([rr - 10, 0, z]).rotate([0, 0, ang])
    return ring - void_body


# ================= エンジンポッド =================
def bell_profile(z_exit, z_top, r_exit, r_top, n=16):
    pts = [(0, z_exit)]
    for i in range(n + 1):
        t = i / n
        pts.append((r_top + (r_exit - r_top) * (1 - t) ** 1.5, z_exit + (z_top - z_exit) * t))
    pts.append((0, z_top))
    return pts

Z_POD_TOP = 88.0     # ポッド先端（後ろのポッドがボタン台座に当たらない高さ）
FIN_T = 3.0          # 尾翼の厚み


def pod_profile(off=0.0, n=60):
    """流線形ポッド：下が少しすぼまり、上は長いノーズで先細り"""
    pts = []
    zs = np.linspace(Z_POD_BOT, Z_POD_TOP, n)
    for z in zs:
        if z < 44:
            r = 9.4 + (POD_R - 9.4) * math.sin(0.5 * math.pi * (z - Z_POD_BOT) / (44 - Z_POD_BOT))
        elif z < 54:
            r = POD_R
        else:
            u = (z - 54) / (Z_POD_TOP - 54)
            r = POD_R * max(math.cos(0.5 * math.pi * u), 0) ** 0.75
        r -= off
        if r < 1.2:
            break
        pts.append((r, z))
    r_last, z_last = pts[-1]
    for k in range(1, 7):  # 先端を丸く
        t = 0.5 * math.pi * k / 6
        pts.append((r_last * math.cos(t), z_last + r_last * math.sin(t)))
    z0 = Z_POD_BOT if off == 0 else Z_LEDGE + 1.5
    return [(0, z0), (pts[0][0], z0)] + pts[1:]


def fin(a):
    """後退角のついた尾翼（ポッドの外側）"""
    poly = [(POD_R - 2.0, 66.0), (POD_R - 2.0, 36.0), (POD_R + 9.5, 31.5),
            (POD_R + 10.5, 33.0), (POD_R + 10.5, 41.0), (POD_R + 9.0, 44.0)]
    f = Manifold.extrude(CrossSection([poly]), FIN_T).translate([0, 0, -FIN_T / 2])
    f = f.rotate([90, 0, 0])            # (x, z) 平面へ
    x, y = polar(a, POD_RC)
    return f.rotate([0, 0, a]).translate([x, y, 0])


pods = Manifold()
pod_voids = Manifold()
for a in POD_ANGLES:
    x, y = polar(a, POD_RC)
    p = revolve(pod_profile()).translate([x, y, 0])
    p += cyl(POD_R + 0.7, Z_POD_BOT, Z_POD_BOT + 4.5, x, y)            # カラー
    p += cyl(POD_R + 0.5, 47.0, 48.6, x, y)                             # 細い帯
    p += revolve(bell_profile(Z_EXIT, Z_POD_BOT + 0.5, 8.2, 7.6)).translate([x, y, 0])
    p += cyl(8.7, Z_EXIT, Z_EXIT + 1.3, x, y)                           # ノズル口のリップ
    p += fin(a)
    pods += p
    v = revolve(pod_profile(WALL)).translate([x, y, 0])
    v += cyl(BORE_R, Z_EXIT - 1, Z_LEDGE, x, y)          # 炎ペグの穴
    v += cyl(LEDGE_R, Z_LEDGE - 1, Z_LEDGE + 2, x, y)    # LEDの光窓
    pod_voids += v

# ================= 下部 =================
lower = (body ^ box(-60, 60, -60, 60, 0, Z_SPLIT)) + pods
lower += porthole(WIN_Z, 0, WIN_RING_OD, WIN_D)
lower -= (void_body ^ box(-60, 60, -60, 60, 0, Z_SPLIT + 1))
# ポッドの空洞は胴体の壁を削らない（斜めに食い込むと紙のように薄い膜が残るため）。
# 代わりに、胴体の壁をまっすぐ貫く長穴（幅12×高さ18mm）でポッドとつなぐ。LEDの挿入と配線用。
lower -= pod_voids - body
for a in POD_ANGLES:
    cx = lambda zc: Manifold.cylinder(POD_RC - 12, 6.0, 6.0, SEG).rotate([0, 90, 0]).translate([12, 0, zc])
    slot = cx(52.0) + cx(58.0) + box(12, POD_RC, -6, 6, 52, 58)
    lower -= slot.rotate([0, 0, a])

# --- 上部に差し込むスリーブ：上部の内面（すぼまっていく）に沿った円すい形にして干渉を防ぐ ---
sl_out = revolve(profile(WALL + CLR))
sl_in = revolve(profile(WALL + CLR + 2.0))
sleeve = (sl_out - sl_in) ^ box(-60, 60, -60, 60, Z_SPLIT - 4, Z_SPLIT + SLEEVE_H)
lower += sleeve
# スリーブと胴体壁をつなぐリング（分割面より下だけ）
lower += (body - sl_in) ^ box(-60, 60, -60, 60, Z_SPLIT - 4, Z_SPLIT)
# ビス用ボス（スリーブの内側）と下穴 φ2.2
for a_ in (0, 180):   # 前後（電池ボックスを通すため左右は空ける）
    bz = Manifold.cylinder(30, 3.2, 3.2, SEG).rotate([0, 90, 0]).translate([15.5, 0, SCREW_Z]).rotate([0, 0, a_])
    lower += bz ^ sl_out
    lower -= (Manifold.cylinder(40, 1.1, 1.1, SEG).rotate([0, 90, 0]).translate([12.0, 0, SCREW_Z])).rotate([0, 0, a_])

# --- 窓：貫通穴＋内側に透明板（厚さ0.5〜1mm）を貼る座ぐり（内面に沿って1mm） ---
def along_x(r, x0, x1, z):
    return Manifold.cylinder(x1 - x0, r, r, SEG).rotate([0, 90, 0]).translate([x0, 0, z])
lower -= along_x(WIN_D / 2, 0, 60, WIN_Z)
lower -= along_x(WIN_PLATE_D / 2, 0, 60, WIN_Z) ^ (revolve(profile(WALL - 1.0)) ^ box(-60, 60, -60, 60, 0, Z_SPLIT))

# --- 押しボタン台座（外に盛り上がった円台、天面は平ら） ---
rb = r_body(BTN_Z)
top_x = rb + BOSS_H
x0 = rb - 10.0
bossm = Manifold.cylinder(top_x - x0, BOSS_R0, BOSS_R1, SEG).rotate([0, 90, 0]).translate([x0, 0, BTN_Z])
# 天面の飾りリング溝
bossm -= along_x(BOSS_R1 - 1.5, top_x - 0.6, top_x + 1, BTN_Z) - along_x(BOSS_R1 - 2.7, top_x - 1, top_x + 2, BTN_Z)
bossm -= void_body
lower += bossm.rotate([0, 0, BTN_ANG])
# ボタン穴 φ19.3 と、内側のナット逃げ（板厚 PANEL_T を残す）
lower -= along_x(BTN_HOLE_D / 2, 0, top_x + 5, BTN_Z).rotate([0, 0, BTN_ANG])
lower -= along_x(NUT_R, 0, top_x - PANEL_T, BTN_Z).rotate([0, 0, BTN_ANG])

# 底のスライドスイッチ（秋月 SS-12D00-G5：本体8.5×3.5、操作部5mm）
# つまみ用の窓 5.0×2.6 ＋ 内側に本体がはまる位置決めポケット 9.0×4.0×深さ0.6
lower -= box(-2.5, 2.5, -1.3, 1.3, 28, 34)
lower -= box(-4.5, 4.5, -2.0, 2.0, 30.0 + WALL - 0.6, 30.0 + WALL + 1)

# ================= 上部 =================
upper = body ^ box(-60, 60, -60, 60, Z_SPLIT, 300)
upper -= void_body
# スピーカー受けリング (φ28 スピーカーを下から当てて接着)
Z_SPK = 146.0
upper += (cyl(30, Z_SPK, Z_SPK + 2) ^ revolve(profile(WALL - 0.2))) - cyl(12.8, Z_SPK - 1, Z_SPK + 3)
# 音抜き穴 φ2.5 × 10 (ノーズ根元)
for k in range(10):
    upper -= Manifold.cylinder(14, 1.25, 1.25, 24).rotate([0, 90, 0]).translate([12, 0, 156]).rotate([0, 0, 36 * k + 18])
# 皿ビス穴（M2.6 皿タッピング）
for a_ in (0, 180):   # 前後（電池ボックスを通すため左右は空ける）
    rs = r_body(SCREW_Z)
    pad = Manifold.cylinder(PAD_H + 1.5, 5.4, 4.9, SEG)   # 皿もみ(φ6.2)のまわりに幅1.8mmの平らな縁を残す.translate([0, 0, rs - 1.5]) - Manifold.cylinder(3, 6, 6, SEG).translate([0, 0, rs - WALL - 3])
    h = (Manifold.cylinder(8, 1.45, 1.45, SEG) + Manifold.cylinder(1.6, 1.45, 3.1, SEG).translate([0, 0, 8]) + Manifold.cylinder(2, 3.1, 3.1, SEG).translate([0, 0, 9.6]))
    h = h.translate([0, 0, rs + PAD_H - 9.6])
    tf = lambda m: m.rotate([0, 90, 0]).translate([0, 0, SCREW_Z]).rotate([0, 0, a_])
    upper += tf(pad) - void_body
    upper -= tf(h)

# ================= 炎（1個分、ポッド中心を原点に作る） =================
WALL_F = 1.5
SHOULDER = 2.0      # ペグと炎本体をつなぐ肩の厚み
PEG_WALL = 1.5      # 光の通り道 φ8.4（8mm LEDの先端が入る）
R_NECK = 7.6        # ノズル出口の半径
R_MAX = 9.6         # 一番ふくらむところ
S_MAX = 7.0         # ふくらみの位置（ノズルから）
R_TIP = 3.2         # 先端（接地部）の丸み

def flame_r(off):
    """逆さ水滴型：ノズルから少しふくらみ、なめらかに細くなる"""
    def rf(t, s):
        if s <= S_MAX:
            r = R_NECK + (R_MAX - R_NECK) * math.sin(0.5 * math.pi * max(s, 0) / S_MAX)
        else:
            u = min((s - S_MAX) / (FLAME_L - S_MAX), 1.0)
            r = R_TIP + (R_MAX - R_TIP) * math.cos(0.5 * math.pi * u) ** 1.25
        return max(r - off, 0.6)
    return rf

def build_flame():
    outer = radial_solid(flame_r(0), 0, FLAME_L, ns=90)
    inner = radial_solid(flame_r(WALL_F), SHOULDER, FLAME_L - 9, ns=90)   # 首の下に厚さ約2mmの肩を残す
    outer += Manifold.sphere(R_TIP, 48).translate([0, 0, -FLAME_L])   # 先端を丸く
    outer += cyl(R_NECK, -0.6, 0.0)   # 首輪（ノズル出口より上には出さない）
    tilt = lambda m: m.rotate([0, -FLAME_TILT, 0])
    outer, inner = tilt(outer), tilt(inner)
    ze = Z_EXIT + LIFT
    peg = cyl(BORE_R - CLR, 0, PEG_L) - cyl(BORE_R - CLR - PEG_WALL, -1, PEG_L + 1)
    f = outer.translate([0, 0, ze]) - inner.translate([0, 0, ze])
    f += peg.translate([0, 0, ze])
    f -= cyl(BORE_R - CLR - PEG_WALL, ze - 3, ze + 1)       # 光の通り道
    # 接地面で平らにカット
    f = f ^ box(-80, 80, -80, 80, 0, 300)
    return f

flame = build_flame()


def save(man, name):
    mesh = man.to_mesh()
    tm = trimesh.Trimesh(mesh.vert_properties[:, :3], mesh.tri_verts, process=False)
    tm.export(name)
    b = tm.bounds
    print(f"{name}: watertight={tm.is_watertight} bodies={len(tm.split(only_watertight=False))} "
          f"vol={tm.volume/1000:.1f}cm3 size={b[1][0]-b[0][0]:.1f}x{b[1][1]-b[0][1]:.1f}x{b[1][2]-b[0][2]:.1f} z={b[0][2]:.1f}..{b[1][2]:.1f}")


if __name__ == "__main__":
    import os
    os.makedirs("stl", exist_ok=True)
    save(upper.translate([0, 0, LIFT]), "stl/rocket_upper.stl")
    save(lower.translate([0, 0, LIFT]), "stl/rocket_lower.stl")
    save(flame, "stl/rocket_flame_x3.stl")
    # 組立確認用（炎を3か所に配置）
    asm = Manifold()
    for a in POD_ANGLES:
        x, y = polar(a, POD_RC)
        asm += flame.rotate([0, 0, a]).translate([x, y, 0])
    save(asm, "stl/_assembly_flames.stl")
