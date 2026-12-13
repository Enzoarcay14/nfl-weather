"""Draws the app icon (cartoon gamjatang with a sun behind it) and every size the
site needs. Run: python3 build/make_icons.py static/icons"""
from PIL import Image, ImageDraw, ImageFilter
import math, sys, random

S = 1024
OUT = (34, 24, 20)  # cartoon outline colour

def sky(size):
    im = Image.new('RGB', (size, size)); d = ImageDraw.Draw(im)
    top, bot = (88, 178, 235), (255, 203, 140)
    for y in range(size):
        t = y / (size - 1)
        d.line([(0, y), (size, y)], fill=tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3)))
    return im.convert('RGBA')

def ell(d, box, fill, w):
    d.ellipse(box, fill=fill, outline=OUT, width=w)

def scene(size, scale):
    """Transparent layer with sun, steam and the soup pot. scale = share of canvas used."""
    L = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    c = size / 2; u = size * scale
    ow = max(3, int(u * 0.018))
    # --- sun behind, upper right
    sx, sy, sr = c + u * 0.2, c - u * 0.2, u * 0.25
    glow = Image.new('RGBA', (size, size), (0, 0, 0, 0)); gd = ImageDraw.Draw(glow)
    gd.ellipse([sx - sr * 1.6, sy - sr * 1.6, sx + sr * 1.6, sy + sr * 1.6], fill=(255, 220, 90, 150))
    L = Image.alpha_composite(L, glow.filter(ImageFilter.GaussianBlur(size / 25)))
    d = ImageDraw.Draw(L)
    for i in range(12):
        a = i * math.pi / 6; r1, r2 = sr * 1.12, sr * (1.45 if i % 2 == 0 else 1.32)
        w = sr * 0.16
        pts = [(sx + r1 * math.cos(a - w / r1), sy + r1 * math.sin(a - w / r1)),
               (sx + r2 * math.cos(a), sy + r2 * math.sin(a)),
               (sx + r1 * math.cos(a + w / r1), sy + r1 * math.sin(a + w / r1))]
        d.polygon(pts, fill=(255, 196, 40), outline=OUT)
        d.line(pts + [pts[0]], fill=OUT, width=max(2, ow - 1), joint='curve')
    ell(d, [sx - sr, sy - sr, sx + sr, sy + sr], (255, 208, 52), ow)
    d.ellipse([sx - sr * 0.7, sy - sr * 0.75, sx - sr * 0.15, sy - sr * 0.35], fill=(255, 236, 150))  # highlight
    # --- steam wisps
    for k, dx in enumerate((-0.2, 0.0, 0.2)):
        x0 = c + dx * u - u * 0.16; pts = []
        for i in range(40):
            t = i / 39; pts.append((x0 + math.sin(t * math.pi * 2 + k) * u * 0.035, c - u * 0.0 - t * u * 0.24))
        d.line(pts, fill=(255, 255, 255, 230), width=int(u * 0.035), joint='curve')
    # --- pot (ttukbaegi): dark glazed earthenware bowl
    bx, by = c - u * 0.06, c + u * 0.17       # rim centre
    rw, rh = u * 0.42, u * 0.12              # rim half sizes
    body = [(bx - rw, by)]
    for i in range(41):
        t = i / 40; a = math.pi * t
        body.append((bx - rw * math.cos(a) * (1 - 0.12 * math.sin(a)), by + u * 0.30 * math.sin(a)))
    d.polygon(body, fill=(70, 44, 34), outline=OUT)
    d.line(body + [body[0]], fill=OUT, width=ow)
    # glaze shine + base
    d.arc([bx - rw * 0.8, by - u * 0.1, bx + rw * 0.8, by + u * 0.24], 115, 150, fill=(130, 90, 70), width=int(u * 0.025))
    d.rounded_rectangle([bx - rw * 0.55, by + u * 0.27, bx + rw * 0.55, by + u * 0.33], radius=u * 0.02, fill=(52, 32, 26), outline=OUT, width=ow)
    # rim + broth
    ell(d, [bx - rw, by - rh, bx + rw, by + rh], (88, 58, 45), ow)
    ell(d, [bx - rw * 0.88, by - rh * 0.78, bx + rw * 0.88, by + rh * 0.78], (214, 72, 36), max(2, ow - 1))
    # chili oil dots
    rnd = random.Random(4)
    for _ in range(18):
        a = rnd.random() * 2 * math.pi; r = rnd.random() ** 0.5 * 0.8
        x, y = bx + math.cos(a) * rw * 0.85 * r, by + math.sin(a) * rh * 0.7 * r
        rr = u * (0.006 + rnd.random() * 0.01)
        d.ellipse([x - rr, y - rr * 0.6, x + rr, y + rr * 0.6], fill=(244, 128, 52))
    # pork bone sticking up (big cartoon bone) on the left
    def bone(cx, cy, ln, ang, th):
        ca, sa = math.cos(ang), math.sin(ang)
        p1 = (cx - ca * ln / 2, cy - sa * ln / 2); p2 = (cx + ca * ln / 2, cy + sa * ln / 2)
        nx, ny = -sa * th / 2, ca * th / 2
        knob = th * 0.62
        for p in (p1, p2):
            for s in (-1, 1):
                q = (p[0] + nx * s * 0.9, p[1] + ny * s * 0.9)
                d.ellipse([q[0] - knob, q[1] - knob, q[0] + knob, q[1] + knob], fill=(246, 232, 205), outline=OUT, width=ow)
        d.polygon([(p1[0] + nx, p1[1] + ny), (p2[0] + nx, p2[1] + ny), (p2[0] - nx, p2[1] - ny), (p1[0] - nx, p1[1] - ny)], fill=(246, 232, 205))
        d.line([(p1[0] + nx, p1[1] + ny), (p2[0] + nx, p2[1] + ny)], fill=OUT, width=ow)
        d.line([(p1[0] - nx, p1[1] - ny), (p2[0] - nx, p2[1] - ny)], fill=OUT, width=ow)
        for p in (p1, p2):  # clean inner knob overlap
            d.ellipse([p[0] - th * 0.42, p[1] - th * 0.42, p[0] + th * 0.42, p[1] + th * 0.42], fill=(246, 232, 205))
    # meat chunk on the bone (pork neck)
    mx, my = bx - rw * 0.3, by - rh * 0.25
    ell(d, [mx - u * 0.13, my - u * 0.07, mx + u * 0.11, my + u * 0.06], (156, 86, 58), ow)
    d.arc([mx - u * 0.09, my - u * 0.05, mx + u * 0.06, my + u * 0.03], 200, 330, fill=(196, 120, 86), width=int(u * 0.015))
    bone(bx - rw * 0.42, by - u * 0.12, u * 0.30, math.radians(-62), u * 0.06)
    # potato chunks
    for (px, py, pr) in ((bx + rw * 0.25, by - rh * 0.05, 0.085), (bx + rw * 0.58, by + rh * 0.15, 0.06)):
        pr *= u
        ell(d, [px - pr, py - pr * 0.8, px + pr, py + pr * 0.8], (247, 196, 72), ow)
        d.ellipse([px - pr * 0.55, py - pr * 0.55, px - pr * 0.1, py - pr * 0.2], fill=(255, 226, 140))
    # perilla leaf / greens
    lx, ly = bx + rw * 0.0, by + rh * 0.35
    leaf = []
    for i in range(30):
        t = i / 29; leaf.append((lx - u * 0.11 + t * u * 0.22, ly - math.sin(t * math.pi) * u * 0.045))
    for i in range(30):
        t = 1 - i / 29; leaf.append((lx - u * 0.11 + t * u * 0.22, ly + math.sin(t * math.pi) * u * 0.03))
    d.polygon(leaf, fill=(64, 160, 72), outline=OUT); d.line(leaf + [leaf[0]], fill=OUT, width=max(2, ow - 1))
    d.line([(lx - u * 0.1, ly), (lx + u * 0.1, ly - u * 0.005)], fill=(40, 110, 48), width=max(2, ow - 2))
    # scallion rings + sesame
    for (gx, gy) in ((bx - rw * 0.62, by + rh * 0.25), (bx + rw * 0.45, by - rh * 0.45), (bx - rw * 0.05, by - rh * 0.5)):
        r = u * 0.022; d.ellipse([gx - r, gy - r * 0.7, gx + r, gy + r * 0.7], fill=(120, 200, 90), outline=OUT, width=max(2, ow - 2))
    for _ in range(14):
        a = rnd.random() * 2 * math.pi; r = rnd.random() ** 0.5 * 0.75
        x, y = bx + math.cos(a) * rw * 0.85 * r, by + math.sin(a) * rh * 0.7 * r
        d.ellipse([x - u * 0.007, y - u * 0.004, x + u * 0.007, y + u * 0.004], fill=(255, 245, 220))
    return L

