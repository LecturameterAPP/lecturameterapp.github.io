/* ═══ LECTURAMETER WEB 3.0 ═══ */
(function () {
    // Textos de la página (los inyecta el build desde i18n/<idioma>.json, claves js.*)
    var I18N = {};
    try { I18N = JSON.parse(document.getElementById('lm-i18n').textContent) || {}; } catch (e) {}

    // Temas oscuros: 'dark' (boton del menu) y los temas de la app del selector de la portada
    var DARK_THEMES = ['dark', 'oscuro', 'aurora', 'oled', 'cuero', 'ocaso'];
    function themeIsDark(attr) { return DARK_THEMES.indexOf(attr) !== -1; }

    // ─── SELECTOR DE IDIOMA ───
    (function () {
        var picker = document.querySelector('.lang-picker');
        if (!picker) return;
        var btn = picker.querySelector('.lang-btn');
        var panel = picker.querySelector('.lang-panel');
        var search = picker.querySelector('.lang-search');
        var links = Array.prototype.slice.call(picker.querySelectorAll('.lang-grid a'));
        function norm(s) { return s.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, ''); }
        function visible() { return links.filter(function (a) { return !a.hidden; }); }
        function open() {
            panel.hidden = false;
            btn.setAttribute('aria-expanded', 'true');
            search.value = '';
            filter('');
            search.focus();
        }
        function close(returnFocus) {
            panel.hidden = true;
            btn.setAttribute('aria-expanded', 'false');
            if (returnFocus) btn.focus();
        }
        function filter(q) {
            q = norm(q.trim());
            links.forEach(function (a) { a.hidden = q !== '' && norm(a.getAttribute('data-search')).indexOf(q) < 0; });
        }
        btn.addEventListener('click', function (e) {
            e.stopPropagation();
            if (panel.hidden) open(); else close(false);
        });
        search.addEventListener('input', function () { filter(search.value); });
        panel.addEventListener('click', function (e) { e.stopPropagation(); });
        document.addEventListener('click', function () { if (!panel.hidden) close(false); });
        document.addEventListener('keydown', function (e) {
            if (panel.hidden) return;
            if (e.key === 'Escape') { close(true); return; }
            if (e.key === 'Tab' && !panel.contains(document.activeElement)) { close(false); return; }
            var keys = ['ArrowDown', 'ArrowUp', 'ArrowLeft', 'ArrowRight'];
            if (keys.indexOf(e.key) < 0) return;
            var list = visible();
            if (!list.length) return;
            var i = list.indexOf(document.activeElement);
            var fwd = e.key === 'ArrowDown' || e.key === 'ArrowRight';
            if (document.documentElement.dir === 'rtl' && (e.key === 'ArrowLeft' || e.key === 'ArrowRight')) fwd = !fwd;
            if (document.activeElement === search) {
                if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') return; // edición de texto
                i = -1;
            }
            e.preventDefault();
            var n = i < 0 ? (fwd ? 0 : list.length - 1) : (i + (fwd ? 1 : -1) + list.length) % list.length;
            list[n].focus();
        });
        // Estar en una pagina de un idioma (no la raiz en ingles) fija ese idioma: las paginas legales antiguas y la raiz `/` lo respetan.
        var cur = panel.querySelector('a.current');
        if (cur && cur.getAttribute('data-code') !== 'en') {
            try { localStorage.setItem('lm_lang', cur.getAttribute('data-code')); } catch (err) {}
        }
        links.forEach(function (a) {
            a.addEventListener('click', function () {
                try { localStorage.setItem('lm_lang', a.getAttribute('data-code')); } catch (err) {}
            });
        });
    })();

    // ─── SCROLL-SPY ───
    var pills = document.querySelectorAll('.nav-pills a[href^="#"]');
    var sections = [];
    pills.forEach(function (a) {
        var id = a.getAttribute('href').slice(1);
        var el = document.getElementById(id);
        if (el) sections.push({ el: el, link: a });
    });

    if (sections.length && 'IntersectionObserver' in window) {
        var observer = new IntersectionObserver(function (entries) {
            entries.forEach(function (e) {
                if (e.isIntersecting) {
                    pills.forEach(function (p) { p.classList.remove('active'); });
                    var match = sections.find(function (s) { return s.el === e.target; });
                    if (match) match.link.classList.add('active');
                }
            });
        }, { rootMargin: '-20% 0px -60% 0px' });
        sections.forEach(function (s) { observer.observe(s.el); });
    }

    // ─── HAMBURGER ───
    var hamburger = document.querySelector('.nav-hamburger');
    var navPills = document.querySelector('.nav-pills');
    if (hamburger && navPills) {
        hamburger.addEventListener('click', function () {
            navPills.classList.toggle('open');
        });
        navPills.addEventListener('click', function (e) {
            if (e.target.tagName === 'A') navPills.classList.remove('open');
        });
        document.addEventListener('keydown', function (e) {
            if (e.key === 'Escape' && navPills.classList.contains('open')) {
                navPills.classList.remove('open');
                hamburger.setAttribute('aria-expanded', 'false');
                hamburger.focus();
            }
        });
    }

    // ─── DESPLEGABLES DE LA NAV (teclado, toque, RTL) ───
    // Boton con aria-expanded: Enter/Espacio/toque abren; Escape cierra y devuelve el foco al boton;
    // tocar fuera o salir con Tab cierra. El hover (solo en punteros finos) lo resuelve el CSS.
    (function () {
        var items = document.querySelectorAll('.nav-pills .has-dropdown');
        if (!items.length) return;
        function setOpen(li, open) {
            var b = li.querySelector('.nav-dd-btn');
            li.classList.toggle('open', open);
            if (b) b.setAttribute('aria-expanded', open ? 'true' : 'false');
        }
        function closeAll(except) {
            items.forEach(function (li) { if (li !== except) setOpen(li, false); });
        }
        items.forEach(function (li) {
            var b = li.querySelector('.nav-dd-btn');
            if (!b) return;
            b.addEventListener('click', function (e) {
                e.stopPropagation();
                var open = !li.classList.contains('open');
                closeAll(li);
                setOpen(li, open);
            });
            li.addEventListener('keydown', function (e) {
                if (e.key === 'Escape' && li.classList.contains('open')) {
                    setOpen(li, false);
                    b.focus();
                    e.stopPropagation();
                }
            });
            li.addEventListener('focusout', function (e) {
                if (!li.contains(e.relatedTarget)) setOpen(li, false);
            });
        });
        document.addEventListener('click', function (e) {
            if (!e.target.closest || !e.target.closest('.has-dropdown')) closeAll(null);
        });
        // Con el menu hamburguesa abierto los desplegables van siempre desplegados: reflejarlo en aria-expanded
        var hb = document.querySelector('.nav-hamburger');
        var pl = document.querySelector('.nav-pills');
        if (hb && pl) {
            hb.addEventListener('click', function () {
                var openMenu = pl.classList.contains('open');
                hb.setAttribute('aria-expanded', openMenu ? 'true' : 'false');
                items.forEach(function (li) {
                    var b = li.querySelector('.nav-dd-btn');
                    if (b) b.setAttribute('aria-expanded', openMenu ? 'true' : 'false');
                    if (!openMenu) li.classList.remove('open');
                });
            });
        }
    })();

    // ─── NAV FIT ───
    // La barra no cabe igual en todos los idiomas: si desborda, los botones de tienda se quedan
    // en icono (nav-compact) y, si aun asi no cabe, pasa al menu hamburguesa (nav-collapsed).
    var navInner = document.querySelector('.nav-inner');
    if (navInner) {
        var navEl = navInner.closest('nav') || navInner;
        var overflows = function () { return navInner.scrollWidth > navInner.clientWidth + 1; };
        var fitNav = function () {
            navEl.classList.remove('nav-compact', 'nav-collapsed');
            if (overflows()) navEl.classList.add('nav-compact');
            if (overflows()) navEl.classList.add('nav-collapsed');
        };
        fitNav();
        window.addEventListener('resize', fitNav);
        window.addEventListener('load', fitNav);
        if (document.fonts && document.fonts.ready) document.fonts.ready.then(fitNav);
    }

    // ─── TEMA ───
    // La web abre SIEMPRE en el tema oscuro de la app (sin data-theme = oscuro). En la portada hay un
    // selector con los temas de la app (#swatches); en todas se cambian las capturas segun el tema. Lo elegido NO se recuerda ni se lee del sistema.
    {
        function getIsDark() {
            var current = document.documentElement.getAttribute('data-theme');
            if (current) return themeIsDark(current);
            return true;
        }

        // Swap screenshots for current theme. Two strategies:
        //  - imgs with data-src-dark: switch src/data-lbx between stored light and dark variants.
        //  - otherwise: replace the _claro <-> _oscuro token in the file name (any screenshots folder).
        // Theme gallery is always skipped (each figure shows a specific theme).
        function swapCapturesForTheme() {
            var dark = getIsDark();
            document.querySelectorAll('img[src*="_claro"], img[src*="_oscuro"]').forEach(function (img) {
                if (img.closest('.themes-gallery')) return;
                var explicitDark = img.getAttribute('data-src-dark');
                if (explicitDark) {
                    if (!img.dataset.srcLight) img.dataset.srcLight = img.getAttribute('src');
                    var target = dark ? explicitDark : img.dataset.srcLight;
                    img.setAttribute('src', target);
                    if (img.hasAttribute('data-lbx')) img.setAttribute('data-lbx', target);
                    return;
                }
                var re = dark ? /_claro(?=[_.])/g : /_oscuro(?=[_.])/g;
                var to = dark ? '_oscuro' : '_claro';
                ['src', 'data-lbx'].forEach(function (attr) {
                    var v = img.getAttribute(attr);
                    if (v) img.setAttribute(attr, v.replace(re, to));
                });
            });
        }

        // El selector de la portada avisa aqui al cambiar de tema (capturas y video del cronometro)
        window.__lmThemeChanged = function () {
            swapCapturesForTheme();
            if (typeof window.__lmUpdateTimerVideo === 'function') window.__lmUpdateTimerVideo();
        };

        swapCapturesForTheme();
    }

    // ─── IMG FALLBACK (data-fallback): si la captura nueva aun no existe se usa la anterior, con el tema de la web ───
    (function () {
        function isDark() {
            var cur = document.documentElement.getAttribute('data-theme');
            if (cur) return themeIsDark(cur);
            return true;
        }
        function useFallback(img) {
            var fb = img.getAttribute('data-fallback');
            if (!fb || img.getAttribute('data-fallback-used')) return;
            img.setAttribute('data-fallback-used', '1');
            var target = isDark() ? fb.replace(/_claro(?=[_.])/g, '_oscuro') : fb.replace(/_oscuro(?=[_.])/g, '_claro');
            img.setAttribute('src', target);
            if (img.hasAttribute('data-lbx')) img.setAttribute('data-lbx', target);
        }
        document.addEventListener('error', function (e) {
            if (e.target && e.target.tagName === 'IMG') useFallback(e.target);
        }, true);
        document.querySelectorAll('img[data-fallback]').forEach(function (img) {
            if (img.complete && img.naturalWidth === 0) useFallback(img);
        });
    })();

    // ─── TIMER VIDEO (normal / immersive × light / dark × es / en) ───
    var timerShot = document.querySelector('.timer-shot');
    if (timerShot) {
        var timerVideo = timerShot.querySelector('video');
        var soundBtn = timerShot.querySelector('.sound-btn');
        var modeButtons = timerShot.querySelectorAll('.mode-toggle button');

        function currentTheme() {
            var attr = document.documentElement.getAttribute('data-theme');
            if (attr) return themeIsDark(attr) ? 'dark' : 'light';
            return 'dark';
        }

        function currentMode() {
            return timerShot.getAttribute('data-mode') || 'normal';
        }

        // Candidatos por orden: idioma de la pagina (tema pedido y, para light_immersive, dark_immersive)
        // y despues lo mismo en en. Si un fichero no existe, el evento error de <video> pasa al siguiente.
        function timerCandidates(lang, theme, mode) {
            var langs = [lang];
            if (lang !== 'en') langs.push('en');
            var themes = [theme];
            if (theme === 'light' && mode === 'immersive') themes.push('dark');
            var out = [];
            langs.forEach(function (l) {
                themes.forEach(function (t) { out.push('/timer_video_' + l + '_' + t + '_' + mode + '.mp4'); });
            });
            return out;
        }

        function updateTimerVideo(forcePlay) {
            var lang = timerVideo.getAttribute('data-lang') || 'en';
            var theme = currentTheme();
            var mode = currentMode();
            var key = lang + '|' + theme + '|' + mode;
            if (timerVideo.getAttribute('data-key') !== key) {
                timerVideo.setAttribute('data-key', key);
                timerCands = timerCandidates(lang, theme, mode);
                timerIdx = 0;
                timerVideo.src = timerCands[0];
                timerVideo.load();
            }
            if (mode === 'normal') {
                timerVideo.muted = true;
                soundBtn.classList.add('muted');
            }
            if (forcePlay) {
                var playAttempt = timerVideo.play();
                if (playAttempt && playAttempt.catch) playAttempt.catch(function () {});
            }
        }
        var timerCands = [], timerIdx = 0;
        timerVideo.addEventListener('error', function () {
            if (timerIdx + 1 < timerCands.length) {
                timerIdx++;
                timerVideo.src = timerCands[timerIdx];
                timerVideo.load();
                var p = timerVideo.play();
                if (p && p.catch) p.catch(function () {});
            }
        });

        modeButtons.forEach(function (btn) {
            btn.addEventListener('click', function () {
                modeButtons.forEach(function (b) { b.classList.remove('active'); });
                btn.classList.add('active');
                timerShot.setAttribute('data-mode', btn.getAttribute('data-mode'));
                updateTimerVideo(true);
            });
        });

        soundBtn.addEventListener('click', function () {
            timerVideo.muted = !timerVideo.muted;
            soundBtn.classList.toggle('muted', timerVideo.muted);
            if (!timerVideo.muted) {
                var p = timerVideo.play();
                if (p && p.catch) p.catch(function () {});
            }
        });

        // Expose an updater for the theme selector
        window.__lmUpdateTimerVideo = function () { updateTimerVideo(false); };

        updateTimerVideo(false);
    }

    // ─── PAGI STAR CLICK (Universo Lector) ───
    var pagiStar = document.querySelector('.roadmap-item.universo .pagi-star');
    if (pagiStar) {
        pagiStar.style.cursor = 'pointer';
        var neutralHTML = pagiStar.innerHTML;
        var pagiState = 'neutral';
        var pagiCache = {};
        var pagiTimer = null;

        function fetchPagi(name) {
            if (pagiCache[name]) return Promise.resolve(pagiCache[name]);
            return fetch('/pagi/star-' + name + '.svg').then(function (r) { return r.text(); }).then(function (t) {
                pagiCache[name] = t;
                return t;
            });
        }

        function setPagi(name) {
            pagiState = name;
            if (name === 'neutral') {
                pagiStar.innerHTML = neutralHTML;
                return;
            }
            fetchPagi(name).then(function (svg) {
                if (pagiState === name) pagiStar.innerHTML = svg;
            });
        }

        var pendingStarClick = null;
        var STAR_DBL_MS = 350;
        var pagiCard = pagiStar.closest('.roadmap-item');
        var pagiCardP = pagiCard && pagiCard.querySelector('p');
        var pagiCardPOriginal = pagiCardP ? pagiCardP.innerHTML : null;
        var HAPPY = I18N.pagi_happy || [];
        var ANGRY = I18N.pagi_angry || [];
        function pickRandom(arr, prev) {
            var pool = arr.filter(function (x) { return x !== prev; });
            return pool[Math.floor(Math.random() * pool.length)];
        }
        var lastPhrase = null;
        function setCardPhrase(arr) {
            if (!pagiCardP || !arr.length) return;
            var phrase = pickRandom(arr, lastPhrase);
            lastPhrase = phrase;
            pagiCardP.textContent = phrase;
        }
        function restoreCardPhrase() {
            if (pagiCardP && pagiCardPOriginal !== null) {
                pagiCardP.innerHTML = pagiCardPOriginal;
                lastPhrase = null;
            }
        }

        function burstSparks(angry) {
            var n = angry ? 8 : 6;
            for (var i = 0; i < n; i++) {
                var s = document.createElement('span');
                s.className = 'pagi-spark' + (angry ? ' angry' : '');
                var ang = (Math.PI * 2 * i) / n + (Math.random() - 0.5) * 0.4;
                var dist = 40 + Math.random() * 30;
                s.style.setProperty('--dx', (Math.cos(ang) * dist).toFixed(1) + 'px');
                s.style.setProperty('--dy', (Math.sin(ang) * dist).toFixed(1) + 'px');
                s.style.width = s.style.height = (5 + Math.random() * 5).toFixed(0) + 'px';
                pagiStar.appendChild(s);
                setTimeout(function (el) { return function () { el.remove(); }; }(s), 800);
            }
        }
        var origSetPagi = setPagi;
        setPagi = function (name) {
            if (name === 'neutral') restoreCardPhrase();
            else if (name === 'celebrando') { setCardPhrase(HAPPY); burstSparks(false); }
            else if (name === 'enfadado') { setCardPhrase(ANGRY); burstSparks(true); pagiStar.classList.add('pagi-spin-once'); setTimeout(function(){pagiStar.classList.remove('pagi-spin-once');}, 700); }
            origSetPagi(name);
        };

        // Expose safe setter for shared idle handler (only touches state when currently neutral, or when reverting to neutral)
        window.__lmStarSetState = function (target) {
            if (target === 'sorprendido' && pagiState === 'neutral') { setPagi('sorprendido'); }
            else if (target === 'neutral' && pagiState === 'sorprendido') { setPagi('neutral'); }
        };

        pagiStar.addEventListener('click', function () {
            if (pendingStarClick) {
                clearTimeout(pendingStarClick);
                pendingStarClick = null;
                if (pagiTimer) clearTimeout(pagiTimer);
                setPagi('enfadado');
                pagiTimer = setTimeout(function () { setPagi('neutral'); }, 3500);
                return;
            }
            pendingStarClick = setTimeout(function () {
                pendingStarClick = null;
                if (pagiTimer) clearTimeout(pagiTimer);
                setPagi('celebrando');
                pagiTimer = setTimeout(function () { setPagi('neutral'); }, 3000);
            }, STAR_DBL_MS);
        });
    }

    // ─── PAGI FAQ CLICK (dark, pensativo → celebrando → enfadado) ───
    var pagiFaq = document.querySelector('.pagi-faq');
    if (pagiFaq) {
        var faqCache = {};
        var faqState = null;
        var faqTimer = null;

        function fetchFaqPagi(name) {
            if (faqCache[name]) return Promise.resolve(faqCache[name]);
            return fetch('/pagi/dark-' + name + '.svg').then(function (r) { return r.text(); }).then(function (t) {
                faqCache[name] = t;
                return t;
            });
        }

        // Tema de la landing -> look de Pagi (valores de PagiBrush.kt / PagiThemeVariants.kt de la app). El resto de temas
        // usan color plano: .pagi-faq { color: var(--pagi-color) } y los SVG pintan con currentColor.
        var FQ = {
            ocaso: { grad: [[0, '#4A6FC8'], [0.30, '#6B4FC1'], [0.52, '#985FA3'], [0.75, '#D88B38'], [1, '#F08E3A']] },
            cuaderno: { grad: [[0, '#F6ECD0'], [1, '#EAD9AC']], ink: '#2A2019', hand: '#E3D0A0', eye: '#FFF9E8', iris: '#3F6B55', sw: 7, hsw: 6,
                d: 'M0,26 Q0,0 26,0 L150,0 L200,50 L200,440 L100,396 L0,440 Z', decor: '.pv-cu' },
            floresta: { grad: [[0, '#86CD74'], [0.55, '#C9E39A'], [1, '#F4C5D6']], ink: '#33251A', hand: '#E4EDC8', eye: '#FBFDF0', iris: '#2E9A47', sw: 6, hsw: 6, decor: '.pv-fl' }
        };
        function applyFaqTheme() {
            var cfg = FQ[document.documentElement.getAttribute('data-theme')];
            var svg = pagiFaq.querySelector('svg');
            var bodyG = svg && svg.querySelector('.body-g');
            var body = bodyG && bodyG.querySelector('path[d^="M 0 26"]');
            if (!cfg || !body) return;
            var stops = cfg.grad.map(function (g) { return '<stop offset="' + g[0] + '" stop-color="' + g[1] + '"/>'; }).join('');
            svg.insertAdjacentHTML('afterbegin', '<defs><linearGradient id="fqg" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="0" y2="440">' + stops + '</linearGradient>' +
                '<style>@keyframes fq-flush{0%,100%{opacity:0}35%,65%{opacity:.55}}</style></defs>');
            // Enfadado: el cuerpo animaba fill plano; con degradado se pinta un velo rojo encima (como la app).
            var angry = body.classList.contains('flush');
            if (angry) body.removeAttribute('class');
            body.style.fill = 'url(#fqg)';
            var hasInk = !!cfg.ink;
            if (hasInk) { body.style.stroke = cfg.ink; body.style.strokeWidth = cfg.sw; body.style.strokeLinejoin = 'round'; }
            if (cfg.d) body.setAttribute('d', cfg.d);
            if (angry) {
                var veil = body.cloneNode(false);
                veil.style.fill = '#8C2A20'; veil.style.stroke = 'none'; veil.style.opacity = 0; veil.style.animation = 'fq-flush 2.4s ease-in-out infinite';
                body.insertAdjacentElement('afterend', veil);
            }
            Array.prototype.forEach.call(svg.querySelectorAll('.arm-l, .arm-r'), function (arm) {
                var first = getComputedStyle(arm).animationName.split(',')[0].trim();
                if (first && first !== 'none') arm.style.animationName = first; // sin el parpadeo plano de pagi-flush
                arm.style.fill = hasInk ? cfg.hand : 'url(#fqg)';
                if (hasInk) { arm.style.stroke = cfg.ink; arm.style.strokeWidth = cfg.hsw; }
            });
            if (!hasInk) return;
            // Decorado propio del tema: el mismo del Pagi de la portada (calcado de la app) en lugar del genérico.
            Array.prototype.forEach.call(bodyG.children, function (el) {
                if (el === body) return;
                var t = el.tagName.toLowerCase();
                if ((t === 'rect' || (t === 'circle' && el.getAttribute('r') === '13')) && !el.classList.contains('pv')) el.style.display = 'none';
            });
            var src = document.querySelectorAll('.pagi-stage .pagi-mascot ' + cfg.decor);
            Array.prototype.forEach.call(src, function (g, i) {
                var c = g.cloneNode(true);
                if (src.length === 2 && i === 0) bodyG.insertBefore(c, body); // hojas de la corona, detras del cuerpo
                else body.insertAdjacentElement('afterend', c);
            });
            var eye = svg.querySelector('.eye-g');
            var sclera = eye && eye.querySelector('ellipse');
            if (sclera) { sclera.style.fill = cfg.eye; sclera.style.stroke = cfg.ink; sclera.style.strokeWidth = cfg.sw; }
            var pu = eye && Array.prototype.filter.call(eye.querySelectorAll('circle'), function (c) { return +c.getAttribute('r') >= 30; })[0];
            if (pu) {
                var iris = pu.cloneNode(false);
                iris.style.fill = cfg.iris;
                pu.parentNode.insertBefore(iris, pu);
                pu.setAttribute('cx', +pu.getAttribute('cx') + 2); pu.setAttribute('cy', +pu.getAttribute('cy') + 2); pu.setAttribute('r', 15);
                pu.style.fill = cfg.ink;
            }
            Array.prototype.forEach.call(svg.querySelectorAll('path[stroke-width="9"]'), function (b) { b.style.stroke = cfg.ink; });
        }
        function paintFaq() {
            if (!faqState || !faqCache[faqState]) return;
            pagiFaq.innerHTML = faqCache[faqState];
            applyFaqTheme();
        }
        // El tema cambia en vivo desde el selector: se repinta el estado actual con el look del nuevo tema.
        new MutationObserver(paintFaq).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });

        function setFaqPagi(name) {
            faqState = name;
            fetchFaqPagi(name).then(function () {
                if (faqState === name) paintFaq();
            });
        }

        setFaqPagi('pensativo');

        var pendingClick = null;
        var DBL_MS = 350;

        pagiFaq.addEventListener('click', function () {
            if (pendingClick) {
                clearTimeout(pendingClick);
                pendingClick = null;
                if (faqTimer) clearTimeout(faqTimer);
                setFaqPagi('enfadado');
                faqTimer = setTimeout(function () { setFaqPagi('pensativo'); }, 3500);
                return;
            }
            pendingClick = setTimeout(function () {
                pendingClick = null;
                if (faqTimer) clearTimeout(faqTimer);
                setFaqPagi('celebrando');
                faqTimer = setTimeout(function () { setFaqPagi('pensativo'); }, 3000);
            }, DBL_MS);
        });
        pagiFaq.addEventListener('keydown', function (e) {
            if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); pagiFaq.click(); }
        });
    }

    // ─── PAGI HERO EYE TRACKING (re-queries per frame so it survives SVG swaps) ───
    (function () {
        if (!window.matchMedia('(pointer: fine)').matches) return;
        var heroContainer = document.querySelector('.pagi-hero');
        if (!heroContainer) return;
        var HERO_MAX_X = 14, HERO_MAX_Y = 18;
        var heroRaf = false, heroLX = 0, heroLY = 0;
        function updateHeroPupil() {
            heroRaf = false;
            var pupil = heroContainer.querySelector('.pg-pupil');
            if (!pupil) return;
            var svg = pupil.ownerSVGElement;
            if (!svg) return;
            var r = svg.getBoundingClientRect();
            if (!r.width) return;
            var cx = r.left + r.width * 0.42;
            var cy = r.top + r.height * 0.38;
            var dx = heroLX - cx, dy = heroLY - cy;
            var dist = Math.hypot(dx, dy) || 1;
            var norm = Math.min(1, dist / 400);
            var tx = (dx / dist) * HERO_MAX_X * norm;
            var ty = (dy / dist) * HERO_MAX_Y * norm;
            pupil.setAttribute('transform', 'translate(' + tx.toFixed(1) + ' ' + ty.toFixed(1) + ')');
        }
        window.addEventListener('mousemove', function (e) {
            heroLX = e.clientX; heroLY = e.clientY;
            if (!heroRaf) { heroRaf = true; requestAnimationFrame(updateHeroPupil); }
        }, { passive: true });
    })();

    // ─── SHARED IDLE HANDLER (15s idle → all Pagis to their "surprised/confused" state) ───
    (function () {
        var IDLE_MS = 8000;
        var MOUSE_THRESHOLD = 6; // ignore <6px mouse jitter so a still hand doesn't reset the timer
        var idleTimer = null;
        var isIdle = false;
        var handlers = [];
        var lastX = null, lastY = null;
        function trigger() { isIdle = true; handlers.forEach(function (h) { try { h.onIdle(); } catch (e) {} }); }
        function reset() {
            if (isIdle) { isIdle = false; handlers.forEach(function (h) { try { h.onActive(); } catch (e) {} }); }
            clearTimeout(idleTimer);
            idleTimer = setTimeout(trigger, IDLE_MS);
        }
        function onMouseMove(e) {
            if (lastX !== null && Math.abs(e.clientX - lastX) < MOUSE_THRESHOLD && Math.abs(e.clientY - lastY) < MOUSE_THRESHOLD) return;
            lastX = e.clientX; lastY = e.clientY;
            reset();
        }
        window.addEventListener('mousemove', onMouseMove, { passive: true });
        ['scroll', 'keydown', 'touchstart', 'click'].forEach(function (ev) {
            window.addEventListener(ev, reset, { passive: true });
        });

        // Hero → hero-sorprendido on idle, restore original on activity
        var heroContainer = document.querySelector('.pagi-hero');
        if (heroContainer) {
            var heroOriginalHTML = heroContainer.innerHTML;
            var heroSorprSvg = null;
            handlers.push({
                onIdle: function () {
                    if (heroSorprSvg) { heroContainer.innerHTML = heroSorprSvg; return; }
                    fetch('/pagi/hero-sorprendido.svg').then(function (r) { return r.text(); }).then(function (t) {
                        heroSorprSvg = t;
                        if (isIdle) heroContainer.innerHTML = t;
                    });
                },
                onActive: function () { heroContainer.innerHTML = heroOriginalHTML; }
            });
        }
        // Star → sorprendido on idle (setter is registered later in this file; look up dynamically)
        handlers.push({
            onIdle: function () { if (window.__lmStarSetState) window.__lmStarSetState('sorprendido'); },
            onActive: function () { if (window.__lmStarSetState) window.__lmStarSetState('neutral'); }
        });
        reset();
    })();

    // ─── THEME PILLS (seccion de temas: Pagi y captura del tema activo) ───
    // Pagi = WebP por tema (reposo); al tocarlo se carga y reproduce su animacion UNA vez (solo al click) y vuelve al reposo.
    (function () {
        var pills = document.querySelectorAll('.theme-pills .theme-pill');
        var pagi = document.getElementById('pagiBig');
        var shot = document.getElementById('themeShot');
        if (!pills.length) return;
        var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
        var timer = null;
        function swapFile(url, name) { return url.replace(/[^\/?]+\.webp(\?.*)?$/, name + '.webp'); }
        pills.forEach(function (pill) {
            pill.addEventListener('click', function () {
                var id = pill.getAttribute('data-theme-id');
                if (id && pagi) {
                    clearTimeout(timer);
                    var still = swapFile(pagi.getAttribute('data-still'), id);
                    pagi.setAttribute('data-still', still);
                    pagi.setAttribute('data-anim', swapFile(pagi.getAttribute('data-anim'), id + '_anim'));
                    pagi.src = still;
                }
                if (id && shot) {
                    var s2 = swapFile(shot.getAttribute('src'), 'tema_' + id);
                    shot.setAttribute('src', s2);
                    if (pill.getAttribute('data-alt')) shot.setAttribute('alt', pill.getAttribute('data-alt'));
                }
                pills.forEach(function (p) { p.classList.remove('active'); p.setAttribute('aria-pressed', 'false'); p.style.removeProperty('--pill-color'); });
                pill.classList.add('active');
                pill.setAttribute('aria-pressed', 'true');
                pill.style.setProperty('--pill-color', pill.getAttribute('data-color'));
            });
        });
        var btn = document.getElementById('pagiBigBtn');
        if (btn && pagi) btn.addEventListener('click', function () {
            if (reduce) return;
            clearTimeout(timer);
            pagi.src = pagi.getAttribute('data-anim') + '?t=' + Date.now(); // arranca de cero; el WebP tiene loop=1
            timer = setTimeout(function () { pagi.src = pagi.getAttribute('data-still'); }, 1600);
        });
    })();

    // ─── PAGI FAQ EYE TRACKING (only in pensativo state) ───
    (function () {
        if (!window.matchMedia('(pointer: fine)').matches) return;
        var faqContainer = document.querySelector('.pagi-faq');
        if (!faqContainer) return;
        var FAQ_MAX_X = 12, FAQ_MAX_Y = 15;
        var faqRaf = false, faqLX = 0, faqLY = 0;
        function updateFaqPupil() {
            faqRaf = false;
            var pupil = faqContainer.querySelector('.pg-pupil-faq');
            if (!pupil) return;
            var svg = pupil.ownerSVGElement;
            if (!svg) return;
            var r = svg.getBoundingClientRect();
            if (!r.width) return;
            var cx = r.left + r.width * 0.5;
            var cy = r.top + r.height * 0.4;
            var dx = faqLX - cx, dy = faqLY - cy;
            var dist = Math.hypot(dx, dy) || 1;
            var norm = Math.min(1, dist / 400);
            var tx = (dx / dist) * FAQ_MAX_X * norm;
            var ty = (dy / dist) * FAQ_MAX_Y * norm;
            pupil.setAttribute('transform', 'translate(' + tx.toFixed(1) + ' ' + ty.toFixed(1) + ')');
        }
        window.addEventListener('mousemove', function (e) {
            faqLX = e.clientX; faqLY = e.clientY;
            if (!faqRaf) { faqRaf = true; requestAnimationFrame(updateFaqPupil); }
        }, { passive: true });
    })();

    // ─── SUBPAGE LANGUAGE TOGGLE (setLang — global for privacy/contact/precios) ───
    window.setLang = function (lang, auto) {
        if (lang !== 'es' && lang !== 'en') lang = 'es';
        document.documentElement.lang = lang;
        document.querySelectorAll('.lang-content').forEach(function (el) {
            el.classList.toggle('active', el.id === 'content-' + lang);
        });
        document.querySelectorAll('.lang-bar button').forEach(function (btn) {
            btn.classList.toggle('active', btn.id === 'btn-' + lang);
        });
        document.querySelectorAll('[data-es][data-en]').forEach(function (el) {
            var txt = el.getAttribute('data-' + lang);
            if (txt != null) el.textContent = txt;
        });
        document.querySelectorAll('[data-aria-es][data-aria-en]').forEach(function (el) {
            var lbl = el.getAttribute('data-aria-' + lang);
            if (lbl != null) el.setAttribute('aria-label', lbl);
        });
        document.querySelectorAll('[data-href-es][data-href-en]').forEach(function (el) {
            var href = el.getAttribute('data-href-' + lang);
            if (href != null) el.setAttribute('href', href);
        });
        // Solo una eleccion explicita (boton ES/EN) guarda el idioma; la carga automatica no pisa el que eligio el usuario.
        if (!auto) { try { localStorage.setItem('lm_lang', lang); } catch (e) {} }
    };
    (function () {
        if (!document.querySelector('.lang-content')) return;
        var saved = null;
        try { saved = localStorage.getItem('lm_lang'); } catch (e) {}
        var urlLang = null;
        try { urlLang = new URLSearchParams(location.search).get('lang'); } catch (e) {}
        // Default EN; ES only if explicitly requested via URL or saved preference.
        var lang = urlLang || saved || 'en';
        window.setLang(lang, true);
        // #eventos: el ancla de la politica existe en ES (eventos) y en EN (events); salta al del idioma activo.
        if (location.hash === '#eventos') {
            var evAnchor = document.getElementById(lang === 'es' ? 'eventos' : 'events');
            if (evAnchor) evAnchor.scrollIntoView();
        }
    })();

    // ─── CONTACT FORM sendFeedback (mailto — global for contact.html) ───
    window.sendFeedback = function (lang) {
        var nameEl = document.getElementById('fbName-' + lang);
        var msgEl = document.getElementById('fbMsg-' + lang);
        var capQEl = document.getElementById('captchaQuestionFb-' + lang);
        var capIEl = document.getElementById('captchaInputFb-' + lang);
        var status = document.getElementById('fbStatus-' + lang);
        if (!msgEl || !capIEl || !capQEl) return;
        var name = (nameEl && nameEl.value || '').trim();
        var msg = (msgEl.value || '').trim();
        var capMatch = (capQEl.textContent || '').match(/(\d+)\s*\+\s*(\d+)/);
        var expected = capMatch ? (parseInt(capMatch[1], 10) + parseInt(capMatch[2], 10)) : null;
        var given = parseInt((capIEl.value || '').trim(), 10);
        var setStatus = function (txt, ok) { if (status) { status.textContent = txt; status.style.color = ok ? '#41755A' : '#d9534f'; } };
        if (!msg) { setStatus(lang === 'en' ? 'Please write a message.' : 'Escribe un mensaje.', false); return; }
        if (expected !== null && given !== expected) { setStatus(lang === 'en' ? 'Captcha wrong, try again.' : 'Captcha incorrecto, prueba otra vez.', false); return; }
        var subject = lang === 'en' ? 'Feedback from web' : 'Mensaje desde la web';
        var body = (name ? 'Name: ' + name + '\n\n' : '') + msg + '\n\n(Sent from lecturameterapp.github.io)';
        window.location.href = 'mailto:lecturameter.app@gmail.com?subject=' + encodeURIComponent(subject) + '&body=' + encodeURIComponent(body);
        setStatus(lang === 'en' ? 'Opening your email app… if nothing happens, write directly to lecturameter.app@gmail.com.' : 'Abriendo tu cliente de email… si no pasa nada, escríbenos directamente a lecturameter.app@gmail.com.', true);
    };

    // ─── PAGI STAR EYE TRACKING (only while in neutral state) ───
    (function () {
        if (!window.matchMedia('(pointer: fine)').matches) return;
        var starContainer = document.querySelector('.roadmap-item.universo .pagi-star');
        if (!starContainer) return;
        // Star: pupil r=18 inside eye rx=32/ry=36 → safe room 14×18 SVG units.
        var STAR_MAX_X = 12, STAR_MAX_Y = 15;
        var starRafPending = false, starLastX = 0, starLastY = 0;
        function updateStar() {
            starRafPending = false;
            var pupil = starContainer.querySelector('.pg-pupil-star');
            if (!pupil) return; // state swapped out of neutral, tracker idles
            var svg = pupil.ownerSVGElement;
            if (!svg) return;
            var r = svg.getBoundingClientRect();
            if (!r.width) return;
            var cx = r.left + r.width * 0.46;
            var cy = r.top + r.height * 0.50;
            var dx = starLastX - cx, dy = starLastY - cy;
            var dist = Math.hypot(dx, dy) || 1;
            var norm = Math.min(1, dist / 400);
            var tx = (dx / dist) * STAR_MAX_X * norm;
            var ty = (dy / dist) * STAR_MAX_Y * norm;
            pupil.setAttribute('transform', 'translate(' + tx.toFixed(1) + ' ' + ty.toFixed(1) + ')');
        }
        window.addEventListener('mousemove', function (e) {
            starLastX = e.clientX; starLastY = e.clientY;
            if (!starRafPending) { starRafPending = true; requestAnimationFrame(updateStar); }
        }, { passive: true });
    })();

    // ─── REVEAL ON SCROLL ───
    var revealSelectors = '.reveal-up, .section-head, .theme-card, .pricing-card, .roadmap-item, .whatsnew-col';
    var revealEls = document.querySelectorAll(revealSelectors);
    if (revealEls.length && 'IntersectionObserver' in window) {
        var revealObs = new IntersectionObserver(function (entries) {
            entries.forEach(function (e) {
                if (e.isIntersecting) {
                    e.target.classList.add('in-view');
                    revealObs.unobserve(e.target);
                }
            });
        }, { threshold: 0.15, rootMargin: '0px 0px -60px 0px' });
        revealEls.forEach(function (el) {
            if (!el.classList.contains('in-view')) revealObs.observe(el);
        });
    } else {
        revealEls.forEach(function (el) { el.classList.add('in-view'); });
    }

    // ─── FAQ ACCORDION ───
    document.querySelectorAll('.faq-q').forEach(function (btn) {
        btn.addEventListener('click', function () {
            var item = btn.closest('.faq-item');
            var answer = item.querySelector('.faq-a');
            var isOpen = item.classList.contains('open');

            document.querySelectorAll('.faq-item.open').forEach(function (other) {
                other.classList.remove('open');
                other.querySelector('.faq-a').style.maxHeight = '0';
            });

            if (!isOpen) {
                item.classList.add('open');
                answer.style.maxHeight = answer.scrollHeight + 'px';
            }
        });
    });

    // ─── LIGHTBOX ───
    var overlay = document.getElementById('lightbox');
    if (overlay) {
        var lbxImg = overlay.querySelector('.lbx-img');
        var lbxClose = overlay.querySelector('.lbx-close');
        var lbxPrev = overlay.querySelector('.lbx-prev');
        var lbxNext = overlay.querySelector('.lbx-next');
        var currentGroup = [];
        var currentIndex = -1;

        function srcOf(el) { return el.getAttribute('data-lbx') || el.getAttribute('src'); }

        function openLbxFrom(el) {
            var container = el.closest('.themes-gallery');
            currentGroup = container
                ? Array.prototype.slice.call(container.querySelectorAll('[data-lbx]'))
                : [el];
            currentIndex = currentGroup.indexOf(el);
            if (currentIndex < 0) currentIndex = 0;
            var multi = currentGroup.length > 1;
            overlay.classList.toggle('has-nav', multi);
            lbxImg.src = srcOf(currentGroup[currentIndex]);
            overlay.classList.add('open');
        }

        function nav(delta) {
            if (!currentGroup.length) return;
            currentIndex = (currentIndex + delta + currentGroup.length) % currentGroup.length;
            lbxImg.src = srcOf(currentGroup[currentIndex]);
        }

        document.querySelectorAll('[data-lbx]').forEach(function (el) {
            el.style.cursor = 'zoom-in';
            el.addEventListener('click', function () { openLbxFrom(el); });
        });

        function closeLbx() { overlay.classList.remove('open'); overlay.classList.remove('has-nav'); }
        if (lbxClose) lbxClose.addEventListener('click', function (e) { e.stopPropagation(); closeLbx(); });
        if (lbxPrev) lbxPrev.addEventListener('click', function (e) { e.stopPropagation(); nav(-1); });
        if (lbxNext) lbxNext.addEventListener('click', function (e) { e.stopPropagation(); nav(1); });
        overlay.addEventListener('click', function (e) { if (e.target === overlay) closeLbx(); });
        document.addEventListener('keydown', function (e) {
            if (!overlay.classList.contains('open')) return;
            if (e.key === 'Escape') closeLbx();
            else if (e.key === 'ArrowLeft') nav(document.documentElement.dir === 'rtl' ? 1 : -1);
            else if (e.key === 'ArrowRight') nav(document.documentElement.dir === 'rtl' ? -1 : 1);
        });
    }
    // ─── PORTADA: selector de tema de la app + Pagi que habla (landing v2) ───
    // No se guarda nada: el tema elegido vale solo para esta visita (sin localStorage ni cookies).
    (function () {
        var wrap = document.getElementById('swatches');
        if (!wrap) return;
        var root = document.documentElement;
        var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
        var NAMES = I18N.v2_theme_names || [];
        // Orden de la fila (el de la app, pedido 14-12): Oscuro > Claro > Aurora > OLED > Cuero > Ocaso > Cuaderno > Floresta. n = indice en I18N.v2_theme_names; pill = posicion en la galeria de temas.
        var THEMES = [
            { id: 'oscuro',   n: 1, pro: false, bg: '#0F172A', pill: 1, pagi: { color: '#6366F1' } },
            { id: 'claro',    n: 0, pro: false, bg: '#FAF8F2', pill: 0, pagi: { color: '#41755A' } },
            { id: 'aurora',   n: 2, pro: true,  bg: 'linear-gradient(160deg,#03343A,#0E2E4E 55%,#221452)', pill: 2, pagi: { color: '#B794F6' } },
            { id: 'oled',     n: 3, pro: true,  bg: '#000000', pill: 3, pagi: { color: '#A1A1AA' } },
            { id: 'cuero',    n: 4, pro: true,  bg: '#281B10', pill: 4, pagi: { color: '#D9AC5C' } },
            { id: 'ocaso',    n: 5, pro: true,  bg: 'linear-gradient(160deg,#07102C,#180C20 55%,#2A1008)', pill: 5, pagi: { color: '#985FA3', gradient: 'url(#pagi-grad-ocaso-h)' } },
            { id: 'cuaderno', n: 6, pro: true,  bg: 'linear-gradient(160deg,#F0E7D0,#E5D2A8 60%,#D9B07C)', pill: 6, pagi: { color: '#8C2F3A', variant: 'cuaderno' } },
            { id: 'floresta', n: 7, pro: true,  bg: 'linear-gradient(160deg,#F5F7E6,#E4EDC8 60%,#CFE0A6)', pill: 7, pagi: { color: '#549264', variant: 'floresta' } }
        ];
        var label = document.getElementById('themeLabel');
        var mascot = document.querySelector('.pagi-stage .pagi-mascot');
        var body = mascot && mascot.querySelector('.pagi-body');
        var bodyD = body && body.getAttribute('d');
        function nameOf(t) { return NAMES[t.n] || t.id; }
        function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
        var fabWrap = document.getElementById('swatchesFab');
        THEMES.forEach(function (t) {
            var b = document.createElement('button');
            b.type = 'button'; b.className = 'sw'; b.dataset.t = t.id; b.setAttribute('aria-pressed', 'false');
            var proTxt = I18N.v2_theme_pro || 'Pro';
            b.setAttribute('aria-label', t.pro ? (I18N.v2_theme_pro_aria || '{name} (Pro)').replace('{name}', nameOf(t)) : nameOf(t));
            b.innerHTML = '<span class="dot"><i style="background:' + t.bg + '"></i>' + (t.pro ? '<span class="pro-badge">' + esc(proTxt) + '</span>' : '') + '</span><span class="nm">' + esc(nameOf(t)) + '</span>';
            b.addEventListener('click', function () { setTheme(t.id, true); });
            wrap.appendChild(b);
            if (fabWrap) { var b2 = b.cloneNode(true); b2.addEventListener('click', function () { setTheme(t.id, true); var fb = document.getElementById('themeFabBtn'); if (fb) fb.focus(); }); fabWrap.appendChild(b2); }
        });
        function react(strong) {
            if (reduce || !mascot || !mascot.animate) return;
            var up = strong ? -14 : -8;
            mascot.animate([{ transform: 'translateY(0) scale(1,1)', offset: 0 }, { transform: 'translateY(2px) scale(1.07,.93)', offset: 0.22 },
                { transform: 'translateY(' + up + 'px) scale(.96,1.06) rotate(-2deg)', offset: 0.55 }, { transform: 'translateY(0) scale(1.03,.97) rotate(1deg)', offset: 0.8 },
                { transform: 'translateY(0) scale(1,1) rotate(0)', offset: 1 }], { duration: strong ? 900 : 700, easing: 'cubic-bezier(.4,.1,.3,1)' });
        }
        function setTheme(id, bounce) {
            var t = THEMES.filter(function (x) { return x.id === id; })[0] || THEMES[0];
            root.setAttribute('data-theme', t.id);
            Array.prototype.forEach.call(document.querySelectorAll('.theme-swatches button[data-t]'), function (b) { b.setAttribute('aria-pressed', String(b.dataset.t === t.id)); });
            if (label) label.innerHTML = (I18N.v2_theme_label || '{name} · {kind}').replace('{name}', esc(nameOf(t))).replace('{kind}', esc(t.pro ? (I18N.v2_theme_pro || 'Pro') : (I18N.v2_theme_free || '')));
            if (mascot && body) {
                var p = t.pagi;
                // Ocaso: la app pinta cuerpo Y manos con el mismo degradado de 5 paradas (anclado a y=0..440 del cuerpo); color plano = parada 52 % (#985FA3)
                mascot.style.setProperty('--pagi-arm', p.gradient || p.color); mascot.style.setProperty('--pagi-color', p.color);
                body.setAttribute('fill', p.gradient || 'var(--pagi-color)');
                if (p.variant) mascot.setAttribute('data-variant', p.variant); else mascot.removeAttribute('data-variant');
                body.setAttribute('d', p.variant === 'cuaderno' ? 'M0,26 Q0,0 26,0 L150,0 L200,50 L200,440 L100,396 L0,440 Z' : bodyD);
                if (bounce) react(false);
            }
            var pills = document.querySelectorAll('.theme-pills .theme-pill');
            if (pills[t.pill]) pills[t.pill].click();
            // Pagi del movil de ejemplo: el render real de la app para cada tema (mismas imagenes que el Pagi grande)
            Array.prototype.forEach.call(document.querySelectorAll('.ar-pagi img'), function (e) { e.src = e.src.replace(/temas\/[a-z]+\.webp/, 'temas/' + t.id + '.webp'); });
            if (typeof window.__lmThemeChanged === 'function') window.__lmThemeChanged();
        }
        // Frases de Pagi
        var PHRASES = I18N.v2_pagi_phrases || [];
        var txt = document.getElementById('bubbleTxt'), cnt = document.getElementById('bubbleCount');
        if (txt && cnt && PHRASES.length) {
            var order = [], pos = -1, last = -1, busy = false;
            var shuffle = function () {
                order = PHRASES.map(function (_, i) { return i; });
                for (var i = order.length - 1; i > 0; i--) { var j = Math.floor(Math.random() * (i + 1)); var x = order[i]; order[i] = order[j]; order[j] = x; }
                if (order[0] === last) order.push(order.shift());
                pos = -1;
            };
            var show = function (first) {
                if (pos + 1 >= order.length) shuffle();
                pos++; last = order[pos];
                var ap = function () { txt.textContent = PHRASES[last]; cnt.textContent = (pos + 1) + '/' + PHRASES.length; txt.classList.remove('out'); busy = false; };
                if (first || reduce) { ap(); return; }
                busy = true; txt.classList.add('out'); setTimeout(ap, 230);
            };
            var next = function () { if (busy) return; react(true); show(false); };
            document.getElementById('pagiBtn').addEventListener('click', next);
            document.getElementById('bubble').addEventListener('click', next);
            shuffle(); show(true);
        }
        // Selector flotante (14-12): boton compacto que abre los mismos temas desde cualquier punto de la pagina. Aparece al salir del dock de la portada.
        (function () {
            var fab = document.getElementById('themeFab'), btn = document.getElementById('themeFabBtn'), panel = document.getElementById('themeFabPanel');
            if (!fab || !btn || !panel) return;
            function open(v, focusBack) {
                panel.hidden = !v; btn.setAttribute('aria-expanded', String(v));
                if (v) { var cur = panel.querySelector('.sw[aria-pressed="true"]') || panel.querySelector('.sw'); if (cur) cur.focus(); }
                else if (focusBack) btn.focus();
            }
            btn.addEventListener('click', function () { open(panel.hidden, false); });
            document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && !panel.hidden) open(false, true); });
            document.addEventListener('click', function (e) { if (!panel.hidden && !fab.contains(e.target)) open(false, false); });
            var dock = document.querySelector('.theme-dock');
            function vis(show) { fab.classList.toggle('on', show); if (!show && !panel.hidden) open(false, false); }
            if (dock && 'IntersectionObserver' in window) new IntersectionObserver(function (en) { vis(!en[0].isIntersecting); }, { threshold: 0.05 }).observe(dock);
            else vis(true);
        })();
        // Precio de Pro en la region del navegador (14-12). Tabla = foto de precios-regionales.html (26-08-2026); orientativo, el precio final lo fija la tienda.
        (function () {
            var el = document.getElementById('priceRegionDetect');
            if (!el) return;
            var PRICES = {"AE":[21.99,"AED"],"AG":[5.83,"USD"],"AL":[5.69,"USD"],"AM":[5.83,"USD"],"AO":[5.83,"USD"],"AR":[1.74,"USD"],"AT":[5.99,"EUR"],"AU":[8.99,"AUD"],"AW":[5.83,"USD"],"AZ":[5.83,"USD"],"BA":[5.83,"USD"],"BD":[270,"BDT"],"BE":[5.99,"EUR"],"BF":[4.99,"EUR"],"BG":[5.99,"EUR"],"BH":[6.49,"USD"],"BJ":[4.99,"EUR"],"BM":[5.99,"USD"],"BO":[66.99,"BOB"],"BR":[14.99,"BRL"],"BS":[5.83,"USD"],"BY":[7,"USD"],"BZ":[5.83,"USD"],"CA":[7.99,"CAD"],"CD":[5.83,"USD"],"CF":[4.99,"EUR"],"CG":[5.83,"USD"],"CH":[4.7,"CHF"],"CI":[3900,"XOF"],"CL":[3200,"CLP"],"CM":[3900,"XAF"],"CO":[9200,"COP"],"CR":[2600,"CRC"],"CV":[5.83,"USD"],"CY":[5.99,"EUR"],"CZ":[74.99,"CZK"],"DE":[5.99,"EUR"],"DJ":[5.83,"USD"],"DK":[47,"DKK"],"DM":[5.83,"USD"],"DO":[5.83,"USD"],"DZ":[775,"DZD"],"EC":[5.99,"USD"],"EE":[5.99,"EUR"],"EG":[99.99,"EGP"],"ER":[5.83,"USD"],"ES":[4.99,"EUR"],"FI":[6.49,"EUR"],"FJ":[5.83,"USD"],"FM":[5.99,"USD"],"FR":[5.99,"EUR"],"GA":[4.99,"EUR"],"GB":[4.99,"GBP"],"GD":[5.83,"USD"],"GE":[19,"GEL"],"GH":[80,"GHS"],"GI":[4.29,"GBP"],"GM":[5.83,"USD"],"GN":[5.99,"USD"],"GR":[5.99,"EUR"],"GT":[5.83,"USD"],"GW":[4.99,"EUR"],"HK":[44.9,"HKD"],"HN":[5.83,"USD"],"HR":[5.99,"EUR"],"HT":[5.83,"USD"],"HU":[1170,"HUF"],"ID":[31000,"IDR"],"IE":[5.99,"EUR"],"IL":[17,"ILS"],"IN":[199,"INR"],"IQ":[7650,"IQD"],"IS":[6.19,"EUR"],"IT":[5.99,"EUR"],"JM":[5.83,"USD"],"JO":[4.1,"JOD"],"JP":[1020,"JPY"],"KE":[360,"KES"],"KG":[5.83,"USD"],"KH":[5.99,"USD"],"KM":[5.83,"USD"],"KN":[5.83,"USD"],"KR":[8900,"KRW"],"KW":[5.99,"USD"],"KY":[5.99,"USD"],"KZ":[3090,"KZT"],"LA":[5.83,"USD"],"LB":[5.83,"USD"],"LC":[5.83,"USD"],"LI":[5,"CHF"],"LK":[1900,"LKR"],"LR":[5.83,"USD"],"LT":[5.99,"EUR"],"LU":[5.99,"EUR"],"LV":[5.99,"EUR"],"LY":[5.83,"USD"],"MA":[19.99,"MAD"],"MC":[5.99,"EUR"],"MD":[7,"USD"],"MG":[5.83,"USD"],"MK":[5.83,"USD"],"ML":[4.99,"EUR"],"MM":[12000,"MMK"],"MN":[20900,"MNT"],"MO":[46.99,"MOP"],"MT":[5.89,"EUR"],"MU":[5.83,"USD"],"MV":[5.83,"USD"],"MX":[59,"MXN"],"MY":[12.49,"MYR"],"MZ":[5.83,"USD"],"NA":[5.83,"USD"],"NE":[4.99,"EUR"],"NG":[2570,"NGN"],"NI":[5.83,"USD"],"NL":[5.99,"EUR"],"NO":[69,"NOK"],"NP":[6.59,"USD"],"NZ":[10.99,"NZD"],"OM":[5.99,"USD"],"PA":[5.99,"USD"],"PE":[9.99,"PEN"],"PG":[5.83,"USD"],"PH":[119,"PHP"],"PK":[490,"PKR"],"PL":[13.49,"PLN"],"PT":[5.99,"EUR"],"PY":[30000,"PYG"],"QA":[21,"QAR"],"RO":[15.99,"RON"],"RS":[699,"RSD"],"RU":[489,"RUB"],"RW":[5.83,"USD"],"SA":[24.99,"SAR"],"SB":[5.83,"USD"],"SC":[5.83,"USD"],"SE":[69,"SEK"],"SG":[7.99,"SGD"],"SI":[5.99,"EUR"],"SK":[5.99,"EUR"],"SL":[5.83,"USD"],"SM":[4.99,"EUR"],"SN":[3900,"XOF"],"SO":[5.83,"USD"],"SR":[5.83,"USD"],"SV":[5.99,"USD"],"TC":[5.99,"USD"],"TD":[5.83,"USD"],"TG":[4.99,"EUR"],"TH":[104,"THB"],"TJ":[5.83,"USD"],"TM":[5.83,"USD"],"TN":[5.83,"USD"],"TO":[5.83,"USD"],"TR":[97.99,"TRY"],"TT":[5.83,"USD"],"TW":[200,"TWD"],"TZ":[15000,"TZS"],"UA":[89.99,"UAH"],"UG":[6.88,"USD"],"US":[5.99,"USD"],"UY":[5.83,"USD"],"UZ":[6.53,"USD"],"VA":[4.99,"EUR"],"VE":[5.83,"USD"],"VG":[5.99,"USD"],"VN":[45000,"VND"],"VU":[5.83,"USD"],"WS":[5.83,"USD"],"YE":[5.83,"USD"],"ZA":[54.99,"ZAR"],"ZM":[5.83,"USD"],"ZW":[5.83,"USD"]};
            var langs = navigator.languages && navigator.languages.length ? navigator.languages : [navigator.language || ''];
            var cc = '', loc = document.documentElement.lang || 'en';
            for (var i = 0; i < langs.length && !cc; i++) { var mm = /[-_]([A-Za-z]{2})\b/.exec(langs[i] || ''); if (mm && PRICES[mm[1].toUpperCase()]) cc = mm[1].toUpperCase(); }
            if (!cc || cc === 'ES') return;
            try {
                var pr = PRICES[cc];
                var price = new Intl.NumberFormat(loc, { style: 'currency', currency: pr[1] }).format(pr[0]);
                var country = (typeof Intl.DisplayNames === 'function') ? new Intl.DisplayNames([loc], { type: 'region' }).of(cc) : cc;
                el.textContent = (I18N.v2_price_detect || '{country}: {price}').replace('{country}', country).replace('{price}', price);
            } catch (e) { }
        })();
        // Tema inicial: oscuro (no se lee el del sistema ni se recuerda nada entre visitas)
        setTheme('oscuro', false);
    })();

})();

