"""State-space control pieces ReCalc uses for feedback gains and the elevator simulation.

Ported from WPILib at `wpilib.WPILIB_COMMIT` (BSD, `LICENSE-WPILIB.md`) and, for the matrix
exponential, from Eigen as bundled with it (MPL 2.0, notice in `LICENSE-EIGEN-MPL2.txt`;
Copyright (C) 2009, 2010, 2013 Jitse Niesen, (C) 2011, 2013 Chen-Pang He). Plain Python on
small dense matrices (lists of rows); ReCalc only needs 1x1 and 2x2 systems with one input
and one output.

Files (wpimath/src/main/native/...): include/wpi/math/system/Discretization.hpp,
linalg/DARE.hpp, controller/LinearQuadraticRegulator.hpp, estimator/KalmanFilter.hpp,
util/StateSpaceUtil.hpp, controller/LinearPlantInversionFeedforward.hpp,
trajectory/TrapezoidProfile.hpp, thirdparty/eigen/.../MatrixFunctions/MatrixExponential.h.
WPILib's precondition checks (stabilizable, detectable) are not ported: the plants here are a
motor driving an inertia, which always pass them, and the API refuses non-positive inputs.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from cortex.calc.source import CalcError

Matrix = list[list[float]]


# --- small dense matrices -----------------------------------------------------------------------


def eye(n: int) -> Matrix:
    return [[1.0 if i == j else 0.0 for j in range(n)] for i in range(n)]


def mat(rows) -> Matrix:
    return [[float(v) for v in r] for r in rows]


def mul(a: Matrix, b: Matrix) -> Matrix:
    return [
        [sum(a[i][k] * b[k][j] for k in range(len(b))) for j in range(len(b[0]))]
        for i in range(len(a))
    ]


def add(a: Matrix, b: Matrix) -> Matrix:
    return [[x + y for x, y in zip(ra, rb, strict=True)] for ra, rb in zip(a, b, strict=True)]


def sub(a: Matrix, b: Matrix) -> Matrix:
    return [[x - y for x, y in zip(ra, rb, strict=True)] for ra, rb in zip(a, b, strict=True)]


def scale(s: float, a: Matrix) -> Matrix:
    return [[s * x for x in r] for r in a]


def T(a: Matrix) -> Matrix:
    return [list(c) for c in zip(*a, strict=True)]


def norm(a: Matrix) -> float:
    """Frobenius norm (Eigen's .norm() of a matrix)."""
    return math.sqrt(sum(x * x for r in a for x in r))


def solve(a: Matrix, b: Matrix) -> Matrix:
    """a x = b by LU with partial pivoting (Eigen's partialPivLu / lu)."""
    n = len(a)
    m = [list(a[i]) + list(b[i]) for i in range(n)]
    for col in range(n):
        p = max(range(col, n), key=lambda r: abs(m[r][col]))
        if m[p][col] == 0.0:
            raise CalcError("singular matrix in a control computation (check the inputs)")
        m[col], m[p] = m[p], m[col]
        for r in range(col + 1, n):
            f = m[r][col] / m[col][col]
            m[r] = [x - f * y for x, y in zip(m[r], m[col], strict=True)]
    x = [[0.0] * len(b[0]) for _ in range(n)]
    for i in reversed(range(n)):
        for j in range(len(b[0])):
            s = m[i][n + j] - sum(m[i][k] * x[k][j] for k in range(i + 1, n))
            x[i][j] = s / m[i][i]
    return x


def mat_pow(a: Matrix, n: int) -> Matrix:
    """a^n for a whole n >= 0 by repeated squaring (Eigen MatrixPower's integer path)."""
    result, base = eye(len(a)), a
    while n:
        if n & 1:
            result = mul(result, base)
        n >>= 1
        if n:
            base = mul(base, base)
    return result


# --- Eigen MatrixExponential.h (double precision) -----------------------------------------------

_PADE = {
    3: (120, 60, 12, 1),
    5: (30240, 15120, 3360, 420, 30, 1),
    7: (17297280, 8648640, 1995840, 277200, 25200, 1512, 56, 1),
    9: (17643225600, 8821612800, 2075673600, 302702400, 30270240, 2162160, 110880, 3960, 90, 1),
    13: (
        64764752532480000,
        32382376266240000,
        7771770303897600,
        1187353796428800,
        129060195264000,
        10559470521600,
        670442572800,
        33522128640,
        1323241920,
        40840800,
        960960,
        16380,
        182,
        1,
    ),
}


def _lin(*terms) -> Matrix:
    """sum of coefficient * matrix."""
    out = scale(float(terms[0][0]), terms[0][1])
    for c, m in terms[1:]:
        out = add(out, scale(float(c), m))
    return out


def _pade(a: Matrix, degree: int) -> tuple[Matrix, Matrix]:
    """matrix_exp_pade3/5/7/9/13 (MatrixExponential.h L75-178): (U, V)."""
    b = _PADE[degree]
    n = len(a)
    i = eye(n)
    a2 = mul(a, a)
    if degree == 13:
        a4 = mul(a2, a2)
        a6 = mul(a4, a2)
        v = _lin((b[13], a6), (b[11], a4), (b[9], a2))
        tmp = add(mul(a6, v), _lin((b[7], a6), (b[5], a4), (b[3], a2), (b[1], i)))
        u = mul(a, tmp)
        tmp = _lin((b[12], a6), (b[10], a4), (b[8], a2))
        v = add(mul(a6, tmp), _lin((b[6], a6), (b[4], a4), (b[2], a2), (b[0], i)))
        return u, v
    powers = [i, a2]
    while len(powers) < (degree + 1) // 2:
        powers.append(mul(powers[-1], a2))
    odd = _lin(*[(b[2 * k + 1], powers[k]) for k in reversed(range(len(powers)))])
    even = _lin(*[(b[2 * k], powers[k]) for k in reversed(range(len(powers)))])
    return mul(a, odd), even


def expm(a: Matrix) -> Matrix:
    """Matrix exponential, Eigen's scaling and squaring Pade method (L256-281, L379-389)."""
    l1 = max(sum(abs(a[r][c]) for r in range(len(a))) for c in range(len(a[0])))
    squarings = 0
    if l1 < 1.495585217958292e-002:
        u, v = _pade(a, 3)
    elif l1 < 2.539398330063230e-001:
        u, v = _pade(a, 5)
    elif l1 < 9.504178996162932e-001:
        u, v = _pade(a, 7)
    elif l1 < 2.097847961257068e000:
        u, v = _pade(a, 9)
    else:
        squarings = max(0, math.frexp(l1 / 5.371920351148152)[1])
        u, v = _pade([[math.ldexp(x, -squarings) for x in r] for r in a], 13)
    result = solve(add(scale(-1.0, u), v), add(u, v))
    for _ in range(squarings):
        result = mul(result, result)
    return result


# --- Discretization.hpp -------------------------------------------------------------------------


def discretize_ab(a: Matrix, b: Matrix, dt: float) -> tuple[Matrix, Matrix]:
    """DiscretizeAB (L40-58): exp([[A, B], [0, 0]] dt)."""
    n, m = len(a), len(b[0])
    big = [list(a[i]) + list(b[i]) for i in range(n)] + [[0.0] * (n + m) for _ in range(m)]
    phi = expm(scale(dt, big))
    return [r[:n] for r in phi[:n]], [r[n:] for r in phi[:n]]


def discretize_aq(a: Matrix, q: Matrix, dt: float) -> tuple[Matrix, Matrix]:
    """DiscretizeAQ (L70-102): Van Loan's method."""
    n = len(a)
    q = scale(0.5, add(q, T(q)))
    big = [[-x for x in a[i]] + list(q[i]) for i in range(n)] + [
        [0.0] * n + list(T(a)[i]) for i in range(n)
    ]
    phi = expm(scale(dt, big))
    phi12 = [r[n:] for r in phi[:n]]
    phi22 = [r[n:] for r in phi[n:]]
    disc_a = T(phi22)
    qd = mul(disc_a, phi12)
    return disc_a, scale(0.5, add(qd, T(qd)))


# --- DARE.hpp, LinearQuadraticRegulator.hpp, StateSpaceUtil.hpp --------------------------------


def cost_matrix(tolerances) -> Matrix:
    """CostMatrix (StateSpaceUtil.hpp L74-92): diag(1 / tol^2), 0 for an infinite tolerance."""
    n = len(tolerances)
    return [
        [(0.0 if math.isinf(t) else 1.0 / (t * t)) if i == j else 0.0 for j in range(n)]
        for i, t in enumerate(tolerances)
    ]


def covariance_matrix(std_devs) -> Matrix:
    """CovarianceMatrix (StateSpaceUtil.hpp L122-140): diag(sd^2)."""
    return [
        [s * s if i == j else 0.0 for j in range(len(std_devs))] for i, s in enumerate(std_devs)
    ]


def dare(a: Matrix, b: Matrix, q: Matrix, r: Matrix) -> Matrix:
    """detail::DARE (DARE.hpp L84-136): the structure-preserving doubling algorithm."""
    a_k = a
    g_k = mul(b, solve(r, T(b)))  # B R^-1 B^T (R_llt.solve)
    h_k1 = q
    while True:
        h_k = h_k1
        w = add(eye(len(h_k)), mul(g_k, h_k))
        v1 = solve(w, a_k)
        v2 = solve(w, g_k)
        g_k = add(g_k, mul(mul(a_k, v2), T(a_k)))
        h_k1 = add(h_k, mul(mul(T(v1), h_k), a_k))
        a_k = mul(a_k, v1)
        if not norm(sub(h_k1, h_k)) > 1e-10 * norm(h_k1):
            return h_k1


def lqr(a: Matrix, b: Matrix, q_tol, r_tol, dt: float) -> Matrix:
    """LinearQuadraticRegulator(A, B, Qelems, Relems, dt) (L83-142): the gain K."""
    disc_a, disc_b = discretize_ab(a, b, dt)
    q, r = cost_matrix(q_tol), cost_matrix(r_tol)
    s = dare(disc_a, disc_b, q, r)
    bt = T(disc_b)
    # K = (B^T S B + R).llt().solve(B^T S A)  (L111-113)
    return solve(add(mul(mul(bt, s), disc_b), r), mul(mul(bt, s), disc_a))


def latency_compensate(k: Matrix, a: Matrix, b: Matrix, dt: float, input_delay: float) -> Matrix:
    """LatencyCompensate (L319-328): K (A_d - B_d K)^(delay / dt).

    Eigen's MatrixPower handles any real power; only whole powers are ported, so the delay must
    be a whole number of control periods (ReCalc's defaults: 1 ms on 1 ms).
    """
    p = input_delay / dt
    n = round(p)
    if abs(p - n) > 1e-9 or n < 0:
        raise CalcError(
            f"sensor delay {input_delay * 1000:g} ms must be a whole number of control "
            f"periods ({dt * 1000:g} ms): fractional matrix powers are not ported"
        )
    disc_a, disc_b = discretize_ab(a, b, dt)
    return mul(k, mat_pow(sub(disc_a, mul(disc_b, k)), n))


def feedback_gains(a: Matrix, b: Matrix, q_tol, r_volts: float, dt: float, delay: float) -> Matrix:
    """ReCalc Compute*FeedbackGainsCore (feedback_gains.h L83-183): LQR, then latency."""
    k = lqr(a, b, q_tol, [r_volts], dt)
    return latency_compensate(k, a, b, dt, delay)


# --- LinearPlantInversionFeedforward.hpp, KalmanFilter.hpp --------------------------------------


class PlantInversionFeedforward:
    """LinearPlantInversionFeedforward (L55-145): u = B_d^+ (r_next - A_d r)."""

    def __init__(self, a: Matrix, b: Matrix, dt: float):
        self.a, self.b = discretize_ab(a, b, dt)

    def calculate(self, r: Matrix, next_r: Matrix) -> float:
        # householderQr().solve: least squares for a one-input B (B^T v / B^T B)
        v = sub(next_r, mul(self.a, r))
        bt = T(self.b)
        return mul(bt, v)[0][0] / mul(bt, self.b)[0][0]


class KalmanFilter:
    """KalmanFilter<States, 1, 1> (L72-246) for a plant with C = [1, 0, ...], D = 0."""

    def __init__(self, a, b, c, state_sd, meas_sd, dt):
        self.a, self.b, self.c = a, b, c
        self.cont_q = covariance_matrix(state_sd)
        self.cont_r = covariance_matrix(meas_sd)
        self.dt = dt
        disc_a, disc_q = discretize_aq(a, self.cont_q, dt)
        disc_r = scale(1 / dt, self.cont_r)  # DiscretizeR
        self.p = dare(T(disc_a), T(c), disc_q, disc_r)
        self.x = [[0.0] for _ in a]

    def predict(self, u: float, dt: float) -> None:
        disc_a, disc_q = discretize_aq(self.a, self.cont_q, dt)
        da, db = discretize_ab(self.a, self.b, dt)  # LinearSystem::CalculateX
        self.x = add(mul(da, self.x), scale(u, db))
        self.p = add(mul(mul(disc_a, self.p), T(disc_a)), disc_q)
        self.dt = dt

    def correct(self, u: float, y: float) -> None:
        c = self.c
        disc_r = scale(1 / self.dt, self.cont_r)
        s = add(mul(mul(c, self.p), T(c)), disc_r)
        k = T(solve(s, mul(c, self.p)))  # S.ldlt().solve(C P)^T; S is 1x1 here
        resid = y - mul(c, self.x)[0][0]
        self.x = add(self.x, scale(resid, k))
        i_kc = sub(eye(len(self.x)), mul(k, c))
        self.p = add(mul(mul(i_kc, self.p), T(i_kc)), mul(mul(k, disc_r), T(k)))


# --- TrapezoidProfile.hpp -----------------------------------------------------------------------


@dataclass
class ProfileState:
    position: float
    velocity: float


class TrapezoidProfile:
    """TrapezoidProfile (L158-399)."""

    def __init__(self, max_velocity: float, max_acceleration: float):
        self.max_v, self.max_a = max_velocity, max_acceleration
        self.t1 = self.t2 = self.t3 = 0.0

    def _adjust(self, current: ProfileState, goal: ProfileState) -> float:
        if abs(goal.velocity) > self.max_v:
            goal.velocity = math.copysign(self.max_v, goal.velocity)
        recovery = 0.0
        violation = abs(current.velocity) - self.max_v
        if violation > 0.0:
            recovery = violation / self.max_a
            current.position += (
                current.velocity * recovery
                + math.copysign(self.max_a, -current.velocity) * recovery * recovery / 2.0
            )
            current.velocity = math.copysign(self.max_v, current.velocity)
        return recovery

    def _sign(self, current: ProfileState, goal: ProfileState) -> float:
        dx = goal.position - current.position
        d = (
            abs(goal.velocity - current.velocity)
            * (goal.velocity + current.velocity)
            / (2.0 * self.max_a)
        )
        if abs(dx - d) < 1e-12:
            return math.copysign(1.0, goal.velocity)
        return 1.0 if dx > d else -1.0

    def _generate(self, sign: float, current: ProfileState, goal: ProfileState):
        acc = sign * self.max_a
        v_lim = sign * self.max_v
        dx = goal.position - current.position
        peak = sign * math.sqrt(max(acc * dx + (goal.velocity**2 + current.velocity**2) / 2, 0.0))
        if sign * peak > self.max_v:
            t1 = (v_lim - current.velocity) / acc
            t3 = (v_lim - goal.velocity) / acc
            x1 = (v_lim * v_lim - current.velocity**2) / (2 * acc)
            x3 = (v_lim * v_lim - goal.velocity**2) / (2 * acc)
            return t1, (dx - x1 - x3) / v_lim, t3
        return (peak - current.velocity) / acc, 0.0, (peak - goal.velocity) / acc

    def calculate(self, t: float, current: ProfileState, goal: ProfileState) -> ProfileState:
        current, goal = (
            ProfileState(current.position, current.velocity),
            ProfileState(goal.position, goal.velocity),
        )
        sample = ProfileState(current.position, current.velocity)
        recovery = self._adjust(current, goal)
        sign = self._sign(current, goal)
        self.t1, self.t2, self.t3 = self._generate(sign, current, goal)
        self.t1 += recovery
        acc = sign * self.max_a

        def advance(time, a, s):
            s.position += s.velocity * time + a / 2.0 * time * time
            s.velocity += a * time

        advance(
            min(t, self.t1),
            -acc if recovery > 0.0 and sample.velocity * sign > 0.0 else acc,
            sample,
        )
        if t > self.t1:
            t -= self.t1
            advance(min(t, self.t2), 0.0, sample)
            if t > self.t2:
                t -= self.t2
                advance(min(t, self.t3), -acc, sample)
                if t > self.t3:
                    sample = ProfileState(goal.position, goal.velocity)
        return sample

    def duration(self) -> float:
        return self.t1 + self.t2 + self.t3
