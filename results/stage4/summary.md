# Etap 4: ulepszenia agentów, strategie i zmiany środowiska

Wynik runu = średnia z ostatnich 3 ewaluacji okresowych (po 100 epizodów); w tabelach średnia ± odch. std. po runach (n = liczba runów). Wartości: kolizje / epizod.

## Pamięć przy częściowej obserwacji (drapieżniki vs losowa ofiara)

| k | algo | pamięć | vs losowa ofiara | % złapań |
|---|---|---|---|---|
| 1 | IPPO | bez pamięci | 3.06 ± 0.09 (n=3) | 66.11 ± 1.50 (n=3) |
| 1 | IPPO | pamięć 4 obs. | 2.26 ± 0.34 (n=3) | 59.78 ± 5.32 (n=3) |
| 1 | MAPPO | bez pamięci | 3.37 ± 0.25 (n=3) | 75.44 ± 4.22 (n=3) |
| 1 | MAPPO | pamięć 4 obs. | 2.72 ± 0.09 (n=3) | 68.11 ± 1.95 (n=3) |
| 2 | IPPO | bez pamięci | 2.63 ± 0.42 (n=3) | 61.89 ± 2.17 (n=3) |
| 2 | IPPO | pamięć 4 obs. | 1.57 ± 0.13 (n=3) | 45.67 ± 2.03 (n=3) |
| 2 | MAPPO | bez pamięci | 3.76 ± 0.21 (n=3) | 77.89 ± 3.79 (n=3) |
| 2 | MAPPO | pamięć 4 obs. | 2.73 ± 0.16 (n=3) | 66.00 ± 4.63 (n=3) |

## Pula przeciwników vs self-play równoczesny (stali przeciwnicy)

| schemat | algo | drapieżniki vs losowa ofiara | ofiara vs losowe drapieżniki | drapieżniki vs ofiara z etapu 2 | ofiara vs drapieżniki z etapu 2 |
|---|---|---|---|---|---|
| self-play równoczesny (etap 3) | IPPO | 4.65 ± 0.21 (n=3) | 0.14 ± 0.04 (n=3) | 2.46 ± 0.07 (n=3) | 1.09 ± 0.08 (n=3) |
| self-play równoczesny (etap 3) | MAPPO | 4.91 ± 0.24 (n=3) | 0.15 ± 0.02 (n=3) | 2.38 ± 0.07 (n=3) | 1.29 ± 0.06 (n=3) |
| z pulą przeciwników (etap 4) | IPPO | 4.85 ± 0.21 (n=3) | 0.20 ± 0.04 (n=3) | 2.15 ± 0.02 (n=3) | 1.38 ± 0.11 (n=3) |
| z pulą przeciwników (etap 4) | MAPPO | 5.17 ± 0.09 (n=3) | 0.15 ± 0.01 (n=3) | 2.05 ± 0.07 (n=3) | 1.41 ± 0.09 (n=3) |

## Podatność na wykorzystanie (najlepsza odpowiedź MAPPO, 2 mln kroków)

Nowa drużyna uczy się przeciw zamrożonej polityce z self-play. Dla zamrożonej ofiary mniejszy wynik nowych drapieżników = ofiara trudniejsza do wykorzystania; dla zamrożonych drapieżników większy wynik (więcej kolizji mimo uczącej się ofiary) = drapieżniki trudniejsze do wykorzystania.

| uczy się | zamrożony cel | po 2 mln kroków | po 0.5 mln |
|---|---|---|---|
| drapieżniki | self-play równoczesny (etap 3), IPPO | 0.63 ± 0.41 (n=3) | 0.35 ± 0.08 (n=3) |
| drapieżniki | self-play równoczesny (etap 3), MAPPO | 0.54 ± 0.25 (n=3) | 0.34 ± 0.13 (n=3) |
| drapieżniki | z pulą przeciwników (etap 4), IPPO | 0.51 ± 0.28 (n=3) | 0.36 ± 0.21 (n=3) |
| drapieżniki | z pulą przeciwników (etap 4), MAPPO | 1.10 ± 0.43 (n=3) | 0.77 ± 0.11 (n=3) |
| ofiara | self-play równoczesny (etap 3), IPPO | 2.27 ± 0.02 (n=3) | 2.46 ± 0.15 (n=3) |
| ofiara | self-play równoczesny (etap 3), MAPPO | 2.10 ± 0.18 (n=3) | 2.52 ± 0.50 (n=3) |
| ofiara | z pulą przeciwników (etap 4), IPPO | 1.87 ± 0.34 (n=3) | 2.19 ± 0.13 (n=3) |
| ofiara | z pulą przeciwników (etap 4), MAPPO | 1.88 ± 0.21 (n=3) | 2.46 ± 0.21 (n=3) |

## Turniej (ewaluacja krzyżowa, konfiguracja domyślna, pełna obserwacja)

Średnia po wszystkich parach runów z grup przeciwnika (bez losowych i bez par z tego samego runu). Pełna macierz: cross_summary.md.