// ─── PROMO BAR ───
function dismissPromo() {
    localStorage.setItem('promo-dismissed', '1');
    document.documentElement.classList.add('promo-dismissed');
}

// ─── STARTUPBAR OFFSET ───
// El widget de StartupBar se inyecta fijo arriba y su altura no es fija. En lugar de suponer 36px,
// medimos su borde inferior real y lo exponemos como --sb-h (franja actual, sigue al scroll) y
// --sb-pad (hueco que se reserva en el body, la mayor altura vista) para que la franja GRATIS y la
// cabecera cuelguen siempre justo debajo y no queden tapadas.
var _sbMax = 0;
function isOurChrome(n) {
    return !n || n === document.documentElement || n === document.body || (n.closest && n.closest('#promo-bar, nav, main, footer'));
}
function findStartupBar() {
    var iframe = document.querySelector('iframe[src*="startupbar"], iframe[src*="startup"]');
    var cand = iframe || null;
    if (!cand) {
        var nodes = document.body.children;
        for (var i = 0; i < nodes.length; i++) {
            var n = nodes[i];
            if (n.id === 'promo-bar' || n.tagName === 'NAV' || n.tagName === 'SCRIPT' || n.tagName === 'MAIN' || n.tagName === 'FOOTER') continue;
            var cs = getComputedStyle(n);
            if ((cs.position === 'fixed' || cs.position === 'sticky') && parseInt(cs.top) < 4) {
                var h = parseInt(cs.height);
                if (h >= 28 && h <= 80) { cand = n; break; }
            }
        }
    }
    if (!cand) {
        var hit = document.elementFromPoint(Math.max(1, window.innerWidth / 2), 3);
        if (hit && !isOurChrome(hit)) cand = hit;
    }
    if (!cand) return null;
    // sube hasta el ancestro fijo/pegajoso (el contenedor real de la franja)
    var el = cand;
    for (var up = cand; up && up !== document.body; up = up.parentElement) {
        var p = getComputedStyle(up).position;
        if (p === 'fixed' || p === 'sticky') el = up;
    }
    return el;
}
function measureStartupBar() {
    var root = document.documentElement;
    var el = findStartupBar();
    var bottom = 0;
    if (el) {
        var r = el.getBoundingClientRect();
        if (r.height >= 20 && r.height <= 120 && r.top < 8) bottom = Math.max(0, Math.round(r.bottom));
    }
    if (bottom > _sbMax) _sbMax = bottom;
    root.style.setProperty('--sb-h', bottom + 'px');
    root.style.setProperty('--sb-pad', _sbMax + 'px');
    root.classList.toggle('startupbar-active', _sbMax > 0);
    return bottom > 0;
}
var _sbRaf = 0;
function scheduleSbMeasure() {
    if (_sbRaf) return;
    _sbRaf = requestAnimationFrame(function () { _sbRaf = 0; measureStartupBar(); });
}
new MutationObserver(scheduleSbMeasure).observe(document.body, { childList: true, subtree: true });
window.addEventListener('scroll', scheduleSbMeasure, { passive: true });
window.addEventListener('resize', scheduleSbMeasure);
window.addEventListener('load', scheduleSbMeasure);
// Respaldo por si el widget se inyecta tarde o dentro de un shadow DOM
var _sbTries = 0;
var _sbTimer = setInterval(function () {
    measureStartupBar();
    if (++_sbTries > 24) clearInterval(_sbTimer);
}, 500);

