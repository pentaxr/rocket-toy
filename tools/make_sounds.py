#!/usr/bin/env python3
"""microSD 用の音（sd_card/mp3/ の5つのファイル）を作り直すスクリプト。

  0001.mp3  発射音（点火＋約45秒のゴーッという音）
  0002.mp3  発射音の続き（約30秒。つなぎ目なしでくり返せる）
  0101.mp3  カウントダウン「さん、にー、いち」声1（ふつう）
  0102.mp3  カウントダウン「さん、にー、いち」声2（高め・元気）
  0103.mp3  カウントダウン「さん、にー、いち」声3（低め・ゆっくり）

発射音はノイズから計算で作った効果音（録音素材は使っていない）。
カウントダウンは Open JTalk（pyopenjtalk）の合成音声。声のデータは
HTS Voice "Mei"（(c) Nagoya Institute of Technology, CC BY 3.0）。

使い方:
  pip install numpy pyopenjtalk
  python3 tools/make_sounds.py sd_card/mp3
  （ffmpeg が必要。WAV を 128kbps モノラルの MP3 に変換する）
"""
import os
import subprocess
import sys
import tempfile
import wave

import numpy as np

SR = 44100
rng = np.random.default_rng(2026)


# ---------------- 共通 ----------------
def bandpass(x, lo, hi, slope=6.0):
    """FFT でなめらかに帯域を切り出す（scipy なし）。"""
    n = len(x)
    f = np.fft.rfftfreq(n, 1 / SR)
    X = np.fft.rfft(x)
    g = np.ones_like(f)
    if lo > 0:
        g *= 1 / (1 + (lo / np.maximum(f, 1e-3)) ** slope)
    if hi:
        g *= 1 / (1 + (f / hi) ** slope)
    return np.fft.irfft(X * g, n)


def smooth_noise(n, rate_hz):
    """ゆっくり変化するランダムな値（0付近、±1程度）。"""
    k = max(2, int(n / SR * rate_hz) + 2)
    pts = rng.standard_normal(k)
    t = np.linspace(0, k - 1, n)
    i = np.floor(t).astype(int).clip(0, k - 2)
    u = t - i
    u = u * u * (3 - 2 * u)
    return pts[i] * (1 - u) + pts[i + 1] * u


def normalize(y, peak=0.89):
    return y / (np.max(np.abs(y)) + 1e-9) * peak


def soft(y, k=0.75):
    a = np.abs(y)
    return np.where(a <= k, y, np.sign(y) * (k + 0.15 * np.tanh((a - k) / 0.15)))


def save_mp3(path, y, sr=SR):
    y = np.clip(soft(y), -1, 1)
    with tempfile.TemporaryDirectory() as td:
        w = os.path.join(td, "t.wav")
        with wave.open(w, "wb") as ww:
            ww.setnchannels(1)
            ww.setsampwidth(2)
            ww.setframerate(sr)
            ww.writeframes((y * 32767).astype(np.int16).tobytes())
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", w, "-ac", "1", "-ar", "44100",
                        "-b:a", "128k", "-map_metadata", "-1", path], check=True)
    print("wrote", path, f"{len(y) / sr:.2f}s")


# ---------------- 発射音 ----------------
def roar(seconds):
    """ロケットの噴射音（定常部分）。小さいスピーカーでも聞こえるよう 150Hz〜4kHz 中心。"""
    n = int(seconds * SR)
    w = rng.standard_normal(n)
    low = bandpass(w, 60, 400, 4) * 2.2                    # ゴォォ（低い成分）
    mid = bandpass(rng.standard_normal(n), 300, 2200, 4)    # ザァァ（中くらい）
    high = bandpass(rng.standard_normal(n), 2500, 7000, 4) * 0.35  # シャー（高い成分）
    # ゆらぎ：音量と音色がゆっくり変わる
    am1 = 1 + 0.18 * smooth_noise(n, 3)
    am2 = 1 + 0.30 * smooth_noise(n, 7)
    # パチパチ（燃焼のはじける音）
    crackle = np.zeros(n)
    pos = rng.integers(0, n, int(seconds * 25))
    crackle[pos] = rng.uniform(0.5, 1.0, len(pos)) * rng.choice([-1, 1], len(pos))
    crackle = bandpass(crackle, 800, 5000, 4) * 6
    y = low * am1 + mid * am2 + high * am2 + crackle
    return y / np.std(y) * 0.22


