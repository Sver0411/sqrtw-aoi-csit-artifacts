#!/usr/bin/env python3
"""Reproduce the four AoI scheduling experiments with Python's standard library and a C++17 compiler."""

import argparse
from fractions import Fraction
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import platform
import random
import shlex
import statistics
import subprocess
import sys
import tempfile
import time

# Keep command runs from writing path-bearing bytecode into the artifact.
sys.dont_write_bytecode = True

from aoi_model import (compress, contest_certificate, contest_runs, middle_range_example,
                       offline_cost, policy_cost, upper_range_example)

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"

SKEWS = (1, 2, 4, 10, 50, 100, 1000, 10000)
POLICIES = ("RR-CSIT", "MA-CSIT", "Linear", "Max-Weight-CSIT", "Reliability-CSIT",
            "SqrtW-MA-CSIT", "SqrtW-WF", "No-CSIT Greedy")
FULL = POLICIES[:-1]
FOCUS = ("MA-CSIT", "Linear", "SqrtW-MA-CSIT", "SqrtW-WF")
DET_LIMIT = 3 + 2 * math.sqrt(2)
WF_LIMIT = 2 + math.sqrt(3)
PAIR_LIMIT = (4 + math.sqrt(7)) / 3
T = 10_000
TRIALS = 20
MASTER = 20261201


class Waterfill:
    __slots__ = ("mean", "roots", "rng", "age")

    def __init__(self, roots, seed, sample=False):
        self.roots = roots
        self.mean = [1.0] * len(roots)
        self.rng = random.Random(seed) if sample else None
        self.age = [1] * len(roots) if sample else None

    def choose(self, good):
        if len(good) <= 1:
            if not good:
                return -1
            self.mean[good[0]] = 0.0
            return good[0]
        ranks = sorted(((self.roots[i] * self.mean[i], i) for i in good),
                       key=lambda row: (-row[0], row[1]))
        inverse = 1.0 / ranks[0][0]
        level = 0.0
        active = 1
        while active < len(ranks) and ranks[active][0] > level:
            inverse += 1.0 / ranks[active][0]
            level = active / inverse
            active += 1
        chosen = -1
        draw = self.rng.random() if self.rng else 0.0
        for rank in range(active):
            v, i = ranks[rank]
            mass = max(0.0, 1.0 - level / v)
            if chosen < 0 and (draw < mass or rank + 1 == active):
                chosen = i
            draw -= mass
            self.mean[i] = level / self.roots[i]
        return chosen

    def expected_cost(self, runs, weights):
        terms = []
        for mask, length in runs:
            good = [i for i in range(len(weights)) if mask & (1 << i)]
            if len(good) <= 1:
                selected = good[0] if good else -1
                added = length * (length - 1) // 2
                terms.append(math.fsum(w * (length if i == selected else
                                           length * (m + 1.0) + added)
                                       for i, (m, w) in enumerate(zip(self.mean, weights))))
                for i in range(len(weights)):
                    self.mean[i] = 1.0 if i == selected else self.mean[i] + length
                continue
            for _ in range(length):
                self.choose(good)
                for i in range(len(weights)):
                    self.mean[i] += 1.0
                terms.append(math.fsum(w * m for w, m in zip(weights, self.mean)))
        return math.fsum(terms)

    def step(self, good):
        selected = self.choose(good)
        for i in range(len(self.mean)):
            self.mean[i] += 1.0
            self.age[i] = 1 if i == selected else self.age[i] + 1
        return selected


def deterministic_linear_bound(w):
    if w <= 4 / 3:
        return 2.0
    if w <= (3 + math.sqrt(5)) / 2:
        return (2 + math.sqrt(3 - 1 / w)) / (1 + 1 / w)
    return 1 + math.sqrt(w)


def digest(value):
    return sha256(json.dumps(value, separators=(",", ":")).encode()).hexdigest()


def execute(*args, cwd=ROOT, input_text=None):
    return subprocess.run(args, cwd=cwd, input=input_text, check=True, text=True,
                          capture_output=True, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}).stdout


def compile_cpp(compiler, source, binary):
    execute(*compiler, "-std=c++17", "-O3", "-Wall", "-Wextra", "-Wpedantic",
            str(source), "-o", str(binary))


def paired_burst(period=1_000_000, count=160):
    age = [1, 1]
    runs = []
    for _ in range(count):
        chosen = 0 if age[0] >= age[1] else 1
        runs.extend(((3, 1), (1 << chosen, 1), (0, period - 2)))
        age = [period - 1 if i == chosen else value + period for i, value in enumerate(age)]
    return runs


def skew_word(w):
    if w == 1:
        return paired_burst(), None
    if w == 2:
        times, finish = middle_range_example(Fraction(w), 42, 10**14)
    else:
        count = 1500 if w == 10000 else max(42, math.ceil(15 * math.sqrt(w)))
        times, finish = upper_range_example(Fraction(w), count, 10**10)
    weight = Fraction(w)
    return contest_runs(weight, times, finish), contest_certificate(weight, times, finish)


def geometric_weights(n, w):
    return tuple(round(1000 * w**(i / (n - 1))) for i in range(n))


def stress_eight():
    word = []
    for block in range(20):
        word.extend(1 << i for i in range(8))
        for i in range(4):
            left, right = (i + block) % 4, 7 - (i + block) % 4
            word.extend((0,) * (2 + 2 * i))
            word.extend(((1 << left) | (1 << right), 1 << (right if block % 2 else left)))
        for k in range(20 + block % 5):
            target = k % 4 + (4 if block % 2 else 0)
            word.append(1 << target if k % 3 else 0)
    return compress(word)


