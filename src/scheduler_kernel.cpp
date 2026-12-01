#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <numeric>
#include <string>
#include <utility>
#include <vector>

using Clock = std::chrono::steady_clock;

struct Random {
    std::uint64_t state;
    std::uint64_t next() {
        auto z = (state += 0x9e3779b97f4a7c15ULL);
        z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
        z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
        return z ^ (z >> 31);
    }
    double unit() { return (next() >> 11) * 0x1.0p-53; }
};

enum Policy { rr, ma, linear, mw, reliability, sqrt_ma, wf, blind, count };

struct Scheduler {
    Policy rule;
    const std::vector<double>& weight;
    const std::vector<double>& root;
    const std::vector<double>& prob;
    std::vector<int> age;
    std::vector<double> mean;
    std::vector<std::pair<double, int>> order;
    int next_rr = 0;
    Random rng;

    Scheduler(Policy rule, const std::vector<double>& w, const std::vector<double>& s,
              const std::vector<double>& p, std::uint64_t seed)
        : rule(rule), weight(w), root(s), prob(p), age(w.size(), 1),
          mean(rule == wf ? w.size() : 0, 1.0), rng{seed} {
        if (rule == wf) order.reserve(w.size());
    }

    double score(int i) const {
        const double h = age[i];
        switch (rule) {
            case linear: return weight[i] * h;
            case mw: return weight[i] * h * (h + 2.0);
            case reliability: return root[i] * h / std::sqrt(prob[i]);
            case sqrt_ma: return root[i] * h;
            default: return h;
        }
    }

    int fill(const std::vector<int>& good) {
        if (good.empty()) return -1;
        if (good.size() == 1) {
            mean[good.front()] = 0.0;
            return good.front();
        }
        order.clear();
        for (int i : good) order.emplace_back(root[i] * mean[i], i);
        std::sort(order.begin(), order.end(), [](const auto& a, const auto& b) {
            if (a.first != b.first) return a.first > b.first;
            return a.second < b.second;
        });
        double inverse = 1.0 / order[0].first;
        double level = 0.0;
        std::size_t active = 1;
        while (active < order.size() && order[active].first > level) {
            inverse += 1.0 / order[active].first;
            level = static_cast<double>(active) / inverse;
            ++active;
        }
        double draw = rng.unit();
        int chosen = -1;
        for (std::size_t k = 0; k < active; ++k) {
            const auto [v, i] = order[k];
            const double mass = std::max(0.0, 1.0 - level / v);
            if (chosen < 0 && (draw < mass || k + 1 == active)) chosen = i;
            draw -= mass;
            mean[i] = level / root[i];
        }
        return chosen;
    }

    int step(const std::vector<int>& good, const std::vector<int>& all) {
        int chosen = -1;
        if (rule == wf) {
            chosen = fill(good);
            for (auto& value : mean) value += 1.0;
        } else if (rule == rr) {
            if (!good.empty()) {
                const auto it = std::lower_bound(good.begin(), good.end(), next_rr);
                chosen = it == good.end() ? good.front() : *it;
                next_rr = (chosen + 1) % static_cast<int>(age.size());
            }
        } else {
            const auto& candidates = rule == blind ? all : good;
            double best = -1;
            for (int i : candidates) {
                const double v = score(i);
                if (v > best) {
                    best = v;
                    chosen = i;
                }
            }
            if (rule == blind && !std::binary_search(good.begin(), good.end(), chosen)) chosen = -1;
        }
        for (int i = 0; i < static_cast<int>(age.size()); ++i)
            age[i] = i == chosen ? 1 : age[i] + 1;
        return chosen;
    }

    std::size_t bytes() const {
        return sizeof(*this) + age.capacity() * sizeof(int) +
            mean.capacity() * sizeof(double) + order.capacity() * sizeof(order.front());
    }
};

using Mask = std::uint64_t;

std::vector<Mask> word(int n, int t, int mode, std::uint64_t seed,
                       const std::vector<double>& p, bool target_high) {
    Random rng{seed};
    std::vector<Mask> masks(t);
    std::vector<bool> state(n);
    std::vector<double> recovery(n), enter(n);
    for (int i = 0; i < n; ++i) {
        // GE emissions p_bad=0.05 and p_good=0.98, matched stationary marginals.
        const double stationary_good = (p[i] - 0.05) / 0.93;
        recovery[i] = 1.0 / (10.0 + 40.0 * i / (n - 1));
        enter[i] = recovery[i] * (1.0 - stationary_good) / stationary_good;
        state[i] = rng.unit() < stationary_good;
    }
    int jam_left = 0;
    for (int j = 0; j < t; ++j) {
        if (mode == 2 && jam_left == 0 && rng.unit() < 0.023)
            jam_left = 12 + static_cast<int>(rng.next() % 49);
        const int regime = (j / 1250) % 4;
        for (int i = 0; i < n; ++i) {
            double success = p[i];
            if (mode == 1) {
                if (j != 0 && rng.unit() < (state[i] ? enter[i] : recovery[i]))
                    state[i] = !state[i];
                success = state[i] ? 0.98 : 0.05;
            } else if (mode == 2) {
                if (regime == 1) success = 0.08 + 0.44 * p[i];
                if (regime == 2) success = 1.0 - p[i];
                if (regime == 3) success = 0.20 + 0.76 * p[i];
            }
            const bool target = target_high ? i >= n - (n + 3) / 4 : i < (n + 3) / 4;
            if (rng.unit() < success && !(mode == 2 && target && jam_left > 0))
                masks[j] |= Mask{1} << i;
        }
        if (jam_left > 0) --jam_left;
    }
    return masks;
}