// ─── Galeria de skins de Pagi: sigue el tema de la web y reproduce al tocar el gesto real de la app ───
(function () {
    var figs = document.querySelectorAll('.skin-fig[data-skin]');
    if (!figs.length) return;
    // Skins completas (Tinta, Glitch, Origami): llevan su propio cuerpo y no cambian con el tema, como en la app
    var FIXED = { ink: 1, glitch: 1, origami: 1 };
    var DIRS = { claro: 'claro', light: 'claro', aurora: 'aurora', oled: 'oled', cuero: 'cuero', ocaso: 'ocaso', cuaderno: 'cuaderno', floresta: 'floresta' };
    function applyTheme() {
        var t = document.documentElement.getAttribute('data-theme');
        var dir = DIRS[t] || '';
        Array.prototype.forEach.call(figs, function (fig) {
            var img = fig.querySelector('img'), sk = fig.getAttribute('data-skin');
            if (!img) return;
            var base = img.getAttribute('data-base');
            if (!base) { base = img.getAttribute('src').replace(/[^\/]+\.png(\?.*)?$/, ''); img.setAttribute('data-base', base); }
            img.setAttribute('src', (dir && !FIXED[sk]) ? base + dir + '/' + sk + '.webp' : base + sk + '.png');
        });
    }
    // Envuelve cada imagen en .skin-pic (caja del tamano del estatico) y le anade el <img> de la animacion, oculto
    Array.prototype.forEach.call(figs, function (fig) {
        var img = fig.querySelector('img');
        if (!img || fig._an) return;
        var pic = document.createElement('span'), an = document.createElement('img');
        pic.className = 'skin-pic';
        an.className = 'skin-anim'; an.alt = ''; an.setAttribute('aria-hidden', 'true'); an.decoding = 'async'; an.draggable = false;
        img.parentNode.insertBefore(pic, img);
        pic.appendChild(img); pic.appendChild(an);
        fig._an = an;
    });
    new MutationObserver(applyTheme).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
    applyTheme();

    // Gesto de toque REAL de la app: pagi/skins/anim/ lleva, por skin y tema, el WebP animado (se reproduce una vez) con los
    // frames que dibuja PagiMascot (pagiTapFx / capas de la skin, PagiTapAnimation.kt) al tocarla. Nada se aproxima en CSS.
    // Duracion (ms) de cada WebP animado: 26 frames x 80 ms; Tinta (escribe «LM») y Glitch duran mas.
    var DUR = { ink: 4080, glitch: 3040 }, DUR_DEFAULT = 2080;
    var reduce = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)');
    var warmed = {};  // url -> true: WebP ya pedido (queda en la cache HTTP del navegador)
    function dirOf(sk) {
        var d = DIRS[document.documentElement.getAttribute('data-theme')] || '';
        return (d && !FIXED[sk]) ? d + '/' : '';
    }
    function staticSrc(fig) {
        var img = fig.querySelector('img'), sk = fig.getAttribute('data-skin'), dir = dirOf(sk);
        return img.getAttribute('data-base') + (dir ? dir + sk + '.webp' : sk + '.png');
    }
    function animSrc(fig) {
        var sk = fig.getAttribute('data-skin');
        return fig.querySelector('img').getAttribute('data-base') + 'anim/' + dirOf(sk) + sk + '.webp';
    }
    // Precarga (al pasar/enfocar/tocar, no al cargar la pagina): deja el WebP en la cache HTTP
    function preloadAnim(fig) {
        var url = animSrc(fig);
        if (warmed[url] || !window.fetch) return;
        warmed[url] = true;
        fetch(url).catch(function () { delete warmed[url]; });
    }
    // La animacion va en un <img> propio superpuesto (.skin-anim), mas grande que el estatico (lienzo con margen, ver CSS) para que
    // nada de lo que sobresale se corte. El estatico no se toca ni se redimensiona: solo se oculta con visibility (sin reflow)
    // cuando el primer fotograma de la animacion ya esta cargado, asi que al tocar no hay hueco ni cambio de tamano ni de sitio.
    function backToStatic(fig) {
        var an = fig._an, img = fig.querySelector('img');
        clearTimeout(fig._timer); fig._tok = (fig._tok || 0) + 1;
        if (img) img.style.visibility = '';
        if (an) { an.onload = null; an.style.visibility = 'hidden'; an.removeAttribute('src'); }
    }
    function play(fig) {
        // Con "reducir movimiento" la app no hace gesto
        if (reduce && reduce.matches) return;
        var img = fig.querySelector('img'), an = fig._an;
        if (!img || !an) return;
        var tok = fig._tok = (fig._tok || 0) + 1, sk = fig.getAttribute('data-skin');
        clearTimeout(fig._timer);
        // Cada toque usa una URL distinta (#n: misma entrada de cache, sin volver a descargar) para que el WebP, que solo
        // se reproduce una vez, arranque otra vez desde el frame 0.
        fig._n = (fig._n || 0) + 1;
        an.onload = function () {
            an.onload = null;
            if (tok !== fig._tok) return;
            an.style.visibility = 'visible';
            img.style.visibility = 'hidden';
            fig._timer = setTimeout(function () { if (tok === fig._tok) backToStatic(fig); }, DUR[sk] || DUR_DEFAULT);
        };
        an.setAttribute('src', animSrc(fig) + '#' + fig._n);
    }
    Array.prototype.forEach.call(figs, function (fig) {
        ['pointerenter', 'focus', 'touchstart'].forEach(function (ev) { fig.addEventListener(ev, function () { preloadAnim(fig); }, { passive: true }); });
        fig.addEventListener('click', function () { play(fig); });
        fig.addEventListener('keydown', function (e) {
            if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); play(fig); }
        });
    });
})();

