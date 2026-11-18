"""B0 ICL core: prior-fitted transformer (TabPFN-style).
Input: support tokens (x,y) + query tokens (x,?). Output: predicted y for query.
Adaptation to a new task = context only (support), NO gradient fine-tune at eval.
~3-5M params, d=128, 4 layers, 8 heads.
"""
from __future__ import annotations
import torch
import torch.nn as nn


class ICLCore(nn.Module):
    def __init__(self, d_in=5, d_model=128, nhead=8, nlayer=4):
        super().__init__()
        self.d_model = d_model
        self.x_proj = nn.Linear(d_in, d_model)
        self.y_proj = nn.Linear(1, d_model)
        self.type_emb = nn.Embedding(2, d_model)  # 0=support, 1=query
        self.pos = nn.Parameter(torch.randn(1, 512, d_model) * 0.02)
        layer = nn.TransformerEncoderLayer(
            d_model, nhead, dim_feedforward=4 * d_model, dropout=0.0,
            batch_first=True, norm_first=True, activation="gelu")
        self.encoder = nn.TransformerEncoder(layer, nlayer)
        self.head = nn.Sequential(nn.LayerNorm(d_model), nn.Linear(d_model, 1))

    def forward(self, sx, sy, qx, support_mask=None):
        # sx (B,k,d_in), sy (B,k), qx (B,m,d_in)
        B, k, _ = sx.shape
        m = qx.shape[1]
        s = self.x_proj(sx) + self.y_proj(sy.unsqueeze(-1)) + self.type_emb.weight[0]
        q = self.x_proj(qx) + self.type_emb.weight[1]
        seq = torch.cat([s, q], dim=1)  # (B, k+m, d)
        seq = seq + self.pos[:, :k + m]
        # causal-ish mask: query can attend support + other queries; support attends support only
        # full attention is fine for ICL (TabPFN uses full); allow all
        h = self.encoder(seq)
        qh = h[:, k:]  # query positions
        return self.head(qh).squeeze(-1)  # (B, m)


def nparams(m):
    return sum(p.numel() for p in m.parameters())


if __name__ == "__main__":
    m = ICLCore()
    print(f"ICLCore params={nparams(m)/1e6:.2f}M")
    sx = torch.randn(2, 16, 5); sy = torch.randn(2, 16); qx = torch.randn(2, 8, 5)
    out = m(sx, sy, qx)
    print("out", tuple(out.shape))