# Generador de la landing (i18n)

Las paginas `index.html`, `es/index.html`, `lecturameter-1999/index.html` y
`es/lecturameter-1999/index.html` NO se editan a mano: salen de
`src/templates/*.html` + `i18n/<codigo>.json` + `i18n/locales.json`.
El build tambien regenera en `sitemap.xml` las entradas de esas paginas (con sus
`xhtml:link` alternates) y deja el resto del sitemap como esta.

## Regenerar

    python tools/i18n/build.py

Solo libreria estandar. Si falta una clave en algun idioma, una plantilla usa una
clave inexistente o falta una captura en todas las versiones, el build falla y no
escribe nada. Hay que commitear la salida generada (GitHub Pages sirve los HTML tal
cual). Las capturas que faltan solo en la version actual salen como `WARNING` en consola.

## Marcadores en las plantillas

- `{{clave}}`: texto de `i18n/<codigo>.json` (puede llevar HTML) o variable calculada
  (`root`, `home`, `img`, `link_feat_*`, `link_blog`, `link_1999`, `page_url`, `ios_url`...).
- `{{json:clave}}`: igual, escapado para ir dentro de una cadena JSON (JSON-LD).
- `{{shot:nombre.jpg}}` / `{{shot_abs:nombre.jpg}}`: ruta (relativa / absoluta) de una captura,
  segun `screenshots` en `locales.json` (ver "Capturas por version").
- `{{#if var}}...{{/if}}` y `{{#unless var}}...{{/unless}}`, cada marcador en su propia linea.
- `clave@live`: variante de una clave que se usa cuando `ios_live` es true.
- Claves `js.*`: se inyectan en `<script id="lm-i18n">` y las lee `main.js` (pueden ser listas).

## Anadir un idioma

1. Anadir su bloque en `i18n/locales.json` (`code`, `hreflang`, `path`, `dir`,
   `nativeName`, `og_locale`, `img`, `shots99`, `blog`, `features`).
2. Copiar `i18n/en.json` a `i18n/<codigo>.json` y traducir los valores (todas las claves,
   incluidas `release.*`, `roadmap.*`, las variantes `@live` y los `anchor.*`, que pueden
   repetir los del ingles).
3. Capturas de ese idioma en las carpetas de `screenshots` (ver abajo).
4. `python tools/i18n/build.py` y commitear.

## iOS publicada (`ios_live`)

En `i18n/locales.json`: `"ios_live": true` y `"app_store_url": "https://apps.apple.com/..."`.
Con eso todos los CTA de iPhone pasan a "Download on the App Store" con esa URL y
desaparece TestFlight. Si `ios_live` es true con `app_store_url` vacio, el build falla.

## Contenido por version

`current_release` (p. ej. `"3.8"`) y `release_order` (`["3.7","3.8","3.9"]`) mandan:

- Notas de parche: `release.<v>.new` / `release.<v>.fixes` (listas, `3.8` -> `release.3_8.*`).
- Historial: las versiones <= `current_release` con notas, la mas nueva arriba
  (`release.<v>.headline` es el titular). Las entradas 3.6 y 3.5 estan a mano en la plantilla.
- Roadmap: `roadmap.<siguiente>.heading|sub|cards` de la version que sigue en `release_order`.
  Si no tiene contenido, la seccion, su enlace de nav, el del pie y el boton de las notas desaparecen.

### Capturas por version

`screenshots.<v>.dir` y `.suffix` en `locales.json` (admiten `{code}` e `{img}`):

- 3.8: `capturas para v3/` + `<nombre>_<img>.<ext>` (las actuales).
- 3.9: `capturas/3.9/<codigo>/<nombre>.<ext>` (sin sufijo).

Si falta una captura en la version actual el build usa la de la version anterior y avisa.

### El dia que sale la 3.9

1. `i18n/locales.json`: `"current_release": "3.9"`.
2. Copiar las capturas nuevas a `capturas/3.9/<codigo>/` (mismos nombres que las de 3.8 sin el
   sufijo de idioma, p. ej. `captura_libros_real_claro.jpg`, `tema_ocaso.jpg`). Las que falten
   seguiran saliendo de 3.8 con un WARNING.
3. Repasar `release.3_9.*` en cada idioma contra las notas reales de Play de la 3.9: el texto actual
   es un BORRADOR sacado solo de `promo_39_*_v2.json`. Sin 3.10 en `release_order`, el roadmap se oculta.
4. `python tools/i18n/build.py`, mirar los WARNING, revisar la web en local y commitear la salida.

## Flujo de traduccion a 49 idiomas (fase 1)

Los 47 idiomas nuevos ya estan dados de alta en `i18n/locales.json`, pero un idioma solo se genera
(y sale en el selector, hreflang y sitemap) si existe `i18n/<codigo>.json`.

1. `python tools/i18n/extract.py` -> `tools/i18n/work/source.json` (`{clave: {en, es, note}}`; listas como
   `clave#0`, tarjetas como `clave#0.title`). Excluye URLs, numeros, nombres propios y claves de config
   (esas las copia `apply.py` del ingles). Incluye las claves `legal.*` y `legal.disclaimer*`.
2. `python tools/i18n/glossary.py` -> `work/glossary/<codigo>.json` (terminos EN -> texto de la app en ese
   idioma, sacado de los strings del repo de la app, variable `LM_APP_REPO`). La carpeta `work/` no se commitea.
3. El workflow de traduccion escribe `tools/i18n/work/out/<codigo>.json`: plano `clave -> texto`, mismas
   claves que `source.json`, conservando etiquetas HTML, `href`, marcadores (`{{x}}`, `%s`, `{0}`), URLs y numeros.
