/* Listening & Spelling game (same rules as the original DysCo game) */
document.addEventListener('DOMContentLoaded', async function () {
    const $ = function (id) { return document.getElementById(id); };
    const MAX_ATTEMPTS = 3;
    let voices = [], text = '', attempts = 0, wins = 0;

    voices = await DysCo.loadVoices();
    DysCo.fillVoiceSelect($('voiceSelect'), voices);

    // text that arrived from Text-to-Speech / Speech-to-Text
    const shared = DysCo.getSharedText();
    if (shared.text) {
        $('gameText').value = shared.text.slice(0, 100);
        const idx = voices.findIndex(function (v) { return shared.lang && v.lang.toLowerCase().indexOf(shared.lang.toLowerCase().slice(0, 2)) === 0; });
        if (idx >= 0) { $('voiceSelect').value = String(idx); }
        DysCo.notify('Text loaded. Press Start Game.', 'info');
    }

    function voice() { return voices[parseInt($('voiceSelect').value, 10)] || null; }
    function showResult(message, type) {
        const box = $('resultBox');
        box.className = 'alert mt-3 alert-' + type;
        box.textContent = message;
    }
    function setAudio(speaking, paused) {
        $('playBtn').disabled = speaking && !paused;
        $('pauseBtn').disabled = !speaking || paused;
        $('resumeBtn').disabled = !paused;
        $('stopBtn').disabled = !speaking && !paused;
    }
    function play() {
        DysCo.speak(text, voice(), 1, {
            onstart: function () { setAudio(true, false); },
            onend: function () { setAudio(false, false); }
        });
    }
    function backToSetup() {
        window.speechSynthesis.cancel();
        $('playBox').classList.add('d-none');
        $('setupBox').classList.remove('d-none');
        $('answerInput').value = '';
        setAudio(false, false);
    }

    $('startBtn').addEventListener('click', function () {
        text = $('gameText').value.trim();
        if (!text) { DysCo.notify('Please enter text to practice.', 'warning'); return; }
        attempts = 0;
        $('attemptsLabel').textContent = '0/' + MAX_ATTEMPTS;
        $('resultBox').className = 'd-none';
        $('setupBox').classList.add('d-none');
        $('playBox').classList.remove('d-none');
        $('answerInput').value = '';
        $('answerInput').focus();
        play();
    });

    $('playBtn').addEventListener('click', play);
    $('pauseBtn').addEventListener('click', function () { window.speechSynthesis.pause(); setAudio(true, true); });
    $('resumeBtn').addEventListener('click', function () { window.speechSynthesis.resume(); setAudio(true, false); });
    $('stopBtn').addEventListener('click', function () { window.speechSynthesis.cancel(); setAudio(false, false); });

    async function check() {
        const answer = $('answerInput').value.trim().toLowerCase();
        if (!answer) { return; }
        if (answer === text.toLowerCase()) {
            wins += 1;
            $('scoreLabel').textContent = wins;
            showResult('Correct! Perfect spelling!', 'success');
            await DysCo.recordProgress('listening', 1, 1, true, { attempts: attempts + 1, text: text });
            backToSetup();
            $('gameText').value = '';
            return;
        }
        attempts += 1;
        $('attemptsLabel').textContent = attempts + '/' + MAX_ATTEMPTS;
        if (attempts >= MAX_ATTEMPTS) {
            showResult('Game over! The correct answer was: "' + text + '"', 'danger');
            await DysCo.recordProgress('listening', 0, 1, false, { attempts: attempts, text: text });
            backToSetup();
        } else {
            showResult('Not quite. ' + (MAX_ATTEMPTS - attempts) + ' tries left. Listen again!', 'warning');
        }
    }
    $('checkBtn').addEventListener('click', check);
    $('answerInput').addEventListener('keydown', function (e) { if (e.key === 'Enter') { check(); } });
    $('quitBtn').addEventListener('click', function () { backToSetup(); showResult('Game stopped.', 'secondary'); });
    window.addEventListener('beforeunload', function () { window.speechSynthesis.cancel(); });
});
