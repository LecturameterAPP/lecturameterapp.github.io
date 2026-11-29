#!/usr/bin/env python3
"""Generador de las guias (/guides/, /es/guias/) y de la pagina de prensa (/press/, /es/prensa/).

Uso:
    python tools/i18n/build_guides.py

Solo libreria estandar. Reutiliza build.py (cabecera, pie, selector de idioma, capturas) y build_blog.py (rutas del
blog) como hace build_blog.py. Ver tools/i18n/guides/README_guias.md.

Guias:   i18n/guides/<codigo>.json  ->  src/templates/guides-index.html + guide.html
         Un JSON por idioma (por ahora en, es). `en.json` es la fuente: lista las 32 guias (id, categoria, orden);
         los demas idiomas deben traer los mismos ids. Una guia con "blocks" se publica; sin "blocks" sale en el
         indice sin enlace y con la etiqueta «Proximamente».
Prensa:  i18n/press/<codigo>.json  ->  src/templates/press.html  (claves planas, mismas que en.json)
Rutas:   `extra_pages` en i18n/locales.json (tambien alimenta los enlaces del pie).
"""
import os
import sys
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build as B  # noqa: E402
import blocks as BK  # noqa: E402
import build_blog as BB  # noqa: E402
import content_pages as CP  # noqa: E402

ROOT = B.ROOT
PRESS_DIR = os.path.join(ROOT, 'i18n', 'press')
ZIP_REL = 'press/lecturameter-press-kit.zip'
UI_KEYS = ('site_title', 'eyebrow', 'platforms', 'index_title', 'index_description', 'index_og_description', 'h1', 'tagline',
           'search_label', 'search_placeholder', 'no_results', 'soon', 'all_guides', 'on_this_page', 'related',
           'cta_title', 'cta_text')
SITEMAP_MARKER = 'guides-i18n'


def fold(s):
    t = unicodedata.normalize('NFD', s.lower())
    return ''.join(c for c in t if not unicodedata.combining(c))


def read_template(name):
    return CP.read_text(os.path.join(ROOT, 'src', 'templates', name)).replace(CP.CRLF, CP.LF)


# ---------------------------------------------------------------- validacion
def check_guides(data, errors):
    en = data.get('en')
    if not en:
        errors.append('guides: falta i18n/guides/en.json (fuente)')
        return
    en_ids = [g['id'] for g in en['guides']]
    cats = [c['id'] for c in en['categories']]
    for g in en['guides']:
        if g['category'] not in cats:
            errors.append('guides/en: %s con categoria desconocida %s' % (g['id'], g['category']))
    for code, d in data.items():
        w = 'guides/' + code
        for k in UI_KEYS:
            if not str(d.get('ui', {}).get(k, '')).strip():
                errors.append('%s: falta ui.%s' % (w, k))
        if [c['id'] for c in d['categories']] != cats:
            errors.append('%s: categorias distintas a las de en (mismo orden e ids)' % w)
        ids = [g['id'] for g in d['guides']]
        for i in en_ids:
            if i not in ids:
                errors.append('%s: falta la guia %s' % (w, i))
        for i in ids:
            if i not in en_ids:
                errors.append('%s: guia desconocida %s (no esta en en.json)' % (w, i))
        slugs = [g['slug'] for g in d['guides']]
        if len(set(slugs)) != len(slugs):
            errors.append('%s: slugs repetidos' % w)
        for g in d['guides']:
            for k in ('slug', 'title', 'summary', 'keywords', 'category'):
                if not str(g.get(k, '')).strip():
                    errors.append('%s: %s sin "%s"' % (w, g['id'], k))
            if g.get('blocks') and not str(g.get('intro', '')).strip():
                errors.append('%s: %s tiene bloques pero no "intro"' % (w, g['id']))
            en_g = CP.guide_by_id(en).get(g['id'])
            if en_g and g.get('category') != en_g['category']:
                errors.append('%s: %s con categoria distinta a la de en' % (w, g['id']))


