#!/usr/bin/env python3
"""Generador del blog traducido: src/templates/blog-*.html + i18n/blog/<code>.json -> /<code>/blog/...

Uso:
    python tools/i18n/build_blog.py                 # todos los idiomas con i18n/blog/<code>.json
    python tools/i18n/build_blog.py --code de       # solo uno
    python tools/i18n/build_blog.py --code de --src i18n/blog/_pilot_de.json --out /tmp/blogtest
                                                    # prueba: otro JSON, otro directorio, sin tocar sitemap ni en/es

Solo libreria estandar. Reutiliza build.py (variables, selector de idioma, render).
`en` y `es` se generan igual que el resto (`es/` con slugs en espanol, ver SLUG_ES);
`i18n/blog/en.json` es la fuente de claves. Ver tools/i18n/blog/README_traduccion.md.
"""
import argparse
import datetime
import html
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build as B  # noqa: E402
import blocks as BK  # noqa: E402
import content_pages as CP  # noqa: E402

ROOT = B.ROOT
BLOG_DIR = os.path.join(ROOT, 'i18n', 'blog')
SLUGS = ['lecturameter-1999', 'how-fast-do-i-really-read', 'fantasy-vs-manga-reading-pace',
         'reading-time-vs-pages', 'export-goodreads-library', 'how-events-were-born']
ALIAS = {'how-fast-do-i-really-read': 'hfr', 'fantasy-vs-manga-reading-pace': 'fvm', 'reading-time-vs-pages': 'rtp',
         'export-goodreads-library': 'egl', 'lecturameter-1999': 'l99', 'how-events-were-born': 'evt'}
SLUG_ES = {'how-fast-do-i-really-read': 'a-que-velocidad-leo-de-verdad',
           'export-goodreads-library': 'exportar-biblioteca-goodreads',
           'fantasy-vs-manga-reading-pace': 'fantasia-frente-a-manga-ritmo-lectura',
           'reading-time-vs-pages': 'tiempo-de-lectura-o-paginas',
           'lecturameter-1999': 'lecturameter-1999',
           'how-events-were-born': 'como-nacen-los-eventos'}
HAND_MADE = ()  # en y es se generan como el resto (antes eran a mano)
POSTS_DIR = os.path.join(ROOT, 'i18n', 'blog_posts')
# Entradas nuevas dirigidas por datos (i18n/blog_posts/<code>.json, bloques JSON; ver tools/i18n/blog/README_posts.md).
# Existen solo en los idiomas que tengan su JSON (por ahora en y es); el resto del blog no las lista ni las enlaza.
POST_DATA = {}      # codigo -> {alias: entrada}
NEW_BY_SLUG = {}    # slug en ingles -> {'alias': a, 'slugs': {codigo: slug}}
NEW_ALIAS = {}      # alias -> slug en ingles


def load_new_posts():
    POST_DATA.clear()
    NEW_BY_SLUG.clear()
    NEW_ALIAS.clear()
    if not os.path.isdir(POSTS_DIR):
        return
    for f in sorted(os.listdir(POSTS_DIR)):
        if f.endswith('.json') and not f.startswith('_'):
            POST_DATA[f[:-5]] = B.load_json(os.path.join(POSTS_DIR, f)).get('posts', {})
    for alias, post in POST_DATA.get('en', {}).items():
        NEW_ALIAS[alias] = post['slug']
        NEW_BY_SLUG[post['slug']] = {'alias': alias, 'slugs': {
            c: d[alias]['slug'] for c, d in POST_DATA.items() if alias in d}}


def new_posts_for(code):
    """[(slug_en, alias)] de las entradas nuevas que existen en ese idioma, la mas reciente primero."""
    items = [(s, i['alias']) for s, i in NEW_BY_SLUG.items() if code in i['slugs']]
    items.sort(key=lambda x: POST_DATA[code][x[1]].get('date', ''), reverse=True)
    return items


def has_post(code, slug):
    return slug is None or slug not in NEW_BY_SLUG or code in NEW_BY_SLUG[slug]['slugs']


MK_START = '<!-- blog-i18n:start -->'
MK_END = '<!-- blog-i18n:end -->'
CRLF, LF = '\r\n', '\n'


