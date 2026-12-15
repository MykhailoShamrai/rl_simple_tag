# Punkt kontrolny 3 – tekst do wygłoszenia i ściąga

Prezentacja: `presentation/18-shamrai-prasek-pk3.pptx` (to samo w PDF: `presentation/18-shamrai-prasek-pk3.pdf`).
9 slajdów, tylko etap 3. Demo nie ma własnego slajdu: po slajdzie 8 (Analiza i problemy) przełączamy się
na terminal, a po demo wracamy do slajdu 9 (Wnioski). Tekst z demo to ok. 7 minut spokojnym tempem.
Czas przy każdym slajdzie to orientacyjny limit.

## Przed prezentacją

1. Uruchomić demo raz na próbę z katalogu projektu: `./demo_tour.sh 13` (zamknąć Esc).
   Warianty 13–16 potrzebują katalogu `runs_stage3/` – jest tylko na komputerze, na którym trenowaliśmy.
2. Mieć otwarty terminal w katalogu projektu, z wpisaną już komendą `./demo_tour.sh 13 15 14`,
   żeby po slajdzie 8 tylko nacisnąć Enter.

Pokaz jest **powtarzalny**: demo zaczyna zawsze od seeda 10000, a polityka losuje akcje z generatora
ustawionego tym seedem. Te same komendy dają za każdym razem dokładnie te same epizody. Liczby poniżej
w sekcji „Demo” to dokładnie to, co pojawi się na ekranie. Inne pozycje startowe: dopisać np. `--seed 20000`
(wtedy liczby będą inne).

---

## Tekst do wygłoszenia

### 1. Strona tytułowa (0:10)

Dzień dobry, jesteśmy zespołem 18: Mykhailo Shamrai i Grzegorz Prasek. Pokażemy, co zrobiliśmy od ostatniego punktu kontrolnego: self-play i ograniczone widzenie agentów, wyniki, problemy i demo na żywo.

### 2. Przypomnienie: wolni łowcy, szybka ofiara (0:30)

Krótko o zadaniu. Simple Tag to gra w berka: trzy czerwone drapieżniki gonią jedną zieloną, szybszą ofiarę, więc muszą współpracować. Drapieżniki dostają wspólnie plus 10 za każde dotknięcie, ofiara minus 10 i karę za ucieczkę poza planszę. Pytamy, czy MAPPO, czyli uczenie ze wspólnym krytykiem, daje lepszą współpracę niż IPPO, gdzie każdy agent uczy się sam. Na poprzednim punkcie uczyliśmy drużyny po kolei. Zgodnie z uwagami w tym etapie dodaliśmy self-play i ograniczone widzenie.

### 3. Eksperymenty etapu 3 (0:55)

Self-play sprawdziliśmy w czterech schematach. Równocześnie: obie drużyny uczą się w każdej iteracji – najprościej. Na zmianę co pół miliona kroków: drużyna, która się uczy, ma stałego przeciwnika, więc uczy się stabilniej. Na zmianę według wygranych: zamieniamy, gdy ucząca się drużyna wygrywa w 60 procentach. I na zmianę, ale od modeli z etapu 2 – to przedłużenie naszego wcześniejszego schematu. Osobno ograniczone widzenie: każdy agent, także ofiara, widzi jednego albo dwóch najbliższych agentów. Wtedy krytyk MAPPO dostaje prawdziwy stan gry, więc wie więcej niż agent. Każdy wariant uczyliśmy IPPO i MAPPO na trzech ziarnach, stąd sześć treningów; przy ograniczonym widzeniu dochodzą dwie wartości k, stąd dwanaście.

### 4. Diagnostyka self-play równoczesnego (0:40)

Diagnostyka najlepszego schematu, self-play równoczesnego. Na początku szybciej uczą się drapieżniki: ich nagroda rośnie, a nagroda ofiary spada. Po około milionie kroków ofiara uczy się uciekać i trend się odwraca: nagroda ofiary rośnie, drapieżników spada. To normalne w self-play – obie strony stają się lepsze. Entropia mierzy losowość wyboru akcji. U drapieżników spada z 1,6 – czyli z zupełnie losowego wyboru z pięciu akcji – do 0,25, a u ofiary zostaje wyższa, około 0,5: trochę nieprzewidywalności pomaga uciekać. Strata krytyka MAPPO jest niższa niż IPPO: krytyk ze stanem całej gry lepiej przewiduje nagrody, ale gra drużyn jest podobna.

