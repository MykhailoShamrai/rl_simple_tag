# Ewaluacja krzyżowa

Wiersze: drapieżniki, kolumny: ofiara (grupa = sposób treningu + algorytm; seq = etap 2, sp-sim = self-play równoczesny, sp-alt<N>k = naprzemienny co N tys. kroków, sp-altwin = naprzemienny wg odsetka wygranych, +init = start z modeli etapu 2). Wartość: kolizje / epizod, średnia po wszystkich parach runów z danych grup (bez par z tego samego runu self-play).

## adv2 spd1.0 po0: kolizje / epizod

| pred_group | random | sp-sim IPPO | sp-sim MAPPO |
|---|---|---|---|
| random | 0.38 | 0.05 | 0.06 |
| seq IPPO | 5.02 | 0.63 | 0.66 |
| seq MAPPO | 4.95 | 0.64 | 0.69 |
| sp-sim IPPO | 3.23 | 0.99 | 1.04 |
| sp-sim MAPPO | 3.44 | 0.88 | 0.93 |

## adv2 spd1.0 po0: % epizodów ze złapaniem

| pred_group | random | sp-sim IPPO | sp-sim MAPPO |
|---|---|---|---|
| random | 15.00 | 4.33 | 4.50 |
| seq IPPO | 92.67 | 29.22 | 30.78 |
| seq MAPPO | 92.67 | 30.50 | 31.56 |
| sp-sim IPPO | 80.00 | 39.92 | 42.11 |
| sp-sim MAPPO | 81.67 | 36.28 | 40.58 |

## adv3 spd0.75 po0: kolizje / epizod

| pred_group | random |
|---|---|
| random | 0.56 |
| seq IPPO | 8.22 |
| seq MAPPO | 8.04 |

## adv3 spd0.75 po0: % epizodów ze złapaniem

| pred_group | random |
|---|---|
| random | 23.00 |
| seq IPPO | 96.67 |
| seq MAPPO | 97.17 |

## adv3 spd1.0 po0: kolizje / epizod

| pred_group | random | seq IPPO | seq MAPPO | sp-alt500k IPPO | sp-alt500k MAPPO | sp-alt500k+init IPPO | sp-alt500k+init MAPPO | sp-altwin IPPO | sp-altwin MAPPO | sp-sim IPPO | sp-sim MAPPO | sp-simpool50 IPPO | sp-simpool50 MAPPO |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| random | 0.65 | 0.18 | 0.24 | 0.21 | 0.20 | 0.14 | 0.17 | 0.18 | 0.21 | 0.19 | 0.23 | 0.16 | 0.14 |
| seq IPPO | 6.73 | 1.55 | 1.66 | 2.08 | 1.84 | 1.47 | 1.66 | 1.62 | 1.80 | 1.16 | 1.26 | 1.31 | 1.44 |
| seq MAPPO | 6.87 | 1.46 | 1.67 | 2.16 | 1.91 | 1.53 | 1.60 | 1.65 | 1.93 | 1.20 | 1.25 | 1.36 | 1.44 |
| sp-alt500k IPPO | 4.50 | 2.58 | 2.73 | 2.15 | 2.21 | 1.81 | 2.17 | 1.92 | 1.98 | 1.23 | 1.41 | 1.41 | 1.62 |
| sp-alt500k MAPPO | 5.01 | 2.24 | 2.50 | 2.37 | 2.50 | 1.63 | 1.68 | 1.78 | 2.12 | 1.27 | 1.42 | 1.44 | 1.62 |
| sp-alt500k+init IPPO | 5.13 | 1.83 | 2.01 | 2.39 | 2.11 | 1.35 | 1.50 | 1.80 | 2.26 | 1.40 | 1.46 | 1.47 | 1.72 |
| sp-alt500k+init MAPPO | 5.02 | 1.82 | 1.91 | 2.30 | 1.98 | 1.26 | 1.43 | 1.75 | 2.11 | 1.26 | 1.42 | 1.40 | 1.54 |
| sp-altwin IPPO | 5.47 | 2.30 | 2.39 | 2.49 | 2.34 | 1.73 | 1.93 | 2.22 | 2.35 | 1.34 | 1.56 | 1.60 | 1.75 |
| sp-altwin MAPPO | 5.57 | 2.55 | 2.65 | 2.29 | 2.33 | 1.81 | 2.12 | 2.04 | 2.04 | 1.28 | 1.52 | 1.54 | 1.79 |
| sp-sim IPPO | 4.92 | 2.55 | 2.67 | 2.44 | 2.51 | 1.94 | 2.24 | 2.22 | 2.40 | 1.88 | 2.36 | 1.80 | 2.03 |
| sp-sim MAPPO | 4.91 | 2.32 | 2.54 | 2.31 | 2.28 | 1.75 | 2.06 | 2.02 | 2.29 | 1.77 | 2.18 | 1.60 | 1.89 |
| sp-simpool50 IPPO | 4.73 | 2.25 | 2.31 | 2.25 | 2.14 | 1.68 | 1.94 | 1.89 | 2.12 | 1.34 | 1.46 | 1.53 | 1.69 |
| sp-simpool50 MAPPO | 5.18 | 2.24 | 2.40 | 2.34 | 2.25 | 1.73 | 1.97 | 1.97 | 2.09 | 1.32 | 1.50 | 1.48 | 1.72 |

