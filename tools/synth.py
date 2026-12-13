"""Synthetic hand-landmark generator: seeds data/gestures.json and evaluates the classifier offline.

    python -m tools.synth seed      # (re)generate public/seed.json
    python -m tools.synth eval      # accuracy on freshly generated held-out samples

The 21-point layout matches MediaPipe (0 wrist, 1-4 thumb, 5-8 index, 9-12 middle, 13-16 ring, 17-20 pinky),
in image coordinates (x right, y down), units = wrist->middle-MCP length. Features match app.js feat().
"""
import json, math, sys
from pathlib import Path
import numpy as np

DATA = Path(__file__).resolve().parent.parent / "public" / "seed.json"
BASES = {"thumb": (-0.32, -0.25), "index": (-0.30, -0.95), "middle": (0.0, -1.0), "ring": (0.28, -0.93), "pinky": (0.52, -0.82)}
LENS = {"index": (0.42, 0.25, 0.22), "middle": (0.48, 0.30, 0.24), "ring": (0.44, 0.28, 0.23), "pinky": (0.34, 0.20, 0.20)}
SPLAY = {"index": -0.10, "middle": 0.0, "ring": 0.08, "pinky": 0.18}
THUMB_LEN = (0.30, 0.28, 0.25)
THUMB_POSE = {"out": (50, 45, 40), "tuck": (-55, -85, -100), "up": (15, 8, 0)}
# (thumb, index, middle, ring, pinky)
GESTURES = {
    "Hello": ("out", 1, 1, 1, 1), "Yes": ("tuck", 0, 0, 0, 0), "Good": ("up", 0, 0, 0, 0),
    "I": ("tuck", 1, 0, 0, 0), "Peace": ("tuck", 1, 1, 0, 0), "Please": ("tuck", 1, 1, 1, 0),
    "I love you": ("out", 1, 0, 0, 1), "Water": ("tuck", 1, 1, 1, 1), "Help": ("tuck", 0, 0, 0, 1),
    "No": ("tuck", 1, 0, 0, 1), "Thank you": ("out", 1, 0, 0, 0), "Call me": ("out", 0, 0, 0, 1),
    "Doctor": ("out", 1, 1, 0, 0), "Food": ("out", 1, 1, 1, 0),
}
BUILTIN = ["Hello", "Yes", "Good", "I", "Peace", "Please", "I love you"]


def build(spec, rng, curls=None, jitter=1.0, zs=-1.0):
    th, *fs = spec
    P = np.zeros((21, 3))
    tp = np.array(THUMB_POSE[th], float) + rng.normal(0, 6 * jitter, 3)
    pos = np.array([*BASES["thumb"], 0.0]); P[1] = pos
    for k in range(3):
        a = math.radians(tp[k]); L = THUMB_LEN[k]
        pos = pos + np.array([-math.sin(a) * L, -math.cos(a) * L, zs * 0.05 * L]); P[2 + k] = pos
    for fi, name in enumerate(["index", "middle", "ring", "pinky"]):
        c = curls[fi] if curls else (rng.uniform(0, 0.12) if fs[fi] else rng.uniform(0.85, 1.0))
        c = float(np.clip(c + rng.normal(0, 0.04 * jitter), 0, 1))
        phi = SPLAY[name] + rng.normal(0, 0.05 * jitter) + (0.05 if fs[fi] else 0)
        pos = np.array([*BASES[name], 0.0]); i0 = 5 + 4 * fi; P[i0] = pos; cum = 0.0
        for k, (L, a) in enumerate(zip(LENS[name], (1.3, 1.6, 1.0))):
            cum += a * c
            d = np.array([math.sin(phi), -math.cos(cum) * math.cos(phi), zs * math.sin(cum) * 0.8])
            pos = pos + L * d; P[i0 + 1 + k] = pos
    return P


