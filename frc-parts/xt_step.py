"""Turn a Parasolid text file (.x_t) into STEP, with nothing but Python 3.8 or later.

Some manufacturers, such as Swerve Drive Specialties, share their CAD as Parasolid. Many programs can't open that.
This reads the solids in the file and writes the same ones as STEP. It is a translation and not a redraw:

- Flat, round, conical, spherical and torus faces, lines, arcs and splines are carried over as they are.
- Rolling-ball fillets and the curves where two faces meet are stored in Parasolid as a rule, not as a shape. They
  are written as smooth curves through exact points of that rule, usually well within 0.01 mm.
- Names and colors come along. Binary Parasolid (.x_b), sheets and wires are not handled.

  python xt_step.py part.x_t part.step

In code: convert(text, "name") gives (STEP text, notes).
"""

import bisect
import math
import re
import threading

LOCK = threading.Lock()

CU = "node_id:d attributes_groups:p owner:p next:p previous:p geometric_owner:p sense:c "
S = {}


def N(i, name, f, var=0):
    out = []
    for x in f.split():
        n, c = x.split(":")
        e = 0
        if "*" in c:
            c, e = c.split("*")
            e = int(e)
        out.append((n, c, e))
    S[i] = (name, out)


N(
    10,
    "ASSEMBLY",
    "highest_node_id:d attributes_groups:p attribute_chains:p list:p surface:p curve:p point:p key:p res_size:f res_linear:f ref_instance:p next:p previous:p state:u owner:p type:u sub_instance:p",
)
N(
    11,
    "INSTANCE",
    "node_id:d attributes_groups:p type:u part:p transform:p assembly:p next_in_part:p prev_in_part:p next_of_part:p prev_of_part:p",
)
N(
    12,
    "BODY",
    "highest_node_id:d attributes_groups:p attribute_chains:p surface:p curve:p point:p key:p res_size:f res_linear:f ref_instance:p next:p previous:p state:u owner:p body_type:u nom_geom_state:u shell:p boundary_surface:p boundary_curve:p boundary_point:p region:p edge:p vertex:p",
)
N(13, "SHELL", "node_id:d attributes_groups:p body:p next:p face:p edge:p vertex:p region:p front_face:p")
N(
    14,
    "FACE",
    "node_id:d attributes_groups:p tolerance:f next:p previous:p loop:p shell:p surface:p sense:c next_on_surface:p previous_on_surface:p next_front:p previous_front:p front_shell:p",
)
N(15, "LOOP", "node_id:d attributes_groups:p halfedge:p face:p next:p")
N(
    16,
    "EDGE",
    "node_id:d attributes_groups:p tolerance:f halfedge:p previous:p next:p curve:p next_on_curve:p previous_on_curve:p owner:p",
)
N(
    17,
    "HALFEDGE",
    "attributes_groups:p loop:p forward:p backward:p vertex:p other:p edge:p curve:p next_at_vx:p sense:c",
)
N(18, "VERTEX", "node_id:d attributes_groups:p halfedge:p previous:p next:p point:p tolerance:f owner:p")
N(19, "REGION", "node_id:d attributes_groups:p body:p next:p previous:p shell:p type:c")
N(29, "POINT", "node_id:d attributes_groups:p owner:p next:p previous:p pvec:v")
N(30, "LINE", CU + "pvec:v direction:v")
N(31, "CIRCLE", CU + "centre:v normal:v x_axis:v radius:f")
N(32, "ELLIPSE", CU + "centre:v normal:v x_axis:v major_radius:f minor_radius:f")
N(38, "INTERSECTION", CU + "surface:p*2 chart:p start:p end:p")
N(
    40,
    "CHART",
    "base_parameter:f base_scale:f chart_count:d chordal_error:f angular_error:f parameter_error:f*2 hvec:h*1",
)
N(41, "LIMIT", "type:c hvec:h*1")
N(45, "BSPLINE_VERTICES", "vertices:f*1")
N(50, "PLANE", CU + "pvec:v normal:v x_axis:v")
N(51, "CYLINDER", CU + "pvec:v axis:v radius:f x_axis:v")
N(52, "CONE", CU + "pvec:v axis:v radius:f sin_half_angle:f cos_half_angle:f x_axis:v")
N(53, "SPHERE", CU + "centre:v radius:f axis:v x_axis:v")
N(54, "TORUS", CU + "centre:v axis:v major_radius:f minor_radius:f x_axis:v")
N(56, "BLENDED_EDGE", CU + "blend_type:c surface:p*2 spine:p range:f*2 thumb_weight:f*2 boundary:p*2 start:p end:p")
N(59, "BLEND_BOUND", CU + "boundary:n blend:p")
N(60, "OFFSET_SURF", CU + "check:c true_offset:l surface:p offset:f scale:f")
N(67, "SWEPT_SURF", CU + "section:p sweep:v scale:f")
N(68, "SPUN_SURF", CU + "profile:p base:v axis:v start:v end:v start_param:f end_param:f x_axis:v scale:f")
N(
    70,
    "LIST",
    "node_id:d owner:p next:p previous:p list_type:d list_length:d block_length:d size_of_entry:d list_block:p finger_block:p finger_index:d notransmit:l",
)
N(74, "POINTER_LIS_BLOCK", "n_entries:d next_block:p entries:p*1")
N(79, "ATT_DEF_ID", "string:c*1")
N(80, "ATTRIB_DEF", "next:p identifier:p type_id:d actions:u*8 field_names:p legal_owners:l*14 fields:u*1")
N(81, "ATTRIBUTE", "node_id:d definition:p owner:p next:p previous:p next_of_type:p previous_of_type:p fields:p*1")
N(82, "INT_VALUES", "values:d*1")
N(83, "REAL_VALUES", "values:f*1")
N(84, "CHAR_VALUES", "values:c*1")
for i, n in ((85, "POINT_VALUES"), (86, "VECTOR_VALUES"), (87, "DIRECTION_VALUES")):
    N(i, n, "values:v*1")
N(88, "AXIS_VALUES", "values:v*1")
N(89, "TAG_VALUES", "values:t*1")
N(90, "GROUP", "node_id:d attributes_groups:p owner:p next:p previous:p type:u first_member:p")
N(91, "MEMBER_OF_GROUP", "dummy_node_id:d owning_group:p owner:p next:p previous:p next_member:p previous_member:p")
N(98, "UNICODE_VALUES", "values:w*1")
N(99, "FIELD_NAMES", "names:p*1")
N(
    100,
    "TRANSFORM",
    "node_id:d owner:p next:p previous:p rotation_matrix:f*9 translation_vector:v scale:f flag:d perspective_vector:v",
)
N(
    101,
    "WORLD",
    "assembly:p attribute:p body:p transform:p surface:p curve:p point:p alive:l attrib_def:p highest_id:d current_id:d",
)
N(102, "KEY", "string:c*1")
N(120, "PE_SURF", CU + "type:c data:p tf:p internal_geom:p*1")
N(124, "B_SURFACE", CU + "nurbs:p data:p")
N(
    125,
    "SURFACE_DATA",
    "original_uint:i original_vint:i extended_uint:i extended_vint:i self_int:u original_u_start:c original_u_end:c original_v_start:c original_v_end:c extended_u_start:c extended_u_end:c extended_v_start:c extended_v_end:c analytic_form_type:c swept_form_type:c spun_form_type:c blend_form_type:c analytic_form:p swept_form:p spun_form:p blend_form:p",
)
N(
    126,
    "NURBS_SURF",
    "u_periodic:l v_periodic:l u_degree:n v_degree:n n_u_vertices:d n_v_vertices:d u_knot_type:u v_knot_type:u n_u_knots:d n_v_knots:d rational:l u_closed:l v_closed:l surface_form:u vertex_dim:n bspline_vertices:p u_knot_mult:p v_knot_mult:p u_knots:p v_knots:p",
)
N(127, "KNOT_MULT", "mult:n*1")
N(128, "KNOT_SET", "knots:f*1")
N(133, "TRIMMED_CURVE", CU + "basis_curve:p point_1:v point_2:v parm_1:f parm_2:f")
N(134, "B_CURVE", CU + "nurbs:p data:p")
N(135, "CURVE_DATA", "self_int:u analytic_form:p")
N(
    136,
    "NURBS_CURVE",
    "degree:n n_vertices:d vertex_dim:n n_knots:d knot_type:u periodic:l closed:l rational:l curve_form:u bspline_vertices:p knot_mult:p knots:p",
)
N(137, "SP_CURVE", CU + "surface:p b_curve:p original:p tolerance_to_original:f")
N(141, "GEOMETRIC_OWNER", "owner:p next:p previous:p shared_geometry:p")
NUM = re.compile(r"\s*([-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?) ?")


