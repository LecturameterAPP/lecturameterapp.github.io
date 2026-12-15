/* Lecturameter web: contador propio y anonimo de visitas y clics (sin cookies, sin terceros).
 *
 * - Envia {t:"view"|"click", path, target?, lang?, ref?} al Worker de LM Intelligence (POST /web/hit).
 * - A los visitantes no se les guarda nada en el navegador (ni cookies ni localStorage); solo el propietario guarda una marca de exclusion (ver abajo). El servidor no guarda la IP.
 * - Si el navegador manda "No rastrear" (Do Not Track), no envia nada.
 * - Exclusion del propietario: abrir <web>/?lm_owner=1 deja una marca local (localStorage "lm_owner") en ESE navegador y
 *   desde entonces no se envia nada (ni visitas ni clics); <web>/?lm_owner=0 la quita. La marca la pone solo quien abre la URL,
 *   no identifica a nadie y nunca se envia al servidor.
 * - UTM: si la URL trae utm_source / utm_medium / utm_campaign (convencion: landing_utm.md en Recursos LM/mockups/tanda_1211/landing/), se envian junto a la
 *   visita y a los clics de esa misma pagina como utm:{s,m,c}. No se guardan en el navegador.
 * - Propagacion a Google Play: si la URL de la pagina trae utm_source / utm_medium / utm_campaign (limpiados igual que arriba), se reescribe el
 *   href de los enlaces a play.google.com cambiando su parametro "referrer" por encodeURIComponent("utm_source=..&utm_medium=..&utm_campaign=..").
 *   Lo que falte se rellena con lo que el enlace ya traia (hoy utm_source=landing&utm_medium=web) y se conservan utm_content / utm_term del referrer.
 *   Sin UTM en la pagina los enlaces no se tocan. Esto ocurre ANTES de las salidas por No rastrear y por lm_owner porque no envia nada a ningun servidor.
 * - Franja «¿Te interesaria una version para Mac?» (data-mac-interest, en la cabecera comun): un clic envia {t:"click", target:"mac-interest"}
 *   UNA sola vez por navegador. El boton pasa a «Gracias» y se recuerda en localStorage "lm_mac_interest" (solo el estado del boton, no se envia ni identifica a nadie).
 *   Con No rastrear o marca de propietario el boton funciona igual pero no se envia nada.
 * - Franja de recomendaciones personalizadas (id reco-strip, bajo la de Mac): dos preguntas de respuesta unica. Cada respuesta envia UN clic
 *   {t:"click", target:"reco-q1-<yes|maybe|no|unsure>"} y, si se contesta la segunda (opcional), {target:"reco-q2-<rated|favorites|series|recent|mix>"}.
 *   Mismo envio que la de Mac (solo path e idioma, sin UTM ni datos personales). Se recuerda en localStorage "lm_reco_q1" / "lm_reco_q2" (solo
 *   para no volver a preguntar; no se envia). Con No rastrear o marca de propietario funciona igual pero no se envia nada.
 * - Franja de copias en mas sitios (id backup-strip, bajo la de recomendaciones): botones de seleccion MULTIPLE (webdav, nas, dropbox, onedrive, nextcloud,
 *   mega, other). Marcar uno envia UN clic {t:"click", target:"backup-dest-<id>"} por navegador y opcion (solo path e idioma, sin UTM ni datos personales).
 *   El boton queda marcado y se recuerda en localStorage "lm_backup_dest" (lista de ids, solo el estado de los botones; no se envia). Desmarcar no envia
 *   nada ni borra el clic: para no reenviar al volver a marcar se guarda tambien "lm_backup_dest_sent" (ids ya enviados; tampoco se envia).
 *   Tras marcar al menos uno sale un «Gracias» discreto sin ocultar los botones. Con No rastrear o marca de propietario funciona igual pero no se envia nada.
 * - Pregunta del navegador (id browser-strip, tras la de Mac): «¿Y en tu navegador?» Si/No y, si Si, «¿Que navegador usas?» (chrome, safari, firefox, edge, other).
 *   Cada paso envia UN clic {t:"click", target:"browser-q1-<yes|no>"} / "browser-q2-<chrome|safari|firefox|edge|other>" (solo path e idioma, sin UTM ni datos personales).
 *   Una respuesta por navegador y paso; se recuerda en localStorage "lm_browser_q1" / "lm_browser_q2" (solo estado; no se envia). Con No rastrear o marca de propietario funciona igual pero no se envia nada.
 * - Pregunta de dispositivos (id devices-strip, tras la del navegador): «¿Usas Lecturameter en mas de un dispositivo?» Solo en uno / En dos / En tres o mas (respuesta unica) y,
 *   si no es «Solo en uno», «¿En cuales?» con seleccion MULTIPLE (phone, tablet, ipad). Envia UN clic {t:"click", target:"devices-q1-<one|two|three_plus>"} y uno por opcion
 *   marcada "devices-q2-<phone|tablet|ipad>" (solo path e idioma, sin UTM ni datos personales). Se recuerda en localStorage "lm_devices_q1" (respuesta), "lm_devices_q2" (lista marcada) y
 *   "lm_devices_q2_sent" (ids ya enviados; solo estado, no se envian). Desmarcar no envia nada ni borra el clic ni reenvia al volver a marcar. Tras responder sale un «Gracias» discreto.
 *   Con No rastrear o marca de propietario funciona igual pero no se envia nada.
 * - Pregunta «version infantil» (id kids-strip, ultima de la seccion de preguntas): Si/No (una respuesta por navegador) envia UN clic
 *   {t:"click", target:"kids-version-<yes|no>"}. Al final de la seccion hay UN comentario general siempre visible (id survey-comment) que envia
 *   {t:"feedback", q:"general", a:"", text, path, lang} (el texto solo lo escribe quien quiere; no se pide ningun dato personal). Se recuerda en
 *   localStorage "lm_kids_version" / "lm_survey_comment" (solo estado; no se envia). La seccion entera (id survey, <details>) sale plegada en movil y abierta en escritorio; si el usuario la abre/cierra se recuerda en "lm_survey_closed". Con No rastrear
 *   o marca de propietario funciona igual pero no se envia nada.
 * - Clics: target = data-track del enlace (o de un ancestro); si no, se deduce del href:
 *   play / appstore / lm99-play / lm99-appstore / blog / outbound:<host>. Otros enlaces internos no se cuentan.
 */
