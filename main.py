# Negamax + PVS checkers; 6000-node budget; TT keyed on the no-capture count.
import json,os,urllib.request as UR
KV,INF,NBUD = 260,1000000,6000
def _mk():
  adj,txt,mn,kn = [],[],[],[]
  for s in range(32):
    r,c = s >> 2,((s & 3) << 1) | ((s >> 2) & 1)
    adj.append(tuple((r + dr) * 4 + ((c + df) >> 1) if 0 <= c + df < 8 and 0 <= r + dr < 8 else -1 for df,dr in ((-1,1),(1,1),(-1,-1),(1,-1))))
    txt.append("abcdefgh"[c] + str(r + 1))
    mn.append(100 + 3 * r * r // 5 + 3 * (r == 0) + 2 * ((c in (3,4)) - (c in (0,7))))
    kn.append(KV + (0,1,3,5,5,3,1,0)[r] + 2 * (c in (3,4)))
  return adj,txt,mn,kn
ADJ,TXT,MN,KN = _mk()
VW = (0,100,KV,-100,-KV)
PT = ([0] * 32,MN,KN,[-MN[31 - s] for s in range(32)],[-KN[31 - s] for s in range(32)])
WAY = ((),(0,1),(0,1,2,3),(2,3),(0,1,2,3))
ps = mt = nd = 0; bm = None
TT,HST = {},{}; KIL = [0] * 512
class Out(Exception): pass
def _cr(p,s): return p == 1 and s > 27 or p == 3 and s < 4
def _hop(b,s,p,path,took,out):
  more = False
  for d in WAY[p]:
    mid = ADJ[s][d]
    foe = mid >= 0 and b[mid]
    if foe and (foe < 3) != (p < 3):
      land = ADJ[mid][d]
      if land >= 0 and not b[land]:
        more = True
        b[mid] = 0; path.append(land); took.append(mid)
        if _cr(p,land): out.append((tuple(path),tuple(took),1))
        else: _hop(b,land,p,path,took,out)
        path.pop(); took.pop(); b[mid] = foe
  if not more and took: out.append((tuple(path),tuple(took),0))
def gen(b,sd):
  caps = []
  for s,p in enumerate(b):
    if p and (p < 3) == (sd > 0):
      b[s] = 0; _hop(b,s,p,[s],[],caps); b[s] = p
  if caps: return caps
  quiet = []
  for s,p in enumerate(b):
    if p and (p < 3) == (sd > 0):
      for d in WAY[p]:
        t = ADJ[s][d]
        if t >= 0 and not b[t]: quiet.append(((s,t),(),1 if _cr(p,t) else 0))
  return quiet
def play(b,m):
  global ps,mt
  path,took,cr = m; p = b[path[0]]
  ps -= PT[p][path[0]]; b[path[0]] = 0
  for s in took:
    ps -= PT[b[s]][s]; mt -= VW[b[s]]; b[s] = 0
  np = p + cr
  if cr: mt += VW[np] - VW[p]
  b[path[-1]] = np; ps += PT[np][path[-1]]
def neg(b,sd,dep,a,be,q,ply):
  global nd,bm,ps,mt
  nd += 1
  if nd > NBUD: raise Out
  if q >= 40: return 0
  ms = gen(b,sd)
  if not ms: return -99999 + ply
  if dep <= 0 and not ms[0][1]:
    return (ps + mt * (24 - sum(map(bool,b))) // 32) * sd
  key = dep > 0 and bytes(b) + bytes((sd > 0,q))
  hit = key and TT.get(key)
  if hit and hit[0] >= dep:
    v = hit[1]
    if hit[2] == 0: return v
    if hit[2] == 1: a = max(a,v)
    else: be = min(be,v)
    if a >= be: return v
  a0,best,pk = a,-INF,ms[0]
  ms.sort(key=lambda m: (m == (hit[3] if hit else None),m == KIL[ply],sum(abs(VW[b[s]]) for s in m[1]),m[2],HST.get(m[0],0)),reverse=True)
  for i,m in enumerate(ms):
    keep = b[:],ps,mt
    play(b,m)
    nq = 0 if m[1] else q + 1
    if i == 0: v = -neg(b,-sd,dep - 1,-be,-a,nq,ply + 1)
    else:
      v = -neg(b,-sd,dep - 1,-a - 1,-a,nq,ply + 1)
      if a < v < be: v = -neg(b,-sd,dep - 1,-be,-a,nq,ply + 1)
    b[:],ps,mt = keep
    if v > best: best,pk = v,m
    a = max(a,v)
    if a >= be:
      if not m[1]:
        KIL[ply] = m; HST[m[0]] = HST.get(m[0],0) + dep * dep
      break
  if key and -90000 < best < 90000:
    TT[key] = (dep,best,1 if best >= be else 2 if best <= a0 else 0,pk)
  if ply == 0: bm = pk
  return best
def pick(b,sd,q):
  global nd,bm,ps,mt
  ps = sum(PT[p][s] for s,p in enumerate(b)); mt = sum(VW[p] for p in b)
  ms = gen(b,sd)
  if len(ms) == 1: return ms[0]
  bm,dep = ms[0],1
  while dep < 40:
    nd = 0
    try: neg(b,sd,dep,-INF,INF,q,0)
    except Out: break
    dep += 1
  return bm
def post(route,body):
  return json.load(UR.urlopen(UR.Request(URL + route,data=json.dumps(body).encode(),headers={"content-type": "application/json"})))
URL = os.environ["MAKEFUN_ENV_URL"]
while (g := post("/game",{}))["status"] != "done":
  while g["status"] == "your_move":
    w = g["position"].split(); b = list(map(".bBwW".index,w[0]))
    m = pick(b,1 if w[1] == "b" else -1,int(w[2]))
    g = post("/move",{"game": g["game"],"move": "".join(TXT[s] for s in m[0])})
