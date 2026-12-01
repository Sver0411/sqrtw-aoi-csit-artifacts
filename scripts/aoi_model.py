"""Integer post-service age replay and exact offline optimization."""

from fractions import Fraction
from itertools import groupby
from math import isqrt


def compress(word):
    """Return (availability mask, run length) pairs for a slot word."""
    return [(mask, sum(1 for _ in group)) for mask, group in groupby(word)]


def eligible(mask):
    """Return the zero-based eligible users in ascending label order."""
    users = []
    while mask:
        bit = mask & -mask
        users.append(bit.bit_length() - 1)
        mask ^= bit
    return users


def advance(ages, weights, selected, length):
    """Replay a run of identical actions and return its end ages and cost."""
    terminal = tuple(1 if i == selected else age + length
                     for i, age in enumerate(ages))
    triangular = length * (length + 1) // 2
    cost = sum(w * (length if i == selected else length * age + triangular)
               for i, (age, w) in enumerate(zip(ages, weights)))
    return terminal, cost


def offline_cost(runs, weights):
    """Minimize over all work-conserving action histories using exact integers."""
    states = {(1,) * len(weights): 0}
    for mask, length in runs:
        actions = eligible(mask) or [-1]
        # Idle and singleton blocks are forced. Expand only contested runs.
        step_length = length if len(actions) == 1 else 1
        for _ in range(length // step_length):
            successors = {}
            for ages, prefix in states.items():
                for action in actions:
                    terminal, added = advance(ages, weights, action, step_length)
                    total = prefix + added
                    if terminal not in successors or total < successors[terminal]:
                        successors[terminal] = total
            states = successors
    return min(states.values())


def policy_cost(runs, weights, policy, initial=None):
    """Replay age, linear, or square-root priority with ascending-label ties."""
    ages = (1,) * len(weights) if initial is None else initial
    total = 0

    def score(i):
        if policy == "age":
            return ages[i]
        if policy == "linear":
            return weights[i] * ages[i]
        if policy == "sqrt":
            return weights[i] * ages[i] ** 2
        raise ValueError(f"unknown priority rule: {policy}")

    for mask, length in runs:
        actions = eligible(mask)
        step_length = length if len(actions) <= 1 else 1
        for _ in range(length // step_length):
            action = max(actions, key=score, default=-1)
            ages, added = advance(ages, weights, action, step_length)
            total += added
    return total


def middle_range_example(weight, count, first):
    # Slack above the limiting multiplier keeps each recovery strictly feasible.
    multiplier = weight / (weight - 1) + Fraction(1, 10**7)
    times = [first]
    for _ in range(count - 1):
        times.append(int(times[-1] * multiplier))
    last = times[-1]
    sigma = 1 / weight
    # z = (sqrt(3 - sigma) - (1 - sigma)) / (2 - sigma).
    # Scale by the common denominator before the square root, then floor once.
    denominator = sigma.denominator
    radicand = (3 * denominator - sigma.numerator) * denominator
    scaled_root = isqrt(last**2 * radicand)
    tail = (scaled_root - last * (denominator - sigma.numerator)) // (
        2 * denominator - sigma.numerator)
    return times, last + tail


def upper_range_example(weight, count, first):
    def increment(t):
        return isqrt(t**2 * weight.denominator // weight.numerator)

    times = [first]
    for _ in range(count - 1):
        times.append(times[-1] + increment(times[-1]))
    return times, times[-1] + increment(times[-1])


def contest_runs(weight, times, finish):
    """Build the compressed geometric family and check strict feasibility."""
    runs = []
    previous = 0
    for stop in times:
        outage = -(-stop // weight) + 1
        assert weight * outage > stop and stop - previous > outage
        runs.extend(((1, stop - previous - outage), (0, outage - 1), (3, 1)))
        previous = stop
    assert finish > previous
    runs.append((1, finish - previous))
    return runs


def contest_certificate(weight, times, finish):
    """Evaluate both costs from the recovered-contest gap identities."""
    def triangular(length):
        return length * (length + 1) // 2

    gaps = [b - a for a, b in zip([0, *times], [*times, finish])]
    outages = [-(-stop // weight) + 1 for stop in times]
    assert all(gap > outage for gap, outage in zip(gaps, outages))
    assert all(gaps[j] * gaps[j + 1] > weight * outage
               for j, outage in enumerate(outages))
    heavy = weight * (finish + sum(triangular(h) - h for h in outages))
    online = heavy + triangular(finish)
    optimum = heavy + weight * sum(outages) + sum(map(triangular, gaps))
    certificate = {"W": int(weight) if weight.denominator == 1 else str(weight),
                   "contests": len(times), "first": times[0], "T": finish}
    for clock, a, b in (("pre", online, optimum),
                        ("post", online + finish, optimum + gaps[-1])):
        a = int(a) if a.denominator == 1 else str(a)
        b = int(b) if b.denominator == 1 else str(b)
        certificate[clock] = {
            "online": a, "opt": b, "ratio": str(Fraction(a) / Fraction(b)),
        }
    return certificate
