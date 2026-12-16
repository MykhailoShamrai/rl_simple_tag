# Punkt kontrolny 4 – ściąga do dyskusji (zespół 18)

Stan na 16.12.2026. Liczby pochodzą z `results/stage4/summary.md` i `results/stage4/*.csv`, wykresy z
`results/stage4/*.png`, plan i hipotezy sprzed eksperymentów są w `docs/plan_etap4.md`.
Wszystkie wartości to **kolizje drapieżnik–ofiara na epizod** (25 kroków, średnia z 3 seedów, 200 epizodów
na parę), o ile nie napisano inaczej. Mecz self-play = drapieżniki z seeda s vs ofiara z seeda (s+1) % 3,
czyli zawsze drużyny z różnych treningów.

## Co zrobiliśmy od 3.12

| Eksperyment | Po co | Wynik w skrócie |
|---|---|---|
| Miary strategii i mapy ciepła (wszyscy vs ten sam przeciwnik) | porównanie wariantów względem strategii | wszystkie wyuczone drapieżniki gonią ofiarę z tyłu, okrążenie prawie nie występuje |
| Self-play w 6 zmienionych środowiskach (2/4 drapieżniki, ofiara 1.5×, 2 ofiary, 0/4 przeszkody), IPPO i MAPPO | konfiguracje środowiska, IPPO vs MAPPO | liczba drapieżników i prędkość ofiary zmieniają wynik najbardziej; IPPO ≈ MAPPO prawie wszędzie |
| Prędkość ofiary 0.5–1.5× bez dotrenowania | uogólnianie | wynik spada płynnie; trening przy 1.5× nie jest lepszy od modelu z 1.0× |
| Pamięć: 4 ostatnie obserwacje przy ograniczonym widzeniu | ulepszenie agentów | pogarsza wyniki (wynik negatywny) |
| Self-play z pulą wcześniejszych przeciwników | ulepszenie agentów | brak poprawy względem zwykłego self-play równoczesnego |
| Najlepsza odpowiedź (nowa drużyna uczona 2 mln kroków przeciw zamrożonej) | czy polityki da się łatwo wykorzystać | żadnej z polityk self-play nie udało się wykorzystać |

## Pytanie 1: porównanie wariantów względem strategii

**Jak mierzymy.** Każda grupa drapieżników gra przeciw tej samej ofierze (self-play równoczesny IPPO
z etapu 3, inny seed), każda grupa ofiar przeciw tym samym drapieżnikom.

| Miara | Definicja |
|---|---|
| mapa ciepła | pozycje drapieżników w układzie ofiary (ofiara w środku, oś x = kierunek jej ruchu) |
| okrążenie | ofiara wewnątrz trójkąta 3 drapieżników bliżej niż 0.5 (% kroków) |
| drapieżnik przed ofiarą | wśród drapieżników bliżej niż 0.5 od poruszającej się ofiary: % będących przed nią |
| różnica ról | średni dystans od ofiary najdalszego minus najbliższego drapieżnika |
| rozproszenie | średni dystans między parami drapieżników |
| drapieżniki na kontakt | ilu drapieżników dotyka ofiary w kroku z kontaktem |

**Co ustaliliśmy (drapieżniki):**

| Grupa | kolizje vs wspólna ofiara | okrążenie [%] | 3 blisko [%] | przed ofiarą [%] | różnica ról | rozproszenie |
|---|---|---|---|---|---|---|
| losowe | – | 0.01 | 0.3 | 18.5 | 0.61 | 1.14 |
| sekwencyjne (etap 2) IPPO / MAPPO | 1.57 / 1.60 * | 0.69 / 0.50 | 13.9 / 12.7 | 15.1 / 15.5 | 0.41 / 0.43 | 0.68 / 0.69 |
| self-play równoczesny IPPO / MAPPO | 2.18 / 2.01 * | 0.63 / 0.85 | 5.4 / 7.6 | 23.1 / 21.9 | 0.58 / 0.51 | 0.87 / 0.82 |
| self-play z pulą IPPO / MAPPO | 1.88 / 1.92 * | 0.72 / 0.50 | 5.2 / 7.8 | 22.6 / 20.5 | 0.56 / 0.50 | 0.86 / 0.82 |

\* średnia z turnieju (wszystkie wyuczone ofiary), `tournament.png`.