### 5. Self-play: równocześnie stabilnie, na zmianę w kółko (0:40)

Tu postęp mierzony przeciw stałym przeciwnikom z etapu 2. Na dole po prawej: ofiara przeciw drapieżnikom z etapu 2. Ofiara z self-play równoczesnego, niebieska, schodzi do około 1,1 kolizji – lepiej niż ofiara z etapu 2, która uczyła się przeciw tym właśnie drapieżnikom. Schematy na zmianę cyklują, najlepiej widać to na fioletowej krzywej. W nich drużyna uczy się tylko w swojej fazie i dopasowuje się do aktualnego, zamrożonego przeciwnika, a nie do modeli z etapu 2. Dlatego wynik przeciw stałym przeciwnikom raz rośnie, raz spada.

### 6. Turniej: najlepszy jest self-play równoczesny (0:35)

Na koniec turniej: każde drapieżniki przeciw każdej ofierze, po 300 epizodów na parę. Ofiara z self-play równoczesnego jest najtrudniejsza do złapania: 1,33 kolizji na epizod, ofiara z etapu 2 około 2,2. Drapieżniki z self-play równoczesnego najlepiej łapią wyuczone ofiary: 2,24, a drapieżniki z etapu 2 tylko 1,6. Dlatego najlepszą konfiguracją jest self-play równoczesny.

### 7. Ograniczone widzenie: tu MAPPO wygrywa (0:35)

Ograniczone widzenie. Przy pełnej obserwacji IPPO i MAPPO są równe, około 6,7 kolizji przeciw losowej ofierze. Gdy drapieżnik widzi tylko dwóch najbliższych agentów, MAPPO ma 3,8 kolizji, a IPPO 2,6 – o 43 procent więcej. Przy jednym sąsiedzie różnica jest mniejsza, ale w tę samą stronę, i tak samo w self-play z ograniczonym widzeniem. To pierwsze potwierdzenie hipotezy: wspólny krytyk pomaga, gdy pojedynczy agent ma za mało informacji.

### 8. Analiza i problemy (0:50)

Najważniejsze obserwacje i problemy. Pierwsza: modele z etapu 2 słabo uogólniają. Drapieżniki świetnie łapią losową ofiarę, ale wyuczone ofiary dużo słabiej. Drapieżniki z self-play są gorsze na losową, ale lepsze na każdą wyuczoną. Druga: self-play na zmianę cyklują, bo każda drużyna dopasowuje się do aktualnego przeciwnika – dlatego wybieramy równoczesny. Trzecia: wynik w samym treningu nie mówi, czy agent jest lepszy, bo przeciwnik też się poprawia. Nagroda drapieżników w treningu spada o połowę, a przeciw stałej ofierze z etapu 2 trzymają około 2,5 kolizji. Dlatego postęp mierzymy meczami ze stałymi modelami i turniejem. Czwarta: przy ograniczonym widzeniu agent widzi tylko najbliższych i nie dostaje informacji, kto jest kim – zdradza to tylko prędkość, podawana wyłącznie dla ofiary. Wyniki spadają z 6,7 do 3–4 kolizji. Chcemy to poprawić, dając agentowi pamięć: gdy ofiara zniknie z pola widzenia, drapieżnik będzie pamiętał, gdzie była. [Teraz przełączamy się na terminal: demo na żywo.]

### Demo na żywo – bez slajdu, w terminalu (1:30)

Teraz demo na żywo. Uruchamiamy nasz skrypt demo.py: dwie plansze obok siebie, te same pozycje startowe, na dole bieżąca średnia kolizji. Pokaz jest powtarzalny – te same ziarna dają za każdym razem ten sam przebieg. [Komenda: ./demo_tour.sh 13 15 14. Komentarz do każdego wariantu: sekcja Demo niżej.]

### 9. Wnioski i plan dalszych badań (0:50)

Podsumowując. Najlepsza konfiguracja to self-play równoczesny: wygrywa turniej po obu stronach. Zakładany poziom osiągnęliśmy: drapieżniki są dużo lepsze od losowych, a wyuczona ofiara rzadko daje się złapać. Różne warianty dają różne zachowania i z punktu widzenia człowieka są sensowne: drapieżniki gonią razem, a ofiara ucieka od grupy. Hipoteza o przewadze MAPPO sprawdziła się na razie tylko przy ograniczonym widzeniu. Dlatego dalej chcemy: zmierzyć koordynację wprost, sprawdzić warianty, w których współpraca jest konieczna, dać agentom pamięć przy ograniczonym widzeniu i ustabilizować self-play grą przeciw kilku starszym wersjom przeciwnika.

