# Etap 4 – plan badań i eksperymentów

Termin: czwartek 17.12.2026 rano. Wyniki i wykresy gotowe w środę wieczorem.

Cele etapu (z wymagań punktu kontrolnego) i jak je realizujemy:

| cel | co robimy | grupa treningów |
|---|---|---|
| ulepszyć agentów | pamięć agenta przy ograniczonym widzeniu; pula wcześniejszych przeciwników w self-play | `mem`, `pool` |
| porównać polityki względem strategii | miary zachowania (okrążanie, przechwytywanie, podział ról, ucieczka przy krawędzi i przeszkodach), mapy pozycji drapieżników względem ofiary, podatność na wykorzystanie | analiza + `br` |
| zbadać zmiany środowiska | self-play w 6 zmienionych środowiskach; test polityk przy innej prędkości ofiary bez dotrenowania | `env` + analiza |

Punkt wyjścia z etapu 3: najlepszy schemat to self-play równoczesny (wygrywa turniej po obu stronach),
IPPO ≈ MAPPO przy pełnej obserwacji, MAPPO > IPPO przy ograniczonym widzeniu, schematy naprzemienne
cyklują, przy ograniczonym widzeniu drapieżniki spadają z 6.7 do 3–4 kolizji na epizod.

## Pytania badawcze i hipotezy

**P1. Czy pamięć pomaga przy ograniczonym widzeniu?**
Agent widzi tylko k = 1 lub 2 najbliższych agentów. Dajemy mu na wejście 4 ostatnie obserwacje
(`--frame-stack 4`) – nic poza tym, co sam wcześniej widział, więc zadanie się nie zmienia.
Hipoteza: drapieżnik pamięta, gdzie ofiara była, gdy zniknie z pola widzenia, więc łapie częściej;
zysk większy przy k = 1. Porównanie: te same ustawienia bez pamięci (etap 3, grupa `po`).

**P2. Czy gra przeciw wcześniejszym wersjom przeciwnika daje odporniejsze polityki?**
Self-play równoczesny, ale w połowie środowisk jedna drużyna gra losową wcześniejszą wersją z puli
(kopie co 500 tys. kroków, `--opponent-pool 0.5`); dane z tych środowisk uczą tylko drużynę, która
gra aktualną wersją. Hipoteza: polityka nie dopasowuje się tylko do bieżącego przeciwnika, więc
trudniej ją wykorzystać i lepiej wypada w turnieju. Koszt: mniej danych przeciw aktualnemu
przeciwnikowi.

**P3. Czym różnią się strategie polityk z różnych schematów treningu?**
Każda grupa gra przeciw temu samemu przeciwnikowi (self-play równoczesny IPPO z innego seeda albo
losowy), więc różnice w zachowaniu wynikają z polityki. Miary (z pozycji agentów w każdym kroku):

| miara | co mówi |
|---|---|
| największa luka kątowa wokół ofiary | 360° = wszyscy drapieżnicy z jednej strony, 120° = równo dookoła |
| % kroków z ofiarą w trójkącie 3 bliskich drapieżników | okrążenie (bliski = odległość < 0.5) |
| % bliskich drapieżników przed ofiarą | przechwytywanie zamiast pościgu z tyłu (kierunek = prędkość ofiary) |
| różnica śr. dystansu najdalszego i najbliższego drapieżnika | podział ról: jeden goni, inni czekają |
| śr. dystans między drapieżnikami | czy drużyna się rozprasza |
| drapieżników w kontakcie na krok z kontaktem | czy łapią razem |
| ofiara: prędkość, % kroków przy krawędzi / poza planszą / przy przeszkodzie | sposób ucieczki |

Do tego mapa ciepła pozycji drapieżników w układzie ofiary (ofiara biegnie w prawo).
Hipoteza: drapieżniki gonią raczej z tyłu niż okrążają; self-play daje inne zachowanie niż trening
przeciw losowej ofierze. Nie zakładamy z góry, że okrążanie występuje – mierzymy.

**P4. Podatność na wykorzystanie.**
Nowa drużyna MAPPO uczy się 2 mln kroków przeciw zamrożonej polityce (najlepsza odpowiedź).
Im lepiej jej idzie, tym łatwiej daną politykę wykorzystać. Cele: self-play równoczesny (etap 3)
i z pulą (P2), obie drużyny, 3 seedy × IPPO/MAPPO. Hipoteza: polityki z puli są trudniejsze
do wykorzystania.