- Wszystkie wyuczone drapieżniki **gonią ofiarę z tyłu**: na mapie ciepła są skupieni za ofiarą, w odległości
  do ok. 0.5 (`strategy_heatmaps.png`).
- **Okrążenia prawie nie ma**: ofiara jest w trójkącie drapieżników w mniej niż 1% kroków, także wtedy, gdy
  wszystkie trzy są blisko (5–14% kroków) – są wtedy po jednej stronie ofiary.
- **Złapanie robi jeden drapieżnik** (1.01–1.02 drapieżnika na kontakt we wszystkich grupach).
- Drapieżniki z etapu 2 trzymają się razem i jadą prosto za ofiarą (najmniejsze rozproszenie i różnica ról,
  15% przed ofiarą – mniej niż losowe). Drapieżniki z self-play są bardziej rozproszone, ich dystanse do
  ofiary bardziej się różnią i częściej są przed ofiarą (22–23%). Interpretujemy to jako początek podziału
  ról (jeden goni, inni zachodzą drogę), ale tego nie zmierzyliśmy bezpośrednio.
- **IPPO i MAPPO mają ten sam typ strategii** – różnice między nimi są mniejsze niż między schematami
  treningu.

**Ofiara** (`strategy_prey.png`): wyuczona ofiara jest szybsza od losowej (0.80–0.92 vs 0.58), rzadziej
wychodzi poza planszę (8–14% kroków vs 26%) i częściej jest przy przeszkodzie (8–11% vs 5%). Najlepsza jest
ofiara z self-play równoczesnego (1.59 kolizji vs wspólne drapieżniki, etap 2: 2.57–2.73). Nie widzimy
jednej miary, która tłumaczy różnice między wyuczonymi ofiarami.

**Odporność (`exploitability.png`).** Nowa drużyna uczona 2 mln kroków przeciw zamrożonej:

| Cel | nowe drapieżniki vs zamrożona ofiara | nowa ofiara vs zamrożone drapieżniki |
|---|---|---|
| self-play równoczesny IPPO / MAPPO | 0.63 / 0.54 | 2.27 / 2.10 |
| self-play z pulą IPPO / MAPPO | 0.51 / 1.10 | 1.87 / 1.88 |

W meczu self-play (drużyny z różnych seedów) jest ok. 1.8 kolizji. Nowe drapieżniki łapią rzadziej, a nowa
ofiara jest łapana częściej, czyli w 2 mln kroków żadnej drużyny nie udało się wykorzystać.

**Hipotezy:**
- Nagroda +10 za każdy kontakt i krótki epizod (25 kroków) nagradzają najszybsze dojście do ofiary, a nie
  okrążenie – na zbudowanie okrążenia nie ma czasu.
- Złapania zdarzają się głównie przy krawędzi planszy lub przeszkodzie, gdzie ofiara traci przewagę
  prędkości (nie zmierzone – do sprawdzenia).

**Możliwe następne eksperymenty:** miejsce złapań (krawędź / przeszkoda / otwarta przestrzeń); dłuższe
epizody (50–100 kroków) – czy pojawia się okrążenie; mapy ciepła w czasie treningu self-play.

## Pytanie 2: IPPO vs MAPPO

| Ustawienie | IPPO | MAPPO | Wniosek |
|---|---|---|---|
| pełna obserwacja, drapieżniki vs losowa ofiara (etap 2) | 6.7 | 6.7 | równe |
| pełna obserwacja, turniej self-play równoczesny – drapieżniki (więcej = lepiej) | 2.18 | 2.01 | równe / IPPO lekko lepsze |
| pełna obserwacja, turniej – ofiara (mniej = lepiej) | 1.32 | 1.47 | równe / IPPO lekko lepsze |
| widzenie k = 1 najbliższego agenta, vs losowa ofiara | 3.06 | 3.37 | MAPPO lepsze |
| widzenie k = 2, vs losowa ofiara | 2.63 | 3.76 | MAPPO lepsze |
| k = 1 / k = 2 z pamięcią 4 obserwacji | 2.26 / 1.57 | 2.72 / 2.73 | MAPPO lepsze |
| self-play, 4 drapieżniki | 2.84 | 3.09 | MAPPO lepsze na każdym seedzie, ale niewiele |
| self-play, 2 ofiary | 1.95 | 3.08 | seedy MAPPO: 0.86 / 3.68 / 4.72 – niewiarygodne |
| self-play, pozostałe warianty (2 drapieżniki, 1.5×, 0 i 4 przeszkody) | – | – | równe (różnice ≤ 0.1) |

