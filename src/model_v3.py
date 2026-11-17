"""G0v3 model: artifact-fixed version of ToyLQMv2 (F1 §4).

Fixes vs v2:
1. Support examples are INDIVIDUAL tokens (k tokens), not mean-pooled to 1.
2. fam_cond has 4 entries: AR/NL/SW + UNK (index 3). Training uses random
   family-dropout (p=0.25 -> UNK) so the UNK embedding is trained and the
   model learns to transfer via context rather than a memorized family id.
   Eval on held-out family uses UNK (honest conditioned transfer).
"""
from __future__ import annotations
import math
import torch
import torch.nn as nn
from model_v2 import NumericEmbed, capacity_variants, count_params

FAM_IDX = {"AR": 0, "NL": 1, "SW": 2, "UNK": 3}
MOD_IDX = {"timeseries": 0, "tabular": 1, "irregular": 2}


class ToyLQMv3(nn.Module):
    def __init__(self, d_model=256, nhead=8, nlayer=6, dim_ff=None,
                 n_feat=16, max_len=256, conditioned=True):
        super().__init__()
        self.conditioned = conditioned
        dim_ff = dim_ff or 4 * d_model
        self.ts_embed = NumericEmbed(d_model, max_len)
        self.tab_embed = nn.Linear(n_feat, d_model)
        self.irr_embed = NumericEmbed(d_model, max_len)
        self.fam_cond = nn.Embedding(4, d_model)  # +UNK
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
        h = self.embed(x, modality, dt)
        toks = []
        if self.conditioned:
            fi = FAM_IDX[family]
            f = self.fam_cond(torch.tensor([fi], device=x.device)).unsqueeze(0).expand(x.shape[0], -1, -1)
            m = self.mod_cond(torch.tensor([MOD_IDX[modality]], device=x.device)).unsqueeze(0).expand(x.shape[0], -1, -1)
            toks += [f, m]
        if support is not None:
            sx, sy, sdt = support
            B = x.shape[0]
            k = sx.shape[0]
            if modality == "tabular":
                se = self.tab_embed(sx)                      # (k, d)
            else:
                se = self.embed(sx, modality, sdt).mean(dim=1)  # (k, d) pool over L only
            se = se + self.support_y(sy.unsqueeze(-1))       # (k, d)
            # FIX: k individual support tokens (no mean over k)
            sup_toks = se.unsqueeze(0).expand(B, -1, -1)     # (B, k, d)
            toks.append(sup_toks)
        if toks:
            h = torch.cat(toks + [h], dim=1)
        h = self.encoder(h)
        return self.head(h[:, -1, :]).squeeze(-1)


if __name__ == "__main__":
    for name, d in capacity_variants().items():
        m = ToyLQMv3(d_model=d)
        print(f"{name:12s} d={d:4d} params={count_params(m)/1e6:.2f}M")
    m = ToyLQMv3()
    sx = torch.randn(16, 128); sy = torch.randn(16)
    print("ts fewshot out", tuple(m(torch.randn(4, 128), "timeseries", "UNK",
                                    support=(sx, sy, None)).shape))
    print("tab out", tuple(m(torch.randn(4, 16), "tabular", "AR").shape))