---

## Demo (bez slajdu, po slajdzie 8) – komendy i co powiedzieć

Jedna komenda uruchamia trzy warianty po kolei (Esc zamyka okno i otwiera następny):

```bash
./demo_tour.sh 13 15 14
```

Albo każdy osobno, bezpośrednio przez `demo.py` (te same argumenty):

```bash
P=models/predator_mappo_adv3_spd1.0_s1          # drapieżniki z etapu 2
# 13: losowa vs wyuczona ofiara
python demo.py --left-pred $P --right-pred $P --right-prey runs_stage3/selfplay_sim_ippo_adv3_spd1.0_s0
# 15: ofiara z etapu 2 przeciw drapieżnikom z etapu 2 i z self-play
python demo.py --left-pred $P --left-prey models/prey_mappo_adv3_spd1.0_vs-predator_mappo_adv3_spd1.0_s1_s0 \
               --right-pred runs_stage3/selfplay_sim_ippo_adv3_spd1.0_s1 \
               --right-prey models/prey_mappo_adv3_spd1.0_vs-predator_mappo_adv3_spd1.0_s1_s0
# 14: ograniczone widzenie, IPPO vs MAPPO
python demo.py --left-pred runs_stage3/predator_ippo_adv3_spd1.0_po2_s0 \
               --right-pred runs_stage3/predator_mappo_adv3_spd1.0_po2_s0
# 16 (zapas): najlepsze drapieżniki vs najlepsza ofiara, jedna plansza
python demo.py --left-pred runs_stage3/selfplay_sim_ippo_adv3_spd1.0_s1 \
               --left-prey runs_stage3/selfplay_sim_mappo_adv3_spd1.0_s0
```

Klawisze: spacja – pauza, → – następny epizod, ↑/↓ – szybciej/wolniej, Esc – zamknij.
Jeden epizod trwa ok. 4 s, więc ok. 6 epizodów na wariant mieści się w 25–30 s.

**Co pojawi się na ekranie** (kolizje w kolejnych epizodach; na dole okna bieżąca średnia):

| Wariant | Lewa plansza | Prawa plansza | Średnia po 6 ep. | Po 12 ep. | Wynik z 500 ep. (do porównania) |
|---|---|---|---|---|---|
| 13 | 5, 0, 5, 2, 12, 5, 8, 3, 12, 10, 7, 5 | 0, 0, 0, 0, 6, 2, 2, 0, 1, 0, 0, 0 | 4.8 vs 1.3 | 6.2 vs 0.9 | 6.7 vs 1.1 |
| 15 | 0, 0, 0, 3, 3, 0, 0, 1, 1, 0, 0, 2 | 3, 3, 0, 0, 4, 2, 2, 4, 5, 0, 4, 0 | 1.0 vs 2.0 | 0.8 vs 2.3 | ofiara z etapu 2 jest wyuczona przeciw lewym drapieżnikom |
| 14 | 7, 0, 0, 0, 9, 4, 2, 3, 4, 0, 4, 0 | 7, 0, 7, 0, 5, 4, 9, 3, 3, 1, 5, 1 | 3.3 vs 3.8 | 2.8 vs 3.8 | 2.6 vs 3.8 (średnia 3 ziaren) |
| 16 | 0, 1, 2, 0, 0, 2, 2, 0, 0, 3, 3, 0 | – | 0.8 | 1.1 | – |

W wariancie 14 pierwsze dwa epizody wychodzą na remis: puścić co najmniej 6–8 epizodów.

**Co mówić w trakcie** (ok. 1:30 razem):

- **13** – „Te same drapieżniki z etapu 2. Po lewej losowa ofiara, po prawej nasza najlepsza ofiara z self-play.
  Losowa ofiara jest łapana prawie w każdym epizodzie. Wyuczona od razu ucieka od grupy, korzysta z tego, że
  jest szybsza, i często ucieka wzdłuż krawędzi planszy – czasem na chwilę poza nią, bo mała kara za brzeg jest
  tańsza niż złapanie. Na dole widać średnią: kilka kolizji po lewej, około jednej po prawej.”
