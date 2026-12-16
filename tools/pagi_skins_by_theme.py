#!/usr/bin/env python3
"""Genera pagi/skins/<tema>/<skin>.webp: los renders reales de PagiMascot (pagi/skins/<skin>.png, tema Oscuro, cuerpo #6366F1)
con el cuerpo y las bolitas repintados con el color/tratamiento de Pagi de cada tema.

Los renders del cuerpo son plano + capas semitransparentes negras/blancas (barra, renglones, sombras); para cada pixel se
estima esa capa (a, K) y se cambia solo el color base: nuevo = pixel + (1-a)*(color_tema - color_base). El resto del traje no se toca.
Ocaso: degradado de 5 paradas de PagiBrush.kt anclado a y=0..440 del cuerpo (tambien en las bolitas, como en la app).
Cuaderno y Floresta: APROXIMACION (degradado de su look, sin silueta de ficha/corona/contorno de tinta: eso solo lo da un render
de la app, PagiTemaSkinsMatrixTest). Tinta, Glitch y Origami no cambian de color con el tema (skins completas), se reusan tal cual.
Uso: python tools/pagi_skins_by_theme.py
"""
import os
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SK = os.path.join(ROOT, 'pagi', 'skins')
BASE = np.array([99, 102, 241], float)            # #6366F1 (Oscuro)
Y0, Y1 = 61.5, 242.5                              # y del borde superior / inferior del cuerpo (0..440 del viewBox) en los PNG de 220x269
SKINS = ['astronaut', 'autumn', 'bard', 'christmas', 'halloween', 'ink', 'knight_errant', 'new_year', 'night_reader',
         'night_thief', 'spring', 'submarine_captain', 'summer', 'vampire_count', 'winter']   # glitch y origami: fijas
def hx(s): return np.array([int(s[i:i + 2], 16) for i in (1, 3, 5)], float)
THEMES = {
    'claro': [(0, '#41755A')], 'aurora': [(0, '#B794F6')], 'oled': [(0, '#A1A1AA')], 'cuero': [(0, '#D9AC5C')],
    'ocaso': [(0, '#4A6FC8'), (.30, '#6B4FC1'), (.52, '#985FA3'), (.75, '#D88B38'), (1, '#F08E3A')],
    'cuaderno': [(0, '#F6ECD0'), (1, '#EAD9AC')],
    'floresta': [(0, '#86CD74'), (.55, '#C9E39A'), (1, '#F4C5D6')],
}
KS = [np.array([29, 24, 34], float), np.array([255, 255, 255], float)]

def grad(stops, u):
    xs = [s[0] for s in stops]
    cols = np.array([hx(s[1]) for s in stops])
    return np.stack([np.interp(u, xs, cols[:, c]) for c in range(3)], -1)

def recolor(img, stops):
    a = np.array(img.convert('RGBA'), float)
    h, w, _ = a.shape
    rgb = a[..., :3]
    u = np.clip((np.arange(h) - Y0) / (Y1 - Y0), 0, 1)
    new = grad(stops, u)[:, None, :].repeat(w, 1)  # color del tema por fila
    d = rgb - BASE
    best_res = np.full((h, w), 1e9); best_a = np.zeros((h, w))
    for K in KS:
        kb = K - BASE
        al = np.clip((d * kb).sum(-1) / (kb * kb).sum(), 0, 1)
        res = np.sqrt((((d - al[..., None] * kb) ** 2).sum(-1)) / 3)
        m = res < best_res
        best_res = np.where(m, res, best_res); best_a = np.where(m, al, best_a)
    wgt = np.clip(1 - (best_res - 5) / 10, 0, 1)
    out = rgb + (wgt * (1 - best_a))[..., None] * (new - BASE)
    a[..., :3] = np.clip(out, 0, 255)
    return Image.fromarray(a.round().astype(np.uint8), 'RGBA')

if __name__ == '__main__':
    for t, stops in THEMES.items():
        os.makedirs(os.path.join(SK, t), exist_ok=True)
        for s in SKINS:
            recolor(Image.open(os.path.join(SK, s + '.png')), stops).save(os.path.join(SK, t, s + '.webp'), lossless=True, quality=100, method=6)
    print('ok')
