# fireworks.py — ASCII WebGL fireworks in baby blue & starlight gold
# Built on the same Grid / WebGL2 glyph engine as tulips.py.
#
# Run it:  python3 fireworks.py      (on Windows:  py fireworks.py)

def _setup(need):
    import importlib.util, os, subprocess, sys
    if all(importlib.util.find_spec(m) for m in need): return
    home = os.path.join(os.path.expanduser('~'), '.ascthitics', 'python%d.%d' % sys.version_info[:2])
    py = os.path.join(home, *(('Scripts', 'python.exe') if os.name == 'nt' else ('bin', 'python')))
    try:
        if os.path.realpath(sys.prefix) == os.path.realpath(home): raise OSError('still missing')
        if not os.path.exists(py) or subprocess.call([py, '-c', 'import ' + ', '.join(need)], stderr=subprocess.DEVNULL):
            print('First run: getting things ready. This takes a minute or two, once.', flush=True)
            subprocess.run([sys.executable, '-m', 'venv', home], check=True)
            subprocess.run([py, '-m', 'pip', 'install', '-q', '--disable-pip-version-check',
                            '--only-binary', ':all:', *need.values()], check=True)
        code = subprocess.call([py] + sys.argv)
    except KeyboardInterrupt:
        code = 1
    except (OSError, subprocess.CalledProcessError):
        code = 'Install dependencies: ' + ' '.join(need.values())
    sys.exit(code)


_setup({'numpy': 'numpy', 'scipy': 'scipy'})

import numpy as np

f32 = np.float32
TAU = 2 * np.pi
W, H, FPS = 1080, 1920, 30
ART_H = 1290
CELL = (5, 9)
BLACK = (.004, .006, .012)
TITLE, MODE, DURATION = 'fireworks.py', 'glyph', 10.0


def rgb(*v):
    return np.array(v, f32)


def smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def hash2(x, y, seed=0):
    x, y = np.asarray(x), np.asarray(y)
    h = (x.astype(np.int64) * 374761393 + y.astype(np.int64) * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFFFF).astype(f32) / f32(0xFFFFFF)


class Grid:
    def __init__(self, mode='glyph', cell=CELL, height=ART_H):
        self.mode, self.height = mode, height
        self.cw, self.chh = cell
        self.aspect = self.chh / self.cw
        self.R, self.C = height // self.chh, W // self.cw
        self.r, self.c = np.mgrid[0:self.R, 0:self.C].astype(f32)
        self.ch = np.zeros((self.R, self.C), np.uint8)
        self.rgb = np.zeros((self.R, self.C, 3), f32)
        self.wash = np.zeros((self.R, self.C, 3), f32)
        self.block = np.zeros((self.R, self.C, 3), f32)

    def splat(self, r, c, col, ch='*', thresh=.18):
        r, c = np.atleast_1d(np.asarray(r, f32)), np.atleast_1d(np.asarray(c, f32))
        n = len(r)
        if not n: return
        col = np.broadcast_to(np.asarray(col, f32), (n, 3))
        code = np.broadcast_to(np.asarray(ch, np.uint8), (n,)) if not isinstance(ch, str) else np.full(n, ord(ch), np.uint8)
        r0, c0 = np.floor(r), np.floor(c)
        fr, fc = r - r0, c - c0
        for dr, dc, w in ((0, 0, (1 - fr) * (1 - fc)), (0, 1, (1 - fr) * fc),
                          (1, 0, fr * (1 - fc)), (1, 1, fr * fc)):
            rr, cc = (r0 + dr).astype(int), (c0 + dc).astype(int)
            ok = (rr >= 0) & (rr < self.R) & (cc >= 0) & (cc < self.C) & (w > .02)
            if not ok.any(): continue
            np.add.at(self.rgb, (rr[ok], cc[ok]), col[ok] * w[ok, None])
            big = ok & (w >= thresh) & (col.max(-1) > 0)
            self.ch[rr[big], cc[big]] = code[big]


# Baby-blue palette + warm starlight gold accents
PALETTE = [
    rgb(137/255, 194/255, 217/255),  # #89C2D9
    rgb(97/255, 165/255, 194/255),   # #61A5C2
    rgb(70/255, 143/255, 175/255),   # #468FAF
    rgb(42/255, 111/255, 151/255),   # #2A6F97
    rgb(1.0, .94, .76),              # starlight gold
]

WORDS = ['kristina', 'tulip', 'bloom', 'spark', 'wish', 'blue']

