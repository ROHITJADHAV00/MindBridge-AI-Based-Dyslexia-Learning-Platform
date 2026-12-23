/* Dyslexia-friendly mode: font, spacing and colour themes (saved in the browser) */
(function () {
    const MODE_KEY = 'dyslexiaMode';
    const THEME_KEY = 'dyslexiaTheme';
    const THEMES = ['theme-cream', 'theme-blue', 'theme-professional'];

    function read(key, fallback) {
        try { const v = localStorage.getItem(key); return v === null ? fallback : v; }
        catch (e) { return fallback; }
    }
    function write(key, value) { try { localStorage.setItem(key, value); } catch (e) { } }

    function apply() {
        const on = read(MODE_KEY, 'false') === 'true';
        const theme = read(THEME_KEY, 'professional');
        document.body.classList.remove.apply(document.body.classList, THEMES);
        document.body.classList.toggle('dyslexia-mode', on);
        if (on) { document.body.classList.add('theme-' + theme); }
        const toggle = document.getElementById('dyslexiaToggleBtn');
        if (toggle) { toggle.setAttribute('aria-pressed', String(on)); toggle.classList.toggle('active', on); }
        document.querySelectorAll('[data-dys-theme]').forEach(function (el) {
            el.classList.toggle('active', el.getAttribute('data-dys-theme') === theme);
        });
    }

    document.addEventListener('DOMContentLoaded', function () {
        const toggle = document.getElementById('dyslexiaSwitch');
        if (toggle) {
            toggle.addEventListener('click', function (e) {
                e.preventDefault();
                write(MODE_KEY, read(MODE_KEY, 'false') === 'true' ? 'false' : 'true');
                apply();
            });
        }
        document.querySelectorAll('[data-dys-theme]').forEach(function (el) {
            el.addEventListener('click', function (e) {
                e.preventDefault();
                write(THEME_KEY, el.getAttribute('data-dys-theme'));
                write(MODE_KEY, 'true');
                apply();
            });
        });
        apply();
    });
})();
