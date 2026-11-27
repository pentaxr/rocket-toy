# 🚀 光る・鳴るロケットのおもちゃ

ボタンを押し続けると「さん、にー、いち！」のカウントダウンに続いて発射音が鳴り、3つのエンジンの炎がゆらめき、窓の中が色を変えながら光る、子供向けのロケットのおもちゃです。

外装は3Dプリント（光造形の外注）、電子部品は秋月電子やAmazonで買える市販品です。はんだ付けの経験が少なくても作れるように、部品と工具のリスト、配線図、手順をそろえました。

![完成イメージ（モデルから作ったプレビュー）](docs/images/rocket_preview.png)

## アイデア

- 子供が「自分で発射できる」ロケット。大きな押しボタン1つだけで遊べる。
- 押している間だけ動く。カウントダウン中に離すと発射が中止になり、発射中に離すと音と光がゆっくり消えていく。
- エンジンの炎（透明樹脂）が3本の脚を兼ねていて、そのまま机の上に立つ。
- 電池交換はビス2本を外して上部を開ける（子供が工具なしで電池を取り出せない）。

## 仕様

| 項目 | 内容 |
|---|---|
| 大きさ | 高さ約205mm、胴体の最大直径58mm |
| 外装 | 上部・下部の2分割＋炎3個。光造形（SLA）樹脂 |
| 操作 | 押しボタン1つ（押している間だけ動く）、底面に電源スイッチ |
| 音 | DFPlayer Mini で microSD の MP3 を再生。カウントダウン3種類からランダム＋発射音 |
| 光 | アドレス指定できるRGB LED（PL9823）×4：炎3個＋本体（窓）1個 |
| マイコン | Seeed Studio XIAO RP2040（Arduino） |
| 電源 | 単4アルカリ電池×3本（約4.5V） |

## リポジトリの中身

```
rocket-toy/
├── README.md                  ← このファイル（概要）
├── LICENSE                    ← MIT（プログラム）
├── LICENSE-CC-BY-4.0.md       ← CC BY 4.0（3Dモデル・音声・図）
├── docs/
│   ├── BOM.md                 ← 購入品リスト（部品名・スペック・代替品）
│   ├── tools.md               ← 工具リスト（初心者向け）
│   ├── build_guide.md         ← 3Dプリントの発注・組み立て・配線の手順
│   ├── breadboard_guide.md    ← ブレッドボードでの動作確認と Arduino への書き込み
│   └── images/
│       ├── wiring_diagram.png ← 配線図（SVG版もあり）
│       ├── wiring_diagram.svg
│       ├── body_led_position.png
│       └── rocket_preview.png
├── models/
│   ├── stl/                   ← JLC3DP に発注した STL
│   │   ├── rocket_upper.stl       上部（ノーズ＋上部胴体）×1
│   │   ├── rocket_lower.stl       下部（胴体＋エンジンポッド3基）×1
│   │   └── rocket_flame_x3.stl    炎 ×3（数量3で発注）
│   └── scripts/               ← モデルを作る Python スクリプト
│       ├── make_rocket.py         STL を生成（寸法の基準）
│       ├── thick.py               肉厚チェック
│       └── preview.py             色分けプレビュー画像
├── firmware/
│   └── rocket_toy/
│       └── rocket_toy.ino     ← Arduino スケッチ（XIAO RP2040 に書き込む）
├── sd_card/
│   └── mp3/                   ← microSD の /mp3/ にそのままコピーする
│       ├── 0001.mp3               発射音（点火＋約45秒）
│       ├── 0002.mp3               発射音の続き（約30秒、くり返し用）
│       ├── 0101.mp3               カウントダウン 声1（ふつう）
│       ├── 0102.mp3               カウントダウン 声2（高め・元気）
│       └── 0103.mp3               カウントダウン 声3（低め・ゆっくり）
└── tools/
    ├── make_sounds.py         ← sd_card/mp3 の音を作り直すスクリプト
    └── make_wiring.py         ← 配線図（SVG）を作り直すスクリプト
```

## 作り方の流れ

1. **部品と工具をそろえる** → [docs/BOM.md](docs/BOM.md)、[docs/tools.md](docs/tools.md)
2. **3Dプリントを発注する**（`models/stl/` の3ファイル。炎は数量3）→ [docs/build_guide.md](docs/build_guide.md) の1章
3. **ブレッドボードで動作確認し、プログラムを書き込む** → [docs/breadboard_guide.md](docs/breadboard_guide.md)
4. **塗装・はんだ付け・組み立て** → [docs/build_guide.md](docs/build_guide.md)

