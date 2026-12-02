# Ewaluacja krzyżowa

Wiersze: drapieżniki, kolumny: ofiara (grupa = sposób treningu + algorytm; seq = etap 2, sp-sim = self-play równoczesny, sp-alt<N>k = naprzemienny co N tys. kroków, sp-altwin = naprzemienny wg odsetka wygranych, +init = start z modeli etapu 2). Wartość: kolizje / epizod, średnia po wszystkich parach runów z danych grup (bez par z tego samego runu self-play).

## adv2 spd1.0 po0: kolizje / epizod

| pred_group | random |
|---|---|
| random | 0.34 |
| seq IPPO | 5.05 |
| seq MAPPO | 4.96 |

## adv2 spd1.0 po0: % epizodów ze złapaniem

| pred_group | random |
|---|---|
| random | 13.67 |
| seq IPPO | 91.89 |
| seq MAPPO | 92.11 |

## adv3 spd0.75 po0: kolizje / epizod

| pred_group | random |
|---|---|
| random | 0.47 |
| seq IPPO | 8.29 |
| seq MAPPO | 8.06 |

## adv3 spd0.75 po0: % epizodów ze złapaniem

| pred_group | random |
|---|---|
| random | 18.33 |
| seq IPPO | 97.67 |
| seq MAPPO | 97.89 |

## adv3 spd1.0 po0: kolizje / epizod

| pred_group | random | seq IPPO | seq MAPPO | sp-alt500k IPPO | sp-alt500k MAPPO | sp-alt500k+init IPPO | sp-alt500k+init MAPPO | sp-altwin IPPO | sp-altwin MAPPO | sp-sim IPPO | sp-sim MAPPO |
|---|---|---|---|---|---|---|---|---|---|---|---|
| random | 0.51 | 0.17 | 0.23 | 0.17 | 0.18 | 0.11 | 0.14 | 0.15 | 0.18 | 0.10 | 0.12 |
| seq IPPO | 6.69 | 1.48 | 1.60 | 2.05 | 1.81 | 1.50 | 1.63 | 1.61 | 1.77 | 1.15 | 1.22 |
| seq MAPPO | 6.83 | 1.41 | 1.61 | 2.10 | 1.90 | 1.52 | 1.59 | 1.62 | 1.87 | 1.22 | 1.23 |
| sp-alt500k IPPO | 4.47 | 2.55 | 2.72 | 2.12 | 2.19 | 1.82 | 2.12 | 1.91 | 1.98 | 1.21 | 1.39 |
| sp-alt500k MAPPO | 4.99 | 2.23 | 2.50 | 2.34 | 2.49 | 1.61 | 1.74 | 1.77 | 2.09 | 1.28 | 1.44 |
| sp-alt500k+init IPPO | 5.06 | 1.81 | 2.03 | 2.38 | 2.10 | 1.34 | 1.53 | 1.79 | 2.25 | 1.42 | 1.48 |
| sp-alt500k+init MAPPO | 4.93 | 1.80 | 1.95 | 2.32 | 2.01 | 1.30 | 1.48 | 1.71 | 2.14 | 1.30 | 1.42 |
| sp-altwin IPPO | 5.47 | 2.32 | 2.41 | 2.48 | 2.30 | 1.74 | 1.88 | 2.21 | 2.33 | 1.38 | 1.59 |
| sp-altwin MAPPO | 5.57 | 2.51 | 2.68 | 2.26 | 2.30 | 1.82 | 2.07 | 2.00 | 2.06 | 1.31 | 1.54 |
| sp-sim IPPO | 4.74 | 2.57 | 2.70 | 2.45 | 2.51 | 1.96 | 2.25 | 2.19 | 2.36 | 1.58 | 1.82 |
| sp-sim MAPPO | 4.94 | 2.31 | 2.51 | 2.26 | 2.26 | 1.72 | 2.03 | 1.98 | 2.22 | 1.43 | 1.53 |

## adv3 spd1.0 po0: % epizodów ze złapaniem

| pred_group | random | seq IPPO | seq MAPPO | sp-alt500k IPPO | sp-alt500k MAPPO | sp-alt500k+init IPPO | sp-alt500k+init MAPPO | sp-altwin IPPO | sp-altwin MAPPO | sp-sim IPPO | sp-sim MAPPO |
|---|---|---|---|---|---|---|---|---|---|---|---|
| random | 19.00 | 9.44 | 12.33 | 9.22 | 9.44 | 7.56 | 7.89 | 8.44 | 10.11 | 6.89 | 7.44 |
| seq IPPO | 96.11 | 54.63 | 58.96 | 66.07 | 60.67 | 54.74 | 57.15 | 55.59 | 62.15 | 45.70 | 47.15 |
| seq MAPPO | 96.67 | 54.07 | 58.81 | 66.63 | 63.63 | 54.78 | 56.81 | 57.37 | 63.37 | 47.15 | 47.93 |
| sp-alt500k IPPO | 85.44 | 70.96 | 75.11 | 66.50 | 66.52 | 58.93 | 65.00 | 60.11 | 62.70 | 45.22 | 49.93 |
| sp-alt500k MAPPO | 91.11 | 67.96 | 71.93 | 69.00 | 70.28 | 56.30 | 59.33 | 57.74 | 64.15 | 47.41 | 50.81 |
| sp-alt500k+init IPPO | 92.56 | 62.78 | 66.81 | 71.48 | 65.41 | 52.39 | 56.59 | 60.15 | 67.74 | 51.41 | 54.30 |
| sp-alt500k+init MAPPO | 89.00 | 60.15 | 64.44 | 69.70 | 61.74 | 48.85 | 52.78 | 57.22 | 64.74 | 47.41 | 49.89 |
| sp-altwin IPPO | 93.89 | 70.33 | 72.63 | 71.26 | 67.89 | 58.78 | 61.52 | 67.06 | 67.63 | 50.00 | 55.81 |
| sp-altwin MAPPO | 92.33 | 72.11 | 74.70 | 68.89 | 68.96 | 60.44 | 64.48 | 63.04 | 66.11 | 47.96 | 53.63 |
| sp-sim IPPO | 91.33 | 76.52 | 78.11 | 74.96 | 74.07 | 65.59 | 71.37 | 69.30 | 71.85 | 57.89 | 61.41 |
| sp-sim MAPPO | 92.00 | 71.89 | 75.96 | 70.78 | 69.81 | 60.33 | 66.48 | 64.67 | 68.67 | 53.04 | 54.83 |