**Co ustaliliśmy:** przy pełnej obserwacji scentralizowany krytyk nic nie daje, ani w podejściu
sekwencyjnym, ani w self-play. Przewaga MAPPO pojawia się tylko przy ograniczonym widzeniu (wyraźnie) i przy
4 drapieżnikach (słabo).

**Hipoteza:** przy pełnej obserwacji obserwacja drapieżnika zawiera już pozycje wszystkich agentów, więc
krytyk IPPO `V(o_i)` ma prawie tę samą informację co krytyk MAPPO `V(s)`. Gdy agent widzi mało, stan
globalny daje krytykowi informację, której nie ma w obserwacji, i dlatego MAPPO pomaga.

**Możliwe następne eksperymenty:** 5 seedów zamiast 3 w ustawieniach, gdzie jest różnica (ograniczone
widzenie, 4 drapieżniki, 2 ofiary); więcej agentów (np. 5–6 drapieżników) – czy przewaga MAPPO rośnie z
liczbą agentów; self-play przy ograniczonym widzeniu dla obu drużyn.

## Pytanie 3: różne konfiguracje środowiska

Self-play równoczesny, 5 mln kroków (`env_curves.png`, `env_variants.png`, `strategy_env.png`):

| Wariant | mecz self-play IPPO / MAPPO | drapieżniki vs losowa ofiara IPPO / MAPPO | okrążenie [%] | przed ofiarą [%] |
|---|---|---|---|---|
| domyślne (3 drap., 1 ofiara 1.0×, 2 przeszkody) | 1.79 / 1.74 | 5.20 / 5.36 | 1.0 / 1.0 | 24 / 24 |
| 2 drapieżniki | 0.98 / 0.97 | 3.23 / 3.44 | 0 / 0 | 19 / 18 |
| 4 drapieżniki | 2.84 / 3.09 | 6.15 / 6.29 | 2.6 / 1.8 | 27 / 30 |
| ofiara 1.5× | 0.77 / 0.86 | 3.34 / 3.35 | 0.8 / 0.5 | 28 / 27 |
| 2 ofiary (suma po ofiarach) | 1.95 / 3.08 | 4.52 / 4.15 | 0.7 / 0.5 | 26 / 31 |
| bez przeszkód | 2.12 / 2.12 | 5.39 / 5.61 | 2.1 / 1.8 | 22 / 24 |
| 4 przeszkody | 1.80 / 1.84 | 4.99 / 4.88 | 0.6 / 0.5 | 25 / 26 |

**Co ustaliliśmy:**
- Najsilniej działają **liczba drapieżników** (2 → 3 → 4: ok. 1.0 → 1.8 → 3.0) i **prędkość ofiary**
  (1.5×: ok. 0.8). Przeszkody zmieniają wynik słabo: bez przeszkód drapieżnikom jest trochę łatwiej, 4
  przeszkody ≈ 2 przeszkody.
- We wszystkich wariantach self-play ma ten sam przebieg: najpierw szybciej uczą się drapieżniki (szczyt
  kolizji ok. 1–2 mln kroków), potem uczy się ofiara i kolizji ubywa.
- Przy 4 drapieżnikach i bez przeszkód okrążenie zdarza się częściej (ok. 2% kroków), a przy 4 drapieżnikach
  częściej są przed ofiarą (27–30%) – więcej drapieżników daje więcej zachodzenia drogi, ale nadal rzadko.
- **Prędkość ofiary bez dotrenowania** (`zeroshot_speed.png`): wynik spada płynnie od 0.5× do 1.5×.
  Drapieżniki trenowane przy 1.5× nie są lepsze od trenowanych przy 1.0× (vs wyuczona ofiara puszczona z
  prędkością 1.5×: 0.55 vs 0.69, vs losowa: 3.35 vs 3.74). Przeciw losowej ofiarze najlepsze są wciąż
  drapieżniki z etapu 2 (4.8 przy 1.5×); przeciw wyuczonej ofierze przy 1.5× wszystkie grupy mają 0.55–0.69.

**Hipoteza:** przewaga liczebna jest ważniejsza niż geometria planszy, bo strategia to pościg z tyłu – więcej
drapieżników to więcej szans, że któryś znajdzie się blisko.

