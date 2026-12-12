"""Exact minimum spanning tree total weight, tuned for CPU time.

Reads the single graph file in /input and writes the answer (the MST total
weight, or -1 when disconnected) to the matching file in /output.

Method: Kruskal over edges packed into single Python ints,
(w << 32) | (u << 16) | v, so one C-level int sort orders edges by weight
with exact arithmetic at any magnitude (weights reach 2**62 - 1 and the
answer can pass 2**63, so no float ever touches a weight). Parsing is
map(int, data.split()), which keeps tokenising and conversion in C.

Two measured refinements on top of plain packed Kruskal:
- When a stride sample shows every weight is small (< 4096) and the edge
  list is large, a counting bucket pass replaces the comparison sort.
  With only a few distinct weights (say 1, 2, 3) the packed ints still
  differ in their low endpoint bits, so Timsort sees almost no equal
  runs and pays full n log n; bucketing by weight is linear.
- When the tree needs far fewer edges than the graph holds (dense or
  disconnected shapes, where most scanned edges are internal to one
  component), a parent-equality shortcut skips the find walks for edges
  whose endpoints already point at the same parent. On union-heavy
  shapes (chains, stars) that check is pure overhead, so the plain loop
  runs there instead; the branch is chosen by the need/edges ratio.

Union-find is iterative with path halving and union by size, inlined in
the scan loop, and the scan stops as soon as n - 1 edges are taken.
Loops (u == v) are dropped while packing. Python 3.13, stdlib only.
"""

import os


def solve():
    name = os.listdir("/input")[0]
    data = open("/input/" + name, "rb").read()
    it = map(int, data.split())
    n = next(it)
    m = next(it)
    if m < n - 1:
        ans = "-1"
    else:
        edges = [(w << 32) | (u << 16) | v for u, v, w in zip(it, it, it) if u != v]
        if len(edges) > 8192:
            step = len(edges) // 64
            # The stride slice already holds about 64 edges spread over
            # the whole file, so no second slice copy is needed.
            if all(e >> 32 < 4096 for e in edges[::step]):
                mx = max(edges) >> 32
                if mx < 4096:
                    buckets = [[] for _ in range(mx + 1)]
                    for e in edges:
                        buckets[e >> 32].append(e)
                    edges = [e for b in buckets for e in b]
                else:
                    edges.sort()
            else:
                edges.sort()
        else:
            edges.sort()
        parent = list(range(n))
        size = [1] * n
        need = n - 1
        taken = 0
        total = 0
        if need * 5 < len(edges) * 2:
            # Internal-edge-heavy shape: shortcut same-parent edges.
            for e in edges:
                ru = (e >> 16) & 65535
                rv = e & 65535
                if parent[ru] == parent[rv]:
                    continue
                while parent[ru] != ru:
                    parent[ru] = parent[parent[ru]]
                    ru = parent[ru]
                if ru == rv:
                    continue
                while parent[rv] != rv:
                    parent[rv] = parent[parent[rv]]
                    rv = parent[rv]
                if ru != rv:
                    if size[ru] < size[rv]:
                        ru, rv = rv, ru
                    parent[rv] = ru
                    size[ru] += size[rv]
                    total += e >> 32
                    taken += 1
                    if taken == need:
                        break
        else:
            # Union-heavy shape: plain inlined find walks.
            for e in edges:
                ru = (e >> 16) & 65535
                rv = e & 65535
                while parent[ru] != ru:
                    parent[ru] = parent[parent[ru]]
                    ru = parent[ru]
                while parent[rv] != rv:
                    parent[rv] = parent[parent[rv]]
                    rv = parent[rv]
                if ru != rv:
                    if size[ru] < size[rv]:
                        ru, rv = rv, ru
                    parent[rv] = ru
                    size[ru] += size[rv]
                    total += e >> 32
                    taken += 1
                    if taken == need:
                        break
        ans = str(total) if taken == need else "-1"
    open("/output/" + name[:-3] + ".out", "w").write(ans + "\n")


solve()