/* Nervios de Cuaderno (costura de hilo) y Floresta (tallo con hojas): mismo algoritmo que drawCuadernoStitch /
   drawFlorestaStem de la app (ThemeNervios.kt). .nervio = version ancha (1 px = 1 dp, caja 16 / 22); .ar-nerve = mini 28x14. */
(function () {
    var NS = 'http://www.w3.org/2000/svg';
    var root = document.documentElement;
    function f(n) { return Math.round(n * 100) / 100; }
    function cuaderno(w, h, mini) {
        var d = mini ? 4 : 7, g = mini ? 3 : 4, th = mini ? 1.5 : 2, kr = mini ? 3 : 4.5, tl = mini ? 5 : 6, cy = 5;
        var hilo = '#8C2F3A', sh = 'rgba(60,40,20,.32)', cx = w / 2, o = '', x;
        function seg(x1, x2, dy, c) { return '<line x1="' + f(x1) + '" y1="' + f(cy + dy) + '" x2="' + f(x2) + '" y2="' + f(cy + dy) + '" stroke="' + c + '" stroke-width="' + th + '" stroke-linecap="round"/>'; }
        for (x = cx - kr - g; x - d - th / 2 >= 0; x -= d + g) o += seg(x - d, x, th * .55, sh) + seg(x - d, x, 0, hilo);
        for (x = cx + kr + g; x + d + th / 2 <= w; x += d + g) o += seg(x, x + d, th * .55, sh) + seg(x, x + d, 0, hilo);
        o += '<circle cx="' + f(cx) + '" cy="' + f(cy + th * .55) + '" r="' + kr + '" fill="' + sh + '"/>';
        o += '<circle cx="' + f(cx) + '" cy="' + cy + '" r="' + kr + '" fill="#F8F1DC" stroke="' + hilo + '" stroke-width="' + th + '"/>';
        o += '<path d="M' + f(cx - 1) + ' ' + (cy + kr) + 'Q' + f(cx - tl * .3) + ' ' + f(cy + kr + tl * .6) + ' ' + f(cx - tl * .9) + ' ' + f(cy + kr + tl) +
             'M' + f(cx + 1) + ' ' + (cy + kr) + 'Q' + f(cx + tl * .4) + ' ' + f(cy + kr + tl * .5) + ' ' + f(cx + tl * .7) + ' ' + f(cy + kr + tl * .9) +
             '" fill="none" stroke="' + hilo + '" stroke-width="' + th * .75 + '" stroke-linecap="round"/>';
        return o;
    }
    function floresta(w, h, mini) {
        var gap = mini ? 4.6 : 13, len = mini ? 4.4 : 6.5, th = mini ? 1.1 : 1.5, cy = mini ? 4 : 7, minX = mini ? 3 : 7;
        var ink = '#33251A', cx = w / 2, o, x, i = 0, off;
        function wave(x) { return cy + Math.sin(x / (gap * 1.1)) * h * .1; }
        o = '<path d="M2 ' + f(wave(2));
        for (x = 3; x <= w - 2; x += 1) o += 'L' + x + ' ' + f(wave(x));
        o += '" fill="none" stroke="#1B6E31" stroke-width="' + th + '" stroke-linecap="round" stroke-linejoin="round"/>';
        var lw = len * .34;
        var lp = 'M0 0C' + f(lw) + ' ' + f(-len * .3) + ' ' + f(lw) + ' ' + f(-len * .7) + ' 0 ' + -len + 'C' + f(-lw) + ' ' + f(-len * .7) + ' ' + f(-lw) + ' ' + f(-len * .3) + ' 0 0Z';
        function leaf(x, y, a, c) { return '<path d="' + lp + '" transform="translate(' + f(x) + ' ' + f(y) + ') rotate(' + a + ')" fill="' + c + '" stroke="' + ink + '" stroke-width="' + f(th * .45) + '" stroke-linejoin="round"/>'; }
        for (off = gap * .6; cx - off >= minX; off += gap, i++) {
            var up = i % 2 === 0, c = up ? '#4FB05B' : '#2E9A47';
            o += leaf(cx - off, wave(cx - off), up ? -38 : 218, c) + leaf(cx + off, wave(cx + off), up ? 38 : 142, c);
        }
        [3, w - 3].forEach(function (x) {
            o += '<circle cx="' + f(x) + '" cy="' + f(wave(x)) + '" r="' + f(len * .24) + '" fill="#C0397B" stroke="' + ink + '" stroke-width="' + f(th * .4) + '"/>';
        });
        return o;
    }
    function render() {
        var t = root.getAttribute('data-theme');
        var els = document.querySelectorAll('.nervio, .ar-nerve');
        Array.prototype.forEach.call(els, function (el) {
            var old = el.querySelector('svg.nv-svg');
            if (old) el.removeChild(old);
            if (t !== 'cuaderno' && t !== 'floresta') return;
            var mini = el.classList.contains('ar-nerve');
            var w = mini ? 28 : el.clientWidth, h = mini ? 14 : (t === 'cuaderno' ? 16 : 22);
            if (!w) return;
            var s = document.createElementNS(NS, 'svg');
            s.setAttribute('class', 'nv-svg');
            s.setAttribute('viewBox', '0 0 ' + w + ' ' + h);
            s.setAttribute('aria-hidden', 'true');
            s.innerHTML = t === 'cuaderno' ? cuaderno(w, h, mini) : floresta(w, h, mini);
            el.appendChild(s);
        });
    }
    var raf = 0;
    function later() { if (raf) return; raf = requestAnimationFrame(function () { raf = 0; render(); }); }
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', render); else render();
    window.addEventListener('load', render);
    window.addEventListener('resize', later);
    new MutationObserver(render).observe(root, { attributes: true, attributeFilter: ['data-theme'] });
})();
