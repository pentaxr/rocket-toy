"""肉厚チェック：各面から内向きにレイを飛ばし、反対側の面までの距離を測る（メモリ節約のため分割実行）"""
import sys, numpy as np, trimesh
def check(path, n=6000, lim=1.2, show=8):
    m = trimesh.load(path); m.merge_vertices()
    rng = np.random.default_rng(1)
    idx = rng.choice(len(m.faces), n, p=m.area_faces/m.area_faces.sum())
    o = m.triangles_center[idx] - m.face_normals[idx]*1e-3; d = -m.face_normals[idx]
    t = np.full(n, np.inf)
    for a in range(0, n, 500):
        loc, ri, fi = m.ray.intersects_location(o[a:a+500], d[a:a+500], multiple_hits=False)
        dist = np.linalg.norm(loc - o[a+ri], axis=1)
        par = np.einsum('ij,ij->i', m.face_normals[fi], d[a+ri]) > 0.8   # ほぼ平行な向かい合う面だけを「壁」とみなす（角のくさび形は除外）
        t[a+ri[par]] = dist[par]
    print(f"{path}: min={t.min():.2f}mm  <0.8: {(t<0.8).sum()}  <{lim}: {(t<lim).sum()} / {n}")
    for i in np.argsort(t)[:show]:
        if t[i] < lim: print("   pos", np.round(m.triangles_center[idx[i]],1), "n", np.round(m.face_normals[idx[i]],2), "t", round(t[i],2))
for p in sys.argv[1:]: check(p)
