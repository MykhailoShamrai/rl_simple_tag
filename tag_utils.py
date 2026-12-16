"""Wspólne narzędzia dla środowiska MPE2 simple_tag: tworzenie środowiska,
polityki bazowe (losowa, heurystyczna) oraz uruchamianie epizodu z metrykami."""

from __future__ import annotations

from collections import deque

import gymnasium
import numpy as np
from mpe2 import simple_tag_v3

# Akcje dyskretne: 0 = brak, 1 = lewo (-x), 2 = prawo (+x), 3 = dół (-y), 4 = góra (+y)
NOOP, LEFT, RIGHT, DOWN, UP = range(5)


def make_env(render_mode=None, prey_speed=1.0, num_agent_neighbors=0, num_landmark_neighbors=0,
             frame_stack=1, **kwargs):
    """Tworzy środowisko simple_tag w wersji Parallel API.

    `prey_speed` skaluje max_speed (1.3) i accel (4.0) ofiar. Robimy to ręcznie, bo w mpe2 1.1.1
    tryb `curriculum=True` jest zepsuty: BaseScenario definiuje property `curriculum_stage`
    z pustym setterem, więc set_curriculum_stage() nic nie zmienia i ofiara ma zawsze 50% prędkości.

    `num_agent_neighbors` / `num_landmark_neighbors` = k > 0: częściowa obserwowalność – agent widzi
    tylko k najbliższych agentów / przeszkód; 0 = pełna obserwowalność (None w mpe2).

    `frame_stack` = n > 1: pamięć agenta – obserwacja to n ostatnich obserwacji (zob. FrameStack).
    """
    env = simple_tag_v3.parallel_env(render_mode=render_mode,
                                     num_agent_neighbors=num_agent_neighbors or None,
                                     num_landmark_neighbors=num_landmark_neighbors or None,
                                     **kwargs)
    for a in env.unwrapped.world.agents:
        if not a.adversary:
            a.max_speed *= prey_speed
            a.accel *= prey_speed
    return FrameStack(env, frame_stack) if frame_stack > 1 else env


class FrameStack:
    """Pamięć agenta: obserwacja = sklejone n ostatnich obserwacji, najstarsza pierwsza.

    Agent dostaje tylko to, co sam widział wcześniej – środowisko i jego informacje są bez zmian.
    Na początku epizodu historia to n kopii pierwszej obserwacji. Pozostałe atrybuty (agents,
    unwrapped, render, ...) przechodzą do opakowanego środowiska."""

    def __init__(self, env, n):
        self.env, self.n = env, n
        self.history = {}

    def __getattr__(self, name):
        return getattr(self.env, name)

    def observation_space(self, agent):
        space = self.env.observation_space(agent)
        return gymnasium.spaces.Box(np.tile(space.low, self.n), np.tile(space.high, self.n),
                                    dtype=space.dtype)

    def reset(self, seed=None, options=None):
        obs, infos = self.env.reset(seed=seed, options=options)
        self.history = {a: deque([o] * self.n, maxlen=self.n) for a, o in obs.items()}
        return {a: np.concatenate(self.history[a]) for a in obs}, infos

    def step(self, actions):
        obs, rew, term, trunc, infos = self.env.step(actions)
        for a, o in obs.items():
            self.history[a].append(o)
        return {a: np.concatenate(self.history[a]) for a in obs}, rew, term, trunc, infos


def _move_towards(delta: np.ndarray) -> int:
    """Dyskretna akcja przybliżająca do wektora `delta` (wzdłuż dominującej osi)."""
    if abs(delta[0]) >= abs(delta[1]):
        return RIGHT if delta[0] > 0 else LEFT
    return UP if delta[1] > 0 else DOWN


def random_policy(env, agent, rng, obs=None):
    return int(rng.integers(env.action_space(agent).n))


def greedy_chase_policy(env, agent, rng, obs=None):
    """Heurystyka drapieżnika: biegnij prosto do najbliższej ofiary."""
    world = env.unwrapped.world
    me = next(a for a in world.agents if a.name == agent)
    prey = [a for a in world.agents if not a.adversary]
    target = min(prey, key=lambda p: np.linalg.norm(p.state.p_pos - me.state.p_pos))
    return _move_towards(target.state.p_pos - me.state.p_pos)