def target(loc, slug):
    """Ruta (desde la raiz del sitio, con / final) del indice (slug=None) o del articulo en ese idioma."""
    if loc['code'] == 'en':
        base = 'blog/'
    elif loc['code'] == 'es':
        base = 'es/blog/'
    else:
        base = loc['path'].lstrip('/') + 'blog/'
    if slug is None:
        return base
    if slug in NEW_BY_SLUG:
        return base + NEW_BY_SLUG[slug]['slugs'][loc['code']] + '/'
    return base + (SLUG_ES[slug] if loc['code'] == 'es' else slug) + '/'


def generated_codes():
    out = []
    if os.path.isdir(BLOG_DIR):
        for f in sorted(os.listdir(BLOG_DIR)):
            if f.endswith('.json') and not f.startswith('_'):
                c = f[:-5]
                if c not in HAND_MADE:
                    out.append(c)
    return out


def read_text(path):
    with open(path, encoding='utf-8', newline='') as f:
        return f.read()


def write_if_changed(path, text):
    """Escribe en LF solo si cambia. Devuelve True si cambio."""
    prev = read_text(path).replace(CRLF, LF) if os.path.exists(path) else None
    if prev == text:
        return False
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline=LF) as f:
        f.write(text)
    return True


def check_keys(code, en, strings, where, errors):
    miss = [k for k in en if k not in strings]
    extra = [k for k in strings if k not in en]
    empty = [k for k in en if k in strings and not str(strings[k]).strip()]
    for k in miss:
        errors.append('%s: falta la clave %s' % (where, k))
    for k in extra:
        errors.append('%s: clave desconocida %s' % (where, k))
    for k in empty:
        errors.append('%s: clave vacia %s' % (where, k))


def render_page(cfg, loc, avail, tpl_name, slug, strings_common, strings_blog, errors):
    """HTML de una pagina del blog (slug=None -> indice) para el idioma `loc`."""
    strings = dict(strings_common)
    strings.update(strings_blog)
    where = '%s/%s' % (loc['code'], tpl_name)
    base = target(loc, slug)
    # build_vars calcula page_dir(loc, page) = loc.path + page.dir; con path='/' page.dir es la ruta completa
    page = {'dir': base}
    loc2 = dict(loc, path='/', blog=target(loc, None))
    v = B.build_vars(cfg, loc2, 'blog', page, [dict(o, path='/') for o in avail])
    # rutas dependientes del idioma real
    here = base.rstrip('/')
    prefix = loc['path'].lstrip('/')
    v['home'] = B.rel(here, prefix)
    v['link_1999'] = B.rel(here, prefix + 'lecturameter-1999/')
    for k, p in loc['features'].items():
        v['link_feat_' + k] = B.rel(here, p)
    for lk, lp in cfg.get('legal_pages', {}).items():
        v['link_' + lk] = B.rel(here, lp['original'] if loc.get('legal_original') else prefix + lp['dir'])
    v['link_blog'] = B.rel(here, target(loc, None))
    v.update(B.nav_vars(cfg, loc, strings_common, here, False, 'blog'))
    for s_, a_ in ALIAS.items():
        v['post_' + a_] = B.rel(here, target(loc, s_))
    v['shot_lang'] = 'es' if loc['code'] == 'es' else 'en'
    # Asistente de importacion: capturas 3.9 del idioma de la pagina -> las 3.9 en en -> las antiguas de la raiz (es/en).
    def _imp(c, key):
        a = os.path.join(ROOT, *('capturas/3.9/%s/importar_%s_claro.jpg' % (c, key)).split('/'))
        return os.path.exists(a) and os.path.exists(a.replace('_claro.jpg', '_oscuro.jpg'))
    for key, old in (('bienvenida', 'welcome'), ('asistente', 'wizard')):
        src = [c for c in (loc['code'], 'en') if _imp(c, key)]
        for th_new, th_old in (('claro', 'light'), ('oscuro', 'dark')):
            v['imp_%s_%s' % (old, th_old)] = ('capturas/3.9/%s/importar_%s_%s.jpg' % (src[0], key, th_new) if src
                                              else 'import_%s_%s_%s.jpg' % (old, v['shot_lang'], th_old))
    v['page_url'] = cfg['site_url'] + base
    v['code'] = loc['code']
    v['new_post_cards'] = new_post_cards(loc, here)
    v['head_redirect'] = ''
    v['og_locale_alternates'] = ''.join(
        '    <meta property="og:locale:alternate" content="%s">\n' % o['og_locale'] for o in avail if o['code'] != loc['code'])
    lines = ['    <link rel="alternate" hreflang="%s" href="%s">\n' % (o['hreflang'], cfg['site_url'] + target(o, slug))
             for o in avail]
    lines.append('    <link rel="alternate" hreflang="x-default" href="%s">\n' % (cfg['site_url'] + target(
        [o for o in avail if o['code'] == 'en'][0], slug)))
    v['hreflang_links'] = ''.join(lines)
    v['blog_active'] = ' class="active"' if slug is None else ''
    if slug:
        a = ALIAS[slug]
        for n in ('title', 'description'):
            v['ld_' + n] = html.unescape(strings_blog['blog.%s.%s' % (a, n)])
    v.update(B.release_vars(cfg, strings_common, where, errors))
    if not v['show_roadmap'] and v.get('has_roadmap'):
        v['show_roadmap'] = '1'
    v['__loc'] = loc
    v['__shot'] = B.make_shot_resolver(cfg, loc, errors, where)
    v['ios_live'] = '1' if cfg.get('ios_live') else ''
    v['ios_url'] = cfg['app_store_url'] if cfg.get('ios_live') else cfg['testflight_url']
    v['testflight_1999_url'] = cfg['testflight_1999_url']
    v['lm_i18n_json'] = B.js_payload(strings_common, bool(cfg.get('ios_live')))
    targets = {o['code']: target(o, slug) for o in avail}
    v['lang_picker'] = B.lang_picker(loc, page, avail, strings_common, ' ' * 12, targets=targets)
    with open(os.path.join(ROOT, 'src', 'templates', tpl_name), encoding='utf-8', newline='') as f:
        tpl = f.read().replace(CRLF, LF)
    out = B.render(tpl, v, strings, where, errors)
    if loc['code'] == 'es':
        out = localize_numbers_es(out)
    return out


