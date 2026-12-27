#!/usr/bin/env python3
"""Render assets/pareto-frontier.svg from catalog.json."""
import json
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
cat = json.load(open(os.path.join(ROOT, "catalog.json")))
machines = cat["machines"]

STYLE = {
    "t4": ("o", "#6c757d", ""),
    "l4": ("s", "#364152", ""),
    "g4-quarter": ("^", "#c84b31", ""),
    "g4-half": ("D", "#b85d19", ""),
    "cr-half": ("D", "#d97706", ""),
    "g4-full": ("P", "#1f7a6e", ""),
    "cr-full": ("v", "#52606d", ""),
    "a100": ("X", "#9aa5b1", ""),
}
MODE_LABEL = {"spot": "Spot", "flex-start": "Flex", "on-demand": "OD", "serverless": "active"}
for mk, (_, _, _) in list(STYLE.items()):
    m = machines[mk]
    price = m["best_usd_hr"]
    gpu = m["gpu_name"].replace("RTX PRO 6000", "RTX 6000")
    mode = MODE_LABEL[m["best_price_mode"]]
    label = f"{gpu} {m['vram_gb']} GB ({m['gcp_short']} · ${price:.2f}/h {mode})"
    STYLE[mk] = (STYLE[mk][0], STYLE[mk][1], label)

pts = []
for r in cat["recipes"]:
    if r.get("aa_v5") is None or not r.get("usd_per_m_out_best"):
        continue
    pts.append({
        "key": r["machine_key"], "id": r["id"], "model": r["model"],
        "aa": r["aa_v5"], "cost": r["usd_per_m_out_best"],
        "tps": r["decode_thinking_off_tps"], "ctx": r["ctx"],
    })

front = []
for p in sorted(pts, key=lambda x: (x["cost"], -x["aa"])):
    if not front or p["aa"] > max(q["aa"] for q in front):
        front.append(p)

fig, ax = plt.subplots(figsize=(12, 6.6), dpi=72)
fig.subplots_adjust(left=0.07, right=0.99, top=0.86, bottom=0.15)

ax.set_xscale("log")
ax.set_xlim(0.55, 18.5)
ax.set_ylim(0, 46)

ax.plot([p["cost"] for p in front], [p["aa"] for p in front],
        color="#c84b31", lw=2.2, zorder=2)

for p in pts:
    m, c, _ = STYLE[p["key"]]
    size = 26 + max(0, p["tps"]) * 0.13
    ax.scatter(p["cost"], p["aa"], s=size, marker=m, color=c,
               edgecolors="white", linewidths=0.8, zorder=3)

ax.set_xlabel("Cost per million output tokens (USD, us-central1, log scale)",
              fontsize=10.5, fontweight="bold", labelpad=10)
ax.set_ylabel("Intelligence (Artificial Analysis Index v5.0)",
              fontsize=10.5, fontweight="bold", labelpad=10)
ax.grid(True, which="major", color="#e5e7eb", lw=0.9, zorder=0)
ax.set_axisbelow(True)
ax.set_xticks([1, 2, 3, 5, 8, 12, 16])
ax.set_xticklabels(["$1", "$2", "$3", "$5", "$8", "$12", "$16"])
ax.set_yticks([0, 5, 10, 15, 20, 25, 30, 35, 40, 45])
ax.minorticks_off()
ax.tick_params(axis="both", labelsize=9.5, length=3, colors="#111827")
for side in ["top", "right"]:
    ax.spines[side].set_visible(False)
for side in ["left", "bottom"]:
    ax.spines[side].set_color("#111827")
    ax.spines[side].set_linewidth(0.9)

handles = [Line2D([0], [0], marker=STYLE[k][0], color="none",
                  markerfacecolor=STYLE[k][1], markeredgecolor="white",
                  markersize=7, label=STYLE[k][2]) for k in STYLE]
ax.legend(handles=handles, loc="lower center", bbox_to_anchor=(0.5, 1.015),
          ncol=4, frameon=False, fontsize=7.4, handletextpad=0.25,
          columnspacing=0.9, labelspacing=0.35)

by_id = {p["id"]: p for p in pts}

def label(rid, title, show_tps=True):
    p = by_id[rid]
    m = machines[p["key"]]
    gpu = m["gpu_name"].replace("RTX PRO 6000", "RTX 6000")
    sub = f"{gpu} · ${p['cost']:.2f}/M"
    if show_tps:
        sub += f" · {round(p['tps'])} t/s"
    return title, sub

ann = [
    ("g4-quarter-gemma4-e4b-mtp", "Gemma-4-E4B MTP", False, (0.82, 9.2), "left"),
    ("g4-quarter-nanbeige43-3b-q4km-dflash2", "Nanbeige4.3-3B DFlash2", True, (0.80, 17.4), "left"),
    ("g4-quarter-qwen4-35b-a3b-iq4xs", "Qwen4-35B-A3B", True, (1.62, 22.8), "left"),
    ("g4-half-flashnext-iq1s", "Qwen3.8-Flash-Next 125B", True, (1.95, 31.2), "center"),
    ("g4-quarter-muse15-q4kxl-dflash2-fp16kv", "Muse-Glimmer-1.5-30B", True, (2.15, 37.1), "center"),
    ("g4-full-nanbeige43-3b-q4km-dflash2", "Nanbeige4.3-3B 512K", True, (1.60, 11.4), "center"),
    ("g4-full-muse15-q4kxl-dflash2", "Muse-Glimmer-1.5-30B 1M ctx", True, (3.50, 31.9), "center"),
    ("g4-full-nemotron35-super-120b", "Nemotron 120B 1M ctx", False, (4.15, 10.6), "left"),
    ("g4-full-ling33-flash-iq1m", "Ling-3.3-flash", True, (5.4, 43.2), "center"),
]

for rid, title, show_tps, (tx, ty), ha in ann:
    p = by_id[rid]
    t, sub = label(rid, title, show_tps)
    ax.annotate(f"{t}\n{sub}", xy=(p["cost"], p["aa"]),
                xytext=(tx, ty), textcoords="data",
                fontsize=7.6, color="#111827", ha=ha, va="center",
                arrowprops=dict(arrowstyle="-", color="#6b7280", lw=0.8,
                                shrinkA=2, shrinkB=3),
                zorder=5)

out = os.path.join(ROOT, "assets/pareto-frontier.svg")
fig.savefig(out, format="svg", facecolor="white")
print("wrote", out, "frontier:", [(p["model"], p["aa"], p["cost"]) for p in front])
