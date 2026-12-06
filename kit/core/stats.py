# SPDX-License-Identifier: Apache-2.0
"""The few statistics the kit prints beside a result, in standard-library arithmetic.

A rate from a small sample is reported with an interval, and two variants scored on the same cases are
compared case by case. Sources: Wilson (1927) for the interval on a proportion; McNemar (1947) for
paired outcomes, here in its exact binomial form; Holm (1979) for more than one comparison; Newcombe
(1998, method 10) for the interval on a paired difference."""

import math

Z95 = 1.96


def wilson_interval(k, n, z=Z95):
    """The Wilson score interval for k passes in n trials, as (low, high)."""
    if n == 0:
        return 0.0, 1.0
    p = k / n
    mid = p + z * z / (2 * n)
    half = z * math.sqrt((p * (1 - p) + z * z / (4 * n)) / n)
    return max(0.0, (mid - half) / (1 + z * z / n)), min(1.0, (mid + half) / (1 + z * z / n))


def mcnemar_exact(wins, losses):
    """The chance of at least `wins` wins among the cases where two variants differ, were they in
    truth equal. One-sided. Cases on which they agree carry no information and are left out."""
    m = wins + losses
    if m == 0:
        return 1.0
    return sum(math.comb(m, k) for k in range(wins, m + 1)) / 2**m


def holm(p_values):
    """Holm's step-down correction. Takes {name: p} and returns {name: adjusted p}."""
    ordered = sorted(p_values.items(), key=lambda kv: (kv[1], kv[0]))
    out, running = {}, 0.0
    for i, (name, p) in enumerate(ordered):
        running = max(running, min(1.0, (len(ordered) - i) * p))
        out[name] = running
    return out


def paired_difference(first, second):
    """The difference in pass rate between two results on the same cases (first minus second), with a
    95 percent interval, as (difference, low, high). Each argument is a list of True or False in the
    same case order."""
    n = len(first)
    if n == 0 or n != len(second):
        return 0.0, -1.0, 1.0
    a = sum(1 for x, y in zip(first, second, strict=True) if x and y)
    b = sum(1 for x, y in zip(first, second, strict=True) if x and not y)
    c = sum(1 for x, y in zip(first, second, strict=True) if not x and y)
    d = n - a - b - c
    p1, p2 = (a + b) / n, (a + c) / n
    l1, u1 = wilson_interval(a + b, n)
    l2, u2 = wilson_interval(a + c, n)
    margins = (a + b) * (c + d) * (a + c) * (b + d)
    cross = a * d - b * c
    if margins == 0:
        phi = 0.0
    elif cross > n / 2:
        phi = (cross - n / 2) / math.sqrt(margins)
    elif cross >= 0:
        phi = 0.0
    else:
        phi = cross / math.sqrt(margins)
    down = math.sqrt(max(0.0, (p1 - l1) ** 2 - 2 * phi * (p1 - l1) * (u2 - p2) + (u2 - p2) ** 2))
    up = math.sqrt(max(0.0, (u1 - p1) ** 2 - 2 * phi * (u1 - p1) * (p2 - l2) + (p2 - l2) ** 2))
    diff = p1 - p2
    return diff, max(-1.0, diff - down), min(1.0, diff + up)
