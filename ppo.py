"""PPO ze współdzieleniem parametrów w drużynie – warianty IPPO i MAPPO (własna implementacja).

Jedna sieć aktora i jedna sieć krytyka na całą drużynę (drapieżniki albo ofiary); do wejścia
dokładany jest one-hot numeru agenta w drużynie. Warianty różnią się WYŁĄCZNIE wejściem krytyka:

  IPPO  – krytyk V(o_i): własna obserwacja agenta,
  MAPPO – krytyk V(s):   stan globalny (CTDE), --critic-state:
            world – pozycje i prędkości wszystkich agentów + pozycje przeszkód (domyślnie),
            obs   – konkatenacja obserwacji wszystkich agentów (tak trenowano w etapie 2).
          Przy częściowej obserwowalności tylko `world` jest naprawdę stanem globalnym.

Aktor w obu wariantach widzi tylko własną obserwację (zdecentralizowane wykonanie).

Tryby (--team):
  predator | prey  uczy się jedna drużyna, przeciwnik stały: losowy albo zamrożony checkpoint
                   (--opponent); plan etapu 2: drapieżniki vs losowa ofiara, potem ofiara vs nie.
  both             self-play: każda drużyna ma własne sieci (ten sam algorytm), --schedule:
      simultaneous   obie drużyny aktualizowane w każdej iteracji na tych samych danych,
      alternating    na zmianę – jedna się uczy, druga gra zamrożoną (najświeższą) polityką;
                     zmiana co --switch-every kroków, a przy --switch-every 0 – gdy ucząca się
                     drużyna wygrywa ≥ --switch-win epizodów (średnia z --switch-window iteracji;
                     wygrana drapieżników = złapanie), z ograniczeniem --min/--max-phase-steps.

      --opponent-pool p  (tylko simultaneous) w części p środowisk jedna z drużyn gra losową
                     wcześniejszą wersją z puli (kopie aktorów co --pool-every kroków), a dane
                     z tych środowisk uczą tylko drużynę, która gra aktualną wersją; połowa takich
                     środowisk to stara ofiara, połowa – stare drapieżniki.

Częściowa obserwowalność: --num-agent-neighbors k (agent widzi tylko k najbliższych agentów),
--num-landmark-neighbors k (k najbliższych przeszkód); 0 = pełna obserwowalność.
Pamięć: --frame-stack n – wejście aktora i krytyka IPPO to n ostatnich obserwacji agenta.

Przykłady:
    # nowy trening drapieżników (MAPPO) przeciw losowej ofierze
    python ppo.py --team predator --algo mappo --seed 0 --total-steps 3000000

    # to samo, ale każdy agent widzi tylko jednego, najbliższego agenta
    python ppo.py --team predator --algo mappo --num-agent-neighbors 1

    # kontynuacja przerwanego treningu (albo wydłużenie: podaj większe --total-steps)
    python ppo.py --resume runs/predator_mappo_adv3_spd1.0_s0 --total-steps 5000000

    # trening ofiary przeciw zamrożonym drapieżnikom
    python ppo.py --team prey --algo mappo --opponent runs/predator_mappo_adv3_spd1.0_s0/final.pt

    # self-play: równocześnie / na zmianę co 500 tys. kroków / na zmianę wg odsetka wygranych
    python ppo.py --team both --schedule simultaneous --algo mappo --total-steps 15e6
    python ppo.py --team both --schedule alternating --switch-every 500000 --algo ippo
    python ppo.py --team both --schedule alternating --switch-every 0 --switch-win 0.6

    # self-play naprzemienny, ale od modeli etapu 2 zamiast od zera (kolejna iteracja:
    # najpierw drapieżniki uczą się przeciw ofierze, która nauczyła się od nich uciekać)
    python ppo.py --team both --schedule alternating --algo mappo \\
        --init-pred models/predator_mappo_adv3_spd1.0_s1 \\
        --init-prey models/prey_mappo_adv3_spd1.0_vs-predator_mappo_adv3_spd1.0_s1_s0

Ctrl+C (albo SIGTERM) zapisuje checkpoint `latest.pt` i kończy program – trening można potem
wznowić przez --resume.
"""

from __future__ import annotations

import argparse
import csv
import json
import signal
import time
from dataclasses import asdict, dataclass, fields, replace
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
from torch.distributions import Categorical

from tag_utils import make_env, random_policy, run_episode

TEAMS = ("predator", "prey")
ENV_KEYS = ("num_adversaries", "num_good", "num_obstacles", "max_cycles", "prey_speed",
            "num_agent_neighbors", "num_landmark_neighbors", "frame_stack")
STAT_KEYS = ("pg_loss", "v_loss", "entropy", "approx_kl", "clipfrac", "explained_var")
EVAL_KEYS = ("adv_return", "prey_return", "collisions", "caught", "first_catch", "mean_min_dist",
             "out_steps")
EVAL_SEED0 = 10_000            # te same seedy co w baseline_eval.py -> porównywalne wyniki
TRAIN_SEED0 = 1_000_000_000    # seedy resetów w treningu: rozłączne z ewaluacyjnymi
RESUMABLE_OVERRIDES = ("total_steps", "eval_every", "eval_episodes", "save_every",
                       "snapshot_every", "threads")