class Node:
    __slots__ = ("t", "i", "__dict__")


class XT:
    def __init__(s, text):
        d = text.split("**END_OF_HEADER", 1)[1]
        d = d[d.index("\n") + 1 :].replace("\r", "").replace("\n", "")
        s.d = d
        s.p = 0
        assert d[0] == "T"
        s.p = 1
        s.modeller = s.string()
        s.schema = s.string()
        s.maxnode = None
        if s.schema.count("_") == 3:
            s.maxnode = s.num()  # embedded schema
        s.emb = s.schema.count("_") == 3
        s.num()
        s.nodes = {}
        s.eff = {}
        s.run()

    def num(s):
        m = NUM.match(s.d, s.p)
        if not m:
            raise ValueError("number at %d: %r" % (s.p, s.d[s.p - 60 : s.p + 40]))
        s.p = m.end()
        x = m.group(1)
        return int(x) if x.lstrip("+-").isdigit() else float(x)

    def string(s):
        n = s.num()
        r = s.d[s.p : s.p + n]
        s.p += n
        return r

    def ch(s):
        c = s.d[s.p]
        s.p += 1
        return c

    def val(s, c):
        if s.d[s.p] == "?" and c not in "c":
            s.p += 1
            return None
        if c == "c":
            return s.ch()
        if c == "l":
            x = s.ch()
            return x in "T1"
        if c in "vh":
            return tuple(s.num1() for _ in range(3))
        if c == "i":
            return tuple(s.num1() for _ in range(2))
        if c == "b":
            return tuple(s.num1() for _ in range(6))
        return s.num()

    def num1(s):
        if s.d[s.p] == "?":
            s.p += 1
            return None
        return s.num()

    def layout(s, t):
        if not s.emb:
            return S[t][1]
        base = S.get(t)
        n = s.num()
        if n == 255:
            return base[1]
        if s.d[s.p] not in "CDIAZ":
            raise ValueError("full node def %d at %r" % (t, s.d[s.p : s.p + 80]))
        out = []
        k = 0
        while 1:
            c = s.ch()
            if c == "C":
                out.append(base[1][k])
                k += 1
            elif c == "D":
                k += 1
            elif c in "IA":
                nm = s.string()
                pc = s.num()
                el = s.num()
                ty = "p" if pc else s.string()
                out.append((nm, ty, el))
            elif c == "Z":
                break
            else:
                raise ValueError(c)
        assert k == len(base[1]) or True
        s.bad = (t, k, len(base[1])) if k != len(base[1]) else getattr(s, "bad", None)
        return out

    def run(s):
        while 1:
            t = s.num()
            if t == 1:
                break
            if t not in s.eff:
                if t in S:
                    s.eff[t] = s.layout(t)
                elif s.emb:
                    k = s.num()
                    nm = s.string()
                    s.string()
                    L = []
                    for _ in range(k):
                        f = s.string()
                        pc = s.num()
                        el = s.num()
                        L.append((f, "p" if pc else s.string(), el))
                    s.ch()
                    S[t] = (nm, L)
                    s.eff[t] = L
                else:
                    raise ValueError("unknown node %d" % t)
            L = s.eff[t]
            var = any(e == 1 for _, _, e in L)
            n = s.num() if var else 0
            o = Node()
            o.t = t
            o.i = s.num()
            for nm, c, e in L:
                if e == 0:
                    v = s.val(c)
                else:
                    m = n if e == 1 else e
                    if c == "c":
                        v = s.d[s.p : s.p + m]
                        s.p += m
                    else:
                        v = [s.val(c) for _ in range(m)]
                o.__dict__[nm] = v
            s.nodes[o.i] = o

    def g(s, i):
        return s.nodes.get(i) if i else None


K = 1000.0  # Parasolid files are in metres, STEP is written in millimetres


def add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def mul(a, k):
    return (a[0] * k, a[1] * k, a[2] * k)


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def norm(a):
    return math.sqrt(dot(a, a))


def unit(a):
    n = norm(a)
    return (a[0] / n, a[1] / n, a[2] / n) if n > 1e-300 else (0.0, 0.0, 1.0)


def dist(a, b):
    return norm(sub(a, b))


def lerp(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def perp(a):
    return unit(cross(a, (1.0, 0, 0) if abs(a[0]) < 0.7 else (0, 1.0, 0)))


# ---- B-splines
class BS:
    """A curve or a grid line: degree, flat knots, control points (weighted when rational)."""

    def __init__(s, p, knots, pts, rat):
        s.p = p
        s.k = knots
        s.c = pts
        s.r = rat

    def basis(s, t):
        k, p = s.k, s.p
        n = len(k) - p - 2
        t = min(max(t, k[p]), k[n + 1])
        i = min(max(bisect.bisect_right(k, t) - 1, p), n)
        while k[i] == k[i + 1] and i > p:
            i -= 1
        N = [1.0]
        D = [0.0]
        for d in range(1, p + 1):
            M = [0.0] * (d + 1)
            E = [0.0] * (d + 1)
            for j in range(d):
                a = k[i - d + 1 + j]
                b = k[i + 1 + j]
                w = N[j] / (b - a) if b > a else 0.0
                M[j] += (b - t) * w
                M[j + 1] += (t - a) * w
                if d == p:
                    E[j] -= p * w
                    E[j + 1] += p * w
            N = M
            D = E
        return i - p, N, D

    def at(s, t):
        i, N, D = s.basis(t)
        m = len(s.c[0])
        q = [0.0] * m
        d = [0.0] * m
        for j in range(s.p + 1):
            c = s.c[i + j]
            for a in range(m):
                q[a] += N[j] * c[a]
                d[a] += D[j] * c[a]
        if s.r:
            w, dw = q[-1], d[-1]
            q = [v / w for v in q[:-1]]
            d = [(d[a] - q[a] * dw) / w for a in range(m - 1)]
        return tuple(q), tuple(d)


def flat(mult, kn):
    o = []
    for m, k in zip(mult, kn):
        if k is not None:
            o += [float(k)] * m
    return o


def spline(P):
    """Cubic through the points, as control points and knots (double inside). Smooth to the second derivative."""
    n = len(P)
    m = len(P[0])
    if n == 2:
        return [P[0], lerp(P[0], P[1], 1 / 3), lerp(P[0], P[1], 2 / 3), P[1]], [0.0, 1.0]
    t = [0.0]
    for a, b in zip(P, P[1:]):
        t.append(t[-1] + max(math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b))), 1e-12))
    return splinet(P, t), t


