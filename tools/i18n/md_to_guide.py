#!/usr/bin/env python3
"""Markdown (borradores con front-matter) -> bloques JSON de guias y entradas de blog (ver blocks.py).

Uso como libreria:  parse_md(texto, ctx) -> {'meta': {...}, 'blocks': [...], 'intro': 'texto'}
Uso suelto:         python tools/i18n/md_to_guide.py fichero.md [en|es]   (vuelca el JSON)

Soporta: front-matter (title, description, slug), '# H1' y '## En esta pagina' (se ignoran, la plantilla los pone),
'## H2 {#id}', '### H3', parrafos, listas con vinetas (anidadas un nivel), listas numeradas (-> bloque `steps`; las
vinetas anidadas pasan a `blocks` del paso), tablas, avisos (linea que empieza por i -> info, aviso -> warning),
`[[CAPTURA: texto]]` (-> figura pendiente de asignar, ver `figure_placeholder`), listas de enlaces bajo
'Relacionadas' / 'Related' (-> bloque `related`), `[[FALTA: x]]` (-> <mark class="gx-falta">) y `[[BORRADOR]]` (se quita).

`ctx` (opcional): {'lang': 'es'|'en', 'link': f(url) -> (href|None, kind, ident)} para resolver enlaces internos.
Los marcadores de captura salen como {'type': 'figure', '_captura': 'texto'}; quien importa los sustituye o los quita.
"""
import html
import json
import re
import sys

INFO = 'ℹ'      # i
WARN = '⚠'      # aviso
TOC_HEADS = ('en esta página', 'on this page')
REL_HEADS = ('relacionadas', 'related')


def split_front(text):
    text = text.lstrip('﻿').replace('\r\n', '\n')
    meta = {}
    if text.startswith('---\n'):
        end = text.index('\n---', 4)
        for ln in text[4:end].split('\n'):
            m = re.match(r'(\w+):\s*"?(.*?)"?\s*$', ln)
            if m:
                meta[m.group(1)] = m.group(2)
        text = text[end + 4:].lstrip('\n')
    return meta, text


def inline(s, ctx=None):
    s = html.escape(s.strip(), quote=False)
    s = re.sub(r'\[\[FALTA:\s*(.*?)\]\]', r'<mark class="gx-falta">FALTA: \1</mark>', s)
    s = re.sub(r'\s*\[\[BORRADOR\]\]', '', s)
    s = re.sub(r'`([^`]+)`', r'<code>\1</code>', s)
    s = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', s)
    s = re.sub(r'(?<![\w*])\*(?!\s)([^*]+?)(?<!\s)\*(?![\w*])', r'<em>\1</em>', s)

    def link(m):
        text, url = m.group(1), m.group(2)
        if url.startswith(('http://', 'https://', 'mailto:', '#')):
            return '<a href="%s">%s</a>' % (url, text)
        href = ctx['link'](url)[0] if ctx and ctx.get('link') else url
        return '<a href="%s">%s</a>' % (href, text) if href else text
    return re.sub(r'\[([^\]]+)\]\(([^)\s]+)\)', link, s)


def _is_ul(ln):
    return re.match(r'^(\s*)[-*] +', ln)


def _is_ol(ln):
    return re.match(r'^(\s*)\d+\. +', ln)


def _collect_list(lines, i):
    """Devuelve (items, ordered, nuevo_i). item = {'text': str, 'sub': [str]} (sub = vinetas anidadas)."""
    ordered = bool(_is_ol(lines[i]))
    items = []
    while i < len(lines):
        ln = lines[i]
        if not ln.strip():
            break
        m = (_is_ol if ordered else _is_ul)(ln)
        if m and len(m.group(1)) == 0:
            items.append({'text': re.sub(r'^\s*(\d+\.|[-*]) +', '', ln), 'sub': []})
        elif m and items:           # anidado
            items[-1]['sub'].append(re.sub(r'^\s*[-*] +', '', ln))
        elif re.match(r'^\s+\S', ln) and items:   # continuacion
            items[-1]['text'] += ' ' + ln.strip()
        else:
            break
        i += 1
    return items, ordered, i