4. `python tools/i18n/apply.py --all` (o `apply.py <codigo>`) valida y escribe `i18n/<codigo>.json`. Si hay claves
   malas lista cada una y no escribe. Aviso (no error): valor identico al EN en claves de mas de 4 palabras.
5. `python tools/i18n/build.py` y commitear la salida (`<codigo>/`, `sitemap.xml`, y los HTML de es/en/raiz,
   que ganan el idioma en el selector).

### Paginas legales traducidas

`/<codigo>/privacy/`, `/privacy-1999/` y `/terms/` salen de `src/templates/legal-*.html` solo para los
idiomas nuevos (es/en usan los originales `privacidad.html`, `privacidad-1999.html`, `tos.html`, que no se
tocan y aceptan `?lang=`). Llevan `noindex, follow`, aviso `legal.disclaimer` y no van al sitemap. Las plantillas
y sus claves EN/ES se derivaron con `make_legal.py` (solo repetirlo si cambia el texto legal original).
Los enlaces del pie (`link_privacy`, `link_privacy99`, `link_terms`) apuntan al original en es/en y a la
traduccion en el resto.

### Variables de entorno (rutas fuera del repo)

Los scripts de `tools/i18n` no llevan rutas personales; lo que vive fuera del repo se indica con variables
de entorno y, si falta la que el script necesita, termina con un error claro:

- `LM_APP_REPO`: raiz del repo de la app (con los `strings.xml`). Lo usa `glossary.py`.
- `LM_CAPTURAS_DIR`: carpeta con las capturas 3.8 en bruto, una subcarpeta por idioma (`<loc>/0N_*.png`). Lo usa `make_shots.py`.
- `LM_RECURSOS_DIR`: carpeta de recursos que contiene `lm1999/capturas_play` y `lm1999/capturas_landing`. Lo usa `make_shots.py`.
- `LM_FICHAS_DIR`: carpeta con las fichas de la App Store (`<idioma>.json`). La usa `seo_map.py` (o se pasa como argumento).

### Capturas por idioma

`python tools/i18n/make_shots.py` convierte a WebP 720 px (solo idiomas nuevos) desde carpetas externas al repo (variables `LM_CAPTURAS_DIR` y `LM_RECURSOS_DIR`):
- 3.8: `capturas/3.8/<codigo>/{portada,retos,estadisticas}.webp` (mapeo en `screenshots.3.8.localized`; el resto
  de huecos usa la imagen EN de siempre).
- 1999: `capturas-1999/<codigo>/`, `capturas-1999/temas/<codigo>/`, `capturas-1999/salvapantallas/<codigo>/`
  (marcador `{{shot99:...}}`, con respaldo a las EN si falta).

## Guias, prensa y entradas nuevas del blog (contenido por bloques)

Tres piezas que se anadieron sin tocar lo anterior (el menu superior no cambia; solo hay enlaces «Guias»/«Prensa» en el
grupo «Recursos» del pie, y solo en en y es, via `extra_pages` en `i18n/locales.json`). Estilos nuevos en `guides.css`
(clases `.gx-*`, variables de tema de `styles.css`). Generan con `build.py`, `build_blog.py` y `build_guides.py`.

### Bloques (guias y entradas nuevas)
Lista JSON; cada bloque lleva `type`. Ver la cabecera de `tools/i18n/blocks.py` para todos los campos.
`p`, `h2` (abre seccion y entra en «En esta pagina»), `h3`, `list` (`ordered`, `items`), `table` (`head`, `rows`),
`callout` (`kind` info|warning|tip, `title`, `text`), `figure` (`shot` = par claro/oscuro de `capturas/3.9/<codigo>/<shot>_claro.jpg`
y `_oscuro.jpg`; o `image` = una sola), `steps` (`items`: `title`, `text`, `figure`, `callout`, `blocks`) y `related`
(`items`: `{"post":"egl"}`, `{"guide":"import-library"}` o `{"href","title","text"}`; lo que aun no existe en ese idioma se omite con WARNING).
Los textos admiten HTML; `title`/`description`/`summary` son texto plano (se escapan al generar).

### Anadir una guia
`i18n/guides/en.json` es la fuente: lista las 32 guias (`id`, `category`, `slug`, `title`, `summary`, `keywords`). Para publicar
una, anadir en ese idioma `intro` y `blocks` (sin `blocks` sale en el indice como «Proximamente»). Cada idioma lleva sus
propios `slug`, titulos y `ui`. Un idioma nuevo: `i18n/guides/<codigo>.json` con los mismos ids + su ruta en `extra_pages.guides`.
Las guias se publican en los idiomas donde tengan `blocks`; hreflang y selector de idioma solo enlazan a esos.

### Anadir una entrada de blog
`i18n/blog_posts/<codigo>.json`: `{"posts": {"<alias>": {"slug","date","title","description","og_description","short_title","tagline","blocks":[...]}}}`.
`en.json` manda (alias, `date`); `es.json` repite el alias con su `slug`. Solo existe en los idiomas que traigan el alias:
el indice y el sitemap de los demas idiomas no la listan. Las 6 entradas antiguas (`SLUGS`/`ALIAS`/`SLUG_ES`) siguen igual.

### Prensa
`i18n/press/<codigo>.json` (claves planas; `press.facts` es una lista `{label, value}`) + `src/templates/press.html`.
`python tools/i18n/make_press_zip.py` crea `press/lecturameter-press-kit.zip` (reproducible; luego `build_guides.py` para
actualizar el tamano que muestra la pagina). Marcadores `[[BORRADOR]]` y `[[FALTA: ...]]` en los textos pendientes.