## adv3 spd1.0 po1: kolizje / epizod

| pred_group | random | sp-alt500k IPPO | sp-alt500k MAPPO |
|---|---|---|---|
| random | 0.51 | 0.09 | 0.08 |
| seq IPPO | 3.47 | 0.77 | 0.97 |
| seq MAPPO | 3.56 | 0.92 | 1.19 |
| sp-alt500k IPPO | 2.41 | 0.72 | 0.80 |
| sp-alt500k MAPPO | 2.72 | 0.96 | 1.20 |

## adv3 spd1.0 po1: % epizodów ze złapaniem

| pred_group | random | sp-alt500k IPPO | sp-alt500k MAPPO |
|---|---|---|---|
| random | 19.00 | 5.78 | 5.78 |
| seq IPPO | 71.33 | 30.11 | 34.52 |
| seq MAPPO | 77.44 | 35.52 | 43.07 |
| sp-alt500k IPPO | 60.89 | 27.78 | 29.89 |
| sp-alt500k MAPPO | 68.11 | 35.89 | 43.33 |

## adv3 spd1.0 po2: kolizje / epizod

| pred_group | random | sp-alt500k IPPO | sp-alt500k MAPPO |
|---|---|---|---|
| random | 0.51 | 0.09 | 0.06 |
| seq IPPO | 2.85 | 0.72 | 0.78 |
| seq MAPPO | 4.04 | 1.05 | 1.08 |
| sp-alt500k IPPO | 2.29 | 0.65 | 0.74 |
| sp-alt500k MAPPO | 2.86 | 1.00 | 0.93 |

## adv3 spd1.0 po2: % epizodów ze złapaniem

| pred_group | random | sp-alt500k IPPO | sp-alt500k MAPPO |
|---|---|---|---|
| random | 19.00 | 6.22 | 4.89 |
| seq IPPO | 65.44 | 28.81 | 30.74 |
| seq MAPPO | 80.33 | 40.30 | 40.48 |
| sp-alt500k IPPO | 59.89 | 26.83 | 29.33 |
| sp-alt500k MAPPO | 71.22 | 37.93 | 35.78 |

## adv3 spd1.25 po0: kolizje / epizod

| pred_group | random |
|---|---|
| random | 0.45 |
| seq IPPO | 5.62 |
| seq MAPPO | 5.65 |

## adv3 spd1.25 po0: % epizodów ze złapaniem

| pred_group | random |
|---|---|
| random | 18.33 |
| seq IPPO | 94.78 |
| seq MAPPO | 93.67 |

## adv4 spd1.0 po0: kolizje / epizod

| pred_group | random |
|---|---|
| random | 0.66 |
| seq IPPO | 8.45 |
| seq MAPPO | 8.40 |

## adv4 spd1.0 po0: % epizodów ze złapaniem

| pred_group | random |
|---|---|
| random | 26.33 |
| seq IPPO | 98.22 |
| seq MAPPO | 98.33 |

## Self-play: drapieżniki vs ofiara z tego samego runu (kolizje / epizod)

|  | mean | std | count |
|---|---|---|---|
| ('adv3 spd1.0 po0', 'sp-alt500k IPPO') | 1.21 | 0.09 | 3.00 |
| ('adv3 spd1.0 po0', 'sp-alt500k MAPPO') | 1.30 | 0.13 | 3.00 |
| ('adv3 spd1.0 po0', 'sp-alt500k+init IPPO') | 1.21 | 0.12 | 3.00 |
| ('adv3 spd1.0 po0', 'sp-alt500k+init MAPPO') | 1.29 | 0.04 | 3.00 |
| ('adv3 spd1.0 po0', 'sp-altwin IPPO') | 1.33 | 0.07 | 3.00 |
| ('adv3 spd1.0 po0', 'sp-altwin MAPPO') | 2.46 | 0.77 | 3.00 |
| ('adv3 spd1.0 po0', 'sp-sim IPPO') | 1.57 | 0.08 | 3.00 |
| ('adv3 spd1.0 po0', 'sp-sim MAPPO') | 1.42 | 0.07 | 3.00 |
| ('adv3 spd1.0 po1', 'sp-alt500k IPPO') | 0.55 | 0.02 | 3.00 |
| ('adv3 spd1.0 po1', 'sp-alt500k MAPPO') | 0.82 | 0.18 | 3.00 |
| ('adv3 spd1.0 po2', 'sp-alt500k IPPO') | 0.54 | 0.17 | 3.00 |
| ('adv3 spd1.0 po2', 'sp-alt500k MAPPO') | 0.65 | 0.06 | 3.00 |