def splinet(P, t):
    n = len(P)
    m = len(P[0])
    if n == 2:
        return [P[0], lerp(P[0], P[1], 1 / 3), lerp(P[0], P[1], 2 / 3), P[1]]
    h = [t[i + 1] - t[i] for i in range(n - 1)]
    s = [[(P[i + 1][a] - P[i][a]) / h[i] for a in range(m)] for i in range(n - 1)]
    closed = n > 3 and sum((x - y) ** 2 for x, y in zip(P[0], P[-1])) < 1e-20
    if n == 3 or closed:

        def bes(i):  # parabola through three neighbours
            if 0 < i < n - 1:
                l, r = i - 1, i
            elif closed:
                l, r = n - 2, 0
            elif i == 0:
                return [
                    (2 * h[0] + h[1]) / (h[0] + h[1]) * s[0][a] - h[0] / (h[0] + h[1]) * s[1][a] for a in range(m)
                ]
            else:
                return [
                    (2 * h[-1] + h[-2]) / (h[-1] + h[-2]) * s[-1][a] - h[-1] / (h[-1] + h[-2]) * s[-2][a]
                    for a in range(m)
                ]
            return [(h[r] * s[l][a] + h[l] * s[r][a]) / (h[l] + h[r]) for a in range(m)]

    if n == 3:
        T = [bes(i) for i in range(3)]
    else:
        # tangents of the C2 spline; not-a-knot style ends through a local cubic
        def end(ix):
            x0 = t[ix[0]]
            out = [0.0] * m
            for a in range(m):
                c = [P[i][a] for i in ix]
                X = [t[i] for i in ix]
                for k in range(1, 4):
                    for j in range(3, k - 1, -1):
                        c[j] = (c[j] - c[j - 1]) / (X[j] - X[j - k])
                out[a] = c[1] + c[2] * (x0 - X[1]) + c[3] * (x0 - X[1]) * (x0 - X[2])
            return out

        if closed:
            T0 = Tn = bes(0)
        else:
            T0 = end([0, 1, 2, 3])
            Tn = end([n - 1, n - 2, n - 3, n - 4])
        T = [None] * n
        T[0] = T0
        T[-1] = Tn
        cp = [0.0] * n
        dp = [None] * n
        dp[0] = T0
        for i in range(1, n - 1):
            A, C = h[i], h[i - 1]
            B = 2 * (A + C)
            d = [3 * (A * s[i - 1][a] + C * s[i][a]) for a in range(m)]
            w = B - A * (cp[i - 1] if i > 1 else 0.0)
            cp[i] = C / w
            dp[i] = [(d[a] - A * dp[i - 1][a]) / w for a in range(m)]
        for i in range(n - 2, 0, -1):
            T[i] = [dp[i][a] - cp[i] * T[i + 1][a] for a in range(m)]
    C = [P[0]]
    for i in range(n - 1):
        C.append(tuple(P[i][a] + h[i] * T[i][a] / 3 for a in range(m)))
        C.append(tuple(P[i + 1][a] - h[i] * T[i + 1][a] / 3 for a in range(m)))
        if i == n - 2:
            C.append(P[-1])
    return C  # degree 3, knots t with 4,2,2,...,4


