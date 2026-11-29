#!/usr/bin/env python3
"""Piezas comunes de las paginas de contenido nuevas (guias, prensa, entradas nuevas del blog).

No es un script: lo importan build_guides.py y build_blog.py. Reutiliza build.py (variables de cabecera/pie,
selector de idioma, capturas, render) igual que build_blog.py.
"""
import datetime
import html
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build as B  # noqa: E402

ROOT = B.ROOT
GUIDES_DIR = os.path.join(ROOT, 'i18n', 'guides')
CRLF, LF = '\r\n', '\n'


def read_text(path):
    with open(path, encoding='utf-8', newline='') as f:
        return f.read()


def write_if_changed(path, text):
    """Escribe en LF solo si cambia (compara sin CRLF). Devuelve True si cambio."""
    prev = read_text(path).replace(CRLF, LF) if os.path.exists(path) else None
    if prev == text:
        return False
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline=LF) as f:
        f.write(text)
    return True


def esc(s):
    """Texto plano (de JSON) -> valor seguro para atributo / <title>."""
    return html.escape(s, quote=True)


def load_cfg():
    cfg = B.load_json(os.path.join(ROOT, 'i18n', 'locales.json'))
    cfg['locales'] = [l for l in cfg['locales'] if os.path.exists(os.path.join(ROOT, 'i18n', l['code'] + '.json'))]
    return cfg


def extra_path(cfg, kind, code):
    """Carpeta (con / final) del indice de `kind` (guides|press) en ese idioma, o None si no existe."""
    return cfg.get('extra_pages', {}).get(kind, {}).get(code)


# ---------------------------------------------------------------- guias (datos)
def guide_codes():
    out = []
    if os.path.isdir(GUIDES_DIR):
        for f in sorted(os.listdir(GUIDES_DIR)):
            if f.endswith('.json') and not f.startswith('_'):
                out.append(f[:-5])
    return out


def load_guides():
    """{codigo: datos} de i18n/guides/<codigo>.json."""
    return {c: B.load_json(os.path.join(GUIDES_DIR, c + '.json')) for c in guide_codes()}


def guide_by_id(data):
    return {g['id']: g for g in data.get('guides', [])}


def guide_has_content(data, gid):
    g = guide_by_id(data).get(gid)
    return bool(g and g.get('blocks'))


def guide_path(cfg, data_by_code, code, gid):
    """Ruta (desde la raiz del sitio, con /) del indice (gid=None) o de la guia en ese idioma."""
    base = extra_path(cfg, 'guides', code)
    if gid is None:
        return base
    return base + guide_by_id(data_by_code[code])[gid]['slug'] + '/'


# ---------------------------------------------------------------- variables de pagina
def chrome_vars(cfg, loc, avail, base, targets, strings_common, where, errors, blog_path, current=''):
    """Variables que necesitan la cabecera, el pie y el <head> de una pagina nueva que vive en `base`
    (carpeta desde la raiz, con /). `targets` {codigo: ruta}: idiomas en los que existe esa pagina
    (alimenta hreflang y selector de idioma). Mismo calculo que build_blog.render_page."""
    page = {'dir': base}
    loc2 = dict(loc, path='/', blog=blog_path)
    v = B.build_vars(cfg, loc2, 'content', page, [dict(o, path='/') for o in avail])
    here = base.rstrip('/')
    prefix = loc['path'].lstrip('/')
    v['home'] = B.rel(here, prefix)
    v['link_1999'] = B.rel(here, prefix + 'lecturameter-1999/')
    for k, p in loc['features'].items():
        v['link_feat_' + k] = B.rel(here, p)
    for lk, lp in cfg.get('legal_pages', {}).items():
        v['link_' + lk] = B.rel(here, lp['original'] if loc.get('legal_original') else prefix + lp['dir'])
    v['link_blog'] = B.rel(here, blog_path)
    v.update(B.nav_vars(cfg, loc, strings_common, here, False, current))
    v['page_url'] = cfg['site_url'] + base
    v['code'] = loc['code']
    v['head_redirect'] = ''
    v['og_locale_alternates'] = ''.join(
        '    <meta property="og:locale:alternate" content="%s">\n' % o['og_locale'] for o in avail if o['code'] != loc['code'])
    lines = ['    <link rel="alternate" hreflang="%s" href="%s">\n' % (o['hreflang'], cfg['site_url'] + targets[o['code']])
             for o in avail if o['code'] in targets]
    xd = targets.get('en') or targets[loc['code']]
    lines.append('    <link rel="alternate" hreflang="x-default" href="%s">\n' % (cfg['site_url'] + xd))
    v['hreflang_links'] = ''.join(lines)
    v.update(B.release_vars(cfg, strings_common, where, errors, loc))
    if not v['show_roadmap'] and v.get('has_roadmap'):
        v['show_roadmap'] = '1'
    v['__loc'] = loc
    v['__shot'] = B.make_shot_resolver(cfg, loc, errors, where)
    v['ios_live'] = '1' if cfg.get('ios_live') else ''
    v['ios_url'] = cfg['app_store_url'] if cfg.get('ios_live') else cfg['testflight_url']
    v['testflight_1999_url'] = cfg['testflight_1999_url']
    v['lm_i18n_json'] = B.js_payload(strings_common, bool(cfg.get('ios_live')))
    v['lang_picker'] = B.lang_picker(loc, page, [o for o in avail if o['code'] in targets], strings_common, ' ' * 12,
                                     targets={c: p for c, p in targets.items()})
    return v


