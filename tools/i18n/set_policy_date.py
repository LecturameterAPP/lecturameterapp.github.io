#!/usr/bin/env python3
"""Cambia la fecha de «ultima actualizacion» de la politica de privacidad (dia y, entre noviembre y
diciembre de 2026, tambien el mes).

La fecha vive en dos sitios:
  1. i18n/<codigo>.json, claves `legal.privacy.p_002` (cabecera) y `legal.privacy.p_006`
     («Ultima actualizacion»), en los 49 idiomas. Alimentan /<codigo>/privacy/ (47 idiomas;
     es/en usan el original, pero las claves se mantienen al dia).
  2. privacidad.html (original ES+EN, escrito a mano): 4 apariciones.

El mes admite noviembre y diciembre de 2026: MONTHS lleva el nombre de ambos meses en los 49 idiomas,
con el mismo formato que ya usaba cada uno para noviembre. Otro mes u otro ano: el script se niega.

Uso (desde la raiz del repo o desde tools/i18n):
    python tools/i18n/set_policy_date.py 20            # edita fuentes (no reconstruye); mantiene el mes actual
    python tools/i18n/set_policy_date.py 20 --build    # y ejecuta build.py, build_blog.py, build.py
    python tools/i18n/set_policy_date.py 2-12-2026     # dia-mes-ano: pasa a diciembre (o vuelve a noviembre)
    python tools/i18n/set_policy_date.py 2-12-2026 --dry-run   # solo muestra las fechas resultantes, no escribe
NO ejecutar make_legal.py.
"""
import os
import re
import subprocess
import sys
try:
    sys.stdout.reconfigure(encoding="utf-8")  # --dry-run imprime meses no ASCII (consola cp1252 de Windows)
except Exception:
    pass

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
KEYS = ('legal.privacy.p_002', 'legal.privacy.p_006')
BN = str.maketrans('0123456789', '০১২৩৪৫৬৭৮৯')
BN_DIGITS = '০-৯'

# (noviembre, diciembre) por idioma, tal como aparece en legal.privacy.p_002 / p_006. Cada idioma usa
# la misma forma (caso, mayuscula, sufijo) que ya tenia noviembre. Si p_002 y p_006 difieren (et) hay
# varias parejas; en cada valor debe casar exactamente una.
_PAIRS = {
    'ar': [('نوفمبر', 'ديسمبر')], 'bg': [('ноември', 'декември')], 'bn': [('নভেম্বর', 'ডিসেম্বর')],
    'ca': [('novembre', 'desembre')], 'cs': [('listopadu', 'prosince')], 'da': [('november', 'december')],
    'de': [('November', 'Dezember')], 'el': [('Νοεμβρίου', 'Δεκεμβρίου')], 'en': [('November', 'December')],
    'es': [('noviembre', 'diciembre')], 'et': [('novembril', 'detsembril'), ('november', 'detsember')],
    'fa': [('نوامبر', 'دسامبر')], 'fi': [('marraskuuta', 'joulukuuta')], 'fr': [('novembre', 'décembre')],
    'gu': [('નવેમ્બર', 'ડિસેમ્બર')], 'he': [('בנובמבר', 'בדצמבר')], 'hi': [('नवंबर', 'दिसंबर')],
    'hr': [('studenoga', 'prosinca')], 'hu': [('november', 'december')], 'id': [('November', 'Desember')],
    'is': [('nóvember', 'desember')], 'it': [('novembre', 'dicembre')], 'ja': [('年11月', '年12月')],
    'kn': [('ನವೆಂಬರ್', 'ಡಿಸೆಂಬರ್')], 'ko': [('년 11월', '년 12월')], 'lt': [('lapkričio', 'gruodžio')],
    'lv': [('novembrī', 'decembrī')], 'ml': [('നവംബർ', 'ഡിസംബർ')], 'mr': [('नोव्हेंबर', 'डिसेंबर')],
    'nl': [('november', 'december')], 'no': [('november', 'desember')], 'pa': [('ਨਵੰਬਰ', 'ਦਸੰਬਰ')],
    'pl': [('listopada', 'grudnia')], 'pt-br': [('novembro', 'dezembro')], 'pt': [('novembro', 'dezembro')],
    'ro': [('noiembrie', 'decembrie')], 'ru': [('ноября', 'декабря')], 'sk': [('novembra', 'decembra')],
    'sl': [('novembra', 'decembra')], 'sv': [('november', 'december')], 'sw': [('Novemba', 'Desemba')],
    'ta': [('நவம்பர்', 'டிசம்பர்')], 'te': [('నవంబర్', 'డిసెంబర్')], 'tr': [('Kasım', 'Aralık')],
    'uk': [('листопада', 'грудня')], 'ur': [('نومبر', 'دسمبر')], 'vi': [('tháng Mười Một', 'tháng Mười Hai')],
    'zh-cn': [('十一月', '十二月')], 'zh-tw': [('十一月', '十二月')], 'zu': [('Novemba', 'Disemba')],
}
MONTHS = {
    11: {c: [p[0] for p in v] for c, v in _PAIRS.items()},
    12: {c: [p[1] for p in v] for c, v in _PAIRS.items()},
}
MAXDAY = {11: 30, 12: 31}