def flee_policy(env, agent, rng, obs=None):
    """Heurystyka ofiary: uciekaj od najbliższego drapieżnika, ale nie wychodź poza obszar."""
    world = env.unwrapped.world
    me = next(a for a in world.agents if a.name == agent)
    advs = [a for a in world.agents if a.adversary]
    nearest = min(advs, key=lambda a: np.linalg.norm(a.state.p_pos - me.state.p_pos))
    away = me.state.p_pos - nearest.state.p_pos
    # przy krawędzi dodaj składową ciągnącą do środka (kara za wyjście poza |x| > 0.9)
    away = away - np.where(np.abs(me.state.p_pos) > 0.8, me.state.p_pos * 2.0, 0.0)
    return _move_towards(away)


POLICIES = {
    "random": random_policy,
    "greedy": greedy_chase_policy,
    "flee": flee_policy,
}


def run_episode(env, adv_policy, prey_policy, seed, frames=None, coll_trace=None, positions=None):
    """Rozgrywa jeden epizod i zwraca słownik metryk.

    Polityka to funkcja `policy(env, agent, rng, obs) -> akcja`, gdzie `obs` to obserwacja agenta
    (polityki bazowe jej nie używają, wyuczone – tak, zob. `ppo.TeamPolicy.as_policy_fn`).

    Jeśli podano listę `frames`, dopisywane są do niej klatki renderu; jeśli `coll_trace`,
    to skumulowana liczba kolizji po każdej klatce (do podpisów w filmie); jeśli `positions`,
    to po każdym kroku krotka (pozycje drapieżników (P, 2), pozycje ofiar (G, 2), prędkości
    ofiar (G, 2), kontakty (P, G)) – do analizy strategii.

    Metryki:
      adv_return      – zwrot drużyny drapieżników (nagroda wspólna, liczona dla jednego adwersarza)
      prey_return     – suma zwrotów ofiar
      collisions      – liczba par (drapieżnik, ofiara) w kolizji, zsumowana po krokach
      caught_steps    – liczba kroków, w których co najmniej jedna ofiara była dotykana
      first_catch     – krok pierwszego złapania (NaN, gdy brak)
      caught          – 1, jeśli w epizodzie doszło do złapania
      boundary_pen    – kara ofiar za wychodzenie poza obszar (dodatnia wartość)
      out_steps       – liczba kroków ofiar poza planszą (|x| lub |y| > 1), zsumowana po ofiarach
      mean_min_dist   – średni dystans ofiara–najbliższy drapieżnik
    """
    rng = np.random.default_rng(seed)
    obs, _ = env.reset(seed=seed)
    scen, world = env.unwrapped.scenario, env.unwrapped.world
    advs = [a for a in world.agents if a.adversary]
    prey = [a for a in world.agents if not a.adversary]
    adv_name = advs[0].name

    m = dict(adv_return=0.0, prey_return=0.0, collisions=0, caught_steps=0,
             first_catch=np.nan, boundary_pen=0.0, out_steps=0, dist_sum=0.0, steps=0)
    if frames is not None:
        frames.append(env.render())
    if coll_trace is not None:
        coll_trace.append(0)

    while env.agents:
        actions = {
            a: (adv_policy if a.startswith("adversary") else prey_policy)(env, a, rng, obs[a])
            for a in env.agents
        }
        obs, rew, term, trunc, _ = env.step(actions)
        m["steps"] += 1
        m["adv_return"] += rew[adv_name]
        m["prey_return"] += sum(rew[p.name] for p in prey)

        n_coll = sum(scen.is_collision(p, a) for p in prey for a in advs)
        m["collisions"] += n_coll
        if n_coll:
            m["caught_steps"] += 1
            if np.isnan(m["first_catch"]):
                m["first_catch"] = m["steps"]
        # kara brzegowa = nagroda ofiary bez części za kolizje
        for p in prey:
            coll_pen = 10 * sum(scen.is_collision(a, p) for a in advs)
            m["boundary_pen"] += -(rew[p.name] + coll_pen)
            m["out_steps"] += int(np.any(np.abs(p.state.p_pos) > 1.0))
            m["dist_sum"] += min(np.linalg.norm(p.state.p_pos - a.state.p_pos) for a in advs)
        if frames is not None:
            frames.append(env.render())
        if coll_trace is not None:
            coll_trace.append(m["collisions"])
        if positions is not None:
            positions.append((np.array([a.state.p_pos for a in advs]),
                              np.array([p.state.p_pos for p in prey]),
                              np.array([p.state.p_vel for p in prey]),
                              np.array([[scen.is_collision(a, p) for p in prey] for a in advs])))

    m["caught"] = int(m["collisions"] > 0)
    m["mean_min_dist"] = m.pop("dist_sum") / (m["steps"] * len(prey))
    return m