配線図：

![配線図](docs/images/wiring_diagram.png)

## 動き

```
ボタン   ▔▔╲＿＿＿＿＿＿＿＿＿＿＿＿＿＿＿＿＿＿＿＿＿＿＿＿＿＿╱▔▔▔▔▔
         押す                                          離す
音       ……[さん、にー、いち（3種類からランダム）]→[ゴォォォ…(続く)…]→小さくなって消える
炎LED    ……(かすかな種火)……………………→[ボッ！と点火→激しくゆらめく]→暗くなって消える
本体LED  ……(色を変えながら少しずつ明るく)…→[色と明るさが大きく波打つ]→暗くなって消える
```

- カウントダウンの声が終わった瞬間（DFPlayer の BUSY ピンで検出）に発射音へ切り替わります。
- 電源を入れると、LEDが 炎1→炎2→炎3→本体 の順に1個ずつ白く光ります（配線チェック）。
- 操作のしかた・音量・明るさは、スケッチ冒頭の「ここを変えて調整する」で変えられます。

## 音について

`sd_card/mp3/` の音は、どれも公開用に作り直したものです（実在の人の声や、出どころの分からない録音は入っていません）。

- 発射音（0001・0002）：ノイズから計算で作った効果音（`tools/make_sounds.py`）。
- カウントダウン（0101〜0103）：Open JTalk（[pyopenjtalk](https://github.com/r9y9/pyopenjtalk)）による合成音声。声のデータは HTS Voice "Mei"（© Nagoya Institute of Technology、[CC BY 3.0](https://creativecommons.org/licenses/by/3.0/)）。

自分や家族の声に差し替えるときは、[docs/build_guide.md](docs/build_guide.md) の「カウントダウンを録音する」を見てください。

## ライセンス

| 対象 | ライセンス |
|---|---|
| プログラム（`firmware/`、`models/scripts/`、`tools/`） | [MIT License](LICENSE) |
| 3Dモデル（`models/stl/`）、音（`sd_card/`）、図と文書（`docs/`、README） | [CC BY 4.0](LICENSE-CC-BY-4.0.md) |

- 作ったもの・改造したものを公開するときは、このリポジトリへのリンクなどでクレジットを書いてください。
- カウントダウンの声には、上記の HTS Voice "Mei"（CC BY 3.0）のクレジットも引き継いでください。
- このおもちゃは個人の工作として作ったものです。安全性の試験は行っていません。小さな部品・電池・ビスがあるため、小さな子供だけで分解できないようにし、大人が見ているところで遊ばせてください。

## 使っているライブラリ・ツール

- [arduino-pico](https://github.com/earlephilhower/arduino-pico)（RP2040 の Arduino ボード定義）
- [DFRobotDFPlayerMini](https://github.com/DFRobot/DFRobotDFPlayerMini)
- [Adafruit NeoPixel](https://github.com/adafruit/Adafruit_NeoPixel)
- [manifold3d](https://github.com/elalish/manifold)、[trimesh](https://github.com/mikedh/trimesh)（3Dモデルの生成）
- [pyopenjtalk](https://github.com/r9y9/pyopenjtalk)（合成音声）

---

## English summary

A light-up, sound-making rocket toy for kids (about 205 mm tall). Hold the big button: a "3, 2, 1" countdown plays, followed by a rocket roar, while three engine flames flicker and the window glows in shifting colours. Release during the countdown to abort; release during launch and it fades out.

- **Enclosure:** 3 STL files printed in SLA resin (ordered from JLC3DP: body in white resin, flames in clear resin, flame part ×3). Generated with Python (manifold3d / trimesh).
- **Electronics:** Seeed XIAO RP2040, DFPlayer Mini, 4× PL9823 addressable RGB LEDs (8 mm), 28 mm 8 Ω speaker, 19 mm metal push button, slide switch, 3× AAA alkaline cells.
- **Firmware:** `firmware/rocket_toy/rocket_toy.ino` (Arduino, libraries: DFRobotDFPlayerMini, Adafruit NeoPixel).
- **Audio:** copy `sd_card/mp3/` to a FAT32 microSD card as `/mp3/`. Sounds are synthesized (launch roar from noise; countdown voices by Open JTalk with the HTS voice "Mei", CC BY 3.0).
- **Docs** (Japanese): bill of materials with alternatives, beginner tool list, wiring diagram, breadboard test and build guide in `docs/`.
- **License:** code under MIT; 3D models, audio and documentation under CC BY 4.0.
