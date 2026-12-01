# Square-Root Weighted and Water-Filling Scheduling for Adversarial Age of Information with Current CSIT

Reproduction artifact for the *IEEE Transactions on Information Theory* manuscript by **Weicheng Tong**, Shandong Agriculture and Engineering University, <Sver0411@outlook.com>.

The verifier checks the manuscript’s finite certificates and arithmetic identities with integers and exact rational arithmetic. The experiments evaluate deterministic and randomized schedulers on fixed adversarial traces and synthetic wireless channels under current channel state information at the transmitter (CSIT).

## Quickstart

Run these commands from the repository root.

```sh
python3 scripts/verify_certificates.py
python3 scripts/run_experiments.py
```

Both commands use Python 3.10 or later and its standard library. The experiment runner also needs a C++17 compiler. It uses `c++` by default and accepts `CXX` or `--cxx` to select a compiler. Allow several minutes for the full experiment run. Experiment 4 timings and storage measurements are host dependent.

## Repository layout

The experiment runner creates `results/` on its first run.

| Path | Contents |
| --- | --- |
| `scripts/verify_certificates.py` | Exact checks for Theorems 1–5, Appendices A–C, and Remark 3 |
| `scripts/run_experiments.py` | Trace construction, wireless trials, benchmarks, and report generation |
| `scripts/aoi_model.py` | Integer age replay, offline dynamic programming, and geometric contest construction |
| `src/scheduler_kernel.cpp` | Seeded wireless simulation and compiled scheduling benchmarks |
| `results/experiment_data.json` | Full-precision costs, seed records, channel checksums, statistics, and timing batches |
| `results/experiments_and_tables.md` | Experimental methods and formatted tables |
| `results/pgfplots_data.json` | Figure series and diagram coordinates |
| `results/summary.txt` | Experiment highlights and analytic constants |
| `LICENSE`, `CITATION.cff` | MIT license and citation metadata |

## Reproduction index

The table labels below identify the corresponding headings and columns in the generated report.

| Manuscript item | Reproduction command | Check or output |
| --- | --- | --- |
| Theorem 1 | `python3 scripts/verify_certificates.py --check theorem-1` | Kac–Murdock–Szegő inverse and leading eigenvalue intervals. Integer three-user witness `10187567236/3802062597 > 8/3`. |
| Theorem 2 | `python3 scripts/verify_certificates.py --check theorem-2` | Three branches of `C(W)`, the junctions, and exact contest costs under both age conventions. |
| Theorem 3 | `python3 scripts/verify_certificates.py --check theorem-3` | Three-user algebra, four-user cubic bracket, and the two COMSNETS short-word counterexamples. |
| Theorem 4 | `python3 scripts/verify_certificates.py --check theorem-4` | Potential drift identity and the water-filling bounds, including `R(K_2)`. |
| Theorem 5 | `python3 scripts/verify_certificates.py --check theorem-5 --check appendix-a --check appendix-b --check appendix-c` | Markov lower bound and randomized enclosures. |
| Appendix A | `python3 scripts/verify_certificates.py --check appendix-a` | Hidden-expiration integral table, distances 1–14. Lower bound strictly above `2.79037195`. |
| Appendix B | `python3 scripts/verify_certificates.py --check appendix-b` | Unweighted potential with 38 knots and 6,000 bins. Factor `15589/10000` and exact checksum. |
| Appendix C | `python3 scripts/verify_certificates.py --check appendix-c` | Weighted threshold table with 73 rows. Factor `1799/1000` and margin above `5.8e-5`. |
| Remark 3 | `python3 scripts/verify_certificates.py --check remark-3` | Nonuniform initialization at `T=10`, `H_0=1000`. |
| Table · Three-type Markov chain parameters | `python3 scripts/verify_certificates.py --check theorem-5` | Exact stationarity, potential inequalities, and total ratio from types S, I, and J. |
| Table · Weight-skew adversarial traces | `python3 scripts/run_experiments.py` | Experiment 1, 24 rows of trace costs and ratios. |
| Table · Stationary heterogeneous Bernoulli channels | `python3 scripts/run_experiments.py` | Experiment 2, 28 rows of CSIT metrics. |
| Table · Information ablation | `python3 scripts/run_experiments.py` | Experiment 2, four No-CSIT Greedy rows. |
| Table · Bursty fading and nonstationary wireless | `python3 scripts/run_experiments.py` | Experiment 3, 32 rows of normalized mean AoI. |
| Table · Paired changes relative to Max-Weight-CSIT | `python3 scripts/run_experiments.py` | Experiments 2–3, 28 rows of paired differences and intervals. |
| Table · Exact finite-horizon tails | `python3 scripts/run_experiments.py` | Experiment 3, 24 rows of mean ages and maxima over exact-OPT words. |
| Table · Scheduling kernel latency and storage | `python3 scripts/run_experiments.py` | Experiment 4, 80 benchmark configurations. |
| Figure 1 · Broadcast model and age timeline | `python3 scripts/run_experiments.py` | `figure_1` in `pgfplots_data.json`. |
| Figure 2(a) · Weight skew and competitive ratios | `python3 scripts/run_experiments.py` | `figure_2a` in `pgfplots_data.json`. |
| Figure 2(b) · Bounds by population | `python3 scripts/run_experiments.py` | `figure_2b` in `pgfplots_data.json`. |
| Figure 3(a) · Stationary and Gilbert–Elliott channels | `python3 scripts/run_experiments.py` | `figure_3a` in `pgfplots_data.json`. |
| Figure 3(b) · Regime switching and exact tails | `python3 scripts/run_experiments.py` | `figure_3b` in `pgfplots_data.json`. |
| Figure 4 · Compiled kernel latency | `python3 scripts/run_experiments.py` | `figure_4` in `pgfplots_data.json`. |

## Full-precision reference

The reference run used Python 3.14.7 and Apple Clang 17 on macOS arm64. The following check covers every value reported for Experiments 1–3, including trial-level records. Floating-point last digits can vary with the interpreter, compiler, or architecture.

```sh
python3 - <<'PY'
import hashlib
import json
from pathlib import Path

data = json.loads(Path("results/experiment_data.json").read_text())
keys = ("experiment_1", "experiments_2_and_3", "experiment_3b_exact_tail")
encoded = json.dumps({key: data[key] for key in keys},
                     sort_keys=True, separators=(",", ":"), allow_nan=False)
actual = hashlib.sha256(encoded.encode()).hexdigest()
assert actual == "d6878eeed01d1ee3419dc2020d1c93db265f75372ef56ec543e7f0612eac7fb6", actual
print("Experiments 1–3 match the full-precision reference.")
PY
```
