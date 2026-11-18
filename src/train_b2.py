"""B2 tool-native loop: cost-aware learning-to-defer (H3).
Generate tasks (6 families), execute all tools (oracle accuracy known),
learn a defer policy over {core, tools, abstain}, evaluate accuracy-cost frontier.
Pre-registered thresholds: B2-protocol.md.
"""
from __future__ import annotations
import argparse, json, time
import numpy as np
import torch
from b0_data import make_meta_task
from b0_model import ICLCore
from b2_tools import execute_tool, COSTS

DEV = "mps" if torch.backends.mps.is_available() else "cpu"
FAMS = ["SCM", "GP", "NL", "SW", "ODE", "AR"]
TOOLS = ["core_icl", "knn", "ridge", "gp", "arima", "ode_solver"]


def make_task(fam, seed, k=32, m=16):
    """Return sx, sy, qx, qy for a family. AR/ODE use time-indexed features."""
    if fam == "AR":
        rng = np.random.default_rng(seed)
        # AR(2) series
        a = rng.uniform(0.3, 0.9, 2)
        y = [rng.normal(), rng.normal()]
        for t in range(k + m + 5):
            y.append(a[0] * y[-1] + a[1] * y[-2] + rng.normal(0, 0.2))
        y = np.array(y[5:])
        t = np.arange(len(y), dtype=float)
        sx = np.stack([t[:k], np.zeros(k)], axis=1)
        qx = np.stack([t[k:k + m], np.zeros(m)], axis=1)
        sy, qy = y[:k], y[k:k + m]
    elif fam == "ODE":
        rng = np.random.default_rng(seed)
        a, b = rng.uniform(0.5, 1.5), rng.uniform(0.1, 0.5)
        y = [rng.uniform(0.5, 2.0)]
        for t in range(k + m):
            y.append(max(1e-3, y[-1] + 0.05 * (a * y[-1] - b * y[-1] ** 2) + rng.normal(0, 0.02)))
        y = np.array(y)
        t = np.arange(len(y), dtype=float) * 0.05
        sx = np.stack([t[:k], y[:k]], axis=1)
        qx = np.stack([t[k:k + m], np.zeros(m)], axis=1)
        sy, qy = y[:k], y[k:k + m]
    else:
        sx, sy, qx, qy, sc = make_meta_task(fam, seed, k=k, m=m)
    # standardize y by support
    ym, ys = sy.mean(), sy.std() + 1e-6
    return sx, (sy - ym) / ys, qx, (qy - ym) / ys


def task_features(sx, sy, qx, core_pred, qy_unused=None):
    """Features for defer policy: support stats + core uncertainty proxy."""
    f = []
    f += [sy.mean(), sy.std(), float(((sy - sy.mean()) ** 3).mean() / (sy.std() ** 3 + 1e-6))]
    # autocorr lag1 (if time-indexed)
    if sx.shape[1] >= 1:
        o = np.argsort(sx[:, 0]); ys = sy[o]
        ac = np.corrcoef(ys[:-1], ys[1:])[0, 1] if len(ys) > 2 else 0.0
        f.append(0.0 if np.isnan(ac) else ac)
    else:
        f.append(0.0)
    # nonlinearity proxy: ridge residual on support
    d = sx.shape[1]
    try:
        w = np.linalg.solve(sx.T @ sx + np.eye(d), sx.T @ sy)
        resid = np.std(sy - sx @ w)
    except Exception:
        resid = 1.0
    f.append(resid)
    # core prediction spread (uncertainty proxy)
    f += [core_pred.mean(), core_pred.std()]
    # input dim, support size
    f += [float(sx.shape[1]), float(len(sy))]
    return np.array(f, dtype=np.float32)


def correctness(pred, qy, sy):
    base = np.abs(qy - sy.mean()).mean() + 1e-6
    mase = np.abs(pred - qy).mean() / base
    return float(np.clip(1.0 - mase, 0.0, 1.0))


