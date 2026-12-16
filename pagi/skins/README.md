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