(function () {
    'use strict';
    var ENDPOINT = 'https://lecturameter-intelligence.appaugur.workers.dev/web/hit';

    // UTM de la pagina actual (solo en memoria).
    var utm = null;
    try {
        var q = new URLSearchParams(location.search);
        var clean = function (v) { return (v || '').toLowerCase().replace(/[^a-z0-9_.-]/g, '').slice(0, 40); };
        var us = clean(q.get('utm_source')), um = clean(q.get('utm_medium')), uc = clean(q.get('utm_campaign'));
        if (us || um || uc) utm = { s: us, m: um, c: uc };
    } catch (e) {}

    // Franja de interes por una version para Mac (ver cabecera). El envio real lo enchufa mas abajo send(); antes de eso (o con DNT/propietario) no hace nada.
    var macSend = function () {};
    function macInit() {
        try {
            var b = document.querySelector('[data-mac-interest]');
            if (!b) return;
            var mark = function () { b.disabled = true; b.classList.add('done'); };
            var done = false;
            try { done = localStorage.getItem('lm_mac_interest') === '1'; } catch (e) {}
            if (done) { mark(); return; }
            b.addEventListener('click', function () {
                if (b.disabled) return;
                mark();
                try { localStorage.setItem('lm_mac_interest', '1'); } catch (e) {}
                macSend();
            });
        } catch (e) {}
    }
    macInit();

    // Franja de recomendaciones (ver cabecera). Pregunta 1 -> pregunta 2 opcional -> gracias. Quien ya contesto la 1 no la vuelve a ver.
    var recoSend = function () {};
    function recoInit() {
        try {
            var root = document.getElementById('reco-strip');
            if (!root) return;
            var s1 = root.querySelector('[data-reco-step="1"]'), s2 = root.querySelector('[data-reco-step="2"]'), th = root.querySelector('.reco-thanks');
            var get = function (k) { try { return localStorage.getItem(k); } catch (e) { return null; } };
            var set = function (k, v) { try { localStorage.setItem(k, v); } catch (e) {} };
            if (get('lm_reco_q1')) { root.hidden = true; return; }
            var answer = function (step, key, next) {
                return function (ev) {
                    var b = ev.target.closest ? ev.target.closest('[data-reco-a]') : null;
                    if (!b || b.disabled) return;
                    var a = b.getAttribute('data-reco-a');
                    set(key, a);
                    recoSend('reco-q' + step + '-' + a);
                    next();
                };
            };
            s1.addEventListener('click', answer(1, 'lm_reco_q1', function () { s1.hidden = true; th.hidden = false; s2.hidden = false; }));
            s2.addEventListener('click', answer(2, 'lm_reco_q2', function () { s2.hidden = true; }));
        } catch (e) {}
    }
    recoInit();

    // Franja de copias en mas sitios (ver cabecera). Seleccion multiple: marcar envia una vez por opcion; desmarcar no envia nada.
    var backupSend = function () {};
    function backupInit() {
        try {
            var root = document.getElementById('backup-strip');
            if (!root) return;
            var th = root.querySelector('.reco-thanks');
            var read = function (k) { try { var v = JSON.parse(localStorage.getItem(k) || '[]'); return Array.isArray(v) ? v.filter(function (x) { return typeof x === 'string'; }) : []; } catch (e) { return []; } };
            var write = function (k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} };
            var on = read('lm_backup_dest'), sent = read('lm_backup_dest_sent');
            var sync = function () {
                var btns = root.querySelectorAll('[data-backup-dest]');
                for (var i = 0; i < btns.length; i++) {
                    var marked = on.indexOf(btns[i].getAttribute('data-backup-dest')) >= 0;
                    btns[i].classList.toggle('done', marked);
                    btns[i].setAttribute('aria-pressed', marked ? 'true' : 'false');
                }
                if (th) th.hidden = on.length === 0;
            };
            sync();
            root.addEventListener('click', function (ev) {
                var b = ev.target.closest ? ev.target.closest('[data-backup-dest]') : null;
                if (!b) return;
                var id = b.getAttribute('data-backup-dest');
                var i = on.indexOf(id);
                if (i >= 0) { on.splice(i, 1); write('lm_backup_dest', on); sync(); return; }
                on.push(id); write('lm_backup_dest', on); sync();
                if (sent.indexOf(id) < 0) { sent.push(id); write('lm_backup_dest_sent', sent); backupSend('backup-dest-' + id); }
            });
        } catch (e) {}
    }
    backupInit();

    // Seccion de preguntas plegable: recuerda si se cerro (solo el estado del <details>, no se envia).
    function surveyInit() {
        try {
            var d = document.getElementById('survey');
            if (!d) return;
            var saved = null;
            try { saved = localStorage.getItem('lm_survey_closed'); } catch (e) {}
            // Sin preferencia guardada: plegado en movil (<= 768 px), abierto en escritorio. Si el usuario lo abre/cierra manda lo que recuerde.
            if (saved === '1' || (saved === null && window.matchMedia && window.matchMedia('(max-width: 768px)').matches)) d.open = false;
            d.addEventListener('toggle', function () { try { localStorage.setItem('lm_survey_closed', d.open ? '0' : '1'); } catch (e) {} });
        } catch (e) {}
    }
    surveyInit();

    // Pregunta del navegador (ver cabecera): "¿Y en tu navegador?" Si/No -> si Si, "¿Que navegador?" -> gracias. Una respuesta por navegador y paso.
    var browserSend = function () {};
    function browserInit() {
        try {
            var root = document.getElementById('browser-strip');
            if (!root) return;
            var s1 = root.querySelector('[data-browser-step="1"]'), s2 = root.querySelector('[data-browser-step="2"]'), th = root.querySelector('.reco-thanks');
            var get = function (k) { try { return localStorage.getItem(k); } catch (e) { return null; } };
            var set = function (k, v) { try { localStorage.setItem(k, v); } catch (e) {} };
            var q1 = get('lm_browser_q1'), q2 = get('lm_browser_q2');
            if (q1 !== 'yes' && q1 !== 'no') q1 = null;
            var mark = function (block, attr, val) {
                var btns = block.querySelectorAll('[' + attr + ']');
                for (var i = 0; i < btns.length; i++) {
                    var on = btns[i].getAttribute(attr) === val;
                    btns[i].classList.toggle('done', on);
                    btns[i].setAttribute('aria-pressed', on ? 'true' : 'false');
                    btns[i].disabled = !!val;
                }
            };
            var render = function () {
                mark(s1, 'data-browser-a', q1);
                if (q1 === 'yes') { s2.hidden = !!q2; if (q2) mark(s2, 'data-browser-b', q2); }
                th.hidden = !(q1 === 'no' || (q1 === 'yes' && q2));
                if (q1 === 'yes' && q2) s2.hidden = false;
            };
            render();
            root.addEventListener('click', function (ev) {
                var a = ev.target.closest ? ev.target.closest('[data-browser-a]') : null;
                if (a && !a.disabled && !q1) {
                    q1 = a.getAttribute('data-browser-a');
                    set('lm_browser_q1', q1);
                    browserSend('browser-q1-' + q1);
                    render();
                    if (q1 === 'yes') s2.hidden = false;
                    return;
                }
                var b = ev.target.closest ? ev.target.closest('[data-browser-b]') : null;
                if (b && !b.disabled && q1 === 'yes' && !q2) {
                    q2 = b.getAttribute('data-browser-b');
                    set('lm_browser_q2', q2);
                    browserSend('browser-q2-' + q2);
                    render();
                }
            });
        } catch (e) {}
    }
    browserInit();

    // Pregunta de dispositivos (ver cabecera): paso 1 respuesta unica; paso 2 (si no es "one") seleccion multiple, marcar envia una vez por opcion.
    var devicesSend = function () {};
    function devicesInit() {
        try {
            var root = document.getElementById('devices-strip');
            if (!root) return;
            var s1 = root.querySelector('[data-devices-step="1"]'), s2 = root.querySelector('[data-devices-step="2"]'), th = root.querySelector('.reco-thanks');
            var get = function (k) { try { return localStorage.getItem(k); } catch (e) { return null; } };
            var set = function (k, v) { try { localStorage.setItem(k, v); } catch (e) {} };
            var read = function (k) { try { var v = JSON.parse(localStorage.getItem(k) || '[]'); return Array.isArray(v) ? v.filter(function (x) { return typeof x === 'string'; }) : []; } catch (e) { return []; } };
            var write = function (k, v) { set(k, JSON.stringify(v)); };
            var q1 = get('lm_devices_q1');
            if (q1 !== 'one' && q1 !== 'two' && q1 !== 'three_plus') q1 = null;
            var on = read('lm_devices_q2'), sent = read('lm_devices_q2_sent');
            var render = function () {
                var a = s1.querySelectorAll('[data-devices-a]'), b = s2.querySelectorAll('[data-devices-b]'), i;
                for (i = 0; i < a.length; i++) {
                    var sel = a[i].getAttribute('data-devices-a') === q1;
                    a[i].classList.toggle('done', sel);
                    a[i].setAttribute('aria-pressed', sel ? 'true' : 'false');
                    a[i].disabled = !!q1;
                }
                for (i = 0; i < b.length; i++) {
                    var m = on.indexOf(b[i].getAttribute('data-devices-b')) >= 0;
                    b[i].classList.toggle('done', m);
                    b[i].setAttribute('aria-pressed', m ? 'true' : 'false');
                }
                s2.hidden = !(q1 === 'two' || q1 === 'three_plus');
                th.hidden = !(q1 === 'one' || ((q1 === 'two' || q1 === 'three_plus') && on.length > 0));
            };
            render();
            root.addEventListener('click', function (ev) {
                var a = ev.target.closest ? ev.target.closest('[data-devices-a]') : null;
                if (a && !a.disabled && !q1) {
                    q1 = a.getAttribute('data-devices-a');
                    set('lm_devices_q1', q1);
                    devicesSend('devices-q1-' + q1);
                    render();
                    return;
                }
                var b = ev.target.closest ? ev.target.closest('[data-devices-b]') : null;
                if (b && (q1 === 'two' || q1 === 'three_plus')) {
                    var id = b.getAttribute('data-devices-b'), i = on.indexOf(id);
                    if (i >= 0) { on.splice(i, 1); write('lm_devices_q2', on); render(); return; }
                    on.push(id); write('lm_devices_q2', on); render();
                    if (sent.indexOf(id) < 0) { sent.push(id); write('lm_devices_q2_sent', sent); devicesSend('devices-q2-' + id); }
                }
            });
        } catch (e) {}
    }
    devicesInit();

    // Pregunta de version infantil (ver cabecera). Si/No una vez -> gracias. El envio real lo enchufa kidsSend mas abajo.
    var kidsSend = function () {}, surveyComment = function () {};
    function kidsInit() {
        try {
            var root = document.getElementById('kids-strip');
            if (!root) return;
            var btns = root.querySelectorAll('[data-kids-a]'), th = root.querySelector('.reco-thanks');
            var get = function (k) { try { return localStorage.getItem(k); } catch (e) { return null; } };
            var set = function (k, v) { try { localStorage.setItem(k, v); } catch (e) {} };
            var answer = get('lm_kids_version');
            if (answer !== 'yes' && answer !== 'no') answer = null;
            var render = function () {
                for (var i = 0; i < btns.length; i++) {
                    var on = btns[i].getAttribute('data-kids-a') === answer;
                    btns[i].classList.toggle('done', on);
                    btns[i].setAttribute('aria-pressed', on ? 'true' : 'false');
                    btns[i].disabled = !!answer;
                }
                th.hidden = !answer;
            };
            render();
            root.addEventListener('click', function (ev) {
                var b = ev.target.closest ? ev.target.closest('[data-kids-a]') : null;
                if (!b || b.disabled || answer) return;
                answer = b.getAttribute('data-kids-a');
                set('lm_kids_version', answer);
                kidsSend(answer);
                render();
            });
        } catch (e) {}
    }
    kidsInit();

    // Comentario general de la seccion de preguntas (ver cabecera): siempre visible, un envio por navegador (lm_survey_comment). El envio real lo enchufa surveyComment mas abajo.
    function surveyCommentInit() {
        try {
            var root = document.getElementById('survey-comment');
            if (!root) return;
            var form = root.querySelector('.survey-comment-form'), th = root.querySelector('.reco-thanks'), ta = root.querySelector('.survey-text');
            var sent = false;
            try { sent = localStorage.getItem('lm_survey_comment') === '1'; } catch (e) {}
            var render = function () { form.hidden = sent; th.hidden = !sent; };
            render();
            form.addEventListener('submit', function (ev) {
                ev.preventDefault();
                var text = (ta.value || '').trim();
                if (sent || !text) return;
                sent = true;
                try { localStorage.setItem('lm_survey_comment', '1'); } catch (e) {}
                surveyComment(text.slice(0, 1000));
                ta.value = '';
                render();
            });
        } catch (e) {}
    }
    surveyCommentInit();

    // Propagacion de UTM a Google Play (ver cabecera). Va ANTES de las salidas de abajo: no envia nada a ningun servidor.
    function tagPlayLinks() {
        if (!utm) return;
        var links = document.querySelectorAll('a[href*="play.google.com"]');
        for (var i = 0; i < links.length; i++) {
            try {
                var raw = links[i].getAttribute('href');
                var u = new URL(raw, location.href);
                if (u.hostname !== 'play.google.com') continue;
                var cur = new URLSearchParams(u.searchParams.get('referrer') || '');
                var parts = [];
                var s = utm.s || cur.get('utm_source'), m = utm.m || cur.get('utm_medium'), c = utm.c || cur.get('utm_campaign');
                if (s) parts.push('utm_source=' + s);
                if (m) parts.push('utm_medium=' + m);
                if (c) parts.push('utm_campaign=' + c);
                ['utm_content', 'utm_term'].forEach(function (k) {
                    if (cur.get(k)) parts.push(k + '=' + encodeURIComponent(cur.get(k)));
                });
                var ref = 'referrer=' + encodeURIComponent(parts.join('&'));
                var hash = raw.indexOf('#') >= 0 ? raw.slice(raw.indexOf('#')) : '';
                var base = raw.split('#')[0];
                var qi = base.indexOf('?');
                var path = qi >= 0 ? base.slice(0, qi) : base;
                var kept = (qi >= 0 ? base.slice(qi + 1).split('&') : []).filter(function (p) { return p && p.split('=')[0] !== 'referrer'; });
                kept.push(ref);
                links[i].setAttribute('href', path + '?' + kept.join('&') + hash);
            } catch (e) {}
        }
    }
    try {
        tagPlayLinks();
        if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', tagPlayLinks);
    } catch (e) {}

    try {
        if (navigator.doNotTrack === '1' || window.doNotTrack === '1' || navigator.msDoNotTrack === '1') return;
    } catch (e) {}
    if (!/^https?:$/.test(location.protocol)) return;

    // Exclusion del propietario (ver cabecera).
    try {
        var qs = new URLSearchParams(location.search);
        if (qs.get('lm_owner') === '1') localStorage.setItem('lm_owner', '1');
        else if (qs.get('lm_owner') === '0') localStorage.removeItem('lm_owner');
        if (localStorage.getItem('lm_owner') === '1') return;
    } catch (e) {}

    function send(payload) {
        try {
            var body = JSON.stringify(payload);
            // text/plain: peticion "simple" de CORS, sin preflight.
            if (navigator.sendBeacon && navigator.sendBeacon(ENDPOINT, new Blob([body], { type: 'text/plain;charset=UTF-8' }))) return;
            fetch(ENDPOINT, { method: 'POST', body: body, headers: { 'Content-Type': 'text/plain;charset=UTF-8' }, keepalive: true, credentials: 'omit', mode: 'cors' }).catch(function () {});
        } catch (e) {}
    }

    function lang() { return document.documentElement.getAttribute('lang') || ''; }

    macSend = function () { send({ t: 'click', path: location.pathname, target: 'mac-interest', lang: lang() }); };
    recoSend = function (target) { send({ t: 'click', path: location.pathname, target: target, lang: lang() }); };
    backupSend = function (target) { send({ t: 'click', path: location.pathname, target: target, lang: lang() }); };
    browserSend = function (target) { send({ t: 'click', path: location.pathname, target: target, lang: lang() }); };
    devicesSend = function (target) { send({ t: 'click', path: location.pathname, target: target, lang: lang() }); };
    kidsSend = function (a) { send({ t: 'click', path: location.pathname, target: 'kids-version-' + a, lang: lang() }); };
    surveyComment = function (text) { send({ t: 'feedback', q: 'general', a: '', text: text, path: location.pathname, lang: lang() }); };

    var view = { t: 'view', path: location.pathname, lang: lang(), ref: document.referrer || '' };
    if (utm) view.utm = utm;
    send(view);

    function targetFor(a) {
        var tracked = a.closest('[data-track]');
        if (tracked) return tracked.getAttribute('data-track');
        var u;
        try { u = new URL(a.href, location.href); } catch (e) { return ''; }
        if (u.protocol !== 'http:' && u.protocol !== 'https:') return '';
        var is99 = /1999|id6825334284|ySpHndhY/i.test(u.href);
        if (u.hostname === 'play.google.com') return is99 ? 'lm99-play' : 'play';
        if (u.hostname === 'apps.apple.com' || u.hostname === 'testflight.apple.com') return is99 ? 'lm99-appstore' : 'appstore';
        if (u.host === location.host) return /(^|\/)blog(\/|$)/.test(u.pathname) ? 'blog' : '';
        return 'outbound:' + u.hostname;
    }

    function onClick(ev) {
        var el = ev.target;
        if (!el || !el.closest) return;
        var a = el.closest('a[href]');
        if (!a) return;
        var target = targetFor(a);
        if (target) {
            var click = { t: 'click', path: location.pathname, target: target, lang: lang() };
            if (utm) click.utm = utm;
            send(click);
        }
    }
    document.addEventListener('click', onClick, true);
    document.addEventListener('auxclick', onClick, true);
})();