def new_post_cards(loc, here):
    """Tarjetas del indice para las entradas nuevas de ese idioma ('' si no tiene ninguna)."""
    out = ''
    for slug, alias in new_posts_for(loc['code']):
        p = POST_DATA[loc['code']][alias]
        out += ('            <a class="post-card" href="%s">\n                <h3>%s</h3>\n                <p>%s</p>\n'
                '                <span class="post-date">%s</span>\n            </a>\n') % (
            B.rel(here, target(loc, slug)), CP.esc(p['title']), CP.esc(p['description']), p['date'])
    return out


def post_info(by_code, code, alias):
    """{'path','title','text'} de una entrada (antigua o nueva) en ese idioma, o None si no existe en ese idioma.
    `path` es relativa a la raiz del sitio."""
    loc = by_code.get(code)
    if not loc:
        return None
    if alias in NEW_ALIAS:
        d = POST_DATA.get(code, {}).get(alias)
        if not d:
            return None
        return {'path': target(loc, NEW_ALIAS[alias]), 'title': CP.esc(d['title']), 'text': CP.esc(d['description'])}
    legacy = {a: s for s, a in ALIAS.items()}
    if alias in legacy and os.path.exists(os.path.join(BLOG_DIR, code + '.json')):
        sb = B.load_json(os.path.join(BLOG_DIR, code + '.json'))
        return {'path': target(loc, legacy[alias]), 'title': sb['blog.%s.title' % alias],
                'text': sb['blog.%s.description' % alias]}
    return None


def make_resolver(cfg, by_code, code, here, guides_data):
    """Resolvedor de los bloques `related` (post / guide) para una pagina en `here` (carpeta, sin / final)."""
    def resolve(kind, ident):
        if kind == 'post':
            i = post_info(by_code, code, ident)
            return {'href': B.rel(here, i['path']), 'title': i['title'], 'text': i['text']} if i else None
        if kind == 'guide':
            d = guides_data.get(code)
            if not d or not CP.guide_has_content(d, ident):
                return None
            g = CP.guide_by_id(d)[ident]
            return {'href': B.rel(here, CP.guide_path(cfg, guides_data, code, ident)),
                    'title': CP.esc(g['title']), 'text': CP.esc(g['summary'])}
        return None
    return resolve


