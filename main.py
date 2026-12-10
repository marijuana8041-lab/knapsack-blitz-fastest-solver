#!/usr/bin/env python3
"""Exact 0/1 knapsack solver for make.fun's "0/1 Knapsack Blitz" bounty.

Reads one batch of knapsack cases from /input/<id>.in and writes one line
per case with the maximum achievable total value to /output/<id>.out.

Input format: first line T (number of cases); per case a line "N W", then
N lines "weight value". All numbers are non-negative decimal integers.

Method selection, per case (the rules guarantee every case meets at least
one of these four bounds; n counts usable items, i.e. weight <= W):

  1. every usable item fits (total usable weight <= W) -> sum of values
  2. n * W <= 2,000,000                         -> DP over capacities
  3. n * total usable value <= 2,000,000        -> DP over values
  4. n <= 30                                    -> meet in the middle

The cheaper of (2) and (3) is picked when both apply. No item is pruned:
a lighter, more valuable item does NOT make a heavier one useless --
the optimum can hold both (e.g. (4, 40) and (6, 30) with W = 10 score
70 together), so single-item dominance pruning would be wrong.

Standard library only, no network, deterministic: the same input always
produces the same output.
"""

import bisect
import os
import sys

CAP = 2_000_000  # the bound the rules guarantee for the DP methods


def dp_capacity(items, W):
    """Max value with capacity W. items: list of (weight, value)."""
    dp = [0] * (W + 1)
    for w, v in items:
        # new[c] = max(old[c], old[c - w] + v); the slice copy and the
        # original list are both the pre-item row, so each item is used
        # at most once. A list comprehension is much faster than an
        # explicit index loop for the ~1.2M-cell worst cases.
        dp[w:] = [a if a >= b + v else b + v for a, b in zip(dp[w:], dp)]
    return dp[W]


def dp_value(items, W, total_value):
    """Max value with capacity W via min-weight-for-value DP."""
    INF = 10 ** 30
    dp = [INF] * (total_value + 1)
    dp[0] = 0
    for w, v in items:
        dp[v:] = [a if a <= b + w else b + w for a, b in zip(dp[v:], dp)]
    for t in range(total_value, -1, -1):
        if dp[t] <= W:
            return t
    return 0


def _subsets(items, W):
    """All (weight, value) pairs of subsets, pruned to non-dominated ones."""
    pairs = [(0, 0)]
    for w, v in items:
        pairs += [(pw + w, pv + v) for pw, pv in pairs
                  if pw + w <= W]
    pairs.sort()
    pruned = []
    best_v = -1
    for w, v in pairs:
        if v > best_v:
            pruned.append((w, v))
            best_v = v
    return pruned


def frontier_dp(items, W):
    """Last-resort exact method: Pareto frontier of (weight, value) pairs.

    Only reached when a case meets none of the four bounds the rules
    guarantee (so it should never trigger on a graded test); its memory
    is proportional to the frontier size, not to W or the total value.
    """
    best = {0: 0}
    for w, v in items:
        new = {}
        for pw, pv in best.items():
            nw = pw + w
            if nw <= W:
                nv = pv + v
                if nv > best.get(nw, -1) and nv > new.get(nw, -1):
                    new[nw] = nv
        best.update(new)
        pairs = sorted(best.items())
        pruned = {}
        mv = -1
        for pw, pv in pairs:
            if pv > mv:
                pruned[pw] = pv
                mv = pv
        best = pruned
    return max(best.values())


def meet_in_middle(items, W):
    """Exact solver for n <= 30: split, enumerate, combine by binary search."""
    half = len(items) // 2
    left = _subsets(items[:half], W)
    right = _subsets(items[half:], W)
    right_w = [w for w, _ in right]
    right_v = [v for _, v in right]
    best = 0
    for w, v in left:
        i = bisect.bisect_right(right_w, W - w) - 1
        if i >= 0 and v + right_v[i] > best:
            best = v + right_v[i]
    return best


def solve_case(raw_items, W):
    """Max total value for one case. raw_items: list of (weight, value)."""
    # Keep usable items with positive value only; a zero-value item can
    # never raise the total, and an overweight item can never be taken.
    items = [(w, v) for w, v in raw_items if w <= W and v > 0]
    if not items:
        return 0
    total_w = sum(w for w, _ in items)
    total_v = sum(v for _, v in items)
    if total_w <= W:
        return total_v

    n = len(items)
    cap_cost = n * W
    val_cost = n * total_v
    if cap_cost > CAP and val_cost > CAP:
        if n <= 30:
            # The case meets bound (3): meet in the middle.
            return meet_in_middle(items, W)
        # No bound met (the rules say this cannot happen on a graded
        # test): fall back to the frontier DP instead of blowing up.
        return frontier_dp(items, W)
    if cap_cost <= val_cost:
        return dp_capacity(items, W)
    return dp_value(items, W, total_v)


def main(argv):
    if len(argv) >= 3:
        in_path, out_path = argv[1], argv[2]
    else:
        in_dir = "/input" if os.path.isdir("/input") else "input"
        out_dir = "/output" if os.path.isdir("/output") else "output"
        names = sorted(f for f in os.listdir(in_dir) if f.endswith(".in"))
        if not names:
            raise SystemExit("no .in file found in %s" % in_dir)
        in_path = os.path.join(in_dir, names[0])
        out_path = os.path.join(out_dir, names[0][:-3] + ".out")
        os.makedirs(out_dir, exist_ok=True)

    with open(in_path, "rb") as fh:
        nums = list(map(int, fh.read().split()))
    if not nums:
        raise SystemExit("empty input")
    t = nums[0]
    pos = 1
    answers = []
    for _ in range(t):
        n, W = nums[pos], nums[pos + 1]
        pos += 2
        raw = [(nums[pos + 2 * i], nums[pos + 2 * i + 1])
               for i in range(n)]
        pos += 2 * n
        answers.append(str(solve_case(raw, W)))
    with open(out_path, "w", encoding="ascii") as fh:
        fh.write("\n".join(answers))
        fh.write("\n")


if __name__ == "__main__":
    main(sys.argv)
