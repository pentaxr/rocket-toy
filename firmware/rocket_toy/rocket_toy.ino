// ロケットのおもちゃ（光る・鳴るロケット）
// SPDX-License-Identifier: MIT
//
//   ボタン → ランダムな「さん、にー、いち」→ 発射音（押している間ずっと続く）
//   LED 4個：エンジンの炎 ×3（ゆらめく）＋ 本体の中 ×1（色と明るさがゆっくり変わる）
//   電源を入れると、LEDが 炎1→炎2→炎3→本体 の順に1個ずつ白く光る（配線チェック）
//
// ボード : Seeed Studio XIAO RP2040（ボードマネージャ "Raspberry Pi Pico/RP2040/RP2350"）
// ライブラリ : DFRobotDFPlayerMini, Adafruit NeoPixel
//
// 配線
//   XIAO D1  ── 押しボタン(NO端子)、ボタンのC端子 ── GND   (内部プルアップ)
//   XIAO D2  ── 330Ω ── 炎LED1 → 炎LED2 → 炎LED3 → 本体LED1
//                        (各LEDの DOUT を次のLEDの DIN へ。PL9823-F8)
//   XIAO D3  ── 1kΩ ── DFPlayer BUSY   (再生中はLOW)
//   XIAO D6(TX) ── 1kΩ ── DFPlayer RX
//   XIAO D7(RX) ── DFPlayer TX
//   電池+(4.5V) ── スライドSW ── XIAO 5V / DFPlayer VCC / LED×4 VDD
//                 （＋と−の間に 470µF の電解コンデンサ。足の長い方が＋）
//   GND は全て共通
//   ※ USBで書き込むときは電源スライドSWをOFFにすること
//
// microSD（FAT32）の中身
//   /mp3/0001.mp3   発射音（点火＋約45秒のゴーッという音）
//   /mp3/0002.mp3   発射音の続き（約30秒。押し続けている間くり返す）
//   /mp3/0101.mp3   カウントダウン 声1
//   /mp3/0102.mp3   カウントダウン 声2
//   /mp3/0103.mp3   カウントダウン 声3 …（COUNTDOWN_COUNT 個まで。ランダムに1つ鳴る）

#include <DFRobotDFPlayerMini.h>
#include <Adafruit_NeoPixel.h>

// ===================== ここを変えて調整する =====================
// 操作パターン
//   false = パターンB：1回押すとカウントダウン→発射。押し続けている間は発射音が続き、離すと止まる
//   true  = パターンA：押している間だけ動く。カウントダウン中に離すとすぐ止まる
const bool HOLD_TO_RUN = true;

const int COUNTDOWN_FIRST = 101;   // カウントダウンの最初の番号（/mp3/0101.mp3）
const int COUNTDOWN_COUNT = 3;     // カウントダウンの数（0101〜0103 の3種類）。増やしたらこの数を変える（最大99）

const int TRACK_LAUNCH = 1;        // /mp3/0001.mp3
const int TRACK_LOOP   = 2;        // /mp3/0002.mp3

const int VOLUME = 20;             // 0〜30（子供の耳のため大きくしすぎない）
const unsigned long MIN_LAUNCH_MS = 3000;   // パターンB：ボタンを離していても最低これだけ発射する
const unsigned long FADE_MS = 1500;         // 離したあと音と光が消えるまでの時間

const uint8_t FLAME_MAX = 255;     // 炎LEDの最大の明るさ（0〜255）
const uint8_t BODY_MAX  = 255;     // 本体LEDの最大の明るさ（0〜255）
const bool    LED_CHECK = true;    // true = 電源を入れたとき、LEDを1個ずつ順に光らせて配線を確かめる
// ================================================================

const int BUTTON_PIN   = D1;     // ※ PIN_LED などの名前はボード側で使われているので使わない
const int LED_DATA_PIN = D2;
const int BUSY_PIN     = D3;
const int NUM_FLAME  = 3;          // LED番号 0,1,2 = 炎
const int NUM_BODY   = 1;          // LED番号 3 = 本体（炎LED3 の DOUT の先）
const int NUM_LEDS   = NUM_FLAME + NUM_BODY;

// BUSYピンが使えないとき（未配線など）のための保険
const unsigned long BUSY_START_WAIT_MS   = 1000;  // 再生命令からBUSYがLOWになるまで待つ最大時間
const unsigned long COUNTDOWN_FALLBACK_MS = 3500; // BUSYが使えないときのカウントダウンの長さ
const unsigned long COUNTDOWN_MAX_MS     = 10000; // カウントダウンが長すぎるときの打ち切り

