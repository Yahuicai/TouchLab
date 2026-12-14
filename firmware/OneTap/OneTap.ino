/*
  OneTap | 桌面触屏辅助按键原型
  Arduino IDE 2，安装 Espressif Systems 的 esp32 3.x，选择 XIAO_ESP32C3。
  本程序只控制单轴舵机。与 PhysiClaw、AutoTapper 原装控制器不兼容。
  一次实体按键触发一次按压。无循环连点，不直接接入手机。
  无线可选：用带独立配对遥控器的常开无源干接点接收器替代按键。
  接收器用随按随通模式，松开即断开。控制板不运行蓝牙协议栈。

  接线
  1. XIAO ESP32C3 由 USB 供电。D2/GPIO4 接 SG90 位置舵机信号。
     舵机用独立稳压电源，按铭牌选电压（例如额定 4.8V），留足启动电流。
     舵机负极、舵机电源负极、XIAO GND 共地。两路电源正极不要相连。
  2. D3/GPIO5 接常开按钮一端或继电器 NO，GND 接另一端或 COM。
     接收器自行供电。用万用表确认输出为隔离的无源触点，不得给 GPIO 输入 5V。
  3. 建议在舵机电源正极串独立断电开关。支架要有机械止挡和柔性行程。
     禁止让螺丝、硬塑料、裸金属接触屏幕。笔尖不要接电源或市电。

  装配及初调
  1. 手机移出支架，先不装摇臂，上电让舵机回到 REST_US。断电装摇臂。
  2. 用与手机等高的硬纸板试按，先调机械高度。若方向反了，把
     TRAVEL_US 改成 -40。按实际行程小幅修正，每次先断电并移走手机。
  3. 用可回弹的软触控笔头。让笔头轻触纸板，给支架设硬限位，舵机不应堵转。
     舵机只抬起或放下轻质浮动笔，避免让舵机直接把笔压向屏幕。
     先用胶带临时固定笔杆，在手机画板中确认手离开笔杆后也能触发。
     识别不稳先解决笔尖电容耦合，勿增加压力。试机时人在旁边。
  4. 上电须先松开按钮。按住不连续触发，动作中按键不排队。
     若出现异常抖动、堵转、机构卡住，立即切断电源并移走手机。
     运行中断电或程序异常不能保证自动抬笔，请保留手动抬起机构。
*/
#include <Arduino.h>

constexpr uint8_t SERVO_PIN = 4;
constexpr uint8_t KEY_PIN = 5;
constexpr int REST_US = 1500;
constexpr int TRAVEL_US = 40; // 仅为空载初调值，不代表确定的角度或距离
constexpr int PRESS_US = REST_US + TRAVEL_US;
static_assert(REST_US >= 1200 && REST_US <= 1800 &&
              PRESS_US >= 1200 && PRESS_US <= 1800, "Check pulse settings");
constexpr uint32_t DEBOUNCE_MS = 30;
constexpr uint32_t SETTLE_MS = 750;
constexpr uint32_t DOWN_MS = 160;
constexpr uint32_t RETURN_MS = 350;
enum class Phase { Startup, WaitRelease, Ready, Down, Returning };
Phase phase = Phase::Startup;
uint32_t phaseAt = 0, rawAt = 0;
bool rawDown = false;

void setServo(int us) {
  // 50 Hz = 20,000 us per cycle, 14-bit timer
  const uint32_t duty = (uint32_t(us) * 16384UL + 10000UL) / 20000UL;
  if (!ledcWrite(SERVO_PIN, duty)) {
    ledcDetach(SERVO_PIN);
    pinMode(SERVO_PIN, OUTPUT);
    digitalWrite(SERVO_PIN, LOW);
    Serial.println("PWM write failed. Disconnect servo power.");
    while (true) delay(1000);
  }
}
void setup() {
  Serial.begin(115200);
  pinMode(KEY_PIN, INPUT_PULLUP);
  if (!ledcAttach(SERVO_PIN, 50, 14)) {
    Serial.println("PWM setup failed. Check board/core.");
    while (true) delay(1000);
  }
  setServo(REST_US);
  phaseAt = rawAt = millis();
  rawDown = digitalRead(KEY_PIN) == LOW;
}
void loop() {
  const uint32_t now = millis();
  const bool pressed = digitalRead(KEY_PIN) == LOW;
  if (pressed != rawDown) { rawDown = pressed; rawAt = now; }
  const bool stable = now - rawAt >= DEBOUNCE_MS;
  switch (phase) {
    case Phase::Startup:
      if (now - phaseAt >= SETTLE_MS) phase = Phase::WaitRelease;
      break;
    case Phase::WaitRelease:
      if (stable && !pressed) phase = Phase::Ready;
      break;
    case Phase::Ready:
      if (stable && pressed) {
        setServo(PRESS_US);
        phaseAt = now;
        phase = Phase::Down;
      }
      break;
    case Phase::Down:
      if (now - phaseAt >= DOWN_MS) {
        setServo(REST_US);
        phaseAt = now;
        phase = Phase::Returning;
      }
      break;
    case Phase::Returning:
      if (now - phaseAt >= RETURN_MS) phase = Phase::WaitRelease;
      break;
  }
  delay(1);
}
