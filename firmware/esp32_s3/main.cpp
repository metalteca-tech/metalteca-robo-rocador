// Robô roçador autônomo @metalteca — firmware do ESP32-S3
//
// O ESP32-S3 é o controlador de segurança em tempo real. O computador de
// bordo (placa de notebook) só decide para onde ir; quem manda nos
// atuadores e quem para a máquina é este firmware:
//   - watchdog de comando: sem comando do notebook por 500 ms, para tudo;
//   - e-stop físico NC (fio rompido também para);
//   - heartbeat do rádio de emergência LoRa: sem sinal por 1 s, para tudo;
//   - saídas nascem desligadas no setup(), antes de qualquer outra coisa.
//
// Protocolo com o notebook (USB serial, 115200):
//   recebe: "V<vel -1000..1000> D<dir -1000..1000> E<embreagem 0/1> A<acelerador 0..100>\n"
//   envia:  JSON com rpm, distâncias dos 6 ultrassônicos, estop e rádio.
//
// ATENÇÃO: código inicial de protótipo. Calibre pinos, pulsos/volta do
// RPM e limites antes de ligar qualquer atuador de verdade. Teste em
// bancada, sem correia do tambor, seguindo docs/seguranca-e-testes.md.

#include <Arduino.h>
#include <ESP32Servo.h>

// ---- pinos (ajuste conforme a sua placa de interface) ----
constexpr int PIN_ESTOP = 4;        // NC p/ GND com pull-up: HIGH = emergência
constexpr int PIN_RADIO = 5;        // heartbeat do receptor LoRa
constexpr int PIN_RPM = 6;          // sensor Hall / captação da ignição
constexpr int PIN_SERVO_ACEL = 21;  // servo do acelerador (mola p/ lenta)
constexpr int PIN_EMBREAGEM = 41;   // relé da embreagem eletromagnética PTO
constexpr int PIN_KILL = 42;        // relé que mata a ignição do motor
constexpr int PIN_PARTIDA = 47;     // relé do motor de partida
constexpr int PIN_HOVER_RX = 18;    // UART -> placa hoverboard (firmware FOC)
constexpr int PIN_HOVER_TX = 17;
// 6 ultrassônicos JSN-SR04T: 4 cantos, 1 baixo (frente), 1 alto (frente)
const int TRIG[6] = {11, 13, 15, 35, 36, 37};
const int ECHO[6] = {12, 14, 16, 38, 39, 40};

constexpr uint32_t WATCHDOG_COMANDO_MS = 500;
constexpr uint32_t WATCHDOG_RADIO_MS = 1000;
constexpr float PULSOS_POR_VOLTA = 1.0f;  // calibre com tacômetro óptico

Servo servoAcel;
volatile uint32_t pulsosRPM = 0;
uint32_t ultimoComandoMs = 0, ultimoRadioMs = 0;
int16_t cmdDirecao = 0, cmdVelocidade = 0;
bool embreagemPedida = false;
float distanciaM[6];

void IRAM_ATTR isrRPM() { pulsosRPM++; }

struct __attribute__((packed)) CmdHover {
  uint16_t inicio = 0xABCD;
  int16_t direcao;
  int16_t velocidade;
  uint16_t checksum;
};

void enviarHoverboard(int16_t dir, int16_t vel) {
  CmdHover c;
  c.direcao = dir;
  c.velocidade = vel;
  c.checksum = c.inicio ^ (uint16_t)dir ^ (uint16_t)vel;
  Serial2.write((uint8_t *)&c, sizeof(c));
}

void pararTudo() {
  enviarHoverboard(0, 0);
  digitalWrite(PIN_EMBREAGEM, LOW);  // desliga a lâmina/tambor
  servoAcel.write(15);               // acelerador volta p/ marcha lenta
}

float lerUltrassonico(int i) {
  // um sensor por vez: disparar todos juntos gera eco cruzado
  digitalWrite(TRIG[i], LOW);
  delayMicroseconds(2);
  digitalWrite(TRIG[i], HIGH);
  delayMicroseconds(10);
  digitalWrite(TRIG[i], LOW);
  long us = pulseIn(ECHO[i], HIGH, 30000);
  return us == 0 ? -1.0f : us * 0.0001715f;  // metros; -1 = desconhecido
}