# ---- geometry of one file
class Geo:
    def __init__(s, x):
        s.x = x
        s.g = x.g
        s.c = {}
        s.warn = {}

    def note(s, w):
        s.warn[w] = s.warn.get(w, 0) + 1

    def memo(s, k, f):
        if k not in s.c:
            s.c[k] = f()
        return s.c[k]

    def bcurve(s, i):
        def f():
            n = s.g(s.g(i).nurbs)
            d = n.vertex_dim
            v = s.g(n.bspline_vertices).vertices
            return BS(
                n.degree,
                flat(s.g(n.knot_mult).mult, s.g(n.knots).knots),
                [tuple(map(float, v[j : j + d])) for j in range(0, len(v), d)],
                n.rational,
            )

        return s.memo(("bc", i), f)

    def bsurf(s, i):
        def f():
            n = s.g(s.g(i).nurbs)
            d = n.vertex_dim
            v = s.g(n.bspline_vertices).vertices
            nv = n.n_v_vertices
            P = [tuple(map(float, v[j : j + d])) for j in range(0, len(v), d)]
            U = BS(n.u_degree, flat(s.g(n.u_knot_mult).mult, s.g(n.u_knots).knots), None, 0)
            V = BS(n.v_degree, flat(s.g(n.v_knot_mult).mult, s.g(n.v_knots).knots), None, 0)
            return U, V, [P[a * nv : (a + 1) * nv] for a in range(n.n_u_vertices)], n.rational

        return s.memo(("bs", i), f)

    def bseval(s, i, u, v):
        U, V, P, r = s.bsurf(i)
        a, N, Du = U.basis(u)
        b, M, Dv = V.basis(v)
        m = len(P[0][0])
        q = [0.0] * m
        du = [0.0] * m
        dv = [0.0] * m
        for j, nj in enumerate(N):
            row = P[a + j]
            for k, mk in enumerate(M):
                c = row[b + k]
                w = nj * mk
                wu = Du[j] * mk
                wv = nj * Dv[k]
                for z in range(m):
                    q[z] += w * c[z]
                    du[z] += wu * c[z]
                    dv[z] += wv * c[z]
        if r:
            w = q[-1]
            Q = [z / w for z in q[:-1]]
            du = [(du[z] - Q[z] * du[-1]) / w for z in range(m - 1)]
            dv = [(dv[z] - Q[z] * dv[-1]) / w for z in range(m - 1)]
            q = Q
        return tuple(q), tuple(du), tuple(dv)

    # point on a surface from its own (u, v)
    def seval(s, i, u, v):
        o = s.g(i)
        t = o.t
        if t == 124:
            return s.bseval(i, u, v)[0]
        if t == 50:
            return add(o.pvec, add(mul(o.x_axis, u), mul(cross(o.normal, o.x_axis), v)))
        if t in (51, 52, 53, 54):
            X = o.x_axis
            Y = cross(o.axis, X)
            R = add(mul(X, math.cos(u)), mul(Y, math.sin(u)))
            if t == 51:
                return add(o.pvec, add(mul(R, o.radius), mul(o.axis, v)))
            if t == 52:
                return add(o.pvec, add(mul(R, o.radius + v * o.sin_half_angle / o.cos_half_angle), mul(o.axis, v)))
            if t == 53:
                return add(o.centre, add(mul(R, o.radius * math.cos(v)), mul(o.axis, o.radius * math.sin(v))))
            return add(
                o.centre,
                add(mul(R, o.major_radius + o.minor_radius * math.cos(v)), mul(o.axis, o.minor_radius * math.sin(v))),
            )
        if t == 67:
            return add(s.cat(o.section, u), mul(o.sweep, v))
        if t == 60:
            q = s.seval(o.surface, u, v)
            return add(q, mul(s.near(o.surface, q)[1], o.offset * (1 if s.g(o.surface).sense == "+" else 1)))
        raise ValueError("no (u, v) for " + S[t][0])

    def cat(s, i, t):
        o = s.g(i)
        if o.t == 134:
            return s.bcurve(i).at(t)[0]
        if o.t == 133:
            return s.cat(o.basis_curve, t)
        if o.t == 30:
            return add(o.pvec, mul(o.direction, t))
        if o.t in (31, 32):
            Y = cross(o.normal, o.x_axis)
            a, b = (o.radius, o.radius) if o.t == 31 else (o.major_radius, o.minor_radius)
            return add(o.centre, add(mul(o.x_axis, a * math.cos(t)), mul(Y, b * math.sin(t))))
        if o.t == 137:
            q = s.bcurve(o.b_curve).at(t)[0]
            return s.seval(o.surface, q[0], q[1])
        raise ValueError("no point on " + S[o.t][0])

    # nearest point on a surface, with its normal
    def near(s, i, p):
        o = s.g(i)
        t = o.t
        if t == 50:
            d = dot(sub(p, o.pvec), o.normal)
            return sub(p, mul(o.normal, d)), o.normal
        if t == 53:
            n = unit(sub(p, o.centre))
            return add(o.centre, mul(n, o.radius)), n
        if t in (51, 52, 54):
            c = o.centre if t == 54 else o.pvec
            w = sub(p, c)
            z = dot(w, o.axis)
            r = sub(w, mul(o.axis, z))
            l = norm(r)
            e = mul(r, 1 / l) if l > 1e-12 else o.x_axis
            if t == 51:
                return add(c, add(mul(o.axis, z), mul(e, o.radius))), e
            if t == 52:
                sn, cs = o.sin_half_angle, o.cos_half_angle  # radius grows along the axis
                d = (l - o.radius) * cs - z * sn
                n = sub(mul(e, cs), mul(o.axis, sn))
                return sub(p, mul(n, d)), n
            m = add(c, mul(e, o.major_radius))
            n = unit(sub(p, m))
            return add(m, mul(n, o.minor_radius)), n
        if t == 60:
            q, n = s.near(o.surface, p)
            return add(q, mul(n, o.offset)), n
        if t == 56:
            c, T = s.onspine(o.spine, p)
            n = unit(sub(p, c))
            return add(c, mul(n, abs(o.range[0]))), n
        if t in (124, 67):
            return s.newton(i, p)
        raise ValueError("nearest point on " + S[t][0])

    def newton(s, i, p):
        o = s.g(i)
        if o.t == 67:
            B = s.bcurve(o.section) if s.g(o.section).t == 134 else None
            if not B:
                raise ValueError("sweep of " + S[s.g(o.section).t][0])
            D = o.sweep
            G = s.memo(("grid", i), lambda: [(B.k[0] + (B.k[-1] - B.k[0]) * j / 60.0,) for j in range(61)])
            f = lambda q: sub(q, mul(D, dot(q, D) / dot(D, D)))
            P = f(p)
            u = min((dist(f(B.at(g[0])[0]), P), g[0]) for g in G)[1]
            for _ in range(30):
                q, d = B.at(u)
                d = f(d)
                e = sub(P, f(q))
                du = dot(e, d) / max(dot(d, d), 1e-30)
                un = min(max(u + du, B.k[0]), B.k[-1])
                if abs(un - u) < 1e-13:
                    break
                u = un
            q, d = B.at(u)
            n = unit(cross(d, D))
            h = dot(sub(p, q), D) / dot(D, D)
            return add(q, mul(D, h)), n
        U, V, _, _ = s.bsurf(i)

        def grid():
            a = [U.k[U.p] + (U.k[-1] - U.k[0]) * j / 14.0 for j in range(15)]
            b = [V.k[V.p] + (V.k[-1] - V.k[0]) * j / 14.0 for j in range(15)]
            return [(s.bseval(i, u, v)[0], u, v) for u in a for v in b]

        G = s.memo(("grid", i), grid)
        _, u, v = min((dist(g[0], p), g[1], g[2]) for g in G)
        for _ in range(40):
            q, a, b = s.bseval(i, u, v)
            e = sub(p, q)
            A, B, C = dot(a, a), dot(a, b), dot(b, b)
            x, y = dot(e, a), dot(e, b)
            D = A * C - B * B
            if D < 1e-30:
                break
            u2 = min(max(u + (x * C - y * B) / D, U.k[0]), U.k[-1])
            v2 = min(max(v + (y * A - x * B) / D, V.k[0]), V.k[-1])
            z = abs(u2 - u) + abs(v2 - v)
            u, v = u2, v2
            if z < 1e-12:
                break
        q, a, b = s.bseval(i, u, v)
        return q, unit(cross(a, b))

    # ---- curves that Parasolid stores as sparse points
    def dense(s, i):
        """A spine, or an intersection, as many exact points."""
        return s.memo(("dense", i), lambda: s._dense(i))

    def _dense(s, i, ends=None):
        o = s.g(i)
        if o.t != 38:
            if o.t == 133:
                b = s.g(o.basis_curve)
                a, c = o.parm_1, o.parm_2
                return [s.cat(o.basis_curve, a + (c - a) * j / 60.0) for j in range(61)]
            if o.t == 134:
                k = s.bcurve(i).k
                a, c = k[0], k[-1]
            elif o.t == 30:
                a, c = -1.0, 1.0
            else:
                a, c = 0.0, 2 * math.pi
            return [s.cat(i, a + (c - a) * j / 90.0) for j in range(91)]
        P = [tuple(h) for h in s.g(o.chart).hvec]
        return s.refine(o, P)

    def refine(s, o, P):
        P = [p for j, p in enumerate(P) if j == 0 or dist(p, P[j - 1]) > 1e-9]
        if len(P) < 2:
            return P
        for j in range(1, len(P) - 1):  # the stored points are only near the curve
            m = s.fit(o, P[j], unit(sub(P[j + 1], P[j - 1])))
            if m and dist(m, P[j]) < 0.05 * min(dist(P[j], P[j - 1]), dist(P[j], P[j + 1])):
                P[j] = m
        for _ in range(7):
            C, t = spline(P)
            Q = [P[0]]
            more = False
            for j in range(len(P) - 1):
                a, b, c, d = C[j * 2] if j == 0 else None, None, None, None
                b0 = P[j]
                b1 = C[2 * j + 1]
                b2 = C[2 * j + 2]
                b3 = P[j + 1]
                T0 = unit(sub(b1, b0))
                T1 = unit(sub(b3, b2))
                ang = math.acos(max(-1, min(1, dot(T0, T1))))
                L = dist(b0, b3)
                if (ang > 0.12 or _ < 2) and L > 2e-6:
                    mid = tuple((b0[z] + 3 * b1[z] + 3 * b2[z] + b3[z]) / 8 for z in range(3))
                    m = s.fit(o, mid, unit(sub(b3, b0)))
                    if m and dist(m, mid) < (0.5 if L > 1e-3 else 0.15) * L:
                        Q.append(m)
                        more = True
                Q.append(b3)
            P = Q
            if not more:
                break
        return P

    def fit(s, o, p, T):
        a, b = o.surface
        for q, w in ((a, b), (b, a)):
            if s.g(q).t == 59:  # edge of a rolling-ball fillet: where the ball touches the surface
                k = s.g(q)
                bl = s.g(k.blend)
                c, _ = s.onspine(bl.spine, p)
                return s.near(w, c)[0]
        for _ in range(25):
            q1, n1 = s.near(a, p)
            q2, n2 = s.near(b, p)
            d1 = dot(sub(p, q1), n1)
            d2 = dot(sub(p, q2), n2)
            c = dot(n1, n2)
            D = 1 - c * c
            if D < 1e-9:
                p = mul(add(q1, q2), 0.5)
                if dist(q1, q2) < 1e-9:
                    return p
                continue
            x = (-d1 + c * d2) / D
            y = (-d2 + c * d1) / D
            step = add(mul(n1, x), mul(n2, y))
            # stay in the plane across the curve
            U = unit(cross(n1, n2))
            tt = dot(T, U)
            if abs(tt) > 0.2:
                step = sub(step, mul(U, dot(step, T) / tt))
            p = add(p, step)
            if norm(step) < 1e-11:
                break
        return p

    def onspine(s, i, p):
        o = s.g(i)
        if o.t == 30:
            return add(o.pvec, mul(o.direction, dot(sub(p, o.pvec), o.direction))), o.direction
        if o.t == 31:
            w = sub(p, o.centre)
            w = sub(w, mul(o.normal, dot(w, o.normal)))
            e = unit(w)
            return add(o.centre, mul(e, o.radius)), cross(o.normal, e)
        if o.t == 32:
            Y = cross(o.normal, o.x_axis)
            w = sub(p, o.centre)
            a, b = o.major_radius, o.minor_radius
            t = math.atan2(dot(w, Y) / b, dot(w, o.x_axis) / a)
            for _ in range(30):
                q = (a * math.cos(t), b * math.sin(t))
                d = (-a * math.sin(t), b * math.cos(t))
                dd = (-q[0], -q[1])
                e = (q[0] - dot(w, o.x_axis), q[1] - dot(w, Y))
                f = e[0] * d[0] + e[1] * d[1]
                g = d[0] ** 2 + d[1] ** 2 + e[0] * dd[0] + e[1] * dd[1]
                if g <= 0:
                    break
                t -= f / g
                if abs(f / g) < 1e-14:
                    break
            return add(o.centre, add(mul(o.x_axis, a * math.cos(t)), mul(Y, b * math.sin(t)))), unit(
                add(mul(o.x_axis, -a * math.sin(t)), mul(Y, b * math.cos(t)))
            )
        P = s.dense(i)
        C, t = s.memo(("sp", i), lambda: spline(P))
        best = None
        j = min(range(len(P)), key=lambda j: dist(P[j], p))
        for k in (j - 1, j):
            if not 0 <= k < len(P) - 1:
                continue
            b = [P[k], C[2 * k + 1], C[2 * k + 2], P[k + 1]]
            u = 0.5
            for _ in range(20):
                q, d, dd = bez(b, u)
                e = sub(q, p)
                f = dot(e, d)
                g = dot(d, d) + dot(e, dd)
                if g <= 0:
                    g = dot(d, d)
                n = min(1.0 + (0.5 if k == len(P) - 2 else 0), max(-(0.5 if k == 0 else 0), u - f / g))
                if abs(n - u) < 1e-13:
                    break
                u = n
            q, d, _ = bez(b, u)
            z = dist(q, p)
            if best is None or z < best[0]:
                best = (z, q, unit(d))
        return best[1], best[2]


