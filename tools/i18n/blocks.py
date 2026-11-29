#!/usr/bin/env python3
"""Bloques de contenido (lista JSON) -> HTML para las guias y las entradas nuevas del blog.

Cada bloque es un objeto con "type". Tipos:

  p        {"type":"p","text":"HTML"}
  h2       {"type":"h2","text":"..."}                 abre una seccion nueva (banda) y entra en el indice
  h3       {"type":"h3","text":"..."}
  list     {"type":"list","ordered":false,"items":["HTML", ...]}
  table    {"type":"table","caption":"..."(opc),"head":["A","B"],"rows":[["a","b"],...],"row_headers":true(opc)}
  callout  {"type":"callout","kind":"info|warning|tip","title":"..."(opc),"text":"HTML"}
  figure   {"type":"figure","shot":"importar_asistente","alt":"...","caption":"..."(opc)}
             par claro/oscuro: capturas/3.9/<codigo>/<shot>_claro.jpg + _oscuro.jpg (ext "jpg" por defecto, "ext":"png")
           {"type":"figure","image":"portada.webp","alt":"...","caption":"..."}   una sola imagen, sin pareja
           {"type":"figure","src":"capturas/3.9-guias/es/x.webp","alt":"..."}      una sola imagen, ruta desde la raiz del sitio
  steps    {"type":"steps","items":[{"title":"...","text":"HTML","figure":{...},"callout":{...},"blocks":[...]}]}
  related  {"type":"related","title":"..."(opc),"items":[{"post":"egl"},{"guide":"import-library"},
                                                         {"href":"...","title":"...","text":"..."}]}

Los textos admiten HTML (<strong>, <a href>, <em>...). Las capturas se resuelven con {{shot:...}} (build.py).
Un "related" que apunta a algo que aun no existe en ese idioma se omite con un WARNING (no rompe el build).
"""
import html
import re
import unicodedata

KINDS_ALL = ('p', 'h2', 'h3', 'list', 'table', 'callout', 'figure', 'steps', 'related')
ICONS = {'info': '&#x2139;', 'warning': '&#x26A0;', 'tip': '&#x2714;'}


def slugify(text):
    t = re.sub(r'<[^>]+>', '', html.unescape(text))
    t = unicodedata.normalize('NFKD', t).encode('ascii', 'ignore').decode('ascii').lower()
    t = re.sub(r'[^a-z0-9]+', '-', t).strip('-')
    return t or 'seccion'


class Body:
    """Resultado de render_body: html (secciones), toc [(id, texto)], related_html (o '')."""
    def __init__(self):
        self.html = ''
        self.toc = []
        self.related_html = ''


def _err(errors, where, msg):
    errors.append('%s: %s' % (where, msg))


def _need(b, keys, where, errors):
    ok = True
    for k in keys:
        if k not in b or b[k] in (None, '', []):
            _err(errors, where, 'bloque %s sin "%s"' % (b.get('type'), k))
            ok = False
    return ok


def _figure(b, where, errors):
    if not _need(b, ['alt'], where, errors):
        return ''
    cap = b.get('caption')
    capt = '<figcaption>%s</figcaption>' % cap if cap else ''
    alt = html.escape(html.unescape(b['alt']), quote=True)
    if 'shot' in b:
        ext = b.get('ext', 'jpg')
        out = ['<div class="gx-figs">']
        for cls, tok in (('only-light', 'claro'), ('only-dark', 'oscuro')):
            out.append('<figure class="%s gx-fig"><img src="{{shot:%s_%s.%s}}" alt="%s" loading="lazy" decoding="async">%s</figure>'
                       % (cls, b['shot'], tok, ext, alt, capt))
        out.append('</div>')
        return '\n'.join(out)
    if 'src' in b:    # ruta desde la raiz del sitio (p. ej. capturas/3.9-guias/es/x.webp), sin resolver por version
        return ('<div class="gx-figs"><figure class="gx-fig"><img src="{{root}}%s" alt="%s" loading="lazy" decoding="async">%s'
                '</figure></div>' % (b['src'], alt, capt))
    if 'image' in b:
        return ('<div class="gx-figs"><figure class="gx-fig"><img src="{{shot:%s}}" alt="%s" loading="lazy" decoding="async">%s'
                '</figure></div>' % (b['image'], alt, capt))
    _err(errors, where, 'bloque figure sin "shot" ni "image"')
    return ''


def _callout(b, where, errors):
    if not _need(b, ['text'], where, errors):
        return ''
    kind = b.get('kind', 'info')
    if kind not in ICONS:
        _err(errors, where, 'callout kind desconocido %r' % kind)
        kind = 'info'
    title = '<strong class="gx-callout-title">%s</strong>' % b['title'] if b.get('title') else ''
    return ('<aside class="gx-callout gx-callout-%s" role="note"><span class="gx-callout-icon" aria-hidden="true">%s</span>'
            '<div class="gx-callout-body">%s<p>%s</p></div></aside>' % (kind, ICONS[kind], title, b['text']))


def _table(b, where, errors):
    if not _need(b, ['rows'], where, errors):
        return ''
    rh = b.get('row_headers', True)
    out = ['<div class="gx-table-wrap"><table class="gx-table">']
    if b.get('caption'):
        out.append('<caption>%s</caption>' % b['caption'])
    if b.get('head'):
        out.append('<thead><tr>' + ''.join('<th scope="col">%s</th>' % c for c in b['head']) + '</tr></thead>')
    out.append('<tbody>')
    n = len(b['head']) if b.get('head') else None
    for r in b['rows']:
        if n is not None and len(r) != n:
            _err(errors, where, 'fila de tabla con %d celdas (cabecera: %d): %s' % (len(r), n, r[:1]))
        cells = []
        for i, c in enumerate(r):
            cells.append('<th scope="row">%s</th>' % c if (i == 0 and rh) else '<td>%s</td>' % c)
        out.append('<tr>' + ''.join(cells) + '</tr>')
    out.append('</tbody></table></div>')
    return '\n'.join(out)