# Pre-generate firework shells for a 10-second loopable show on left & right sides
# Varied sizes: small, big, and very big
rng = np.random.default_rng(21)
SHELLS = []
BURST_TIMES = [0.4, 1.1, 1.8, 2.5, 3.2, 4.0, 4.7, 5.5, 6.2, 7.0, 7.8, 8.5]
SIZE_MODES = [
    ('small', 45, (10, 16), 1.8),
    ('big', 90, (22, 31), 2.3),
    ('very_big', 140, (35, 48), 2.8),
]
for idx, t_burst in enumerate(BURST_TIMES):
    side = -1 if idx % 2 == 0 else 1
    cx = float(rng.uniform(14, 62)) if side < 0 else float(rng.uniform(154, 202))
    cy = float(rng.uniform(22, 76))
    t_launch = max(0.0, t_burst - 0.65)
    mode_name, n_pts, sp_range, life = SIZE_MODES[idx % len(SIZE_MODES)]
    theta = rng.uniform(0, TAU, n_pts)
    phi = np.arccos(rng.uniform(-1, 1, n_pts))
    speed = rng.uniform(0.45, 1.0, n_pts) * rng.uniform(*sp_range)
    vx = speed * np.sin(phi) * np.cos(theta)
    vy = speed * np.cos(phi) * 0.62
    col_main = PALETTE[idx % len(PALETTE)]
    col_tip = PALETTE[(idx + 4) % len(PALETTE)]
    word = WORDS[idx % len(WORDS)]
    SHELLS.append(dict(
        t_launch=t_launch, t_burst=t_burst, cx=cx, cy=cy,
        start_x=cx + float(rng.uniform(-8, 8)), start_y=138.0,
        vx=vx, vy=vy, col_main=col_main, col_tip=col_tip,
        word=word, life=life, mode=mode_name,
        twinkle=rng.uniform(0, TAU, n_pts)
    ))


def stars(g, t):
    # Subtle twinkling ASCII night sky
    n = 65
    sr = rng.uniform(4, g.R - 10, n)
    sc = rng.uniform(4, g.C - 4, n)
    ph = np.arange(n) * 1.7
    lit = 0.16 + 0.24 * np.sin(t * 2.1 + ph) ** 2
    col = rgb(137/255, 194/255, 217/255) * lit[:, None]
    g.splat(sr, sc, col, np.where(np.arange(n) % 3 == 0, ord('+'), ord('.')))


def frame(t):
    g = Grid(MODE, CELL)
    stars(g, t)

    for sh in SHELLS:
        # Rocket trail before burst
        if sh['t_launch'] <= t < sh['t_burst']:
            p = (t - sh['t_launch']) / max(sh['t_burst'] - sh['t_launch'], 1e-3)
            p_ease = 1 - (1 - p) ** 2
            rx = sh['start_x'] + (sh['cx'] - sh['start_x']) * p_ease
            ry = sh['start_y'] + (sh['cy'] - sh['start_y']) * p_ease
            for k in range(8):
                tp = max(0.0, p_ease - k * 0.03)
                tx = sh['start_x'] + (sh['cx'] - sh['start_x']) * tp
                ty = sh['start_y'] + (sh['cy'] - sh['start_y']) * tp
                fade = (1 - k / 8) * 1.15
                g.splat(ty, tx, sh['col_tip'] * fade, ord('|') if k < 2 else ord(':'))

        # Burst & trailing embers
        dt = t - sh['t_burst']
        if 0 <= dt < sh['life']:
            drag = 1 - np.exp(-dt * 1.8)
            px = sh['cx'] + sh['vx'] * drag * 0.85
            py = sh['cy'] + sh['vy'] * drag * 0.85 + 9.5 * (dt ** 1.65)
            fade = np.clip(1 - dt / sh['life'], 0, 1) ** 1.4
            sparkle = 0.72 + 0.38 * np.sin(dt * 14 + sh['twinkle'])

            # Soft wash halo at burst center
            if dt < 0.45:
                halo = np.exp(-(((g.r - sh['cy']) / 14) ** 2 + ((g.c - sh['cx']) / 24) ** 2))
                g.wash += halo[..., None] * sh['col_main'] * (0.22 * (1 - dt / 0.45))

            # Trail segments behind each spark
            word_bytes = sh['word'].encode()
            for step in range(4):
                sdt = max(0.0, dt - step * 0.045)
                sdrag = 1 - np.exp(-sdt * 1.8)
                sx = sh['cx'] + sh['vx'] * sdrag * 0.85
                sy = sh['cy'] + sh['vy'] * sdrag * 0.85 + 9.5 * (sdt ** 1.65)
                w = (1 - step / 4) ** 1.5
                col = (sh['col_main'] * (1 - 0.35 * (step == 0)) + sh['col_tip'] * (0.35 if step == 0 else 0.0))
                col = col[None, :] * (fade * sparkle * w * 1.6)[:, None]
                chars = np.array([word_bytes[(i + step) % len(word_bytes)] for i in range(len(sx))], np.uint8)
                if step > 1:
                    chars[:] = ord('.')
                g.splat(sy, sx, col, chars, thresh=.14)

    return dict(grid=g, bloom=.34, bg=BLACK)