def render_new_post(cfg, by_code, loc, avail, slug, strings_common, strings_blog, errors, guides_data):
    """HTML de una entrada nueva (bloques JSON) en el idioma `loc`."""
    code = loc['code']
    alias = NEW_BY_SLUG[slug]['alias']
    post = POST_DATA[code][alias]
    where = '%s/blog_posts/%s' % (code, alias)
    base = target(loc, slug)
    targets = {c: target(by_code[c], slug) for c in NEW_BY_SLUG[slug]['slugs'] if c in by_code}
    avail_p = [o for o in avail if o['code'] in targets]
    v = CP.chrome_vars(cfg, loc, avail_p, base, targets, strings_common, where, errors, target(loc, None), 'blog')
    v.update(CP.page_head_vars(post['title'], post['description'], post.get('og_description'),
                               strings_blog['blog.common.site_title']))
    here = base.rstrip('/')
    ctx = {'resolve': make_resolver(cfg, by_code, code, here, guides_data), 'warn': B.WARNINGS.append,
           'related_title': strings_blog['blog.common.keep_reading'].rstrip(':')}
    body = BK.render_body(post['blocks'], ctx, where, errors, allowed=('p', 'h2', 'h3', 'list', 'table', 'callout',
                                                                       'figure', 'steps', 'related'))
    v['post_body'] = body.html
    v['post_related'] = body.related_html
    v['post_date'] = post['date']
    v['post_tagline'] = post['tagline']
    v['head_extra'] = CP.ld_json({
        '@context': 'https://schema.org', '@type': 'BlogPosting',
        'headline': html.unescape(post['title']), 'description': html.unescape(post['description']),
        'inLanguage': code, 'datePublished': post['date'],
        'author': {'@type': 'Organization', 'name': 'Lecturameter'},
        'image': cfg['site_url'] + 'social_card.jpg?v=260807', 'mainEntityOfPage': v['page_url'],
        'publisher': {'@type': 'Organization', 'name': 'Lecturameter',
                      'logo': {'@type': 'ImageObject', 'url': cfg['site_url'] + 'ic_launcher_pro.png'}}})
    strings = dict(strings_common)
    strings.update(strings_blog)
    with open(os.path.join(ROOT, 'src', 'templates', 'blog-post.html'), encoding='utf-8', newline='') as f:
        tpl = f.read().replace(CRLF, LF)
    return B.render(tpl, v, strings, where, errors)


def check_new_posts(errors):
    """Las entradas de otros idiomas deben existir tambien en en (fuente de claves) y traer los campos obligatorios."""
    req = ('slug', 'date', 'title', 'description', 'tagline', 'blocks')
    for code, d in POST_DATA.items():
        for alias, p in d.items():
            if alias not in NEW_ALIAS:
                errors.append('blog_posts/%s: la entrada %s no existe en blog_posts/en.json' % (code, alias))
            for k in req:
                if not p.get(k):
                    errors.append('blog_posts/%s: %s sin "%s"' % (code, alias, k))
            if alias in POST_DATA.get('en', {}) and p.get('date') != POST_DATA['en'][alias].get('date'):
                errors.append('blog_posts/%s: %s con fecha distinta a la de en' % (code, alias))


def localize_numbers_es(text):
    """Cifras de las cajas de metricas en formato espanol (1,543 -> 1.543; 0.88 -> 0,88)."""
    def fix(m):
        val = m.group(2)
        if re.fullmatch(r'\d{1,3}(,\d{3})+', val):
            val = val.replace(',', '.')
        else:
            val = re.sub(r'(\d)\.(\d)', r'\1,\2', val)
        return m.group(1) + val + m.group(3)
    return re.sub(r'(<span class="metric-val[^"]*">)([^<]*)(</span>)', fix, text)


# ---------------------------------------------------------------- en/es: hreflang
def existing_pages():
    """(ruta del HTML, slug|None, codigo) de los blogs hechos a mano."""
    out = []
    for code in HAND_MADE:
        loc = {'code': code}
        out.append((os.path.join(ROOT, *(target(loc, None) + 'index.html').split('/')), None, code))
        for s in SLUGS:
            out.append((os.path.join(ROOT, *(target(loc, s) + 'index.html').split('/')), s, code))
    return out