void simulations() {
    int id, n, t, mode, high;
    std::uint64_t channel_seed, policy_seed;
    while (std::cin >> id >> n >> t >> mode >> high >> channel_seed >> policy_seed) {
        std::vector<double> w(n), root(n), p(n);
        for (auto& x : w) std::cin >> x;
        for (auto& x : p) std::cin >> x;
        std::transform(w.begin(), w.end(), root.begin(), [](double x) { return std::sqrt(x); });
        const auto masks = word(n, t, mode, channel_seed, p, high != 0);
        std::vector<Scheduler> policies;
        policies.reserve(count);
        for (int k = 0; k < count; ++k)
            policies.emplace_back(static_cast<Policy>(k), w, root, p, policy_seed);
        std::vector<std::vector<double>> histogram(count, std::vector<double>(t + 2));
        std::vector<std::vector<double>> per_slot(count);
        double sums[count]{}, expected = 0.0;
        std::vector<int> all(n), good;
        std::iota(all.begin(), all.end(), 0);
        good.reserve(n);
        Mask digest = 14695981039346656037ULL;
        long offers = 0, empty = 0;
        for (const auto mask : masks) {
            digest = (digest ^ mask) * 1099511628211ULL;
            good.clear();
            for (int i : all) if (mask & (Mask{1} << i)) good.push_back(i);
            offers += good.size();
            empty += good.empty();
            for (int k = 0; k < count; ++k) {
                auto& policy = policies[k];
                const int served = policy.step(good, all);
                if (served >= 0 && !(mask & (Mask{1} << served))) std::abort();
                double cost = 0.0;
                for (int i : all) {
                    cost += w[i] * policy.age[i];
                    histogram[k][policy.age[i]] += w[i];
                    if (k == wf) expected += w[i] * policy.mean[i];
                }
                sums[k] += cost;
                per_slot[k].push_back(cost);
            }
        }
        const double mass = t * std::accumulate(w.begin(), w.end(), 0.0);
        const int quantile_index = (99 * t + 99) / 100 - 1;
        std::cout << id << ' ' << digest << ' ' << offers << ' ' << empty;
        for (int k = 0; k < count; ++k) {
            double prefix = 0.0;
            int quantile = 0;
            for (; quantile < t + 1; ++quantile) {
                prefix += histogram[k][quantile];
                if (prefix >= 0.99 * mass) break;
            }
            auto& values = per_slot[k];
            std::nth_element(values.begin(), values.begin() + quantile_index, values.end());
            std::cout << ' ' << (k == wf ? expected : sums[k]) / t << ' '
                      << sums[k] / t << ' ' << quantile << ' ' << values[quantile_index];
        }
        std::cout << '\n';
    }
}

void runtime() {
    constexpr int span = 256;
    for (int n = 2; n <= 1024; n *= 2) {
        std::vector<double> w(n), root(n), p(n, 0.55);
        std::vector<int> all(n);
        std::iota(all.begin(), all.end(), 0);
        for (int i : all) {
            w[i] = 1.0 + i % 13;
            root[i] = std::sqrt(w[i]);
        }
        for (const int dense : {0, 1}) {
            Random trace_rng{20261201};
            std::vector<std::vector<int>> trace(span);
            for (auto& good : trace)
                for (int i : all)
                    if (trace_rng.unit() < (dense ? 1.0 : 0.55)) good.push_back(i);
            for (const auto rule : {sqrt_ma, wf}) {
                for (int rep = 0; rep < 7; ++rep) {
                    Scheduler sched(rule, w, root, p, 992872 + rep);
                    unsigned checksum = 0;
                    for (int k = 0; k < 2048; ++k) sched.step(trace[k % span], all);
                    constexpr int slots = 16384;
                    const auto start = Clock::now();
                    for (int k = 0; k < slots; ++k)
                        checksum += static_cast<unsigned>(sched.step(trace[k % span], all) + 1);
                    const double us = std::chrono::duration<double, std::micro>(Clock::now() - start).count() / slots;
                    std::cout << n << ' ' << dense << ' ' << rule << ' ' << rep << ' '
                              << us << ' ' << sched.bytes() << ' ' << checksum << '\n';
                }
            }
        }
    }
}

int main(int argc, char** argv) {
    std::cout << std::setprecision(17);
    if (argc > 1 && std::string(argv[1]) == "runtime") runtime();
    else simulations();
}