@dataclass
class Config:
    # co i jak uczymy
    team: str = "predator"            # predator | prey | both (self-play)
    algo: str = "mappo"  # ippo | mappo
    opponent: str = "random"          # random | ścieżka do checkpointu (.pt) lub katalogu runu
    seed: int = 0
    total_steps: int = 3_000_000      # kroki środowiska (jeden krok = ruch wszystkich agentów)
    # self-play (team == both)
    schedule: str = "simultaneous"    # simultaneous | alternating
    switch_every: int = 500_000       # alternating: kroków na fazę; 0 = zmiana wg odsetka wygranych
    switch_win: float = 0.6
    switch_window: int = 5            # iteracji (po ~80 epizodów)
    min_phase_steps: int = 200_000
    max_phase_steps: int = 2_000_000
    ref_pred: str = ""                # stali przeciwnicy w ewaluacji okresowej self-play
    ref_prey: str = ""
    init_pred: str = ""               # start z checkpointu (aktor + krytyk) zamiast od zera
    init_prey: str = ""
    opponent_pool: float = 0.0        # simultaneous: część środowisk z przeciwnikiem z puli
    pool_every: int = 500_000         # co tyle kroków kopie obu aktorów trafiają do puli
    # środowisko
    num_adversaries: int = 3
    num_good: int = 1
    num_obstacles: int = 2
    max_cycles: int = 25
    prey_speed: float = 1.0
    num_agent_neighbors: int = 0      # 0 = pełna obserwowalność
    num_landmark_neighbors: int = 0
    frame_stack: int = 1              # pamięć agenta: tyle ostatnich obserwacji na wejściu
    # PPO
    critic_state: str = "world"       # MAPPO: world | obs
    n_envs: int = 16
    rollout_len: int = 125            # kroków na środowisko na iterację (5 epizodów po 25)
    lr: float = 5e-4
    gamma: float = 0.99
    gae_lambda: float = 0.95
    clip: float = 0.2
    epochs: int = 10
    minibatches: int = 4
    ent_coef: float = 0.01
    vf_coef: float = 0.5
    max_grad_norm: float = 0.5
    hidden: int = 128
    reward_scale: float = 0.1         # nagrody ±10 za kolizję -> ±1
    # logowanie i checkpointy
    eval_every: int = 25              # iteracji
    eval_episodes: int = 100
    save_every: int = 10              # iteracji (latest.pt)
    snapshot_every: int = 500_000     # kroków (ckpt_<k>k.pt – "zamrożone" stany pośrednie)
    threads: int = 1
    run_dir: str = ""

    def env_kwargs(self):
        return {k: getattr(self, k) for k in ENV_KEYS}


def load_config(saved: dict) -> Config:
    # checkpointy etapu 2 nie mają pola critic_state, a ich MAPPO uczył się na konkatenacji obserwacji
    return Config(**{"critic_state": "obs", **saved})


# ----------------------------------------------------------------------------- pomocnicze

def team_agents(agents, team):
    prefix = "adversary" if team == "predator" else "agent"
    return [a for a in agents if a.startswith(prefix)]


def other_team(team):
    return "prey" if team == "predator" else "predator"


def resolve_ckpt(path):
    """Katalog runu -> final.pt (jeśli jest) albo latest.pt; plik -> bez zmian."""
    p = Path(path)
    if p.is_dir():
        for name in ("final.pt", "latest.pt"):
            if (p / name).exists():
                return p / name
        raise FileNotFoundError(f"brak final.pt/latest.pt w {p}")
    return p


def mlp(inp, out, hidden, out_gain):
    layers = [nn.Linear(inp, hidden), nn.Tanh(), nn.Linear(hidden, hidden), nn.Tanh(),
              nn.Linear(hidden, out)]
    for i, layer in enumerate(l for l in layers if isinstance(l, nn.Linear)):
        nn.init.orthogonal_(layer.weight, out_gain if i == 2 else np.sqrt(2))
        nn.init.zeros_(layer.bias)
    return nn.Sequential(*layers)


class Actor(nn.Module):
    def __init__(self, obs_dim, n_team, n_actions, hidden):
        super().__init__()
        self.net = mlp(obs_dim + n_team, n_actions, hidden, 0.01)

    def forward(self, x):
        return self.net(x)


class Critic(nn.Module):
    def __init__(self, in_dim, hidden):
        super().__init__()
        self.net = mlp(in_dim, 1, hidden, 1.0)

    def forward(self, x):
        return self.net(x).squeeze(-1)


def actor_input(team_obs):
    """team_obs: (B, K, obs_dim) -> (B, K, obs_dim + K) z one-hot numeru agenta."""
    B, K, _ = team_obs.shape
    eye = np.broadcast_to(np.eye(K, dtype=np.float32), (B, K, K))
    return np.concatenate([team_obs, eye], axis=-1)


def critic_input(algo, team_obs, state):
    """IPPO: własna obserwacja + id; MAPPO: stan globalny (B, S) + id."""
    if algo == "ippo":
        return actor_input(team_obs)
    B, K, _ = team_obs.shape
    eye = np.broadcast_to(np.eye(K, dtype=np.float32), (B, K, K))
    return np.concatenate([np.broadcast_to(state[:, None, :], (B, K, state.shape[-1])), eye], -1)


# ----------------------------------------------------------------------------- zamrożona polityka