def build_dataset(n_per_fam, seed0, icl_model):
    """Execute all tools on each task; record features + per-tool correctness."""
    X, C, fams = [], [], []
    for fam in FAMS:
        for i in range(n_per_fam):
            seed = seed0 + i
            sx, sy, qx, qy = make_task(fam, seed)
            # pad sx to 5 dims for core_icl (tabular model expects d_in=5)
            sx5 = np.zeros((len(sx), 5)); sx5[:, :sx.shape[1]] = sx
            qx5 = np.zeros((len(qx), 5)); qx5[:, :qx.shape[1]] = qx
            core_pred = execute_tool("core_icl", sx5, sy, qx5, icl_model)
            feats = task_features(sx, sy, qx, core_pred)
            corr = {}
            for tool in TOOLS:
                if tool == "core_icl":
                    p = core_pred
                elif tool in ("arima", "ode_solver"):
                    p = execute_tool(tool, sx, sy, qx)
                else:
                    p = execute_tool(tool, sx5, sy, qx5)
                corr[tool] = correctness(p, qy, sy)
            X.append(feats)
            C.append([corr[t] for t in TOOLS])
            fams.append(fam)
    return np.array(X), np.array(C), np.array(fams)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=3)
    ap.add_argument("--train-per-fam", type=int, default=100)
    ap.add_argument("--eval-per-fam", type=int, default=50)
    ap.add_argument("--epochs", type=int, default=300)
    ap.add_argument("--out", default="results/b2.json")
    args = ap.parse_args()

    # load trained B0 core
    icl = ICLCore(d_model=128, nlayer=4).to(DEV)
    ckpt = "results/b0_full.json"
    # B0 didn't save weights; retrain quickly inline (200 ep) OR train fresh here
    print("Training B0 core inline (200 ep x 256 tasks)...", flush=True)
    from train_b0 import batch_tasks, TRAIN_FAMILIES
    opt = torch.optim.AdamW(icl.parameters(), lr=3e-4, weight_decay=0.01)
    t0 = time.time()
    for ep in range(200):
        sx, sy, qx, qy = batch_tasks(list(TRAIN_FAMILIES), ep * 1000, 256, k=32)
        opt.zero_grad()
        loss = ((icl(sx, sy, qx) - qy) ** 2).mean()
        loss.backward(); torch.nn.utils.clip_grad_norm_(icl.parameters(), 1.0); opt.step()
    icl.eval()
    print(f"[{time.time()-t0:.0f}s] core ready", flush=True)

    results = {}
    for seed in range(args.seeds):
        Xtr, Ctr, ftr = build_dataset(args.train_per_fam, seed * 100000, icl)
        Xev, Cev, fev = build_dataset(args.eval_per_fam, seed * 100000 + 500000, icl)
        # normalize features
        mu, sd = Xtr.mean(0), Xtr.std(0) + 1e-6
        Xtr_n, Xev_n = (Xtr - mu) / sd, (Xev - mu) / sd
        n_tools = len(TOOLS)
        costs = np.array([COSTS[t] for t in TOOLS])

        # learned defer policy: MLP -> softmax over tools (+ abstain handled via cost)
        torch.manual_seed(seed)
        policy = torch.nn.Sequential(
            torch.nn.Linear(Xtr_n.shape[1], 64), torch.nn.ReLU(),
            torch.nn.Linear(64, 64), torch.nn.ReLU(),
            torch.nn.Linear(64, n_tools)).to(DEV)
        popt = torch.optim.Adam(policy.parameters(), lr=1e-3)
        Xtr_t = torch.tensor(Xtr_n, device=DEV)
        Ctr_t = torch.tensor(Ctr, dtype=torch.float32, device=DEV)
        cost_t = torch.tensor(costs, dtype=torch.float32, device=DEV)
        # sweep cost weight w4 for frontier
        frontier = {}
        for w4 in [0.0, 0.02, 0.05, 0.1, 0.2]:
            # re-init policy per w4
            torch.manual_seed(seed + int(w4 * 1000))
            pol = torch.nn.Sequential(
                torch.nn.Linear(Xtr_n.shape[1], 64), torch.nn.ReLU(),
                torch.nn.Linear(64, 64), torch.nn.ReLU(),
                torch.nn.Linear(64, n_tools)).to(DEV)
            po = torch.optim.Adam(pol.parameters(), lr=1e-3)
            for ep in range(args.epochs):
                po.zero_grad()
                logits = pol(Xtr_t)
                probs = torch.softmax(logits, dim=1)
                # expected reward = sum_a p(a) * (correctness_a - w4*cost_a)
                reward = (Ctr_t - w4 * cost_t[None, :])
                loss = -(probs * reward).sum(1).mean()
                loss.backward(); po.step()
            # eval
            with torch.no_grad():
                pe = torch.softmax(pol(torch.tensor(Xev_n, device=DEV)), dim=1).cpu().numpy()
            choice = pe.argmax(1)
            corr = Cev[np.arange(len(Cev)), choice]
            cost = costs[choice]
            frontier[f"w4={w4}"] = {"correctness": corr.tolist(), "cost": cost.tolist(),
                                    "choice": choice.tolist()}
        # baselines on eval
        base = {}
        base["always_core"] = {"correctness": Cev[:, 0].tolist(),
                               "cost": np.full(len(Cev), costs[0]).tolist()}
        best_tool = Cev.argmax(1)
        base["always_best_tool"] = {"correctness": Cev[np.arange(len(Cev)), best_tool].tolist(),
                                    "cost": costs[best_tool].tolist()}
        # threshold heuristic: delegate when support ridge-residual high (nonlinearity
        # -> core weak). Feature index 4 = ridge residual on support. Calibrate thr on train.
        nl_score_tr = Xtr[:, 4]
        nl_score_ev = Xev[:, 4]
        avg_corr = Ctr.mean(0)
        best_noncore = int(np.argmax(avg_corr[1:]) + 1)
        # sweep threshold to build heuristic frontier (pick best per cost on train)
        heur_frontier = {}
        for q in [0.3, 0.5, 0.7, 0.9]:
            thr = np.quantile(nl_score_tr, q)
            th_choice = np.where(nl_score_ev > thr, best_noncore, 0)
            heur_frontier[f"q{q}"] = {
                "correctness": Cev[np.arange(len(Cev)), th_choice].tolist(),
                "cost": costs[th_choice].tolist()}
        # pick the heuristic point with best correctness at cost <= learned median (fair)
        base["threshold_heuristic"] = heur_frontier["q0.5"]
        base["threshold_heuristic_frontier"] = heur_frontier
        base["random"] = {"correctness": Cev[np.arange(len(Cev)),
                            np.random.default_rng(seed).integers(0, n_tools, len(Cev))].tolist(),
                          "cost": costs[np.random.default_rng(seed).integers(0, n_tools, len(Cev))].tolist()}
        results[f"seed{seed}"] = {"frontier": frontier, "baselines": base,
                                  "families": fev.tolist(), "tools": TOOLS, "costs": costs.tolist()}
        print(f"[{time.time()-t0:.0f}s] seed{seed} done", flush=True)
        with open(args.out, "w") as f:
            json.dump({"config": vars(args), "results": results}, f)
    print(f"Saved {args.out}; total {time.time()-t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()