#!/usr/bin/env python3
"""Check the manuscript's finite certificates using integers and rational arithmetic."""

import argparse
from fractions import Fraction as F
from functools import total_ordering
import sys

# Keep command runs from writing path-bearing bytecode into the artifact.
sys.dont_write_bytecode = True

from aoi_model import (
    advance, compress, contest_certificate, contest_runs, eligible,
    middle_range_example, offline_cost, policy_cost, upper_range_example,
)


@total_ordering
class Surd:
    """Exact arithmetic in a real quadratic field, in the basis (1, sqrt(d))."""

    def __init__(self, rational, radical, radicand):
        self.a = F(rational)
        self.b = F(radical)
        self.d = F(radicand)

    def coerce(self, other):
        if isinstance(other, Surd):
            assert self.d == other.d
            return other
        return Surd(other, 0, self.d)

    def __add__(self, other):
        other = self.coerce(other)
        return Surd(self.a + other.a, self.b + other.b, self.d)

    __radd__ = __add__

    def __neg__(self):
        return Surd(-self.a, -self.b, self.d)

    def __sub__(self, other):
        return self + (-self.coerce(other))

    def __rsub__(self, other):
        return -self + other

    def __mul__(self, other):
        other = self.coerce(other)
        return Surd(self.a * other.a + self.d * self.b * other.b,
                    self.a * other.b + self.b * other.a, self.d)

    __rmul__ = __mul__

    def __truediv__(self, other):
        other = self.coerce(other)
        norm = other.a**2 - self.d * other.b**2
        return self * Surd(other.a / norm, -other.b / norm, self.d)

    def __rtruediv__(self, other):
        return self.coerce(other) / self

    def __pow__(self, exponent):
        assert isinstance(exponent, int) and exponent >= 0
        result = self.coerce(1)
        for _ in range(exponent):
            result *= self
        return result

    def sign(self):
        a, b, d = self.a, self.b, self.d
        if a >= 0 and b >= 0:
            return int(a > 0 or b > 0)
        if a <= 0 and b <= 0:
            return -1
        difference = a*a - d*b*b
        return ((difference > 0) - (difference < 0)) * (1 if a > 0 else -1)

    def __eq__(self, other):
        return (self - other).sign() == 0

    def __lt__(self, other):
        return (self - other).sign() < 0


def positive_leading_minors(diagonal, coupling_squares, x):
    previous, current = 1, diagonal[0] - x
    if current <= 0:
        return False
    for d, edge in zip(diagonal[1:], coupling_squares):
        previous, current = current, (d - x) * current - edge * previous
        if current <= 0:
            return False
    return True


def smallest_eigenvalue_interval(diagonal, coupling_squares):
    # Sylvester's criterion applied to the symmetric matrix minus x times I.
    lo, hi = F(0), F(2)
    assert positive_leading_minors(diagonal, coupling_squares, lo)
    assert not positive_leading_minors(diagonal, coupling_squares, hi)
    for _ in range(56):
        mid = (lo + hi) / 2
        if positive_leading_minors(diagonal, coupling_squares, mid):
            lo = mid
        else:
            hi = mid
    return lo, hi