def exact_row(runs, weights, *, rich=False):
    opt = offline_cost(runs, weights)
    scores = {"MA-CSIT": "age", "Linear": "linear", "SqrtW-MA-CSIT": "sqrt"}
    costs = {name: policy_cost(runs, weights, policy) for name, policy in scores.items()}
    if rich:
        ages = [1] * len(weights)
        rr_pointer, rr_cost, mw_cost, rel_cost = 0, 0, 0, 0
        rr_ages, mw_ages, rel_ages = ages[:], ages[:], ages[:]
        probs = finite_probabilities(len(weights))
        for mask, length in runs:
            good = [i for i in range(len(weights)) if mask & (1 << i)]
            for _ in range(length):
                actions = (
                    min(good, key=lambda i: (i - rr_pointer) % len(weights), default=-1),
                    max(good, key=lambda i: weights[i] * mw_ages[i] * (mw_ages[i] + 2), default=-1),
                    max(good, key=lambda i: weights[i] * rel_ages[i]**2 / probs[i], default=-1),
                )
                if actions[0] >= 0:
                    rr_pointer = (actions[0] + 1) % len(weights)
                for state, choice in zip((rr_ages, mw_ages, rel_ages), actions):
                    for i in range(len(state)):
                        state[i] = 1 if i == choice else state[i] + 1
                rr_cost += sum(w * h for w, h in zip(weights, rr_ages))
                mw_cost += sum(w * h for w, h in zip(weights, mw_ages))
                rel_cost += sum(w * h for w, h in zip(weights, rel_ages))
        costs.update({"RR-CSIT": rr_cost, "Max-Weight-CSIT": mw_cost, "Reliability-CSIT": rel_cost})
    costs["SqrtW-WF"] = Waterfill(tuple(map(math.sqrt, weights)), 0).expected_cost(runs, weights)
    assert all(value >= opt for value in costs.values())
    n, horizon = len(weights), sum(length for _, length in runs)
    has_pair_bound = max(mask.bit_count() for mask, _ in runs) <= 2
    assert costs["SqrtW-MA-CSIT"] / opt <= (2 if n == 2 else DET_LIMIT)
    assert costs["SqrtW-WF"] / opt <= (PAIR_LIMIT if has_pair_bound else WF_LIMIT)
    return {"N": n, "T": horizon, "weights": weights, "mask_runs_sha256": digest(runs),
            "max_good": max(mask.bit_count() for mask, _ in runs),
            "opt": opt, "policy_cost": costs, "ratio": {name: value / opt for name, value in costs.items()},
            "exact_ratio": {name: str(Fraction(value, opt)) for name, value in costs.items() if isinstance(value, int)},
            "weighted_aoi_per_slot": {name: value / horizon for name, value in {**costs, "Offline OPT": opt}.items()}}


def pad_two_user_stress(two, weights):
    # Core opportunities occur at 7t. Dummy j is offered alone at every slot 7t+j.
    # Thus the core's Q scales by 49, and the dummy costs are exact and forced.
    horizon = 7 * (two["T"] + 1) - 1
    dummy = sum(w * (j*j + two["T"] * 49 + (7-j)**2 + horizon - 1) // 2
                for j, w in enumerate(weights[2:], 1))
    assert weights[:2] == (1000 * two["weights"][0], 1000 * two["weights"][1])
    correction = (49 * (two["T"] - 1) - (horizon - 1)) * sum(weights[:2]) // 2
    lift = lambda c: 49 * 1000 * c - correction + dummy
    opt = lift(two["opt"])
    costs = {name: lift(value) for name, value in two["policy_cost"].items()}
    return {"N": 8, "T": horizon, "weights": weights, "opt": opt, "policy_cost": costs,
            "ratio": {name: value / opt for name, value in costs.items()},
            "exact_ratio": {name: str(Fraction(value, opt)) for name, value in costs.items() if isinstance(value, int)},
            "weighted_aoi_per_slot": {name: value / horizon for name, value in {**costs, "Offline OPT": opt}.items()},
            "max_good": 2, "core_stride": 7, "core_mask_runs_sha256": two["mask_runs_sha256"]}


def skew_suite():
    rows = []
    for w in SKEWS:
        runs, proof = skew_word(w)
        two = exact_row(runs, (w, 1))
        if proof:
            assert (two["policy_cost"]["Linear"], two["opt"]) == (proof["post"]["online"], proof["post"]["opt"])
        assert 0 <= deterministic_linear_bound(w) - two["ratio"]["Linear"] < 0.02
        padded = pad_two_user_stress(two, (w*1000, 1000, *geometric_weights(8,w)[1:-1]))
        assert padded["ratio"]["SqrtW-MA-CSIT"] <= 2 and padded["ratio"]["SqrtW-WF"] <= PAIR_LIMIT
        rows.append({"W": w, "linear_supremum_N2": deterministic_linear_bound(w),
                     "linear_integer_certificate": proof, "two": two,
                     "eight": exact_row(stress_eight(), geometric_weights(8, w)), "eight_padded": padded})
    return rows


