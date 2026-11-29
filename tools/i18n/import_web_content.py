#!/usr/bin/env python3
"""Importa los borradores de contenido (Markdown) a i18n/guides, i18n/blog_posts e i18n/press con md_to_guide.py.

    python tools/i18n/import_web_content.py

Los borradores no se tocan: las correcciones (HECHOS_UI manda sobre HECHOS y sobre los borradores) se aplican aqui,
antes de convertir (sustituciones, parrafos y secciones reescritos). Las capturas salen de capturas/3.9-guias/<es|en>/
(solo claras): una figura cuyo fichero no existe en ese idioma se omite (nunca se mezclan idiomas).
Variable de entorno LM_WEB_CONTENIDO: carpeta con textos/ (por defecto la de Recursos LM).
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import md_to_guide as M  # noqa: E402
import build_blog as BB  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
SRC = os.environ.get('LM_WEB_CONTENIDO', 'C:/Refrac/Recursos LM/web_contenido_2911')
TXT = os.path.join(SRC, 'textos')
SHOT_DIR = 'capturas/3.9-guias'

GUIDES = {   # id: (archivo es, archivo en)
    'add-a-book': ('anadir-un-libro', 'add-a-book'),
    'change-book-status': ('cambiar-estado-libro', 'change-book-status'),
    'time-a-reading-session': ('cronometrar-una-sesion', 'time-a-reading-session'),
    'immersive-mode': ('modo-inmersivo', 'immersive-mode'),
    'import-library': ('traer-tu-biblioteca', 'import-library'),
    'backup-restore': ('copia-de-seguridad', 'backup-restore'),
    'connect-koreader': ('conectar-koreader', 'connect-koreader'),
}
POSTS = {    # alias: (archivo es, archivo en)
    'vgr': ('lecturameter-frente-a-goodreads', 'lecturameter-vs-goodreads'),
    'vsg': ('lecturameter-frente-a-storygraph', 'lecturameter-vs-storygraph'),
    'vbm': ('lecturameter-frente-a-bookmory', 'lecturameter-vs-bookmory'),
    'igr': ('importar-goodreads-a-lecturameter', 'import-goodreads-to-lecturameter'),
    'isg': ('importar-storygraph-a-lecturameter', 'import-storygraph-to-lecturameter'),
    'ibm': ('importar-bookmory-a-lecturameter', 'import-bookmory-to-lecturameter'),
    'ifb': ('importar-fable-y-otras-apps', 'import-fable-and-other-apps'),
    'iko': ('sincronizar-koreader-con-lecturameter', 'sync-koreader-with-lecturameter'),
}
SHORT = {
    'es': {'vgr': 'Lecturameter frente a Goodreads', 'vsg': 'Lecturameter frente a StoryGraph',
           'vbm': 'Lecturameter frente a Bookmory', 'igr': 'Importar Goodreads', 'isg': 'Importar StoryGraph',
           'ibm': 'Importar Bookmory', 'ifb': 'Importar Fable y otras apps', 'iko': 'Sincronizar KOReader'},
    'en': {'vgr': 'Lecturameter vs Goodreads', 'vsg': 'Lecturameter vs StoryGraph', 'vbm': 'Lecturameter vs Bookmory',
           'igr': 'Import Goodreads', 'isg': 'Import StoryGraph', 'ibm': 'Import Bookmory',
           'ifb': 'Import Fable and other apps', 'iko': 'Sync KOReader'},
}
TAGLINE = {
    'es': {'vgr': 'Una red social de lectores frente a un diario privado que mide tu lectura. Aqu\u00ed ves d\u00f3nde gana cada una.',
           'vsg': 'Recomendaciones y estad\u00edsticas frente a cron\u00f3metro y ritmo por libro. Aqu\u00ed ves d\u00f3nde gana cada una.',
           'vbm': 'Las dos m\u00e1s parecidas del grupo. Aqu\u00ed ves d\u00f3nde gana cada una.',
           'igr': 'Exporta el CSV desde la web de Goodreads y tr\u00e1elo con el asistente, paso a paso.',
           'isg': 'Exporta el CSV desde la web de StoryGraph y tr\u00e1elo con el asistente, paso a paso.',
           'ibm': 'Tr\u00e1ete tu biblioteca de Bookmory con el asistente, paso a paso.',
           'ifb': 'Fable, otras apps o un CSV de Lecturameter: qu\u00e9 necesitas y qu\u00e9 viaja.',
           'iko': 'Conecta KOReader, CrossPoint u otro e-reader con KOSync y, si quieres, el tiempo exacto de lectura.'},
    'en': {'vgr': 'A social network for readers versus a private diary that measures your reading. Here is where each one wins.',
           'vsg': 'Recommendations and stats versus a timer and pace per book. Here is where each one wins.',
           'vbm': 'The two most alike in the group. Here is where each one wins.',
           'igr': 'Export the CSV from the Goodreads website and bring it in with the assistant, step by step.',
           'isg': 'Export the CSV from the StoryGraph website and bring it in with the assistant, step by step.',
           'ibm': 'Bring your Bookmory library in with the assistant, step by step.',
           'ifb': 'Fable, other apps or a Lecturameter CSV: what you need and what comes across.',
           'iko': 'Connect KOReader, CrossPoint or another KOSync e-reader and, if you want, exact reading time.'},
}

# ---------------------------------------------------------------- capturas
SHOTS = {   # clave: (texto es, texto en)
    'inicio': ('Inicio de la 3.9: barra lateral con los tres grupos y pesta\u00f1as de estado',
               'Home screen in 3.9: side rail with the three groups and the status tabs'),
    'libro_estado': ('Ficha del libro con la p\u00edldora de estado arriba a la derecha',
                     'Book page with the status pill at the top right'),
    'libro_cambiar_estado': ('Men\u00fa \u00abCambiar estado\u00bb con los seis estados', 'The \u201cChange status\u201d menu with the six statuses'),
    'libro_acciones': ('Men\u00fa de acciones (\u22ee) de la ficha del libro', 'Actions menu (\u22ee) on the book page'),
    'anadir_menu': ('Hoja \u00abA\u00f1adir un libro\u00bb con sus cuatro opciones', 'The \u201cAdd a book\u201d sheet with its four options'),
    'anadir_resultados': ('Resultados de buscar \u00abDon Quijote\u00bb en el cat\u00e1logo', 'Catalog search results'),
    'escanear_isbn': ('Permiso de c\u00e1mara que pide la primera vez que escaneas', 'Camera permission asked the first time you scan'),
    'anadir_manual': ('Formulario \u00abNuevo libro\u00bb para a\u00f1adirlo a mano', 'The \u201cNew book\u201d form'),
    'crono_tipo': ('\u00ab\u00bfC\u00f3mo quieres leer?\u00bb: sesi\u00f3n normal o inmersiva (PRO)', '\u201cHow do you want to read?\u201d: normal or immersive session (PRO)'),
    'crono_bateria': ('Aviso \u00abUn ajuste importante\u00bb sobre la bater\u00eda', 'The battery notice'),
    'crono_hoja': ('Hoja \u00abSesi\u00f3n de lectura\u00bb con la sesi\u00f3n en marcha', 'The reading session sheet with a session running'),
    'crono_leyendo': ('Cron\u00f3metro en la ficha del libro con el estado \u00abLeyendo\u2026\u00bb', 'Timer on the book page showing \u201cReading\u2026\u201d'),
    'crono_pausado': ('Cron\u00f3metro en pausa, con el estado \u00abPausado\u00bb', 'Timer paused'),
    'crono_guardar': ('Di\u00e1logo \u00abBuena sesi\u00f3n de lectura\u00bb al detener el cron\u00f3metro', 'The \u201cGreat reading session\u201d dialog after stopping the timer'),
    'crono_guardada': ('Aviso \u00abSesi\u00f3n guardada\u00bb', 'The \u201cSession saved\u201d message'),
    'editar_sesion': ('Pantalla \u00abEditar sesi\u00f3n\u00bb', 'The edit session screen'),
    'inmersivo': ('Pantalla \u00abLecturameter Pro\u00bb que se abre al elegir \u00abSesi\u00f3n inmersiva\u00bb sin Pro',
                  'The \u201cLecturameter Pro\u201d screen that opens when you pick \u201cImmersive session\u201d without Pro'),
    'copias_traer': ('\u00abTRAER LIBROS DE OTRA APP\u00bb en Copias de seguridad', '\u201cBRING BOOKS FROM ANOTHER APP\u201d in Backups'),
    'copias_completa': ('Bloque \u00abCOPIA DE SEGURIDAD COMPLETA\u00bb', 'The full backup block'),
    'copias_frecuencias': ('\u00abDatos y copias\u00bb con las frecuencias de copia', '\u201cData and backups\u201d with the backup frequencies'),
    'asistente_fuentes': ('Paso 1 del asistente: elige de d\u00f3nde vienes', 'Step 1 of the assistant: pick where you come from'),
    'asistente_goodreads': ('Paso 2: c\u00f3mo se exporta desde Goodreads', 'Step 2: how to export from Goodreads'),
    'asistente_storygraph': ('Paso 2: c\u00f3mo se exporta desde StoryGraph', 'Step 2: how to export from StoryGraph'),
    'asistente_bookmory': ('Paso 2: c\u00f3mo se exporta desde Bookmory', 'Step 2: how to export from Bookmory'),
    'asistente_fable': ('Paso 2: c\u00f3mo se exporta desde Fable', 'Step 2: how to export from Fable'),
    'asistente_revisar': ('Paso 3: \u00abEsto es lo que voy a traer\u00bb', 'Step 3: \u201cThis is what I will bring in\u201d'),
    'asistente_listo': ('Pantalla \u00ab\u00a1Listo!\u00bb', 'The \u201cDone!\u201d screen'),
    'ereader_paso1': ('Paso 1 de \u00abConectar mi e-reader\u00bb: elige tu lector', 'Step 1 of \u201cConnect my e-reader\u201d: pick your reader'),
    'ereader_paso2': ('Paso 2: crea tu usuario de sincronizaci\u00f3n', 'Step 2: create your sync user'),
}
# orden de los [[CAPTURA]] de cada borrador -> claves (una lista = varias figuras seguidas; None = quitar)
FIG_ORDER = {
    'anadir-un-libro': None, 'add-a-book': None,    # reescritas (claves dentro del texto)
}
BLOG_FIGS = {
    'vgr': [], 'vsg': [], 'vbm': [], 'ifb': [], 'iko': [],
    'igr': ['copias_traer', 'asistente_goodreads', 'asistente_revisar', 'asistente_listo'],
    'isg': ['copias_traer', 'asistente_storygraph', 'asistente_revisar', 'asistente_listo'],
    'ibm': ['copias_traer', 'asistente_bookmory', 'asistente_revisar', 'asistente_listo'],
}
GUIDE_FIGS = {   # solo para guias cuyo borrador se conserva
    'connect-koreader': [['ereader_paso1', 'ereader_paso2']],
}

# ---------------------------------------------------------------- sustituciones genericas
NOMETA = 'lecturameter.app@gmail.com'
GEN = {
    'es': [
        ('\u00abRevisa antes de importar\u00bb', '\u00abEsto es lo que voy a traer\u00bb'),
        ('\u00abNuevos N\u00bb', '\u00abNuevos\u00bb'), ('\u00abYa estaban N\u00bb', '\u00abYa en tu biblioteca\u00bb'),
        ('\u00abYa estaban\u00bb', '\u00abYa en tu biblioteca\u00bb'), ('\u00abRevisar N\u00bb', '\u00abRevisar\u00bb'),
        ('Leyendo, Le\u00eddo, Quiero leer, Pausado, Abandonado', 'Leyendo, Le\u00eddo, Releyendo, Quiero leer, Pausado, Abandonado'),
        ('\u00aba tu ritmo actual, X horas para terminar\u00bb', '\u00abA tu ritmo, \u2248 X para terminarlo\u00bb'),
        ('Ajustes \u2192 \u00abCopias de seguridad\u00bb', 'Ajustes \u2192 \u00abDatos y copias\u00bb \u2192 \u00abCopias de seguridad\u00bb'),
        ('Leyendo, Le\u00eddo, Quiero leer, Pausado o Abandonado', 'Leyendo, Le\u00eddo, Releyendo, Quiero leer, Pausado o Abandonado'),
    ],
    'en': [
        ('"Review before importing"', '"This is what I will bring in"'),
        ('"New N"', '"New"'), ('"Already there N"', '"Already in your library"'), ('"Review N"', '"Review"'),
        ('Open the wizard', 'Open the assistant'), ('Choose CSV file', 'Pick CSV file'),
        ('Choose .bookmory file', 'Pick .bookmory file'),
        ('I have an Excel (.xlsx)', 'I have an Excel file (.xlsx)'),
        ('Reading, Read, Want to read, Paused, Abandoned', 'Reading, Finished, Rereading, Want to read, Paused, Dropped'),
        ('Reading, Read, Want to read, Paused, Dropped', 'Reading, Finished, Rereading, Want to read, Paused, Dropped'),
        ('Start from scratch', 'Start over'),
        ('Settings \u2192 "Backups"', 'Settings \u2192 "Data and backups" \u2192 "Backups"'),
        ('Reading, Read, Want to read, Paused or Abandoned', 'Reading, Finished, Rereading, Want to read, Paused or Dropped'),
        ('"at your current pace, X hours to finish."', '"At your pace, \u2248 X to finish it"'),
    ],
}
NOT_STATED = {'es': 'No consta en su ficha', 'en': 'Not stated in its listing'}
REST_NOT_STATED = {'es': '; el resto, no consta en su ficha', 'en': '; the rest is not stated in its listing'}

# ---------------------------------------------------------------- guias reescritas (HECHOS_UI)
FULL = {}

FULL[('es', 'anadir-un-libro')] = '''
## Buscar en el cat\u00e1logo

La forma m\u00e1s r\u00e1pida si conoces el t\u00edtulo o el autor. En la hoja \u00abA\u00f1adir un libro\u00bb es la opci\u00f3n marcada como Recomendado.

1. Pulsa \u00ab+\u00bb en la cabecera del inicio. Se abre la hoja \u00abA\u00f1adir un libro\u00bb (\u00abElige c\u00f3mo quieres empezar.\u00bb).
2. Elige \u00abBuscar en el cat\u00e1logo\u00bb.
3. Escribe el t\u00edtulo, el autor o el ISBN en \u00abT\u00edtulo, autor, ISBN\u2026\u00bb y pulsa \u00abBuscar\u00bb. Arriba tienes las pesta\u00f1as \u00abLibros\u00bb, \u00abC\u00f3mic / manga\u00bb y \u00abAudiolibro\u00bb, cada una con su contador.
4. Mira los resultados: cada uno trae portada, p\u00e1ginas, a\u00f1o y, si hay varias, \u00abN ediciones\u00bb. Pulsa \u00ab+\u00bb en el que quieras. La lista puede tardar unos segundos en completarse.

[[CAPTURA: anadir_menu]]

[[CAPTURA: anadir_resultados]]

\u2139 Buscar libros nuevos en el cat\u00e1logo necesita conexi\u00f3n a internet. El resto de la app funciona casi todo sin red.

## Escanear el ISBN

\u00datil cuando tienes el libro en la mano y quieres la edici\u00f3n exacta.

1. Pulsa \u00ab+\u00bb y elige \u00abEscanear c\u00f3digo de barras\u00bb (\u00abApunta al ISBN del libro con la c\u00e1mara\u00bb). Tambi\u00e9n puedes usar \u00abEscanear ISBN\u00bb, en el grupo HERRAMIENTAS de la barra lateral del inicio o del Men\u00fa r\u00e1pido (\u00b7\u00b7\u00b7).
2. La primera vez, la app pide permiso con \u00abPermiso de c\u00e1mara\u00bb (\u00abNecesitamos acceso a la c\u00e1mara para escanear el c\u00f3digo de barras de tus libros y a\u00f1adirlos autom\u00e1ticamente.\u00bb). Pulsa \u00abContinuar\u00bb.
3. Apunta la c\u00e1mara al c\u00f3digo de barras. La app te dice: \u00abApunta al ISBN del libro\u00bb.
4. Si lo reconoce, ver\u00e1s \u00abISBN escaneado\u00bb y la ficha lista para guardar. Si no hay coincidencia, ver\u00e1s \u00abEdici\u00f3n no encontrada\u00bb: prueba la b\u00fasqueda por t\u00edtulo o a\u00f1ade el libro a mano.

[[CAPTURA: escanear_isbn]]

\u2139 Escanear el ISBN tambi\u00e9n necesita red para encontrar la edici\u00f3n en el cat\u00e1logo.

## A\u00f1adirlo a mano

Para ediciones que no est\u00e1n en el cat\u00e1logo (ediciones raras, fanzines, libros propios).

1. Pulsa \u00ab+\u00bb y elige \u00abA\u00f1adirlo a mano\u00bb. Se abre \u00abNuevo libro\u00bb, que avisa: \u00abSe guarda en el formato en el que est\u00e9s al guardar.\u00bb
2. Elige el formato en las pesta\u00f1as (Libros, C\u00f3mic / manga, Audiolibro) y, si quieres, pulsa \u00ab+ A\u00f1adir portada\u00bb.
3. Rellena los datos: \u00abT\u00edtulo *\u00bb (obligatorio), \u00abAutor\u00bb, \u00abSaga\u00bb y \u00abN\u00ba\u00bb, \u00abP\u00e1ginas (opcional)\u00bb, \u00abP\u00e1ginas funcionales (opcional)\u00bb (con \u00abPrimera p\u00e1gina\u00bb y \u00abltima p\u00e1gina\u00bb), \u00abG\u00e9nero (hasta 2)\u00bb, \u00abIdioma de la edici\u00f3n\u00bb, \u00abPa\u00eds de la edici\u00f3n\u00bb, \u00abISBN (para portada autom\u00e1tica)\u00bb y \u00abComentario\u00bb.
4. En \u00abEstado\u00bb elige el estado (por defecto, \u00abQuiero leer\u00bb) y pulsa \u00abGuardar libro\u00bb.

[[CAPTURA: anadir_manual]]

\u26a0 Un libro creado a mano no trae la portada de la edici\u00f3n por s\u00ed solo: para que se rellene sola, escribe el ISBN en \u00abISBN (para portada autom\u00e1tica)\u00bb, o a\u00f1ade tu propia portada.

\u2139 La cuarta opci\u00f3n de la hoja, \u00abA\u00f1adir varios\u00bb, sirve para escanear seguido, pegar una lista o marcar varios resultados.

## Relacionadas

- [C\u00f3mo cambiar el estado de un libro](/es/guias/cambiar-estado-libro/)
- [C\u00f3mo cronometrar una sesi\u00f3n de lectura](/es/guias/cronometrar-una-sesion/)
- [Libros, c\u00f3mics, manga y audiolibros](/es/guias/formatos-de-libro/)
- [Ediciones de un libro](/es/guias/ediciones-de-un-libro/)
'''.replace('\u00abltima', '\u00ab\u00daltima')

FULL[('en', 'add-a-book')] = '''
## Search the catalog

The fastest way if you know the title or the author. On the \u201cAdd a book\u201d sheet it is the option marked Recommended.

1. Tap \u201c+\u201d in the header of the home screen. The \u201cAdd a book\u201d sheet opens (\u201cChoose how you want to start.\u201d).
2. Choose \u201cSearch the catalog\u201d.
3. Type the title, the author or the ISBN in \u201cTitle, author, ISBN\u2026\u201d and tap \u201cSearch\u201d. At the top you have the \u201cBooks\u201d, \u201cComic / manga\u201d and \u201cAudiobook\u201d tabs, each with its own counter.
4. Look at the results: each one shows a cover, pages, year and, when there are several, \u201cN editions\u201d. Tap \u201c+\u201d on the one you want. The list can take a few seconds to fill in.

[[CAPTURA: anadir_menu]]

[[CAPTURA: anadir_resultados]]

\u2139 Searching the catalog for new books needs an internet connection. Most of the rest of the app works offline.

## Scan the ISBN

Handy when you have the book in your hands and want the exact edition.

1. Tap \u201c+\u201d and choose \u201cScan barcode\u201d (\u201cPoint the camera at the book's ISBN\u201d). You can also use \u201cScan ISBN\u201d, in the TOOLS group of the side rail on the home screen or in the Quick menu (\u00b7\u00b7\u00b7).
2. The first time, the app asks for \u201cCamera permission\u201d. Tap \u201cContinue\u201d.
3. Point the camera at the barcode. The app says: \u201cPoint at the book's ISBN\u201d.
4. If it recognises it, you will see \u201cScanned ISBN\u201d and the book ready to save. If there is no match, you will see \u201cEdition not found\u201d: try searching by title or add the book by hand.

[[CAPTURA: escanear_isbn]]

\u2139 Scanning the ISBN also needs a connection to find the edition in the catalog.

## Add it by hand

For editions that are not in the catalog (rare editions, zines, your own books).

1. Tap \u201c+\u201d and choose \u201cAdd it manually\u201d. The \u201cNew book\u201d form opens.
2. Pick the format in the tabs (Books, Comic / manga, Audiobook) and, if you like, tap \u201c+ Add cover\u201d.
3. Fill in the details: \u201cTitle *\u201d (required), \u201cAuthor\u201d, \u201cSaga\u201d and \u201cNo.\u201d, \u201cPages (optional)\u201d, \u201cFunctional pages (optional)\u201d (with \u201cFirst page\u201d and \u201cLast page\u201d), \u201cGenre (up to 2)\u201d, \u201cEdition language\u201d, \u201cEdition country\u201d, \u201cISBN (for automatic cover)\u201d and \u201cComment\u201d.
4. Under \u201cStatus\u201d pick the status (\u201cWant to read\u201d by default) and tap \u201cSave book\u201d.

[[CAPTURA: anadir_manual]]

\u26a0 A book created by hand does not get its edition cover on its own: to have it filled in automatically, type the ISBN in \u201cISBN (for automatic cover)\u201d, or add your own cover.

\u2139 The fourth option on the sheet, \u201cAdd several\u201d, is for scanning in a row, pasting a list or picking several results.

## Related

- [How to change a book's status](/guides/change-book-status/)
- [How to time a reading session](/guides/time-a-reading-session/)
- [Books, comics, manga and audiobooks](/guides/book-formats/)
- [Book editions](/guides/book-editions/)
'''

FULL[('es', 'cambiar-estado-libro')] = '''
## Los seis estados

Cada libro est\u00e1 siempre en uno de estos estados, que ves como pesta\u00f1as en el inicio (cada una con su contador):

- Leyendo
- Le\u00eddo
- Releyendo
- Quiero leer
- Pausado (nuevo en la 3.9)
- Abandonado

\u2139 \u00abPausado\u00bb es para los libros que dejas aparcados sin darlos por perdidos. En la 3.9 lleg\u00f3 junto con la lectura no lineal, pensada para antolog\u00edas y libros que no lees de principio a fin.

## Cambiar el estado desde la ficha

1. Abre el libro desde tu biblioteca.
2. Toca la p\u00edldora de estado, arriba a la derecha: muestra el estado actual (por ejemplo, \u00abLeyendo\u00bb).
3. En el men\u00fa \u00abCambiar estado\u00bb elige el nuevo: Leyendo, Le\u00eddo, Releyendo, Quiero leer, Pausado o Abandonado.

[[CAPTURA: libro_estado]]

[[CAPTURA: libro_cambiar_estado]]

\u2139 \u00abCambiar estado\u00bb no est\u00e1 en el men\u00fa de acciones (\u22ee) de la ficha: se abre siempre con la p\u00edldora.

## Abandonar un libro

El men\u00fa \u22ee (\u00abACCIONES\u00bb) tiene \u00abAbandonar libro\u00bb, en rojo, junto a \u00abCompartir este libro\u00bb, \u00abCompartir estad\u00edsticas\u00bb, \u00abMostrar en widget\u00bb, \u00abCambiar formato\u00bb, \u00abMen\u00fa r\u00e1pido\u00bb y \u00abEliminar libro\u00bb.

[[CAPTURA: libro_acciones]]

\u26a0 \u00abEliminar libro\u00bb, tambi\u00e9n en rojo, no es lo mismo que abandonarlo: l\u00e9elo bien antes de confirmar.

\u2139 En las pruebas, tras iniciar, pausar, reanudar, detener y guardar una sesi\u00f3n en un libro que estaba en \u00abLeyendo\u00bb, el estado sigui\u00f3 en \u00abLeyendo\u00bb.

## Relacionadas

- [Lectura no lineal](/es/guias/lectura-no-lineal/)
- [C\u00f3mo a\u00f1adir un libro](/es/guias/anadir-un-libro/)
- [C\u00f3mo cronometrar una sesi\u00f3n de lectura](/es/guias/cronometrar-una-sesion/)
- [Valorar un libro](/es/guias/valorar-un-libro/)
'''

FULL[('en', 'change-book-status')] = '''
## The six statuses

Every book is always in one of these statuses, which you see as tabs on the home screen (each with its own counter):

- Reading
- Finished
- Rereading
- Want to read
- Paused (new in 3.9)
- Dropped

\u2139 \u201cPaused\u201d is for books you set aside without giving up on them. In 3.9 it arrived together with non-linear reading, meant for anthologies and books you do not read cover to cover.

## Change the status from the book page

1. Open the book from your library.
2. Tap the status pill at the top right: it shows the current status (for example, \u201cReading\u201d).
3. In the \u201cChange status\u201d menu pick the new one: Reading, Finished, Rereading, Want to read, Paused or Dropped.

[[CAPTURA: libro_estado]]

[[CAPTURA: libro_cambiar_estado]]

\u2139 \u201cChange status\u201d is not in the actions menu (\u22ee) of the book page: it always opens from the pill.

## Drop a book

The \u22ee menu (\u201cACTIONS\u201d) has \u201cDrop book\u201d, in red, next to \u201cShare this book\u201d, \u201cShare statistics\u201d, \u201cShow on widget\u201d, \u201cChange format\u201d, \u201cQuick menu\u201d and \u201cDelete book\u201d.

[[CAPTURA: libro_acciones]]

\u26a0 \u201cDelete book\u201d, also in red, is not the same as dropping it: read it carefully before you confirm.

\u2139 In our tests, after starting, pausing, resuming, stopping and saving a session on a book that was in \u201cReading\u201d, the status stayed on \u201cReading\u201d.

## Related

- [Non-linear reading](/guides/non-linear-reading/)
- [How to add a book](/guides/add-a-book/)
- [How to time a reading session](/guides/time-a-reading-session/)
- [How to rate a book](/guides/rate-a-book/)
'''

FULL[('es', 'cronometrar-una-sesion')] = '''
## Empezar la sesi\u00f3n

1. Pulsa el icono del cron\u00f3metro en la cabecera del inicio. Se abre \u00abIniciar sesi\u00f3n de lectura\u00bb con la lista de tus libros.
2. Pulsa el play verde del libro que vas a leer. (Tambi\u00e9n puedes empezar desde la ficha del libro, con el bot\u00f3n de play del bloque \u00abCrono de lectura\u00bb.)
3. En \u00ab\u00bfC\u00f3mo quieres leer?\u00bb (\u00abElige el tipo de sesi\u00f3n.\u00bb) elige \u00abSesi\u00f3n normal\u00bb (\u00abEl crono de siempre, en la ficha del libro.\u00bb). La \u00abSesi\u00f3n inmersiva\u00bb es Pro y tiene su propia gu\u00eda.
4. La primera vez aparece \u00abUn ajuste importante\u00bb: \u00abDesactiva la optimizaci\u00f3n de bater\u00eda para que el cron\u00f3metro nunca se detenga.\u00bb Puedes elegir \u00abAhora no\u00bb o \u00abAbrir ajustes de bater\u00eda\u00bb.
5. El cron\u00f3metro arranca: la hoja pasa a \u00abSesi\u00f3n de lectura\u00bb y la ficha del libro muestra un reloj, el tiempo y el texto \u00abLeyendo\u2026\u00bb.

[[CAPTURA: crono_tipo]]

[[CAPTURA: crono_bateria]]

[[CAPTURA: crono_leyendo]]

## Pausar y reanudar

1. Para parar un momento, pulsa el bot\u00f3n naranja de pausa. El estado pasa a \u00abPausado\u00bb y el tiempo se pone naranja.
2. Para seguir, pulsa el bot\u00f3n verde de play.

[[CAPTURA: crono_pausado]]

## Detener y guardar la sesi\u00f3n

1. Pulsa el bot\u00f3n rojo (el cuadrado) para detener el cron\u00f3metro. Se abre \u00abBuena sesi\u00f3n de lectura\u00bb.
2. Comprueba la \u00abFecha\u00bb y elige c\u00f3mo registras el avance: \u00abP\u00e1ginas\u00bb o \u00abPorcentaje (%)\u00bb. Ver\u00e1s el \u00abTiempo registrado\u00bb.
3. \u00abP\u00e1gina inicial\u00bb viene rellena con la \u00faltima p\u00e1gina que le\u00edste; escribe la \u00abP\u00e1gina final\u00bb. Al hacerlo la app calcula el ritmo de la sesi\u00f3n (por ejemplo, \u00ab6 p\u00e1ginas \u00b7 6,0 p\u00e1gs/min\u00bb).
4. Si has terminado el libro, marca \u00abLo he terminado\u00bb.
5. Con los chips \u00abComentario de sesi\u00f3n\u00bb, \u00abNotas\u00bb y \u00abCitas\u00bb puedes apuntar lo que te llam\u00f3 la atenci\u00f3n; el campo \u00abComentario (opcional)\u00bb pregunta \u00ab\u00bfC\u00f3mo ha ido esta sesi\u00f3n?\u00bb.
6. Pulsa \u00abGuardar\u00bb. Ver\u00e1s \u00abSesi\u00f3n guardada\u00bb y la sesi\u00f3n aparece en el \u00abHistorial de sesiones\u00bb del libro.

[[CAPTURA: crono_guardar]]

[[CAPTURA: crono_guardada]]

\u26a0 \u00abDescartar\u00bb (en rojo) sale sin guardar: la app pregunta antes si quieres salir sin guardar la sesi\u00f3n o seguir editando, y dice que podr\u00e1s recuperarla la pr\u00f3xima vez que intentes guardar una sesi\u00f3n.

\u2139 Registras el avance en p\u00e1ginas o en porcentaje. En audiolibros, adem\u00e1s, puedes anotar el tiempo escuchado.

## Retomar un cron\u00f3metro en marcha

Si la sesi\u00f3n se queda sin guardar, al volver la app pregunta \u00ab\u00bfRetomar el cron\u00f3metro?\u00bb. Tienes dos caminos: \u00abRetomar (\u2026)\u00bb para seguir con la sesi\u00f3n donde estaba, o \u00abEmpezar de cero\u00bb.

\u26a0 \u00abEmpezar de cero\u00bb descarta el tiempo que llevaba la sesi\u00f3n anterior. Pulsa con cuidado.

## Despu\u00e9s de guardar

Si te equivocaste de p\u00e1gina o de minutos, abre el \u00abHistorial de sesiones\u00bb del libro y toca el l\u00e1piz de la sesi\u00f3n: se abre \u00abEditar sesi\u00f3n\u00bb, con \u00abFecha (dd-MM-aaaa)\u00bb, \u00abP\u00e1gina inicio\u00bb, \u00abP\u00e1gina fin\u00bb, \u00abMinutos (opcional)\u00bb y \u00abNota (opcional)\u00bb. Las notas y citas se apuntan al guardar la sesi\u00f3n, no aqu\u00ed.

[[CAPTURA: editar_sesion]]

## Tu ritmo por libro

Con cada sesi\u00f3n (tiempo y p\u00e1ginas) Lecturameter calcula tu ritmo en p\u00e1ginas por minuto en ese libro. Con \u00e9l te dice cu\u00e1nto te falta: \u00abA tu ritmo, \u2248 X para terminarlo\u00bb.

\u2139 El ritmo es por libro, no global: leer un manga y una novela densa da velocidades muy distintas, y mezclarlas no dice nada \u00fatil.

\u2139 Cuantas m\u00e1s sesiones cronometradas tengas, m\u00e1s fiable es la estimaci\u00f3n.

## Relacionadas

- [C\u00f3mo usar el modo inmersivo (Pro)](/es/guias/modo-inmersivo/)
- [A\u00f1adir una sesi\u00f3n a mano](/es/guias/anadir-sesion-a-mano/)
- [Editar una sesi\u00f3n](/es/guias/editar-una-sesion/)
- [Registrar en porcentaje](/es/guias/registrar-en-porcentaje/)
'''

FULL[('en', 'time-a-reading-session')] = '''
## Start the session

1. Tap the timer icon in the header of the home screen. \u201cStart a reading session\u201d opens with the list of your books.
2. Tap the green play button on the book you are about to read. (You can also start from the book page, with the play button in the \u201cReading timer\u201d block.)
3. In \u201cHow do you want to read?\u201d (\u201cChoose your session type.\u201d) pick \u201cNormal session\u201d (\u201cThe usual timer, right on the book page.\u201d). \u201cImmersive session\u201d is Pro and has its own guide.
4. The first time you will see \u201cOne important setting\u201d: \u201cTurn off battery optimization so the timer never stops.\u201d You can choose \u201cNot now\u201d or \u201cOpen battery settings\u201d.
5. The timer starts: the sheet changes to the reading session and the book page shows a clock, the time and the text \u201cReading\u2026\u201d.

[[CAPTURA: crono_tipo]]

[[CAPTURA: crono_bateria]]

[[CAPTURA: crono_leyendo]]

## Pause and resume

1. To stop for a moment, tap the orange pause button. The state changes to \u201cPaused\u201d and the time turns orange.
2. To carry on, tap the green play button.

[[CAPTURA: crono_pausado]]

## Stop and save the session

1. Tap the red button (the square) to stop the timer. \u201cGreat reading session\u201d opens.
2. Check the date and choose how you log your progress: \u201cPages\u201d or \u201cPercentage (%)\u201d. You will see the \u201cRecorded time\u201d.
3. \u201cStarting page\u201d is pre-filled with the last page you read; type the \u201cEnd page\u201d. The app then works out the pace of the session.
4. If you have finished the book, tick \u201cI've finished it\u201d.
5. With the chips \u201cSession comment\u201d, \u201cNotes\u201d and \u201cQuotes\u201d you can jot down what stood out; the \u201cComment (optional)\u201d field asks \u201cHow did this session go?\u201d.
6. Tap \u201cAccept\u201d. You will see \u201cSession saved\u201d and the session appears in the book's \u201cSession history\u201d.

[[CAPTURA: crono_guardar]]

[[CAPTURA: crono_guardada]]

\u26a0 \u201cDiscard\u201d (in red) leaves without saving: the app first asks whether you want to leave without saving the session or keep editing, and says you can recover it the next time you try to save a session.

\u2139 You log your progress in pages or in percentage. For audiobooks you can also log the listening time.

## Resume a running timer

If a session is left unsaved, when you come back the app asks \u201cResume the timer?\u201d. You have two options: \u201cResume (\u2026)\u201d to carry on with the session where it was, or \u201cStart over\u201d.

\u26a0 \u201cStart over\u201d discards the time the previous session had accumulated. Tap with care.

## After saving

If you got the page or the minutes wrong, open the book's \u201cSession history\u201d and tap the pencil on the session: \u201cEdit session\u201d opens, with \u201cDate (dd-MM-yyyy)\u201d, \u201cStarting page\u201d, \u201cEnd page\u201d, \u201cMinutes (optional)\u201d and \u201cNote (optional)\u201d. Notes and quotes are added when you save the session, not here.

[[CAPTURA: editar_sesion]]

## Your pace per book

With each session (time and pages) Lecturameter calculates your pace in pages per minute for that book. From it, the app tells you how much is left: \u201cAt your pace, \u2248 X to finish it\u201d.

\u2139 The pace is per book, not global: a manga and a dense novel give very different speeds, and mixing them tells you nothing useful.

\u2139 The more timed sessions you have, the more reliable the estimate.

## Related

- [How to use immersive mode (Pro)](/guides/immersive-mode/)
- [Add a session manually](/guides/add-session-manually/)
- [Edit a session](/guides/edit-a-session/)
- [Log progress in percent](/guides/log-progress-percent/)
'''

FULL[('es', 'modo-inmersivo')] = '''
## Qu\u00e9 necesitas

El cron\u00f3metro inmersivo es una funci\u00f3n Pro. Pro es una compra \u00fanica de 4,99 \u20ac, no una suscripci\u00f3n, y vale igual en Android y en iPhone. Dentro de la app tienes 7 d\u00edas de prueba gratis, sin tarjeta.

\u2139 El cron\u00f3metro normal es gratis. La \u00abSesi\u00f3n inmersiva\u00bb (\u00abPantalla completa con m\u00fasica\u00bb) lleva la etiqueta PRO.

## C\u00f3mo llegar a la sesi\u00f3n inmersiva

1. Pulsa el icono del cron\u00f3metro en la cabecera del inicio. Se abre \u00abIniciar sesi\u00f3n de lectura\u00bb.
2. Pulsa el play verde del libro que vas a leer.
3. En \u00ab\u00bfC\u00f3mo quieres leer?\u00bb elige \u00abSesi\u00f3n inmersiva\u00bb.
4. Si todav\u00eda no tienes Pro, se abre la pantalla \u00abLecturameter Pro\u00bb (\u00abPago \u00fanico \u00b7 sin suscripci\u00f3n \u00b7 sin anuncios\u00bb), con la lista \u00abQU\u00c9 DESBLOQUEA\u00bb, donde figura la sesi\u00f3n inmersiva.

[[CAPTURA: crono_tipo]]

[[CAPTURA: inmersivo]]

## Durante la sesi\u00f3n

Estas son las etiquetas que usa la pantalla inmersiva:

- \u00abSESI\u00d3N DE LECTURA\u00bb: pulsa \u00abIniciar\u00bb para empezar.
- \u00abLEYENDO\u00bb: el estado mientras lees.
- \u00ab\u00bfNo molestar mientras lees?\u00bb: puedes elegir \u00abActivar\u00bb o \u00abNo, gracias\u00bb.
- \u00abPausar\u00bb: para parar un momento.
- \u00abTerminar sesi\u00f3n\u00bb: para acabar; al guardar ver\u00e1s \u00abSesi\u00f3n guardada\u00bb.
- \u00abCerrar\u00bb: para salir de la pantalla inmersiva.

## Relacionadas

- [C\u00f3mo cronometrar una sesi\u00f3n de lectura](/es/guias/cronometrar-una-sesion/)
- [Pro y temas](/es/guias/pro-y-temas/)
- [Editar una sesi\u00f3n](/es/guias/editar-una-sesion/)
- [Cambiar de tema](/es/guias/cambiar-de-tema/)
'''

FULL[('en', 'immersive-mode')] = '''
## What you need

The immersive timer is a Pro feature. Pro is a one-time purchase of \u20ac4.99, not a subscription, and it works the same on Android and iPhone. Inside the app you get a 7-day free trial, no card needed.

\u2139 The normal timer is free. The \u201cImmersive session\u201d (\u201cFull screen with music\u201d) carries the PRO label.

## How to get to the immersive session

1. Tap the timer icon in the header of the home screen. \u201cStart a reading session\u201d opens.
2. Tap the green play button on the book you are about to read.
3. In \u201cHow do you want to read?\u201d choose \u201cImmersive session\u201d.
4. If you do not have Pro yet, the \u201cLecturameter Pro\u201d screen opens (\u201cOne-time payment \u00b7 no subscription \u00b7 no ads\u201d), with the list of what it unlocks, where the immersive session appears.

[[CAPTURA: crono_tipo]]

[[CAPTURA: inmersivo]]

## During the session

These are the labels the immersive screen uses:

- \u201cREADING SESSION\u201d: tap \u201cStart\u201d to begin.
- \u201cREADING\u201d: the state while you read.
- \u201cDo Not Disturb while you read?\u201d: you can choose \u201cTurn on\u201d or \u201cNo, thanks\u201d.
- \u201cPause\u201d: to stop for a moment.
- \u201cEnd session\u201d: to finish; when it saves you will see \u201cSession saved\u201d.
- \u201cClose\u201d: to leave the immersive screen.

## Related

- [How to time a reading session](/guides/time-a-reading-session/)
- [Pro and single themes](/guides/pro-and-themes/)
- [Edit a session](/guides/edit-a-session/)
- [Change the theme](/guides/change-theme/)
'''

FULL[('es', 'traer-tu-biblioteca')] = '''
## D\u00f3nde empezar

Hay dos formas de abrir el asistente de importaci\u00f3n.

1. **En la bienvenida.** Al abrir la app por primera vez, Pagi te pregunta qu\u00e9 quieres hacer. Elige \u00abVengo de otra app\u00bb.
2. **M\u00e1s tarde, desde Ajustes.** Ve a Ajustes \u2192 \u00abDatos y copias\u00bb \u2192 \u00abCopias de seguridad\u00bb, busca el grupo \u00abTRAER LIBROS DE OTRA APP\u00bb, pulsa \u00abTraer libros de otra app\u00bb (\u00abTe guiamos paso a paso seg\u00fan la app de origen\u00bb) y despu\u00e9s \u00abAbrir el asistente\u00bb.

[[CAPTURA: copias_traer]]

\u2139 Si ya tienes el archivo CSV a mano, hay un atajo: \u00abSeleccionar un archivo CSV directamente\u00bb.

## Elige de d\u00f3nde vienes

1. El asistente abre el \u00abPaso 1 de 4\u00bb (\u00abDime d\u00f3nde guardas tus lecturas y yo me encargo del resto\u00bb) con una tarjeta por fuente:
   - Goodreads (Exportaci\u00f3n CSV)
   - StoryGraph (Exportaci\u00f3n CSV)
   - Bookmory (Archivo XLSX)
   - Fable / ShelfBridge (CSV mediante extensi\u00f3n)
   - Otras apps (Babelio, Pagebound, Book Tracker, Bookshelf, Delibrista\u2026)
   - Un CSV de Lecturameter
2. Toca la tarjeta de tu app. Llegas al \u00abPaso 2 de 4\u00bb, titulado \u00abAs\u00ed se exporta desde\u2026\u00bb, con cuatro pasos numerados y el bot\u00f3n \u00abElegir archivo CSV\u00bb. En Bookmory, el bot\u00f3n que aparece es \u00abTengo un Excel (.xlsx)\u00bb.
3. Elige el archivo. En el \u00abPaso 3 de 4\u00bb, \u00abEsto es lo que voy a traer\u00bb, ves tres recuadros: \u00abNuevos\u00bb, \u00abYa en tu biblioteca\u00bb y \u00abRevisar\u00bb, con la lista de libros debajo.
4. Pulsa \u00abImportar N libros\u00bb. Si te has equivocado de archivo, pulsa \u00abElegir otro archivo\u00bb.
5. La app pasa a \u00ab\u00a1Listo!\u00bb (\u00abYa tienes tus N libros de\u2026 en Lecturameter.\u00bb) con el bot\u00f3n \u00abVer mi biblioteca\u00bb.

[[CAPTURA: asistente_fuentes]]

[[CAPTURA: asistente_revisar]]

## Lo que hay que saber

- Goodreads y Bookmory (Excel .xlsx) tienen lector propio.
- StoryGraph, Fable, Otras apps y el CSV de Lecturameter se leen con el lector gen\u00e9rico de CSV (formato tipo Goodreads). La app lo avisa: \u00abA\u00fan estamos ajustando esta fuente; el archivo se leer\u00e1 con nuestro parser gen\u00e9rico.\u00bb
- Viajan libros, estados o estanter\u00edas, valoraciones, fechas y, si el fichero las trae, rese\u00f1as y notas personales.
- No viajan amigos, comentarios, likes ni grupos: no est\u00e1n en los ficheros de exportaci\u00f3n.
- No hace falta cuenta. El fichero se queda en tu m\u00f3vil.

\u26a0 Los libros que ya ten\u00edas no se tocan: aparecen como \u00abYa en tu biblioteca\u00bb (\u00abNo se importan y no se cambia nada\u00bb). Si faltan portadas, fechas o rese\u00f1as, los libros entran igual y la app te avisa de lo que quede pendiente.

## Gu\u00edas por app

- [Importar Goodreads](/es/blog/importar-goodreads-a-lecturameter/)
- [Importar StoryGraph](/es/blog/importar-storygraph-a-lecturameter/)
- [Importar Bookmory](/es/blog/importar-bookmory-a-lecturameter/)
- [Importar Fable y otras apps](/es/blog/importar-fable-y-otras-apps/)

## Relacionadas
- [Copia de seguridad](/es/guias/copia-de-seguridad/)
- [Exportar CSV](/es/guias/exportar-csv/)
- [Exportar tu biblioteca de Goodreads](/es/blog/exportar-biblioteca-goodreads/)
'''

FULL[('en', 'import-library')] = '''
## Where to start

There are two ways to open the import assistant.

1. **At the welcome screen.** When you open the app for the first time, Pagi asks what you want to do. Choose \u201cI'm coming from another app\u201d.
2. **Later, from Settings.** Go to Settings \u2192 \u201cData and backups\u201d \u2192 \u201cBackups\u201d, find the \u201cBRING BOOKS FROM ANOTHER APP\u201d group, tap \u201cBring books from another app\u201d and then \u201cOpen the assistant\u201d.

[[CAPTURA: copias_traer]]

\u2139 If you already have the CSV file at hand, there is a shortcut: \u201cPick a CSV file directly\u201d.

## Pick where you come from

1. The assistant opens \u201cStep 1 of 4\u201d with one card per source:
   - Goodreads (CSV export)
   - StoryGraph (CSV export)
   - Bookmory (XLSX file)
   - Fable / ShelfBridge (CSV via extension)
   - Other apps (Babelio, Pagebound, Book Tracker, Bookshelf, Delibrista\u2026)
   - A Lecturameter CSV
2. Tap the card of your app. You reach \u201cStep 2 of 4\u201d, titled \u201cHow to export from\u2026\u201d, with four numbered steps and the \u201cPick CSV file\u201d button. For Bookmory, the button you see is \u201cI have an Excel file (.xlsx)\u201d.
3. Pick the file. On \u201cStep 3 of 4\u201d, \u201cThis is what I will bring in\u201d, you see three boxes: \u201cNew\u201d, \u201cAlready in your library\u201d and \u201cReview\u201d, with the list of books below.
4. Tap \u201cImport N books\u201d. If you picked the wrong file, tap \u201cChoose another file\u201d.
5. The app goes to \u201cDone!\u201d (\u201cYour N books from\u2026 are in Lecturameter.\u201d) with the \u201cSee my library\u201d button.

[[CAPTURA: asistente_fuentes]]

[[CAPTURA: asistente_revisar]]

## Good to know

- Goodreads and Bookmory (Excel .xlsx) have their own reader.
- StoryGraph, Fable, Other apps and the Lecturameter CSV are read with the generic CSV reader (Goodreads-style format). The app warns you: \u201cWe're still tuning this source; the file will be read with our generic parser.\u201d
- What comes across: books, statuses or shelves, ratings, dates and, if the file has them, reviews and personal notes.
- What does not: friends, comments, likes and groups, because they are not in the export files.
- No account needed. The file stays on your phone.

\u26a0 The books you already had are not touched: they show up as \u201cAlready in your library\u201d (\u201cThey are not imported and nothing changes\u201d). If covers, dates or reviews are missing, the books come in anyway and the app tells you what is left pending.

## Guides per app

- [Import Goodreads](/blog/import-goodreads-to-lecturameter/)
- [Import StoryGraph](/blog/import-storygraph-to-lecturameter/)
- [Import Bookmory](/blog/import-bookmory-to-lecturameter/)
- [Import Fable and other apps](/blog/import-fable-and-other-apps/)

## Related
- [Back up your data](/guides/backup-restore/)
- [Export your books to CSV](/guides/export-csv/)
- [How to export your Goodreads library](/blog/export-goodreads-library/)
'''

FULL[('es', 'copia-de-seguridad')] = '''
Tus datos viven en el m\u00f3vil y en tus copias, as\u00ed que conviene tener una. Todo est\u00e1 en Ajustes \u2192 \u00abDatos y copias\u00bb \u2192 \u00abCopias de seguridad\u00bb.

## Copia completa

La \u00abCopia completa\u00bb guarda \u00abTodos tus datos y configuraciones de Lecturameter\u00bb. Debajo ves el recuento de libros y sesiones y la \u00abltima copia\u00bb.

1. Abre Ajustes \u2192 \u00abDatos y copias\u00bb \u2192 \u00abCopias de seguridad\u00bb.
2. Baja hasta \u00abCOPIA DE SEGURIDAD COMPLETA\u00bb.
3. Pulsa \u00abGuardar localmente\u00bb para guardarla en tu carpeta de copias, o \u00abCompartir\u00bb para enviarla a otra app.
4. Cuando se guarda en el m\u00f3vil, la app avisa con \u00abCopia guardada en el m\u00f3vil\u00bb.

[[CAPTURA: copias_completa]]

## Copia autom\u00e1tica

1. En el mismo bloque, activa \u00abActivar copia de seguridad autom\u00e1tica\u00bb (\u00abCada 2h, en tu carpeta de copias\u00bb). En un m\u00f3vil con la 3.9, el interruptor aparec\u00eda ya activado.
2. Para cambiar cada cu\u00e1nto se hace, ve a Ajustes \u2192 \u00abDatos y copias\u00bb \u2192 \u00abFRECUENCIAS\u00bb \u2192 \u00abFrecuencias de copia de seguridad\u00bb y elige 2h, 4h, 6h, 8h o 10h (por defecto, 2h).
3. En \u00abCarpeta de copias\u00bb ves d\u00f3nde se guardan.

[[CAPTURA: copias_frecuencias]]

## Google Drive

Si quieres una copia fuera del m\u00f3vil, usa el bloque \u00abGOOGLE DRIVE\u00bb: \u00abCopia en Google Drive\u00bb (\u00abCopia autom\u00e1tica cada 2h + persiste tras reinstalar\u00bb) con el bot\u00f3n \u00abConectar con Google\u00bb. Una vez conectada la cuenta, \u00abSubir copia ahora\u00bb sube una copia. Los pasos completos est\u00e1n en la gu\u00eda [Copia en Google Drive](/es/guias/copia-en-google-drive/).

\u2139 Subir copias a la nube necesita conexi\u00f3n a internet.

## Tus libros en CSV

El grupo \u00abMIS LIBROS (CSV)\u00bb tiene \u00abExportar a CSV\u00bb (\u00abFormato compatible con Goodreads y Storygraph\u00bb), con el recuento de Terminados, Leyendo, Pendientes y Total, y los botones \u00abCompartir\u00bb y \u00abGuardar localmente\u00bb. Tambi\u00e9n puedes activar \u00abActivar copia CSV autom\u00e1tica\u00bb (\u00abCon cada copia JSON, en tu carpeta de copias\u00bb). M\u00e1s detalle en [Exportar CSV](/es/guias/exportar-csv/).

\u2139 El CSV guarda tus libros, no toda la configuraci\u00f3n. Para guardarlo todo, usa la copia completa.

## Restaurar

El bot\u00f3n \u00abRestaurar copia de seguridad\u00bb est\u00e1 en el bloque \u00abCOPIA DE SEGURIDAD COMPLETA\u00bb, bajo \u00abCompartir\u00bb y \u00abGuardar localmente\u00bb. Al pulsarlo eliges el archivo de la copia; la app te muestra «Elige qué restaurar» y, al pulsar «Restaurar», termina con «Todo de vuelta.» y «Tu Lecturameter está como lo dejaste el…». Pulsa «Entrar en mi biblioteca». Si guardaste la copia en Google Drive, usa «Restaurar desde Drive».

\u26a0 Si tienes copias o datos que no quieres perder, haz una copia nueva antes de restaurar otra.

## Relacionadas
- [Copia en Google Drive](/es/guias/copia-en-google-drive/)
- [Exportar CSV](/es/guias/exportar-csv/)
- [Traer tu biblioteca de otra app](/es/guias/traer-tu-biblioteca/)
'''.replace('\u00abltima', '\u00ab\u00daltima')

FULL[('en', 'backup-restore')] = '''
Your data lives on your phone and in your backups, so it is worth having one. Everything is in Settings \u2192 \u201cData and backups\u201d \u2192 \u201cBackups\u201d.

## Full backup

The \u201cFull backup\u201d saves all your Lecturameter data and settings. Below it you see the count of books and sessions and the last backup.

1. Open Settings \u2192 \u201cData and backups\u201d \u2192 \u201cBackups\u201d.
2. Scroll down to the full backup block.
3. Tap \u201cSave locally\u201d to save it in your backup folder, or \u201cShare\u201d to send it to another app.
4. When it is saved on the phone, the app says \u201cBackup saved to phone\u201d.

## Automatic backup

1. In the same block, turn on \u201cEnable automatic backup\u201d (\u201cEvery 2h, in your backup folder\u201d). On a phone with 3.9 the switch showed up already on.
2. To change how often it runs, go to Settings \u2192 \u201cData and backups\u201d \u2192 \u201cBackup frequency\u201d and pick 2h, 4h, 6h, 8h or 10h (2h by default).
3. \u201cBackup folder\u201d shows where they are saved.

## Google Drive

If you want a copy outside the phone, use the Google Drive block: \u201cGoogle Drive backup\u201d with the \u201cConnect with Google\u201d button. Once the account is connected, \u201cUpload backup now\u201d uploads a copy. The full steps are in the guide [Back up to Google Drive](/guides/drive-backup/).

\u2139 Uploading backups to the cloud needs an internet connection.

## Your books as CSV

The \u201cMY BOOKS (CSV)\u201d group has \u201cExport to CSV\u201d, with the count of finished, reading and pending books and the total, and the \u201cShare\u201d and \u201cSave locally\u201d buttons. You can also turn on the automatic CSV backup (\u201cWith every JSON backup, in your backup folder\u201d). More detail in [Export your books to CSV](/guides/export-csv/).

\u2139 The CSV saves your books, not all your settings. To save everything, use the full backup.

## Restore

The \u201cRestore from backup\u201d button is in the full backup block, below \u201cShare\u201d and \u201cSave locally\u201d. Tap it and pick the backup file; the app shows “Choose what to restore” and, after you tap “Restore”, finishes with “Back in one piece.” and “Your Lecturameter is right where you left it on…”. Tap “Enter my library”. If you saved the backup to Google Drive, use “Restore from Drive”.

\u26a0 If you have backups or data you do not want to lose, make a new backup before restoring another one.

## Related
- [Back up to Google Drive](/guides/drive-backup/)
- [Export your books to CSV](/guides/export-csv/)
- [Bring your library from another app](/guides/import-library/)
'''

# ---------------------------------------------------------------- parches de las entradas de blog
PARA_DONE = {
    'es': ('Al pulsar \u00abImportar N libros\u00bb, la app pasa casi enseguida a \u00ab\u00a1Listo!\u00bb, con un mensaje del tipo '
           '\u00abYa tienes tus N libros de %s en Lecturameter.\u00bb y el bot\u00f3n \u00abVer mi biblioteca\u00bb. Tambi\u00e9n sale un aviso de '
           '\u00abImportaci\u00f3n terminada\u00bb.'),
    'en': ('When you tap \u201cImport N books\u201d, the app goes almost straight to \u201cDone!\u201d, with a message along the lines of '
           '\u201cYour N books from %s are in Lecturameter.\u201d and the \u201cSee my library\u201d button. An \u201cImport finished\u201d '
           'notice also appears.'),
}
AFTER = {
    'es': ('Despu\u00e9s de importar', 'La importaci\u00f3n termina en \u00ab\u00a1Listo!\u00bb. Si queda algo por completar, como fechas de inicio o '
           'portadas pendientes, la app te lo indica en \u00abQuedan por revisar\u00bb y puedes completarlo con calma desde tu biblioteca. '
           'Las portadas pueden seguir cargando en segundo plano.\n\nSi faltan portadas, fechas o rese\u00f1as, tus libros entran igual. '
           'Te avisar\u00e9 de lo que quede pendiente.'),
    'en': ('After importing', 'The import ends on \u201cDone!\u201d. If something is left to complete, such as start dates or pending '
           'covers, the app points it out under \u201cStill to review\u201d and you can complete it at your own pace from your library. '
           'Covers may keep loading in the background.\n\nIf covers, dates or reviews are missing, your books are imported anyway. '
           'I\u2019ll let you know what\u2019s left pending.'),
}
SRC_NAME = {'igr': 'Goodreads', 'isg': 'StoryGraph', 'ibm': 'Bookmory'}


def paragraphs(md):
    return re.split(r'\n\s*\n', md)


def para_replace(md, must_all, new):
    out, hit = [], False
    for p in paragraphs(md):
        t = p.lstrip()
        if all(k in p for k in must_all) and not t.startswith(('-', '|', '#', '[[', '1.')):
            hit = True
            if new:
                out.append(new)
        else:
            out.append(p)
    return '\n\n'.join(out), hit


def sect_replace(md, heading, body):
    m = re.search(r'^## %s\s*\n' % re.escape(heading), md, re.M)
    if not m:
        return md, False
    n = re.search(r'^## ', md[m.end():], re.M)
    end = m.end() + n.start() if n else len(md)
    return md[:m.end()] + '\n' + body + '\n\n' + md[end:], True


def patch_blog(alias, lang, md):
    if alias in ('igr', 'isg', 'ibm', 'ifb'):
        key = ('Saving your library',) if lang == 'en' else ('Guardando tu biblioteca',)
        md, _ = para_replace(md, key, '')
        if alias in SRC_NAME:
            keys = ('Done!', 'See my library') if lang == 'en' else ('\u00a1Listo!', 'Ver mi biblioteca')
            md, hit = para_replace(md, keys, PARA_DONE[lang] % SRC_NAME[alias])
            assert hit, (alias, lang, 'parrafo Listo')
        md, hit = sect_replace(md, *AFTER[lang])
        assert hit, (alias, lang, 'seccion despues')
    if alias == 'ibm':
        if lang == 'es':
            md = re.sub(r'Despu\u00e9s, seg\u00fan lo que tengas:\n+- Para la copia[^\n]*\n- Para un Excel[^\n]*',
                        'En esa pantalla, el bot\u00f3n que aparece es \u00abTengo un Excel (.xlsx)\u00bb: p\u00falsalo y elige tu archivo.', md)
            md = re.sub(r'- \*\*No s\u00e9 qu\u00e9 bot\u00f3n pulsar\.\*\*[^\n]*',
                        '- **No s\u00e9 qu\u00e9 bot\u00f3n pulsar.** En la pantalla de Bookmory, el bot\u00f3n es \u00abTengo un Excel (.xlsx)\u00bb.', md)
            md = re.sub(r'\[\[FALTA: pasos de soluci\u00f3n[^\]]*\]\]\.\s*', '', md)
        else:
            md = re.sub(r'Then, depending on what you have:\n+- For the Bookmory backup[^\n]*\n- For an Excel[^\n]*',
                        'On that screen, the button you see is "I have an Excel file (.xlsx)": tap it and pick your file.', md)
            md = re.sub(r'- \*\*I\'m not sure which button to press\.\*\*[^\n]*',
                        '- **I\'m not sure which button to press.** On the Bookmory screen, the button is "I have an Excel file (.xlsx)".', md)
            md = re.sub(r'\[\[FALTA: pasos de soluci\u00f3n[^\]]*\]\]\.\s*', '', md)
    if alias == 'igr':
        if lang == 'es':
            md = md.replace('Si el asistente no reconoce el archivo, [[FALTA: pasos de soluci\u00f3n cuando el asistente no reconoce un CSV de Goodreads]]. Mientras tanto, puedes escribirme a',
                            'Si el asistente no reconoce el archivo, puedes escribirme a')
        else:
            md = md.replace("If the wizard doesn't recognise the file, [[FALTA: pasos de soluci\u00f3n cuando el asistente no reconoce un CSV de Goodreads]]. In the meantime you can write to me at",
                            "If the wizard doesn't recognise the file, you can write to me at")
    if alias == 'isg':
        md = re.sub(r'\s*\[\[FALTA: lista de campos[^\]]*\]\]\.', '', md)
    if alias == 'iko':
        marker = '## Configurar KOReader' if lang == 'es' else '## Set up KOReader'
        assert marker in md
        md = md.replace(marker, '[[CAPTURA: ereader_paso1]]\n\n[[CAPTURA: ereader_paso2]]\n\n' + marker, 1)
    if alias in ('vgr', 'vsg', 'vbm'):
        ns, rest = NOT_STATED[lang], REST_NOT_STATED[lang]
        lines = []
        for ln in md.split('\n'):
            if ln.startswith('|') and '[[FALTA' in ln:
                cells = ln.split('|')
                for i, c in enumerate(cells):
                    if '[[FALTA' in c:
                        if re.fullmatch(r'\s*\[\[FALTA:[^\]]*\]\]\s*', c):
                            cells[i] = ' ' + ns + ' '
                        else:
                            cells[i] = re.sub(r';\s*\[\[FALTA:[^\]]*\]\]', rest, c)
                ln = '|'.join(cells)
            lines.append(ln)
        md = '\n'.join(lines)
        md = re.sub(r'^- 50 (idiomas|languages)[^\n]*\n', '', md, flags=re.M)
    return md


# ---------------------------------------------------------------- utilidades
def rd(path):
    with open(path, encoding='utf-8') as f:
        return f.read().replace('\r\n', '\n')


def jload(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def jdump(path, data):
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write('\n')


def split_fm(md):
    m = re.match(r'(---\n.*?\n---\n)', md, re.S)
    return m.group(1), md[m.end():]


def apply_generic(md, lang):
    fm, body = split_fm(md)
    for a, b in GEN[lang]:
        body = body.replace(a, b)
    if lang == 'en':
        body = re.sub(r'\u00ab([^\u00bb\n]*)\u00bb', '\u201c\\1\u201d', body)
        body = re.sub(r'"([^"\n]+)"', '\u201c\\1\u201d', body)
    return fm + body


def make_ctx(lang, guides, posts, published):
    gslug = {g['slug']: g['id'] for g in guides[lang]['guides']}
    pslug = {p['slug']: a for a, p in posts[lang].items()}
    for en_slug, a in BB.ALIAS.items():
        pslug[en_slug if lang == 'en' else BB.SLUG_ES.get(en_slug, en_slug)] = a
    pre = '' if lang == 'en' else 'es/'
    gdir = 'guides' if lang == 'en' else 'es/guias'
    bdir = 'blog' if lang == 'en' else 'es/blog'

    def link(url):
        m = re.match(r'^/(?:es/)?(guides|guias|blog)/([^/]+)/?$', url)
        if not m:
            return (url, None, None)
        kind, slug = m.group(1), m.group(2)
        if kind == 'blog':
            if slug not in pslug:
                return (None, None, None)
            return ('{{root}}%s/%s/' % (bdir, slug), 'post', pslug[slug])
        gid = gslug.get(slug)
        if gid is None:
            return (None, None, None)
        return ('{{root}}%s/%s/' % (gdir, slug) if gid in published else None, 'guide', gid)
    return {'lang': lang, 'link': link}


def drop_try_section(blocks):
    """Quita la seccion «Pruébalo» / «Try it» (h2 + lista de enlaces de tienda): el pie ya trae el
    CTA de descarga y Víctor no quiere dos llamadas a descargar seguidas (29-11-2026)."""
    out, skip = [], False
    for b in blocks:
        if b.get('type') == 'h2' and M.html.unescape(b.get('text', '')).strip() in ('Pruébalo', 'Try it'):
            skip = True
            continue
        if skip and b.get('type') == 'list':
            skip = False
            continue
        skip = False
        out.append(b)
    return out


def resolve_figures(blocks, lang, order, where, used, missing):
    """_captura -> figura (src) si el fichero existe en ese idioma; si no, se omite."""
    out = []

    def walk(bl):
        res = []
        for b in bl:
            if b.get('type') == 'figure' and '_captura' in b:
                key = b['_captura']
                if key not in SHOTS:
                    raise SystemExit('%s: captura desconocida %r' % (where, key))
                rel = '%s/%s/%s.webp' % (SHOT_DIR, lang, key)
                if os.path.exists(os.path.join(ROOT, rel)):
                    txt = SHOTS[key][0 if lang == 'es' else 1]
                    res.append({'type': 'figure', 'src': rel, 'alt': txt, 'caption': txt})
                    used.append(key)
                else:
                    missing.append('%s:%s' % (where, key))
            else:
                if b.get('type') == 'steps':
                    for it in b['items']:
                        if it.get('blocks'):
                            it['blocks'] = walk(it['blocks'])
                res.append(b)
        return res
    return walk(blocks)


def number_markers(md, keys, where):
    """Sustituye los [[CAPTURA: texto]] de un borrador conservado por claves, en orden."""
    it = iter(keys)
    n = [0]

    def sub(m):
        n[0] += 1
        try:
            k = next(it)
        except StopIteration:
            raise SystemExit('%s: mas marcadores de captura que claves' % where)
        if k is None:
            return ''
        ks = k if isinstance(k, list) else [k]
        return '\n\n'.join('[[CAPTURA: %s]]' % x for x in ks)
    out = re.sub(r'\[\[CAPTURA:[^\]]*\]\]', sub, md)
    if n[0] != len(keys):
        raise SystemExit('%s: %d marcadores y %d claves' % (where, n[0], len(keys)))
    return out


def main():
    guides = {l: jload(os.path.join(ROOT, 'i18n', 'guides', l + '.json')) for l in ('en', 'es')}
    posts = {l: jload(os.path.join(ROOT, 'i18n', 'blog_posts', l + '.json'))['posts'] for l in ('en', 'es')}
    published = set(GUIDES)
    used, missing = [], []
    figcount = {}

    # ---- guias
    for lang in ('es', 'en'):
        ctx = make_ctx(lang, guides, posts, published)
        by_id = {g['id']: g for g in guides[lang]['guides']}
        for gid, files in GUIDES.items():
            name = files[0 if lang == 'es' else 1]
            md = rd(os.path.join(TXT, lang, name + '.md'))
            fm, body = split_fm(md)
            if (lang, name) in FULL:
                md = fm + FULL[(lang, name)]
            else:
                md = number_markers(md, GUIDE_FIGS[gid], gid)
            md = apply_generic(md, lang)
            d = M.parse_md(md, ctx)
            g = by_id[gid]
            g['intro'] = d['intro'] or d['meta']['description']
            g['blocks'] = resolve_figures(d['blocks'], lang, None, lang + '/' + gid, used, missing)
            figcount[(lang, gid)] = sum(1 for b in json.dumps(g['blocks']).split('"type": "figure"')[1:])
    # ---- indice de guias
    for lang in ('es', 'en'):
        fname = 'guias_indice' if lang == 'es' else 'guides_index'
        idx = M.parse_index(apply_generic(rd(os.path.join(TXT, lang, fname + '.md')), lang))
        en_g = guides['en']['guides']
        cats = [c['id'] for c in guides['en']['categories']]
        assert len(idx['sections']) == len(cats), 'secciones del indice'
        by_id = {g['id']: g for g in guides[lang]['guides']}
        for cat, items in zip(cats, idx['sections']):
            ids = [g['id'] for g in en_g if g['category'] == cat]
            assert len(ids) == len(items), 'indice %s/%s: %d vs %d' % (lang, cat, len(ids), len(items))
            for gid, it in zip(ids, items):
                g = by_id[gid]
                if it['href']:
                    assert it['href'].rstrip('/').split('/')[-1] == g['slug'], (lang, gid, it['href'], g['slug'])
                g['title'] = M.html.unescape(M.inline(it['title']))
                g['summary'] = M.html.unescape(M.inline(it['summary'])).rstrip()
                if it['keywords']:
                    g['keywords'] = it['keywords']
        ui = guides[lang]['ui']
        ui['index_description'] = idx['meta']['description']
        ui['tagline'] = M.html.unescape(M.inline(idx['tagline']))
        jdump(os.path.join(ROOT, 'i18n', 'guides', lang + '.json'), guides[lang])

    # ---- blog
    for lang in ('es', 'en'):
        ctx = make_ctx(lang, guides, posts, published)
        for alias, files in POSTS.items():
            name = files[0 if lang == 'es' else 1]
            md = rd(os.path.join(TXT, lang, name + '.md'))
            fm, body = split_fm(md)
            md = patch_blog(alias, lang, md)
            md = number_markers(md, BLOG_FIGS[alias] if alias not in ('iko',) else [], alias) if alias != 'iko' else md
            md = apply_generic(md, lang)
            d = M.parse_md(md, ctx)
            p = posts[lang][alias] if alias in posts[lang] else {}
            old = posts['en'].get(alias, {})
            slug = p.get('slug') or old.get('slug') or name
            assert slug == name or not p.get('slug') or p['slug'] == name, (alias, lang, slug, name)
            new = {'slug': name, 'date': posts['en'].get(alias, {}).get('date', '2026-11-29'),
                   'title': M.html.unescape(M.inline(d['meta']['title'])),
                   'description': M.html.unescape(M.inline(d['meta']['description'])),
                   'og_description': M.html.unescape(M.inline(d['meta']['description'])),
                   'short_title': SHORT[lang][alias], 'tagline': TAGLINE[lang][alias]}
            blocks = ([{'type': 'p', 'text': d['intro']}] if d['intro'] else []) + d['blocks']
            blocks = drop_try_section(blocks)
            new['blocks'] = resolve_figures(blocks, lang, None, lang + '/' + alias, used, missing)
            posts[lang][alias] = new
            figcount[(lang, alias)] = json.dumps(new['blocks']).count('"type": "figure"')
    for lang in ('en', 'es'):
        jdump(os.path.join(ROOT, 'i18n', 'blog_posts', lang + '.json'), {'posts': posts[lang]})

    # ---- prensa
    import_press()
    print('figuras:', {'%s/%s' % k: v for k, v in sorted(figcount.items())})
    print('capturas no disponibles en ese idioma (omitidas):', len(missing))


# ---------------------------------------------------------------- prensa
def import_press():
    for lang, fname in (('es', 'prensa'), ('en', 'press')):
        pth = os.path.join(ROOT, 'i18n', 'press', lang + '.json')
        cur = jload(pth)
        meta, body = M.split_front(apply_generic(rd(os.path.join(TXT, lang, fname + '.md')), lang))
        secs, name = {}, None
        for ln in body.split('\n'):
            m = re.match(r'^## (.*)$', ln)
            if m:
                name = m.group(1).strip()
                secs[name] = []
            elif name is not None:
                secs[name].append(ln)
            elif ln.strip() and not ln.startswith('#') and 'intro' not in secs:
                secs.setdefault('_intro', []).append(ln)
        keys = list(secs)

        def sec(i):
            return '\n'.join(secs[keys[i]]).strip()
        txt = {k: v for k, v in secs.items()}
        # orden fijo de los borradores: Ficha, Una linea, Un parrafo, Larga, Novedades, Autor, Kit, Contacto
        names = [k for k in keys if not k.startswith('_')]
        ficha, one, para, long_, new, author, kit, contact = [sec(keys.index(n)) for n in names]
        cur['press.description'] = meta['description']
        cur['press.tagline'] = ' '.join(secs['_intro']).strip() if '_intro' in secs else cur['press.tagline']
        # ficha tecnica
        facts = []
        for ln in ficha.split('\n'):
            if ln.startswith('|') and not re.match(r'^\|[-| ]+\|$', ln):
                a, b = [c.strip() for c in ln.strip().strip('|').split('|', 1)]
                facts.append((a, b))
        facts = facts[1:]   # cabecera
        out = []
        for (label, val), old in zip(facts, cur['press.facts']):
            v = M.inline(val)
            if 'p\u00e1gina' in label.lower() or label in ('Privacidad', 'Privacy'):
                v = '<a href="https://lecturameterapp.github.io/privacidad.html">lecturameterapp.github.io/privacidad.html</a>'
            elif label in ('Web', 'Website'):
                v = '<a href="https://lecturameterapp.github.io/">lecturameterapp.github.io</a>'
            elif 'contacto' in label.lower() or label == 'Press contact':
                v = '<a href="mailto:%s">%s</a>' % (NOMETA, NOMETA)
            if label in ('Enlaces de tienda', 'Store links'):
                v = old['value']
            out.append({'label': label, 'value': v})
        cur['press.facts'] = out
        cur['press.desc.short.text'] = M.inline(one)
        cur['press.desc.medium.text'] = M.inline(para)
        cur['press.desc.long.text'] = [M.inline(p) for p in re.split(r'\n\s*\n', long_) if p.strip()]
        cur['press.author.text'] = [M.inline(p) for p in re.split(r'\n\s*\n', author) if p.strip()]
        tm = re.search(r'^(Condiciones de uso|Terms of use):\s*(.*)$', kit, re.M)
        base_use = {'es': 'Usa estos materiales para escribir sobre Lecturameter. Por favor, no modifiques los iconos ni presentes las capturas como otro producto. ',
                    'en': 'Use these materials to write about Lecturameter. Please do not alter the icons or present the screenshots as another product. '}[lang]
        cur['press.use.text'] = base_use + M.inline(tm.group(1) + ': ' + tm.group(2))
        cur['press.contact.text'] = {'es': 'Para prensa y cualquier consulta, escribe a ',
                                     'en': 'For press and any other enquiry, write to '}[lang] + \
            '<a href="mailto:%s">%s</a>.' % (NOMETA, NOMETA)
        for k in ('press.description', 'press.tagline'):
            cur[k] = M.html.unescape(re.sub(r'<[^>]+>', '', M.inline(cur[k])))
        jdump(pth, cur)


if __name__ == '__main__':
    main()
