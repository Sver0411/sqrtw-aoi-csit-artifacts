<div align="center">

# 具有当前 CSIT 的对抗信息年龄（AoI）平方根加权与水注调度

**官方证明验证与实验复现仓库**（*IEEE Transactions on Information Theory* 论文配套）

[![English](https://img.shields.io/badge/Language-English-1B4F72?style=flat-square)](README.md)
[![中文](https://img.shields.io/badge/%E8%AF%AD%E8%A8%80-%E7%AE%80%E4%BD%93%E4%B8%AD%E6%96%87-117864?style=flat-square)](README_zh.md)
[![确定性极小极大紧界](https://img.shields.io/badge/%E7%A1%AE%E5%AE%9A%E6%80%A7%E7%B4%A7%E7%95%8C-3%2B2%E2%88%9A2_%E2%89%88_5.828-1B4F72?style=flat-square)](#-核心突破一览)
[![随机水注突破](https://img.shields.io/badge/%E9%9A%8F%E6%9C%BA%E6%B0%B4%E6%B3%A8-2%2B%E2%88%9A3_%E2%89%88_3.732_(-36%25)-117864?style=flat-square)](#-核心突破一览)
[![C++17 内核时延](https://img.shields.io/badge/C%2B%2B17_%E5%86%85%E6%A0%B8-1.33_%C2%B5s%2Fslot_(N%3D1024)-B9770E?style=flat-square)](#-3-微秒级-c17-调度内核性能)
[![有理数证书](https://img.shields.io/badge/%E5%BD%A2%E5%BC%8F%E5%8C%96%E8%AF%81%E4%B9%A6-100%25_%E7%B2%BE%E7%A1%AE%E6%9C%89%E7%90%86%E6%95%B0%E9%AA%8C%E8%AF%81-6C3483?style=flat-square)](#-论文定理与图表一键复现索引)
[![License: MIT](https://img.shields.io/badge/License-MIT-566573?style=flat-square)](LICENSE)

**作者：** 仝伟成（Weicheng Tong）· 山东农业工程学院 · `Sver0411@outlook.com`

</div>

---

## 为什么这项研究很“炸裂”？

在 5G NR URLLC、工业物联网遥测、车联网（V2X）和无人机集群等实时无线广播系统中，基站需要在突发性衰落、环境突变甚至恶意干扰下，尽可能降低 $N$ 个不同重要性（权重 $w_1,\dots,w_N>0$）数据流的加权**信息年龄（Age of Information, AoI）**。

在本文之前，**对抗环境 + 当前信道状态信息（CSIT）下的 AoI 调度**一直悬着**四大未解难题**：
1. **无 CSIT 代价爆炸**：竞争比随用户数二次方恶化为 $\Theta(N^2)$（例如 $N=64$ 时高达 $2N^2 = 8{,}192\times$）；
2. **一般规模与异构权重空白**：有 CSIT 时，此前只知道无权 $N=2$ 为 $2$、无权 $N=3$ 报告了 $8/3$，对**所有 $N\ge 4$ 与任意权重 $w_i>0$ 均无常数竞争界**；
3. **直觉线性加权隐藏致命陷阱**：工程上最自然、最常写的优先级 $\arg\max_{i\in G_t} w_i a_i$（线性加权年龄）在权重偏斜下究竟会崩到什么程度，此前无人刻画；
4. **随机化能否打破确定性天花板未知**，且既有顶会（COMSNETS 2022）的 3 用户附录证明存在中间命题漏洞。

**本文通过统一的二次间隔能量恒等式，一次性彻底解决上述全部四个问题——不仅给出多项精确极小极大（minimax）紧常数与 100% 精确有理数证书，而且把最核心的确定性策略做到“零额外开销、改一个根号即刻上线”！**

---

## 核心突破一览

| 核心问题 / 指标 | 此前研究现状 | **本文精确突破** | **理论与工程价值** |
| :--- | :--- | :--- | :--- |
| **任意 $N$、任意权重的确定性竞争比** | $N\ge 4$ 或 $w_i\neq 1$ 均未知；无 CSIT 为 $2N^2$ | **`SqrtW-MA-CSIT`**（$\arg\max_{i\in G_t}\sqrt{w_i}\,a_i$）：**精确紧界 $3+2\sqrt{2}\approx 5.828$**（零加性常数）；**$N=2$ 任意权重精确为 $2$** | 仅需 6 行 Cauchy–Schwarz 证明 + KMS 三对角矩阵谱下界（收敛阶 $\Theta((\log N)^{-2})$），直接将 $\Theta(N^2)$ 压成精确常数 |
| **直觉线性贪心（$\arg\max w_i a_i$）为何崩盘** | 理论空白 | **精确三段崩塌公式 $C(W)$**：$W\ge\phi^2$ 时严格按 **$1+\sqrt{W}$** 无界爆炸（$W=10^4$ 实测 **$101.00\times$ 精确 OPT**） | 揭示 AoI 面积的二次几何本质决定了必须用 $\sqrt{w_i}\,a_i$ 而非 $w_i a_i$；$W=10^4$ 时实测代价暴降 **$67\times$**（$101.00\times \to 1.50\times$） |
| **无权 $N=3, 4$ 精确界与顶会审计** | COMSNETS 2022 报告 $N=3$ 上界 $8/3\approx 2.667$ | **无权 $N=3$ 精确极小极大值 $d_3=(7+\sqrt{29})/5\approx 2.477$**；**$N=4$ 上界 $r_4<3.0993$**；给出短序列反例修正 COMSNETS 2022 附录 Case 2–3 | 将 $N=3$ 收紧至不可再改进的精确最优值，并由精确整数 DP 证明加权 $N=3$ 可突破 $8/3$（$2.6795 > 8/3$） |
| **随机调度打破确定性极限（盲对手）** | 尚无算法突破确定性下界 | **`SqrtW-WF`**（$O(N\log N)$ 均值水注）：**精确紧界 $2+\sqrt{3}\approx 3.732$**（任意 $N$、任意权重）；$|G_t|\le 2$ 时收紧至 **$2.2153$** | 将最坏竞争比天花板在确定性极限 $3+2\sqrt{2}$ 基础上**硬生生再砍 $36.0\%$** |
| **随机化理论下界与 $N=2$ 精确夹逼** | 空白 | 隐式过期树下界 **$\lim_{N\to\infty}r_N > 2.79037195$**；无权 $r_2\in[1.555068, 1.5589]$（**区间宽度仅 $0.00383$**）；加权 $N=2 \le 1.799$ | 全部由零浮点误差的精确有理数脚本 + 论文附录 A/B/C 完整验证 |
| **真实感多场景无线仿真与公平权衡** | — | **`SqrtW-MA-CSIT`** 平稳信道与同 CSIT Max-Weight 差距 **$\le 0.37\%$**；Gilbert–Elliott 突发衰落较线性贪心降 **$21.6\%$**；$N=1024$ 核耗时仅 **$1.33\text{–}1.77\;\mu\text{s}$** | **零开销即插即用**；同时客观量化 `SqrtW-WF` 在平稳信道多付 $24.4\%\text{–}90.0\%$ 均值以换取 $-36.0\%$ 最坏界保护的真实权衡 |

---

## 核心图表直览

### 1. 权重偏斜崩盘（$101\times \to 1.50\times$）与用户规模 $O(1)$ 压制

<p align="center">
  <img src="assets/fig_adversarial_breakthrough.svg" alt="对抗权重偏斜与用户规模竞争比对比" width="100%"/>
</p>

- **左图：** 在精确离线最优（Exact Integer DP OPT）对抗序列上，直觉线性贪心（$\arg\max w_i a_i$）严格沿着 $1+\sqrt{W}$ 爆炸，在 $W=10^4$ 时高达 **$101.00\times$ OPT**（无论 2 用户核心网还是 8 用户带背景流网络完全一致）；而只需将权重取平方根（`SqrtW-MA-CSIT`），代价立刻稳稳锁死在 **$1.50\times$**（远低于其精确上限 $2.0$）。
- **右图：** 当前 CSIT 将无 CSIT 的 $\Theta(N^2)$ 灾难（$N=64$ 时 $8{,}192\times$）直接压成与 $N$ 无关的常数，且随机水注 `SqrtW-WF`（$2+\sqrt{3}\approx 3.732$）在确定性极小极大渐近线（$3+2\sqrt{2}\approx 5.828$）下方拉出 **$36.0\%$** 的严格鸿沟。

---

### 2. 突发衰落无线性能与鲁棒性—效率前沿

<p align="center">
  <img src="assets/fig_wireless_tradeoff.svg" alt="Gilbert-Elliott 突发衰落与鲁棒性效率权衡" width="100%"/>
</p>

- **左图（Gilbert–Elliott 突发衰落，$W=1000$，20 组独立种子）：** `SqrtW-MA-CSIT` 与同 CSIT 二次李雅普诺夫 `Max-Weight-CSIT` 曲线几乎完全重合（差距 $\le 0.26\%$），在 $N=50$ 时较直觉线性贪心降低加权 AoI **$21.6\%$**（$17.056$ vs. $21.750$），较轮询 `RR-CSIT` 降低 **$65.3\%$**（$49.140$）。
- **右图（实事求是的鲁棒性—效率权衡）：** 因为最大化 $\sqrt{w_i}\,a_i$ 与最大化 $w_i a_i^2$ 严格同序，`SqrtW-MA-CSIT` 在平稳信道与突发衰落/干扰下几乎**零性能损耗**（$\le 0.37\%$）；而 `SqrtW-WF` 为了对抗盲对手均衡的是条件期望而非样本轨迹尖峰，因此诚实地付出 **$+24.4\%\text{–}+90.0\%$** 的平稳均值代价来换取最坏界再降 **$36.0\%$**。

---

### 3. 微秒级 C++17 调度内核性能

<p align="center">
  <img src="assets/fig_kernel_latency.svg" alt="C++17 调度内核每时隙耗时" width="84%"/>
</p>

- 在 **$N = 1024$ 用户**规模下（`Apple clang 17 -O3`，macOS arm64，预构建可用用户列表）：
  - **`SqrtW-MA-CSIT`**：**$1.33\text{–}1.77\;\mu\text{s}$/slot**（$O(N)$，仅占 **4.2 KB** 内存）—— 相比 $500\;\mu\text{s}$ 的 5G NR 30 kHz 时隙仍有 **$>280\times$** 计算余量；
  - **`SqrtW-WF`**：**$13.08\text{–}22.30\;\mu\text{s}$/slot**（$O(N\log N)$，占 **28.8 KB** 内存）。
- *测速口径说明：* 上述时间为编译后的宿主机调度内核计算耗时（含打分/水注阈值、随机数抽样与状态更新），不包含物理层 CSI 估计、反馈信令与嵌入式 MCU 端到端 I/O 开销。

---

## 快速一键复现（零第三方 Python 依赖）

仅需 **Python 3.10+**（纯标准库）与 **C++17 编译器**（默认 `c++`，可通过 `CXX` 或 `--cxx` 指定）：

```sh
# 1. 一键验证论文全部 13 项精确整数/有理数证书（约 9 秒完成）
python3 scripts/verify_certificates.py

# 2. 一键重跑全部 4 组实验（对抗精确 OPT、平稳信道、GE 衰落与干扰、C++17 测速）
python3 scripts/run_experiments.py

# 3. 从 results/pgfplots_data.json 一键重新生成全部矢量 SVG 图表
python3 scripts/generate_figures.py
```

---

## 仓库目录结构

| 路径 | 内容说明 |
| :--- | :--- |
| `scripts/verify_certificates.py` | 纯标准库精确验证器：覆盖 Theorem 1–5、Appendix A–C 与 Remark 3 全部有理数/整数证书 |
| `scripts/run_experiments.py` | 完整实验流水线（Exp 1–4）：精确整数 DP OPT、20 种子无线仿真、95% Student-$t$ 置信区间与表格导出 |
| `scripts/aoi_model.py` | 整数年龄回放引擎、离线最优动态规划（DP）与几何对抗序列构造器 |
| `scripts/generate_figures.py` | 从 `results/pgfplots_data.json` 生成 `assets/` 下全部无损矢量 SVG 图表 |
| `src/scheduler_kernel.cpp` | 固定随机种子的多场景无线仿真器与 C++17 `-O3` 内核时延基准程序 |
| `assets/*.svg` | 本文 README 展示的高清无损矢量 SVG 图表 |
| `results/experiment_data.json` | 全精度实验结果、随机种子记录、校验和、统计区间与原始测速批次 |
| `results/experiments_and_tables.md` | Exp 1–4 完整 Markdown 表格与统计汇总 |
| `results/pgfplots_data.json` | 论文图表精确坐标数据 |
| `LICENSE`, `CITATION.cff` | MIT 开源协议与标准学术引用元数据 |

---

## 论文定理与图表一键复现索引

| 论文条目 | 一键复现命令 | 验证内容与精确输出 |
| :--- | :--- | :--- |
| **Theorem 1**（KMS 与 3 用户见证） | `python3 scripts/verify_certificates.py --check theorem-1` | KMS 逆矩阵与特征值区间（$m{=}1\text{–}17$）；加权 3 用户精确 DP 比值 `10187567236/3802062597 > 8/3` |
| **Theorem 2**（线性贪心崩塌 $C(W)$） | `python3 scripts/verify_certificates.py --check theorem-2` | $C(W)$ 三段闭式解、衔接点与 pre/post 两种计费口径下的精确对抗代价 |
| **Theorem 3**（$N{=}3,4$ 与审计） | `python3 scripts/verify_certificates.py --check theorem-3` | 精确 $d_3=(7+\sqrt{29})/5$；$r_4\in(3.099265505895,3.099265505896)$；COMSNETS Case 2 (`150` vs `146`) 与 Case 3 (`63` vs `60`) |
| **Theorem 4**（`SqrtW-WF`） | `python3 scripts/verify_certificates.py --check theorem-4` | 连续势函数漂移恒等式与 $R(K_\Delta)$（含 $R(K_2)=(4+\sqrt{7})/3$） |
| **Theorem 5**（$N{=}2$ 马尔可夫下界） | `python3 scripts/verify_certificates.py --check theorem-5` | 三状态链 $(S,I,J)$ 精确下界 `326975415980329/210264358580329`（$\approx 1.55506819$） |
| **Appendix A**（隐式过期下界） | `python3 scripts/verify_certificates.py --check appendix-a` | 19/20 阶有理泰勒界 + 14 阶单纯形卷积精确求和 $> 2.79037195$ |
| **Appendix B**（无权 $r_2$ 上界） | `python3 scripts/verify_certificates.py --check appendix-b` | 38 节点分段线性函数 + 6,000 分箱证书 $\le 15589/10000$，校验和 `(1348305, 9082596032142056, 14935763577370216)` |
| **Appendix C**（加权 $N{=}2$ 上界） | `python3 scripts/verify_certificates.py --check appendix-c` | 73 行精确有理阈值表 $\le 1799/1000$，所有端点严格裕度 $> 5.8\times 10^{-5}$ |
| **Remark 3**（非同步初始年龄） | `python3 scripts/verify_certificates.py --check remark-3` | $(H_0{+}1,H_0)$ 初始条件下 $T{=}10,H_0{=}1000$ 精确比值 `10065/1066` |
| **Exp 1–4 与 Fig 1–4** | `python3 scripts/run_experiments.py` | 完整复现 `results/experiments_and_tables.md` 中 7 张表格与全部绘图数据 |

---

## 全精度 SHA-256 校验（Exp 1–3）

运行下方命令可逐比特核验 Exp 1–3 的全部确定性代价、精确 DP 与 20 种子仿真记录：

```sh
python3 - <<'PY'
import hashlib, json
from pathlib import Path

data = json.loads(Path("results/experiment_data.json").read_text())
keys = ("experiment_1", "experiments_2_and_3", "experiment_3b_exact_tail")
encoded = json.dumps({k: data[k] for k in keys}, sort_keys=True, separators=(",", ":"), allow_nan=False)
actual = hashlib.sha256(encoded.encode()).hexdigest()
assert actual == "d6878eeed01d1ee3419dc2020d1c93db265f75372ef56ec543e7f0612eac7fb6", actual
print("PASS: 实验 1–3 与全精度基准 SHA-256 完全一致。")
PY
```

---

## 引用方式

```bibtex
@misc{tong2026sqrtw_aoi_csit,
  author       = {Weicheng Tong},
  title        = {Square-Root Weighted and Water-Filling Scheduling for Adversarial Age of Information with Current CSIT},
  year         = {2026},
  howpublished = {Manuscript prepared for IEEE Transactions on Information Theory; Artifact Repository},
  url          = {https://github.com/Sver0411/sqrtw-aoi-csit-artifacts}
}
```
