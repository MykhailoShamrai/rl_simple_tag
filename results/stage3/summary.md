# Etap 3: self-play i częściowa obserwowalność

Wynik runu = średnia z ostatnich 3 ewaluacji okresowych (po 100 epizodów); w tabeli średnia ± odch. std. po seedach. Wartości: kolizje / epizod (dla drapieżników im więcej, tym lepiej, dla ofiary – im mniej).

Odniesienia: losowe vs losowe 0.46, drapieżniki etapu 2 vs losowa ofiara 6.67, ofiara etapu 2 vs drapieżniki, z którymi się uczyła 1.25.

## Drapieżniki przy częściowej obserwacji

| grupa | obserwacja | algo | seedy | vs losowa ofiara | % złapań |
|---|---|---|---|---|---|
| drapieżniki vs losowa ofiara | k = 1 sąsiad | IPPO | 3 | 3.06 ± 0.09 | 66.11 ± 1.50 |
| drapieżniki vs losowa ofiara | k = 1 sąsiad | MAPPO | 3 | 3.37 ± 0.25 | 75.44 ± 4.22 |
| drapieżniki vs losowa ofiara | k = 2 sąsiadów | IPPO | 3 | 2.63 ± 0.42 | 61.89 ± 2.17 |
| drapieżniki vs losowa ofiara | k = 2 sąsiadów | MAPPO | 3 | 3.76 ± 0.21 | 77.89 ± 3.79 |
| drapieżniki vs losowa ofiara | pełna obserwacja | IPPO | 3 | 6.64 ± 0.18 | 94.56 ± 1.17 |
| drapieżniki vs losowa ofiara | pełna obserwacja | MAPPO | 3 | 6.71 ± 0.13 | 95.00 ± 0.88 |

## Self-play

| grupa | obserwacja | algo | seedy | mecz w runie | % złapań w runie | drapieżniki vs losowa ofiara | ofiara vs losowe drapieżniki | drapieżniki vs ofiara z etapu 2 | ofiara vs drapieżniki z etapu 2 |
|---|---|---|---|---|---|---|---|---|---|
| self-play naprzemienny 500k | k = 1 sąsiad | IPPO | 3 | 0.48 ± 0.02 | 23.78 ± 1.02 | 2.31 ± 0.16 | 0.12 ± 0.02 |  |  |
| self-play naprzemienny 500k | k = 1 sąsiad | MAPPO | 3 | 0.72 ± 0.20 | 32.11 ± 7.50 | 2.65 ± 0.41 | 0.14 ± 0.04 |  |  |
| self-play naprzemienny 500k | k = 2 sąsiadów | IPPO | 3 | 0.57 ± 0.12 | 23.78 ± 3.20 | 2.09 ± 0.18 | 0.12 ± 0.02 |  |  |
| self-play naprzemienny 500k | k = 2 sąsiadów | MAPPO | 3 | 0.70 ± 0.06 | 32.56 ± 1.68 | 2.77 ± 0.46 | 0.14 ± 0.01 |  |  |
| self-play naprzemienny 500k | pełna obserwacja | IPPO | 3 | 1.17 ± 0.16 | 46.89 ± 5.18 | 4.45 ± 0.26 | 0.22 ± 0.01 | 2.47 ± 0.87 | 2.03 ± 0.15 |
| self-play naprzemienny 500k | pełna obserwacja | MAPPO | 3 | 1.28 ± 0.15 | 49.33 ± 3.38 | 5.09 ± 0.57 | 0.19 ± 0.02 | 2.23 ± 0.86 | 1.90 ± 0.46 |
| self-play naprzemienny 500k, start z etapu 2 | pełna obserwacja | IPPO | 3 | 1.22 ± 0.15 | 48.11 ± 4.23 | 5.01 ± 0.20 | 0.16 ± 0.04 | 1.78 ± 0.08 | 1.37 ± 0.21 |
| self-play naprzemienny 500k, start z etapu 2 | pełna obserwacja | MAPPO | 3 | 1.14 ± 0.11 | 45.22 ± 0.96 | 4.89 ± 0.13 | 0.17 ± 0.02 | 1.62 ± 0.19 | 1.38 ± 0.12 |
| self-play naprzemienny wg wygranych | pełna obserwacja | IPPO | 3 | 1.24 ± 0.08 | 49.67 ± 2.60 | 5.45 ± 0.04 | 0.16 ± 0.04 | 2.19 ± 0.53 | 1.56 ± 0.41 |
| self-play naprzemienny wg wygranych | pełna obserwacja | MAPPO | 3 | 1.84 ± 0.35 | 60.44 ± 5.97 | 5.44 ± 0.05 | 0.22 ± 0.06 | 2.46 ± 0.56 | 1.93 ± 0.37 |
| self-play równoczesny | pełna obserwacja | IPPO | 3 | 1.43 ± 0.10 | 54.22 ± 0.51 | 4.65 ± 0.21 | 0.14 ± 0.04 | 2.46 ± 0.07 | 1.09 ± 0.08 |
| self-play równoczesny | pełna obserwacja | MAPPO | 3 | 1.42 ± 0.16 | 54.78 ± 5.54 | 4.91 ± 0.24 | 0.15 ± 0.02 | 2.38 ± 0.07 | 1.29 ± 0.06 |

## Ewaluacja krzyżowa (pełna obserwacja)

Siła vs wszystkie wytrenowane grupy przeciwnika (bez losowych): średnie kolizje / epizod.

| pred_group | drapieżniki: więcej = lepiej |
|---|---|
| sp-sim IPPO | 2.24 |
| sp-altwin IPPO | 2.06 |
| sp-altwin MAPPO | 2.06 |
| sp-sim MAPPO | 2.02 |
| sp-alt500k IPPO | 2.00 |
| sp-alt500k MAPPO | 1.95 |
| sp-alt500k+init IPPO | 1.81 |
| sp-alt500k+init MAPPO | 1.74 |
| seq MAPPO | 1.61 |
| seq IPPO | 1.58 |

| prey_group | ofiara: mniej = lepiej |
|---|---|
| sp-sim IPPO | 1.33 |
| sp-sim MAPPO | 1.47 |
| sp-alt500k+init IPPO | 1.63 |
| sp-alt500k+init MAPPO | 1.83 |
| sp-altwin IPPO | 1.88 |
| seq IPPO | 2.10 |
| sp-altwin MAPPO | 2.11 |
| sp-alt500k MAPPO | 2.19 |
| seq MAPPO | 2.27 |
| sp-alt500k IPPO | 2.28 |