# ---------------------------------------------------------------- guias
def render_index(cfg, by_code, data, code, strings_common, errors, blog_path):
    loc = by_code[code]
    d = data[code]
    ui = d['ui']
    where = '%s/guides-index' % code
    base = CP.guide_path(cfg, data, code, None)
    targets = {c: CP.guide_path(cfg, data, c, None) for c in data if c in by_code}
    avail = [by_code[c] for c in data if c in by_code]
    v = CP.chrome_vars(cfg, loc, avail, base, targets, strings_common, where, errors, blog_path)
    v.update(CP.page_head_vars(ui['index_title'], ui['index_description'], ui['index_og_description'], ui['site_title'],
                               'website'))
    v['head_extra'] = ''
    v['guides_eyebrow'] = ui['eyebrow']
    v['guides_platforms'] = ui['platforms']
    v['guides_h1'] = ui['h1']
    v['guides_tagline'] = ui['tagline']
    v['guides_search_label'] = CP.esc(ui['search_label'])
    v['guides_search_placeholder'] = CP.esc(ui['search_placeholder'])
    v['guides_no_results'] = ui['no_results']
    by_cat = {}
    for g in d['guides']:
        by_cat.setdefault(g['category'], []).append(g)
    # el orden (categorias y guias) lo manda en.json
    en = data['en']
    here = base.rstrip('/')
    out = []
    for c in en['categories']:
        title = [x['title'] for x in d['categories'] if x['id'] == c['id']][0]
        order = [g['id'] for g in en['guides'] if g['category'] == c['id']]
        items = []
        for gid in order:
            g = CP.guide_by_id(d)[gid]
            hay = CP.esc(fold(' '.join((g['title'], g['summary'], g['keywords']))))
            t, s = g['title'], g['summary']
            if g.get('blocks'):
                href = B.rel(here, CP.guide_path(cfg, data, code, gid))
                items.append('            <li class="gx-item" data-search="%s"><a class="gx-link" href="%s">'
                             '<span class="gx-item-title">%s</span><span class="gx-item-sum">%s</span></a></li>' % (
                                 hay, href, CP.esc(t), CP.esc(s)))
            else:
                items.append('            <li class="gx-item" data-search="%s"><div class="gx-soon">'
                             '<span class="gx-item-title">%s</span><span class="gx-item-sum">%s</span>'
                             '<span class="gx-badge">%s</span></div></li>' % (hay, CP.esc(t), CP.esc(s), CP.esc(ui['soon'])))
        out.append('        <section class="gx-cat" id="cat-%s">\n            <h2>%s</h2>\n            <ul class="gx-list">\n%s\n'
                   '            </ul>\n        </section>' % (c['id'], CP.esc(title), '\n'.join(items)))
    v['guides_categories'] = '\n'.join(out)
    return B.render(read_template('guides-index.html'), v, strings_common, where, errors)