- **15** – „Teraz ofiara z etapu 2, która uczyła się właśnie przeciw drapieżnikom z lewej strony. Po prawej
  drapieżniki z self-play, które tej ofiary nigdy nie widziały – a łapią ją ponad dwa razy częściej. To ta słaba
  generalizacja modeli z etapu 2: grają dobrze głównie przeciw temu, z kim się uczyły.”
- **14** – „Na koniec ograniczone widzenie: każdy drapieżnik widzi tylko dwóch najbliższych agentów. Po lewej
  IPPO, po prawej MAPPO. Drapieżnik, który nie ma ofiary wśród dwóch najbliższych agentów, nie wie, gdzie
  biec. MAPPO łapie trochę częściej – to mała różnica, dlatego wnioski opieramy na 500 epizodach, a nie
  na pokazie.”
- Po demo: Esc w ostatnim oknie i wracamy do prezentacji, slajd 9 (Wnioski).


---

## Ściąga: możliwe pytania i proste odpowiedzi

### Metoda

**Co to jest PPO?**
Metoda gradientu polityki: agent gra, zbiera doświadczenie i zmienia politykę tak, żeby dobre akcje były
częstsze. „Proximal” znaczy, że jedna aktualizacja nie może za bardzo zmienić polityki: stosunek nowego
do starego prawdopodobieństwa akcji przycinamy do przedziału 0.8–1.2 (clip 0.2). Na tych samych danych
robimy 10 epok po 4 minibatche.

**Czym dokładnie różni się IPPO od MAPPO?**
Tylko krytykiem. W IPPO krytyk dostaje własną obserwację agenta (+ numer agenta). W MAPPO krytyk dostaje
stan całej gry: w etapie 2 sklejone obserwacje wszystkich agentów (62 liczby), w etapie 3 prawdziwy stan
świata z symulatora. Aktor, hiperparametry i liczba kroków są takie same.

**Dlaczego MAPPO nie było lepsze przy pełnej obserwacji?**
Bo w Simple Tag obserwacja każdego agenta i tak zawiera pozycje wszystkich agentów i przeszkód. Krytyk MAPPO
nie dostaje więc prawie żadnej nowej informacji. Do tego losowa ofiara jest łatwa, więc nie trzeba się
koordynować. Przy ograniczonym widzeniu krytyk MAPPO wie więcej niż agent – i wtedy MAPPO wygrywa.

**Po co krytyk, skoro w grze go nie ma?**
Krytyk ocenia, jak dobra jest sytuacja. Dzięki temu wiemy, czy akcja była lepsza czy gorsza niż zwykle
(to jest „przewaga”, advantage). To zmniejsza szum w uczeniu. W grze wybiera ruchy tylko aktor.

**Co to jest współdzielenie parametrów i jak agenci mogą się różnić?**
Wszyscy drapieżniki używają jednej sieci. Do wejścia dodajemy numer agenta (one-hot), więc sieć może
zachowywać się inaczej dla każdego. Zaleta: 3 razy więcej danych na tę samą sieć, szybsze uczenie.

**Jak duża jest sieć?**
Aktor: wejście (obserwacja + numer) → 128 → 128 → 5 akcji, aktywacja tanh, około 20 tysięcy parametrów.
Krytyk ma taką samą budowę, tylko 1 wyjście.

**Co to γ, GAE i λ?**
γ = 0.99 mówi, jak bardzo liczą się przyszłe nagrody. GAE z λ = 0.95 to sposób liczenia przewagi, który
miesza krótkie i długie horyzonty: mniej szumu niż sama suma nagród, mniej błędu niż sam krytyk.

**Co znaczy „bootstrap” na końcu epizodu?**
Epizod kończy się po 25 krokach, bo tak ustawiono limit czasu, a nie dlatego, że gra się skończyła. Dlatego
wartość ostatniego stanu bierzemy z krytyka, zamiast zakładać, że dalej nic nie będzie.

**Dlaczego nagrody razy 0.1?**
Nagrody to ±10 za kolizję. Po przeskalowaniu do ±1 krytyk uczy się stabilniej (mniejsze wartości do przewidzenia).

**Ile danych na iterację?**
16 środowisk równolegle × 125 kroków = 2000 kroków środowiska (dla 3 drapieżników 6000 próbek, bo każdy
agent to osobna próbka).