DFRobotDFPlayerMini player;
Adafruit_NeoPixel leds(NUM_LEDS, LED_DATA_PIN, NEO_RGB + NEO_KHZ800);

enum State { ST_IDLE, ST_COUNTDOWN, ST_LAUNCH, ST_FADEOUT };
State state = ST_IDLE;
unsigned long stateMs = 0;        // いまの状態に入った時刻
unsigned long fadeStartMs = 0;
int lastCountdown = -1;
bool seeded = false;
int fadeVolume = VOLUME;

// ---------------- 再生と BUSY ピン ----------------
unsigned long playCmdMs = 0;
int curTrack = 0;
bool busySeen = false;            // この再生でBUSYがLOWになったか
unsigned long busyHighSince = 0;

void play(int track) {
  player.playMp3Folder(track);
  curTrack = track;
  playCmdMs = millis();
  busySeen = false;
  busyHighSince = 0;
}

// 再生が終わったら true。BUSY が一度も LOW にならないときは false のまま（呼び出し側で時間切れを判断）
bool playFinished() {
  bool busyLow = (digitalRead(BUSY_PIN) == LOW);
  if (busyLow) {
    busySeen = true;
    busyHighSince = 0;
    return false;
  }
  if (!busySeen) return false;
  if (busyHighSince == 0) busyHighSince = millis();
  return millis() - busyHighSince >= 40;      // 40ms 続けてHIGHなら「終わった」
}

bool busyWorking() {
  return busySeen || (millis() - playCmdMs < BUSY_START_WAIT_MS);
}

// ---------------- ボタン（チャタリング除去） ----------------
bool btnStable = false;           // true = 押されている
bool btnRaw = false;
unsigned long btnChangeMs = 0;
bool btnPressedEdge = false;

void readButton() {
  bool raw = (digitalRead(BUTTON_PIN) == LOW);
  if (raw != btnRaw) { btnRaw = raw; btnChangeMs = millis(); }
  btnPressedEdge = false;
  if (raw != btnStable && millis() - btnChangeMs >= 20) {
    btnStable = raw;
    if (btnStable) btnPressedEdge = true;
  }
}

// ---------------- 光の演出 ----------------
float frand() { return random(0, 1000) / 1000.0; }

// 炎：k = 噴射の強さ 0.0〜1.0
void drawFlames(float k) {
  for (int i = 0; i < NUM_FLAME; i++) {
    float f = k * (0.55 + 0.45 * frand());            // ゆらぎ
    uint8_t r = FLAME_MAX * f;
    uint8_t g = (60 + random(0, 90)) * f * FLAME_MAX / 255;
    uint8_t b = (random(0, 10) == 0 ? 30 : 0) * f;    // ときどき白っぽく
    leds.setPixelColor(i, r, g, b);
  }
}

// 本体：1個。色相がゆっくり一周し、明るさが波打つ
//   level = 全体の明るさ 0.0〜1.0、speed = 色が変わる速さ（1.0で約6秒で一周）
float bodyHue = 0;                // 0〜65535
unsigned long lastBodyMs = 0;

void drawBody(float level, float speed) {
  unsigned long now = millis();
  bodyHue += (now - lastBodyMs) * speed * 65536.0 / 6000.0;
  while (bodyHue >= 65536) bodyHue -= 65536;
  lastBodyMs = now;
  float t = now / 1000.0;
  float wave = 0.65 + 0.25 * sin(t * 2 * PI / 1.9) + 0.10 * sin(t * 2 * PI / 0.55);  // ふわふわ
  float v = constrain(level * wave, 0.0, 1.0);
  // gamma32 で補正すると暗い場面でほぼ消えて見えるため、補正はしない
  uint32_t c = leds.ColorHSV((uint16_t)bodyHue, 230, (uint8_t)(BODY_MAX * v));
  for (int i = NUM_FLAME; i < NUM_LEDS; i++) leds.setPixelColor(i, c);
}

// 発射開始からの噴射の強さ（点火のフラッシュ → 全開）
float thrust(unsigned long ms) {
  float t = ms / 1000.0;
  float up = constrain(t / 0.8, 0.0, 1.0);
  up = up * sqrt(up);
  float ignition = exp(-sq((t - 0.25) / 0.15));
  return constrain(up + 0.6 * ignition, 0.0, 1.0);
}

void allOff() {
  leds.clear();
  leds.show();
}