def _blur(a, rows, cols):
    k = [np.exp(-.5 * ((np.arange(n)[:, None] - np.arange(n)) / s) ** 2) for n, s in zip(a.shape, (rows, cols))]
    k = [m / m.sum(1, keepdims=True) for m in k]
    return k[1] @ np.tensordot(k[0], a, 1)


_INK = np.array([int(c, 36) / 70 for c in
                 '044dfge266a62325e9ab9ba7da445657fbeadb9cc88b7gecbedb7b9ea8a858401ac8cb8ca87a9d99cc88897b88886840'])


def _pack(i):
    import base64, zlib
    o = frame(i / FPS)
    g = o['grid']
    z = [1.0, g.R / 2, g.C / 2]
    ink = (_INK[g.ch.clip(32, 127).astype(int) - 32] * (g.ch > 32))[..., None]
    lit = g.rgb * ink + g.block * (1 - ink)
    y, x = 10 / g.chh, 10 / g.cw
    glow = _blur(g.wash, .8, .8) + (_blur(lit, y, x) + .7 * _blur(lit, 3.6 * y, 3.6 * x)) * o.get('bloom', .34)
    q = [(np.sqrt(np.clip(a, 0, 4) / 4) * 255 + .5).astype(np.uint8).transpose(2, 0, 1)
         for a in (g.rgb, g.block, glow)]
    data = zlib.compress(np.concatenate([g.ch[None].astype(np.uint8), *q]).tobytes(), 6)
    info = dict(R=g.R, C=g.C, w=g.cw, h=g.chh, bg=[float(v) for v in o.get('bg', BLACK)])
    return base64.b64encode(data).decode(), dict(z=z), info


