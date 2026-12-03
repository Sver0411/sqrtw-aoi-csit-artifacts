# SqrtW-AoI（`sqrtw-aoi-csit-artifacts`）

[English](README.md) | **简体中文**

[![确定性极小极大](https://img.shields.io/badge/%E7%A1%AE%E5%AE%9A%E6%80%A7%E6%9E%81%E5%B0%8F%E6%9E%81%E5%A4%A7-3%2B2%E2%88%9A2_%E2%89%88_5.828-1b4f72?style=flat-square)](#核心实测与定理结果)
[![随机注水调度](https://img.shields.io/badge/%E9%9A%8F%E6%9C%BA%E6%B3%A8%E6%B0%B4-2%2B%E2%88%9A3_%E2%89%88_3.732_(-36%25)-117864?style=flat-square)](#核心实测与定理结果)
[![C++17 时延](https://img.shields.io/badge/C%2B%2B17_%E5%86%85%E6%A0%B8-1.33_%C2%B5s%2Fslot_(N%3D1024)-b9770e?style=flat-square)](#核心实测与定理结果)
[![证明证书](https://img.shields.io/badge/%E8%AF%81%E6%98%8E%E8%AF%81%E4%B9%A6-100%25_%E7%B2%BE%E7%A1%AE%E6%9C%89%E7%90%86%E6%95%B0-6c3483?style=flat-square)](#一键复现)
[![License: MIT](https://img.shields.io/badge/License-MIT-475569?style=flat-square)](LICENSE)

**论文 *Square-Root Weighted & Water-Filling Scheduling for Adversarial Age of Information with Current CSIT*（*IEEE Transactions on Information Theory* 稿件）的官方精确验证与复现仓库。**

[核心思想](#核心思想) · [核心实测与定理结果](#核心实测与定理结果) · [一键复现](#一键复现) · [引用](#引用)

---

## 解决什么问题

当无线基站服务大量实时传感器（5G URLLC、车联网、工业控制或无人机群）时，每个时隙只能选**一个可用传感器**发包。在突发衰落或恶意干扰下，不同传感器的重要程度（权重 $w_i$）相差悬殊，要保持数据新鲜（低信息年龄 AoI）会碰到三个难题：

- **不知道当前哪些链路通畅时，性能按用户数平方崩坏。** 没有当前信道状态（CSIT）时，最坏情况竞争比高达 $\Theta(N^2)$（64 个用户就达到 `8,192×` 最优值）。
- **最直觉的“权重 × 年龄”贪心规则在权重悬殊时会失控。** 直接挑 $w_i a_i$ 最大的传感器发包，最坏竞争比按 $1 + \sqrt{W}$ 无限增长——权重相差 `10,000` 倍时直接跌到 **`101×` 最优值**。
- **此前缺乏通用常数界与随机化突破。** 即使已知当前信道状态，对于 $N \ge 4$ 或不等权重此前没有通用常数竞争比，也没有随机算法打破确定性天花板。

---

## 核心思想

本工作用两个极简且精确可证的调度规则彻底打通上述瓶颈，并附带零浮点误差的精确有理数证明证书与微秒级 C++17 内核：

- **给权重开个平方根（`SqrtW-MA-CSIT`）：** 只需把打分规则从 $w_i a_i$ 改成 $\sqrt{w_i}\,a_i$，就能精确匹配信息年龄的二次累积几何结构——把最坏竞争比直接压到**任意用户数、任意权重通用的精确常数 $3 + 2\sqrt{2} \approx 5.828$**，将 `101×` 的权重失控压到 **`1.50×`**，且在正常无线信道上几乎零额外开销。
- **用随机注水打破确定性壁垒（`SqrtW-WF`）：** 通过 $O(N \log N)$ 随机注水调度把最坏竞争比进一步压到精确的 **$2 + \sqrt{3} \approx 3.732$**（比确定性上限直降 **36%**）。

<p align="center">
  <img src="assets/fig_adversarial_breakthrough.svg" alt="权重倾斜崩溃与网络规模常数竞争比突破" width="100%"/>
</p>

---

## 核心实测与定理结果

| 问题 / 指标 | 已有结果 | 本工作精确认证结果 |
|---|---|---|
| **确定性全规模加权竞争比** | $N \ge 4$ 或不等权未知（无 CSIT 为 $2N^2$） | **`SqrtW-MA-CSIT`**：精确 **$3 + 2\sqrt{2} \approx 5.828$**（全 $N$、全权重）；$N=2$ 精确为 **$2$** |
| **线性贪心（$w_i a_i$）崩溃规律** | 此前未知 | 证明精确按 **$1 + \sqrt{W}$** 爆炸（$W=10^4$ 时 **`101×` OPT**），改 $\sqrt{w_i}\,a_i$ 降至 **`1.50×`** |
| **等权 $N=3, 4$ 与前人审计** | $N=3$ 曾报告 $8/3 \approx 2.667$ | 精确 **$d_3 = (7+\sqrt{29})/5 \approx 2.477$**、**$r_4 < 3.0993$**，并给出显式反例修正前人证明疏漏 |
| **随机化竞争比突破** | 此前无算法优于确定性界 | **`SqrtW-WF`**：精确 **$2 + \sqrt{3} \approx 3.732$**（比确定性界降 **36%**）；双可用信道 $\le 2.2153$ |
| **真实感突发衰落无线链路** | — | **`SqrtW-MA-CSIT`** 贴近平稳最优二次 Max-Weight（误差 `0.37%` 内），突发衰落下比线性贪心降 **21.6%** AoI |
| **编译态 C++17 内核（`N=1,024`）** | — | **`SqrtW-MA-CSIT`**：**1.33–1.77 µs/时隙**（`4.2 KB` 状态）· **`SqrtW-WF`**：**13.1–22.3 µs/时隙** |

<p align="center">
  <img src="assets/fig_wireless_tradeoff.svg" alt="突发衰落无线表现与鲁棒-效率权衡前沿" width="100%"/>
</p>

<p align="center">
  <img src="assets/fig_kernel_latency.svg" alt="C++17 调度内核微秒级时延" width="84%"/>
</p>

---

## 一键复现

零第三方 Python 依赖——只需 **Python 3.10+** 与 **C++17 编译器**：

```sh
# 1. 验证全部 13 份零浮点误差的精确有理数/整数证明证书（约 9 秒）
python3 scripts/verify_certificates.py

# 2. 复现全部 4 组实验（对抗精确 DP、平稳链路、衰落/干扰、C++17 微秒内核）
python3 scripts/run_experiments.py

# 3. 从 results/pgfplots_data.json 重新生成矢量图表
python3 scripts/generate_figures.py
```

| 路径 | 说明 |
|---|---|
| `scripts/verify_certificates.py` | 定理 1–5、附录 A–C 与注记 3 的零浮点精确有理数验证器 |
| `scripts/run_experiments.py` | 实验 1–4 全套复现、精确 DP 最优解回放、置信区间与数据表 |
| `src/scheduler_kernel.cpp` | 多场景无线仿真器与 C++17 `-O3` 调度时延微基准 |
| `assets/` | 上述论文图表 |

---

## 引用

```bibtex
@misc{tong2026sqrtw_aoi_csit,
  author       = {Weicheng Tong},
  title        = {Square-Root Weighted and Water-Filling Scheduling for Adversarial Age of Information with Current CSIT},
  year         = {2026},
  howpublished = {Manuscript prepared for IEEE Transactions on Information Theory; Artifact Repository},
  url          = {https://github.com/Sver0411/sqrtw-aoi-csit-artifacts}
}
```

## 开源协议与研究体系

采用 [MIT License](LICENSE) 开源。

属于四层 AIoT 与 CPS 研究体系的 **L3 · 理论与无线调度层**：**L1** [ShiftProof-CSI](https://github.com/Sver0411/ShiftProof-CSI) · [SensorTrust](https://github.com/Sver0411/SensorTrust) | **L2** [TAIS](https://github.com/Sver0411/TAIS) · [AdaptiveSense](https://github.com/Sver0411/AdaptiveSense) | **L3** **sqrtw-aoi-csit-artifacts** · [PQ-Slipstream](https://github.com/Sver0411/PQ-Slipstream) · [IoT-MPQUIC-Scheduler](https://github.com/Sver0411/IoT-MPQUIC-Scheduler) · [NetAdapt-IoT](https://github.com/Sver0411/NetAdapt-IoT) | **L4** [SafeAge-ROS2](https://github.com/Sver0411/SafeAge-ROS2) · [AgriTinyVision](https://github.com/Sver0411/AgriTinyVision) · [EdgeFaultLab](https://github.com/Sver0411/EdgeFaultLab)
