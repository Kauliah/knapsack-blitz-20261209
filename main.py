"""Exact 0/1 knapsack solver for the make.fun Knapsack Blitz bounty.

Reads one batch of knapsack cases from /input/<id>.in (the only file in
/input, or standard input when no such directory exists) and writes one
answer line per case to /output/<id>.out (or standard output).

Input format: first line T, then per case a line with N and W, then N
lines of weight and value.  Every answer is the exact optimal integer
value.  Python 3.13, standard library only, no network.

Method choice per case (every case meets at least one of the four
bounds the bounty guarantees):
  * all usable items fit -> their total value;
  * n * W small -> DP over capacities, vectorised with map/max;
  * n * total value small -> DP over values (min weight per value);
  * n <= 30 -> meet in the middle;
  * otherwise -> a Pareto-frontier DP (safety net, never expected).
Items of value 0 and items heavier than W are dropped first, and for
each weight only the best W // w items of that weight are kept: a
solution can hold at most that many of them, and a heavier-valued one
is always at least as good as a lighter-valued one of the same weight.
"""

import os
import sys
from bisect import bisect_right

WEIGHT_LIMIT = 2000000


def _dp_weight(items, W):
    """Max value with capacity W; items are (weight, value) pairs."""
    dp = [0] * (W + 1)
    for w, v in items:
        add = v.__add__
        dp[w:] = list(map(max, dp[w:], map(add, dp)))
    return dp[W]


def _dp_value(items, total_value, W):
    """Min weight per achievable value; answer is the largest value
    whose min weight fits in W."""
    dp = [10 ** 30] * (total_value + 1)
    dp[0] = 0
    for w, v in items:
        add = w.__add__
        dp[v:] = list(map(min, dp[v:], map(add, dp)))
    for value in range(total_value, -1, -1):
        if dp[value] <= W:
            return value
    return 0


def _meet_in_middle(items, W):
    """Exact solver for n <= 30: split in halves, enumerate subsets."""
    half = len(items) // 2
    left = items[:half]
    right = items[half:]

    def subsets(part):
        sums = [(0, 0)]
        for w, v in part:
            sums += [(sw + w, sv + v) for sw, sv in sums if sw + w <= W]
        return sums

    right_sums = subsets(right)
    right_sums.sort()
    rw = []
    rv = []
    best = -1
    for w, v in right_sums:
        if v > best:
            rw.append(w)
            rv.append(v)
            best = v
    answer = 0
    for w, v in subsets(left):
        i = bisect_right(rw, W - w) - 1
        if i >= 0:
            total = v + rv[i]
            if total > answer:
                answer = total
    return answer


def _frontier(items, W):
    """Pareto-frontier DP: keeps the (weight, value) pairs no other
    pair beats.  Fallback for cases meeting none of the four bounds."""
    pts = [(0, 0)]
    for w, v in items:
        shifted = [(pw + w, pv + v) for pw, pv in pts if pw + w <= W]
        merged = []
        i = j = 0
        n_old = len(pts)
        n_new = len(shifted)
        while i < n_old or j < n_new:
            if j >= n_new or (i < n_old and pts[i][0] <= shifted[j][0]):
                cand = pts[i]
                i += 1
            else:
                cand = shifted[j]
                j += 1
            if merged and merged[-1][0] == cand[0]:
                if cand[1] > merged[-1][1]:
                    merged[-1] = cand
            elif not merged or cand[1] > merged[-1][1]:
                merged.append(cand)
        pts = merged
    return pts[-1][1] if pts else 0


def solve_case(raw_items, W):
    """Exact optimum for one case; raw_items are (weight, value)."""
    if W <= 0:
        return 0
    usable = [(w, v) for w, v in raw_items if v > 0 and w <= W]
    if not usable:
        return 0
    total_w = 0
    total_v = 0
    for w, v in usable:
        total_w += w
        total_v += v
    if total_w <= W:
        return total_v
    n = len(usable)
    # Keep, per weight, only as many top-valued items as could ever fit.
    if n > 200:
        usable.sort(key=lambda p: (p[0], -p[1]))
        trimmed = []
        i = 0
        while i < n:
            j = i + 1
            while j < n and usable[j][0] == usable[i][0]:
                j += 1
            keep = W // usable[i][0]
            trimmed.extend(usable[i:min(j, i + keep)])
            i = j
        usable = trimmed
        n = len(usable)
        total_w = 0
        total_v = 0
        for w, v in usable:
            total_w += w
            total_v += v
        if total_w <= W:
            return total_v
    cost_w = n * W
    cost_v = n * total_v
    if cost_w <= WEIGHT_LIMIT and cost_w <= cost_v:
        return _dp_weight(usable, W)
    if cost_v <= WEIGHT_LIMIT:
        return _dp_value(usable, total_v, W)
    if n <= 30:
        return _meet_in_middle(usable, W)
    return _frontier(usable, W)


def solve_all(nums):
    """Parse the flat int list and solve every case."""
    t = nums[0]
    pos = 1
    answers = []
    for _ in range(t):
        n = nums[pos]
        w_cap = nums[pos + 1]
        pos += 2
        if n:
            weights = nums[pos:pos + 2 * n:2]
            values = nums[pos + 1:pos + 2 * n:2]
            pos += 2 * n
            items = list(zip(weights, values))
        else:
            items = []
        answers.append(solve_case(items, w_cap))
    return answers


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    in_path = None
    out_path = None
    try:
        names = sorted(f for f in os.listdir(in_dir) if f.endswith(".in"))
    except OSError:
        names = []
    if names:
        in_path = os.path.join(in_dir, names[0])
        out_path = os.path.join(out_dir, names[0][:-3] + ".out")
        with open(in_path, "rb") as fh:
            data = fh.read()
    else:
        data = sys.stdin.buffer.read()
    nums = list(map(int, data.split()))
    answers = solve_all(nums) if nums else []
    text = "".join(str(a) + "\n" for a in answers)
    if out_path is not None:
        with open(out_path, "w", encoding="utf-8") as fh:
            fh.write(text)
    else:
        sys.stdout.write(text)


if __name__ == "__main__":
    main()
