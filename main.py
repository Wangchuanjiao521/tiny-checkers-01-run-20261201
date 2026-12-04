"""Tiny checkers player for the make.fun game harness."""
import json, os, urllib.request as U
R = range
MATE = 100000
CAP = 16000
TT = {}
VAL = [[0] * 120 for _ in R(5)]
CENTER = (0, 1, 2, 3, 3, 2, 1, 0)
BASE = ""
nodes = 0
for s in R(64):
 r, f = divmod(s, 8); q = r * 10 + f + 11
 for p, a in ((1, r), (-1, 7 - r)): VAL[p + 2][q] = (100 + a * 7 + CENTER[f] * 2) * p
 VAL[4][q] = 300 + 4 * (CENTER[f] + CENTER[r]); VAL[0][q] = -VAL[4][q]
class SearchLimit(Exception): pass
def key(b, s): return (bytes(v + 2 for v in b), s)
def dirs(p, s): return (11, 9, -9, -11) if p * p == 4 else (11, 9) if s > 0 else (-9, -11)
def captures(b, q, s, p, path, out):
 n = len(out)
 for o in dirs(p, s):
  j = q + o; l = q + 2 * o
  if b[j] * s in (-1, -2) and b[l] == 0:
   nb = b[:]; nb[q] = nb[j] = 0
   crowned = p * p == 1 and l // 10 in (1, 8)
   nb[l] = 2 * s if crowned else p; np = path + (l,)
   if crowned: out.append(np)
   else: captures(nb, l, s, p, np, out)
 if len(out) == n and len(path) > 1: out.append(path)
def moves(b, s):
 caps = []; own = [q for q, v in enumerate(b) if v * s in (1, 2)]
 for q in own: captures(b, q, s, b[q], (q,), caps)
 return caps or [(q, q + o) for q in own for o in dirs(b[q], s) if b[q + o] == 0]
def is_cap(m): return abs(m[1] - m[0]) > 11
def apply(b, m):
 nb = b[:]; p = nb[m[0]]; nb[m[0]] = 0
 for a, c in zip(m, m[1:]):
  if abs(c - a) > 11: nb[(a + c) // 2] = 0
 nb[m[-1]] = 2 * p if p * p == 1 and m[-1] // 10 in (1, 8) else p
 return nb
def evaluate(b, s):
 sc = 0
 for q, v in enumerate(b):
  if v * v in (1, 4):
   t = 1 if v > 0 else -1
   sc += VAL[v + 2][q] + t * 2 * sum(b[q + o] == 0 for o in dirs(v, t))
 return sc * s
def order(ms):
 return sorted(ms, key=len, reverse=True)
def negamax(b, s, d, al, be, hmc):
 global nodes; nodes += 1
 if nodes > CAP: raise SearchLimit
 if hmc >= 40: return 0
 ms = moves(b, s)
 if not ms: return -MATE - d
 cap = is_cap(ms[0])
 if d <= 0 and not cap: return evaluate(b, s)
 k = key(b, s); e = TT.get(k)
 if e and e[0] >= d: return e[1]
 a0 = al; best = -MATE - 1; nh = 0 if cap else hmc + 1
 for m in order(ms):
  sc = -negamax(apply(b, m), -s, d - 1, -be, -al, nh)
  if sc > best: best = sc
  al = max(al, best)
  if al >= be: break
 if a0 < best < be: TT[k] = (d, best)
 return best
def text(m): return "".join(chr(96 + x % 10) + str(x // 10) for x in m)
def parse(s): return tuple(ord(s[i + 1]) * 10 - 480 + ord(s[i]) - 96 for i in R(0, len(s) - 1, 2))
def choose(b, s, allowed=None, seen=None):
 global nodes; TT.clear(); ms = moves(b, s)
 if allowed:
  allowed_set = set(allowed)
  ms = [m for m in ms if text(m) in allowed_set] or [parse(x) for x in allowed]
 if len(ms) < 2: return ms[0] if ms else None
 best = ms[0]; nodes = 0
 try:
  for d in R(1, 24):
   rb, rs = best, -MATE - 1
   for m in order(ms):
    nb = apply(b, m)
    sc = -negamax(nb, -s, d - 1, -MATE - 1, MATE + 1, 0 if is_cap(m) else 1)
    if seen and key(nb, -s) in seen: sc += 60 if sc < 0 else -60
    if sc > rs: rs, rb = sc, m
   best = rb
 except SearchLimit: pass
 return best
def walk(o):
 yield o
 for v in (o.values() if isinstance(o, dict) else o if isinstance(o, list) else ()): yield from walk(v)
def is_move(s): return isinstance(s, str) and len(s) > 3 and all(x in "abcdefgh" and y in "12345678" for x, y in zip(s[::2], s[1::2]))
def legal_moves(st): return next((o for o in walk(st) if isinstance(o, list) and o and all(is_move(x) for x in o)), None)
def calibrate(st, legal):
 best = None; bs = -9; ls = set(legal or [])
 for s in [o for o in walk(st) if isinstance(o, str) and len(o) > 31]:
  for mp in ("oO+*", "xXoO"):
   d = dict(zip(mp, (1, 2, -1, -2))); cs = [c for c in s if c in d or c in ".- "]
   if len(cs) != 64: continue
   for flipped in (True, False):
    cand = [9] * 120
    for i, c in enumerate(cs): cand[11 + i % 8 + (70 - i // 8 * 10 if flipped else i // 8 * 10)] = d.get(c, 0)
    for swapped in (False, True):
     bb = [v if v == 9 else -v for v in cand] if swapped else cand
     if legal:
      f = parse(legal[0])[0]
      if bb[f] not in (1, 2, -1, -2): continue
      sd = 1 if bb[f] > 0 else -1; mine = {text(m) for m in moves(bb, sd)}; sc = len(mine & ls) - len(mine ^ ls)
     else: sd, sc = 1, 0
     if sc > bs: bs = sc; best = (bb, sd)
 return best or (None, 1)
def post(p, pay):
 try: return json.loads(U.urlopen(U.Request(BASE + p, data=json.dumps(pay).encode(), headers={"Content-Type": "application/json"})).read() or b"{}")
 except Exception: return None
def main():
 global BASE; BASE = os.environ.get("MAKEFUN_ENV_URL", "").rstrip("/")
 if not BASE: return
 st = post("/game", {}); seen = set(); empty = 0
 while st is not None:
  legal = legal_moves(st)
  if legal == []:
   empty += 1
   if empty > 1: break
   st = post("/game", {}); continue
  empty = 0; b, s = calibrate(st, legal)
  if b is None:
   st = post("/move", {"move": legal[0]}) if legal else None; continue
  seen.add(key(b, s)); ch = choose(b, s, legal, seen)
  if ch is None: break
  st = post("/move", {"move": text(ch)})
if __name__ == "__main__": main()
