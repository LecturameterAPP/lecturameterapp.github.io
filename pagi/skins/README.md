# Skins de Pagi de la landing

- `<skin>.png` (220x269, RGBA, transparente): render real de `PagiMascot` en tema Oscuro.
- `<tema>/<skin>.webp` (220x269, WebP sin perdida): el mismo render en Claro, Aurora, OLED, Cuero, Ocaso, Cuaderno y Floresta.
  No hay ninguna imagen recoloreada ni inventada: todo sale del codigo de dibujo de la app. Tinta, Glitch y Origami no
  cambian con el tema (la galeria usa siempre el PNG), por eso no tienen carpeta por tema.

## Como se generan

Test de la app (repo `lm-40`, rama `feature/40`): `PagiSkinsLandingRenderTest`
(`app/src/test/kotlin/com/lecturameter/screenshot/`). Un test por tema; usa los mismos parametros que produccion
(`bodyColor = accentForTheme(theme)`, `bodyBrushFactory = pagiBodyBrushFactoryFor(theme)`, `themeVariant = pagiThemeVariantOf(theme)`),
expresion NEUTRAL, progreso 0,4, captura a los 900 ms. Correspondencia: claro=LIGHT, oscuro=DARK, aurora=AURORA, oled=AMOLED,
cuero=CUERO, ocaso=CREPUSCULO, cuaderno=CUADERNO, floresta=FLORESTA.

Roborazzi no captura fondo transparente: se renderiza cada tema dos veces (fondo blanco y fondo negro,
`PAGI_BG=white|black`) y el alfa se separa por diferencia (alfa = 1 - (blanco - negro)/255; color = negro/alfa).

    PAGI_BG=white PAGI_VARIANT=anim40 PAGI_PROGRESS=0.4 PAGI_TIMES=900 PAGI_RENDER_DIR=<dir>/raw \
      ./gradlew :app:cleanTestDebugUnitTest :app:testDebugUnitTest --tests '*PagiSkinsLandingRenderTest*' -Proborazzi.test.record=true
    (idem con PAGI_BG=black)

Despues se recorta el lienzo de 800x1004 (mascota de 400x604 centrada) con escala 0,4114 (= 181/440) y origen (55,5; 57,5)
px, y se guarda como WebP sin perdida (`lossless=True, quality=100, method=6`). Con ese recorte, los renders en Oscuro
coinciden con los PNG originales con una diferencia media absoluta de 1,2 a 5,4 sobre 255 (la diferencia es del balanceo
y de las particulas de ambiente, que no son deterministas).

## Animaciones de toque (`anim/`)

- `anim/<tema>/<skin>.webp` (Claro, Aurora, OLED, Cuero, Ocaso, Cuaderno, Floresta) y `anim/<skin>.webp` (Oscuro y las tres
  skins fijas Tinta, Glitch, Origami): lienzo 328x359 (el estatico de 220x269 mas 54 px de margen a izquierda, derecha y arriba
  y 36 px abajo, para que las particulas y el gesto no se corten), WebP animado con alfa, se reproduce una sola vez (loop=1).
  115 ficheros, ~15,5 MB. El origen del recorte esta calibrado para que la mascota quede en el mismo pixel que en el estatico
  (`calibrar.py`: desplazamiento 0,0; Tinta y Glitch 1-2 px por su propio efecto).
- Son los frames reales del gesto de toque de la app, no una aproximacion: `PagiMascot(burstTick = 1, ambientAuto = false)`
  dispara el toque en t=0 (`LaunchedEffect(burstTick)` fija `touchAt`) y `pagiTapFx` / las capas de cada skin
  (`PagiTapAnimation.kt`) dibujan el gesto. Test: `PagiSkinsAnimRenderTest` (reloj de Compose en pausa, un frame cada 40 ms,
  fondo blanco y negro, mismo recorte y separacion de alfa que los estaticos).
- Se capturan 2,0 s por skin (gesto de 1,2-1,3 s + rafaga de particulas de ambiente); Tinta 4,0 s (escribe «LM») y Glitch 3,0 s.
- Para entrar en el presupuesto se conserva un frame de cada dos (12,5 fps, 80 ms por frame): 26 frames = 2,08 s (Glitch 38 = 3,04 s,
  Tinta 51 = 4,08 s). WebP con perdida: `quality=55`, `alpha_quality=55`, `method=6`.
- `main.js`: cada imagen va dentro de `.skin-pic` con un `<img class="skin-anim">` superpuesto (CSS: `left:-24.5455%`,
  `top:-20.0743%`, `width:149.0909%`, es decir, el lienzo de 328x359 centrado sobre el de 220x269). Al tocar una skin se carga
  en esa capa el WebP animado del tema actual (misma logica carpeta/FIXED que los estaticos), con `#n` distinto en cada toque
  para que arranque desde el frame 0; el estatico solo se oculta (`visibility`) cuando llega el primer frame, y vuelve al acabar
  (`DUR` en `main.js`). El layout de la galeria no cambia durante la animacion.
  Sin `prefers-reduced-motion`. Se precarga al pasar el raton, enfocar o tocar, no al cargar la pagina.
- El estatico es la captura a los 900 ms de la rafaga de ambiente (con particulas); el frame 0 de la animacion es la mascota en
  reposo al empezar el toque, asi que al tocar hay un cambio de pose inicial.

## Regenerar (18-12-2026)

Rama de la app `claude/o2-pagi-skins-1712` (71ee00a033, arreglo del astronauta y del gorro de invierno), con
`PagiSkinsAnimRenderTest` y `PagiSkinsLandingRenderTest`. Un Gradle por fondo (`PAGI_BG=white` y `black`, con `--rerun` para que
no salga UP-TO-DATE, porque `PAGI_BG` no es entrada de la tarea), `PAGI_VARIANT=anim40 PAGI_PROGRESS=0.4 PAGI_TIMES=900
PAGI_SKINS_LANDING=astronaut,winter,summer`. Despues: `build_static.py` (re-renderiza `astronaut` y `winter` en los 8 temas),
`build_webp.py <anim> 55 2` y `calibrar.py`. Scripts en `Recursos LM/plan_40/o2_1712/landing_galeria_fix/render/`.
