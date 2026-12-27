"""3D scene of the shield picture, rendered with Mitsuba 3 on the processor.

Not used by the build. To render the picture again (about 10 minutes at this size), in an empty folder:

    uv venv && uv pip install mitsuba numpy scipy pillow shapely trimesh mapbox_earcut fonttools brotli pygments
    python <repository>/art/scene.py 2200 1467 600 shield
    python <repository>/art/post.py shield   # writes shield.png

then save it as src/static/img/shield-2200.webp and shield-1200.webp.
"""

import math
import random
import sys
import time

import mitsuba as mi
import numpy as np
import trimesh
from PIL import Image, ImageDraw, ImageFont
from pygments.lexers import PythonLexer
from pygments.token import Token
from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union

mi.set_variant("scalar_rgb")
T = mi.ScalarTransform4f
mi.set_log_level(mi.LogLevel.Error)
W, H, SPP = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
OUT = sys.argv[4]
from pathlib import Path

from fontTools.ttLib import TTFont

font = TTFont(Path(__file__).parent.parent / "src/static/fonts/jetbrains-mono-latin-wght-normal.woff2")
font.flavor = None
font.save("jb.ttf")
random.seed(11)
rng = np.random.default_rng(5)
SRC = [
    """def search(self, term):
    cur = self.db.cursor()
    cur.execute(f"SELECT * FROM orders
      WHERE label LIKE '%{term}%'")
    return cur.fetchall()

def cancel(self, order_id, user):
    order = self.get(order_id)
    if order.customer != user.id:
        raise PermissionDenied()
    order.status = "cancelled"
    self.db.commit()
    return order""",
    """@router.get("/orders/{order_id}")
async def read_order(order_id: int,
                     user: CurrentUser):
    order = await orders.get(order_id)
    if order.customer_id != user.id:
        raise NotFoundError("order")
    return OrderRead.of(order)

@router.post("/orders", status_code=201)
async def create_order(body: OrderCreate,
                       user: CurrentUser):
    return await orders.create(user, body)
""",
    """def verify(token: str) -> Session:
    digest = sha256(token.encode())
    row = store.find(digest.hexdigest())
    if row is None or row.expired:
        raise Unauthorized()
    if not compare_digest(row.hash,
                          digest.hexdigest()):
        raise Unauthorized()
    return Session(row.user_id)

def rotate(session: Session) -> str:
    token = secrets.token_urlsafe(32)
    store.replace(session, token)
    return token""",
]
C = {"k": (110, 155, 255), "s": (150, 225, 205), "c": (110, 130, 165), "n": (214, 228, 255), "f": (255, 205, 130)}


def col(t):
    if t in Token.Keyword or t in Token.Operator.Word:
        return C["k"]
    if t in Token.Literal.String:
        return C["s"]
    if t in Token.Name.Function or t in Token.Name.Decorator:
        return C["f"]
    if t in Token.Punctuation or t in Token.Operator:
        return C["c"]
    return C["n"]


