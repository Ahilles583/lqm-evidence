"""G0v2 model: capacity-matched, family+modality conditioning, few-shot ICL.

Capacity alignment: specialist uses d_model=D. joint-eq uses d_model=D*sqrt(2)
so that params ~= 2x (Transformer params scale ~ d_model^2), giving ~equal
capacity PER trained family (2 families). joint-big uses 2*D (~4x params).
Conditioning = family token + modality token (richer than v1's modality-only).
Few-shot: k support examples of held-out family prepended as context tokens.
"""
from __future__ import annotations
import math
import torch
import torch.nn as nn

FAM_IDX = {"AR": 0, "NL": 1, "SW": 2}
MOD_IDX = {"timeseries": 0, "tabular": 1, "irregular": 2}


class NumericEmbed(nn.Module):
    def __init__(self, d, max_len=256):
        super().__init__()
        self.val = nn.Linear(1, d); self.pos = nn.Embedding(max_len, d)
        self.dt = nn.Linear(1, d)
    def forward(self, x, dt=None):
        B, L = x.shape
        h = self.val(x.unsqueeze(-1)) + self.pos(torch.arange(L, device=x.device)).unsqueeze(0)
        if dt is not None:
            h = h + self.dt(dt.unsqueeze(-1))
        return h


class ToyLQMv2(nn.Module):
    def __init__(self, d_model=256, nhead=8, nlayer=6, dim_ff=None,
                 n_feat=16, max_len=256, conditioned=True):
        super().__init__()
        self.conditioned = conditioned
        dim_ff = dim_ff or 4*d_model
        self.ts_embed = NumericEmbed(d_model, max_len)
        self.tab_embed = nn.Linear(n_feat, d_model)
        self.irr_embed = NumericEmbed(d_model, max_len)
        self.fam_cond = nn.Embedding(3, d_model)
        self.mod_cond = nn.Embedding(3, d_model)
        self.support_y = nn.Linear(1, d_model)
        enc = nn.TransformerEncoderLayer(d_model, nhead, dim_ff, dropout=0.1,
                                         batch_first=True, norm_first=True, activation="gelu")
        self.encoder = nn.TransformerEncoder(enc, nlayer)
        self.head = nn.Sequential(nn.LayerNorm(d_model), nn.Linear(d_model, d_model),
                                  nn.GELU(), nn.Linear(d_model, 1))

    def embed(self, x, modality, dt=None):
        if modality == "tabular":
            return self.tab_embed(x).unsqueeze(1)
        if modality == "irregular":
            return self.irr_embed(x, dt)
        return self.ts_embed(x)

    def forward(self, x, modality, family, dt=None, support=None):
        # support: optional few-shot (x_s, y_s, dt_s) of SAME modality, held-out family
        h = self.embed(x, modality, dt)
        toks = []
        if self.conditioned:
            f = self.fam_cond(torch.tensor([FAM_IDX[family]], device=x.device)).unsqueeze(0).expand(x.shape[0], -1, -1)
            m = self.mod_cond(torch.tensor([MOD_IDX[modality]], device=x.device)).unsqueeze(0).expand(x.shape[0], -1, -1)
            toks += [f, m]
        if support is not None:
            sx, sy, sdt = support
            B = x.shape[0]
            k = sx.shape[0]
            # embed support examples (k, ...) -> (k, L, d) or (k, 1, d), mean-pool to (k, d)
            if modality == "tabular":
                se = self.tab_embed(sx)            # (k, d)
            else:
                se = self.embed(sx, modality, sdt).mean(dim=1)  # (k, d)
            se = se + self.support_y(sy.unsqueeze(-1))          # (k, d)
            # one aggregated support token per batch element
            sup_tok = se.mean(dim=0, keepdim=True).unsqueeze(0).expand(B, -1, -1)  # (B,1,d)
            toks.append(sup_tok)
        if toks:
            h = torch.cat(toks + [h], dim=1)
        h = self.encoder(h)
        return self.head(h[:, -1, :]).squeeze(-1)


def count_params(m):
    return sum(p.numel() for p in m.parameters())


def capacity_variants(base_d=192, nhead=8):
    """specialist=D; joint-eq~2x params; joint-big~4x params (params ~ d^2).
    Round d to multiple of nhead so MultiheadAttention is valid."""
    def rnd(d):
        return int(round(d / nhead) * nhead)
    return {
        "specialist": rnd(base_d),
        "joint_eq": rnd(base_d*math.sqrt(2)),
        "joint_big": rnd(base_d*2),
    }


if __name__ == "__main__":
    for name, d in capacity_variants().items():
        m = ToyLQMv2(d_model=d)
        print(f"{name:12s} d={d:4d} params={count_params(m)/1e6:.2f}M")
    m = ToyLQMv2()
    print("ts out", tuple(m(torch.randn(4,128), "timeseries", "AR").shape))
    print("tab out", tuple(m(torch.randn(4,16), "tabular", "NL").shape))