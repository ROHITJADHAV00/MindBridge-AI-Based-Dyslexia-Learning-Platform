/* Flashcard games (vanilla JS): Memory Match, Multiple Choice, Word Builder, Category Sort */
(function () {
    const cards = JSON.parse(document.getElementById('cards-data').textContent);
    const root = document.getElementById('gameRoot');
    const esc = DysCo.escapeHtml;
    let memoryOffset = 0;

    function shuffle(list) {
        const a = list.slice();
        for (let i = a.length - 1; i > 0; i--) {
            const j = Math.floor(Math.random() * (i + 1));
            const t = a[i]; a[i] = a[j]; a[j] = t;
        }
        return a;
    }

    // every game ends here: 60% or more = passed (original rule)
    function saveResult(correct, total, extra) {
        const passed = total > 0 && correct / total >= 0.6;
        DysCo.recordProgress('flashcards', correct, total, passed, extra || {});
        return passed;
    }

    function resultScreen(title, correct, total, again) {
        const pct = Math.round((correct / total) * 100);
        const msg = pct >= 80 ? 'Excellent work!' : pct >= 60 ? 'Good job!' : pct >= 40 ? 'Keep practicing!' : 'Need more practice!';
        root.innerHTML =
            '<div class="card shadow text-center mx-auto" style="max-width:560px;"><div class="card-body p-4">' +
            '<h3>' + esc(title) + ' - Results</h3>' +
            '<h1 class="display-4 my-3">' + correct + ' / ' + total + '</h1>' +
            '<p class="lead">' + pct + '% - ' + msg + '</p>' +
            '<button id="againBtn" class="btn btn-primary me-2">Play Again</button>' +
            '<button id="menuBtn" class="btn btn-secondary">Back to Games</button></div></div>';
        document.getElementById('againBtn').onclick = again;
        document.getElementById('menuBtn').onclick = menu;
    }

    function needMore(title, text) {
        root.innerHTML = '<div class="alert alert-info"><h5>' + esc(title) + '</h5><p>' + esc(text) +
            '</p><button id="menuBtn" class="btn btn-secondary">Back to Games</button></div>';
        document.getElementById('menuBtn').onclick = menu;
    }

    // ------------------------------------------------ MENU
    function menu() {
        const tiles = [
            { id: 'memory', icon: '🧠', name: 'Memory Match', info: 'Find the matching pairs.', need: 4, run: memoryMatch },
            { id: 'multiple', icon: '✅', name: 'Multiple Choice', info: 'What is this picture?', need: 4, run: multipleChoice },
            { id: 'builder', icon: '⌨️', name: 'Word Builder', info: 'Type the name of the picture.', need: 1, run: wordBuilder },
            { id: 'sort', icon: '🗂️', name: 'Category Sort', info: 'Sort cards into two groups.', need: 8, run: categorySort }
        ];
        root.innerHTML = '<div class="row g-4" id="tileRow"></div>' +
            (cards.length === 0 ? '<div class="alert alert-warning mt-4">Create some flashcards first to play the games!</div>' : '');
        const row = document.getElementById('tileRow');
        tiles.forEach(function (t) {
            const ok = cards.length >= t.need;
            const col = document.createElement('div');
            col.className = 'col-md-6 col-lg-3';
            col.innerHTML = '<div class="card game-tile shadow-sm h-100 ' + (ok ? '' : 'disabled') + '"><div class="card-body text-center p-4">' +
                '<div style="font-size:2.4rem;">' + t.icon + '</div><h5 class="mt-2">' + t.name + '</h5>' +
                '<p class="text-muted mb-1">' + t.info + '</p><small class="text-muted">Needs ' + t.need + '+ cards</small></div></div>';
            col.firstChild.addEventListener('click', function () {
                if (!ok) { DysCo.notify('You need at least ' + t.need + ' flashcards for ' + t.name + '.', 'warning'); return; }
                t.run();
            });
            row.appendChild(col);
        });
    }

    // ------------------------------------------------ MEMORY MATCH
    function memoryMatch() {
        if (memoryOffset >= cards.length) { memoryOffset = 0; }
        let pick = cards.slice(memoryOffset, memoryOffset + 6);
        if (pick.length < 6 && cards.length >= 6) { pick = pick.concat(cards.slice(0, 6 - pick.length)); }
        memoryOffset = (memoryOffset + 6) % cards.length;

        const tiles = shuffle(pick.concat(pick)).map(function (c, i) { return { card: c, key: i, open: false, matched: false }; });
        let first = null, lock = false, moves = 0, matchedPairs = 0;

        root.innerHTML = '<div class="d-flex justify-content-between mb-3"><h4>🧠 Memory Match</h4>' +
            '<div>Moves: <strong id="moves">0</strong> <button id="menuBtn" class="btn btn-sm btn-outline-secondary ms-2">Back</button></div></div>' +
            '<div class="memory-grid" id="grid"></div>';
        document.getElementById('menuBtn').onclick = menu;
        const grid = document.getElementById('grid');

        function draw() {
            grid.innerHTML = '';
            tiles.forEach(function (t) {
                const b = document.createElement('button');
                b.className = 'memory-tile' + (t.open || t.matched ? ' open' : '') + (t.matched ? ' matched' : '');
                b.disabled = t.matched;
                b.setAttribute('aria-label', t.open || t.matched ? t.card.name : 'Hidden card');
                b.innerHTML = (t.open || t.matched) ? '<img src="' + esc(t.card.image_url) + '" alt="' + esc(t.card.name) + '">' : '?';
                b.onclick = function () { flip(t); };
                grid.appendChild(b);
            });
        }
        function flip(t) {
            if (lock || t.open || t.matched) { return; }
            t.open = true;
            if (!first) { first = t; draw(); return; }
            moves += 1;
            document.getElementById('moves').textContent = moves;
            const second = t;
            if (first.card.id === second.card.id) {
                first.matched = second.matched = true; first.open = second.open = false;
                matchedPairs += 1; first = null; draw();
                if (matchedPairs === pick.length) {
                    saveResult(matchedPairs, pick.length, { moves: moves, game: 'memory-match' });
                    setTimeout(function () { resultScreen('Memory Match', matchedPairs, pick.length, memoryMatch); }, 600);
                }
            } else {
                lock = true; draw();
                setTimeout(function () { first.open = second.open = false; first = null; lock = false; draw(); }, 900);
            }
        }
        draw();
    }

    // ------------------------------------------------ MULTIPLE CHOICE
    function multipleChoice() {
        const pool = shuffle(cards).slice(0, Math.min(10, cards.length));
        const questions = pool.map(function (c) {
            const wrong = shuffle(cards.filter(function (x) { return x.id !== c.id; })).slice(0, 3);
            return { card: c, options: shuffle([c.name].concat(wrong.map(function (w) { return w.name; }))) };
        });
        let index = 0, score = 0;

        function show() {
            const q = questions[index];
            root.innerHTML = '<div class="card shadow mx-auto" style="max-width:640px;"><div class="card-body p-4">' +
                '<div class="d-flex justify-content-between"><h5>✅ Multiple Choice</h5><span>Question ' + (index + 1) + ' / ' + questions.length + '</span></div>' +
                '<img class="game-image my-3" src="' + esc(q.card.image_url) + '" alt="Flashcard picture">' +
                '<h5 class="mb-3">What is this object?</h5><div id="opts" class="d-grid gap-2"></div>' +
                '<div id="after" class="mt-3"></div></div></div>';
            const opts = document.getElementById('opts');
            q.options.forEach(function (name) {
                const b = document.createElement('button');
                b.className = 'btn btn-outline-primary option-btn';
                b.textContent = name;
                b.onclick = function () { answer(name, b); };
                opts.appendChild(b);
            });
        }
        function answer(name, btn) {
            const q = questions[index];
            const buttons = document.querySelectorAll('#opts button');
            buttons.forEach(function (b) {
                b.disabled = true;
                if (b.textContent === q.card.name) { b.className = 'btn btn-success option-btn'; }
            });
            if (name === q.card.name) { score += 1; } else { btn.className = 'btn btn-danger option-btn'; }
            const last = index === questions.length - 1;
            const next = document.createElement('button');
            next.className = 'btn btn-primary';
            next.textContent = last ? 'See Results' : 'Next Question';
            next.onclick = function () {
                if (last) {
                    saveResult(score, questions.length, { game: 'multiple-choice' });
                    resultScreen('Multiple Choice', score, questions.length, multipleChoice);
                } else { index += 1; show(); }
            };
            document.getElementById('after').appendChild(next);
        }
        show();
    }

    // ------------------------------------------------ WORD BUILDER
    function wordBuilder() {
        const set = shuffle(cards).slice(0, Math.min(10, cards.length));
        let index = 0, score = 0, attempts = 0;

        function show() {
            const c = set[index];
            root.innerHTML = '<div class="card shadow mx-auto" style="max-width:640px;"><div class="card-body p-4">' +
                '<div class="d-flex justify-content-between"><h5>⌨️ Word Builder</h5><span>' + (index + 1) + ' / ' + set.length + '</span></div>' +
                '<img class="game-image my-3" src="' + esc(c.image_url) + '" alt="Flashcard picture">' +
                '<label class="form-label" for="typed">Type the name of this picture</label>' +
                '<input id="typed" class="form-control mb-3" autocomplete="off">' +
                '<button id="checkBtn" class="btn btn-success">Check</button> ' +
                '<button id="menuBtn" class="btn btn-outline-secondary">Back</button>' +
                '<div id="after" class="mt-3"></div></div></div>';
            document.getElementById('menuBtn').onclick = menu;
            const input = document.getElementById('typed');
            input.focus();
            input.addEventListener('keydown', function (e) { if (e.key === 'Enter') { check(); } });
            document.getElementById('checkBtn').onclick = check;
        }
        function check() {
            const input = document.getElementById('typed');
            if (input.disabled || !input.value.trim()) { return; }
            const c = set[index];
            attempts += 1;
            const ok = input.value.trim().toLowerCase() === c.name.trim().toLowerCase();
            if (ok) { score += 1; }
            input.disabled = true;
            document.getElementById('checkBtn').disabled = true;
            const last = index === set.length - 1;
            document.getElementById('after').innerHTML =
                '<div class="alert alert-' + (ok ? 'success' : 'danger') + '">' + (ok ? 'Correct!' : 'The answer was: <strong>' + esc(c.name) + '</strong>') + '</div>';
            const next = document.createElement('button');
            next.className = 'btn btn-primary';
            next.textContent = last ? 'See Results' : 'Next';
            next.onclick = function () {
                if (last) {
                    saveResult(score, set.length, { attempts: attempts, game: 'word-builder' });
                    resultScreen('Word Builder', score, set.length, wordBuilder);
                } else { index += 1; show(); }
            };
            document.getElementById('after').appendChild(next);
        }
        show();
    }

    // ------------------------------------------------ CATEGORY SORT
    function categorySort() {
        // group by first letter; use two groups that have 2+ cards (original rule)
        const groups = {};
        cards.forEach(function (c) {
            const k = c.name.charAt(0).toUpperCase();
            (groups[k] = groups[k] || []).push(c);
        });
        let names = Object.keys(groups).filter(function (k) { return groups[k].length >= 2; });
        if (names.length < 2) {
            const mixed = shuffle(cards), half = Math.ceil(mixed.length / 2);
            groups['Group A'] = mixed.slice(0, half); groups['Group B'] = mixed.slice(half);
            names = ['Group A', 'Group B'];
        }
        names = names.slice(0, 2);
        const items = [];
        names.forEach(function (n) { groups[n].forEach(function (c) { items.push({ card: c, correct: n, chosen: null }); }); });
        const board = shuffle(items);

        root.innerHTML = '<div class="d-flex justify-content-between mb-2"><h4>🗂️ Category Sort</h4>' +
            '<button id="menuBtn" class="btn btn-sm btn-outline-secondary">Back</button></div>' +
            '<p class="text-muted">Put every card in the correct group: <strong>' + esc(names[0]) + '</strong> or <strong>' + esc(names[1]) + '</strong>' +
            (names[0].indexOf('Group') === 0 ? '' : ' (groups are the first letter of the name).') + '</p>' +
            '<div class="row g-3" id="sortGrid"></div><div class="mt-4"><button id="finishSort" class="btn btn-success" disabled>Check My Sorting</button></div>';
        document.getElementById('menuBtn').onclick = menu;
        const grid = document.getElementById('sortGrid');

        function draw() {
            grid.innerHTML = '';
            board.forEach(function (it, i) {
                const col = document.createElement('div');
                col.className = 'col-6 col-md-3';
                col.innerHTML = '<div class="card sort-card shadow-sm h-100"><img src="' + esc(it.card.image_url) + '" class="card-img-top" alt="' + esc(it.card.name) +
                    '" style="height:110px;object-fit:cover;"><div class="card-body p-2 text-center"><div class="fw-semibold mb-2">' + esc(it.card.name) + '</div></div></div>';
                const body = col.querySelector('.card-body');
                names.forEach(function (n) {
                    const b = document.createElement('button');
                    b.className = 'btn btn-sm me-1 ' + (it.chosen === n ? 'btn-primary' : 'btn-outline-primary');
                    b.textContent = n;
                    b.onclick = function () { it.chosen = n; draw(); };
                    body.appendChild(b);
                });
                grid.appendChild(col);
            });
            document.getElementById('finishSort').disabled = board.some(function (it) { return it.chosen === null; });
        }
        document.getElementById('finishSort').onclick = function () {
            const correct = board.filter(function (it) { return it.chosen === it.correct; }).length;
            saveResult(correct, board.length, { game: 'category-sort' });
            resultScreen('Category Sort', correct, board.length, categorySort);
        };
        draw();
    }

    menu();
})();