def patch_existing_hreflang(cfg, new_locs, avail):
    """Anade (entre marcadores) los hreflang de los idiomas nuevos a los HTML en/es, sin tocar el contenido."""
    changed = []
    for path, slug, code in existing_pages():
        if not os.path.exists(path):
            continue
        raw = read_text(path)
        eol = CRLF if CRLF in raw else LF
        text = raw.replace(CRLF, LF)
        text = re.sub(r'    ' + re.escape(MK_START) + r'\n.*?    ' + re.escape(MK_END) + r'\n', '', text, flags=re.S)
        if new_locs:
            block = '    ' + MK_START + '\n' + ''.join(
                '    <link rel="alternate" hreflang="%s" href="%s">\n' % (o['hreflang'], cfg['site_url'] + target(o, slug))
                for o in new_locs) + '    ' + MK_END + '\n'
            m = re.search(r'^[ \t]*<link rel="alternate" hreflang="x-default"[^\n]*\n', text, re.M)
            if not m:
                print('WARNING: sin x-default en', os.path.relpath(path, ROOT), file=sys.stderr)
                continue
            text = text[:m.start()] + block + text[m.start():]
        out = text.replace(LF, eol)
        if out != raw:
            with open(path, 'w', encoding='utf-8', newline='') as f:
                f.write(out)
            changed.append(os.path.relpath(path, ROOT).replace(os.sep, '/'))
    return changed