// ---------------- 状態の切り替え ----------------
void enter(State s) {
  state = s;
  stateMs = millis();
}

void startCountdown() {
  if (!seeded) { randomSeed(micros()); seeded = true; }   // 押した瞬間の時刻で乱数を混ぜる
  int n = 0;
  if (COUNTDOWN_COUNT > 1) {
    do { n = random(0, COUNTDOWN_COUNT); } while (n == lastCountdown);  // 同じ人が2回続かない
  }
  lastCountdown = n;
  player.volume(VOLUME);
  delay(30);
  play(COUNTDOWN_FIRST + n);
  bodyHue = random(0, 65536);
  lastBodyMs = millis();
  Serial.print("countdown "); Serial.println(COUNTDOWN_FIRST + n);
  enter(ST_COUNTDOWN);
}

void startLaunch() {
  play(TRACK_LAUNCH);
  Serial.println("launch");
  enter(ST_LAUNCH);
}

void startFade() {
  fadeStartMs = millis();
  fadeVolume = VOLUME;
  Serial.println("fade");
  enter(ST_FADEOUT);
}

void stopAll() {
  player.stop();
  delay(30);
  player.volume(VOLUME);
  allOff();
  Serial.println("stop");
  enter(ST_IDLE);
}

// 配線チェック：0番から順に1個ずつ白く光らせる（炎1→炎2→炎3→本体）
void ledCheck() {
  for (int i = 0; i < NUM_LEDS; i++) {
    leds.clear();
    leds.setPixelColor(i, 80, 80, 80);
    leds.show();
    Serial.print("LED check "); Serial.println(i);
    delay(400);
  }
  allOff();
}

// ---------------- setup / loop ----------------
void setup() {
  pinMode(BUTTON_PIN, INPUT_PULLUP);
  pinMode(BUSY_PIN, INPUT_PULLUP);
  Serial.begin(115200);
  leds.begin();
  leds.setBrightness(255);
  allOff();
  if (LED_CHECK) ledCheck();

  Serial1.begin(9600);
  delay(1500);                          // DFPlayer の起動待ち
  player.begin(Serial1, false, false);  // ACK待ちをしない（互換品で動きが止まらないように）
  delay(100);
  player.volume(VOLUME);
}

void loop() {
  readButton();
  unsigned long el = millis() - stateMs;

  switch (state) {
    case ST_IDLE:
      if (btnPressedEdge) startCountdown();
      break;

    case ST_COUNTDOWN: {
      if (HOLD_TO_RUN && !btnStable) { stopAll(); break; }
      // 本体の光が少しずつ強くなる。炎は種火のようにかすかにゆらぐ
      drawBody(0.25 + 0.5 * constrain(el / 3000.0, 0.0, 1.0), 0.6);
      drawFlames(0.06);
      leds.show();
      bool done;
      if (busyWorking()) done = playFinished() || el > COUNTDOWN_MAX_MS;
      else               done = el > COUNTDOWN_FALLBACK_MS;      // BUSYが反応しないとき
      if (done) startLaunch();
      break;
    }

    case ST_LAUNCH: {
      drawFlames(thrust(el));
      drawBody(min(1.0, 0.75 + el / 3000.0), 1.6);
      leds.show();
      // 音が最後まで行ったら、続きの音をくり返す
      if (busyWorking() && playFinished()) play(TRACK_LOOP);
      else if (!busyWorking()) {                    // BUSYが反応しないときの保険（曲の長さで切り替え）
        unsigned long len = (curTrack == TRACK_LAUNCH) ? 45500 : 29500;
        if (millis() - playCmdMs > len) play(TRACK_LOOP);
      }
      unsigned long minMs = HOLD_TO_RUN ? 0 : MIN_LAUNCH_MS;
      if (!btnStable && el >= minMs) startFade();
      break;
    }

    case ST_FADEOUT: {
      unsigned long ft = millis() - fadeStartMs;
      float k = 1.0 - constrain((float)ft / FADE_MS, 0.0, 1.0);
      // 音量を少しずつ下げる（一度に送りすぎないよう、1段ずつ間をあける）
      int target = (int)(VOLUME * k);
      if (target < fadeVolume && ft >= (unsigned long)(VOLUME - fadeVolume) * 60) {
        fadeVolume--;
        player.volume(fadeVolume);
      }
      drawFlames(k * k);
      drawBody(0.9 * k, 1.0);
      leds.show();
      if (ft >= FADE_MS + 200) stopAll();
      break;
    }
  }
  delay(20);
}