def rot(ax, a):
    c, s = math.cos(a), math.sin(a)
    return np.array({0: [[1, 0, 0], [0, c, -s], [0, s, c]], 1: [[c, 0, s], [0, 1, 0], [-s, 0, c]], 2: [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[ax])


def sample(spec, rng, roll=25, tilt=15, noise=0.015, jitter=1.0, curls=None):
    P = build(spec, rng, curls, jitter, zs=rng.choice([-1.0, 1.0]))
    R = rot(2, math.radians(rng.uniform(-roll, roll))) @ rot(0, math.radians(rng.uniform(-tilt, tilt))) @ rot(1, math.radians(rng.uniform(-tilt, tilt)))
    P = P @ R.T
    if rng.random() < 0.5: P[:, 0] *= -1  # left hand
    P = P + rng.normal(0, noise, P.shape)
    return P


def feat(P):
    """Wrist-centred, palm-scaled, roll-normalised (wrist->middle-MCP points up). Mirrors app.js feat()."""
    d = P - P[0]
    s = math.hypot(d[9, 0], d[9, 1]) or 1.0
    a = math.atan2(d[9, 0], -d[9, 1]); c, sn = math.cos(a), math.sin(a)
    x, y = d[:, 0] * c + d[:, 1] * sn, -d[:, 0] * sn + d[:, 1] * c
    return (np.stack([x, y, d[:, 2]], 1) / s).reshape(-1)


def rules(P):
    w = P[0]; d2 = lambda a, b: math.hypot(*(P[a, :2] - P[b, :2]))
    ext = [d2(t, 0) > d2(t - 2, 0) * 1.15 for t in (8, 12, 16, 20)]
    th = d2(4, 17) > d2(3, 17) * 1.1
    i, m, r, k = ext; n = sum(ext); l = None
    if n == 4: l = "Hello"
    elif n == 0: l = "Good" if th else "Yes"
    elif i and not m and not r and not k: l = "I"
    elif i and m and not r and not k: l = "Peace"
    elif i and m and r and not k: l = "Please"
    if i and not m and not r and k and th: l = "I love you"
    return l


def knn(f, F, L, k=5, thr=3.2):
    d = np.linalg.norm(F - f, axis=1); idx = np.argsort(d)[:k]
    if d[idx[0]] > thr: return None
    votes = {}
    for j in idx: votes[L[j]] = votes.get(L[j], 0) + 1 / (d[j] + 0.05)
    return max(votes, key=votes.get)


def seed(n=60):
    rng = np.random.default_rng(7)
    items = []
    for name, spec in GESTURES.items():
        for _ in range(n):
            items.append({"l": name, "f": [round(float(x), 2) for x in feat(sample(spec, rng))], "s": 1})
    DATA.parent.mkdir(parents=True, exist_ok=True)
    DATA.write_text(json.dumps(items, separators=(",", ":")), "utf-8")
    return len(items)


def load_seed():
    items = json.loads(DATA.read_text("utf-8"))
    return np.array([i["f"] for i in items]), [i["l"] for i in items]


def evaluate(n=100, quiet=False):
    F, L = load_seed(); rng = np.random.default_rng(2024); out = {}
    def run(noise, roll, tilt, jitter=1.0):
        ok = unk = tot = 0; conf = {}
        for name, spec in GESTURES.items():
            for _ in range(n):
                p = knn(feat(sample(spec, rng, roll, tilt, noise, jitter)), F, L); tot += 1
                if p is None: unk += 1
                elif p == name: ok += 1
                else: conf[(name, p)] = conf.get((name, p), 0) + 1
        return ok / tot, unk / tot, conf
    acc, unk, conf = run(0.02, 30, 20, 1.3); out["heldout"] = (acc, unk, conf)
    out["noise"] = {s: run(s, 30, 20, 1.3)[0] for s in (0.01, 0.03, 0.05, 0.08)}
    rb = sum(rules(sample(GESTURES[g], rng, 30, 20, 0.02, 1.3)) == g for g in BUILTIN for _ in range(n)) / (len(BUILTIN) * n)
    out["rules"] = rb
    rej = tot = 0
    for _ in range(600):  # ambiguous half-curled hands should be rejected or at least not trusted
        spec = list(GESTURES.values())[rng.integers(len(GESTURES))]
        p = knn(feat(sample(spec, rng, 30, 20, 0.02, 1.0, curls=list(rng.uniform(0.35, 0.65, 4)))), F, L); tot += 1; rej += p is None
    out["reject_ambiguous"] = rej / tot
    if not quiet:
        print(f"held-out accuracy: {acc:.1%}   unknown: {unk:.1%}   ({len(GESTURES)} classes, {n}/class)")
        for k, v in out["noise"].items(): print(f"  landmark noise {k}: {v:.1%}")
        print(f"rule-based starter set accuracy: {rb:.1%}")
        print(f"ambiguous half-curled hands rejected as unknown: {out['reject_ambiguous']:.1%}")
        print("top confusions:", sorted(conf.items(), key=lambda x: -x[1])[:6])
    return out


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "eval"
    if cmd == "seed": print("seeded %d synthetic samples" % seed())
    else: evaluate()