# ---------------------------------------------------------------- sitemap
def update_sitemap(cfg, gen_locs, avail, changed_files):
    path = os.path.join(ROOT, 'sitemap.xml')
    text = read_text(path).replace(CRLF, LF)
    chunk_re = re.compile(r'  ' + re.escape('<!-- blog-i18n:start (build_blog.py) -->') + r'\n(.*?)  ' +
                          re.escape('<!-- blog-i18n:end -->') + r'\n', re.S)
    block_re = re.compile(r'  <url>\n.*?\n  </url>\n', re.S)
    old_chunk = chunk_re.search(text)
    old = {}
    site = cfg['site_url']
    all_slugs = [None] + SLUGS + list(NEW_BY_SLUG)
    blog_urls = set(site + target(o, sl) for sl in all_slugs for o in gen_locs if has_post(o['code'], sl))
    if old_chunk:
        keep = ''
        for m in block_re.finditer(old_chunk.group(1)):
            u0 = re.search(r'<loc>(.*?)</loc>', m.group(0)).group(1)
            if u0 in blog_urls:
                old[u0] = m.group(0)
            else:
                # entrada que NO es del blog (la escribio build.py): se conserva fuera del bloque generado;
                # si no, desaparecia con cada ejecucion de build_blog.py (el sitemap bajaba de ~800 a ~450 URL)
                keep += m.group(0)
        text = text[:old_chunk.start()] + keep + text[old_chunk.end():]
    today = datetime.date.today().isoformat()
    en_blocks = {}
    for m in block_re.finditer(text):
        en_blocks[re.search(r'<loc>(.*?)</loc>', m.group(0)).group(1)] = m.group(0)
    # entradas del blog en/es escritas antes a mano: pasan al bloque generado (conservan lastmod/changefreq/priority)
    for slug in [None] + SLUGS:
        for o in gen_locs:
            u = site + target(o, slug)
            if u in en_blocks and u not in old:
                old[u] = en_blocks[u]
                text = text.replace(en_blocks[u], '')
    text = re.sub(r'\n  <!-- Blog (?:indexes|posts EN|posts ES) -->\n', '\n', text)
    out = ''
    if gen_locs:
        for slug in all_slugs:
            en_loc = [o for o in avail if o['code'] == 'en'][0]
            ref = en_blocks.get(site + target(en_loc, slug), '') or old.get(site + target(en_loc, slug), '')
            alts = ''.join('    <xhtml:link rel="alternate" hreflang="%s" href="%s" />\n' % (
                o['hreflang'], site + target(o, slug)) for o in avail if has_post(o['code'], slug))
            alts += '    <xhtml:link rel="alternate" hreflang="x-default" href="%s" />\n' % (site + target(en_loc, slug))
            for o in gen_locs:
                if not has_post(o['code'], slug):
                    continue
                u = site + target(o, slug)
                prev = old.get(u, '')
                fpath = os.path.join(ROOT, *(target(o, slug) + 'index.html').split('/'))

                def field(name, dflt):
                    mm = re.search(r'<%s>(.*?)</%s>' % (name, name), prev) or re.search(
                        r'<%s>(.*?)</%s>' % (name, name), ref)
                    return mm.group(1) if mm else dflt
                lm = today if (fpath in changed_files or not prev) else field('lastmod', today)
                if prev and fpath not in changed_files:
                    mm = re.search(r'<lastmod>(.*?)</lastmod>', prev)
                    lm = mm.group(1) if mm else lm
                out += ('  <url>\n    <loc>%s</loc>\n%s    <lastmod>%s</lastmod>\n    <changefreq>%s</changefreq>\n'
                        '    <priority>%s</priority>\n  </url>\n') % (
                    u, alts, lm, field('changefreq', 'monthly'), field('priority', '0.6'))
    if out:
        out = '  <!-- blog-i18n:start (build_blog.py) -->\n' + out + '  <!-- blog-i18n:end -->\n'
        text = text.replace('</urlset>', out + '</urlset>')
    if text != read_text(path).replace(CRLF, LF):
        with open(path, 'w', encoding='utf-8', newline=LF) as f:
            f.write(text)
        return True
    return False


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--code', help='solo este idioma')
    ap.add_argument('--src', help='JSON de claves alternativo (pruebas); requiere --code')
    ap.add_argument('--out', help='directorio de salida alternativo (pruebas): no toca sitemap ni paginas en/es')
    args = ap.parse_args()
    if args.src and not args.code:
        ap.error('--src requiere --code')
    cfg = B.load_json(os.path.join(ROOT, 'i18n', 'locales.json'))
    by_code = {l['code']: l for l in cfg['locales']}
    codes = [args.code] if args.code else generated_codes()
    for c in codes:
        if c not in by_code:
            raise B.BuildError('idioma desconocido %s (no esta en locales.json)' % c)
        if not os.path.exists(os.path.join(ROOT, 'i18n', c + '.json')):
            raise B.BuildError('falta i18n/%s.json (textos comunes del sitio)' % c)
    if args.code and args.code in HAND_MADE and not args.out:
        raise B.BuildError('en/es son paginas hechas a mano: usa --out para generar una prueba')
    en = B.load_json(os.path.join(BLOG_DIR, 'en.json'))
    # idiomas disponibles (hreflang/selector): en, es + los que tienen JSON (o el de la prueba)
    avail_codes = set(HAND_MADE) | set(generated_codes()) | set(codes)
    avail = [l for l in cfg['locales'] if l['code'] in avail_codes]
    errors = []
    written = []
    check_new_posts(errors)
    guides_data = CP.load_guides()
    for c in codes:
        loc = by_code[c]
        src = os.path.join(ROOT, args.src) if args.src and not os.path.isabs(args.src) else (
            args.src or os.path.join(BLOG_DIR, c + '.json'))
        strings_blog = B.load_json(src)
        check_keys(c, en, strings_blog, c, errors)
        strings_common = B.load_json(os.path.join(ROOT, 'i18n', c + '.json'))
        if errors:
            continue
        pages = [('blog-index.html', None)] + [('blog-%s.html' % s, s) for s in SLUGS]
        for tpl, slug in pages:
            outhtml = render_page(cfg, loc, avail, tpl, slug, strings_common, strings_blog, errors)
            written.append((target(loc, slug) + 'index.html', outhtml))
        for slug, _alias in new_posts_for(c):
            outhtml = render_new_post(cfg, by_code, loc, avail, slug, strings_common, strings_blog, errors, guides_data)
            written.append((target(loc, slug) + 'index.html', outhtml))
    if errors:
        for e in sorted(set(errors)):
            print('ERROR:', e, file=sys.stderr)
        sys.exit(1)
    outroot = os.path.abspath(args.out) if args.out else ROOT
    changed = set()
    for rel_path, text in written:
        p = os.path.join(outroot, *rel_path.split('/'))
        did = write_if_changed(p, text)
        if did:
            changed.add(p)
        print('updated' if did else 'ok     ', rel_path)
    if not args.out:
        gen_locs = [by_code[c] for c in generated_codes()]
        for f in patch_existing_hreflang(cfg, gen_locs, avail):
            print('hreflang', f)
        if update_sitemap(cfg, gen_locs, avail, changed):
            print('updated sitemap.xml')
    for w in sorted(set(B.WARNINGS)):
        print('WARNING:', w, file=sys.stderr)


load_new_posts()

if __name__ == '__main__':
    try:
        main()
    except B.BuildError as e:
        print('ERROR:', e, file=sys.stderr)
        sys.exit(1)