def finite_probabilities(n):
    # Permute the probability ranks so their order differs from the weight order.
    return tuple(0.15 + 0.8 * (((n - 1) * i + n // 3) % n) / (n - 1) for i in range(n))


def stationary_lower_bound(weights, probs, t):
    # Jensen over at most S_i+1 gaps with total length t+1, then over the channel.
    # Relax multi-user success constraints to marginal caps and a population cap.
    cap = 1 - math.prod(1 - p for p in probs)
    upper = [t * p + 1 for p in probs]
    budget = t * cap + len(probs)
    lo, hi = 0.0, max(v / math.sqrt(w) for v, w in zip(upper, weights))
    for _ in range(80):
        mid = (lo + hi) / 2
        if sum(min(v, max(1, mid * math.sqrt(w))) for v, w in zip(upper, weights)) > budget:
            hi = mid
        else:
            lo = mid
    gaps = [min(v, max(1, lo * math.sqrt(w))) for v, w in zip(upper, weights)]
    return ((t + 1)**2 * sum(w / x for w, x in zip(weights, gaps)) + (t - 1) * sum(weights)) / (2 * t)


def statistics_for(values):
    values = tuple(values)
    mean = statistics.mean(values)
    error = 2.093024054 * statistics.stdev(values) / math.sqrt(len(values))
    return {"mean": mean, "ci95": [mean - error, mean + error], "min": min(values), "max": max(values)}


def wireless_suite(binary):
    scenarios = []
    for n in (4, 10, 20, 50):
        scenarios.append((0, n, 16, False, "stationary"))
    for n in (5, 10, 20, 50):
        for w in (100, 1000):
            scenarios.extend(((0, n, w, False, "matched_stationary"), (1, n, w, False, "GE")))
    for n in (5, 10, 20, 50):
        for w in (100, 1000):
            scenarios.extend((2, n, w, high, "jam_high" if high else "jam_low") for high in (False, True))
    payload, metadata = [], []
    rng = random.Random(MASTER)
    channel_seeds = [rng.getrandbits(64) for _ in range(TRIALS)]
    policy_seeds = [rng.getrandbits(64) for _ in range(TRIALS)]
    for mode, n, w, target, family in scenarios:
        rows = []
        weights = [value / 1000 for value in geometric_weights(n, w)]
        probs = finite_probabilities(n)
        for j, (seed, policy_seed) in enumerate(zip(channel_seeds, policy_seeds)):
            payload.append(" ".join(map(str, (len(payload), n, T, mode, int(target), seed, policy_seed, *weights, *probs))))
            rows.append({"trial": j, "channel_seed": seed, "policy_seed": policy_seed})
        metadata.append({"family": family, "N": n, "W": w, "T": T, "weights": weights,
                         "probabilities": probs, "replicates": rows})
    raw = execute(str(binary), input_text="\n".join(payload) + "\n").splitlines()
    assert len(raw) == len(payload)
    for i, line in enumerate(raw):
        fields = line.split()
        assert int(fields[0]) == i and len(fields) == 4 + 4 * len(POLICIES)
        row = metadata[i // TRIALS]["replicates"][i % TRIALS]
        row.update(mask_checksum_fnv1a64=f"{int(fields[1]):016x}", total_good=int(fields[2]),
                   empty_slots=int(fields[3]), metrics={})
        for j, name in enumerate(POLICIES):
            m, realized, p99, network_p99 = fields[4+4*j:8+4*j]
            row["metrics"][name] = dict(weighted_aoi=float(m), realized_weighted_aoi=float(realized),
                                        weighted_user_slot_p99=int(p99), network_weighted_p99=float(network_p99))
    for panel in metadata:
        panel["L_B"] = stationary_lower_bound(panel["weights"], panel["probabilities"], T) if "stationary" in panel["family"] else None
        panel["metrics"] = {}
        rows = panel["replicates"]
        for name in POLICIES:
            m = {key: statistics_for(row["metrics"][name][key] for row in rows)
                 for key in rows[0]["metrics"][name]}
            if panel["L_B"] is not None:
                m["ratio_L_B"] = statistics_for(row["metrics"][name]["weighted_aoi"] / panel["L_B"] for row in rows)
            m["relative_change_vs_mw_percent"] = statistics_for(
                100 * (row["metrics"][name]["weighted_aoi"] / row["metrics"]["Max-Weight-CSIT"]["weighted_aoi"] - 1)
                for row in rows)
            panel["metrics"][name] = m
    return metadata


def tail_word(horizon, n, seed, target_high):
    rng = random.Random(seed)
    word = []
    for block in range(0, horizon, 20):
        order = list(range(n))
        rng.shuffle(order)
        word.extend(1 << i for i in order)
        for _ in range(3):
            options = rng.sample(range(n), 3)
            word.append(sum(1 << i for i in options))
        quartile = (n + 3) // 4
        survivors = range(n-quartile) if target_high else range(quartile, n)
        for i in range(20 - n - 3):
            if i < 5 + block // 40:
                word.append(0)
            else:
                active = rng.sample(survivors, 2 if rng.random() < 0.2 else 1)
                word.append(sum(1 << j for j in active))
    return compress(word)


def tail_suite():
    cells = []
    for w in SKEWS:
        for horizon in (40, 80, 120):
            rows = []
            for target in (False, True):
                for trial in range(4):
                    seed = MASTER + 2000 * horizon + trial
                    trace = tail_word(horizon, 5, seed, target)
                    rows.append({**exact_row(trace, geometric_weights(5, w), rich=True),
                                 "target": "high" if target else "low", "seed": seed,
                                 "mask_runs": trace})
            cells.append({"W": w, "T": horizon, "rows": rows, "maximum_ratio":
                          {name: max(row["ratio"][name] for row in rows) for name in FULL},
                          "mean_aoi_normalized":
                          {name: statistics.mean(row["weighted_aoi_per_slot"][name] / sum(row["weights"])
                                                 for row in rows) for name in (*FULL, "Offline OPT")}})
    return cells


def python_runtime():
    rows = []
    for n in (2**i for i in range(11) if i):
        roots = tuple(math.sqrt(1 + i % 13) for i in range(n))
        for dense in (False, True):
            rng = random.Random(MASTER)
            traces = [tuple(i for i in range(n) if rng.random() < (1 if dense else 0.55))
                      for _ in range(256)]
            for name in ("SqrtW-MA-CSIT", "SqrtW-WF"):
                samples = []
                for rep in range(5):
                    ages = [1] * n
                    if name == "SqrtW-WF":
                        state = Waterfill(roots, 992872 + rep, sample=True)
                        step = state.step
                    else:
                        def step(good):
                            winner, best = -1, -1.0
                            for i in good:
                                priority = ages[i] * roots[i]
                                if priority > best:
                                    winner, best = i, priority
                            for i in range(n):
                                ages[i] = 1 if i == winner else ages[i] + 1
                            return winner
                    slots = 2048
                    for k in range(512):
                        step(traces[k % len(traces)])
                    start = time.perf_counter_ns()
                    for k in range(slots):
                        step(traces[k % len(traces)])
                    samples.append((time.perf_counter_ns() - start) / (1000 * slots))
                if name == "SqrtW-WF":
                    owned = [state, state.mean, state.age, state.rng, *state.mean, *state.age]
                    scratch = sys.getsizeof([]) + n * (sys.getsizeof((0.0, 0)) + sys.getsizeof(0.0) + 8)
                else:
                    owned = [ages, *ages]
                    scratch = 0
                state_bytes = sum(sys.getsizeof(obj) for obj in {id(o): o for o in owned}.values())
                rows.append(dict(N=n, load="dense" if dense else "p=.55", policy=name, language="Python",
                                 us_samples=samples, state_bytes=state_bytes, scratch_estimate_bytes=scratch))
    return rows


def runtime_suite(binary):
    cells = {}
    for line in execute(str(binary), "runtime").splitlines():
        n, dense, policy, rep, us, size, check = line.split()
        name = POLICIES[int(policy)]
        load = "dense" if int(dense) else "p=.55"
        idx = (int(n), load, name)
        cell = cells.setdefault(idx, {"N": int(n), "load": load, "policy": name, "language": "C++17",
                                      "us_samples": [], "state_bytes": int(size), "checksums": []})
        assert int(rep) == len(cell["us_samples"]) and int(size) == cell["state_bytes"]
        cell["us_samples"].append(float(us))
        cell["checksums"].append(int(check))
    rows = list(cells.values()) + python_runtime()
    for row in rows:
        row["median_us_per_slot"] = statistics.median(row["us_samples"])
    return rows


def halving_eigenvalue(m):
    q = 1 / math.sqrt(2)
    lo, hi = 0.0, math.pi / m
    for _ in range(70):
        angle = (lo + hi) / 2
        if m * angle + 2 * math.atan(DET_LIMIT * math.tan(angle / 2)) > math.pi:
            hi = angle
        else:
            lo = angle
    return (1 - q*q) / (1 - 2*q*math.cos(lo) + q*q)


def figures(data):
    n4_upper = data["constants"]["n4_upper"]
    def series(rows, x, y):
        return [[row[x], row[y]] for row in rows]

    w_rows = data["experiment_1"]
    n_grid = list(range(2, 65))
    scale_options = {"xmode": "log", "ymode": "log"}
    relative_aoi = lambda panel, name: (panel["metrics"][name]["weighted_aoi"]["mean"] / sum(panel["weights"]))
    panels = data["experiments_2_and_3"]
    return {
        "figure_1": {"kind": "TikZ diagram and sawtooth", "x_label": "Slot",
                     "y_label": "Post-service age (slots)",
                     "nodes": [{"id": "bs", "label": "Base station / scheduler", "x": 0, "y": 0},
                               *[{"id": f"u{label}", "label": f"Sensor {label}, weight w_{label}",
                                  "x": 4, "y": y} for label, y in (("1", 2), ("2", 0), ("N", -2))]],
                     "links": [{"from": "bs", "to": f"u{i}", "label": "Update over adversarial BEC",
                                "availability": f"i={i} in G_t"} for i in ("1", "2", "N")],
                     "csit": {"direction": "channel observer to scheduler", "message": "G_t before decision"},
                     "timeline": {"G_t_for_three_users": [[1], [2, 3], [], [1, 3], [2], [1, 2, 3], [3], [2]],
                                  "served": [1, 2, None, 1, 2, 1, 3, 2],
                                  "user": 1, "post_points": [[0,1], [1,1], [2,2], [3,3], [4,1], [5,2], [6,1], [7,2], [8,3]],
                                  "elapsed_points": [[0,0], [1,1], [1,0], [4,3], [4,0], [6,2], [6,0], [8,2]]}},
        "figure_2a": {"caption": "Sharp two-user linear ratio, analytic guarantees, and measured stress ratios",
                      "axis": {**scale_options, "xlabel": "Weight skew W", "ylabel": "Cost / Offline OPT"},
                      "sharp_linear_N2": [[r["W"], r["linear_supremum_N2"]] for r in w_rows],
                      "high_skew_branch_only": [[r["W"], 1 + math.sqrt(r["W"])] for r in w_rows if r["W"] >= (3 + math.sqrt(5))/2],
                      "ceilings": {label: [[w, value] for w in SKEWS] for label, value in (
                          ("SqrtW-MA-CSIT N=2", 2), ("SqrtW-WF N=2", PAIR_LIMIT),
                          ("SqrtW-MA-CSIT uniform", DET_LIMIT), ("SqrtW-WF uniform", WF_LIMIT))},
                      "measurements": {label: {name: [[r["W"], r[key]["ratio"][name]] for r in w_rows]
                                               for name in FOCUS}
                                       for label, key in (("N=2", "two"), ("N=8 blackout", "eight"),
                                                          ("N=8 diluted core", "eight_padded"))}},
        "figure_2b": {"axis": {"ymode": "log", "xlabel": "Users N", "ylabel": "Competitive ratio"},
                      "no_csit_reference": [[n, 2*n*n] for n in n_grid],
                      "deterministic_upper": [[n, DET_LIMIT] for n in n_grid],
                      "unweighted_halving_lower": [[n, halving_eigenvalue(n.bit_length())] for n in n_grid],
                      "exact_unweighted_deterministic": [[2, 2], [3, (7 + math.sqrt(29))/5]],
                      "unweighted_N4_upper_marker": [[4, n4_upper]],
                      "wf_upper": [[n, PAIR_LIMIT if n == 2 else WF_LIMIT] for n in n_grid],
                      "asymptotic_randomized_lower_reference": {"value": 2.79037195,
                          "label": "liminf r_N > 2.79037195 (approximately 2.7904)", "finite_N_series": False}},
        "figure_3a": {"axis": {"xlabel": "Users N", "ylabel": "Weighted mean AoI (slots), divided by sum of weights"},
                      "traces": [{"family": pane["family"], "N": pane["N"], "W": pane["W"],
                                  "policies": {name: {"mean": relative_aoi(pane, name),
                                                      "ci95": [x/sum(pane["weights"]) for x in pane["metrics"][name]["weighted_aoi"]["ci95"]]}
                                               for name in FULL}}
                                 for pane in panels if pane["family"] in ("stationary", "matched_stationary", "GE")]},
        "figure_3b": {"axis": {"xmode": "log", "xlabel": "Weight skew W"},
                      "long_regime_means": [{"family": pane["family"], "N": pane["N"], "W": pane["W"],
                                              "normalized_mean": {name: relative_aoi(pane, name) for name in FULL}}
                                             for pane in panels if pane["family"].startswith("jam_")],
                      "exact_tail_max_ratio": {str(t): {name: [[cell["W"], cell["maximum_ratio"][name]]
                                                              for cell in data["experiment_3b_exact_tail"] if cell["T"] == t]
                                                       for name in FULL} for t in (40,80,120)}},
        "figure_4": {"axis": {**scale_options, "xlabel": "Users N", "ylabel": "Median scheduling latency (microseconds/slot)"},
                     "cpp": {load: {name: series([row for row in data["experiment_4"] if
                             (row["language"],row["load"],row["policy"]) == ("C++17", load, name)], "N", "median_us_per_slot")
                                     for name in ("SqrtW-MA-CSIT","SqrtW-WF")} for load in ("p=.55","dense")}}
    }


def table(header, rows):
    lines = ["| " + " | ".join(map(str, header)) + " |", "|" + "|".join("---" for _ in header) + "|"]
    lines.extend("| " + " | ".join(map(str, row)) + " |" for row in rows)
    return "\n".join(lines)


def reports(data):
    panels = data["experiments_2_and_3"]
    stationary = [p for p in panels if p["family"] == "stationary"]
    summary = ["AoI scheduling experiments | reproduced results",
               "All empirical AoI uses synchronized fresh, post-service ages and each policy sees the same trace.",
               f"The uniform deterministic factor is {DET_LIMIT:.12f}. The exact factor is 2 for weighted N=2 "
               f"and {(7+math.sqrt(29))/5:.12f} for unweighted N=3.",
               f"The unweighted N=4 upper bound is {data['constants']['n4_upper']:.12f}.",
               f"Water-filling has a sharp uniform factor of {WF_LIMIT:.12f} and a two-good guarantee of {PAIR_LIMIT:.12f}.",
               "The oblivious randomized limit exceeds 2.79037195. The unweighted two-user interval is "
               "[1.5550681922, 1.5589], and the weighted upper bound is 1.799.",
               f"Weighted three-user witness: 10187567236 / 3802062597 = {10187567236/3802062597:.10f}.",
               f"For N=2 and W=10000, Experiment 1 gives Linear={data['experiment_1'][-1]['two']['ratio']['Linear']:.11f}x, "
               f"SqrtW-MA={data['experiment_1'][-1]['two']['ratio']['SqrtW-MA-CSIT']:.6f}x, and "
               f"SqrtW-WF={data['experiment_1'][-1]['two']['ratio']['SqrtW-WF']:.6f}x.",
               f"For padded N=8 and W=10000, Experiment 1 gives Linear={data['experiment_1'][-1]['eight_padded']['ratio']['Linear']:.11f}x.",
               "Experiment 2 reports mean paired percent changes relative to Max-Weight-CSIT in ascending N."]
    for name in ("SqrtW-MA-CSIT", "SqrtW-WF"):
        summary.append(f"  {name}: " + ", ".join(f"{p['metrics'][name]['relative_change_vs_mw_percent']['mean']:+.3f}%" for p in stationary))
    summary.append("Experiment 3 reports the minimum and maximum changes relative to Max-Weight-CSIT across settings.")
    for family in ("GE", "jam_low", "jam_high"):
        summary.append("  " + family + " — " + ", ".join(
            f"{name} [{min(v):+.2f}%, {max(v):+.2f}%]"
            for name in ("SqrtW-MA-CSIT", "SqrtW-WF")
            for v in [[p["metrics"][name]["relative_change_vs_mw_percent"]["mean"] for p in panels if p["family"] == family]]))
    summary.append("Experiment 3B maximum ratios over the exact finite-tail words — " + ", ".join(
        f"{name} {max(cell['maximum_ratio'][name] for cell in data['experiment_3b_exact_tail']):.5f}x"
        for name in FULL))
    summary.append("Experiment 4 host C++17 medians in microseconds per slot at N=1024 — " + ", ".join(
        f"{r['policy']} {r['load']} {r['median_us_per_slot']:.3f}"
        for r in data["experiment_4"] if r["N"] == 1024 and r["language"] == "C++17"))
    summary.append("Wireless results are model-based. Latency and storage measurements characterize the host kernel.")

    skew = table(["Trace", "W", "Slots", "Exact OPT", *FOCUS], (
        (label, r["W"], f"{r[key]['T']:,}", f"{r[key]['opt']:,}",
         *(f"{r[key]['ratio'][name]:.8f}" for name in FOCUS))
        for r in data["experiment_1"]
        for key, label in (("two", "2 core users"), ("eight", "8 blackout users"), ("eight_padded", "8 padded users"))))
    base = table(["N", "Policy", "Weighted mean AoI", "95% CI", "Weighted age P99", "Mean / L_B",
                  "Paired change vs MW (%)"], (
        (p["N"], name, f"{m['weighted_aoi']['mean']:.5f}",
         "[%.5f, %.5f]" % tuple(m["weighted_aoi"]["ci95"]),
         f"{m['weighted_user_slot_p99']['mean']:.2f}", f"{m['ratio_L_B']['mean']:.5f}",
         f"{m['relative_change_vs_mw_percent']['mean']:+.3f}")
        for p in stationary for name in FULL for m in [p["metrics"][name]]))
    ablation = table(["N", "No-CSIT Greedy mean", "Weighted age P99", "Mean / L_B"], (
        (p["N"], f"{m['weighted_aoi']['mean']:.5f}", f"{m['weighted_user_slot_p99']['mean']:.2f}",
         f"{m['ratio_L_B']['mean']:.5f}") for p in stationary for m in [p["metrics"][POLICIES[-1]]]))
    wireless = table(["Channel", "N", "W", *FULL], (
        (p["family"],p["N"],p["W"],
         *(f"{p['metrics'][name]['weighted_aoi']['mean']/sum(p['weights']):.3f}" for name in FULL))
        for p in panels if p["family"] != "stationary"))
    comparisons = table(["Channel", "N", "W", "SqrtW-MA change vs MW (%) [95% CI]", "SqrtW-WF change vs MW (%) [95% CI]"],
        ((p["family"],p["N"],p["W"],
          *("%+.3f [%+.3f, %+.3f]" % (m["mean"], *m["ci95"]) for m in [
              p["metrics"][name]["relative_change_vs_mw_percent"]
              for name in ("SqrtW-MA-CSIT","SqrtW-WF")])) for p in panels if p["family"] != "matched_stationary"))
    tails = table(["T", "W", "OPT mean age", "Linear mean", "SqrtW-MA mean", "SqrtW-WF mean", *FULL], (
        (r["T"], r["W"], *(f"{r['mean_aoi_normalized'][name]:.3f}" for name in ("Offline OPT","Linear","SqrtW-MA-CSIT","SqrtW-WF")),
         *(f"{r['maximum_ratio'][name]:.5f}" for name in FULL)) for r in data["experiment_3b_exact_tail"]))
    runtimes = table(["Language","Load","N","Policy","Median µs/slot","Min–max µs/slot","Owned bytes","Python scratch estimate"], (
        (r["language"],r["load"],r["N"],r["policy"],f"{r['median_us_per_slot']:.4f}",
         f"{min(r['us_samples']):.4f}–{max(r['us_samples']):.4f}",r["state_bytes"],r.get("scratch_estimate_bytes","—"))
        for r in data["experiment_4"]))
    contents = rf"""# Wireless and adversarial experiments

Run `python3 scripts/run_experiments.py` from the repository root. The runner uses the Python standard library, compiles the C++17 kernel with `-O3`, and regenerates this report and both JSON files. The per-trial channel and policy seeds, trace digests, exact OPT totals, weighted means, both tail metrics, comparison intervals, and raw timing batches are in [experiment_data.json](experiment_data.json). [pgfplots_data.json](pgfplots_data.json) supplies numerical series and diagram coordinates.

## Model and controls

Each slot's availability mask is generated before any policy acts. Every full-CSIT scheduler receives the same good-user list in the same order, with no extra admission gate. There is one fresh packet per user and one possible successful service per slot. All costs charge post-service ages with fresh initialization. Policies break deterministic score ties by ascending user ID. Offline OPT is a clairvoyant comparator subject to the same masks and one-service constraint. Its exact integer DP enumerates all eligible decisions, retains the cheapest prefix at each age vector, and aggregates forced runs analytically. Idling is dominated whenever a good user exists. Wireless traces use independent seeds for channel randomness and water-filling service draws.

- **RR-CSIT** scans cyclically from its cursor and advances after a successful service. **MA-CSIT** uses age alone. **Linear** uses weighted age.
- **Max-Weight-CSIT** uses the conditional quadratic index \(w_i h_i(h_i+2)/2\), based on the Kadota et al. construction. Observing success eligibility makes the conditional probability of success one for each eligible user. **Reliability-CSIT** uses \(\sqrt{{w_i/p_i}}h_i\) on the same good set. In moving regimes it uses the original nominal \(p_i\). [Kadota et al., ToN 2018](https://arxiv.org/abs/1801.01803), [Kadota et al., ToN 2019](https://doi.org/10.1109/TNET.2019.2918736)
- **SqrtW-MA-CSIT** uses the predecision priority \(\sqrt{{w_i}}h_i\). **SqrtW-WF** computes threshold probabilities from conditional means. For mean AoI and OPT ratios we sum conditional means, integrating scheduler draws to floating-point precision. For P99 and the recorded realized mean we sample an actual service trajectory.
- **No-CSIT Greedy** is an information-ablation control on the same trace and weighted cost. It chooses the oldest user across the entire population and observes success or failure after choosing. The comparative CSIT tables use the full-information policies.

Weighted mean AoI is \(T^{{-1}}\sum_{{t,i}}w_i h_i(t)\). The weighted user-slot P99 is the first age at which the cumulative weight across all user-slots reaches 99% of total weight. In the JSON, network P99 is the 99th percentile of the instantaneous weighted age sums. Scalars are averaged across independent channel replicates, including the per-replicate quantiles. Comparative intervals are two-sided Student-t intervals on 20 replicate-level paired percent differences from Max-Weight-CSIT. They describe sampling uncertainty and carry no multiplicity adjustment.

## Experiment 1 · Weight-skew adversarial traces

The two-user family uses the proven near-extremizers for linear greedy. At \(W=1\) it uses 160 paired bursts. At \(W=2\) it uses 42 middle-regime contests. At \(W\ge4\) it uses integer geometric increments and exact recovery margins. All four policies replay the resulting same fixed word. The numerator and denominator for deterministic policies are integer costs. The linear certificate agrees with unrestricted exact OPT in every geometric row. These are finite instances approaching the sharp supremum.

The eight-user blackout family uses the same masks at every skew. It has 20 rounds, each beginning with eight singleton refresh opportunities, then four paired contests with ascending outage lengths, followed by slots exposing alternately the upper or lower four labels. To check whether the two-user failure survives in a network with background traffic, the eight-user padded family places core slot \(t\) at \(7t\) and gives each of the six remaining users a dedicated singleton in every intervening cycle. This dilation preserves all three deterministic priority comparisons and scales the two core WF means by seven at core opportunities, preserving their probabilities. Equation (1) in the proofs yields exact slot costs from quadratic core energies scaled by 49 plus the forced singleton costs. OPT is exact because decisions for the core and background occupy disjoint slots. Both eight-user families have at most two good users per slot.

{skew}

## Experiment 2 · Stationary heterogeneous Bernoulli channels

For each population, \(W=16\), weights are geometric and probabilities are permuted equally spaced levels from 0.15 to 0.95. Channels are independent across users and slots. There are 20 channel seeds, each with 10,000 slots. Write \(S_i\) for the number of successful services and \(x_i=1+\mathbb E S_i\). Gap Cauchy–Schwarz gives a pathwise squared-gap lower bound \((T+1)^2/(1+S_i)\) even if a terminal gap has length one. Jensen then gives the finite-horizon universal bound
\[
L_B=\frac{{(T+1)^2 \min_x\sum_i w_i/x_i +(T-1)\sum_iw_i}}{{2T}},
\qquad 1\le x_i\le 1+Tp_i,\quad \sum_i x_i\le N+T[1-\prod_i(1-p_i)].
\]
The scalar multiplier solution is \(x_i=\min(1+Tp_i,\max(1,c\sqrt{{w_i}}))\). The relaxation applies even to a clairvoyant schedule, and its denominator is a bound on the channel expectation. Accordingly an individual sample ratio can be below one.

{base}

Information ablation on the same masks.

{ablation}

Across the four tested stationary settings, deterministic SqrtW-MA differs from the CSIT quadratic Max-Weight mean by at most 0.37%. WF has higher mean cost in each setting, with a penalty from 24.4% to 90.0%. The water-filling mean recursion equalizes expected ages. The rule chooses from conditional means even when several realized ages exceed those means.

## Experiment 3 · Bursty fading and nonstationary wireless

GE uses independent two-state Markov chains across users. Bad-state mean lengths range from 10 to 50 slots, and emissions succeed with probabilities 0.05 and 0.98 in the bad and good state. Each chain starts in stationarity, with its entry rate calibrated to match the corresponding Bernoulli marginal exactly. The matched Bernoulli controls use identical populations, weights, and marginal probabilities. This isolates temporal correlation without claiming a field-calibrated propagation model. [Gilbert](https://doi.org/10.1002/j.1538-7305.1960.tb03959.x), [Elliott](https://doi.org/10.1002/j.1538-7305.1963.tb00955.x)

Regime switching changes the nominal success vector every 1,250 slots on a four-regime cycle \(p_i,0.08+0.44p_i,1-p_i,0.20+0.76p_i\). A jamming episode starts with probability 0.023 per unjammed slot and lasts an integer 12–60 slots, suppressing the highest or lowest weight quartile. This is a synthetic shared binary erasure pattern. Every setting has 20 seeds and 10,000 slots. The following table divides the objective by the sum of weights to compare sizes and skews.

{wireless}

Paired changes in weighted mean AoI relative to the same-CSIT Max-Weight heuristic. Positive values indicate higher cost. Conclusions about wins and losses follow these measurements.

{comparisons}

### Exact finite-horizon tails

For each \((W,T)\), four seeds for each of the two target directions give eight words. Each 20-slot block contains a randomly ordered fresh singleton sweep, three joint opportunities with three users, and early all-bad and late targeted-outage segments. All masks and totals are retained in the data. The first four metric columns are mean weighted age divided by total weight. Subsequent policy columns show the maximum ratio over the eight fixed words using exact OPT per word.

{tails}

The long-run fading and jamming means show SqrtW-MA staying close to Max-Weight-CSIT and WF paying a larger cost. Linear greedy performs well on the short exact-tail corpus, including its most skewed rows. The geometric construction in Experiment 1 isolates the much longer starvation mechanism that yields its large competitive ratio.

## Experiment 4 · Scheduling kernel latency and storage

Host platform `{data['machine']['platform']}` with `{data['machine']['compiler'].splitlines()[0]}` and Python {data['machine']['python']}. Inputs are preconstructed lists of eligible users, both independent 0.55 inclusion and all-good. The timed kernels include score or threshold calculation, RNG for WF, and actual-age and mean updates. They exclude channel acquisition, feedback, protocol deadlines and I/O. C++ timings report medians of seven batches of 16,384 slots after 2,048 warm-up slots. Python uses five batches of 2,048 slots after 512 warm-up slots. Table ranges are batch means. C++ owned bytes include the object and allocated vector capacity, with WF sorting storage included. Python bytes estimate state from shallow object sizes at the end of a batch plus an estimated sorting-list payload, excluding interpreter overhead, library allocator bookkeeping, sort internals and shared inputs. These timings characterize the host kernel. A gateway or MCU needs its own end-to-end measurement.

{runtimes}

## Certificate coverage and figure conventions

Run `python3 scripts/verify_certificates.py` from the repository root to verify the exact mathematical certificates.

Figure 2 uses the unweighted \(2N^2\) no-CSIT historical reference, two exact unweighted minimax points, a four-user upper-bound marker, and all-\(N\) upper bounds. The hidden-expiration number is an asymptotic reference labeled at \(2.79037195\), which rounds to \(2.7904\). Figure 3 uses weighted AoI divided by total weight. Empirical maxima refer to the enumerated test corpus. Figure 4 gives compiled kernel medians and identifies both input loads.
"""
    return "\n".join(summary) + "\n", contents


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cxx", default=os.environ.get("CXX", "c++"), help="C++17 compiler command")
    options = parser.parse_args()
    compiler = shlex.split(options.cxx)
    if not compiler:
        parser.error("--cxx must specify a compiler")
    with tempfile.TemporaryDirectory(prefix="aoi-scheduler-") as build:
        binary = Path(build) / "scheduler"
        compile_cpp(compiler, ROOT / "src" / "scheduler_kernel.cpp", binary)
        print("Running weighted stress, exact tails, and 720 paired wireless trials", flush=True)
        skew, tails, wireless = skew_suite(), tail_suite(), wireless_suite(binary)
        print("Timing the C++17 and Python scheduling kernels", flush=True)
        runtime = runtime_suite(binary)
    data = {
        "schema_version": 1, "master_seed": MASTER, "wireless_trials_per_setting": TRIALS,
        "machine": {"platform": platform.platform(), "python": platform.python_version(),
                    "compiler": execute(*compiler, "--version").strip(), "compile_flags": "-std=c++17 -O3"},
        "constants": {"weighted_deterministic": DET_LIMIT, "weighted_two_user_deterministic": 2,
                      "unweighted_n3": (7 + math.sqrt(29))/5, "n4_upper": 3.099265505896,
                      "wf_uniform": WF_LIMIT, "wf_two_good": PAIR_LIMIT, "oblivious_asymptotic_lower_strict": 2.79037195,
                      "unweighted_random_n2_lower": "326975415980329/210264358580329",
                      "unweighted_random_n2_upper": "15589/10000", "weighted_random_n2_upper": "1799/1000"},
        "experiment_1": skew,
        "experiments_2_and_3": wireless, "experiment_3b_exact_tail": tails, "experiment_4": runtime,
    }
    summary, markdown = reports(data)
    outputs = {"experiment_data.json": json.dumps(data, indent=2, allow_nan=False) + "\n",
               "pgfplots_data.json": json.dumps(figures(data), indent=2, allow_nan=False) + "\n",
               "experiments_and_tables.md": markdown, "summary.txt": summary}
    RESULTS.mkdir(exist_ok=True)
    for name, value in outputs.items():
        (RESULTS / name).write_text(value, encoding="utf-8")
    print(summary)


if __name__ == "__main__":
    main()