def parse_md(text, ctx=None):
    meta, body = split_front(text)
    lines = body.split('\n')
    blocks = []
    i = 0
    skip_list = False
    in_rel = False

    def add(b):
        blocks.append(b)
    while i < len(lines):
        ln = lines[i]
        s = ln.strip()
        if not s:
            i += 1
            continue
        if s.startswith('[←'):                      # ← Todas las guias
            i += 1
            continue
        if re.match(r'^# ', s):
            i += 1
            continue
        m = re.match(r'^(#{2,3}) +(.*?)(\s*\{#[\w-]+\})?$', s)
        if m:
            level, title = len(m.group(1)), m.group(2)
            skip_list = in_rel = False
            if level == 2 and title.strip().lower() in TOC_HEADS:
                skip_list = True
            elif level == 2 and title.strip().lower() in REL_HEADS:
                in_rel = True
            else:
                add({'type': 'h%d' % level, 'text': inline(title, ctx)})
            i += 1
            continue
        if skip_list:
            i += 1
            continue
        if _is_ul(ln) or _is_ol(ln):
            items, ordered, i = _collect_list(lines, i)
            if in_rel:
                its = []
                for it in items:
                    mm = re.match(r'\[([^\]]+)\]\(([^)\s]+)\)', it['text'].strip())
                    if not mm:
                        continue
                    href, kind, ident = ctx['link'](mm.group(2)) if ctx and ctx.get('link') else (mm.group(2), None, None)
                    if kind in ('guide', 'post'):
                        its.append({kind: ident})
                    elif href:
                        its.append({'href': href, 'title': html.escape(mm.group(1), quote=False)})
                add({'type': 'related', 'items': its})
            elif ordered:
                steps = []
                for it in items:
                    st = {'text': inline(it['text'], ctx)}
                    if it['sub']:
                        st['blocks'] = [{'type': 'list', 'ordered': False, 'items': [inline(x, ctx) for x in it['sub']]}]
                    steps.append(st)
                add({'type': 'steps', 'items': steps})
            else:
                its = []
                for it in items:
                    t = inline(it['text'], ctx)
                    if it['sub']:
                        t += '<ul>' + ''.join('<li>%s</li>' % inline(x, ctx) for x in it['sub']) + '</ul>'
                    its.append(t)
                add({'type': 'list', 'ordered': False, 'items': its})
            continue
        if s.startswith('|'):
            rows = []
            while i < len(lines) and lines[i].strip().startswith('|'):
                cells = [c.strip() for c in lines[i].strip().strip('|').split('|')]
                if not all(re.match(r'^:?-{2,}:?$', c) for c in cells):
                    rows.append([inline(c, ctx) for c in cells])
                i += 1
            add({'type': 'table', 'head': rows[0], 'rows': rows[1:]})
            continue
        m = re.match(r'^\[\[CAPTURA:\s*(.*?)\]\]$', s)
        if m:
            add({'type': 'figure', '_captura': m.group(1)})
            i += 1
            continue
        # parrafo (lineas consecutivas)
        buf = [s]
        i += 1
        while i < len(lines) and lines[i].strip() and not re.match(r'^(#|\||\[\[CAPTURA)', lines[i].strip()) \
                and not _is_ul(lines[i]) and not _is_ol(lines[i]):
            buf.append(lines[i].strip())
            i += 1
        t = ' '.join(buf)
        if t[0] in (INFO, WARN):
            add({'type': 'callout', 'kind': 'info' if t[0] == INFO else 'warning', 'text': inline(t[1:], ctx)})
        else:
            add({'type': 'p', 'text': inline(t, ctx)})
    # introduccion = parrafos antes del primer h2
    intro = []
    while blocks and blocks[0]['type'] == 'p':
        intro.append(blocks.pop(0)['text'])
    return {'meta': meta, 'blocks': blocks, 'intro': ' '.join(intro)}


def parse_index(text):
    """guias_indice / guides_index -> {'meta', 'tagline', 'sections': [[{'title','href','soon','summary','keywords'}]]}."""
    meta, body = split_front(text)
    sections = []
    tagline = ''
    lines = body.split('\n')
    i = 0
    while i < len(lines):
        s = lines[i].strip()
        m = re.match(r'^## +\d+\. +(.*)$', s)
        if m:
            sections.append([])
        elif s.startswith('- **') and sections:
            mm = re.match(r'^- \*\*(?:\[(.+?)\]\((.+?)\)|(.+?))\*\*(\s*\[[^\]]+\])?:\s*(.*)$', s)
            summary = mm.group(5).strip()
            kw = ''
            if i + 1 < len(lines) and re.match(r'^\s+(Palabras clave|Keywords):', lines[i + 1]):
                kw = lines[i + 1].split(':', 1)[1].strip()
                i += 1
            sections[-1].append({'title': mm.group(1) or mm.group(3), 'href': mm.group(2), 'soon': bool(mm.group(4)),
                                 'summary': summary, 'keywords': kw})
        elif not sections and s and not s.startswith('#') and not s.startswith('*') and not tagline:
            tagline = s
        i += 1
    return {'meta': meta, 'tagline': tagline, 'sections': sections}


if __name__ == '__main__':
    p = sys.argv[1]
    with open(p, encoding='utf-8') as f:
        out = parse_md(f.read())
    print(json.dumps(out, ensure_ascii=False, indent=1))
