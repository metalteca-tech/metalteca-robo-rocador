# Robô Roçador Autônomo — @metalteca

Projeto aberto de um robô que corta grama e roça mato alto (até ~3 m)
sozinho: varre a área em faixas como um robô aspirador, detecta onde há
grama, desvia de obstáculos, para a lâmina se detectar pessoa ou
animal e não sai da área delimitada por GPS.

> **Status honesto:** protótipo em desenvolvimento. O código aqui é
> inicial, roda e é testado em **simulação**, e ainda **não foi
> validado em hardware real nem é certificado**. Construa e teste por
> etapas (ver [docs/seguranca-e-testes.md](docs/seguranca-e-testes.md)).

## ⚠️ Segurança primeiro

- **Área privada cercada, sempre.** Nunca calçada pública, nunca perto
  de rua com gente — geofence nenhum torna isso seguro ou legal.
- **Ninguém dentro da área durante o corte** (pessoas e animais fora):
  o tambor de martelos pode arremessar pedra a mais de 15 m.
- Parada de emergência física e por rádio independente, falha segura
  (perdeu comunicação/sensor/RTK → para tudo e desliga a lâmina),
  embreagem eletromagnética + freio de tambor.

## O projeto em resumo

| Parte | Solução |
|---|---|
| Corte | Motor a combustão 20 hp + **triturador de martelos** de 1,0 m (lâmina rotativa não roça mato de 3 m) |
| Tração | 2 motores de hoverboard 500 W, direção diferencial, redução por corrente 2,5:1 para rodas 13" |
| Cérebro | NVIDIA Jetson Orin Nano Super 8 GB (ou placa-mãe de notebook) com Ubuntu + ROS 2 decidindo a rota e rodando a visão |
| Segurança em tempo real | ESP32-S3 com watchdog, e-stop NC e heartbeat de rádio — para a máquina mesmo se o computador de bordo travar |
| Sensores | 6 ultrassônicos (4 cantos, 1 baixo, 1 alto), 4 câmeras 360°, GPS RTK, IMU |
| Energia | Alternador 14 V/90 A carrega bateria 12 V e, via DC-DC, a bateria de tração 36 V |
| Altura de corte | Atuador linear, 50 mm (grama) a 300 mm (mato alto), automática ou pelo app |
| App | Combustível, RPM, bateria, mapa, vídeo das câmeras; iniciar/pausar/parar/retornar |

Funcionalidades do software: cobertura boustrophedon com memória do
que já foi cortado, geofence GPS com margem e previsão de saída,
detecção de grama por visão (HSV + modelo de segmentação), parada por
pessoa/animal, e proteção do motor — se a rotação cair sob carga, o
robô recua, sobe a plataforma e tenta de novo (máx. 3 vezes, depois
desliga e alerta).

## Rodando o simulador (sem hardware, sem instalar nada)

Requer só Python 3.10+:

```bash
python3 simular.py
```

O robô virtual percorre 12 faixas num terreno de 20 × 12 m, desvia de
uma árvore, para a lâmina ao detectar uma pessoa, se recupera de uma
queda de RPM em mato pesado e termina sem violar o geofence,
imprimindo o log e o resumo da cobertura.

## Rodando os testes

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

23 testes cobrindo cobertura, geofence, supervisor de segurança,
proteção do motor, visão por HSV e comandos do app. (Se você tiver o
pytest instalado, `PYTHONPATH=src pytest tests/` também funciona.)

## Estrutura do repositório

```text
robo-rocador/
├── README.md
├── simular.py                  # simulador executável (sem hardware)
├── requirements.txt            # núcleo é só biblioteca padrão
├── docs/
│   ├── lista-de-materiais.md   # BOM completa (~R$ 41.650 estimados)
│   ├── arquitetura.md          # blocos, mecânica, energia, sensores
│   └── seguranca-e-testes.md   # regras + plano de testes em etapas
├── src/robo_rocador/
│   ├── cobertura.py            # faixas boustrophedon + memória de corte
│   ├── geofence.py             # ponto-em-polígono com margem + previsão
│   ├── supervisor.py           # segurança + proteção do motor por RPM
│   ├── visao.py                # grama por HSV (OpenCV opcional)
│   ├── telemetria.py           # estado/comandos do app (FastAPI/MQTT opcionais)
│   ├── geometria.py            # geometria 2D sem dependências
│   └── simulador.py            # cenário virtual completo
├── firmware/esp32_s3/
│   ├── main.cpp                # watchdog, e-stop, ultrassônicos, RPM, UART hoverboard
│   └── platformio.ini
└── tests/                      # unittest (ou pytest)
```

## Documentação

- [Lista de materiais](docs/lista-de-materiais.md) — item,
  especificação, quantidade e preço estimado de tudo.
- [Arquitetura](docs/arquitetura.md) — por que triturador de martelos,
  por que redução nos motores de hoverboard, sensores e energia.
- [Segurança e testes](docs/seguranca-e-testes.md) — regras e o plano
  de testes da bancada ao campo.

## Limitações conhecidas

- Tração de hoverboard tem margem de torque curta: inclinação máxima
  de ~10%, sem barro pesado.
- Ultrassônico em mato alto perde o eco — é sensor redundante, não
  substitui LiDAR nem a cerca.
- GPS sem RTK (erro de metros) não serve para autonomia: sem fixo,
  não corta.
- Visão à noite/contraluz falha: operar só de dia.

## Licença

MIT — ver [LICENSE](LICENSE). Use, modifique e compartilhe; a
responsabilidade pela construção e operação segura é de quem constrói.
