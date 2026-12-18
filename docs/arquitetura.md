# Arquitetura

## Visão geral

```text
                    ┌─────────────────────────────────────────┐
                    │   PLACA-MÃE DE NOTEBOOK (Ubuntu 24.04)  │
                    │   ROS 2 Jazzy                           │
                    │  percepção │ planejamento │ controle    │
                    │  visão     │ cobertura    │ app/telem.  │
                    └──────┬───────────────┬──────────────────┘
                 USB serial│               │ USB 3.0 / USB-C
                    ┌──────▼──────┐   ┌────▼─────────────────────┐
                    │  ESP32-S3   │   │ 4 câmeras USB 360°       │
                    │ (tempo real │   │ GPS RTK ZED-F9P          │
                    │  e segurança│   │ IMU BNO085               │
                    │  independente)  │ roteador 4G/Wi-Fi        │
                    └──┬───┬───┬──┘   └──────────────────────────┘
          UART         │   │   │
   ┌──────────────┐    │   │   └──── 6 ultrassônicos, RPM, combustível,
   │ placa hover- │    │   │         tensão, temperatura, inclinação
   │ board c/ FOC │    │   └──────── servo do acelerador, atuador de
   └──┬────────┬──┘    │             altura, embreagem, partida, kill
  motor esq. motor dir.│
      │corrente 2,5:1  └──── relé de segurança ◄── E-STOP físico (NC)
      ▼                        ◄── rádio LoRa de emergência (heartbeat)
  rodas 13"                    ◄── watchdog: sem comando em 500 ms = para

  MOTOR 20 hp ──correia──► embreagem eletromagnética ──► tambor de martelos
       │
       └──correia──► alternador 14 V/90 A ──► bateria 12 V ──► eletrônica
                                          └─► carregador DC-DC ──► bateria 36 V tração
```

Decisão central: **o computador de bordo (Jetson ou placa de notebook) não é tempo real nem tem GPIO de segurança.** Quem manda nos atuadores e quem para a máquina é o ESP32-S3,
com lógica de segurança própria. Se o computador de bordo travar, o ESP32 para a
tração, desliga a embreagem e mata o motor sozinho. O computador de bordo só
decide *para onde ir*.

## Por que triturador de martelos (e não lâmina rotativa)

Mato de até 3 m não se corta com lâmina tipo disco: enrola, quebra e
arremessa pedra/galho como projétil. O tambor de martelos articulados
(flail mower) de 1,0 m a ~2.200 rpm (ponta do martelo ≈ 34,5 m/s) é a
solução das roçadeiras florestais de trator. Freio de tambor acionado
por mola para o tambor em menos de 3 s sem energia. Cortinas de
corrente na frente e atrás; barra empurradora frontal a 0,8 m deita o
mato alto sobre o tambor.

## Por que redução por corrente nos motores de hoverboard

Motor de hoverboard direto no chão não aguenta ~200 kg em grama/mato:
roda de 6,5" tem pouca altura livre e torque insuficiente (~15–20 N·m
de pico; a máquina pede ~40 N·m por lado em rampa de 10%). Com
redução 2,5:1 por corrente para roda pneumática de 13", cada motor
precisa de ~16 N·m — dentro do limite, com margem curta. Consequência:
inclinação máxima de 10% e nada de barro pesado.

## Sensores

| Sensor | Posição | Função |
|---|---|---|
| Ultrassônico FL/FR | Cantos frontais, 45° para fora | Obstáculo lateral-frontal |
| Ultrassônico RL/RR | Cantos traseiros, 45° para fora | Ré e giro |
| Ultrassônico baixo | Centro frontal, para baixo/frente | Borda, vala, altura da vegetação |
| Ultrassônico alto | Topo frontal, inclinado 60° p/ cima | Galho baixo, obstáculo suspenso |
| Câmeras 4× | Frente, trás, esquerda, direita (mastro 1,1 m) | Visão 360°, grama, pessoas |
| Antena GPS RTK | Topo do mastro, longe da ignição | Posição com precisão de cm |
| IMU BNO085 | Centro do chassi | Inclinação, rumo, odometria |

Ultrassônico de estacionamento **não substitui LiDAR em segurança**:
zona cega de ~25 cm, ângulo largo, grama alta absorve o eco. É sensor
de proximidade redundante. Leitura inválida = "desconhecido", nunca
"livre".

## Software

- **Computador de bordo:** NVIDIA Jetson Orin Nano Super 8 GB (preferido: GPU para visão/YOLO em tempo real, 7–25 W) ou placa-mãe de notebook. Ubuntu + ROS 2 Jazzy. Nós: percepção (visão +
  ultrassom), localização (RTK + IMU + odometria), planejador de
  cobertura, controle de tração, supervisor de segurança, proteção do
  motor, ponte com o ESP32, telemetria do app.
- **Neste repositório:** o núcleo dessa lógica em Python puro
  (`src/robo_rocador/`), sem dependências pesadas, para rodar e testar
  em qualquer máquina — inclusive no simulador. A integração ROS 2 é a
  camada seguinte, sobre estes módulos.
- **Visão:** segmentação de grama por HSV (filtro rápido) + modelo
  YOLO11n-seg treinado nas classes pessoa/animal/árvore/obstáculo/
  grama/calçada/terra/rua, exportado para OpenVINO INT8. Regra de
  fusão: só avança se visão disser "grama", geofence disser "dentro" e
  ultrassônico disser "livre".
- **App (Flutter):** combustível, RPM, bateria, posição no mapa,
  vídeo das 4 câmeras, altura de corte e comandos
  iniciar/pausar/parar/retornar. Backend em
  `src/robo_rocador/telemetria.py` (FastAPI/MQTT opcionais).
- **Cobertura:** faixas paralelas (boustrophedon) com 15% de
  sobreposição, recortadas ao polígono da área, com memória de células
  cortadas para retomar após pausa/abastecimento.
- **Geofence:** polígono GPS com margem de 0,8 m + previsão de saída
  (1,5 s à frente). Sem RTK fixo, não corta.

## Energia

Tração 2×500 W → ~28 A contínuos a 36 V (picos de 55 A). Bateria
36 V 20 Ah (720 Wh) é o buffer; o alternador de 90 A sustenta o
sistema com o motor ligado e repõe a bateria de tração via carregador
DC-DC de 10 A. Cabos: bateria de tração 10 mm² com fusível ANL 60 A e
contator; partida 25 mm²; alternador 16 mm²; demais circuitos com
fusível individual junto à fonte.


## Eletrônica de comando dos atuadores

- **Controlador dos motores de tração:** placa mainboard de hoverboard com
  firmware FOC de código aberto. Controla os dois motores de hoverboard
  (sensores Hall, limite de corrente configurável) e recebe direção e
  velocidade do ESP32-S3 por UART (protocolo 0xABCD). O contator de 36 V,
  comandado pelo relé de segurança, corta a energia dela em emergência —
  a placa não é item de segurança.
- **Driver de servos:** módulo PCA9685 (16 canais PWM por I2C) entre o
  ESP32-S3 e os servos do acelerador e do afogador. A alimentação dos
  servos (V+, 5–6 V) é separada da lógica e dimensionada para a corrente
  de travamento; o pino OE do PCA9685 é comandado pelo ESP32 para matar
  os pulsos em emergência, e a mola de retorno leva o acelerador para a
  marcha lenta.
