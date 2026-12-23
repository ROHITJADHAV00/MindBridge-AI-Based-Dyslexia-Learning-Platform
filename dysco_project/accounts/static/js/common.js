/* DysCo common JavaScript (Vanilla JS) - loaded on every page by navbar.html */
window.DysCo = (function () {

    function getCookie(name) {
        const parts = ('; ' + document.cookie).split('; ' + name + '=');
        return parts.length === 2 ? decodeURIComponent(parts.pop().split(';').shift()) : '';
    }

    // ---------- small pop-up messages ----------
    function notify(message, type) {
        type = type || 'info';
        let box = document.getElementById('dyscoToasts');
        if (!box) {
            box = document.createElement('div');
            box.id = 'dyscoToasts';
            box.style.cssText = 'position:fixed;top:80px;left:50%;transform:translateX(-50%);z-index:2000;width:min(92vw,460px);';
            document.body.appendChild(box);
        }
        const el = document.createElement('div');
        el.className = 'alert alert-' + type + ' shadow mb-2';
        el.setAttribute('role', 'alert');
        el.textContent = message;
        box.appendChild(el);
        setTimeout(function () { el.remove(); }, 4500);
    }

    // ---------- talking to Django (CSRF protected) ----------
    async function request(url, options) {
        let response;
        try {
            response = await fetch(url, options);
        } catch (e) {
            return { ok: false, status: 0, data: { message: 'Network error. Please check your connection.' } };
        }
        let data = null;
        try { data = await response.json(); } catch (e) { data = { message: 'Unexpected server response.' }; }
        return { ok: response.ok, status: response.status, data: data };
    }

    function postJSON(url, payload) {
        return request(url, {
            method: 'POST',
            credentials: 'same-origin',
            headers: { 'Content-Type': 'application/json', 'X-CSRFToken': getCookie('csrftoken') },
            body: JSON.stringify(payload || {})
        });
    }

    function postForm(url, formData) {
        return request(url, {
            method: 'POST',
            credentials: 'same-origin',
            headers: { 'X-CSRFToken': getCookie('csrftoken') },
            body: formData
        });
    }

    function getJSON(url) {
        return request(url, { credentials: 'same-origin' });
    }

    // ---------- game progress ----------
    async function recordProgress(gameType, score, total, passed, metadata) {
        const res = await postJSON('/progress/record/', {
            game_type: gameType, score: score, total: total,
            passed: passed, metadata: metadata || {}
        });
        if (!res.ok) { notify((res.data && res.data.message) || 'Could not save progress.', 'warning'); }
        return res;
    }

    // ---------- text shared between pages (TTS / STT -> games) ----------
    function setSharedText(text, lang) {
        try {
            localStorage.setItem('dysco_shared_text', text || '');
            localStorage.setItem('dysco_shared_lang', lang || '');
        } catch (e) { /* storage blocked */ }
    }
    function getSharedText() {
        try { return { text: localStorage.getItem('dysco_shared_text') || '', lang: localStorage.getItem('dysco_shared_lang') || '' }; }
        catch (e) { return { text: '', lang: '' }; }
    }

    // ---------- browser voices (Text-to-Speech) ----------
    function loadVoices() {
        return new Promise(function (resolve) {
            if (!('speechSynthesis' in window)) { resolve([]); return; }
            let voices = window.speechSynthesis.getVoices();
            if (voices.length) { resolve(voices); return; }
            const done = function () { resolve(window.speechSynthesis.getVoices()); };
            window.speechSynthesis.onvoiceschanged = done;
            setTimeout(done, 1500);
        });
    }

    function fillVoiceSelect(select, voices, preferredName) {
        select.innerHTML = '';
        voices.forEach(function (v, i) {
            const o = document.createElement('option');
            o.value = String(i);
            o.textContent = v.name + ' (' + v.lang + ')';
            if (preferredName && v.name === preferredName) { o.selected = true; }
            select.appendChild(o);
        });
    }

    function speak(text, voice, rate, handlers) {
        if (!('speechSynthesis' in window)) { notify('Speech is not supported in this browser.', 'danger'); return null; }
        const u = new SpeechSynthesisUtterance(text);
        if (voice) { u.voice = voice; u.lang = voice.lang; }
        u.rate = rate || 1;
        handlers = handlers || {};
        if (handlers.onstart) u.onstart = handlers.onstart;
        if (handlers.onend) u.onend = handlers.onend;
        u.onerror = handlers.onend || null;
        window.speechSynthesis.cancel();
        window.speechSynthesis.speak(u);
        return u;
    }

    // ---------- text similarity (used by the pronunciation game) ----------
    function editDistance(a, b) {
        const m = a.length, n = b.length;
        const dp = [];
        for (let i = 0; i <= m; i++) { dp[i] = [i]; }
        for (let j = 0; j <= n; j++) { dp[0][j] = j; }
        for (let i = 1; i <= m; i++) {
            for (let j = 1; j <= n; j++) {
                const cost = a[i - 1] === b[j - 1] ? 0 : 1;
                dp[i][j] = Math.min(dp[i - 1][j] + 1, dp[i][j - 1] + 1, dp[i - 1][j - 1] + cost);
            }
        }
        return dp[m][n];
    }
    function similarity(a, b) {
        a = (a || '').trim().toLowerCase();
        b = (b || '').trim().toLowerCase();
        const longest = Math.max(a.length, b.length);
        if (longest === 0) { return 1; }
        return (longest - editDistance(a, b)) / longest;
    }

    function escapeHtml(s) {
        return String(s).replace(/[&<>"']/g, function (c) {
            return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
        });
    }

    return {
        getCookie, notify, postJSON, postForm, getJSON, recordProgress,
        setSharedText, getSharedText, loadVoices, fillVoiceSelect, speak,
        similarity, escapeHtml
    };
})();