def ld_json(obj):
    """JSON-LD dentro de <script type="application/ld+json"> (seguro frente a </script>)."""
    raw = json.dumps(obj, ensure_ascii=False, indent=2)
    raw = raw.replace('</', '<\\/').replace('{{', '{ {')
    return '    <script type="application/ld+json">\n' + raw + '\n    </script>\n'


def page_head_vars(title, description, og_description, site_title, og_type='article'):
    """Textos planos -> variables del parcial content_head."""
    return {
        'page_title': esc(title),
        'doc_title': esc(title) + ' &middot; ' + esc(site_title),
        'page_description': esc(description),
        'og_description': esc(og_description or description),
        'og_type': og_type,
    }


# ---------------------------------------------------------------- sitemap
def update_sitemap_block(cfg, marker, entries, changed_files):
    """Reescribe el bloque `<!-- marker:start -->...<!-- marker:end -->` de sitemap.xml.
    entries: [{'url','path','alts':[(hreflang,url)],'xdefault','priority','changefreq'}].
    Conserva el lastmod anterior de cada URL si su fichero no ha cambiado."""
    path = os.path.join(ROOT, 'sitemap.xml')
    text = read_text(path).replace(CRLF, LF)
    start, end = '  <!-- %s:start -->\n' % marker, '  <!-- %s:end -->\n' % marker
    old = {}
    i = text.find(start)
    if i >= 0:
        j = text.index(end, i) + len(end)
        for m in re.finditer(r'  <url>\n.*?\n  </url>\n', text[i:j], re.S):
            old[re.search(r'<loc>(.*?)</loc>', m.group(0)).group(1)] = m.group(0)
        text = text[:i] + text[j:]
    today = datetime.date.today().isoformat()
    out = ''
    for e in entries:
        lm = today
        if e['path'] not in changed_files and e['url'] in old:
            mm = re.search(r'<lastmod>(.*?)</lastmod>', old[e['url']])
            lm = mm.group(1) if mm else today
        alts = ''.join('    <xhtml:link rel="alternate" hreflang="%s" href="%s" />\n' % a for a in e['alts'])
        alts += '    <xhtml:link rel="alternate" hreflang="x-default" href="%s" />\n' % e['xdefault']
        out += ('  <url>\n    <loc>%s</loc>\n%s    <lastmod>%s</lastmod>\n    <changefreq>%s</changefreq>\n'
                '    <priority>%s</priority>\n  </url>\n') % (e['url'], alts, lm, e['changefreq'], e['priority'])
    block = start + out + end if out else ''
    if block:
        # antes del bloque del blog (si existe), para que el orden no dependa de que generador corrio el ultimo
        k = text.find('  <!-- blog-i18n:start')
        k = k if k >= 0 else text.index('</urlset>')
        text = text[:k] + block + text[k:]
    if text != read_text(path).replace(CRLF, LF):
        with open(path, 'w', encoding='utf-8', newline=LF) as f:
            f.write(text)
        return True
    return False