def render_guide(cfg, by_code, data, code, gid, strings_common, errors, blog_path):
    loc = by_code[code]
    d = data[code]
    ui = d['ui']
    g = CP.guide_by_id(d)[gid]
    where = '%s/guides/%s' % (code, gid)
    base = CP.guide_path(cfg, data, code, gid)
    targets = {c: CP.guide_path(cfg, data, c, gid) for c in data if c in by_code and CP.guide_has_content(data[c], gid)}
    avail = [by_code[c] for c in targets]
    v = CP.chrome_vars(cfg, loc, avail, base, targets, strings_common, where, errors, blog_path)
    v.update(CP.page_head_vars(g['title'], g['summary'], g['summary'], ui['site_title']))
    here = base.rstrip('/')
    ctx = {'resolve': BB.make_resolver(cfg, by_code, code, here, data), 'warn': B.WARNINGS.append,
           'related_title': ui['related']}
    body = BK.render_body(g['blocks'], ctx, where, errors)
    cat = [c['title'] for c in d['categories'] if c['id'] == g['category']][0]
    v['guides_index'] = B.rel(here, CP.guide_path(cfg, data, code, None))
    v['guides_all'] = ui['all_guides']
    v['guides_platforms'] = ui['platforms']
    v['guide_category'] = CP.esc(cat)
    v['guide_intro'] = g['intro']
    v['guide_body'] = body.html
    v['guide_related'] = body.related_html
    if len(body.toc) >= 2:
        v['guide_toc'] = ('<section class="band" style="padding-bottom:0;">\n<div class="container gx-container">\n'
                          '<nav class="gx-toc" aria-label="%s"><h2>%s</h2>\n<ul>\n%s\n</ul></nav>\n</div>\n</section>' % (
                              CP.esc(ui['on_this_page']), ui['on_this_page'],
                              '\n'.join('<li><a href="#%s">%s</a></li>' % (i, t) for i, t in body.toc)))
    else:
        v['guide_toc'] = ''
    v['guide_cta_title'] = ui['cta_title']
    v['guide_cta_text'] = ui['cta_text']
    v['head_extra'] = CP.ld_json({
        '@context': 'https://schema.org', '@type': 'TechArticle',
        'headline': g['title'], 'description': g['summary'], 'inLanguage': code, 'mainEntityOfPage': v['page_url'],
        'author': {'@type': 'Organization', 'name': 'Lecturameter'},
        'publisher': {'@type': 'Organization', 'name': 'Lecturameter',
                      'logo': {'@type': 'ImageObject', 'url': cfg['site_url'] + 'ic_launcher_pro.png'}}})
    return B.render(read_template('guide.html'), v, strings_common, where, errors)


# ---------------------------------------------------------------- prensa
def press_codes():
    if not os.path.isdir(PRESS_DIR):
        return []
    return [f[:-5] for f in sorted(os.listdir(PRESS_DIR)) if f.endswith('.json') and not f.startswith('_')]


def zip_size_label(code):
    p = os.path.join(ROOT, *ZIP_REL.split('/'))
    if not os.path.exists(p):
        return '?'
    mb = os.path.getsize(p) / (1024 * 1024)
    s = '%.1f MB' % mb
    return s.replace('.', ',') if code == 'es' else s


def render_press(cfg, by_code, pdata, code, strings_common, errors, blog_path):
    loc = by_code[code]
    s = pdata[code]
    where = '%s/press' % code
    base = CP.extra_path(cfg, 'press', code)
    targets = {c: CP.extra_path(cfg, 'press', c) for c in pdata if c in by_code}
    avail = [by_code[c] for c in pdata if c in by_code]
    v = CP.chrome_vars(cfg, loc, avail, base, targets, strings_common, where, errors, blog_path)
    v.update(CP.page_head_vars(s['press.title'], s['press.description'], s['press.og_description'], s['press.site_title'],
                               'website'))
    v['head_extra'] = ''
    here = base.rstrip('/')
    v['press_zip_href'] = B.rel(here, ZIP_REL).rstrip('/')
    v['press_kit_meta'] = s['press.kit.meta'].replace('{size}', zip_size_label(code))
    v['press_facts_html'] = '\n'.join('                <tr><th scope="row">%s</th><td>%s</td></tr>' % (f['label'], f['value'])
                                      for f in s['press.facts'])
    v['press_desc_long_html'] = '\n'.join('<p>%s</p>' % p for p in s['press.desc.long.text'])
    v['press_author_html'] = '\n'.join('        <p>%s</p>' % p for p in s['press.author.text'])
    v['press_contents_html'] = '\n'.join('            <li>%s</li>' % p for p in s['press.use.contents'])
    strings = dict(strings_common)
    strings.update({k: x for k, x in s.items() if isinstance(x, str)})
    return B.render(read_template('press.html'), v, strings, where, errors)


