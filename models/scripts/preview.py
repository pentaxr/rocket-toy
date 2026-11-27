import numpy as np, trimesh, math, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import make_rocket as M

RED, BLUE, WHITE, YEL, ORG = (0.86, 0.12, 0.12), (0.12, 0.3, 0.75), (0.95, 0.95, 0.95), (0.98, 0.8, 0.1), (1.0, 0.5, 0.08)
pods = [M.polar(a, M.POD_RC) for a in M.POD_ANGLES]

def color(c):
    x, y, z = c
    z -= M.LIFT
    dpod = min(math.hypot(x - px, y - py) for px, py in pods)
    if (dpod < M.POD_R + 1.6 or dpod < M.POD_R + 11 and z < 67) and z < M.Z_POD_TOP + 2 and math.hypot(x, y) > M.r_body(max(z, 30)) + 0.3:
        return BLUE if z < M.Z_POD_BOT + 4.7 or (47.0 <= z <= 48.7 and dpod > M.POD_R + 0.1) else RED
    if z > M.Z_NOSE0 + 1.6: return RED
    if abs(z - M.Z_NOSE0) <= 1.7 or abs(z - 66) <= 1.7: return YEL
    if x > 12 and math.hypot(y, z - M.WIN_Z) < M.WIN_RING_OD / 2 + 0.5 and math.hypot(x, y) > M.r_body(z) + 0.25:
        return YEL
    if x < -12 and math.hypot(y, z - M.BTN_Z) < M.BOSS_R0 + 0.5 and math.hypot(x, y) > M.r_body(z) + 0.3:
        return YEL
    return BLUE if z < 66 else WHITE

meshes = [trimesh.load("stl/rocket_upper.stl"), trimesh.load("stl/rocket_lower.stl"), trimesh.load("stl/_assembly_flames.stl")]
light = np.array([0.6, -0.5, 0.6]); light /= np.linalg.norm(light)

def draw(ax, offs, title, azim=-35, elev=14, section=False):
    for i, m in enumerate(meshes):
        m = m.copy()
        if section:
            m = m.slice_plane([0, 0, 0], [0, 1, 0], cap=True)
        m.apply_translation([0, 0, offs[i]])
        cen = m.triangles_center - [0, 0, offs[i]]
        base = np.array([ORG] * len(cen)) if i == 2 else np.array([color(c) for c in cen])
        sh = 0.4 + 0.6 * np.clip(m.face_normals @ light, 0, 1)
        fc = np.c_[base * sh[:, None], np.full(len(cen), 0.9 if i == 2 else 1)]
        ax.add_collection3d(Poly3DCollection(m.triangles, facecolors=fc, linewidths=0))
    ax.set_xlim(-55, 55); ax.set_ylim(-55, 55); ax.set_zlim(-10, 250)
    ax.set_box_aspect((110, 110, 260)); ax.view_init(elev, azim); ax.set_axis_off(); ax.set_title(title)

fig = plt.figure(figsize=(13, 8), dpi=110)
draw(fig.add_subplot(131, projection="3d"), [0, 0, 0], "Assembled  H 205mm")
draw(fig.add_subplot(132, projection="3d"), [0, 0, 0], "Back (button)", azim=180, elev=10)
draw(fig.add_subplot(133, projection="3d"), [0, 0, 0], "Front (window)", azim=-10, elev=8)
plt.tight_layout(); plt.savefig("rocket_preview.png", facecolor="white")
from PIL import Image, ImageChops
im = Image.open("rocket_preview.png").convert("RGB")
bb = ImageChops.difference(im, Image.new("RGB", im.size, (255, 255, 255))).getbbox()
im.crop((bb[0] - 20, bb[1] - 20, bb[2] + 20, bb[3] + 20)).save("rocket_preview.png")
