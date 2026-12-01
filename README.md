<div align="center">

# Square-Root Weighted & Water-Filling Scheduling for Adversarial Age of Information with Current CSIT

**Official Verification & Reproduction Artifact** (*IEEE Transactions on Information Theory* Manuscript)

[![English](https://img.shields.io/badge/Language-English-1B4F72?style=flat-square)](README.md)
[![中文](https://img.shields.io/badge/%E8%AF%AD%E8%A8%80-%E7%AE%80%E4%BD%93%E4%B8%AD%E6%96%87-117864?style=flat-square)](README_zh.md)
[![Deterministic Minimax](https://img.shields.io/badge/Det._Minimax-3%2B2%E2%88%9A2_%E2%89%88_5.828-1B4F72?style=flat-square)](#-headline-breakthroughs)
[![Randomized Water-Filling](https://img.shields.io/badge/Rand._Water--Filling-2%2B%E2%88%9A3_%E2%89%88_3.732_(-36%25)-117864?style=flat-square)](#-headline-breakthroughs)
[![C++17 Latency](https://img.shields.io/badge/C%2B%2B17_Kernel-1.33_%C2%B5s%2Fslot_(N%3D1024)-B9770E?style=flat-square)](#-microsecond-c17-kernel-latency)
[![Certificates](https://img.shields.io/badge/Proof_Certificates-100%25_Exact_Rational-6C3483?style=flat-square)](#-exact-reproduction-index)
[![License: MIT](https://img.shields.io/badge/License-MIT-566573?style=flat-square)](LICENSE)

**Author:** Weicheng Tong · Shandong Agriculture and Engineering University · `Sver0411@outlook.com`

</div>

---

## Why This Work Matters

In real-time wireless broadcast networks (5G NR URLLC, industrial cyber-physical telemetry, V2X coordination, and UAV swarms), base stations must keep **Age of Information (AoI)** fresh across $N$ heterogeneous streams with importance weights $w_1,\dots,w_N>0$ under bursty fading, regime shifts, and adversarial interference.

Before this work, adversarial AoI scheduling with current Channel State Information at the Transmitter (CSIT) faced **four major open barriers**:
1. Without CSIT, competitive guarantees blow up quadratically as $\Theta(N^2)$ (e.g., $2N^2 = 8{,}192\times$ at $N=64$).
2. With current CSIT, no constant competitive bound was known for **any $N\ge 4$** or **any heterogeneous weights $w_i>0$**.
3. The intuitive weighted rule (**Linear Greedy**, $\arg\max_{i\in G_t} w_i a_i$) was completely uncharacterized under weight skew.
4. No randomized scheduler was known to beat the deterministic barrier, and intermediate proof assertions in prior three-user analyses contained subtle flaws.

**This work resolves all four barriers simultaneously with exact minimax constants, 100% self-contained proofs, exact rational certificates, and microsecond-level C++17 kernels.**

---

## Headline Breakthroughs

| Barrier / Metric | Prior State of the Art | **This Work (Exact Result)** | **Impact** |
| :--- | :--- | :--- | :--- |
| **All-$N$, Weighted Deterministic Ratio** | Unknown for $N\ge 4$ or $w_i\neq 1$; No-CSIT is $2N^2$ | **`SqrtW-MA-CSIT`** ($\arg\max_{i\in G_t}\sqrt{w_i}\,a_i$): **exact minimax $3+2\sqrt{2}\approx 5.828$** (all $N$, all $w_i>0$, zero additive constant); **exact $2$ at $N=2$** | Collapses $\Theta(N^2) \to O(1)$ with a 6-line Cauchy–Schwarz proof & matching KMS halving spectrum ($\Theta((\log N)^{-2})$ gap) |
| **Intuitive Linear Greedy ($\arg\max w_i a_i$)** | Uncharacterized | **Exact 3-regime collapse $C(W)$**: grows unboundedly as **$1+\sqrt{W}$** for $W\ge\phi^2$ (**$101.00\times$ exact OPT at $W=10^4$**) | Proves why AoI's quadratic gap geometry mandates $\sqrt{w_i}\,a_i$ instead of $w_i a_i$ (**$67\times$ reduction** at $W=10^4$: $101.00\times \to 1.50\times$) |
| **Unweighted $N=3$, $N=4$ & Audit** | Reported $8/3\approx 2.667$ at $N=3$ (COMSNETS 2022) | **Exact $d_3 = \eta_{\mathrm{MA}}(3) = (7+\sqrt{29})/5 \approx 2.477$**; **$r_4 < 3.0993$**; explicit short-word counterexamples auditing COMSNETS 2022 Appendix Cases 2–3 | Tightens $N=3$ to exact minimax optimality; proves weighted $N=3$ can exceed $8/3$ ($2.6795 > 8/3$ via exact integer DP) |
| **Randomized Separation (Oblivious)** | None beating deterministic limit | **`SqrtW-WF`** ($O(N\log N)$ water-filling): **sharp $2+\sqrt{3}\approx 3.732$** (all $N$, all $w_i>0$); **$\le 2.2153$** if $|G_t|\le 2$ | **Cuts worst-case competitive ceiling by $36.0\%$** below the deterministic barrier $3+2\sqrt{2}$ |
| **Oblivious Randomized Lower Bounds** | None | $\lim_{N\to\infty} r_N > 2.79037195$ (hidden-expiration tree); unweighted $r_2 \in [1.555068, 1.5589]$ (**width $0.00383$**); weighted $N=2 \le 1.799$ | Certifies tight fundamental limits via zero-float-error exact rational arithmetic (Appendices A, B, C) |
| **Stationary & Bursty Fading Wireless** | — | **`SqrtW-MA-CSIT`** stays within **$0.37\%$** of same-CSIT quadratic Max-Weight on stationary links & cuts Gilbert–Elliott fading AoI by **$21.6\%$** vs. Linear | **Zero-overhead drop-in rule** ($1.33\text{–}1.77\;\mu\text{s}$/slot at $N=1024$); transparently characterizes `SqrtW-WF`'s $24.4\%\text{–}90.0\%$ stationary tradeoff |

---

## Visual Highlights

### 1. Weight-Skew Collapse ($101\times \to 1.50\times$) & $O(1)$ Competitive Scaling

<p align="center">
  <img src="assets/fig_adversarial_breakthrough.svg" alt="Adversarial Weight-Skew Stress and Network-Size Competitive Scaling" width="100%"/>
</p>

- **Left:** Under exact-OPT geometric adversarial traces, linear greedy ($\arg\max w_i a_i$) explodes along $C(W) = 1+\sqrt{W}$, hitting **$101.00\times$ exact offline OPT** at weight skew $W=10^4$ (both $N=2$ core and $N=8$ background-padded networks). Simply switching the weight exponent from $1$ to $1/2$ (`SqrtW-MA-CSIT`, $\arg\max \sqrt{w_i}\,a_i$) holds the ratio at **$1.50\times$** (strictly below its exact $N=2$ ceiling $2.0$).
- **Right:** Current CSIT collapses the $\Theta(N^2)$ no-CSIT penalty ($8{,}192\times$ at $N=64$) to universal $O(1)$ constants, with `SqrtW-WF` ($2+\sqrt{3}\approx 3.732$) carving a clean **$36.0\%$** separation below the sharp deterministic asymptote ($3+2\sqrt{2}\approx 5.828$).

---

### 2. Multi-Regime Wireless Performance & Honest Robustness–Efficiency Frontier

<p align="center">
  <img src="assets/fig_wireless_tradeoff.svg" alt="Gilbert-Elliott Bursty Fading and Robustness-Efficiency Tradeoff" width="100%"/>
</p>

- **Left (Gilbert–Elliott Bursty Fading, $W=1000$, 20 seeds):** `SqrtW-MA-CSIT` tracks the same-CSIT Kadota-style quadratic `Max-Weight-CSIT` heuristic within **$0.26\%$** across $N=5\dots 50$ while slashing normalized weighted AoI by **$21.6\%$** relative to `Linear` at $N=50$ ($17.056$ vs. $21.750$) and **$65.3\%$** relative to `RR-CSIT` ($49.140$).
- **Right (Honest Tradeoff Transparency):** Because maximizing $\sqrt{w_i}\,a_i$ is strictly order-equivalent to maximizing $w_i a_i^2$, `SqrtW-MA-CSIT` pays **effectively zero stationary or fading overhead** ($\le 0.37\%$ stationary, $\le 0.26\%$ GE/jamming at $N=50$). Conversely, oblivious randomized `SqrtW-WF` equalizes conditional expectations rather than reacting to realized sample-path spikes, trading **$+24.4\%\text{ to }+90.0\%$** higher stationary mean AoI for its **$36.0\%$** stronger worst-case oblivious guarantee.

---

### 3. Microsecond C++17 Kernel Latency

<p align="center">
  <img src="assets/fig_kernel_latency.svg" alt="Compiled C++17 Scheduling Kernel Latency" width="84%"/>
</p>

- At **$N = 1024$ users** (`Apple clang 17 -O3`, macOS arm64, preconstructed eligible lists):
  - **`SqrtW-MA-CSIT`**: **$1.33\text{–}1.77\;\mu\text{s}$/slot** ($O(N)$, **4.2 KB** owned state) — $>280\times$ faster than a $500\;\mu\text{s}$ 5G NR 30 kHz slot.
  - **`SqrtW-WF`**: **$13.08\text{–}22.30\;\mu\text{s}$/slot** ($O(N\log N)$, **28.8 KB** owned state).
- *Scope note:* Timings measure the compiled host scheduling kernel (score/threshold calculation, RNG, state updates) and exclude PHY CSI acquisition, feedback, and MCU end-to-end I/O.

---

## Quickstart (Zero External Python Dependencies)

Requires **Python 3.10+** (standard library only) and a **C++17 compiler** (`c++`, configurable via `CXX` or `--cxx`).

```sh
# 1. Verify ALL 13 exact integer/rational proof certificates (~9 seconds)
python3 scripts/verify_certificates.py

# 2. Reproduce ALL 4 experiments (adversarial exact-OPT, stationary, GE/jamming, C++17 kernel)
python3 scripts/run_experiments.py

# 3. Regenerate all vector SVG figures directly from results/pgfplots_data.json
python3 scripts/generate_figures.py
```

---

## Repository Layout

| Path | Description |
| :--- | :--- |
| `scripts/verify_certificates.py` | Zero-dependency exact integer/rational verifier for Theorems 1–5, Appendices A–C, and Remark 3 |
| `scripts/run_experiments.py` | Full experimental suite (Exps. 1–4), exact DP OPT replay, CIs, tables, and plot series |
| `scripts/aoi_model.py` | Integer age replay, exact offline dynamic programming, and geometric contest builders |
| `scripts/generate_figures.py` | Generates publication-grade vector SVGs in `assets/` from `results/pgfplots_data.json` |
| `src/scheduler_kernel.cpp` | Seeded multi-regime wireless simulator and compiled C++17 `-O3` latency benchmark |
| `assets/*.svg` | Infinite-resolution vector SVG figures embedded above |
| `results/experiment_data.json` | Full-precision costs, seeds, checksums, Student-$t$ CIs, and raw timing batches |
| `results/experiments_and_tables.md` | Complete formatted tables for Experiments 1–4 |
| `results/pgfplots_data.json` | Exact numerical series for manuscript figures |
| `LICENSE`, `CITATION.cff` | MIT license and standard citation metadata |

---

## Exact Reproduction Index

| Manuscript Item | Exact Command | Verified Result / Output |
| :--- | :--- | :--- |
| **Theorem 1** (KMS & $N{=}3$ Witness) | `python3 scripts/verify_certificates.py --check theorem-1` | KMS tridiagonal inverse & spectrum ($m{=}1\text{–}17$); exact DP ratio `10187567236/3802062597 > 8/3` |
| **Theorem 2** (Linear Collapse $C(W)$) | `python3 scripts/verify_certificates.py --check theorem-2` | Exact 3 regimes, junction continuity, and pre/post-service contest costs |
| **Theorem 3** ($N{=}3,4$ & Audit) | `python3 scripts/verify_certificates.py --check theorem-3` | Exact $d_3=(7+\sqrt{29})/5$; $r_4\in(3.099265505895,3.099265505896)$; COMSNETS Case 2 (`150` vs `146`) & Case 3 (`63` vs `60`) |
| **Theorem 4** (`SqrtW-WF`) | `python3 scripts/verify_certificates.py --check theorem-4` | Continuous potential drift identity and $R(K_\Delta)$, including $R(K_2)=(4+\sqrt{7})/3$ |
| **Theorem 5** ($N{=}2$ Markov LB) | `python3 scripts/verify_certificates.py --check theorem-5` | Exact 3-type chain $(S,I,J)$ certifying `326975415980329/210264358580329` ($\approx 1.55506819$) |
| **Appendix A** (Hidden Expiration) | `python3 scripts/verify_certificates.py --check appendix-a` | Exact degree-19/20 rational Taylor simplex sum (distances 1–14) $> 2.79037195$ |
| **Appendix B** (Unweighted $r_2$ UB) | `python3 scripts/verify_certificates.py --check appendix-b` | 38 knots, 6,000 bins certifying $\le 15589/10000$; checksum `(1348305, 9082596032142056, 14935763577370216)` |
| **Appendix C** (Weighted $N{=}2$ UB) | `python3 scripts/verify_certificates.py --check appendix-c` | 73-row rational table certifying $\le 1799/1000$ with strict margin $> 5.8\times 10^{-5}$ |
| **Remark 3** (Initialization) | `python3 scripts/verify_certificates.py --check remark-3` | Nonuniform init $(H_0{+}1, H_0)$ exact ratio `10065/1066` at $T{=}10, H_0{=}1000$ |
| **Experiments 1–4 & Figures 1–4** | `python3 scripts/run_experiments.py` | Regenerates all 7 tables in `results/experiments_and_tables.md` & all series in `results/pgfplots_data.json` |

---

## Full-Precision SHA-256 Audit (Experiments 1–3)

Every deterministic cost, exact DP value, and wireless trial record for Experiments 1–3 matches the archived full-precision SHA-256 digest:

```sh
python3 - <<'PY'
import hashlib, json
from pathlib import Path

data = json.loads(Path("results/experiment_data.json").read_text())
keys = ("experiment_1", "experiments_2_and_3", "experiment_3b_exact_tail")
encoded = json.dumps({k: data[k] for k in keys}, sort_keys=True, separators=(",", ":"), allow_nan=False)
actual = hashlib.sha256(encoded.encode()).hexdigest()
assert actual == "d6878eeed01d1ee3419dc2020d1c93db265f75372ef56ec543e7f0612eac7fb6", actual
print("PASS: Experiments 1–3 match the full-precision reference SHA-256.")
PY
```

---

## Citation

```bibtex
@misc{tong2026sqrtw_aoi_csit,
  author       = {Weicheng Tong},
  title        = {Square-Root Weighted and Water-Filling Scheduling for Adversarial Age of Information with Current CSIT},
  year         = {2026},
  howpublished = {Manuscript prepared for IEEE Transactions on Information Theory; Artifact Repository},
  url          = {https://github.com/Sver0411/sqrtw-aoi-csit-artifacts}
}
```