def panel(i, bad=False, w=1120, h=760):
    im = Image.new("RGB", (w, h), (3, 6, 14))
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype("jb.ttf", 36)
    f.set_variation_by_axes([500])
    a = (236, 106, 69) if bad else (70, 120, 255)
    d.rounded_rectangle((3, 3, w - 4, h - 4), 14, outline=a, width=5)
    lines = SRC[i].split("\n")
    y = 48
    cw = f.getlength("x")
    if bad:
        d.rectangle((8, y + 2 * 50 - 5, w - 9, y + 4 * 50 - 3), fill=(96, 30, 16))
        d.rectangle((8, y + 2 * 50 - 5, 22, y + 4 * 50 - 3), fill=(255, 110, 60))
    x0 = 108
    x, yy = x0, y
    for k in range(len(lines)):
        d.text((38, y + k * 50), f"{k + 40:>2}", font=f, fill=(60, 78, 115))
    for t, v in PythonLexer().get_tokens(SRC[i]):
        for part in v.splitlines(True):
            s = part.rstrip("\n")
            d.text((x, yy), s, font=f, fill=(255, 190, 165) if bad and 2 <= (yy - y) // 50 < 4 else col(t))
            x += cw * len(s)
            if part.endswith("\n"):
                x = x0
                yy += 50
    return (np.asarray(im).astype(np.float32)[::-1] / 255) ** 2.2


def rgb(h):
    return [((int(h[i : i + 2], 16) / 255) ** 2.2) for i in (1, 3, 5)]


def em(h, s):
    return {"type": "area", "radiance": {"type": "rgb", "value": [c * s for c in rgb(h)]}}


sc = {
    "type": "scene",
    "integrator": {"type": "path", "max_depth": 6},
    "sensor": {
        "type": "thinlens",
        "fov": 47,
        "fov_axis": "x",
        "aperture_radius": 0.05,
        "focus_distance": 13.2,
        "to_world": T().look_at(origin=[-0.7, -13.5, 2.75], target=[-0.2, 0, 2.5], up=[0, 0, 1]),
        "film": {"type": "hdrfilm", "width": W, "height": H, "rfilter": {"type": "gaussian"}, "component_format": "float32"},
        "sampler": {"type": "independent", "sample_count": SPP},
    },
    "env": {"type": "constant", "radiance": {"type": "rgb", "value": [0.0022, 0.004, 0.011]}},
    "floor": {
        "type": "rectangle",
        "to_world": T().scale([60, 60, 1]),
        "bsdf": {
            "type": "principled",
            "base_color": {"type": "rgb", "value": [0.012, 0.018, 0.035]},
            "roughness": 0.2,
            "specular": 0.9,
            "metallic": 0.35,
        },
    },
}


def add_mesh(name, m, bsdf=None, emit=None):
    fn = f"{name}.ply"
    m.export(fn)
    s = {"type": "ply", "filename": fn, "face_normals": True}
    if bsdf:
        s["bsdf"] = bsdf
    if emit:
        s["emitter"] = emit
    sc[name] = s


def tube(name, pts, r, emit, k=8):
    p = np.asarray(pts)
    t = np.gradient(p, axis=0)
    t /= np.linalg.norm(t, axis=1)[:, None]
    u = np.cross(t, [0, 0, 1.0])
    u /= np.linalg.norm(u, axis=1)[:, None]
    w = np.cross(u, t)
    a = np.linspace(0, 2 * np.pi, k, endpoint=False)
    v = (p[:, None] + r * (np.cos(a)[None, :, None] * u[:, None] + np.sin(a)[None, :, None] * w[:, None])).reshape(-1, 3)
    f = [
        q
        for n in range(len(p) - 1)
        for m in range(k)
        for q in (
            [n * k + m, n * k + (m + 1) % k, (n + 1) * k + m],
            [n * k + (m + 1) % k, (n + 1) * k + (m + 1) % k, (n + 1) * k + m],
        )
    ]
    m = trimesh.Trimesh(v, f, process=False)
    fn0 = m.face_normals[0]
    m.invert() if np.dot(fn0, m.triangles_center[0] - (p[0] + p[1]) / 2) < 0 else None
    add_mesh(name, m, None, emit)


# --- shield of the brand (64x64 drawing) standing at the centre
P = lambda x, y: ((x - 32) * 0.066, (32 - y) * 0.066)


def bez(a, b, c, d, n=24):
    return [
        tuple((1 - t) ** 3 * a[k] + 3 * (1 - t) ** 2 * t * b[k] + 3 * (1 - t) * t * t * c[k] + t**3 * d[k] for k in (0, 1))
        for t in np.linspace(0, 1, n)
    ]


out = (
    [(32, 4), (55, 11.5), (55, 30)]
    + bez((55, 30), (55, 44.5), (45.5, 54.5), (32, 60))
    + bez((32, 60), (18.5, 54.5), (9, 44.5), (9, 30))
    + [(9, 11.5)]
)
poly = Polygon([P(*p) for p in out])


def solid(g, depth, y):
    ms = [trimesh.creation.extrude_polygon(q, depth) for q in (g.geoms if hasattr(g, "geoms") else [g])]
    m = trimesh.util.concatenate(ms)
    v = m.vertices.copy()
    m.vertices = np.c_[v[:, 0], y - v[:, 2], v[:, 1] + Z]
    m.invert()
    m.fix_normals()
    return m


Z = 3.0
metal = {
    "type": "roughconductor",
    "material": "Cr",
    "alpha": 0.17,
    "specular_reflectance": {"type": "rgb", "value": [0.55, 0.68, 0.95]},
}
add_mesh("frame", solid(poly.buffer(0.16).difference(poly.buffer(-0.13)), 0.5, 0.21), metal)
add_mesh("glow", solid(poly.buffer(-0.13).difference(poly.buffer(-0.175)), 0.30, 0.17), None, em("#6e9bff", 3.2))
add_mesh(
    "back",
    solid(poly.buffer(-0.12), 0.05, 0.0),
    {
        "type": "principled",
        "base_color": {"type": "rgb", "value": [0.008, 0.016, 0.05]},
        "roughness": 0.16,
        "specular": 0.9,
        "metallic": 0.5,
    },
)
st = lambda p, w: LineString([P(*q) for q in p]).buffer(w, cap_style="round", join_style="round")
chev = unary_union([st([(24, 21), (16.5, 32), (24, 43)], 0.145), st([(40, 21), (47.5, 32), (40, 43)], 0.145)])
add_mesh("chev", solid(chev, 0.16, -0.02), None, em("#4d82ff", 2.4))
add_mesh("check", solid(st([(26.5, 32.5), (30.5, 36.5), (37.5, 28)], 0.145), 0.16, -0.02), None, em("#ffffff", 2.2))
# --- panels of code: x,y,z, yaw, width, text, light, faulty
PAN = [
    (3.3, -1.2, 3.2, -18, 2.9, 0, 2.6, 1),
    (3.75, 2.6, 5.0, -22, 2.7, 1, 1.6, 0),
    (5.6, 0.9, 2.6, -32, 2.5, 2, 1.5, 0),
    (2.5, 5.2, 1.55, -12, 2.6, 2, 1.1, 0),
    (6.6, 6, 4.6, -30, 3, 1, 0.8, 0),
    (3.0, 11, 3.2, -10, 3.4, 0, 0.5, 0),
    (-3.5, -0.4, 3.6, 20, 2.6, 2, 1.6, 0),
    (-4.3, 3.4, 2.0, 24, 2.8, 1, 1.2, 0),
    (-2.6, 5.4, 5.3, 14, 2.7, 0, 1.1, 0),
    (-6.4, 3.6, 4.9, 32, 3, 2, 0.9, 0),
    (-3.4, 11, 3.8, 10, 3.4, 1, 0.5, 0),
    (-6.4, -0.2, 2.7, 36, 2.4, 0, 1.0, 0),
]
tex = [panel(0), panel(1), panel(2)]
badtex = panel(0, True)
for n, (x, y, z, yaw, w, i, s, bad) in enumerate(PAN):
    h = w * 760 / 1120
    t = (badtex if bad else tex[i]) * s
    M = T().translate([x, y, z]).rotate([0, 0, 1], yaw)
    sc[f"p{n}"] = {
        "type": "rectangle",
        "to_world": M @ T().rotate([1, 0, 0], 90) @ T().scale([w / 2, h / 2, 1]),
        "bsdf": {
            "type": "principled",
            "base_color": {"type": "rgb", "value": [0.01, 0.015, 0.03]},
            "roughness": 0.12,
            "specular": 0.8,
        },
        "emitter": {
            "type": "area",
            "radiance": {"type": "bitmap", "bitmap": mi.Bitmap(np.ascontiguousarray(t.astype(np.float32))), "raw": True},
        },
    }
    sc[f"b{n}"] = {
        "type": "cube",
        "to_world": M @ T().translate([0, 0.035, 0]) @ T().scale([w / 2 + 0.02, 0.03, h / 2 + 0.02]),
        "bsdf": metal,
    }
    # link to the shield, with nodes on the way
    a = np.array([math.copysign(1.35, x), 0.25, Z + (z - Z) * 0.35])
    b = np.array([x - math.copysign(w / 2 * 0.96, x), y + 0.02, z])
    m1 = a + [math.copysign(0.9, x), 0.6, 0]
    m2 = b - [math.copysign(0.9, x), -0.3, 0]
    q = [(1 - u) ** 3 * a + 3 * (1 - u) ** 2 * u * m1 + 3 * (1 - u) * u * u * m2 + u**3 * b for u in np.linspace(0, 1, 26)]
    q = [2 * q[0] - q[1]] + q + [2 * q[-1] - q[-2]]
    c = "#ec6a45" if bad else "#5b8cff"
    tube(f"l{n}", q, 0.016 if not bad else 0.026, em(c, 7 if bad else 3.5))
    for k in (7, 14, 20):
        sc[f"s{n}_{k}"] = {
            "type": "sphere",
            "center": [float(v) for v in q[k]],
            "radius": 0.045 if not bad else 0.055,
            "emitter": em("#ffb59a" if bad else "#bcd0ff", 9),
        }
# --- network of nodes behind the shield (the model)
pts = []
while len(pts) < 64:
    v = rng.normal(size=3)
    v /= np.linalg.norm(v)
    p = v * rng.uniform(1.9, 2.65) * [1.05, 0.75, 1] + [0, 1.9, Z]
    if p[2] > 0.25 and p[1] > 0.6 and all(np.linalg.norm(p - o) > 0.42 for o in pts):
        pts.append(p)
e = set()
for i, p in enumerate(pts):
    for j in np.argsort([np.linalg.norm(p - o) for o in pts])[1:4]:
        e.add((min(i, j), max(i, j)))
for i, p in enumerate(pts):
    sc[f"n{i}"] = {
        "type": "sphere",
        "center": [float(v) for v in p],
        "radius": float(rng.uniform(0.022, 0.055)),
        "emitter": em("#9dbbff" if i % 9 else "#ffc56b", 7),
    }
for k, (i, j) in enumerate(e):
    sc[f"e{k}"] = {
        "type": "cylinder",
        "p0": [float(v) for v in pts[i]],
        "p1": [float(v) for v in pts[j]],
        "radius": 0.0065,
        "emitter": em("#4d7dff", 1.6),
    }
# soft lights that give the metal its shape
sc["key"] = {
    "type": "rectangle",
    "to_world": T().look_at(origin=[-5, -9, 9], target=[0, 0, 3], up=[0, 0, 1]) @ T().scale([2.6, 2.6, 1]),
    "emitter": em("#a9c3ff", 9),
}
sc["warm"] = {
    "type": "rectangle",
    "to_world": T().look_at(origin=[9, -6, 6], target=[1, 0, 3], up=[0, 0, 1]) @ T().scale([1.8, 1.8, 1]),
    "emitter": em("#ff9a66", 7),
}
t = time.time()
img = np.array(mi.render(mi.load_dict(sc)))[:, :, :3]
np.save(OUT + ".npy", img)
print("render", round(time.time() - t, 1), "s")