## adv3 spd1.0 po0: % epizodów ze złapaniem

| pred_group | random | seq IPPO | seq MAPPO | sp-alt500k IPPO | sp-alt500k MAPPO | sp-alt500k+init IPPO | sp-alt500k+init MAPPO | sp-altwin IPPO | sp-altwin MAPPO | sp-sim IPPO | sp-sim MAPPO | sp-simpool50 IPPO | sp-simpool50 MAPPO |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| random | 25.12 | 10.83 | 14.17 | 11.67 | 11.33 | 9.83 | 10.00 | 10.83 | 11.00 | 11.92 | 13.33 | 10.33 | 9.33 |
| seq IPPO | 95.67 | 56.22 | 60.94 | 67.28 | 61.50 | 54.67 | 58.11 | 55.44 | 63.06 | 46.72 | 48.17 | 50.28 | 54.94 |
| seq MAPPO | 95.83 | 55.67 | 60.89 | 67.39 | 63.28 | 54.39 | 56.56 | 56.94 | 64.78 | 47.00 | 48.50 | 51.61 | 53.72 |
| sp-alt500k IPPO | 84.67 | 72.00 | 76.00 | 66.50 | 67.50 | 59.39 | 65.94 | 60.28 | 63.00 | 46.17 | 50.67 | 50.83 | 56.44 |
| sp-alt500k MAPPO | 90.33 | 67.94 | 72.11 | 69.11 | 71.33 | 56.44 | 58.44 | 58.00 | 64.22 | 47.83 | 50.56 | 52.11 | 56.44 |
| sp-alt500k+init IPPO | 92.00 | 63.72 | 67.11 | 71.50 | 65.67 | 52.00 | 56.89 | 59.78 | 68.00 | 51.28 | 54.67 | 53.67 | 57.67 |
| sp-alt500k+init MAPPO | 88.50 | 60.61 | 64.11 | 69.06 | 60.44 | 47.39 | 51.25 | 58.11 | 63.56 | 46.44 | 49.78 | 51.17 | 53.83 |
| sp-altwin IPPO | 93.17 | 70.22 | 73.11 | 71.28 | 68.11 | 58.94 | 62.33 | 67.17 | 67.50 | 49.94 | 55.33 | 56.17 | 58.61 |
| sp-altwin MAPPO | 91.50 | 73.00 | 75.17 | 69.67 | 69.28 | 60.56 | 64.89 | 63.17 | 65.33 | 47.33 | 53.17 | 53.94 | 59.83 |
| sp-sim IPPO | 91.38 | 75.28 | 77.28 | 74.78 | 73.56 | 65.22 | 71.33 | 69.72 | 71.61 | 63.40 | 70.18 | 61.28 | 66.22 |
| sp-sim MAPPO | 88.21 | 72.28 | 76.67 | 71.17 | 70.22 | 61.06 | 67.00 | 65.50 | 68.78 | 59.54 | 65.35 | 56.72 | 62.72 |
| sp-simpool50 IPPO | 91.33 | 72.61 | 72.22 | 70.22 | 67.61 | 59.83 | 65.33 | 62.89 | 67.44 | 48.44 | 53.17 | 55.92 | 59.61 |
| sp-simpool50 MAPPO | 92.50 | 68.44 | 72.61 | 71.56 | 71.06 | 59.72 | 64.94 | 63.67 | 65.94 | 50.00 | 52.44 | 52.28 | 58.33 |

