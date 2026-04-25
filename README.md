# IPMPI: HPCG Communication Profiling on Azure

IPMPI trace data, analysis script, and results from running the HPCG benchmark
on a 2-node Azure cloud cluster using the IPMPI communication profiler.

---

## Experiment Setup

| Parameter | Value |
|---|---|
| Platform | Azure Standard B2as_v2 × 2 nodes, Ethernet |
| Benchmark | HPCG (16×16×16 local grid) |
| Process counts | np=2, np=4 |
| Oversubscription | None — 1 rank per dedicated vCPU |
| MPI library | MPICH |
| Profiler | IPMPI |

---

## Repository Structure

```
├── traces/
│   ├── np2_clean/          # IPMPI trace files for np=2
│   │   ├── comm_trace-0.txt
│   │   ├── comm_trace-1.txt
│   │   ├── ipmpi-0.log
│   │   ├── ipmpi-1.log
│   │   ├── info-0.txt
│   │   ├── info-1.txt
│   │   └── execution_time.txt
│   └── np4/                # IPMPI trace files for np=4
│       ├── comm_trace-{0..3}.txt
│       ├── ipmpi-{0..3}.log
│       ├── info-{0..3}.txt
│       └── execution_time.txt
├── results/
│   ├── results_np2_p2p_latency.png
│   ├── results_np2_p2p_msgsize.png
│   ├── results_np2_coll_latency.png
│   ├── results_np2_coll_breakdown.png
│   ├── results_np2_summary.txt
│   ├── results_np4_p2p_latency.png
│   ├── results_np4_p2p_msgsize.png
│   ├── results_np4_coll_latency.png
│   ├── results_np4_coll_breakdown.png
│   └── results_np4_summary.txt
├── custom_analyse_traces.py    # Parses IPMPI traces and generates all plots and summaries
└── .gitignore
```

---

## Key Results

### P2P Communication

| Metric | np=2 | np=4 |
|---|---|---|
| Mean latency (avg across ranks) | 3.45 µs | 5.15 µs |
| Dominant message sizes | 128B, 512B, 2048B | 128B, 512B, 2048B |
| Total P2P calls | 7,032 | 42,192 |

Message sizes are stable across both configurations, consistent with HPCG's
structured halo exchange pattern.

### Collective Communication — MPI_Allreduce

| Metric | np=2 | np=4 |
|---|---|---|
| Calls per rank | 555 | 555 |
| Mean latency | 131 µs | 197 µs |

Call count per rank stays constant as expected; each rank participates in the
same number of reductions regardless of total process count. Latency increases
with np, consistent with higher communication cost as more processes participate.

---

## How to Run the Analysis Script

### Requirements

```bash
pip install numpy pandas matplotlib
```

### Usage

```bash
python custom_analyse_traces.py <trace_dir> <num_ranks> <output_prefix>
```

### Examples

```bash
python custom_analyse_traces.py traces/np2_clean 2 results_np2
python custom_analyse_traces.py traces/np4       4 results_np4
```

### Output per run

| File | Description |
|---|---|
| `<prefix>_p2p_msgsize.png` | P2P message size histogram and CDF per rank |
| `<prefix>_p2p_latency.png` | P2P latency CDF and mean latency per rank |
| `<prefix>_coll_latency.png` | Collective latency over time and CDF |
| `<prefix>_coll_breakdown.png` | Call count and mean latency per collective type |
| `<prefix>_summary.txt` | Text summary of all key statistics |

---

## Notes

- IPMPI source code is not included here — it belongs to the IIT Kanpur group.

---

## Reference

Tushar Agrawal and Preeti Malakar.
*IPMPI: Improved MPI Communication Logger.*
IEEE/ACM International Workshop on Exascale MPI (ExaMPI), 2022.
DOI: [10.1109/ExaMPI56604.2022.00009](https://doi.org/10.1109/ExaMPI56604.2022.00009)