def rw(path, fn, dry=False):
    with open(path, 'rb') as f:
        raw = f.read().decode('utf-8')
    new = fn(raw)
    if new != raw and not dry:
        with open(path, 'wb') as f:
            f.write(new.encode('utf-8'))
    return new != raw


def parse_args():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if len(args) != 1:
        sys.exit(__doc__)
    m = re.fullmatch(r'(\d{1,2})(?:-(\d{1,2})-(\d{4}))?', args[0])
    if not m:
        sys.exit(__doc__)
    day = int(m.group(1))
    month = int(m.group(2)) if m.group(2) else None
    if m.group(3) and m.group(3) != '2026':
        sys.exit('Solo se admite el ano 2026.')
    if month is not None and month not in MONTHS:
        sys.exit('Solo se admiten noviembre (11) y diciembre (12) de 2026.')
    return day, month


def main():
    day, month = parse_args()
    dry = '--dry-run' in sys.argv
    with open(os.path.join(ROOT, 'i18n', 'es.json'), encoding='utf-8') as f:
        m = re.search(r'"legal\.privacy\.p_006": ".*?(\d+) de (noviembre|diciembre) de 2026', f.read())
    if not m:
        sys.exit('La fecha actual no esta en noviembre ni diciembre de 2026 en es.json: hay que traducir el mes a mano.')
    old = int(m.group(1))
    old_month = 11 if m.group(2) == 'noviembre' else 12
    month = month or old_month
    if not 1 <= day <= MAXDAY[month]:
        sys.exit('Dia fuera de rango para el mes %d (1-%d).' % (month, MAXDAY[month]))
    print('fecha actual %d/%d -> %d/%d' % (old, old_month, day, month))
    changed = 0
    shown = {}

    def sub_json(code):
        def fn(raw):
            out = []
            for line in raw.split('\n'):
                if any(line.lstrip().startswith('"%s":' % k) for k in KEYS):
                    o, n = (str(old), str(day)) if code != 'bn' else (str(old).translate(BN), str(day).translate(BN))
                    key, _, val = line.partition(': ')
                    # El mes se enmascara antes de tocar el dia (en ja/ko «11月» no es el dia 11).
                    hits = [(a, b) for a, b in zip(MONTHS[old_month][code], MONTHS[month][code]) if val.count(a) == 1]
                    assert len(hits) == 1, (code, line)
                    val = val.replace(hits[0][0], '\0')
                    rx = r'(?<![\d' + BN_DIGITS + r'])' + o + r'(?![\d' + BN_DIGITS + r'])'
                    assert len(re.findall(rx, val)) == 1, (code, line)
                    val = re.sub(rx, n, val).replace('\0', hits[0][1])
                    line = key + ': ' + val
                    shown.setdefault(code, []).append(val.strip().rstrip(','))
                out.append(line)
            return '\n'.join(out)
        return fn

    for fn_ in sorted(os.listdir(os.path.join(ROOT, 'i18n'))):
        code, ext = os.path.splitext(fn_)
        if ext != '.json' or code in ('locales', 'seo_store_map'):
            continue
        changed += rw(os.path.join(ROOT, 'i18n', fn_), sub_json(code), dry)

    def fn_html(raw):
        raw = raw.replace('%d de %s de 2026' % (old, MONTHS[old_month]['es'][0]),
                          '%d de %s de 2026' % (day, MONTHS[month]['es'][0]))
        raw = raw.replace('%s %d, 2026' % (MONTHS[old_month]['en'][0], old),
                          '%s %d, 2026' % (MONTHS[month]['en'][0], day))
        # JSON-LD de la pagina: la misma fecha (antes se quedaba en 2026-11-01)
        return re.sub(r'"dateModified": "2026-\d{2}-\d{2}"', '"dateModified": "2026-%02d-%02d"' % (month, day), raw)
    rw(os.path.join(ROOT, 'privacidad.html'), fn_html, dry)
    if dry:
        for code in sorted(shown):
            for v in shown[code]:
                print('%-6s %s' % (code, re.sub(r'<[^>]+>', '', v)[-60:]))
        print('SECO: no se ha escrito nada (%d ficheros i18n cambiarian)' % changed)
        return
    print('ficheros i18n modificados: %d; privacidad.html actualizado' % changed)
    if '--build' in sys.argv:
        d = os.path.join(ROOT, 'tools', 'i18n')
        for s in ('build.py', 'build_blog.py', 'build.py'):
            subprocess.check_call([sys.executable, s], cwd=d)
    else:
        print('Falta reconstruir: cd tools/i18n && python build.py && python build_blog.py && python build.py')


if __name__ == '__main__':
    main()