**Skąd hiperparametry?**
To typowe wartości dla PPO w zadaniach wieloagentowych, takie same dla IPPO i MAPPO, żeby porównanie
było uczciwe. *(Uwaga: jeśli stroiliście je ręcznie, powiedzcie to tutaj.)*

**Dlaczego PPO, a nie np. MADDPG?**
PPO dobrze działa z akcjami dyskretnymi, jest stabilne i jest standardem w uczeniu wieloagentowym (MAPPO).
Do tego IPPO i MAPPO różnią się tylko krytykiem, więc odpowiadają wprost na nasze pytanie badawcze.

### Diagnostyka

**Co pokazuje entropia?**
Jak losowo agent wybiera ruch. Maksimum dla 5 akcji to ln 5 ≈ 1.6 (całkowicie losowo). Spadek do ok. 0.2
znaczy, że agent prawie zawsze wybiera konkretną akcję. Bonus za entropię (0.01) nie pozwala jej spaść do zera
za wcześnie.

**Jak dokładnie liczycie entropię?**
Aktor daje rozkład prawdopodobieństwa na 5 akcji (stój, lewo, prawo, dół, góra). Dla każdej próbki z danych
liczymy entropię tego rozkładu, H = −Σ p·ln p (`Categorical.entropy()` w PyTorch). Uśredniamy po próbkach
w minibatchu (wszystkie kroki i wszyscy agenci drużyny), potem po wszystkich minibatchach i epokach
w iteracji – jedna liczba na iterację. Na wykresie: średnia krocząca z 40 iteracji, potem średnia ± std
z 3 ziaren. 0.25 to mniej więcej 95% szans na jedną akcję, 0.5 to ok. 88%.

**Dlaczego strata krytyka rośnie?**
Na początku nagrody są małe (drapieżniki prawie nie łapią), więc łatwo je przewidzieć. Gdy agenci się uczą,
nagrody rosną i są bardziej zmienne, więc błąd krytyka rośnie. Potem jest stały – trening się ustabilizował.

**Co to approx KL i clip fraction?**
KL mierzy, jak bardzo polityka zmieniła się w jednej aktualizacji. Clip fraction to odsetek próbek, które
trafiły na ogranicznik PPO. Małe wartości (KL ok. 0.002–0.006, clip ok. 3%) znaczą spokojne, stabilne uczenie.

**Co to explained variance?**
Jaka część zmienności zwrotów jest przewidziana przez krytyka (1 = idealnie, 0 = nic). U nas ok. 0.55–0.6.
Nie jest wyżej, bo losowa ofiara wprowadza dużo przypadku.

### Wyniki i eksperymenty

**Co znaczy „kolizje na epizod”?**
W każdym kroku liczymy pary (drapieżnik, ofiara), które się dotykają, i sumujemy po 25 krokach. Maksimum
to 3 × 25 = 75. „% złapań” to odsetek epizodów z co najmniej jedną kolizją.

**Ile epizodów w ewaluacji i skąd pewność wyników?**
500 epizodów na porównanie (w turnieju 300 na parę), zawsze te same pozycje startowe (seedy 10000–10499)
dla każdej polityki, także losowej. Każdy wariant trenowany na 3 ziarnach; podajemy średnią ± odchylenie
standardowe między ziarnami.

**Dlaczego self-play na zmianę cyklują?**
Drużyna, która się uczy, uczy się wykorzystywać słabości zamrożonego przeciwnika. Po zamianie przeciwnik
uczy się bronić przed tym sposobem i wynik wraca. To typowe w grach dwóch drużyn: brak stałego „najlepszego”
zachowania przeciw jednemu przeciwnikowi.

**Dlaczego drapieżniki z self-play są słabsze na losową ofiarę (4.8 vs 6.7)?**
Uczyły się przeciw ofierze, która ucieka, więc nie są wyspecjalizowane w łapaniu losowej. Za to przeciw
wyuczonym ofiarom są lepsze (2.2 vs 1.6). Drapieżniki z etapu 2 to specjaliści, z self-play – generaliści.
Dokładnej przyczyny w zachowaniu jeszcze nie badaliśmy.

**Dlaczego ofiara wychodzi poza planszę?**
Kara za brzeg zaczyna się od 0.9, a poza 1.0 rośnie wykładniczo, ale tuż za krawędzią jest mała (ok. 1 na krok).
Złapanie kosztuje −10, więc chwilowe wyjście się opłaca.