**Możliwe następne eksperymenty:** 5–6 drapieżników; 2 ofiary z większą liczbą seedów; trening z losową
prędkością ofiary (0.75–1.5×) zamiast jednej stałej.

## Ulepszenia, które nie zadziałały

- **Pamięć (4 ostatnie obserwacje) przy ograniczonym widzeniu pogarsza wynik** (`memory_po.png`): k = 1 IPPO
  3.06 → 2.26, MAPPO 3.37 → 2.72; k = 2 IPPO 2.63 → 1.57, MAPPO 3.76 → 2.73. Hipotezy: wejście 4× większe
  uczy się wolniej w tych samych 3 mln kroków; przy k najbliższych sąsiadach ten sam fragment obserwacji
  opisuje różnych agentów w kolejnych krokach, więc sklejone obserwacje się mieszają. Następny krok: pamięć
  w sieci rekurencyjnej (GRU) i dłuższy trening.
- **Pula wcześniejszych przeciwników nie poprawia self-play** (`pool_vs_fixed.png`, `tournament.png`):
  drapieżniki 1.88–1.92 vs 2.01–2.18 bez puli, ofiara 1.50–1.69 vs 1.32–1.47. Hipoteza: self-play
  równoczesny w tym zadaniu nie cyklił, więc pula tylko dokłada słabszych przeciwników i zabiera połowę
  danych treningowych.

## Propozycje kierunku do stycznia (do ustalenia na spotkaniu)

Finał 21/22.01: działający agent, wyniki, raport ze skomentowanym kodem i opisem użycia AI, test na
zbiorze testowym.

1. **IPPO vs MAPPO tam, gdzie widać różnicę**: ograniczone widzenie (k = 1, 2), 4–6 drapieżników, 5 seedów;
   pamięć przez GRU zamiast sklejania obserwacji.
2. **Strategie**: miejsce złapań, dłuższe epizody (czy pojawia się okrążenie), zmiana strategii w trakcie
   self-play.
3. **Agent końcowy**: self-play równoczesny IPPO (najlepszy po obu stronach w turnieju), przygotowanie do
   zbioru testowego, raport.

Pytania do prowadzącej: który z kierunków 1–2 jest ważniejszy; czy wolno zmieniać nagrodę lub długość
epizodu (zmienia to zadanie); w jakiej postaci będzie zbiór testowy.

## Demo na żywo (`./demo_tour.sh <numery>`)

Seedy w wariantach 17–22 są wybrane tak, żeby wynik był najbliższy średniej grupy, nie najlepszy.
Esc / q – następny wariant, spacja – pauza, ↑/↓ – tempo.

| Nr | Co pokazuje | Do którego pytania |
|---|---|---|
| 16 | najlepsze drapieżniki vs najlepsza ofiara (self-play równoczesny, różne treningi) | punkt wyjścia |
| 15 | ta sama ofiara: drapieżniki etapu 2 (pościg prosto z tyłu) vs drapieżniki z self-play | 1 |
| 14 | IPPO vs MAPPO przy widzeniu 2 najbliższych agentów | 2 |
| 17 | MAPPO przy widzeniu 1 agenta: bez pamięci vs pamięć 4 obserwacji | ulepszenia |
| 19 | self-play przy 2 i 4 drapieżnikach | 3 |
| 20 | ofiara 1.5×: drapieżniki bez dotrenowania vs trenowane przy 1.5× | 3 |
| 21 | 2 ofiary: IPPO vs MAPPO | 2, 3 |
| 22 | bez przeszkód vs 4 przeszkody | 3 |

Proponowana kolejność: `./demo_tour.sh 16 15 14 17 19 20 21 22`. Wariant 18 (ofiara z puli vs bez puli)
pomijamy – różnica 1.59 vs 1.79 nie jest widoczna na oko.

## Przed spotkaniem

- [ ] Wrzucić dotychczasowe prezentacje do plików kanału: `presentation/18-shamrai-prasek.pptx`,
      `presentation/18_Prasek_Shamrai.pptx`, `presentation/18-shamrai-prasek-pk3.pdf`.
- [ ] Sprawdzić, że na laptopie są `runs_stage3/` i `runs_stage4/` (demo 14–22 z nich korzysta).
- [ ] Otworzyć wykresy: `strategy_heatmaps.png`, `strategy_predators.png`, `tournament.png`,
      `memory_po.png`, `env_curves.png`, `env_variants.png`, `zeroshot_speed.png`.
