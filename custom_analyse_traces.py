"""
IPMPI Trace Analysis Script
============================
Analyses comm_trace-*.txt files produced by libipmpi.so
Works with np=2 and np=4 traces.

Usage (Windows):
    python analyse_traces.py <trace_dir> <num_ranks> <output_prefix>

Examples:
    python analyse_traces.py traces\\np2_clean 2 results_np2
    python analyse_traces.py traces\\np4 4 results_np4

Produces:
    <output_prefix>_p2p_msgsize.png    - P2P message size distribution
    <output_prefix>_p2p_latency.png    - P2P latency CDF per rank
    <output_prefix>_coll_latency.png   - Collective latency over time + CDF
    <output_prefix>_coll_breakdown.png - Collective type breakdown
    <output_prefix>_summary.txt        - Text summary of key stats
"""

import os
import sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

# ── argument parsing ──────────────────────────────────────────────────────────
if len(sys.argv) < 4:
    print("Usage: python analyse_traces.py <trace_dir> <num_ranks> <output_prefix>")
    sys.exit(1)

TRACE_DIR  = sys.argv[1]
NUM_RANKS  = int(sys.argv[2])
OUT_PREFIX = sys.argv[3]

if not os.path.exists(TRACE_DIR):
    print(f"ERROR: trace directory '{TRACE_DIR}' does not exist.")
    sys.exit(1)

print(f"\nAnalysing {NUM_RANKS} ranks from: {TRACE_DIR}")
print(f"Output prefix : {OUT_PREFIX}")
print("-" * 55)

# ── load all trace files ──────────────────────────────────────────────────────
all_data = {}
for rank in range(NUM_RANKS):
    fname = os.path.join(TRACE_DIR, f"comm_trace-{rank}.txt")
    if not os.path.exists(fname):
        print(f"WARNING: missing {fname}")
        continue
    df = pd.read_csv(fname)
    df.columns = df.columns.str.strip()
    all_data[rank] = df

print(f"Loaded {len(all_data)} rank trace files.")

# split P2P vs collectives (src < 0 = collective in IPMPI)
p2p_data  = {r: df[df['src'] >= 0].copy() for r, df in all_data.items()}
coll_data = {r: df[df['src'] <  0].copy() for r, df in all_data.items()}

all_p2p  = pd.concat(p2p_data.values(),  ignore_index=True)
all_coll = pd.concat(coll_data.values(), ignore_index=True)

print(f"Total P2P events        : {len(all_p2p)}")
print(f"Total collective events : {len(all_coll)}")

COLORS = ['#2E5FAC', '#E05C2A', '#2AA876', '#9B59B6']

# ── PLOT 1: P2P message size distribution ────────────────────────────────────
print("\n[1/4] P2P message size distribution...")

fig, axes = plt.subplots(1, 2, figsize=(12, 5))
fig.suptitle(f'P2P Message Size Distribution  (np={NUM_RANKS}, Azure 2-node Ethernet)',
             fontsize=12, fontweight='bold')

axes[0].hist(all_p2p['msg_size'], bins=50, color='#2E5FAC', edgecolor='white', alpha=0.85)
axes[0].set_xlabel('Message Size (bytes)')
axes[0].set_ylabel('Count')
axes[0].set_title('Overall Message Size Histogram')
axes[0].set_yscale('log')
axes[0].grid(True, alpha=0.3)

for rank in range(NUM_RANKS):
    if rank in p2p_data and len(p2p_data[rank]) > 0:
        sizes = np.sort(p2p_data[rank]['msg_size'].values)
        cdf   = np.arange(1, len(sizes) + 1) / len(sizes)
        axes[1].plot(sizes, cdf, label=f'Rank {rank}', color=COLORS[rank % len(COLORS)])
axes[1].set_xlabel('Message Size (bytes)')
axes[1].set_ylabel('CDF')
axes[1].set_title('Message Size CDF per Rank')
axes[1].set_xscale('log')
axes[1].legend()
axes[1].grid(True, alpha=0.3)