**Dlaczego przy ograniczonym widzeniu wyniki tak spadają?**
Agent widzi tylko 1 albo 2 najbliższych agentów. Do tego mpe2 w tym trybie nie podaje, czy widziany agent to
ofiara, czy drapieżnik (jedyną wskazówką jest prędkość, którą mpe2 podaje tylko dla ofiary). Drapieżnik, który
nie widzi ofiary, nie wie, gdzie iść.

**Co to za błąd w mpe2?**
W wersji 1.1.1 tryb `curriculum=True` nie działa: klasa bazowa scenariusza ma pusty setter `curriculum_stage`,
więc ofiara ma zawsze połowę prędkości. Wyłączyliśmy go i prędkość ofiary skalujemy sami (`tag_utils.make_env`).

**Ile trwał trening?**
Na zwykłym CPU, 10 treningów naraz, ok. 700 kroków na sekundę na proces. Etap 2 (36 treningów) – jedna noc
(ok. 4–5 h). Etap 3 (48 treningów, ok. 400 mln kroków) – dwie noce (ok. 17 h).

### Demo

**Czy to nagranie?**
Nie, `demo.py` wczytuje zapisane wagi sieci i gra na żywo. Pozycje startowe i losowanie akcji ustawia seed
(od 10000), więc ten sam pokaz można powtórzyć co do epizodu. Można podać inny `--seed`.

**Czy epizody są wybrane?**
Nie. To pierwsze pozycje startowe z zestawu ewaluacyjnego (te same seedy co w ewaluacji). Średnia z kilku
epizodów w pokazie jest mniej dokładna niż wynik z 500 epizodów.

**Czy polityka jest deterministyczna?**
Nie, akcje są losowane z rozkładu aktora (tak samo jak w ewaluacji). Opcja `--greedy` wybiera zawsze
najbardziej prawdopodobną akcję.

**Czy drapieżniki otaczają ofiarę?**
Tego jeszcze nie mierzyliśmy, więc nie chcemy zgadywać. Miara koordynacji (np. rozkład kątów drapieżników
wokół ofiary, ilu drapieżników bierze udział w złapaniu) to pierwszy punkt planu.

### Etap 3: self-play i ograniczone widzenie

**Skąd liczby treningów 6 i 12?**
Każdy wariant: IPPO i MAPPO, każdy na 3 ziarnach, czyli 2 × 3 = 6. Przy ograniczonym widzeniu są jeszcze
dwie wartości k (1 i 2), czyli 2 × 2 × 3 = 12. Razem 4 × 6 + 12 + 12 = 48 treningów. Kroki: 24 × 10 mln
+ 12 × 3 mln + 12 × 10 mln ≈ 400 mln.

**Czy przy ograniczonym widzeniu ofiara też widzi mniej?**
Tak. `num_agent_neighbors` to ustawienie środowiska, więc działa na wszystkich agentów. Ofiara widzi tylko
k najbliższych drapieżników. W eksperymencie bez self-play ofiara jest losowa, więc to nie ma znaczenia;
w self-play z ograniczonym widzeniu uczy się z takimi samymi ograniczeniami.

**Dlaczego drapieżniki w schematach na zmianę oscylują, skoro cały czas się uczą?**
Nie uczą się cały czas – tylko w swojej fazie, co druga faza. W fazie ofiary są zamrożone i ich wynik
przeciw stałym przeciwnikom stoi w miejscu. W swojej fazie uczą się pokonać aktualną, zamrożoną ofiarę,
a nie ofiarę z etapu 2. Każda kolejna wersja ofiary ucieka trochę inaczej, więc dopasowanie do niej
raz pomaga, raz szkodzi przeciw ofierze z etapu 2. Przykład (start od modeli etapu 2, IPPO, ziarno 0):
w jednej fazie drapieżników wynik spadł z 2.25 do 1.56, w innej wzrósł z 2.46 do 3.00. W self-play
równoczesnym obie strony zmieniają się po trochu w każdej iteracji, więc krzywa jest gładka.

**Jak obejść ograniczenie widzenia?**
Uczciwie, bez dawania agentom dodatkowych informacji: pamięć. Na wejście aktora kilka ostatnich obserwacji
albo sieć rekurencyjna (GRU), żeby drapieżnik pamiętał, gdzie była ofiara, gdy zniknie z pola widzenia.
Agent nadal korzysta tylko z tego, co sam widział. To jest w planie.