| pred_group | drapieżniki: więcej = lepiej |
|---|---|
| sp-sim IPPO | 2.18 |
| sp-sim MAPPO | 2.01 |
| sp-altwin IPPO | 2.00 |
| sp-altwin MAPPO | 2.00 |
| sp-alt500k IPPO | 1.93 |
| sp-simpool50 MAPPO | 1.92 |
| sp-simpool50 IPPO | 1.88 |
| sp-alt500k MAPPO | 1.88 |
| sp-alt500k+init IPPO | 1.78 |
| sp-alt500k+init MAPPO | 1.68 |
| seq MAPPO | 1.60 |
| seq IPPO | 1.57 |

| prey_group | ofiara: mniej = lepiej |
|---|---|
| sp-sim IPPO | 1.32 |
| sp-sim MAPPO | 1.47 |
| sp-simpool50 IPPO | 1.50 |
| sp-alt500k+init IPPO | 1.64 |
| sp-simpool50 MAPPO | 1.69 |
| sp-alt500k+init MAPPO | 1.86 |
| sp-altwin IPPO | 1.91 |
| sp-altwin MAPPO | 2.12 |
| seq IPPO | 2.14 |
| sp-alt500k MAPPO | 2.20 |
| seq MAPPO | 2.29 |
| sp-alt500k IPPO | 2.30 |

## Zmienione środowiska (self-play równoczesny, 5 mln kroków)

Mecz: drapieżniki z seeda s vs ofiara z seeda (s+1) % 3 tej samej grupy, 200 epizodów; przy 2 ofiarach kolizje są sumą po ofiarach. Średnia po 3 parach.

| variant | algo | opponent | collisions | caught |
|---|---|---|---|---|
| adv2 | ippo | random | 3.23 | 80.00 |
| adv2 | ippo | self-play | 0.98 | 38.17 |
| adv2 | mappo | random | 3.44 | 81.67 |
| adv2 | mappo | self-play | 0.97 | 42.83 |
| adv4 | ippo | random | 6.15 | 96.17 |
| adv4 | ippo | self-play | 2.84 | 76.17 |
| adv4 | mappo | random | 6.29 | 96.17 |
| adv4 | mappo | self-play | 3.09 | 81.00 |
| domyślne | ippo | random | 5.20 | 90.83 |
| domyślne | ippo | self-play | 1.79 | 62.00 |
| domyślne | mappo | random | 5.36 | 92.00 |
| domyślne | mappo | self-play | 1.74 | 61.00 |
| good2 | ippo | random | 4.52 | 91.83 |
| good2 | ippo | self-play | 1.95 | 64.83 |
| good2 | mappo | random | 4.15 | 79.83 |
| good2 | mappo | self-play | 3.08 | 74.50 |
| obs0 | ippo | random | 5.39 | 94.00 |
| obs0 | ippo | self-play | 2.12 | 68.17 |
| obs0 | mappo | random | 5.61 | 94.00 |
| obs0 | mappo | self-play | 2.12 | 68.67 |
| obs4 | ippo | random | 4.99 | 89.67 |
| obs4 | ippo | self-play | 1.80 | 60.00 |
| obs4 | mappo | random | 4.88 | 87.67 |
| obs4 | mappo | self-play | 1.84 | 60.50 |
| spd1.5 | ippo | random | 3.34 | 80.17 |
| spd1.5 | ippo | self-play | 0.77 | 40.67 |
| spd1.5 | mappo | random | 3.35 | 81.67 |
| spd1.5 | mappo | self-play | 0.86 | 42.33 |

## Uogólnianie na prędkość ofiary bez dotrenowania (kolizje / epizod)

| family | opponent | 0.5 | 0.75 | 1.0 | 1.25 | 1.5 |
|---|---|---|---|---|---|---|
| seq | random | 9.60 | 7.99 | 6.80 | 5.78 | 4.83 |
| seq | sp-sim IPPO | 7.01 | 2.70 | 1.21 | 0.77 | 0.57 |
| sp-sim | random | 6.41 | 5.54 | 4.89 | 4.44 | 3.74 |
| sp-sim | sp-sim IPPO | 4.95 | 2.85 | 1.50 | 1.01 | 0.69 |
| sp-sim (trening 1.5×) | random |  |  |  |  | 3.35 |
| sp-sim (trening 1.5×) | sp-sim IPPO |  |  |  |  | 0.55 |
| sp-simpool50 | random | 6.38 | 5.69 | 4.96 | 4.37 | 3.70 |
| sp-simpool50 | sp-sim IPPO | 4.73 | 2.54 | 1.34 | 0.91 | 0.63 |

## Strategie drapieżników (każda grupa vs ta sama ofiara; 3 seedy × 200 epizodów)

Przeciwnik: self-play równoczesny IPPO (etap 3, inny seed). Wartości z `_frac` w %.