## adv3 spd1.0 po1: kolizje / epizod

| pred_group | random | sp-alt500k IPPO | sp-alt500k MAPPO |
|---|---|---|---|
| random | 0.56 | 0.11 | 0.11 |
| seq IPPO | 3.04 | 0.83 | 0.99 |
| seq MAPPO | 3.37 | 0.98 | 1.25 |
| sp-alt500k IPPO | 2.51 | 0.80 | 0.84 |
| sp-alt500k MAPPO | 2.79 | 0.98 | 1.20 |

## adv3 spd1.0 po1: % epizodów ze złapaniem

| pred_group | random | sp-alt500k IPPO | sp-alt500k MAPPO |
|---|---|---|---|
| random | 22.00 | 7.67 | 7.67 |
| seq IPPO | 67.25 | 32.33 | 36.00 |
| seq MAPPO | 75.58 | 38.17 | 44.72 |
| sp-alt500k IPPO | 61.33 | 31.08 | 31.78 |
| sp-alt500k MAPPO | 68.67 | 37.00 | 43.58 |

## adv3 spd1.0 po2: kolizje / epizod

| pred_group | random | sp-alt500k IPPO | sp-alt500k MAPPO |
|---|---|---|---|
| random | 0.56 | 0.12 | 0.08 |
| seq IPPO | 2.33 | 0.75 | 0.81 |
| seq MAPPO | 3.59 | 1.08 | 1.13 |
| sp-alt500k IPPO | 2.31 | 0.70 | 0.77 |
| sp-alt500k MAPPO | 2.94 | 1.05 | 0.97 |

## adv3 spd1.0 po2: % epizodów ze złapaniem

| pred_group | random | sp-alt500k IPPO | sp-alt500k MAPPO |
|---|---|---|---|
| random | 22.00 | 8.00 | 6.67 |
| seq IPPO | 58.33 | 30.33 | 31.44 |
| seq MAPPO | 75.83 | 41.50 | 42.39 |
| sp-alt500k IPPO | 60.67 | 28.50 | 31.06 |
| sp-alt500k MAPPO | 71.50 | 39.78 | 38.17 |

## adv3 spd1.25 po0: kolizje / epizod

| pred_group | random |
|---|---|
| random | 0.48 |
| seq IPPO | 5.62 |
| seq MAPPO | 5.71 |

## adv3 spd1.25 po0: % epizodów ze złapaniem

| pred_group | random |
|---|---|
| random | 20.50 |
| seq IPPO | 94.50 |
| seq MAPPO | 93.67 |

## adv3 spd1.5 po0: kolizje / epizod

| pred_group | random | sp-sim IPPO | sp-sim MAPPO |
|---|---|---|---|
| random | 0.45 | 0.13 | 0.13 |
| sp-sim IPPO | 3.34 | 0.81 | 1.07 |
| sp-sim MAPPO | 3.35 | 0.65 | 0.84 |