_PAGE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>fireworks</title>
<style>
  html, body { margin: 0; height: 100%; background: #000; overflow: hidden; }
  #box { position: absolute; inset: 0; margin: auto; }
  canvas { width: 100%; height: 100%; display: block; }
</style></head><body>
<div id="box"><canvas id="c"></canvas></div>
<script id="frames" type="text/plain">@@</script>
<script id="notes" type="application/json">@@</script>
<script>
const $ = id => document.getElementById(id), N = JSON.parse($('notes').textContent), {R, C, w, h, bg, at} = N;
const L = $('frames').textContent.trim().split('\n'), n = L.length, cv = $('c'), gl = cv.getContext('webgl2', {alpha: false});
const code = [`#version 300 es
in vec2 p; void main() { gl_Position = vec4(p, 0, 1); }`, `#version 300 es
precision highp float;
uniform highp sampler2D G, A; uniform vec2 S; uniform vec3 Z, B; uniform float K; out vec4 o;
const ivec2 N = ivec2(${C}, ${R});
float at(int k, ivec2 c) { return texelFetch(G, ivec2(c.x, c.y + k * N.y), 0).r; }
vec3 rgb(int k, ivec2 c) { c = clamp(c, ivec2(0), N - 1); vec3 v = vec3(at(k, c), at(k + 1, c), at(k + 2, c)); return 4. * v * v; }
void main() {
  vec2 q = Z.zy + (vec2(gl_FragCoord.x, S.y - gl_FragCoord.y) / S - .5) * vec2(N) / Z.x, e = q - .5, f = fract(e);
  ivec2 c = ivec2(floor(q)), d = ivec2(floor(e)), x = ivec2(1, 0), y = ivec2(0, 1);
  vec3 v = vec3(0);
  if (all(greaterThanEqual(c, ivec2(0))) && all(lessThan(c, N))) {
    float k = floor(at(0, c) * 255. + .5) - 32.;
    vec2 s = vec2(16, 6), g = (vec2(mod(k, 16.), floor(k / 16.)) + clamp(fract(q), .02, .98)) / s;
    float ink = textureGrad(A, g, dFdx(q) / s, dFdy(q) / s).r * step(.5, k) * K;
    v = mix(rgb(4, c), rgb(1, c), ink);
  }
  v += mix(mix(rgb(7, d), rgb(7, d + x), f.x), mix(rgb(7, d + y), rgb(7, d + x + y), f.x), f.y);
  v += B; o = vec4(v / (1. + v * .15) * 1.08, 1);
}`];
const pr = gl.createProgram();
code.forEach((s, i) => { const sh = gl.createShader(i ? gl.FRAGMENT_SHADER : gl.VERTEX_SHADER);
  gl.shaderSource(sh, s); gl.compileShader(sh); gl.attachShader(pr, sh); });
gl.linkProgram(pr); gl.useProgram(pr);
const u = k => gl.getUniformLocation(pr, k);
gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
gl.enableVertexAttribArray(0); gl.vertexAttribPointer(gl.getAttribLocation(pr, 'p'), 2, gl.FLOAT, false, 0, 0);
const a = document.createElement('canvas'), aw = 64, ah = Math.round(64 * h / w), g = a.getContext('2d', {willReadFrequently: true});
a.width = 16 * aw; a.height = 6 * ah;
g.fillRect(0, 0, a.width, a.height); g.fillStyle = '#fff'; g.textAlign = 'center'; g.textBaseline = 'middle';
g.font = `${ah * .9}px ui-monospace, Menlo, Consolas, monospace`;
for (let k = 1; k < 95; k++) g.fillText(String.fromCharCode(32 + k), (k % 16 + .5) * aw, (Math.floor(k / 16) + .5 + 1 / h) * ah);
const az = g.getImageData(0, 4 * ah, 16 * aw, 2 * ah).data;
let heavy = 0; for (let k = 0; k < az.length; k += 4) heavy += az[k] / 255 / 26 / aw / ah;
gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, gl.createTexture()); gl.uniform1i(u('A'), 1);
gl.texImage2D(gl.TEXTURE_2D, 0, gl.R8, gl.RED, gl.UNSIGNED_BYTE, a); gl.generateMipmap(gl.TEXTURE_2D);
gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, gl.createTexture()); gl.uniform1i(u('G'), 0);
gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
gl.uniform3fv(u('B'), bg);
let shown = -1, t0;
function fit() {
  const k = Math.min(innerWidth / (C * w), innerHeight / (R * h)), b = $('box').style, r = devicePixelRatio || 1;
  b.width = C * w * k + 'px'; b.height = R * h * k + 'px';
  cv.width = Math.round(C * w * k * r); cv.height = Math.round(R * h * k * r); shown = -1;
}
addEventListener('resize', fit); fit();
const kept = new Map();
async function unpack(i) {
  if (kept.has(i)) return;
  kept.set(i, null);
  const b = Uint8Array.from(atob(L[i]), c => c.charCodeAt(0));
  kept.set(i, new Uint8Array(await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('deflate'))).arrayBuffer()));
}
function draw(i, cells) {
  gl.viewport(0, 0, cv.width, cv.height);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.R8, C, 10 * R, 0, gl.RED, gl.UNSIGNED_BYTE, cells);
  gl.uniform2f(u('S'), cv.width, cv.height); gl.uniform3fv(u('Z'), at[i].z);
  gl.uniform1f(u('K'), Math.min(1, Math.sqrt((.06 + .007 * Math.min(12, w * at[i].z[0])) / heavy)));
  gl.drawArrays(gl.TRIANGLES, 0, 3); shown = i;
}
function tick(now) {
  t0 ??= now;
  const i = Math.floor((now - t0) * .03) % n;
  for (let k = 0; k < 8; k++) unpack((i + k) % n);
  for (const [k, v] of kept) if (v && (k - i + n) % n > 8) kept.delete(k);
  if (i !== shown && kept.get(i)) draw(i, kept.get(i));
  requestAnimationFrame(tick);
}
requestAnimationFrame(tick);
</script></body></html>"""


def show():
    import json, multiprocessing, os, signal, sys
    here = os.path.splitext(os.path.abspath(__file__))[0] + '_play.html'
    n, at = max(1, round(DURATION * FPS)), []
    for k in ('OMP', 'OPENBLAS', 'MKL', 'VECLIB_MAXIMUM'): os.environ.setdefault(k + '_NUM_THREADS', '1')
    head, middle, tail = _PAGE.split('@@')
    pool = multiprocessing.get_context('spawn').Pool(None, signal.signal, (signal.SIGINT, signal.SIG_IGN))
    try:
        with pool, open(here + '.part', 'w', encoding='utf-8') as f:
            f.write(head)
            for line, note, info in pool.imap(_pack, range(n), 5):
                f.write(line + '\n'); at.append(note)
                print('\rDrawing fireworks: %3d%%' % (100 * len(at) / n), end='', flush=True)
            f.write(middle + json.dumps(dict(info, at=at)) + tail)
        os.replace(here + '.part', here)
    except KeyboardInterrupt:
        os.remove(here + '.part'); sys.exit('\nStopped.')
    print('\nDone:', here)


if __name__ == '__main__':
    show()