class TeamPolicy:
    """Wczytana z checkpointu polityka drużyny (tylko aktor) – do ewaluacji i jako przeciwnik.

    Checkpoint self-play zawiera obie drużyny – wtedy `team` wybiera, którą wczytać."""

    def __init__(self, ckpt_path, team=None):
        self.path = str(resolve_ckpt(ckpt_path))
        ck = torch.load(self.path, map_location="cpu", weights_only=False)
        cfg = load_config(ck["config"])
        nets = ck.get("teams") or {cfg.team: ck}      # etap 2: sieci na najwyższym poziomie
        team = team or cfg.team
        if team not in nets:
            raise ValueError(f"{self.path}: brak polityki drużyny {team} (jest: {', '.join(nets)})")
        net = nets[team]
        self.cfg = replace(cfg, team=team)
        self.team = self.cfg.team
        self.selfplay = cfg.team == "both"
        self.n_team, self.obs_dim = net["n_team"], net["obs_dim"]
        self.env_steps = ck["env_steps"]
        self.actor = Actor(self.obs_dim, self.n_team, net["n_actions"], self.cfg.hidden)
        self.actor.load_state_dict(net["actor"])
        self.actor.eval()

    @classmethod
    def from_actor(cls, actor, n_team, obs_dim):
        """Opakowanie bieżącego, trenowanego aktora – do ewaluacji okresowej."""
        pol = cls.__new__(cls)
        pol.actor, pol.n_team, pol.obs_dim = actor, n_team, obs_dim
        return pol

    @torch.no_grad()
    def act_batch(self, team_obs, greedy=False):
        logits = self.actor(torch.as_tensor(actor_input(team_obs)))
        if greedy:
            return logits.argmax(-1).numpy()
        return Categorical(logits=logits).sample().numpy()

    def as_policy_fn(self, greedy=False):
        """Funkcja w formacie tag_utils.run_episode: (env, agent, rng, obs) -> akcja."""

        @torch.no_grad()
        def fn(env, agent, rng, obs):
            idx = int(agent.rsplit("_", 1)[1])
            x = np.zeros((1, self.obs_dim + self.n_team), np.float32)
            x[0, :self.obs_dim] = obs
            x[0, self.obs_dim + idx] = 1.0
            logits = self.actor(torch.as_tensor(x))[0]
            if greedy:
                return int(logits.argmax())
            p = torch.softmax(logits, -1).numpy().astype(np.float64)
            return int(rng.choice(len(p), p=p / p.sum()))

        return fn


def frozen_policy(path, team, cfg: Config):
    """Zamrożona polityka drużyny `team`; konfiguracja środowiska musi być taka jak w treningu,
    bo liczba agentów czy obserwowalność zmieniają znaczenie wejść sieci."""
    pol = TeamPolicy(path, team)
    if pol.cfg.env_kwargs() != cfg.env_kwargs():
        raise ValueError(f"{path}: inna konfiguracja środowiska: {pol.cfg.env_kwargs()}")
    return pol


# ----------------------------------------------------------------------------- trener

class TeamLearner:
    """Sieci uczącej się drużyny: aktor, krytyk i ich wspólny optymalizator."""

    def __init__(self, cfg: Config, obs_dim, n_team, n_actions, critic_dim):
        self.obs_dim, self.K, self.n_actions = obs_dim, n_team, n_actions
        self.actor_dim, self.critic_dim = obs_dim + n_team, critic_dim
        self.actor = Actor(obs_dim, n_team, n_actions, cfg.hidden)
        self.critic = Critic(critic_dim, cfg.hidden)
        self.params = list(self.actor.parameters()) + list(self.critic.parameters())
        self.optim = torch.optim.Adam(self.params, lr=cfg.lr, eps=1e-5)

    def state(self):
        return dict(actor=self.actor.state_dict(), critic=self.critic.state_dict(),
                    optim=self.optim.state_dict(), n_team=self.K, obs_dim=self.obs_dim,
                    n_actions=self.n_actions)

    def load(self, saved, lr):
        self.actor.load_state_dict(saved["actor"])
        self.critic.load_state_dict(saved["critic"])
        self.optim.load_state_dict(saved["optim"])
        for g in self.optim.param_groups:
            g["lr"] = lr