**A czemu nie dopisać do obserwacji, kto jest drapieżnikiem, a kto ofiarą?**
Bo to zmieniałoby zadanie: mpe2 celowo nie podaje tej informacji, więc agent dostawałby więcej, niż przewiduje
środowisko, i wyniki nie byłyby porównywalne. Część informacji i tak jest w obserwacji: prędkość jest podawana
tylko dla ofiary, więc agent może się tego nauczyć sam. Krytyk MAPPO widzi pełny stan, ale tylko w treningu –
przy grze aktor ma wyłącznie własną obserwację, więc to nie jest oszukiwanie.

**Czym różni się self-play równoczesny od naprzemiennego?**
Równocześnie: w każdej iteracji aktualizujemy obie drużyny na tych samych danych. Na zmianę: uczy się
tylko jedna drużyna, druga gra swoją ostatnią, zamrożoną wersją; po 500 tys. kroków (albo gdy ucząca się
drużyna wygrywa w ≥ 60% epizodów) zamieniamy role.

**Skąd 500 tysięcy kroków i 60%?**
W etapie 2 drapieżniki osiągały plateau po ok. 0.5 mln kroków, więc tyle wystarcza, żeby faza coś dała.
60% to próg „wyraźnej przewagi”; dodatkowo każda faza trwa co najmniej 0.2 i najwyżej 2 mln kroków.

**Dlaczego „wygrana drapieżników” = złapanie?**
Prosta definicja: drapieżniki wygrywają epizod, jeśli dotkną ofiary choć raz; ofiara wygrywa, jeśli przetrwa
25 kroków bez dotknięcia.

**Co dokładnie widzi krytyk MAPPO w etapie 3?**
Prawdziwy stan gry z symulatora: pozycje i prędkości wszystkich agentów oraz pozycje przeszkód. W etapie 2
były to sklejone obserwacje agentów – przy ograniczonym widzeniu nie zawierałyby pełnej informacji.

**Dlaczego w diagnostyce nagroda drapieżników najpierw rośnie, a potem spada?**
Drapieżniki uczą się szybciej i na początku łapią często. Potem ofiara uczy się uciekać i nagroda
drapieżników spada, a ofiary rośnie. To nie jest pogorszenie drapieżników – przeciwnik jest coraz lepszy.
Przeciw stałej ofierze z etapu 2 drapieżniki dochodzą do ok. 2.5 kolizji w ciągu 2–3 mln kroków i potem
trzymają ten poziom, choć nagroda w treningu spada z ok. 30 do 15.

**Dlaczego entropia ofiary zostaje wyższa?**
Ofierze opłaca się być trochę nieprzewidywalną – trudniej ją wtedy złapać. Drapieżnikom wystarcza biec
prosto do celu.

**Dlaczego strata krytyka MAPPO jest niższa niż IPPO?**
Krytyk MAPPO zna stan całej gry, więc lepiej przewiduje nagrody. Przy pełnej obserwacji nie przekłada się
to na lepszą grę, bo aktor i tak widzi wszystkich agentów.

**Dlaczego start z modeli etapu 2 nie był najlepszy?**
Wyszedł lepiej niż etap 2 (ofiara 1.63 vs 2.1–2.3 w turnieju), ale gorzej niż self-play równoczesny od zera.
Używa schematu na zmianę, który cyklicznie się waha (fioletowa krzywa). Dokładnej przyczyny nie badaliśmy.

**Dlaczego w turnieju pomijacie pary z tego samego treningu?**
Drapieżniki i ofiara z jednego treningu self-play uczyły się na siebie nawzajem, więc ich mecz nie mówi, jak
radzą sobie z obcym przeciwnikiem.

**Co to jest k najbliższych agentów?**
Opcja mpe2 `num_agent_neighbors`: w obserwacji zostaje tylko k najbliższych agentów, reszta jest wyzerowana.

### Słowniczek

| Pojęcie | Po ludzku |
|---|---|
| polityka / aktor | sieć, która wybiera ruch |
| krytyk / V(s) | sieć, która ocenia, ile nagrody jeszcze będzie |
| przewaga (advantage) | o ile akcja była lepsza niż zwykle |
| CTDE | trening ze wspólną informacją, gra tylko na własnej obserwacji |
| self-play | obie drużyny uczą się, grając ze sobą |
| ziarno (seed) | ustawienie losowości; inne ziarno = inny przebieg treningu |
| ewaluacja krzyżowa (turniej) | każde drapieżniki grają z każdą ofiarą |