plt.tight_layout()
out = f"{OUT_PREFIX}_p2p_msgsize.png"
plt.savefig(out, dpi=150)
plt.close()
print(f"  Saved: {out}")

# ── PLOT 2: P2P latency ───────────────────────────────────────────────────────
print("\n[2/4] P2P latency analysis...")

fig, axes = plt.subplots(1, 2, figsize=(12, 5))
fig.suptitle(f'P2P Latency Analysis  (np={NUM_RANKS}, Azure 2-node Ethernet)',
             fontsize=12, fontweight='bold')

for rank in range(NUM_RANKS):
    if rank in p2p_data and len(p2p_data[rank]) > 0:
        lat = np.sort(p2p_data[rank]['duration'].values)
        cdf = np.arange(1, len(lat) + 1) / len(lat)
        axes[0].plot(lat, cdf, label=f'Rank {rank}', color=COLORS[rank % len(COLORS)])
axes[0].set_xlabel('Latency (µs)')
axes[0].set_ylabel('CDF')
axes[0].set_title('P2P Latency CDF per Rank')
axes[0].set_xscale('log')
axes[0].legend()
axes[0].grid(True, alpha=0.3)

means = [p2p_data[r]['duration'].mean() for r in range(NUM_RANKS) if r in p2p_data]
ranks = [r for r in range(NUM_RANKS) if r in p2p_data]
bars  = axes[1].bar(ranks, means, color=[COLORS[r % len(COLORS)] for r in ranks])
axes[1].set_xlabel('Rank')
axes[1].set_ylabel('Mean Latency (µs)')
axes[1].set_title('Mean P2P Send Latency per Rank')
axes[1].set_xticks(ranks)
for bar, val in zip(bars, means):
    axes[1].text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.05,
                 f'{val:.1f}µs', ha='center', va='bottom', fontsize=9)
axes[1].grid(True, alpha=0.3, axis='y')

plt.tight_layout()
out = f"{OUT_PREFIX}_p2p_latency.png"
plt.savefig(out, dpi=150)
plt.close()
print(f"  Saved: {out}")

# ── PLOT 3: Collective latency ────────────────────────────────────────────────
print("\n[3/4] Collective latency analysis...")

fig, axes = plt.subplots(1, 2, figsize=(12, 5))
fig.suptitle(f'Collective Latency Analysis  (np={NUM_RANKS}, Azure 2-node Ethernet)',
             fontsize=12, fontweight='bold')

rank0_coll = coll_data.get(0, pd.DataFrame())
if len(rank0_coll) > 0:
    axes[0].scatter(range(len(rank0_coll)), rank0_coll['duration'].values,
                    s=2, alpha=0.4, color='#2E5FAC')
    axes[0].set_xlabel('Collective Call ID')
    axes[0].set_ylabel('Latency (µs)')
    axes[0].set_title('Collective Latency over Time (Rank 0)')
    axes[0].set_yscale('log')
    axes[0].grid(True, alpha=0.3)

for rank in range(NUM_RANKS):
    if rank in coll_data and len(coll_data[rank]) > 0:
        lat = np.sort(coll_data[rank]['duration'].values)
        lat = lat[lat > 0]
        cdf = np.arange(1, len(lat) + 1) / len(lat)
        axes[1].plot(lat, cdf, label=f'Rank {rank}', color=COLORS[rank % len(COLORS)])
axes[1].set_xlabel('Latency (µs)')
axes[1].set_ylabel('CDF')
axes[1].set_title('Collective Latency CDF per Rank')
axes[1].set_xscale('log')
axes[1].legend()
axes[1].grid(True, alpha=0.3)

plt.tight_layout()
out = f"{OUT_PREFIX}_coll_latency.png"
plt.savefig(out, dpi=150)
plt.close()
print(f"  Saved: {out}")

# ── PLOT 4: Collective type breakdown ─────────────────────────────────────────
print("\n[4/4] Collective type breakdown...")