def ignition(seconds=1.6):
    """点火：ボッ！という音のあと、噴射音が立ち上がる。"""
    n = int(seconds * SR)
    t = np.arange(n) / SR
    body = roar(seconds)
    env = np.clip((t - 0.15) / 0.9, 0, 1) ** 1.5           # 0.15秒から立ち上がる
    # ボッ（低い破裂音）
    boom_t = t - 0.15
    boom = np.where(boom_t >= 0, np.exp(-np.maximum(boom_t, 0) / 0.12), 0)
    boom = bandpass(rng.standard_normal(n), 40, 700, 4) * boom * 3.0
    # シュッ（点火直前の小さな音）
    hiss = bandpass(rng.standard_normal(n), 2000, 8000, 4) * np.exp(-((t - 0.08) / 0.05) ** 2) * 0.6
    return body * env + boom * 0.3 + hiss * 0.3


def xfade(a, b, sec=0.6):
    m = int(sec * SR)
    fo = np.cos(np.linspace(0, np.pi / 2, m))
    fi = np.sin(np.linspace(0, np.pi / 2, m))
    return np.concatenate([a[:-m], a[-m:] * fo + b[:m] * fi, b[m:]])


def make_launch():
    head = ignition(1.6)
    body = roar(45.0)
    y = xfade(head, body)
    return normalize(y)


def make_loop(seconds=30.0, fade=0.6):
    """最後と最初をクロスフェードして、くり返してもつなぎ目が分からないようにする。"""
    m = int(fade * SR)
    b = roar(seconds + fade)
    fo = np.cos(np.linspace(0, np.pi / 2, m))
    fi = np.sin(np.linspace(0, np.pi / 2, m))
    y = np.concatenate([b[-m:] * fo + b[:m] * fi, b[m:-m]])
    return normalize(y)


# ---------------- カウントダウン（合成音声） ----------------
VOICES = [
    # (ファイル番号, 速さ, 声の高さ[半音], 数字の間隔[秒])
    (101, 1.0, 0.0, 0.95),   # ふつう
    (102, 1.1, 4.0, 0.85),   # 高め・元気
    (103, 0.9, -3.0, 1.05),  # 低め・ゆっくり
]
WORDS = ["さん！", "にー！", "いち！"]


def trim(x, sr, th=0.02):
    a = np.abs(x) / (np.max(np.abs(x)) + 1e-9)
    idx = np.where(a > th)[0]
    pad = int(0.01 * sr)
    return x[max(0, idx[0] - pad): idx[-1] + pad]


def make_countdown(speed, half_tone, step):
    import pyopenjtalk
    out = np.zeros(int(SR * (step * 3 + 1.5)))
    end = 0
    for i, w in enumerate(WORDS):
        x, sr = pyopenjtalk.tts(w, speed=speed, half_tone=half_tone)
        x = trim(x.astype(np.float64) / 32768, sr)
        # 48kHz → 44.1kHz
        n = int(len(x) * SR / sr)
        x = np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x)
        x = bandpass(x, 120, None, 2)            # 小さいスピーカーで割れないよう低音を少し切る
        s = int(i * step * SR)
        out[s:s + len(x)] += x
        end = s + len(x)
    y = out[:end + int(0.05 * SR)]                # 最後に無音を残さない（すぐ発射音へ）
    f = int(0.01 * SR)
    y[-f:] *= np.linspace(1, 0, f)
    return normalize(y, 0.8)


def main():
    outdir = sys.argv[1] if len(sys.argv) > 1 else "."
    os.makedirs(outdir, exist_ok=True)
    save_mp3(os.path.join(outdir, "0001.mp3"), make_launch())
    save_mp3(os.path.join(outdir, "0002.mp3"), make_loop())
    for num, speed, ht, step in VOICES:
        save_mp3(os.path.join(outdir, f"{num:04d}.mp3"), make_countdown(speed, ht, step))


if __name__ == "__main__":
    main()