**P5. Jak zmiana środowiska wpływa na wyniki i na przewagę MAPPO?**
Self-play równoczesny, 5 mln kroków, IPPO i MAPPO × 3 seedy, w wariantach:

| wariant | zmiana | oczekiwanie |
|---|---|---|
| 2 drapieżniki | mniej łapiących | mniej złapań; współpraca trudniejsza |
| 4 drapieżniki | więcej łapiących | więcej złapań, częstsze okrążenie |
| ofiara 1.5× | szybsza ofiara | pojedynczy drapieżnik nie dogoni – współpraca potrzebna, szansa na przewagę MAPPO |
| 2 ofiary | dwa cele | drapieżniki muszą wybrać cel / podzielić się |
| bez przeszkód | brak osłon | ofiara nie może się chować |
| 4 przeszkody | więcej osłon | ofiara częściej przy przeszkodach |

Odniesienie: self-play równoczesny z etapu 3 po 5 mln kroków (checkpoint `ckpt_5000k.pt`).
Wynik: mecz drapieżników i ofiary z różnych seedów tej samej grupy (bez par z tego samego runu)
i mecz z losowym przeciwnikiem. Miary strategii jak w P3.

**P6. Uogólnianie bez dotrenowania.**
Drapieżniki trenowane przy ofierze 1.0× (etap 2, self-play, pula) testujemy przy prędkości ofiary
0.5–1.5×, przeciw losowej i wyuczonej ofierze; przy 1.5× porównujemy z drapieżnikami trenowanymi
przy 1.5×. (Liczby agentów i przeszkód nie da się tak testować – zmieniają wymiar obserwacji.)

## Eksperymenty i budżet

`run_stage4.py` – 78 treningów, 324 mln kroków, ok. 15 h na 10 procesach (ok. 600 kroków/s na proces).

| grupa | treningi | kroki | razem |
|---|---|---|---|
| `pool` | 2 algorytmy × 3 seedy | 10 mln | 60 mln |
| `env` | 6 wariantów × 2 × 3 | 5 mln | 180 mln |
| `mem` | k = 1, 2 × 2 × 3 | 3 mln | 36 mln |
| `br` | 12 celów × 2 drużyny | 2 mln | 48 mln |

Po treningach automatycznie: ewaluacja krzyżowa (`evaluate.py --cross`, 200 epizodów na parę),
analiza strategii i uogólniania (`analyze_stage4.py`, 200 epizodów na mecz), wykresy i tabele
(`plot_stage4.py` -> `results/stage4/`).

Metodologia jak w etapach 2–3: seedy ewaluacji 10000+ (te same pozycje startowe dla wszystkich
polityk), polityka stochastyczna, 3 seedy treningu, wynik = średnia ± odch. std. po seedach.

## Wykresy (results/stage4/)

| plik | pytanie |
|---|---|
| `memory_po.png` | P1 |
| `pool_vs_fixed.png`, `tournament.png` | P2 |
| `exploitability.png` | P4 |
| `strategy_predators.png`, `strategy_prey.png`, `strategy_heatmaps.png` | P3 |
| `env_curves.png`, `env_variants.png`, `strategy_env.png` | P5 |
| `zeroshot_speed.png` | P6 |
| `summary.md` | wszystkie tabele |

## Demo

`./demo_tour.sh 17 … 22` – nowe warianty etapu 4 (pamięć, pula, 2 vs 4 drapieżniki, ofiara 1.5×
bez dotrenowania vs po dotrenowaniu, 2 ofiary, przeszkody). Demo pokazuje teraz zmiany środowiska
w nagłówku planszy i pozwala zestawić plansze z różnymi środowiskami. Konkretne modele do pokazu
wybierzemy po wynikach (warianty biorą na razie seed 0).

## Harmonogram

| kiedy | co |
|---|---|
| wt. 15.12 rano | kod, test potoku (`--quick`), start treningów |
| wt./śr. noc | treningi (ok. 15 h), potem ewaluacja, analiza i wykresy (ok. 1 h) |
| śr. 16.12 | przegląd wyników, wnioski, wybór modeli do demo, prezentacja |
| czw. 17.12 rano | punkt kontrolny |

## Ryzyka

- Wyniki mogą nie potwierdzić hipotez (np. pula bez poprawy) – raportujemy je tak samo jak pozytywne.
- Gdy treningi nie zdążą: `run_stage4.py --hours N` zatrzymuje z checkpointami; analiza działa
  na tym, co jest (`--analyze-only`), a w tabelach widać liczbę runów (n).
- Wariant ofiary 1.5× może dać prawie zero złapań – to też wynik (granica tego, co da się złapać).
