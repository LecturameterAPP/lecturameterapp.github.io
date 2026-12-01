#!/usr/bin/env python3
"""Construye press/lecturameter-press-kit.zip (el que enlaza /press/ y /es/prensa/).

Uso:
    python tools/i18n/make_press_zip.py

Contenido (solo libreria estandar):
  screenshots/es, screenshots/en   capturas/3.9/<es|en>/*.jpg|png|webp
  icons/                           press/kit/icons/*.png (icono clasico + 6 Pro, 512 px, fondo transparente)
  pagi/                            press/kit/pagi/*.png (Pagi normal y celebrando en los 8 temas, fondo transparente)
  FACT_SHEET.txt                   ficha en EN + ES, generada de i18n/press/{en,es}.json (press.facts)
El zip es reproducible (fechas y orden fijos): si no cambia el contenido, no cambia el fichero.
Despues ejecuta build_guides.py para que la pagina muestre el tamano actual.
"""
import html
import json
import os
import re
import sys
import zipfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
OUT = os.path.join(ROOT, 'press', 'lecturameter-press-kit.zip')
SHOT_EXT = ('.jpg', '.jpeg', '.png', '.webp')
KIT = os.path.join(ROOT, 'press', 'kit')
STAMP = (2026, 11, 29, 0, 0, 0)
MAX_MB = 25


def plain(s):
    """Valor HTML de la ficha -> texto plano (los enlaces conservan su URL)."""
    s = re.sub(r'<a [^>]*href="mailto:([^"]*)"[^>]*>.*?</a>', r'\1', s)
    s = re.sub(r'<a [^>]*href="([^"]*)"[^>]*>(.*?)</a>', lambda m: '%s (%s)' % (re.sub(r'<[^>]+>', '', m.group(2)), m.group(1)), s)
    return html.unescape(re.sub(r'<[^>]+>', '', s))


def fact_sheet():
    parts = []
    for code, title in (('en', 'LECTURAMETER - FACT SHEET'), ('es', 'LECTURAMETER - FICHA TECNICA')):
        with open(os.path.join(ROOT, 'i18n', 'press', code + '.json'), encoding='utf-8') as f:
            d = json.load(f)
        lines = [title, '=' * len(title), '']
        for it in d['press.facts']:
            lines.append('%s: %s' % (it['label'], plain(it['value'])))
        lines += ['', d['press.desc.short.label'].upper(), plain(d['press.desc.short.text']), '',
                  d['press.desc.medium.label'].upper(), plain(d['press.desc.medium.text']), '']
        parts.append('\n'.join(lines))
    return ('\n\n' + '-' * 60 + '\n\n').join(parts) + '\n'


def entries():
    out = []   # (nombre en el zip, bytes)

    def add_file(arc, path):
        with open(path, 'rb') as f:
            out.append((arc, f.read()))
    for code in ('es', 'en'):
        d = os.path.join(ROOT, 'capturas', '3.9', code)
        for name in sorted(os.listdir(d)):
            if name.lower().endswith(SHOT_EXT):
                add_file('screenshots/%s/%s' % (code, name), os.path.join(d, name))
    for sub in ('icons', 'pagi'):
        d = os.path.join(KIT, sub)
        for name in sorted(os.listdir(d)):
            if name.lower().endswith('.png'):
                add_file('%s/%s' % (sub, name), os.path.join(d, name))
    out.append(('FACT_SHEET.txt', fact_sheet().encode('utf-8')))
    return sorted(out, key=lambda e: e[0])


def main():
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for arc, data in entries():
            zi = zipfile.ZipInfo(arc, STAMP)
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.external_attr = 0o644 << 16
            z.writestr(zi, data)
    mb = os.path.getsize(OUT) / (1024 * 1024)
    print('%s: %d ficheros, %.2f MB' % (os.path.relpath(OUT, ROOT), len(entries()), mb))
    if mb > MAX_MB:
        print('ERROR: el zip supera %d MB' % MAX_MB, file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()