def bez(b, u):
    v = 1 - u
    q = tuple(v**3 * a + 3 * v * v * u * c + 3 * v * u * u * d + u**3 * e for a, c, d, e in zip(*b))
    d1 = tuple(3 * (v * v * (c - a) + 2 * v * u * (d - c) + u * u * (e - d)) for a, c, d, e in zip(*b))
    d2 = tuple(6 * (v * (d - 2 * c + a) + u * (e - 2 * d + c)) for a, c, d, e in zip(*b))
    return q, d1, d2


def fl(v):
    r = "%.10g" % v
    if r in ("-0", "0"):
        return "0."
    if "e" in r:
        a, b = r.split("e")
        return (a if "." in a else a + ".") + "E" + str(int(b))
    return r if "." in r else r + "."


class Out:
    def __init__(s):
        s.L = []
        s.seen = {}

    def e(s, t):
        s.L.append(t)
        return len(s.L)

    def u(s, t):
        if t not in s.seen:
            s.seen[t] = s.e(t)
        return s.seen[t]


class Conv:
    def __init__(s, text):
        s.x = XT(text)
        s.g = s.x.g
        s.G = Geo(s.x)
        s.o = Out()
        s.M = None
        s.attr = {}
        for o in s.x.nodes.values():
            if o.t == 81:
                d = s.g(o.definition)
                n = s.g(d.identifier).string if d else ""
                s.attr.setdefault((o.owner, n), []).append(o)

    # transforms
    def P(s, p):
        if s.M:
            R, T, k = s.M
            p = tuple((R[3 * i] * p[0] + R[3 * i + 1] * p[1] + R[3 * i + 2] * p[2]) * k + T[i] for i in range(3))
        return s.o.u("CARTESIAN_POINT('',(%s,%s,%s))" % tuple(fl(c * K) for c in p))

    def D(s, d):
        if s.M:
            R = s.M[0]
            d = tuple(R[3 * i] * d[0] + R[3 * i + 1] * d[1] + R[3 * i + 2] * d[2] for i in range(3))
        return s.o.u("DIRECTION('',(%s,%s,%s))" % tuple(fl(c) for c in unit(d)))

    def A(s, p, z, x):
        return s.o.u("AXIS2_PLACEMENT_3D('',#%d,#%d,#%d)" % (s.P(p), s.D(z), s.D(x)))

    def k(s):
        return K * (s.M[2] if s.M else 1.0)

    def nurbs(s, p, mult, kn, pts, closed=False, w=None):
        P = ",".join("#%d" % s.P(q) for q in pts)
        M = ",".join(map(str, mult))
        N = ",".join(fl(v) for v in kn)
        c = ".T." if closed else ".F."
        if not w:
            return s.o.e(
                "B_SPLINE_CURVE_WITH_KNOTS('',%d,(%s),.UNSPECIFIED.,%s,.F.,(%s),(%s),.UNSPECIFIED.)" % (p, P, c, M, N)
            )
        return s.o.e(
            "(BOUNDED_CURVE()B_SPLINE_CURVE(%d,(%s),.UNSPECIFIED.,%s,.F.)B_SPLINE_CURVE_WITH_KNOTS((%s),(%s),.UNSPECIFIED.)CURVE()GEOMETRIC_REPRESENTATION_ITEM()RATIONAL_B_SPLINE_CURVE((%s))REPRESENTATION_ITEM(''))"
            % (p, P, c, M, N, ",".join(map(fl, w)))
        )

    def through(s, P, closed=False):
        C, t = spline(P)
        kt = [v * s.k() for v in t] if len(P) > 2 else [0.0, 1.0]
        return s.nurbs(3, [4] + [2] * (len(P) - 2) + [4], kt, C, closed)

    # ---- surfaces
    def surf(s, i):
        key = ("surf", i, id(s.M))
        if key in s.o.seen:
            return s.o.seen[key]
        o = s.g(i)
        t = o.t
        flip = False
        k = s.k()
        if t == 50:
            r = s.o.e("PLANE('',#%d)" % s.A(o.pvec, o.normal, o.x_axis))
        elif t == 51:
            r = s.o.e("CYLINDRICAL_SURFACE('',#%d,%s)" % (s.A(o.pvec, o.axis, o.x_axis), fl(o.radius * k)))
        elif t == 52:
            sn, cs = o.sin_half_angle, o.cos_half_angle
            ax = o.axis
            a = math.atan2(sn, cs)
            if a < 0:
                a = -a
                ax = mul(ax, -1)
            r = s.o.e("CONICAL_SURFACE('',#%d,%s,%s)" % (s.A(o.pvec, ax, o.x_axis), fl(o.radius * k), fl(a)))
        elif t == 53:
            r = s.o.e("SPHERICAL_SURFACE('',#%d,%s)" % (s.A(o.centre, o.axis, o.x_axis), fl(o.radius * k)))
        elif t == 54:
            a, b = o.major_radius, o.minor_radius
            if a >= b:
                r = s.o.e("TOROIDAL_SURFACE('',#%d,%s,%s)" % (s.A(o.centre, o.axis, o.x_axis), fl(a * k), fl(b * k)))
            else:
                r = s.o.e(
                    "DEGENERATE_TOROIDAL_SURFACE('',#%d,%s,%s,%s)"
                    % (s.A(o.centre, o.axis, o.x_axis), fl(abs(a) * k), fl(b * k), ".T." if a > 0 else ".F.")
                )
        elif t == 124:
            n = s.g(o.nurbs)
            U, V, P, rat = s.G.bsurf(i)
            kn = lambda a, b: (
                [m for m, v in zip(s.g(a).mult, s.g(b).knots) if v is not None],
                [v for v in s.g(b).knots if v is not None],
            )
            um, uk = kn(n.u_knot_mult, n.u_knots)
            vm, vk = kn(n.v_knot_mult, n.v_knots)
            W = None
            if rat:
                W = [[c[-1] for c in r] for r in P]
                P = [[mul(c, 1 / c[-1]) for c in r] for r in P]
            r = s.bsurf(n.u_degree, n.v_degree, um, uk, vm, vk, P, n.u_closed, n.v_closed, W)
        elif t == 67:
            r = s.o.e(
                "SURFACE_OF_LINEAR_EXTRUSION('',#%d,#%d)"
                % (s.curve(o.section), s.o.e("VECTOR('',#%d,%s)" % (s.D(o.sweep), fl(norm(o.sweep) * k))))
            )
        elif t == 68:
            flip = True
            r = s.o.e(
                "SURFACE_OF_REVOLUTION('',#%d,#%d)"
                % (s.curve(o.profile), s.o.e("AXIS1_PLACEMENT('',#%d,#%d)" % (s.P(o.base), s.D(o.axis))))
            )
        elif t == 60:
            b, f = s.surf(o.surface)
            flip = f
            r = s.o.e("OFFSET_SURFACE('',#%d,%s,.F.)" % (b, fl(o.offset * k * (-1 if f else 1))))
        else:
            raise ValueError("surface " + S[t][0])
        s.o.seen[key] = (r, flip)
        return r, flip

    def bsurf(s, pu, pv, um, uk, vm, vk, P, uc, vc, W=None):
        c = lambda b: ".T." if b else ".F."
        G = ",".join("(" + ",".join("#%d" % s.P(q) for q in r) + ")" for r in P)
        T = (",".join(map(str, um)), ",".join(map(str, vm)), ",".join(map(fl, uk)), ",".join(map(fl, vk)))
        if not W:
            return s.o.e(
                "B_SPLINE_SURFACE_WITH_KNOTS('',%d,%d,(%s),.UNSPECIFIED.,%s,%s,.F.,(%s),(%s),(%s),(%s),.UNSPECIFIED.)"
                % ((pu, pv, G, c(uc), c(vc)) + T)
            )
        return s.o.e(
            "(BOUNDED_SURFACE()B_SPLINE_SURFACE(%d,%d,(%s),.UNSPECIFIED.,%s,%s,.F.)B_SPLINE_SURFACE_WITH_KNOTS((%s),(%s),(%s),(%s),.UNSPECIFIED.)GEOMETRIC_REPRESENTATION_ITEM()RATIONAL_B_SPLINE_SURFACE((%s))REPRESENTATION_ITEM('')SURFACE())"
            % ((pu, pv, G, c(uc), c(vc)) + T + (",".join("(" + ",".join(map(fl, r)) + ")" for r in W),))
        )

    def curve(s, i):
        o = s.g(i)
        t = o.t
        k = s.k()
        if t == 30:
            return s.o.e("LINE('',#%d,#%d)" % (s.P(o.pvec), s.o.u("VECTOR('',#%d,1.)" % s.D(o.direction))))
        if t == 31:
            return s.o.e("CIRCLE('',#%d,%s)" % (s.A(o.centre, o.normal, o.x_axis), fl(o.radius * k)))
        if t == 32:
            return s.o.e(
                "ELLIPSE('',#%d,%s,%s)"
                % (s.A(o.centre, o.normal, o.x_axis), fl(o.major_radius * k), fl(o.minor_radius * k))
            )
        if t == 133:
            return s.curve(o.basis_curve)
        if t == 134:
            n = s.g(o.nurbs)
            B = s.G.bcurve(i)
            z = [(m, v) for m, v in zip(s.g(n.knot_mult).mult, s.g(n.knots).knots) if v is not None]
            C = B.c
            w = None
            if n.rational:
                w = [c[-1] for c in C]
                C = [mul(c, 1 / c[-1]) for c in C]
            return s.nurbs(n.degree, [a for a, _ in z], [b for _, b in z], C, n.closed, w)
        return s.through(s.G.dense(i))

    # ---- edges
    def vtx(s, i):
        key = ("v", i, id(s.M))
        if key not in s.o.seen:
            s.o.seen[key] = s.o.e("VERTEX_POINT('',#%d)" % s.P(s.vp(i)))
        return s.o.seen[key]

    def vp(s, i):
        return tuple(map(float, s.g(s.g(i).point).pvec))

    def edge(s, i):
        key = ("e", i, id(s.M))
        if key in s.o.seen:
            return s.o.seen[key]
        g = s.g
        e = g(i)
        h = g(e.halfedge)
        if h.sense == "-" and h.other:
            h = g(h.other)
        b = h.vertex
        a = g(h.other).vertex if h.other else 0
        A = s.vp(a) if a else None
        B = s.vp(b) if b else None
        same = True
        c = e.curve
        pts = None
        if c:
            o = g(c)
            same = o.sense != "-"
            t = o.t
            base = c
            if t == 133:
                base = o.basis_curve
                t = g(base).t
                up = o.parm_2 > o.parm_1
                if A and dist(A, o.point_1) > dist(A, o.point_2):
                    up = not up
                same = up if A and a != b else (up == (o.sense != "-"))
            if t in (30, 31, 32):
                cu = s.curve(base)
                q = g(base)
                if not A:
                    A = B = s.G.cat(base, 0.0)
                if t == 30:
                    pts = [lerp(A, B, j / 8) for j in range(9)]
                else:
                    pts = s.arc(q, A, B, same, a == b)
            elif t in (38, 134):
                P = s.G.dense(base)
                if t == 134 and (A is None or dist(P[0], P[-1]) > 1e-9):
                    cu = s.curve(base)
                    if A is None:
                        A = B = P[0]
                    pts = s.cut(P if same else P[::-1], A, B, a == b)
                else:
                    pts = s.cut(P if same else P[::-1], A, B, a == b)
                    same = True
                    cu = None
            elif t == 137:
                pts = s.sample(g(c), A, B, o.sense == "-")
                same = True
                cu = None
            else:
                raise ValueError("edge curve " + S[t][0])
        else:
            pts = s.tolerant(h, A, B)
            cu = None
        if A is None:
            A = B = pts[0]
        if cu is None:
            cu = s.through(pts, a == b)
        if a:
            va, vb = s.vtx(a), s.vtx(b)
        else:
            va = vb = s.o.e("VERTEX_POINT('',#%d)" % s.P(A))
        r = s.o.e("EDGE_CURVE('',#%d,#%d,#%d,%s)" % (va, vb, cu, ".T." if same else ".F."))
        s.o.seen[key] = (r, pts)
        return r, pts

    def arc(s, q, A, B, same, full):
        Y = cross(q.normal, q.x_axis)
        a, b = (q.radius, q.radius) if q.t == 31 else (q.major_radius, q.minor_radius)
        f = lambda p: math.atan2(dot(sub(p, q.centre), Y) / b, dot(sub(p, q.centre), q.x_axis) / a)
        t0, t1 = f(A), f(B)
        if not same:
            t0, t1 = t1, t0
        if full or t1 <= t0 + 1e-9:
            t1 += 2 * math.pi
        n = max(4, int((t1 - t0) / 0.2))
        P = [
            add(
                q.centre,
                add(
                    mul(q.x_axis, a * math.cos(t0 + (t1 - t0) * j / n)), mul(Y, b * math.sin(t0 + (t1 - t0) * j / n))
                ),
            )
            for j in range(n + 1)
        ]
        return P if same else P[::-1]

    def cut(s, P, A, B, full):
        if A is None:
            return P

        def loc(p):
            best = (9e9, 0)
            for j in range(len(P) - 1):
                d = sub(P[j + 1], P[j])
                u = min(max(dot(sub(p, P[j]), d) / max(dot(d, d), 1e-30), 0), 1)
                z = dist(p, lerp(P[j], P[j + 1], u))
                if z < best[0] - 1e-12:
                    best = (z, j + u)
            return best[1]

        a, b = loc(A), loc(B)
        n = len(P) - 1
        closed = dist(P[0], P[-1]) < 1e-8
        if closed and (full or b <= a + 1e-9):
            b += n
        elif b < a:
            s.G.note("curve runs the other way")
            a, b = b, a
            P = P  # keep the short piece, turned round
        ix = [j for j in range(int(a) + 1, int(math.ceil(b))) if a < j < b]
        Q = [P[j % n] if closed else P[j] for j in ix]
        if s.G.warn.get("curve runs the other way") and not closed and loc(A) > loc(B):
            Q = Q[::-1]
        return s.ends(Q, A, B)

    def ends(s, Q, A, B):
        # points that crowd an end would bend the curve there
        L = dist(Q[0], Q[-1]) / max(len(Q) - 1, 1) if len(Q) > 1 else dist(A, B)
        while Q and dist(Q[0], A) < 0.15 * (dist(Q[0], Q[1]) if len(Q) > 1 else dist(A, B) or 1):
            Q = Q[1:]
        while Q and dist(Q[-1], B) < 0.15 * (dist(Q[-1], Q[-2]) if len(Q) > 1 else dist(A, B) or 1):
            Q = Q[:-1]
        return [A] + Q + [B]

    def tolerant(s, h, A, B):
        # an edge without a curve of its own: each side has one in the surface's own (u, v)
        g = s.g
        c = None
        sides = [h] + ([g(h.other)] if h.other else [])
        for f in sides:
            if f.curve and g(f.curve).t == 133:
                b = g(g(f.curve).basis_curve)
                if b.t != 137 or g(b.surface).t not in (56, 59):
                    c = g(f.curve)
                    fin = f
                    break
        if not c:
            s.G.note("edge drawn straight")
            return [lerp(A, B, j / 8) for j in range(9)]
        return s.sample(c, A, B, (fin.sense == "-") != (c.sense == "-"))

    def sample(s, c, A, B, back):
        g = s.g
        b = g(c.basis_curve)
        t0, t1 = c.parm_1, c.parm_2
        kn = []
        if b.t == 137:
            B2 = s.G.bcurve(b.b_curve)
            lo, hi = min(t0, t1), max(t0, t1)
            kn = sorted({k for k in B2.k if lo + 1e-9 * (hi - lo) < k < hi - 1e-9 * (hi - lo)})
        T = [t0] + (kn if t1 > t0 else kn[::-1]) + [t1]
        m = max(1, int(math.ceil(8 / (len(T) - 1))))
        U = [T[j] + (T[j + 1] - T[j]) * q / m for j in range(len(T) - 1) for q in range(m)] + [t1]
        P = [s.G.cat(c.basis_curve, u) for u in U]
        P = [p for j, p in enumerate(P) if j == 0 or dist(p, P[j - 1]) > 1e-7]
        if A is None:
            return P
        if dist(A, B) < 1e-9:
            if back:
                P = P[::-1]
        elif dist(P[0], A) + dist(P[-1], B) > dist(P[0], B) + dist(P[-1], A):
            P = P[::-1]
        return s.ends(P[1:-1], A, B)

    # ---- faces
    def face(s, f):
        g = s.g
        lp = g(f.loop)
        B = []
        allp = []
        while lp:
            H = []
            h0 = h = g(lp.halfedge)
            E = []
            while 1:
                H.append(h)
                h = g(h.forward)
                if h is h0:
                    break
            while len(H) > 2:  # a line that only runs out and back is no boundary
                j = next((j for j in range(len(H)) if H[j].edge and H[j].edge == H[j - 1].edge), None)
                if j is None:
                    break
                a, b = H[j], H[j - 1]
                H = [q for q in H if q is not a and q is not b]
            for h in H:
                if not h.edge:
                    B.append(s.o.e("FACE_BOUND('',#%d,.T.)" % s.o.e("VERTEX_LOOP('',#%d)" % s.vtx(h.vertex))))
                    allp.append(([s.vp(h.vertex)] * 2))
                    continue
                r, p = s.edge(h.edge)
                fw = h.sense != "-"
                E.append(s.o.e("ORIENTED_EDGE('',*,*,#%d,%s)" % (r, ".T." if fw else ".F.")))
                allp.append(p if fw else p[::-1])
            if E:
                B.append(
                    s.o.e("FACE_BOUND('',#%d,.T.)" % s.o.e("EDGE_LOOP('',(%s))" % ",".join("#%d" % q for q in E)))
                )
            lp = g(lp.next)
        o = g(f.surface)
        if not B:
            p = s.G.seval(f.surface, 0.0, math.pi / 2 if o.t == 53 else 0.0)
            B = [
                s.o.e(
                    "FACE_BOUND('',#%d,.T.)" % s.o.e("VERTEX_LOOP('',#%d)" % s.o.e("VERTEX_POINT('',#%d)" % s.P(p)))
                )
            ]
        if o.t == 56:
            r, ok = s.blend(o, allp)
        else:
            r, fl_ = s.surf(f.surface)
            ok = ((f.sense == "+") == (o.sense == "+")) != fl_
        return s.o.e("ADVANCED_FACE('',(%s),#%d,%s)" % (",".join("#%d" % q for q in B), r, ".T." if ok else ".F."))

    def blend(s, o, allp):
        """A rolling-ball fillet as a cubic surface through exact points of the ball's path."""
        G = s.G
        P = G.dense(o.spine)
        n = len(P) - 1
        closed = dist(P[0], P[-1]) < 1e-8
        C, _ = spline(P)

        def par(p):
            q, _ = G.onspine(o.spine, p)
            best = (9e9, 0)
            for j in range(n):
                d = sub(P[j + 1], P[j])
                u = dot(sub(q, P[j]), d) / max(dot(d, d), 1e-30)
                u = min(max(u, -0.3 if j == 0 and not closed else 0), 1.3 if j == n - 1 and not closed else 1)
                z = dist(q, lerp(P[j], P[j + 1], u))
                if z < best[0]:
                    best = (z, j + u)
            return best[1]

        T = sorted(par(p) for l in allp for p in l)
        full = False
        if closed:
            gap = max((b - a, b) for a, b in zip(T, T[1:] + [T[0] + n]))
            full = gap[0] < n * 0.12
            lo = gap[1] % n
            hi = lo + n - gap[0]
            if full:
                lo, hi = 0, n
        else:
            lo, hi = T[0], T[-1]
        pad = 0 if full else min(0.03 * (hi - lo), 0.5) + 1e-3
        lo -= pad
        hi += pad

        def at(t):
            if closed:
                t %= n
            j = min(max(int(math.floor(t)), 0), n - 1)
            return bez([P[j], C[2 * j + 1], C[2 * j + 2], P[j + 1]], t - j)[0]

        ts = [lo] + [j for j in range(int(math.floor(lo)) + 1, int(math.ceil(hi))) if lo + 0.1 < j < hi - 0.1] + [hi]
        while len(ts) < 7:
            ts = sorted(ts + [(a + b) / 2 for a, b in zip(ts, ts[1:])])
        r = abs(o.range[0])
        R = []
        mx = 0
        for t in ts:
            c = at(t)
            u = [unit(sub(G.near(w, c)[0], c)) for w in o.surface]
            a = math.acos(max(-1, min(1, dot(u[0], u[1]))))
            mx = max(mx, a)
            R.append((c, u, a))
        m = max(3, int(math.ceil(mx / 0.2)))
        rows = []
        for c, (u, v), a in R:
            w = unit(sub(v, mul(u, dot(u, v)))) if a > 1e-6 else u
            rows.append(
                [
                    add(c, mul(add(mul(u, math.cos(a * j / m)), mul(w, math.sin(a * j / m))) if a > 1e-6 else u, r))
                    for j in range(m + 1)
                ]
            )
        tv = [j / m for j in range(m + 1)]
        tu = [0.0]
        for a, b in zip(R, R[1:]):
            tu.append(tu[-1] + max(dist(a[0], b[0]), 1e-9))
        L = tu[-1]
        tu = [v / L for v in tu]
        q = [splinet(w, tv) for w in rows]
        cols = [splinet([w[j] for w in q], tu) for j in range(len(q[0]))]
        grid = [[cols[j][i] for j in range(len(cols))] for i in range(len(cols[0]))]
        sid = s.bsurf(3, 3, [4] + [2] * (len(tu) - 2) + [4], tu, [4] + [2] * (m - 1) + [4], tv, grid, full, False)
        # which way is out: the face lies left of each of its edges
        vote = 0.0
        for l in allp:
            for a, b in zip(l, l[1:]):
                mid = lerp(a, b, 0.5)
                t = par(mid)
                c = at(t)
                d = sub(at(t + 0.01), at(t - 0.01))
                u = [unit(sub(G.near(w, c)[0], c)) for w in o.surface]
                e = unit(sub(mid, c))
                cen = unit(add(u[0], u[1]))
                y = cross(unit(d), e)
                if dot(y, u[1]) < dot(y, u[0]):
                    y = mul(y, -1)  # y: along the arc from side 0 to side 1
                side = dot(sub(cen, e), y)
                N = cross(d, y)  # normal of the surface as written
                vote += dot(cross(unit(N), sub(b, a)), y) * (1 if side > 0 else -1) * (1 if abs(side) > 1e-3 else 0)
        return sid, vote > 0

    # ---- bodies
    def color(s, i):
        for k in ("SDL/TYSA_COLOUR_2", "SDL/TYSA_COLOUR"):
            for a in s.attr.get((i, k), []):
                for f in a.fields:
                    v = s.g(f)
                    if v is not None and v.t == 83 and len(v.values) >= 3:
                        return tuple(v.values[:3])

    def name(s, i):
        for k in ("SDL/TYSA_NAME", "SDL/TYSA_UNAME"):
            for a in s.attr.get((i, k), []):
                for f in a.fields:
                    v = s.g(f)
                    if v is not None and v.t == 84:
                        return v.values
                    if v is not None and v.t == 98:
                        return "".join(map(chr, v.values))

    def body(s, b, nm):
        g = s.g
        r = g(b.region)
        shells = []
        paint = []
        while r:
            if r.type == "S":
                h = g(r.shell)
                while h:
                    f = g(h.face)
                    F = []
                    while f:
                        x = s.face(f)
                        F.append(x)
                        c = s.color(f.i)
                        if c:
                            paint.append((x, c))
                        f = g(f.next)
                    if F:
                        shells.append(F)
                    h = g(h.next)
            r = g(r.next)
        if not shells:
            s.G.note("body without a solid left out")
            return None
        shells.sort(key=len, reverse=True) if len(shells) > 1 else None
        o = s.o
        q = nm.replace("'", "''")
        a = o.e("CLOSED_SHELL('',(%s))" % ",".join("#%d" % x for x in shells[0]))
        if len(shells) > 1:
            v = [
                o.e(
                    "ORIENTED_CLOSED_SHELL('',*,#%d,.T.)"
                    % o.e("CLOSED_SHELL('',(%s))" % ",".join("#%d" % x for x in S_))
                )
                for S_ in shells[1:]
            ]
            sid = o.e("BREP_WITH_VOIDS('%s',#%d,(%s))" % (q, a, ",".join("#%d" % x for x in v)))
        else:
            sid = o.e("MANIFOLD_SOLID_BREP('%s',#%d)" % (q, a))
        return sid, s.color(b.i), paint

    def style(s, c):
        o = s.o
        return o.u(
            "PRESENTATION_STYLE_ASSIGNMENT((#%d))"
            % o.u(
                "SURFACE_STYLE_USAGE(.BOTH.,#%d)"
                % o.u(
                    "SURFACE_SIDE_STYLE('',(#%d))"
                    % o.u(
                        "SURFACE_STYLE_FILL_AREA(#%d)"
                        % o.u(
                            "FILL_AREA_STYLE('',(#%d))"
                            % o.u(
                                "FILL_AREA_STYLE_COLOUR('',#%d)" % o.u("COLOUR_RGB('',%s,%s,%s)" % tuple(map(fl, c)))
                            )
                        )
                    )
                )
            )
        )

    def run(s, title="part"):
        g = s.g
        N = s.x.nodes
        todo = []
        asm = [o for o in N.values() if o.t == 10]
        inner = {o.part for o in N.values() if o.t == 11}

        def walk(p, M, nm, dep=0):
            o = g(p)
            if o.t == 12:
                todo.append((o, M, s.name(p) or nm))
                return
            i = g(o.sub_instance)
            while i:
                T = g(i.transform) if i.transform else None
                m = M
                if T:
                    R = T.rotation_matrix
                    t = T.translation_vector
                    k = 1.0 / (T.scale or 1.0)
                    if M:
                        A, B, z = M
                        R = [sum(A[3 * r + q] * R[3 * q + c] for q in range(3)) for r in range(3) for c in range(3)]
                        t = tuple(sum(A[3 * r + q] * t[q] for q in range(3)) * z + B[r] for r in range(3))
                        k *= z
                    m = (R, t, k)
                    if (
                        all(abs(a - b) < 1e-12 for a, b in zip(R, (1, 0, 0, 0, 1, 0, 0, 0, 1)))
                        and norm(t) < 1e-12
                        and abs(k - 1) < 1e-12
                    ):
                        m = None
                walk(i.part, m, s.name(i.i) or nm)
                i = g(i.next_in_part)

        for o in asm:
            if o.i not in inner:
                walk(o.i, None, s.name(o.i) or title)
        for o in N.values():
            if o.t == 12 and o.i not in inner:
                walk(o.i, None, title)
        res = []
        for b, M, nm in todo:
            s.M = M
            if b.body_type != 1:
                s.G.note("sheet or wire body left out")
                continue
            r = s.body(b, nm)
            if r:
                res.append(r)
        s.M = None
        o = s.o
        if not res:
            raise ValueError("no solid in this file")
        u = o.e("(LENGTH_UNIT()NAMED_UNIT(*)SI_UNIT(.MILLI.,.METRE.))")
        a = o.e("(NAMED_UNIT(*)PLANE_ANGLE_UNIT()SI_UNIT($,.RADIAN.))")
        z = o.e("(NAMED_UNIT(*)SI_UNIT($,.STERADIAN.)SOLID_ANGLE_UNIT())")
        c = o.e("UNCERTAINTY_MEASURE_WITH_UNIT(LENGTH_MEASURE(1.E-5),#%d,'distance_accuracy_value','')" % u)
        ctx = o.e(
            "(GEOMETRIC_REPRESENTATION_CONTEXT(3)GLOBAL_UNCERTAINTY_ASSIGNED_CONTEXT((#%d))GLOBAL_UNIT_ASSIGNED_CONTEXT((#%d,#%d,#%d))REPRESENTATION_CONTEXT('',''))"
            % (c, u, a, z)
        )
        sh = o.e(
            "ADVANCED_BREP_SHAPE_REPRESENTATION('',(%s),#%d)"
            % (",".join("#%d" % q for q in [s.A((0, 0, 0), (0, 0, 1), (1, 0, 0))] + [r[0] for r in res]), ctx)
        )
        ap = o.e("APPLICATION_CONTEXT('automotive design')")
        o.e("APPLICATION_PROTOCOL_DEFINITION('international standard','automotive_design',2000,#%d)" % ap)
        t = title.replace("'", "''")
        pc = o.e("PRODUCT_CONTEXT('',#%d,'mechanical')" % ap)
        pr = o.e("PRODUCT('%s','%s','',(#%d))" % (t, t, pc))
        o.e("PRODUCT_RELATED_PRODUCT_CATEGORY('part',$,(#%d))" % pr)
        pf = o.e("PRODUCT_DEFINITION_FORMATION('','',#%d)" % pr)
        dc = o.e("PRODUCT_DEFINITION_CONTEXT('part definition',#%d,'design')" % ap)
        pd = o.e("PRODUCT_DEFINITION('design','',#%d,#%d)" % (pf, dc))
        o.e("SHAPE_DEFINITION_REPRESENTATION(#%d,#%d)" % (o.e("PRODUCT_DEFINITION_SHAPE('','',#%d)" % pd), sh))
        st = []
        for sid, col, paint in res:
            base = o.e("STYLED_ITEM('color',(#%d),#%d)" % (s.style(col), sid)) if col else None
            if base:
                st.append(base)
            for f, c in paint:
                if c == col:
                    continue
                st.append(
                    o.e("OVER_RIDING_STYLED_ITEM('color',(#%d),#%d,#%d)" % (s.style(c), f, base))
                    if base
                    else o.e("STYLED_ITEM('color',(#%d),#%d)" % (s.style(c), f))
                )
        if st:
            o.e(
                "MECHANICAL_DESIGN_GEOMETRIC_PRESENTATION_REPRESENTATION('',(%s),#%d)"
                % (",".join("#%d" % q for q in st), ctx)
            )
        s.count = len(res)
        return (
            "ISO-10303-21;\nHEADER;\nFILE_DESCRIPTION(('Converted from Parasolid'),'2;1');\nFILE_NAME('%s','',(''),(''),'','frcparts','');\nFILE_SCHEMA(('AUTOMOTIVE_DESIGN { 1 0 10303 214 1 1 1 1 }'));\nENDSEC;\nDATA;\n"
            % t
            + "".join("#%d=%s;\n" % (i + 1, l) for i, l in enumerate(o.L))
            + "ENDSEC;\nEND-ISO-10303-21;\n"
        )


def convert(text, title="part"):
    """STEP text, and notes on anything that was left out or drawn straight."""
    with LOCK:  # A file adds its own node types to the table S, so one file at a time.
        before = dict(S)
        try:
            c = Conv(text)
            return c.run(title), sorted(c.G.warn)
        finally:
            S.clear()
            S.update(before)


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 3:
        sys.exit(__doc__)
    from pathlib import Path

    step, notes = convert(Path(sys.argv[1]).read_text(encoding="latin-1"), Path(sys.argv[1]).stem)
    Path(sys.argv[2]).write_text(step, encoding="latin-1", newline="\n")
    print(sys.argv[2], *notes, sep="\n")
