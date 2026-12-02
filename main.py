# v2: q-keyed TT, killer+history ordering
import json, os, urllib.request as W
ST, NM, A, K = [], [], [], []
KV = 260
for s in range(32):
    r, f = s >> 2, ((s & 3) << 1) | ((s >> 2) & 1)
    ST.append(tuple((r + dr) * 4 + ((f + df) >> 1) if 0 <= f + df < 8 and 0 <= r + dr < 8 else -1 for df, dr in ((-1, 1), (1, 1), (-1, -1), (1, -1))))
    NM.append("abcdefgh"[f] + str(r + 1))
    A.append(100 + (r * r * 3) // 5 + (3 if not r else 0) + (2 if f in (3, 4) else -2 if f in (0, 7) else 0))
    K.append(KV + (0, 1, 3, 5, 5, 3, 1, 0)[r] + (2 if f in (3, 4) else 0))
DR = [0, (0, 1), (0, 1, 2, 3), (2, 3), (0, 1, 2, 3)]
V = [[0] * 32, A, K, [-A[31 - s] for s in range(32)], [-K[31 - s] for s in range(32)]]
MV = (0, 100, KV, -100, -KV)
E = M = N = 0
T, HH = {}, {}
KL = [0] * 400


class TO(Exception): pass


def CR(p, t): return p == 1 and t >= 28 or p == 3 and t < 4


def J(b, s, p, h, c, o, ST=ST, DR=DR):
    n = len(o)
    for d in DR[p]:
        m = ST[s][d]
        if m < 0: continue
        q = b[m]
        if q and (q < 3) != (p < 3):
            l = ST[m][d]
            if l >= 0 and not b[l]:
                b[m] = 0; h.append(l); c.append(m)
                if CR(p, l): o.append((tuple(h), tuple(c), 1))
                else: J(b, l, p, h, c, o)
                h.pop(); c.pop(); b[m] = q
    if len(o) == n and c: o.append((tuple(h), tuple(c), 0))


def G(b, sd, ST=ST, DR=DR):
    C, Q = [], []
    for s in range(32):
        p = b[s]
        if p and (p < 3) == (sd > 0):
            b[s] = 0; J(b, s, p, [s], [], C); b[s] = p
            for d in DR[p]:
                if 0 <= (t := ST[s][d]) and not b[t]: Q.append(((s, t), (), 1 if CR(p, t) else 0))
    return C or Q


def D(b, m):
    global E, M
    h, c, cr = m; p = b[h[0]]
    E -= V[p][h[0]]; b[h[0]] = 0
    for x in c: E -= V[b[x]][x]; M -= MV[b[x]]; b[x] = 0
    np = (2 if p == 1 else 4) if cr else p
    if cr: M += MV[np] - MV[p]
    b[h[-1]] = np; E += V[np][h[-1]]


def S(b, sd, d, a, be, q, ply):
    global N, E, M, BM
    N += 1
    if N > 6000: raise TO
    if q >= 40: return 0
    ms = G(b, sd)
    if not ms: return -99999 + ply
    if d <= 0 and not ms[0][1]:
        return (E + M * (24 - sum(1 for p in b if p)) // 32) * sd
    key = d > 0 and bytes(b) + bytes((sd > 0, q))
    tt = key and T.get(key)
    tm = tt[3] if tt else None
    if tt and tt[0] >= d:
        v = tt[1]
        if tt[2] == 0: return v
        if tt[2] == 1: a = max(a, v)
        else: be = min(be, v)
        if a >= be: return v
    a0, best, bm = a, -1000000, ms[0]
    ms.sort(key=lambda m: (m == tm, m == KL[ply], sum(abs(MV[b[x]]) for x in m[1]), m[2], HH.get(m[0], 0)), reverse=True)
    for i, m in enumerate(ms):
        bb, ee, mm = b[:], E, M; D(b, m)
        nq = 0 if m[1] else q + 1
        v = -S(b, -sd, d - 1, -be if i == 0 else -a - 1, -a, nq, ply + 1)
        if i and a < v < be: v = -S(b, -sd, d - 1, -be, -a, nq, ply + 1)
        b[:] = bb; E, M = ee, mm
        if v > best: best, bm = v, m
        if v > a: a = v
        if a >= be:
            if not m[1]: KL[ply] = m; HH[m[0]] = HH.get(m[0], 0) + d * d
            break
    if key and -90000 < best < 90000: T[key] = (d, best, 1 if best >= be else 2 if best <= a0 else 0, bm)
    if ply == 0: BM = bm
    return best


def ROOT(b, sd, q):
    global N, BM
    ms = G(b, sd)
    if len(ms) == 1: return ms[0]
    BM, d = ms[0], 1
    while d < 40:
        N = 0
        try: S(b, sd, d, -1000000, 1000000, q, 0)
        except TO: break
        d += 1
    return BM


def H(p, b):
    return json.load(W.urlopen(W.Request(URL + p, data=json.dumps(b).encode(), headers={"content-type": "application/json"})))


URL = os.environ["MAKEFUN_ENV_URL"]
while (g := H("/game", {}))["status"] != "done":
    while g["status"] == "your_move":
        w = g["position"].split(); b = [".bBwW".index(c) for c in w[0]]
        E = sum(V[p][s] for s, p in enumerate(b)); M = sum(MV[p] for p in b)
        m = ROOT(b, 1 if w[1] == "b" else -1, int(w[2]))
        g = H("/move", {"game": g["game"], "move": "".join(NM[s] for s in m[0])})