class Trainer:
    def __init__(self, cfg: Config, resume_ckpt=None):
        self.cfg = cfg
        torch.set_num_threads(cfg.threads)
        self.run_dir = Path(cfg.run_dir)
        self.run_dir.mkdir(parents=True, exist_ok=True)

        self.envs = [make_env(**cfg.env_kwargs()) for _ in range(cfg.n_envs)]
        env0 = self.envs[0]
        self.agents = list(env0.possible_agents)
        self.names = {t: team_agents(self.agents, t) for t in TEAMS}
        self.n_actions = env0.action_space(self.agents[0]).n
        world = env0.unwrapped.world
        if cfg.critic_state == "world":
            self.state_dim = 4 * len(world.agents) + 2 * len(world.landmarks)
        else:
            self.state_dim = sum(env0.observation_space(a).shape[0] for a in self.agents)

        self.learners = {}
        for team in (TEAMS if cfg.team == "both" else (cfg.team,)):
            obs_dim = env0.observation_space(self.names[team][0]).shape[0]
            K = len(self.names[team])
            critic_dim = (obs_dim if cfg.algo == "ippo" else self.state_dim) + K
            self.learners[team] = TeamLearner(cfg, obs_dim, K, self.n_actions, critic_dim)

        # drużyna bez własnych sieci gra polityką stałą: None = losowa
        self.fixed = {}
        if cfg.team != "both":
            opp = other_team(cfg.team)
            self.fixed[opp] = None if cfg.opponent == "random" else frozen_policy(
                cfg.opponent, opp, cfg)
        self.refs = {team: frozen_policy(path, team, cfg)
                     for team, path in (("predator", cfg.ref_pred), ("prey", cfg.ref_prey)) if path}

        # pula przeciwników: past_envs[team] = środowiska, w których `team` gra wersją z puli
        self.pool = {team: [] for team in TEAMS}
        self.pool_actor = {team: Actor(lr.obs_dim, lr.K, self.n_actions, cfg.hidden)
                           for team, lr in self.learners.items()} if cfg.opponent_pool else {}
        n_past = round(cfg.n_envs * cfg.opponent_pool / 2)
        self.past_envs = {"prey": np.arange(cfg.n_envs - 2 * n_past, cfg.n_envs - n_past),
                          "predator": np.arange(cfg.n_envs - n_past, cfg.n_envs)}

        self.iteration, self.env_steps, self.resets = 0, 0, 0
        self.best_eval = -np.inf
        self.phase_team, self.phase_idx, self.phase_start = "predator", 0, 0
        self.phase_catch: list[float] = []
        self.rng = np.random.default_rng(cfg.seed)
        torch.manual_seed(cfg.seed)
        if resume_ckpt is None:
            for team, path in (("predator", cfg.init_pred), ("prey", cfg.init_prey)):
                if not path:
                    continue
                ck = torch.load(path, map_location="cpu", weights_only=False)
                init_cfg = load_config(ck["config"])
                # krytyk musi mieć to samo wejście: ten sam algorytm, stan globalny i środowisko
                if (init_cfg.algo, init_cfg.critic_state, init_cfg.env_kwargs()) != (
                        cfg.algo, cfg.critic_state, cfg.env_kwargs()):
                    raise ValueError(f"{path}: {init_cfg.algo}, critic_state="
                                     f"{init_cfg.critic_state}, {init_cfg.env_kwargs()} – nie pasuje "
                                     f"do treningu ({cfg.algo}, critic_state={cfg.critic_state})")
                net = (ck.get("teams") or {init_cfg.team: ck})[team]
                self.learners[team].actor.load_state_dict(net["actor"])
                self.learners[team].critic.load_state_dict(net["critic"])
                print(f"{team}: start z {path} ({ck['env_steps']:,} kroków treningu)")
        if resume_ckpt is not None:
            self._load(resume_ckpt)

        self.stop_requested = False
        signal.signal(signal.SIGINT, self._on_signal)
        signal.signal(signal.SIGTERM, self._on_signal)

    # ---------------------------------------------------------------- checkpointy
    def _state(self):
        return dict(config=asdict(self.cfg),
                    teams={team: learner.state() for team, learner in self.learners.items()},
                    iteration=self.iteration, env_steps=self.env_steps, resets=self.resets,
                    best_eval=self.best_eval,
                    phase=dict(team=self.phase_team, idx=self.phase_idx, start=self.phase_start,
                               catch=self.phase_catch),
                    pool=self.pool,
                    np_rng=self.rng.bit_generator.state, torch_rng=torch.get_rng_state())

    def save(self, name):
        tmp = self.run_dir / (name + ".tmp")
        torch.save(self._state(), tmp)
        tmp.replace(self.run_dir / name)

    def _load(self, path):
        ck = torch.load(path, map_location="cpu", weights_only=False)
        nets = ck.get("teams") or {self.cfg.team: ck}
        for team, learner in self.learners.items():
            learner.load(nets[team], self.cfg.lr)
        self.iteration, self.env_steps = ck["iteration"], ck["env_steps"]
        self.resets, self.best_eval = ck["resets"], ck["best_eval"]
        if "phase" in ck:
            ph = ck["phase"]
            self.phase_team, self.phase_idx, self.phase_start = ph["team"], ph["idx"], ph["start"]
            self.phase_catch = ph["catch"]
        self.pool = ck.get("pool", self.pool)
        self.rng.bit_generator.state = ck["np_rng"]
        torch.set_rng_state(ck["torch_rng"])
        # usuń z logów wiersze zapisane po tym checkpoincie (np. po twardym przerwaniu)
        for log, step_key in (("log.csv", "env_steps"), ("eval.csv", "env_steps"),
                              ("phases.csv", "end_steps")):
            p = self.run_dir / log
            if p.exists():
                with open(p) as f:
                    rows = list(csv.DictReader(f))
                if rows:
                    keep = [r for r in rows if int(r[step_key]) <= self.env_steps]
                    with open(p, "w", newline="") as f:
                        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
                        w.writeheader()
                        w.writerows(keep)
        print(f"wznowiono z {path}: iteracja {self.iteration}, {self.env_steps} kroków")

    def _on_signal(self, signum, frame):
        if self.stop_requested:          # drugi Ctrl+C – wyjdź od razu
            raise KeyboardInterrupt
        print("\nprzerwanie – zapisuję checkpoint po bieżącej iteracji (ponowny Ctrl+C = wyjście)",
              flush=True)
        self.stop_requested = True

    # ---------------------------------------------------------------- środowisko
    def _reset(self, i):
        obs, _ = self.envs[i].reset(seed=TRAIN_SEED0 + self.cfg.seed * 10_000_000 + self.resets)
        self.resets += 1
        return obs

    def _team_obs(self, obs_list, names):
        return np.stack([np.stack([o[a] for a in names]) for o in obs_list]).astype(np.float32)

    def _global_state(self, env, obs):
        if self.cfg.critic_state == "obs":
            return np.concatenate([obs[a] for a in self.agents]).astype(np.float32)
        world = env.unwrapped.world
        parts = [np.concatenate([a.state.p_pos, a.state.p_vel]) for a in world.agents]
        parts += [lm.state.p_pos for lm in world.landmarks]
        return np.concatenate(parts).astype(np.float32)

    @torch.no_grad()
    def _value(self, team, c_in):
        return self.learners[team].critic(torch.as_tensor(c_in)).numpy()

    # ---------------------------------------------------------------- zbieranie danych
    def collect(self, obs_list, state_list, running, finished, updating):
        """Rollout T kroków w N środowiskach; bufory (T, N, K, ...) dla drużyn z `updating`."""
        c, T, N = self.cfg, self.cfg.rollout_len, self.cfg.n_envs
        buf = {}
        for team in updating:
            learner = self.learners[team]
            buf[team] = {k: np.zeros((T, N, learner.K) + s, np.float32) for k, s in
                         [("a_in", (learner.actor_dim,)), ("c_in", (learner.critic_dim,)),
                          ("act", ()), ("logp", ()), ("val", ()), ("rew", ()), ("done", ()),
                          ("final_val", ())]}
        pred0 = self.names["predator"][0]
        for team, pool_actor in self.pool_actor.items():
            if self.pool[team]:
                pool_actor.load_state_dict(self.pool[team][self.rng.integers(len(self.pool[team]))])

        for t in range(T):
            states = np.stack(state_list)
            actions = [{} for _ in range(N)]
            for team, names in self.names.items():
                tobs = self._team_obs(obs_list, names)
                if team in self.learners:
                    a_in = actor_input(tobs)
                    with torch.no_grad():
                        dist = Categorical(logits=self.learners[team].actor(torch.as_tensor(a_in)))
                        act = dist.sample()
                        logp = dist.log_prob(act).numpy()
                    act = act.numpy()
                    if self.pool[team]:
                        past = self.past_envs[team]
                        with torch.no_grad():
                            past_logits = self.pool_actor[team](torch.as_tensor(a_in[past]))
                            act[past] = Categorical(logits=past_logits).sample().numpy()
                    if team in updating:
                        c_in = critic_input(c.algo, tobs, states)
                        b = buf[team]
                        b["a_in"][t], b["c_in"][t], b["act"][t], b["logp"][t] = a_in, c_in, act, logp
                        b["val"][t] = self._value(team, c_in)
                elif self.fixed[team] is None:
                    act = self.rng.integers(self.n_actions, size=(N, len(names)))
                else:
                    act = self.fixed[team].act_batch(tobs)
                for i in range(N):
                    actions[i].update({a: int(act[i, j]) for j, a in enumerate(names)})

            final_obs, final_states, final_idx = [], [], []
            for i, env in enumerate(self.envs):
                obs, rew, term, trunc, _ = env.step(actions[i])
                for team in updating:
                    r = np.array([rew[a] for a in self.names[team]], np.float32)
                    buf[team]["rew"][t, i] = r * c.reward_scale
                running["pred_ret"][i] += rew[pred0]
                running["prey_ret"][i] += sum(rew[a] for a in self.names["prey"])
                running["coll"][i] += rew[pred0] / 10.0           # adversary_0: 10 / kolizja
                if not env.agents:                                 # koniec epizodu
                    terminal = any(term.values())
                    for team in updating:
                        buf[team]["done"][t, i] = 1.0
                    if not terminal:                               # obcięcie czasem -> bootstrap
                        final_obs.append(obs)
                        final_states.append(self._global_state(env, obs))
                        final_idx.append(i)
                    for k in running:
                        finished[k].append(running[k][i])
                        running[k][i] = 0.0
                    obs = self._reset(i)
                obs_list[i] = obs
                state_list[i] = self._global_state(env, obs)
            if final_obs:
                for team in updating:
                    fc_in = critic_input(c.algo, self._team_obs(final_obs, self.names[team]),
                                         np.stack(final_states))
                    buf[team]["final_val"][t, final_idx] = self._value(team, fc_in)

        self.env_steps += T * N
        states = np.stack(state_list)
        for team in updating:
            b = buf[team]
            last_val = self._value(
                team, critic_input(c.algo, self._team_obs(obs_list, self.names[team]), states))

            # GAE(λ); na końcu epizodu wartość następnego stanu = V(stan końcowy) (0, gdy terminal)
            adv = np.zeros_like(b["rew"])
            gae = np.zeros_like(b["rew"][0])
            for t in reversed(range(T)):
                next_val = last_val if t == T - 1 else b["val"][t + 1]
                done = b["done"][t]
                next_val = np.where(done > 0, b["final_val"][t], next_val)
                delta = b["rew"][t] + c.gamma * next_val - b["val"][t]
                gae = delta + c.gamma * c.gae_lambda * (1.0 - done) * gae
                adv[t] = gae
            b["adv"], b["ret"] = adv, adv + b["val"]
            if self.pool[team]:
                own_envs = np.setdiff1d(np.arange(N), self.past_envs[team])
                buf[team] = {k: v[:, own_envs] for k, v in b.items()}
        return buf

    # ---------------------------------------------------------------- aktualizacja PPO
    def update(self, team, buf):
        c = self.cfg
        learner = self.learners[team]
        data = {k: torch.as_tensor(v.reshape((-1,) + v.shape[3:])) for k, v in buf.items()}
        n = data["act"].shape[0]
        mb = n // c.minibatches
        stats = {"pg_loss": [], "v_loss": [], "entropy": [], "approx_kl": [], "clipfrac": []}
        for _ in range(c.epochs):
            perm = torch.randperm(n)
            for s in range(0, n - mb + 1, mb):
                idx = perm[s:s + mb]
                dist = Categorical(logits=learner.actor(data["a_in"][idx]))
                logp = dist.log_prob(data["act"][idx].long())
                ratio = torch.exp(logp - data["logp"][idx])
                a = data["adv"][idx]
                a = (a - a.mean()) / (a.std() + 1e-8)
                pg = -torch.min(ratio * a, torch.clamp(ratio, 1 - c.clip, 1 + c.clip) * a).mean()
                v_loss = ((learner.critic(data["c_in"][idx]) - data["ret"][idx]) ** 2).mean()
                ent = dist.entropy().mean()
                loss = pg + c.vf_coef * v_loss - c.ent_coef * ent
                learner.optim.zero_grad()
                loss.backward()
                nn.utils.clip_grad_norm_(learner.params, c.max_grad_norm)
                learner.optim.step()
                with torch.no_grad():
                    stats["pg_loss"].append(pg.item())
                    stats["v_loss"].append(v_loss.item())
                    stats["entropy"].append(ent.item())
                    stats["approx_kl"].append(((ratio - 1) - torch.log(ratio)).mean().item())
                    stats["clipfrac"].append(((ratio - 1).abs() > c.clip).float().mean().item())
        out = {k: float(np.mean(v)) for k, v in stats.items()}
        y, v = data["ret"].numpy(), data["val"].numpy()
        out["explained_var"] = float(1 - np.var(y - v) / (np.var(y) + 1e-8))
        return out

    # ---------------------------------------------------------------- ewaluacja
    def evaluate(self, adv_fn, prey_fn, episodes):
        """Te same metryki i seedy co ewaluacja baseline'u (tag_utils.run_episode)."""
        env = make_env(**self.cfg.env_kwargs())
        rows = [run_episode(env, adv_fn, prey_fn, EVAL_SEED0 + i) for i in range(episodes)]
        env.close()
        return {k: float(np.nanmean([r[k] for r in rows])) if not all(
            np.isnan(r[k]) for r in rows) else float("nan") for k in rows[0]}

    # ---------------------------------------------------------------- pętla główna
    def _append_csv(self, name, row):
        p = self.run_dir / name
        new = not p.exists()
        with open(p, "a", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(row.keys()))
            if new:
                w.writeheader()
            w.writerow(row)

    def _do_eval(self, t_start):
        c = self.cfg
        fns = {team: TeamPolicy.from_actor(lr.actor, lr.K, lr.obs_dim).as_policy_fn()
               for team, lr in self.learners.items()}
        row = dict(iteration=self.iteration, env_steps=self.env_steps,
                   wall_s=round(time.time() - t_start, 1))
        if c.team != "both":
            opp = other_team(c.team)
            fns[opp] = random_policy if self.fixed[opp] is None else self.fixed[opp].as_policy_fn()
            m = self.evaluate(fns["predator"], fns["prey"], c.eval_episodes)
            row.update(m)
            score = m["adv_return"] if c.team == "predator" else m["prey_return"]
            if score > self.best_eval:
                self.best_eval = score
                self.save("best.pt")
            return row
        # w self-play wynik meczu obu drużyn nie mierzy postępu (zmieniają się obie),
        # dlatego także mecze ze stałymi przeciwnikami: losowym i zamrożonym z etapu 2
        matchups = {"h2h": (fns["predator"], fns["prey"]),
                    "pred_vs_random": (fns["predator"], random_policy),
                    "prey_vs_random": (random_policy, fns["prey"])}
        if "prey" in self.refs:
            matchups["pred_vs_ref"] = (fns["predator"], self.refs["prey"].as_policy_fn())
        if "predator" in self.refs:
            matchups["prey_vs_ref"] = (self.refs["predator"].as_policy_fn(), fns["prey"])
        for name, (adv_fn, prey_fn) in matchups.items():
            m = self.evaluate(adv_fn, prey_fn, c.eval_episodes)
            row.update({f"{name}_{k}": m[k] for k in EVAL_KEYS})
        return row

    def train(self):
        c = self.cfg
        (self.run_dir / "config.json").write_text(json.dumps(asdict(c), indent=2))
        obs_list = [self._reset(i) for i in range(c.n_envs)]
        state_list = [self._global_state(env, obs) for env, obs in zip(self.envs, obs_list)]
        running = {k: np.zeros(c.n_envs) for k in ("pred_ret", "prey_ret", "coll")}
        finished: dict[str, list[float]] = {k: [] for k in running}
        t_start = time.time()
        if self.iteration == 0:
            self._append_csv("eval.csv", self._do_eval(t_start))   # punkt startowy krzywej
        next_snapshot = (self.env_steps // c.snapshot_every + 1) * c.snapshot_every
        next_pool = (self.env_steps // c.pool_every + 1) * c.pool_every

        while self.env_steps < c.total_steps and not self.stop_requested:
            t0 = time.time()
            if c.team != "both":
                updating = (c.team,)
            elif c.schedule == "simultaneous":
                updating = TEAMS
            else:
                updating = (self.phase_team,)
            buf = self.collect(obs_list, state_list, running, finished, updating)
            stats = {team: self.update(team, buf[team]) for team in updating}
            self.iteration += 1
            coll = np.array(finished["coll"])
            pred_ret, prey_ret = np.mean(finished["pred_ret"]), np.mean(finished["prey_ret"])
            catch_rate = float((coll > 0).mean())
            row = dict(iteration=self.iteration, env_steps=self.env_steps,
                       wall_s=round(time.time() - t_start, 1))
            if c.team != "both":
                row.update(ep_return=float(pred_ret if c.team == "predator" else prey_ret),
                           collisions=float(coll.mean()), catch_rate=catch_rate, **stats[c.team])
            else:
                row.update(learning="+".join(updating), pred_return=float(pred_ret),
                           prey_return=float(prey_ret), collisions=float(coll.mean()),
                           catch_rate=catch_rate)
                for team in TEAMS:                 # stałe kolumny CSV; zamrożona drużyna -> puste
                    row.update({f"{team}_{k}": stats[team][k] if team in stats else ""
                                for k in STAT_KEYS})
            row["fps"] = round(c.rollout_len * c.n_envs / (time.time() - t0))
            if c.opponent_pool:
                row["pool_size"] = len(self.pool["predator"])
            for k in finished:
                finished[k] = []
            self._append_csv("log.csv", row)

            if c.team == "both" and c.schedule == "alternating":
                self.phase_catch = (self.phase_catch + [catch_rate])[-c.switch_window:]
                phase_steps = self.env_steps - self.phase_start
                recent_catch = float(np.mean(self.phase_catch))
                learner_wins = recent_catch if self.phase_team == "predator" else 1 - recent_catch
                reason = ""
                if c.switch_every:
                    reason = "steps" if phase_steps >= c.switch_every else ""
                elif phase_steps >= c.max_phase_steps:
                    reason = "max_steps"
                elif (phase_steps >= c.min_phase_steps and learner_wins >= c.switch_win
                      and len(self.phase_catch) == c.switch_window):
                    reason = "win_rate"
                if reason:
                    self._append_csv("phases.csv", dict(
                        phase=self.phase_idx, team=self.phase_team, start_steps=self.phase_start,
                        end_steps=self.env_steps, reason=reason, catch_rate=round(recent_catch, 4)))
                    self.save(f"phase_{self.phase_idx:03d}.pt")
                    print(f"[{self.run_dir.name}] faza {self.phase_idx} ({self.phase_team}) "
                          f"zakończona po {phase_steps:,} krokach ({reason}, złapania "
                          f"{100 * recent_catch:.0f}%)", flush=True)
                    self.phase_team = other_team(self.phase_team)
                    self.phase_idx += 1
                    self.phase_start = self.env_steps
                    self.phase_catch = []

            if self.iteration % c.eval_every == 0:
                m = self._do_eval(t_start)
                self._append_csv("eval.csv", m)
                head = f"[{self.run_dir.name}] it {self.iteration:5d}  kroki {self.env_steps:>11,}"
                if c.team != "both":
                    print(f"{head}  ret {row['ep_return']:7.2f}  kolizje/ep {row['collisions']:5.2f}  "
                          f"| eval: kolizje/ep {m['collisions']:5.2f}  złapania "
                          f"{100 * m['caught']:5.1f}%  | {row['fps']} kroków/s", flush=True)
                else:
                    refs = "".join(f"  {k}: {m[k + '_collisions']:5.2f}"
                                   for k in ("pred_vs_ref", "prey_vs_ref") if k + "_collisions" in m)
                    print(f"{head}  uczy się: {row['learning']:13s} kolizje/ep "
                          f"{row['collisions']:5.2f}  | eval h2h: {m['h2h_collisions']:5.2f} "
                          f"({100 * m['h2h_caught']:4.1f}%)  pred_vs_random: "
                          f"{m['pred_vs_random_collisions']:5.2f}{refs}  | {row['fps']} kroków/s",
                          flush=True)
            if self.iteration % c.save_every == 0:
                self.save("latest.pt")
            if self.env_steps >= next_snapshot:
                self.save(f"ckpt_{next_snapshot // 1000}k.pt")
                next_snapshot += c.snapshot_every
            if c.opponent_pool and self.env_steps >= next_pool:
                for team, learner in self.learners.items():
                    self.pool[team].append({k: v.clone()
                                            for k, v in learner.actor.state_dict().items()})
                next_pool += c.pool_every

        self.save("latest.pt")
        if self.env_steps >= c.total_steps:
            if self.iteration % c.eval_every:
                self._append_csv("eval.csv", self._do_eval(t_start))
            self.save("final.pt")
            print(f"[{self.run_dir.name}] koniec: {self.env_steps:,} kroków, "
                  f"{time.time() - t_start:.0f} s -> {self.run_dir / 'final.pt'}", flush=True)
        else:
            print(f"[{self.run_dir.name}] zatrzymano po {self.env_steps:,} krokach; wznów: "
                  f"python ppo.py --resume {self.run_dir}", flush=True)


# ----------------------------------------------------------------------------- CLI

def schedule_label(cfg: Config):
    """Harmonogram self-play: sim | alt<N>k (zmiana co N tys. kroków) | altwin (wg wygranych)."""
    if cfg.schedule == "simultaneous":
        return f"simpool{round(100 * cfg.opponent_pool)}" if cfg.opponent_pool else "sim"
    return f"alt{cfg.switch_every // 1000}k" if cfg.switch_every else "altwin"


def default_run_name(cfg: Config):
    env = f"adv{cfg.num_adversaries}_spd{cfg.prey_speed}"
    if cfg.num_agent_neighbors:
        env += f"_po{cfg.num_agent_neighbors}"
    if cfg.num_landmark_neighbors:
        env += f"_lm{cfg.num_landmark_neighbors}"
    if cfg.num_good != 1:
        env += f"_good{cfg.num_good}"
    if cfg.num_obstacles != 2:
        env += f"_obs{cfg.num_obstacles}"
    if cfg.frame_stack > 1:
        env += f"_fs{cfg.frame_stack}"
    if cfg.init_pred or cfg.init_prey:
        env += "_init"
    if cfg.team == "both":
        return f"selfplay_{schedule_label(cfg)}_{cfg.algo}_{env}_s{cfg.seed}"
    if cfg.team == "predator":
        opp = "" if cfg.opponent == "random" else "_vs-" + Path(cfg.opponent).parent.name
    else:
        opp = "_vs-random" if cfg.opponent == "random" else \
            "_vs-" + resolve_ckpt(cfg.opponent).parent.name
    return f"{cfg.team}_{cfg.algo}_{env}{opp}_s{cfg.seed}"


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--resume", help="katalog runu (wznawia z latest.pt) lub plik .pt")
    for f in fields(Config):
        flag = "--" + f.name.replace("_", "-")
        typ = type(f.default)
        if typ is int:
            typ = lambda s: int(float(s))      # pozwala pisać 3e6
        ap.add_argument(flag, type=typ, default=None,
                        help=f"(domyślnie: {f.default})")
    args = ap.parse_args()
    given = {f.name: getattr(args, f.name) for f in fields(Config)
             if getattr(args, f.name) is not None}

    if args.resume:
        p = Path(args.resume)
        ckpt = p / "latest.pt" if p.is_dir() else p
        cfg = load_config(torch.load(ckpt, map_location="cpu", weights_only=False)["config"])
        for k, v in given.items():            # przy wznowieniu można zmienić tylko te pola
            if k in RESUMABLE_OVERRIDES:
                setattr(cfg, k, v)
            elif getattr(cfg, k) != v:
                print(f"uwaga: przy --resume ignoruję --{k.replace('_', '-')} "
                      f"(zostaje {getattr(cfg, k)})")
        Trainer(cfg, resume_ckpt=ckpt).train()
        return

    cfg = Config(**given)
    if cfg.team not in ("predator", "prey", "both") or cfg.algo not in ("ippo", "mappo"):
        ap.error("--team predator|prey|both, --algo ippo|mappo")
    if cfg.schedule not in ("simultaneous", "alternating") or cfg.critic_state not in ("world",
                                                                                        "obs"):
        ap.error("--schedule simultaneous|alternating, --critic-state world|obs")
    if cfg.opponent_pool and (cfg.team != "both" or cfg.schedule != "simultaneous"):
        ap.error("--opponent-pool działa tylko w self-play równoczesnym")
    if cfg.team == "both" and cfg.opponent != "random":
        ap.error("w self-play przeciwnikiem jest druga ucząca się drużyna; stałych przeciwników "
                 "do ewaluacji okresowej podaj przez --ref-pred / --ref-prey")
    cfg.ref_pred = str(resolve_ckpt(cfg.ref_pred)) if cfg.ref_pred else ""
    cfg.ref_prey = str(resolve_ckpt(cfg.ref_prey)) if cfg.ref_prey else ""
    learning_teams = TEAMS if cfg.team == "both" else (cfg.team,)
    for team, key in (("predator", "init_pred"), ("prey", "init_prey")):
        if not getattr(cfg, key):
            continue
        if team not in learning_teams:
            ap.error(f"--{key.replace('_', '-')}: drużyna {team} nie uczy się w tym treningu")
        setattr(cfg, key, str(resolve_ckpt(getattr(cfg, key))))
        # modele etapu 2 mają krytyka MAPPO na konkatenacji obserwacji – domyślnie przejmujemy to
        if "critic_state" not in given:
            cfg.critic_state = load_config(torch.load(getattr(cfg, key), map_location="cpu",
                                                      weights_only=False)["config"]).critic_state
    if cfg.opponent != "random":
        cfg.opponent = str(resolve_ckpt(cfg.opponent))
        # konfiguracja środowiska domyślnie taka jak u zamrożonego przeciwnika
        oc = load_config(torch.load(cfg.opponent, map_location="cpu", weights_only=False)["config"])
        for k in ENV_KEYS:
            if k not in given:
                setattr(cfg, k, getattr(oc, k))
    if not cfg.run_dir:
        cfg.run_dir = str(Path("runs") / default_run_name(cfg))
    if (Path(cfg.run_dir) / "latest.pt").exists():
        ap.error(f"{cfg.run_dir} już istnieje – użyj --resume {cfg.run_dir} albo innego --run-dir")
    print(f"trening -> {cfg.run_dir}")
    Trainer(cfg).train()


if __name__ == "__main__":
    main()