def make(size, scale):
    return Image.alpha_composite(sky(size), scene(size, scale)).convert('RGB')

if __name__ == '__main__':
    out = sys.argv[1]
    full = make(S, 0.88); mask = make(S, 0.70)
    for n in (512, 192):
        full.resize((n, n), Image.LANCZOS).save(f'{out}/icon-{n}.png')
        mask.resize((n, n), Image.LANCZOS).save(f'{out}/maskable-{n}.png')
    full.resize((180, 180), Image.LANCZOS).save(f'{out}/apple-touch-icon.png')
    full.resize((32, 32), Image.LANCZOS).save(f'{out}/favicon-32.png')
    logo = full.resize((300, 300), Image.LANCZOS)
    rm = Image.new('L', (300, 300), 0); ImageDraw.Draw(rm).rounded_rectangle([0, 0, 299, 299], radius=68, fill=255)
    for w, h in [(1320, 2868), (1206, 2622), (1290, 2796), (1179, 2556), (1284, 2778), (1170, 2532), (1125, 2436), (1242, 2688), (828, 1792), (750, 1334)]:
        im = Image.new('RGB', (w, h), (13, 19, 16))
        im.paste(logo, ((w - 300) // 2, (h - 300) // 2 - 60), rm)
        im.save(f'{out}/launch-{w}x{h}.png')