fig, axes = plt.subplots(1, 2, figsize=(12, 5))
fig.suptitle(f'Collective Operation Breakdown  (np={NUM_RANKS}, Azure 2-node Ethernet)',
             fontsize=12, fontweight='bold')

func_counts = all_coll['func_name'].value_counts()
func_means  = all_coll.groupby('func_name')['duration'].mean().sort_values(ascending=False)

func_counts.plot(kind='bar', ax=axes[0], color='#2E5FAC', edgecolor='white', alpha=0.85)
axes[0].set_xlabel('Collective Type')
axes[0].set_ylabel('Total Call Count')
axes[0].set_title('Call Count per Collective Type')
axes[0].tick_params(axis='x', rotation=30)
axes[0].grid(True, alpha=0.3, axis='y')

func_means.plot(kind='bar', ax=axes[1], color='#E05C2A', edgecolor='white', alpha=0.85)
axes[1].set_xlabel('Collective Type')
axes[1].set_ylabel('Mean Latency (µs)')
axes[1].set_title('Mean Latency per Collective Type')
axes[1].tick_params(axis='x', rotation=30)
axes[1].grid(True, alpha=0.3, axis='y')

plt.tight_layout()
out = f"{OUT_PREFIX}_coll_breakdown.png"
plt.savefig(out, dpi=150)
plt.close()
print(f"  Saved: {out}")

# ── TEXT SUMMARY ──────────────────────────────────────────────────────────────
lines = []
lines.append("IPMPI Trace Analysis Summary")
lines.append("=" * 55)
lines.append(f"Trace directory : {TRACE_DIR}")
lines.append(f"Number of ranks : {NUM_RANKS}")
lines.append(f"Platform        : Azure B2as_v2 x2, Ethernet, UAE North")
lines.append(f"No oversubscription — 1 rank per vCPU guaranteed")
lines.append("")
lines.append("P2P COMMUNICATION")
lines.append("-" * 35)
lines.append(f"  Total P2P calls   : {len(all_p2p)}")
lines.append(f"  Mean msg size     : {all_p2p['msg_size'].mean():.1f} bytes")
lines.append(f"  Median msg size   : {all_p2p['msg_size'].median():.1f} bytes")
lines.append(f"  Mean latency      : {all_p2p['duration'].mean():.2f} µs")
lines.append(f"  Median latency    : {all_p2p['duration'].median():.2f} µs")
lines.append(f"  Max latency       : {all_p2p['duration'].max():.1f} µs")
lines.append("")
lines.append("  Per-rank breakdown:")
for rank in range(NUM_RANKS):
    if rank in p2p_data and len(p2p_data[rank]) > 0:
        d = p2p_data[rank]
        lines.append(f"    Rank {rank}: {len(d):5d} calls | "
                     f"mean size={d['msg_size'].mean():.0f}B | "
                     f"mean lat={d['duration'].mean():.2f}µs")

lines.append("")
lines.append("COLLECTIVE COMMUNICATION")
lines.append("-" * 35)
lines.append(f"  Total coll calls  : {len(all_coll)}")
lines.append(f"  Mean latency      : {all_coll['duration'].mean():.2f} µs")
lines.append(f"  Median latency    : {all_coll['duration'].median():.2f} µs")
lines.append(f"  Max latency       : {all_coll['duration'].max():.1f} µs")
lines.append("")
lines.append("  Breakdown by type:")
for func, count in func_counts.items():
    mean_lat = all_coll[all_coll['func_name'] == func]['duration'].mean()
    lines.append(f"    {func:<20s}: {count:5d} calls | mean lat={mean_lat:.2f}µs")

out_txt = f"{OUT_PREFIX}_summary.txt"
with open(out_txt, 'w') as f:
    f.write('\n'.join(lines))

print("\n" + '\n'.join(lines))
print(f"\nSaved: {out_txt}")
print(f"\nAll outputs saved with prefix: {OUT_PREFIX}")
