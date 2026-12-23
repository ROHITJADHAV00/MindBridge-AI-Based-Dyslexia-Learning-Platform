/* MindBridge home page: interactive hero background (Vanilla JS) */
document.addEventListener('DOMContentLoaded', function () {
    const hero = document.getElementById('hero');
    const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    // ---------- fade-in when sections scroll into view ----------
    const items = document.querySelectorAll('.reveal');
    if ('IntersectionObserver' in window && !reduce) {
        const io = new IntersectionObserver(function (entries) {
            entries.forEach(function (e) {
                if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); }
            });
        }, { threshold: 0.15 });
        items.forEach(function (el) { io.observe(el); });
    } else {
        items.forEach(function (el) { el.classList.add('in'); });
    }

    if (!hero || reduce) { return; }

    // ---------- mouse parallax on the background and floating icons ----------
    const bg = hero.querySelector('.hero-bg');
    const layers = hero.querySelectorAll('[data-depth]');
    let targetX = 0, targetY = 0, curX = 0, curY = 0, frame = null;

    function tick() {
        curX += (targetX - curX) * 0.08;
        curY += (targetY - curY) * 0.08;
        bg.style.transform = 'translate(' + (-curX * 36).toFixed(1) + 'px,' + (-curY * 36).toFixed(1) + 'px) scale(1.08)';
        layers.forEach(function (el) {
            const d = parseFloat(el.getAttribute('data-depth')) || 20;
            el.style.transform = 'translate(' + (curX * d).toFixed(1) + 'px,' + (curY * d).toFixed(1) + 'px)';
        });
        if (Math.abs(targetX - curX) > 0.001 || Math.abs(targetY - curY) > 0.001) {
            frame = requestAnimationFrame(tick);
        } else { frame = null; }
    }

    hero.addEventListener('pointermove', function (e) {
        if (e.pointerType && e.pointerType !== 'mouse') { return; }   // phones: only the floating animation
        const r = hero.getBoundingClientRect();
        targetX = (e.clientX - r.left) / r.width - 0.5;
        targetY = (e.clientY - r.top) / r.height - 0.5;
        hero.style.setProperty('--mx', (e.clientX - r.left) + 'px');
        hero.style.setProperty('--my', (e.clientY - r.top) + 'px');
        if (!frame) { frame = requestAnimationFrame(tick); }
    });
    hero.addEventListener('pointerleave', function () {
        targetX = 0; targetY = 0;
        if (!frame) { frame = requestAnimationFrame(tick); }
    });

    // ---------- click / tap: a small star pops up ----------
    hero.addEventListener('click', function (e) {
        if (e.target.closest('a, button')) { return; }
        const r = hero.getBoundingClientRect();
        const s = document.createElement('span');
        s.className = 'spark';
        s.textContent = '✦';
        s.style.left = (e.clientX - r.left) + 'px';
        s.style.top = (e.clientY - r.top) + 'px';
        hero.appendChild(s);
        setTimeout(function () { s.remove(); }, 900);
    });
});
