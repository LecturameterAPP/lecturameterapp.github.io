#!/usr/bin/env python3
"""Convierte las capturas por idioma (fuera del repo, solo lectura) a WebP 720 px de ancho.

- Lecturameter 3.8: $LM_CAPTURAS_DIR/<loc>/0N_*.png  ->  capturas/3.8/<code>/<nombre>.webp
- Lecturameter 1999: $LM_RECURSOS_DIR/lm1999/capturas_play/<loc>/lm99_*.png ->
  capturas-1999/<code>/, capturas-1999/temas/<code>/, capturas-1999/salvapantallas/<code>/
3.8: solo los idiomas nuevos (no en/es). 1999: todos los idiomas, es y en incluidos (en usa en-rUS).
  Ademas, para es y en, las capturas de la landing (temas y salvapantallas) desde
  $LM_RECURSOS_DIR/lm1999/capturas_landing/{temas,salvapantallas}/<code>/*.png. Requiere Pillow.
Variables de entorno (ver README): LM_CAPTURAS_DIR, LM_RECURSOS_DIR. Uso: python tools/i18n/make_shots.py
"""
import json
import os
import sys
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
RAW38 = RAW99 = RAWLAND99 = None  # se resuelven en main() desde LM_CAPTURAS_DIR y LM_RECURSOS_DIR
# pantalla de la app (raw 3.8) -> nombre en capturas/3.8/<code>/ (ver screenshots.3.8.localized en locales.json)
MAP38 = {'01_portada.png': 'portada.webp', '05_retos.png': 'retos.webp', '04_estadisticas.png': 'estadisticas.webp'}
# captura del 1999 -> (subcarpeta, nombre en la web)
MAP99 = {
    'lm99_biblioteca.png': ('', 'lm99_biblioteca.webp'),
    'lm99_cronometro.png': ('', 'lm99_cronometro.webp'),
    'lm99_informe.png': ('', 'lm99_informe.webp'),
    'lm99_historial.png': ('', 'lm99_historial.webp'),
    'lm99_informe_calendario.png': ('', 'lm99_informe_calendario.webp'),
    'lm99_tema_a.png': ('temas', 'lm99_tema_1984.webp'),
    'lm99_tema_b.png': ('temas', 'lm99_tema_8bits.webp'),
    'lm99_salvapantallas.png': ('salvapantallas', 'lm99_saver_tuberias.webp'),
}
LOC38 = {'pt': 'pt-PT', 'pt-br': 'pt-BR', 'zh-cn': 'zh-CN', 'zh-tw': 'zh-TW'}
LOC99 = {'en': 'en-rUS', 'id': 'in', 'pt-br': 'pt-rBR', 'zh-cn': 'zh-rCN', 'zh-tw': 'zh-rTW'}


def conv(src, dst, quality=80):
    im = Image.open(src).convert('RGB')
    h = round(im.height * 720 / im.width)
    im = im.resize((720, h), Image.LANCZOS)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    im.save(dst, 'WEBP', quality=quality, method=6)
    return os.path.getsize(dst)


def env_dir(name, que):
    """Carpeta externa al repo indicada por una variable de entorno; error claro si falta."""
    v = os.environ.get(name)
    if not v or not os.path.isdir(v):
        sys.exit('Falta la variable de entorno %s (%s) o no apunta a una carpeta existente.' % (name, que))
    return v


def main():
    global RAW38, RAW99, RAWLAND99
    RAW38 = env_dir('LM_CAPTURAS_DIR', 'carpeta con las capturas 3.8 en bruto, una subcarpeta por idioma')
    recursos = env_dir('LM_RECURSOS_DIR', 'carpeta de recursos con lm1999/')
    RAW99 = os.path.join(recursos, 'lm1999', 'capturas_play')
    RAWLAND99 = os.path.join(recursos, 'lm1999', 'capturas_landing')
    cfg = json.load(open(os.path.join(ROOT, 'i18n', 'locales.json'), encoding='utf-8'))
    total = 0
    missing = []
    for loc in cfg['locales']:
        c = loc['code']
        d38 = os.path.join(RAW38, LOC38.get(c, c))
        for src, name in ({} if loc.get('legal_original') else MAP38).items():
            p = os.path.join(d38, src)
            if os.path.exists(p):
                total += conv(p, os.path.join(ROOT, 'capturas', '3.8', c, name))
            else:
                missing.append(p)
        d99 = os.path.join(RAW99, LOC99.get(c, c))
        for src, (sub, name) in MAP99.items():
            p = os.path.join(d99, src)
            if os.path.exists(p):
                dst = os.path.join(ROOT, 'capturas-1999', *( [sub] if sub else []), c, name)
                total += conv(p, dst)
            else:
                missing.append(p)
    # capturas propias de la landing (temas, disfraces de Pagi, salvapantallas): solo es y en
    for c in ('es', 'en'):
        for sub in ('temas', 'salvapantallas'):
            d = os.path.join(RAWLAND99, sub, c)
            for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
                if f.endswith('.png'):
                    total += conv(os.path.join(d, f), os.path.join(ROOT, 'capturas-1999', sub, c, f[:-4] + '.webp'))
    print('total %.1f MB' % (total / 1048576))
    for m in missing:
        print('FALTA', m, file=sys.stderr)


if __name__ == '__main__':
    main()
