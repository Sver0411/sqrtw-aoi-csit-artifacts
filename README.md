# SqrtW-AoI (`sqrtw-aoi-csit-artifacts`)

**English** | [简体中文](README_zh.md)

[![Deterministic Minimax](https://img.shields.io/badge/Det._Minimax-3%2B2%E2%88%9A2_%E2%89%88_5.828-1b4f72?style=flat-square)](#results)
[![Randomized Water-Filling](https://img.shields.io/badge/Rand._Water--Filling-2%2B%E2%88%9A3_%E2%89%88_3.732_(-36%25)-117864?style=flat-square)](#results)
[![C++17 Latency](https://img.shields.io/badge/C%2B%2B17_Kernel-1.33_%C2%B5s%2Fslot_(N%3D1024)-b9770e?style=flat-square)](#results)
[![Proof Certificates](https://img.shields.io/badge/Proofs-100%25_Exact_Rational-6c3483?style=flat-square)](#reproduce)
[![License: MIT](https://img.shields.io/badge/License-MIT-475569?style=flat-square)](LICENSE)

**Official verification and reproduction artifact for *Square-Root Weighted & Water-Filling Scheduling for Adversarial Age of Information with Current CSIT* (*IEEE Transactions on Information Theory* manuscript).**

[How It Works](#how-it-works) · [Results](#results) · [Reproduce](#reproduce) · [Citation](#citation)

---

## Why This Matters

A wireless base station serving many real-time sensors (5G URLLC, V2X, industrial control, or drone swarms) has to pick **one sensor to update in each time slot** while links fade or get jammed unpredictably. Some sensors are far more important than others ($w_1, \dots, w_N > 0$), so keeping data fresh (low Age of Information, AoI) is tricky:

- **Without knowing which links are currently open (no CSIT)**, worst-case freshness blows up quadratically as $\Theta(N^2)$ — reaching `8,192×` optimal at `N = 64` users.
- **The obvious greedy rule collapses when weights differ.** Picking the open sensor with the highest `weight × age` ($w_i a_i$) fails badly under importance skew, growing unboundedly as $1 + \sqrt{W}$ — hitting **`101×` optimal** when one stream is `10,000×` more important than another.
- **Even with current link knowledge (CSIT)**, no constant guarantee was previously known for general network sizes ($N \ge 4$) or unequal sensor weights, and no randomized scheduler was known to beat the deterministic ceiling.

---

## How It Works

This work resolves all four gaps with two simple, provably tight rules backed by exact rational proof certificates and a microsecond C++17 scheduler:

- **Take the square root of the weight (`SqrtW-MA-CSIT`):** Simply changing the priority score from $w_i a_i$ to $\sqrt{w_i}\,a_i$ matches AoI's quadratic geometry. That one-line fix drops worst-case ratio from $\Theta(N^2)$ to an **exact constant $3 + 2\sqrt{2} \approx 5.828$** for *any* number of users and *any* weights, and cuts the `101×` weight-skew blowup down to **`1.50×`** — with virtually zero overhead on normal wireless channels.
- **Beat the deterministic wall with water-filling (`SqrtW-WF`):** Randomizing via $O(N \log N)$ water-filling breaks through the deterministic barrier to a sharp **$2 + \sqrt{3} \approx 3.732$** (**36% lower** worst-case ratio against oblivious jamming/fading).

<p align="center">
  <img src="assets/fig_adversarial_breakthrough.svg" alt="Adversarial Weight-Skew Stress and Network-Size Competitive Scaling" width="100%"/>
</p>

---

## Results

| Problem / Metric | Prior State | This Work (Exact Certified Result) |
|---|---|---|
| **Deterministic all-$N$, weighted ratio** | Unknown for $N \ge 4$ or unequal $w_i$ (`2N²` without CSIT) | **`SqrtW-MA-CSIT`**: exact **$3 + 2\sqrt{2} \approx 5.828$** (all $N$, all $w_i > 0$); exact **$2$** at $N=2$ |
| **Linear greedy (`w_i · a_i`) collapse** | Uncharacterized | Proves exact **$1 + \sqrt{W}$** blowup (**`101×` OPT** at $W=10^4$), cut to **`1.50×`** by $\sqrt{w_i}\,a_i$ |
| **Unweighted $N=3, 4$ & prior audit** | $8/3 \approx 2.667$ at $N=3$ | Exact **$d_3 = (7+\sqrt{29})/5 \approx 2.477$**, **$r_4 < 3.0993$**, plus explicit counterexamples auditing prior cases |
| **Randomized oblivious separation** | None beating deterministic limit | **`SqrtW-WF`**: sharp **$2 + \sqrt{3} \approx 3.732$** (**-36%** vs. deterministic ceiling); **$\le 2.2153$** when $|G_t| \le 2$ |
| **Bursty fading wireless links** | — | **`SqrtW-MA-CSIT`** stays within **0.37%** of quadratic Max-Weight on stationary links & cuts bursty fading AoI by **21.6%** vs. Linear |
| **Compiled C++17 kernel (`N = 1,024`)** | — | **`SqrtW-MA-CSIT`**: **1.33–1.77 µs/slot** (`4.2 KB` state) · **`SqrtW-WF`**: **13.1–22.3 µs/slot** |

<p align="center">
  <img src="assets/fig_wireless_tradeoff.svg" alt="Gilbert-Elliott Bursty Fading and Robustness-Efficiency Tradeoff" width="100%"/>
</p>

<p align="center">
  <img src="assets/fig_kernel_latency.svg" alt="Compiled C++17 Scheduling Kernel Latency" width="84%"/>
</p>

---

## Reproduce

Zero external Python dependencies — requires only **Python 3.10+** and a **C++17 compiler**:

```sh
# 1. Verify all 13 exact integer/rational proof certificates (~9 seconds)
python3 scripts/verify_certificates.py

# 2. Reproduce all 4 experiments (adversarial exact-OPT, stationary, fading/jamming, C++17 kernel)
python3 scripts/run_experiments.py

# 3. Regenerate the SVG figures from results/pgfplots_data.json
python3 scripts/generate_figures.py
```

| Path | Contents |
|---|---|
| `scripts/verify_certificates.py` | Zero-float exact integer/rational verifier for Theorems 1–5, Appendices A–C, and Remark 3 |
| `scripts/run_experiments.py` | Full experimental suite (Exps. 1–4), exact DP OPT replay, CIs, and tables |
| `src/scheduler_kernel.cpp` | Multi-regime wireless simulator and compiled C++17 `-O3` latency benchmark |
| `assets/` | Verified figures embedded above |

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

## License & Research Stack

Released under the [MIT License](LICENSE).

Part of a 4-layer AIoT & CPS research stack: **L1** [ShiftProof-CSI](https://github.com/Sver0411/ShiftProof-CSI) · [SensorTrust](https://github.com/Sver0411/SensorTrust) | **L2** [TAIS](https://github.com/Sver0411/TAIS) · [AdaptiveSense](https://github.com/Sver0411/AdaptiveSense) | **L3** **sqrtw-aoi-csit-artifacts** · [PQ-Slipstream](https://github.com/Sver0411/PQ-Slipstream) · [IoT-MPQUIC-Scheduler](https://github.com/Sver0411/IoT-MPQUIC-Scheduler) · [NetAdapt-IoT](https://github.com/Sver0411/NetAdapt-IoT) | **L4** [SafeAge-ROS2](https://github.com/Sver0411/SafeAge-ROS2) · [AgriTinyVision](https://github.com/Sver0411/AgriTinyVision) · [EdgeFaultLab](https://github.com/Sver0411/EdgeFaultLab)