void setup() {
  // estado seguro ANTES de qualquer outra inicialização
  pinMode(PIN_EMBREAGEM, OUTPUT);
  digitalWrite(PIN_EMBREAGEM, LOW);
  pinMode(PIN_KILL, OUTPUT);
  digitalWrite(PIN_KILL, HIGH);  // motor morto até ordem explícita
  pinMode(PIN_PARTIDA, OUTPUT);
  digitalWrite(PIN_PARTIDA, LOW);

  pinMode(PIN_ESTOP, INPUT_PULLUP);
  pinMode(PIN_RADIO, INPUT);
  pinMode(PIN_RPM, INPUT_PULLUP);
  attachInterrupt(PIN_RPM, isrRPM, FALLING);
  for (int i = 0; i < 6; i++) {
    pinMode(TRIG[i], OUTPUT);
    pinMode(ECHO[i], INPUT);
    distanciaM[i] = -1.0f;
  }
  servoAcel.attach(PIN_SERVO_ACEL);
  servoAcel.write(15);
  Serial.begin(115200);  // notebook
  Serial2.begin(115200, SERIAL_8N1, PIN_HOVER_RX, PIN_HOVER_TX);
  ultimoComandoMs = ultimoRadioMs = millis();
}

void loop() {
  uint32_t agora = millis();
  bool emergencia = digitalRead(PIN_ESTOP) == HIGH;
  if (digitalRead(PIN_RADIO)) ultimoRadioMs = agora;
  bool radioOk = (agora - ultimoRadioMs) < WATCHDOG_RADIO_MS;
  bool comandoOk = (agora - ultimoComandoMs) < WATCHDOG_COMANDO_MS;

  if (Serial.available()) {
    String linha = Serial.readStringUntil('\n');
    int v, d, e, a;
    if (sscanf(linha.c_str(), "V%d D%d E%d A%d", &v, &d, &e, &a) == 4) {
      cmdVelocidade = constrain(v, -1000, 1000);
      cmdDirecao = constrain(d, -1000, 1000);
      embreagemPedida = (e != 0);
      servoAcel.write(map(constrain(a, 0, 100), 0, 100, 15, 165));
      ultimoComandoMs = agora;
    }
  }

  if (emergencia || !radioOk || !comandoOk) {
    pararTudo();
    if (emergencia) digitalWrite(PIN_KILL, HIGH);  // mata o motor
  } else {
    enviarHoverboard(cmdDirecao, cmdVelocidade);
    digitalWrite(PIN_EMBREAGEM, embreagemPedida ? HIGH : LOW);
  }

  // ultrassônicos em rodízio, um a cada 60 ms (~2,8 Hz por sensor)
  static int sensorAtual = 0;
  static uint32_t ultimoSensorMs = 0;
  if (agora - ultimoSensorMs > 60) {
    ultimoSensorMs = agora;
    distanciaM[sensorAtual] = lerUltrassonico(sensorAtual);
    sensorAtual = (sensorAtual + 1) % 6;
  }

  // telemetria para o notebook a cada 200 ms
  static uint32_t ultimoRelatorioMs = 0, pulsosAnt = 0;
  if (agora - ultimoRelatorioMs > 200) {
    float rpm = (pulsosRPM - pulsosAnt) * (60000.0f / 200.0f) / PULSOS_POR_VOLTA;
    pulsosAnt = pulsosRPM;
    ultimoRelatorioMs = agora;
    Serial.printf(
        "{\"rpm\":%.0f,\"us\":[%.2f,%.2f,%.2f,%.2f,%.2f,%.2f],"
        "\"estop\":%d,\"radio\":%d}\n",
        rpm, distanciaM[0], distanciaM[1], distanciaM[2], distanciaM[3],
        distanciaM[4], distanciaM[5], emergencia ? 1 : 0, radioOk ? 1 : 0);
  }
}
