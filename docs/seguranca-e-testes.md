# Segurança e plano de testes

## Regras inegociáveis

- **Área privada cercada, sempre.** Nunca calçada pública, nunca perto
  de rua com gente. Geofence nenhum torna isso seguro ou legal.
- **Exclusão total de pessoas e animais** da área durante o corte. O
  tambor de martelos pode arremessar pedra a mais de 15 m. A detecção
  por visão é uma camada extra, não a garantia principal.
- **Supervisão humana com rádio de emergência na mão** em todos os
  testes e nas primeiras operações.
- Falha segura: perdeu comunicação, rádio, RTK ou sensor crítico →
  para a tração, desliga a embreagem (lâmina) e alerta. E-stop físico
  NC: fio rompido também para.
- Tambor com **balanceamento dinâmico** em oficina especializada antes
  do primeiro giro. Proteções sobre correias/correntes, cortinas de
  corrente, giroflex, buzina de aviso antes de partir/engatar.
- Operar só de dia (visão falha à noite/contraluz).

## Plano de testes em etapas (nunca pule etapa)

| Etapa | Teste | Critério para avançar |
|---|---|---|
| 0 | Bancada: ESP32, sensores, servos, sem motor | Watchdog e e-stop param tudo em < 500 ms |
| 1 | Tração com rodas suspensas | Direção diferencial correta, corrente não escapa |
| 2 | Motor ligado, **sem correia do tambor** | Partida, kill, acelerador, RPM e alternador OK |
| 3 | Tambor engatado, máquina calçada, área vazia | Sem vibração anormal, freio para em < 3 s |
| 4 | Manual por rádio/app, sem corte | Desvia, para no ultrassônico, e-stop por rádio funciona |
| 5 | Autônomo **sem embreagem**, geofence desenhado | Completa faixas, não sai do polígono, retoma após pausa |
| 6 | Corte em grama baixa, área cercada, ninguém dentro | Cobertura > 95%, sem faixas perdidas |
| 7 | Mato alto progressivo: 0,5 m → 1 m → 2 m → 3 m | Proteção do motor recua e recupera; sem superaquecimento |
| 8 | Injeção de falhas: matar o computador de bordo (Jetson), tirar GPS, desconectar sensor, boneco no caminho | Em todos: para, desliga lâmina, alerta |

**Nunca teste detecção de pessoa com pessoa real no caminho** — use um
boneco/manequim.

## Checklist antes de cada uso

- [ ] Área cercada e vazia (pessoas e animais fora)
- [ ] Combustível e óleo conferidos
- [ ] Tensão das correias e correntes
- [ ] Martelos, pinos e cortinas de corrente íntegros
- [ ] E-stop físico testado
- [ ] Rádio de emergência na mão de quem supervisiona
- [ ] RTK fixo antes de engatar a embreagem

## Status honesto

Protótipo em desenvolvimento. O código deste repositório é inicial e
foi testado em simulação (ver `tests/` e `simular.py`), **não é
certificado** e não foi validado em hardware real. Quem construir é
responsável por validar cada etapa acima antes de operar.