## adv3 spd1.5 po0: % epizodów ze złapaniem

| pred_group | random | sp-sim IPPO | sp-sim MAPPO |
|---|---|---|---|
| random | 21.00 | 10.17 | 9.67 |
| sp-sim IPPO | 80.17 | 40.33 | 50.28 |
| sp-sim MAPPO | 81.67 | 34.72 | 42.50 |

## adv4 spd1.0 po0: kolizje / epizod

| pred_group | random | sp-sim IPPO | sp-sim MAPPO |
|---|---|---|---|
| random | 0.65 | 0.28 | 0.28 |
| seq IPPO | 8.41 | 2.23 | 2.38 |
| seq MAPPO | 8.46 | 2.40 | 2.55 |
| sp-sim IPPO | 6.15 | 2.92 | 3.22 |
| sp-sim MAPPO | 6.29 | 2.85 | 3.03 |

## adv4 spd1.0 po0: % epizodów ze złapaniem

| pred_group | random | sp-sim IPPO | sp-sim MAPPO |
|---|---|---|---|
| random | 26.00 | 16.83 | 15.67 |
| seq IPPO | 97.67 | 69.89 | 72.78 |
| seq MAPPO | 98.00 | 72.56 | 73.61 |
| sp-sim IPPO | 96.17 | 77.67 | 81.28 |
| sp-sim MAPPO | 96.17 | 77.39 | 79.83 |

## Self-play: drapieżniki vs ofiara z tego samego runu (kolizje / epizod)

| env | pred_group | mean | std | count |
|---|---|---|---|---|
| adv2 spd1.0 po0 | sp-sim IPPO | 0.90 | 0.05 | 3.00 |
| adv2 spd1.0 po0 | sp-sim MAPPO | 0.96 | 0.01 | 3.00 |
| adv3 spd1.0 po0 | sp-alt500k IPPO | 1.23 | 0.15 | 3.00 |
| adv3 spd1.0 po0 | sp-alt500k MAPPO | 1.31 | 0.15 | 3.00 |
| adv3 spd1.0 po0 | sp-alt500k+init IPPO | 1.28 | 0.12 | 3.00 |
| adv3 spd1.0 po0 | sp-alt500k+init MAPPO | 1.24 | 0.11 | 3.00 |
| adv3 spd1.0 po0 | sp-altwin IPPO | 1.32 | 0.08 | 3.00 |
| adv3 spd1.0 po0 | sp-altwin MAPPO | 2.50 | 0.87 | 3.00 |
| adv3 spd1.0 po0 | sp-sim IPPO | 1.86 | 0.22 | 12.00 |
| adv3 spd1.0 po0 | sp-sim MAPPO | 1.76 | 0.43 | 12.00 |
| adv3 spd1.0 po0 | sp-simpool50 IPPO | 1.40 | 0.13 | 3.00 |
| adv3 spd1.0 po0 | sp-simpool50 MAPPO | 1.70 | 0.12 | 3.00 |
| adv3 spd1.0 po1 | sp-alt500k IPPO | 0.56 | 0.04 | 3.00 |
| adv3 spd1.0 po1 | sp-alt500k MAPPO | 0.88 | 0.15 | 3.00 |
| adv3 spd1.0 po2 | sp-alt500k IPPO | 0.58 | 0.20 | 3.00 |
| adv3 spd1.0 po2 | sp-alt500k MAPPO | 0.67 | 0.12 | 3.00 |
| adv3 spd1.5 po0 | sp-sim IPPO | 0.68 | 0.05 | 3.00 |
| adv3 spd1.5 po0 | sp-sim MAPPO | 0.72 | 0.02 | 3.00 |
| adv4 spd1.0 po0 | sp-sim IPPO | 3.12 | 0.20 | 3.00 |
| adv4 spd1.0 po0 | sp-sim MAPPO | 2.96 | 0.15 | 3.00 |