def _simple(b, where, errors, ctx):
    """Bloques que van dentro de un paso o suelto en el cuerpo (sin h2 / related / steps)."""
    t = b.get('type')
    if t == 'p':
        return '<p>%s</p>' % b['text'] if _need(b, ['text'], where, errors) else ''
    if t == 'h3':
        return '<h3>%s</h3>' % b['text'] if _need(b, ['text'], where, errors) else ''
    if t == 'list':
        if not _need(b, ['items'], where, errors):
            return ''
        tag = 'ol' if b.get('ordered') else 'ul'
        return '<%s>\n%s\n</%s>' % (tag, '\n'.join('<li>%s</li>' % i for i in b['items']), tag)
    if t == 'table':
        return _table(b, where, errors)
    if t == 'callout':
        return _callout(b, where, errors)
    if t == 'figure':
        return _figure(b, where, errors)
    return None


def _steps(b, where, errors, ctx):
    if not _need(b, ['items'], where, errors):
        return ''
    out = ['<ol class="gx-steps">']
    for i, it in enumerate(b['items'], 1):
        w = '%s (paso %d)' % (where, i)
        parts = ['<li class="gx-step">']
        if it.get('title'):
            parts.append('<h3 class="gx-step-title">%s</h3>' % it['title'])
        if it.get('text'):
            parts.append('<p>%s</p>' % it['text'])
        if it.get('figure'):
            parts.append(_figure(dict(it['figure'], type='figure'), w, errors))
        if it.get('callout'):
            parts.append(_callout(dict(it['callout'], type='callout'), w, errors))
        for sb in it.get('blocks', []):
            h = _simple(sb, w, errors, ctx)
            if h is None:
                _err(errors, w, 'bloque %r no permitido dentro de un paso' % sb.get('type'))
            elif h:
                parts.append(h)
        parts.append('</li>')
        out.append('\n'.join(parts))
    out.append('</ol>')
    return '\n'.join(out)


def _related(b, where, errors, ctx):
    if not _need(b, ['items'], where, errors):
        return ''
    cards = []
    for it in b['items']:
        if 'href' in it:
            info = {'href': it['href'], 'title': it.get('title', ''), 'text': it.get('text', '')}
        else:
            kind = 'post' if 'post' in it else ('guide' if 'guide' in it else None)
            if not kind:
                _err(errors, where, 'related: elemento sin post/guide/href: %r' % it)
                continue
            info = ctx['resolve'](kind, it[kind])
            if info is None:
                ctx['warn']('%s: related %s %s aun no existe en este idioma (se omite)' % (where, kind, it[kind]))
                continue
        cards.append('<a class="gx-card" href="%s"><h3>%s</h3>%s</a>' % (
            info['href'], info['title'], '<p>%s</p>' % info['text'] if info.get('text') else ''))
    if not cards:
        return ''
    return '\n'.join(cards)


def render_body(blocks, ctx, where, errors, allowed=KINDS_ALL):
    """ctx: {'resolve': f(kind, id) -> {href,title,text}|None, 'warn': f(msg), 'related_title': str}.
    Devuelve Body. Las secciones alternan band / band-alt; lo anterior al primer h2 es la introduccion."""
    body = Body()
    sections = []   # [heading_html|None, [parts]]
    used = set()
    rel_cards = []
    rel_title = ctx.get('related_title', '')
    cur = [None, []]
    for n, b in enumerate(blocks, 1):
        w = '%s bloque %d' % (where, n)
        t = b.get('type')
        if t not in allowed:
            _err(errors, w, 'tipo de bloque no permitido: %r' % t)
            continue
        if t == 'h2':
            if not _need(b, ['text'], w, errors):
                continue
            if cur[0] is not None or cur[1]:
                sections.append(cur)
            sid = b.get('id') or slugify(b['text'])
            base, k = sid, 2
            while sid in used:
                sid = '%s-%d' % (base, k)
                k += 1
            used.add(sid)
            body.toc.append((sid, b['text']))
            cur = ['<div class="section-head"><h2 id="%s">%s</h2></div>' % (sid, b['text']), []]
        elif t == 'steps':
            cur[1].append(_steps(b, w, errors, ctx))
        elif t == 'related':
            if b.get('title'):
                rel_title = b['title']
            h = _related(b, w, errors, ctx)
            if h:
                rel_cards.append(h)
        else:
            h = _simple(b, w, errors, ctx)
            if h:
                cur[1].append(h)
    if cur[0] is not None or cur[1]:
        sections.append(cur)
    out = []
    for i, (head, parts) in enumerate(sections):
        out.append('<section class="band%s">\n<div class="container gx-container">\n%s\n</div>\n</section>' % (
            ' band-alt' if i % 2 else '', '\n'.join(([head] if head else []) + parts)))
    body.html = '\n\n'.join(out)
    if rel_cards:
        body.related_html = (
            '<section class="band blog-related">\n<div class="container">\n'
            '<div class="section-head" style="text-align:center;"><h2>%s</h2></div>\n'
            '<div class="gx-cards">\n%s\n</div>\n</div>\n</section>' % (rel_title, '\n'.join(rel_cards)))
    return body