def verify_kms():
    # With D_ii=q^i and q=1/sqrt(2), D^-1 K D has powers of 1/2 above
    # the diagonal and ones below. Its inverse is an integer tridiagonal.
    root2 = Surd(0, 1, 2)
    q = root2 / 2
    rho = 3 + 2 * root2
    assert (1 + root2)**2 == (1 + q) / (1 - q) == rho
    assert 2 * (1 - q*q) == 1
    previous_upper = F(1)  # L_1
    for m in range(2, 18):
        diagonal = [2] + [3] * (m - 2) + [2]

        def entry(i, j):
            return F(1, 2**(j - i)) if j > i else F(1)

        for i in range(m):
            for j in range(m):
                product = entry(i, j) * diagonal[j]
                if j > 0:
                    product -= entry(i, j - 1)
                if j < m - 1:
                    product -= 2 * entry(i, j + 1)
                assert product == int(i == j)

        # The symmetric restriction implements the reflection condition of
        # the centered cosine mode. Check that it contains the first root.
        symmetric_diagonal = diagonal[:(m + 1) // 2]
        symmetric_edges = [2] * (len(symmetric_diagonal) - 1)
        if m % 2:
            symmetric_edges[-1] = 4
        else:
            symmetric_diagonal[-1] -= root2
        interval = smallest_eigenvalue_interval(diagonal, [2] * (m - 1))
        assert smallest_eigenvalue_interval(symmetric_diagonal, symmetric_edges) == interval
        lo, hi = interval

        def cosine_boundary(x):
            # x = 2(1 - 2q cos(theta) + q^2). For an even number of
            # entries divide the centered mode by cos(theta/2).
            cosine = (3 - x) / (2 * root2)
            previous = F(1)
            current = cosine if m % 2 else 2 * cosine - 1
            for _ in range(m // 2 - (m % 2 == 0)):
                previous, current = current, 2 * cosine * current - previous
            return current - q * previous

        # The endpoint relation v_0=q v_1 holds at the same spectral root.
        assert cosine_boundary(lo) > 0 >= cosine_boundary(hi)
        assert previous_upper < 1 / hi <= 1 / lo < rho
        previous_upper = 1 / lo
        if m == 2:
            assert lo < 2 - root2 < hi
            assert 1 / (2 - root2) == 1 + q

    print("Theorem 1 KMS: exact inverse and leading spectral intervals for m=1–17")


def verify_weighted_witness():
    horizon = 100_008
    word = [1 << ((t - 1) % 4) if t % 4 else 0 for t in range(1, horizon + 1)]
    first_level = []
    contests = {}

    def add_gap(user, start, end):
        mask = 1 << user
        assert 1 <= start < end <= horizon and (start - 1) % 4 == (end - 1) % 4 == user
        for slot in range(start + 4, end, 4):
            assert word[slot - 1] == mask
            word[slot - 1] = 0
        if user == 2:
            return
        ratio = (F(2, 3), F(1, 2))[user]
        for exponent in (4, 3, 2, 1):
            cut = int(start + (end - start) * ratio**exponent)
            child = user + 1
            cut -= (cut - child - 1) % 4
            length = 4 * (1 + (cut - start) // 16)
            assert start < cut - length < cut < end and 4 * length > cut - start
            assert cut not in contests and word[cut - 1] == 1 << child
            contests[cut] = child
            if user == 0:
                first_level.append(cut)
            add_gap(child, cut - length, cut)
            word[cut - 1] = mask | (1 << child)

    add_gap(0, 1, 100001)
    assert first_level == [19754, 29630, 44442, 66666]
    assert len(contests) == 20
    weights = (1, 16, 256)
    online = 0
    ages = (1, 1, 1)
    for slot, mask in enumerate(word, 1):
        actions = eligible(mask)
        action = max(actions, key=lambda i: weights[i] * ages[i]**2, default=-1)
        if slot in contests:
            assert action == contests[slot]
        ages, added = advance(ages, weights, action, 1)
        online += added
    optimum = offline_cost(compress(word), weights)
    assert (online, optimum) == (10187567236, 3802062597)
    assert F(online, optimum) > F(8, 3)
    print(f"Theorem 1 weighted witness: {online}/{optimum} > 8/3")


def verify_linear():
    root5 = Surd(0, 1, 5)
    phi_squared = (3 + root5) / 2
    sigma_boundary = 1 / phi_squared

    def polynomial(c, sigma):
        return (1 + sigma) * c**2 - 4 * c + 1

    def induction_slack(c, sigma, u):
        alpha = c / (c - 1)
        assert 1 / alpha + 1 / c == 1
        return alpha*u**2 + c*(1-u)**2 + (c-1)*sigma - alpha

    assert F(1, 3) < sigma_boundary < F(3, 4)
    assert sigma_boundary**2 - 3*sigma_boundary + 1 == 0
    assert polynomial(phi_squared, sigma_boundary) == 0
    assert phi_squared == 1 + (1 + root5) / 2
    assert polynomial(2, F(3, 4)) == 0

    for sigma in (F(1), F(7, 8), F(3, 4)):
        # On this whole interval, u is capped and 4*sigma-3 is nonnegative.
        c = F(2)
        assert 1 - sigma <= 1 - 1/c
        slack = induction_slack(c, sigma, 1 - sigma)
        assert slack == sigma * (4*sigma - 3) >= 0

    for weight in (F(3, 2), F(2), F(5, 2), F(4), F(10)):
        sigma = 1 / weight
        if weight < phi_squared:
            c = (2 + Surd(0, 1, 3 - sigma)) / (1 + sigma)
            assert polynomial(c, sigma) == 0
            assert polynomial(2, sigma) <= 0
            assert polynomial(1 / sigma, sigma) <= 0
            assert c >= max(2, 1 / sigma)
            u = 1 - sigma
            times, finish = middle_range_example(weight, 42, 10**14)
        else:
            c = 1 + Surd(0, 1, weight)
            assert (c - 1)**2 == weight and c <= weight
            u = 1 - 1/c
            times, finish = upper_range_example(weight, 42, 10**14)
        assert induction_slack(c, sigma, u) == 0
        z = 1 / (c - 1)
        limiting_numerator = (1 + z)**2 * (1 - u*u) + sigma
        limiting_denominator = (1 - u)**2 + z*z*(1 - u*u) + sigma
        assert limiting_numerator == c * limiting_denominator
        runs = contest_runs(weight, times, finish)
        certificate = contest_certificate(weight, times, finish)
        integer_weights = (weight.numerator, weight.denominator)
        for clock in ("pre", "post"):
            # The pre-charge trace omits its last service and adds the
            # common initial cost. This implements Equation (1) exactly.
            if clock == "pre":
                clipped = runs[:-1] + [(1, runs[-1][1] - 1)]
                initial = sum(integer_weights)
            else:
                clipped, initial = runs, 0
            online = F(policy_cost(clipped, integer_weights, "linear") + initial,
                       weight.denominator)
            optimum = F(offline_cost(clipped, integer_weights) + initial, weight.denominator)
            assert online == F(certificate[clock]["online"])
            assert optimum == F(certificate[clock]["opt"])
            assert 0 < c - online / optimum < F(1, 50)

    print("Theorem 2: three C(W) regimes, both junctions, and exact pre/post contest costs")


def verify_three_four_users():
    root29 = Surd(0, 1, 29)
    r = (7 + root29) / 5
    lam, a, kappa = r - 2, r - 1, F(4, 5)
    assert 0 < lam < kappa < a
    assert a - 1/a == kappa and 5*lam**2 + 6*lam - 4 == 0
    assert (2*lam + kappa)*(lam + kappa) - (kappa - 2)**2 == kappa
    alpha, beta = (2 - lam)/(2*lam), (1 - lam)/lam
    assert 2*lam*alpha**2 == 2*lam + a
    assert alpha == beta + F(1, 2)
    assert a + lam > 1 - lam and 2*lam > lam**2/(a + lam)
    u = root29 - 5
    assert 0 < u < 1 and u**2 + 10*u - 4 == 0
    assert 4 + u**2 == r * (1 + 2*u**2 + (1-u)**2)
    print("Theorem 3 N=3: exact identities for d_3 = (7 + sqrt(29))/5")

    def cubic(x):
        return ((9*x - 61)*x + 131)*x - 88

    lo, hi = F(3), F(31, 10)
    endpoint = F("3.099265505896")
    assert lo < endpoint < hi
    assert cubic(lo) == -1 and cubic(hi) == F(9, 1000)
    assert cubic(endpoint - F(1, 10**12)) < 0 < cubic(endpoint)
    # The derivative is positive and strictly increasing on this interval.
    assert 27*lo**2 - 122*lo + 131 > 0 and 54*lo - 122 > 0
    for x in (lo, F(61, 20), endpoint, hi):
        diag1 = 2 + (x-2)/(x-1)
        diag2 = 2 + (x-3)/(x-2)
        diag3 = F(1, 2) + (x-3)/(x-2)
        minor2 = diag1 * diag2 - 1
        assert diag1 > 0 and minor2 > 0
        assert (minor2 * diag3 - diag1) * (x-1) * (x-2)**2 == cubic(x)
        kappa3 = x * (x-3)/(x-2)
        assert x - 1 - kappa3 == 2/(x-2)
    print("Theorem 3 N=4: unique cubic root in (3.099265505895, 3.099265505896)")

    for case, word, alternatives, histories, expected in (
        (2, [1, 2, 4, 1, 1, 7, 2, 4, *([0]*5), 1],
         {0: 146, 1: 150, 2: 148}, ((2, 3), (1, 2)), (150, 146)),
        (3, [1, 2, 4, 1, 2, 5, 4, 0, 1],
         {0: 60, 2: 63}, ((3, 4, 5), (1, 2, 3)), (63, 60)),
    ):
        weights = (1, 1, 1)
        runs = compress(word)
        assert (policy_cost(runs, weights, "age"), offline_cost(runs, weights)) == expected
        assert min(alternatives, key=alternatives.get) == 0
        winner = max(alternatives, key=alternatives.get)
        for forced, cost in alternatives.items():
            ages, total, trace = (1, 1, 1), 0, []
            for index, mask in enumerate(word):
                choices = eligible(mask)
                action = forced if index == 5 else max(choices, key=ages.__getitem__, default=-1)
                assert action < 0 or action in choices
                ages, added = advance(ages, weights, action, 1)
                total += added
                if 5 <= index < 5 + len(histories[0]):
                    trace.append(ages[0])
            assert total == cost
            if forced in (winner, 0):
                assert tuple(trace) == histories[0 if forced == winner else 1]
        print(f"Theorem 3 COMSNETS Appendix Case {case}: MA {expected[0]}, OPT {expected[1]}")


def verify_water_filling():
    # Jensen at the uniform service probabilities, and the coefficient of
    # each branch of the potential's drift, are evaluated in exact fields.
    for delta in range(2, 65):
        k = F(delta * (2*delta - 1), (delta - 1)**2)
        assert k == delta * ((1 - F(1, delta))**-2 - 1)
        assert k == 2 + F(3, delta - 1) + F(1, (delta - 1)**2) > 2

    for k in (F(2), F(6), F(15, 4)):
        s = Surd(0, 1, k + 1)
        a, b = 1/(2*s), s/(s-1)
        assert 2*k*a*(b-1) == 1 + 2*a
        ratio = (s+1)/(s-1)
        assert (1 + 2*a)*b == ratio
        if k == 2:
            assert ratio == 2 + s
            assert (1 + 1/s)/(1 - 1/s) == ratio
        if k == 6:
            assert ratio == (4 + s)/3
    print("Theorem 4: exact potential drift and R(K), including R(K_2) = (4 + sqrt(7))/3")


def verify_markov_lower():
    length = (F(1), F(93, 100), F(39, 40))
    tail = tuple(length[i] * x for i, x in enumerate((F(3, 5), F(18, 25), F(69, 100))))
    stay = (F(96, 221), F(10381, 29381), F(34983, 96583))
    flip = (1, 2, 2)
    potential = (F(0), F(21, 100), F(9, 50))
    debt_min = (min(length), tail[0], min(tail[1:]))
    gains = tuple(stay[i] * length[0] * length[i] for i in range(3))
    assert all((20_000*x).denominator == 1 for x in (*length, *tail))
    for i, j in enumerate(flip):
        assert 0 < stay[i] < 1 and 0 < tail[i] < length[i]
        assert (1-stay[i]) * (length[j]*tail[i] + potential[j]) == gains[i] + potential[i]
        assert stay[i] * length[0] * debt_min[i] >= potential[i]

    masses = (1, 1-stay[0], (1-stay[0])*(1-stay[1])/stay[2])
    pi = tuple(x / sum(masses) for x in masses)
    assert sum(pi) == 1 and min(pi) > 0
    incoming = [F(0)] * 3
    for i, j in enumerate(flip):
        incoming[0] += pi[i] * stay[i]
        incoming[j] += pi[i] * (1-stay[i])
    assert tuple(incoming) == pi
    gain = sum(p * g for p, g in zip(pi, gains))
    baseline = sum(p * (x*x + y*y)/2 for p, x, y in zip(pi, length, tail))
    assert gain == F(887587591527, 2340062863832)
    assert baseline == F(319812089400680409, 468012572766400000)
    ratio = 1 + gain/baseline
    assert ratio == F(326975415980329, 210264358580329)
    enclosure_width = F(15589, 10000) - ratio
    assert F("0.0038318078") < enclosure_width < F("0.0038318079")
    print(f"Theorem 5 two-user Markov chain: exact lower bound {ratio}")


def verify_initialization():
    weights, horizon, initial_age = (1, 1), 10, 1000
    initial = (initial_age + 1, initial_age)
    runs = [(3, 1), (1, horizon - 1)]
    online = policy_cost(runs, weights, "age", initial)
    first, second = (
        first_cost + advance(ages, weights, 0, horizon - 1)[1]
        for ages, first_cost in (advance(initial, weights, action, 1) for action in (0, 1))
    )
    triangular = horizon * (horizon + 1) // 2
    assert online == first == horizon*(initial_age+1) + triangular
    assert second == initial_age + horizon + 1 + triangular
    ratio = F(first, min(first, second))
    assert ratio == F(10065, 1066)
    print(f"Remark 3: nonuniform initialization ratio {ratio} at T=10 and H_0=1000")


def verify_hidden_expiration():
    """Appendix A: rational moment bounds and 14 simplex distances."""
    from functools import cache
    from math import factorial, isqrt

    def mul(a, b):
        c = [F(0)] * (len(a) + len(b) - 1)
        for i, v in enumerate(a):
            for j, w in enumerate(b):
                c[i+j] += v*w
        return c

    @cache
    def moment(i, degree, taper=0):
        return sum(F((-1)**j * factorial(taper) * factorial(i+j),
                     factorial(j) * factorial(i+j+1+taper))
                   for j in range(degree+1))

    def bounds(poly):
        pairs = [sorted((v*moment(i,19), v*moment(i,20)))
                 for i,v in enumerate(poly)]
        return sum(p[0] for p in pairs), sum(p[1] for p in pairs)

    def upper_sqrt(x):
        scale = 10**12
        return F(isqrt(x.numerator*scale**2//x.denominator)+1, scale)

    p, mu, alpha = [F(1), F(-5,3), F(2,3)], F(171048,10**6), F(7,5)
    q = mul(p, [-mu,1])
    a0,a1 = bounds(mul(p,p))
    b0,b1 = bounds(mul(p,q))
    _,d1 = bounds(mul(q,q))
    radius = max(mu,1-mu)
    assert alpha * radius**2 < 1
    m = 1/upper_sqrt(a1)
    n = 1/upper_sqrt(a1*a1+alpha*alpha*d1*d1)
    e = m*n*(a0-alpha*max(abs(b0),abs(b1))*radius)
    assert e > 0
    p = [factorial(i)*v for i,v in enumerate(p)]
    q = [factorial(i)*v for i,v in enumerate(q)]
    pp = mul(p,p)
    pair = [-alpha*v for v in mul(q,q)]
    for i,v in enumerate(pp):
        pair[i] += v

    def simplex(poly, j):
        return sum(v*moment(i+j-1,19,1)/factorial(i+j-1)
                   for i,v in enumerate(poly))

    power, value = [F(1)], F(1)
    for j in range(1,15):
        k = j//2
        if j % 2:
            value += n**k*(m+e)*simplex(mul(power,p),j)
        else:
            value += n**(k-1)*m*e*simplex(mul(power,pp),j)
            power = mul(power,pair)
            value += n**k*simplex(power,j)
    assert value > F(279037195,10**8)
    print(f"Appendix A: exact hidden-expiration lower bound > 2.79037195")


def verify_unweighted_potential():
    """Appendix B: rational reserve and carry inequalities in 6,000 bins."""
    from bisect import bisect_right

    knots = [F(1,2), F(545,1000)] + [F(i,1000) for i in range(550,721,5)] + [F(1)]
    values = [F(x,100000) for x in (
        50000,54500,55097,55597,56111,56632,57158,57685,58207,58715,59237,
        59772,60324,60894,61488,62110,62766,63461,64165,64922,65740,66626,
        67588,68637,69787,71052,72452,74008,75751,77717,79953,82522,85509,
        89032,93258,98439,99439,100000)]
    assert len(knots) == len(values) == 38
    assert all(x <= y <= 1 for x,y in zip(knots,values))
    assert values == sorted(values)

    def A(p):
        j = min(bisect_right(knots,p)-1,len(knots)-2)
        return values[j]+(p-knots[j])*(values[j+1]-values[j])/(knots[j+1]-knots[j])

    scale, size = 10**9, 6000
    beta, k = F(201,1000), F(5589,20000)
    D0 = 4*beta*(k-beta)
    b = [0]*size
    for i in reversed(range(size)):
        lo,hi = F(size+i,2*size),F(size+i+1,2*size)
        def gamma_from(j):
            return b[j]*(2*size)**2//(j+1-i)**2
        def local(gamma_scaled):
            gamma = F(gamma_scaled,scale)
            z = max(1,gamma*A(lo)*(1-lo)/(D0+gamma*(1-lo)**2))
            return 4*beta*k-hi**2+D0*z**2+gamma*max(0,A(lo)-(1-lo)*z)**2
        future = min((gamma_from(j) for j in range(i+1,size)), default=10**35)
        b[i] = int(scale*local(future))
        for _ in range(8):
            current = local(min(future,gamma_from(i)))
            if F(b[i],scale) <= current:
                break
            b[i] = int(scale*current)-1
        pts = [lo,hi] + [p for p in knots if lo < p < hi]
        reserve = max(A(p)-p for p in pts)*(A(hi)+hi)
        assert F(b[i],scale) >= reserve >= 0
        assert F(b[i],scale) <= local(min(gamma_from(j) for j in range(i,size)))
    assert 1 + 2*k == F(15589,10000)
    checksum = min(b), max(b), sum(b)
    assert checksum == (1348305,9082596032142056,14935763577370216)
    print(f"Appendix B: 38 knots, 6,000 bins, factor <= 15589/10000 with checksum {checksum}")


def verify_weighted_rounding():
    """Appendix C: both endpoint margins in each threshold interval."""

    table = """
    6/25 3633/10000000 183991/5000 9/100
    13/50 513/1250000 65849/2500 9/100
    27/100 2109/5000000 62349/2500 9/100
    7/25 4339/10000000 53907/2500 9/100
    29/100 223/500000 187249/10000 9/100
    3/10 4573/10000000 165151/10000 9/100
    31/100 4683/10000000 74003/5000 9/100
    8/25 599/1250000 130861/10000 9/100
    33/100 4901/10000000 22743/2000 9/100
    17/50 5863/10000000 12667/1250 9/100
    7/20 5271/10000000 4567/500 1159/10000
    9/25 1749/2500000 101957/10000 1/8
    37/100 7103/10000000 45677/5000 1/8
    19/50 1879/2500000 85211/10000 667/5000
    39/100 493/625000 1587/200 347/2500
    2/5 4109/5000000 74333/10000 143/1000
    41/100 1687/2000000 69317/10000 721/5000
    21/50 9173/10000000 643/100 1509/10000
    43/100 2291/2500000 6 159/1000
    11/25 5019/5000000 6 1761/10000
    9/20 11031/10000000 6 483/2500
    23/50 11803/10000000 6 2103/10000
    47/100 12591/10000000 447/80 91/400
    12/25 1317/1000000 54863/10000 2423/10000
    49/100 3391/2500000 53071/10000 507/2000
    1/2 6971/5000000 25431/5000 2647/10000
    51/100 15341/10000000 2939/625 2759/10000
    13/25 2867/2000000 21593/5000 2871/10000
    53/100 3607/2500000 5039/1250 117/400
    27/50 2931/2000000 3803/1000 2943/10000
    11/20 14803/10000000 8937/2500 2961/10000
    14/25 14869/10000000 33467/10000 2979/10000
    57/100 3713/2500000 6237/2000 2997/10000
    29/50 3803/2500000 6069/2000 1603/5000
    59/100 7833/5000000 29813/10000 3447/10000
    3/5 8173/5000000 29823/10000 3687/10000
    61/100 16789/10000000 5843/2000 491/1250
    31/50 16933/10000000 1742/625 1021/2500
    63/100 17123/10000000 26781/10000 4227/10000
    16/25 17091/10000000 12623/5000 2151/5000
    13/20 8527/5000000 23839/10000 547/1250
    33/50 2123/1250000 4499/2000 89/200
    67/100 2139/1250000 21711/10000 289/625
    17/25 3511/2000000 21657/10000 999/2000
    69/100 1773/1000000 10509/5000 211/400
    7/10 4483/2500000 256/125 1117/2000
    71/100 18213/10000000 1259/625 1193/2000
    18/25 9131/5000000 19391/10000 6199/10000
    73/100 4527/2500000 9163/5000 6291/10000
    37/50 17899/10000000 17261/10000 1589/2500
    3/4 17717/10000000 16329/10000 3221/5000
    19/25 17467/10000000 7691/5000 6491/10000
    77/100 17549/10000000 15007/10000 171/250
    39/50 3533/2000000 14693/10000 363/500
    79/100 4433/2500000 896/625 96/125
    4/5 71/40000 6987/5000 81/100
    81/100 3543/2000000 13561/10000 17/20
    41/50 3471/2000000 6359/5000 17/20
    83/100 16997/10000000 5969/5000 17/20
    21/25 2071/1250000 5769/5000 17/20
    17/20 3231/2000000 2227/2000 17/20
    43/50 3947/2500000 662/625 17/20
    87/100 3069/2000000 523/500 17/20
    22/25 14917/10000000 1291/1250 17/20
    89/100 1813/1250000 2039/2000 17/20
    9/10 2821/2000000 10063/10000 17/20
    91/100 13661/10000000 1 17/20
    23/25 32969/10000000 1 17/20
    93/100 293/500000 1 17/20
    19/20 18149/10000000 1 17/20
    191/200 33979/50000000 1 17/20
    97/100 305811/50000000 1 17/20
    49/50 5059/10000000 1 17/20
    """
    rows = [tuple(map(F,line.split())) for line in table.strip().splitlines()]
    I, O = F(19912,100000), F(20038,100000)
    cuts = [k for k,_,_,_ in rows]
    assert len(rows) == 73 and cuts == sorted(set(cuts))
    assert 0 < cuts[0] < cuts[-1] < 1
    assert 0 < sum(g for _,g,_,_ in rows) < F(1,6)
    assert all(g > 0 and r > 0 and s > 0 for _,g,r,s in rows)
    for lo, hi in zip([F(0),*cuts], [*cuts,F(1)]):
        active = [(g,r,s) for k,g,r,s in rows if k >= hi]
        inactive = [(g,r,s) for k,g,r,s in rows if k < hi]
        q = sum(g for g,_,_ in active)
        t = sum(g*(r+s)/2 for g,r,s in active)
        u = sum(g*(1/r+1/s)/2 for g,r,s in active)
        v = sum(g*s/2 for g,r,s in inactive)
        z = sum(g/(2*r) for g,r,s in inactive)
        assert O-z-u >= 0
        for x in (lo,hi):
            E = I*(1+x*x)-t*x*x-v
            assert E >= 0
            assert 4*E*(O-z)-(F(1,2)-q)**2 > F(58,10**6)
            assert 4*E*(O-z-u)-x*x*(F(1,2)+q)**2 > F(58,10**6)
    assert 1+2*(I+O) == F(1799,1000)
    print(f"Appendix C: 73 rows, factor <= 1799/1000, margin > 5.8e-5")


CHECKS = {
    "theorem-1": (verify_kms, verify_weighted_witness),
    "theorem-2": (verify_linear,),
    "theorem-3": (verify_three_four_users,),
    "theorem-4": (verify_water_filling,),
    "theorem-5": (verify_markov_lower,),
    "appendix-a": (verify_hidden_expiration,),
    "appendix-b": (verify_unweighted_potential,),
    "appendix-c": (verify_weighted_rounding,),
    "remark-3": (verify_initialization,),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="append", choices=tuple(CHECKS),
                        help="run a named check, repeatable (default: all)")
    options = parser.parse_args()
    if not __debug__:
        parser.error("run without Python optimization so assertions are enabled")
    for name in options.check or CHECKS:
        for check in CHECKS[name]:
            check()
    print("All selected exact certificate checks passed.")


if __name__ == "__main__":
    main()
