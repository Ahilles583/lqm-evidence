"""G8 usefulness test (pre-registered): does adding V_learn to defer reward shift the
accuracy-cost frontier vs B2 learned w4=0.05 (0.4463@2.053)?
GO: +>=0.02 correctness at cost <=2.2. Policy trained on train, eval on eval, 3 seeds.
Reward = correctness - w4*cost + wv*V_learn_score (V_learn trained on train only).
"""
import json, numpy as np, sys, torch, torch.nn as nn
sys.path.insert(0, "src")
from g8_verifiers import build_verifier_dataset, train_learned_verifier, TOOLS, FAMS
from b2_tools import COSTS

DEV = "mps" if torch.backends.mps.is_available() else "cpu"
costs = np.array([COSTS[t] for t in TOOLS], dtype=np.float32)
d = json.load(open("results/g8_preds.json"))


def task_level(recs, verifier_scores):
    """Aggregate (task,tool) rows to task-level: X(task), C(task,tool), V(task,tool)."""
    n = len(recs); nt = len(TOOLS)
    X = np.array([r["feats"] for r in recs], dtype=np.float32)
    C = np.array([[r["corr"][t] for t in TOOLS] for r in recs], dtype=np.float32)
    V = verifier_scores.reshape(n, nt)
    return X, C, V


def train_policy(Xtr, Ctr, Vtr, w4, wv, seed, epochs=300):
    mu, sd = Xtr.mean(0), Xtr.std(0) + 1e-6
    Xn = (Xtr - mu) / sd
    torch.manual_seed(seed)
    pol = nn.Sequential(nn.Linear(Xn.shape[1], 64), nn.ReLU(),
                        nn.Linear(64, 64), nn.ReLU(), nn.Linear(64, len(TOOLS))).to(DEV)
    opt = torch.optim.Adam(pol.parameters(), lr=1e-3)
    Xt = torch.tensor(Xn, device=DEV)
    Ct = torch.tensor(Ctr, device=DEV)
    Vt = torch.tensor(Vtr, dtype=torch.float32, device=DEV)
    ct = torch.tensor(costs, device=DEV)
    for ep in range(epochs):
        opt.zero_grad()
        probs = torch.softmax(pol(Xt), dim=1)
        reward = Ct - w4 * ct[None, :] + wv * Vt
        loss = -(probs * reward).sum(1).mean()
        loss.backward(); opt.step()
    return pol, mu, sd


def eval_policy(pol, mu, sd, Xev, Cev):
    Xn = (Xev - mu) / sd
    with torch.no_grad():
        pe = torch.softmax(pol(torch.tensor(Xn, device=DEV)), dim=1).cpu().numpy()
    ch = pe.argmax(1)
    corr = Cev[np.arange(len(Cev)), ch]
    cost = costs[ch]
    return float(corr.mean()), float(cost.mean())


out = {}
for skey, s in d["seeds"].items():
    seed = int(skey[-1])
    Xtr, sr, sb, so, Ctr, ftr, ttr = build_verifier_dataset(s["train"])
    Xev, sre, sbe, soe, Cev, fev, tev = build_verifier_dataset(s["eval"])
    # train verifier on TRAIN rows only; score TRAIN and EVAL rows separately
    vtr = train_learned_verifier(Xtr, Ctr, Xtr, seed=seed)
    vev = train_learned_verifier(Xtr, Ctr, Xev, seed=seed)
    Xt, Ct, Vt = task_level(s["train"], vtr)
    Xe, Ce, Ve = task_level(s["eval"], vev)
    res = {}
    for wv in [0.0, 0.05, 0.1, 0.2]:
        pol, mu, sd = train_policy(Xt, Ct, Vt, w4=0.05, wv=wv, seed=seed + int(wv * 1000))
        c, k = eval_policy(pol, mu, sd, Xe, Ce)
        res[f"wv={wv}"] = {"corr": c, "cost": k}
    out[skey] = res
    line = " ".join(f"{k}:{v['corr']:.4f}@{v['cost']:.2f}" for k, v in res.items())
    print(f"{skey} {line}", flush=True)

agg = {}
for wv in [0.0, 0.05, 0.1, 0.2]:
    cs = [out[s][f"wv={wv}"]["corr"] for s in out]
    ks = [out[s][f"wv={wv}"]["cost"] for s in out]
    agg[f"wv={wv}"] = {"mean_corr": float(np.mean(cs)), "mean_cost": float(np.mean(ks))}
print("\n=== AGG (B2 learned ref 0.4463@2.053; GO: +>=0.02 corr @ cost<=2.2) ===")
for k, a in agg.items():
    print(f"{k:10s} corr={a['mean_corr']:.4f} cost={a['mean_cost']:.3f}")
json.dump({"per_seed": out, "aggregate": agg,
           "reference": {"corr": 0.4463, "cost": 2.053},
           "GO_threshold": {"delta_corr": 0.02, "max_cost": 2.2}},
          open("results/g8_usefulness.json", "w"), indent=2)
print("Saved results/g8_usefulness.json")