def check_press(pdata, errors):
    en = pdata.get('en')
    if not en:
        errors.append('press: falta i18n/press/en.json (fuente)')
        return
    for code, d in pdata.items():
        for k in en:
            if k not in d:
                errors.append('press/%s: falta la clave %s' % (code, k))
        for k in d:
            if k not in en:
                errors.append('press/%s: clave desconocida %s' % (code, k))


# ---------------------------------------------------------------- main
def main():
    cfg = CP.load_cfg()
    by_code = {l['code']: l for l in cfg['locales']}
    data = CP.load_guides()
    pdata = {c: B.load_json(os.path.join(PRESS_DIR, c + '.json')) for c in press_codes()}
    errors = []
    check_guides(data, errors)
    check_press(pdata, errors)
    for c in list(data) + list(pdata):
        if c not in by_code:
            errors.append('idioma %s sin i18n/%s.json o fuera de locales.json' % (c, c))
        elif CP.extra_path(cfg, 'guides', c) is None and c in data:
            errors.append('extra_pages.guides no tiene ruta para %s' % c)
    if errors:
        for e in sorted(set(errors)):
            print('ERROR:', e, file=sys.stderr)
        sys.exit(1)
    written = []   # (ruta relativa, html)
    for code in data:
        sc = B.load_json(os.path.join(ROOT, 'i18n', code + '.json'))
        bp = BB.target(by_code[code], None)
        written.append((CP.guide_path(cfg, data, code, None) + 'index.html',
                        render_index(cfg, by_code, data, code, sc, errors, bp)))
        for g in data[code]['guides']:
            if g.get('blocks'):
                written.append((CP.guide_path(cfg, data, code, g['id']) + 'index.html',
                                render_guide(cfg, by_code, data, code, g['id'], sc, errors, bp)))
    for code in pdata:
        sc = B.load_json(os.path.join(ROOT, 'i18n', code + '.json'))
        written.append((CP.extra_path(cfg, 'press', code) + 'index.html',
                        render_press(cfg, by_code, pdata, code, sc, errors, BB.target(by_code[code], None))))
    if errors:
        for e in sorted(set(errors)):
            print('ERROR:', e, file=sys.stderr)
        sys.exit(1)
    changed = set()
    for rel_path, text in written:
        p = os.path.join(ROOT, *rel_path.split('/'))
        did = CP.write_if_changed(p, text)
        if did:
            changed.add(p)
        print('updated' if did else 'ok     ', rel_path)
    # sitemap: indice + guias publicadas (por idioma) y prensa
    site = cfg['site_url']
    entries = []

    def entry(urls, rel_by_code, prio, freq):
        for c, rp in rel_by_code.items():
            entries.append({'url': site + rp, 'path': os.path.join(ROOT, *(rp + 'index.html').split('/')),
                            'alts': [(by_code[x]['hreflang'], site + p) for x, p in rel_by_code.items()],
                            'xdefault': site + (rel_by_code.get('en') or rp), 'priority': prio, 'changefreq': freq})
    entry(None, {c: CP.guide_path(cfg, data, c, None) for c in data}, '0.7', 'monthly')
    for g in data['en']['guides']:
        gid = g['id']
        m = {c: CP.guide_path(cfg, data, c, gid) for c in data if CP.guide_has_content(data[c], gid)}
        if m:
            entry(None, m, '0.6', 'monthly')
    if pdata:
        entry(None, {c: CP.extra_path(cfg, 'press', c) for c in pdata}, '0.5', 'monthly')
    if CP.update_sitemap_block(cfg, SITEMAP_MARKER, entries, changed):
        print('updated sitemap.xml')
    for w in sorted(set(B.WARNINGS)):
        print('WARNING:', w, file=sys.stderr)


if __name__ == '__main__':
    try:
        main()
    except B.BuildError as e:
        print('ERROR:', e, file=sys.stderr)
        sys.exit(1)