| group | max_gap_deg | enclosed_frac | ahead_frac | role_gap | pred_spread | preds_per_contact |
|---|---|---|---|---|---|---|
| losowe | 271.79 | 0.01 | 18.53 | 0.61 | 1.14 | 1.00 |
| seq IPPO | 281.09 | 0.69 | 15.10 | 0.41 | 0.68 | 1.02 |
| seq MAPPO | 280.19 | 0.50 | 15.52 | 0.43 | 0.69 | 1.01 |
| sp-sim IPPO | 264.50 | 0.63 | 23.11 | 0.58 | 0.87 | 1.01 |
| sp-sim MAPPO | 267.66 | 0.85 | 21.86 | 0.51 | 0.82 | 1.02 |
| sp-alt500k IPPO | 267.36 | 0.94 | 20.78 | 0.52 | 0.82 | 1.01 |
| sp-alt500k MAPPO | 267.69 | 0.77 | 19.99 | 0.49 | 0.79 | 1.01 |
| sp-altwin IPPO | 269.14 | 1.10 | 19.43 | 0.46 | 0.75 | 1.01 |
| sp-altwin MAPPO | 272.29 | 0.89 | 19.03 | 0.46 | 0.74 | 1.01 |
| sp-simpool50 IPPO | 267.49 | 0.72 | 22.62 | 0.56 | 0.86 | 1.01 |
| sp-simpool50 MAPPO | 267.83 | 0.50 | 20.53 | 0.50 | 0.82 | 1.02 |

## Strategie ofiary (każda grupa vs te same drapieżniki; 3 seedy × 200 epizodów)

Przeciwnik: self-play równoczesny IPPO (etap 3, inny seed). Wartości z `_frac` w %.

| group | collisions | prey_mean_speed | prey_edge_frac | prey_out_frac | prey_obstacle_frac | prey_center_dist |
|---|---|---|---|---|---|---|
| losowe | 4.79 | 0.58 | 48.97 | 25.81 | 4.87 | 0.90 |
| seq IPPO | 2.57 | 0.91 | 32.09 | 8.59 | 8.43 | 0.75 |
| seq MAPPO | 2.73 | 0.92 | 34.50 | 10.16 | 8.43 | 0.77 |
| sp-sim IPPO | 1.59 | 0.88 | 38.59 | 11.70 | 10.59 | 0.81 |
| sp-sim MAPPO | 1.73 | 0.87 | 32.77 | 8.80 | 10.28 | 0.77 |
| sp-alt500k IPPO | 2.18 | 0.80 | 43.41 | 14.28 | 8.01 | 0.84 |
| sp-alt500k MAPPO | 2.47 | 0.82 | 39.64 | 12.16 | 8.32 | 0.82 |
| sp-altwin IPPO | 2.13 | 0.80 | 41.21 | 14.43 | 8.35 | 0.83 |
| sp-altwin MAPPO | 2.26 | 0.83 | 38.25 | 11.73 | 8.93 | 0.81 |
| sp-simpool50 IPPO | 1.79 | 0.86 | 38.17 | 12.40 | 10.16 | 0.80 |
| sp-simpool50 MAPPO | 2.04 | 0.86 | 31.13 | 7.57 | 11.06 | 0.75 |

## Strategie drapieżników w zmienionych środowiskach

| variant | algo | max_gap_deg | enclosed_frac | ahead_frac | role_gap | pred_spread | preds_per_contact |
|---|---|---|---|---|---|---|---|
| adv2 | ippo | 291.35 | 0.00 | 19.32 | 0.33 | 0.80 | 1.01 |
| adv2 | mappo | 294.66 | 0.00 | 17.59 | 0.33 | 0.79 | 1.02 |
| adv4 | ippo | 249.45 | 2.64 | 26.60 | 0.63 | 0.81 | 1.03 |
| adv4 | mappo | 254.22 | 1.77 | 30.08 | 0.66 | 0.83 | 1.03 |
| domyślne | ippo | 266.62 | 0.99 | 24.03 | 0.50 | 0.80 | 1.01 |
| domyślne | mappo | 266.22 | 0.97 | 23.84 | 0.47 | 0.78 | 1.01 |
| good2 | ippo | 269.03 | 0.67 | 25.75 | 0.32 | 0.84 | 1.03 |
| good2 | mappo | 278.51 | 0.49 | 30.67 | 0.31 | 0.82 | 1.03 |
| obs0 | ippo | 267.61 | 2.09 | 22.08 | 0.41 | 0.70 | 1.03 |
| obs0 | mappo | 267.41 | 1.84 | 23.61 | 0.41 | 0.71 | 1.02 |
| obs4 | ippo | 265.35 | 0.56 | 24.89 | 0.53 | 0.82 | 1.02 |
| obs4 | mappo | 268.56 | 0.46 | 26.01 | 0.58 | 0.86 | 1.01 |
| spd1.5 | ippo | 265.14 | 0.83 | 28.11 | 0.40 | 0.82 | 1.00 |
| spd1.5 | mappo | 271.21 | 0.49 | 27.47 | 0.41 | 0.81 | 1.01 |
