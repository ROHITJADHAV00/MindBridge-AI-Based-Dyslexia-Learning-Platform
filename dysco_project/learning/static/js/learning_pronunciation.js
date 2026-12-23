/* Pronunciation game: listen -> record -> Django/Deepgram transcribes -> compare */
document.addEventListener('DOMContentLoaded', async function () {
    const $ = function (id) { return document.getElementById(id); };
    const MAX_RECORD_MS = 15000;      // same 15 second limit as the original
    let voices = [], text = '', score = 0, tries = 0;
    let recorder = null, stream = null, timer = null;

    voices = await DysCo.loadVoices();
    DysCo.fillVoiceSelect($('voiceSelect'), voices);

    const shared = DysCo.getSharedText();
    if (shared.text) {
        $('gameText').value = shared.text.slice(0, 150);
        const idx = voices.findIndex(function (v) { return shared.lang && v.lang.toLowerCase().indexOf(shared.lang.toLowerCase().slice(0, 2)) === 0; });
        if (idx >= 0) { $('voiceSelect').value = String(idx); }
        DysCo.notify('Text loaded. Press Start Game.', 'info');
    }

    function voice() { return voices[parseInt($('voiceSelect').value, 10)] || null; }
    function langCode() { const v = voice(); return v && v.lang ? v.lang.split('-')[0] : 'en'; }
    function listen() { DysCo.speak(text, voice(), 1, {}); }
    function stopStream() {
        if (timer) { clearTimeout(timer); timer = null; }
        if (stream) { stream.getTracks().forEach(function (t) { t.stop(); }); stream = null; }
    }

    function feedback(similarity) {
        if (similarity >= 0.8) { return ['Excellent pronunciation!', 'success']; }
        if (similarity >= 0.6) { return ['Good! Could be better.', 'info']; }
        if (similarity >= 0.4) { return ['Close, but try again.', 'warning']; }
        return ['Not quite right. Listen and try again.', 'danger'];
    }

    $('startBtn').addEventListener('click', function () {
        text = $('gameText').value.trim();
        if (!text) { DysCo.notify('Please enter text to practice.', 'warning'); return; }
        score = 0; tries = 0;
        $('scoreLabel').textContent = '0'; $('triesLabel').textContent = '0';
        $('targetText').textContent = text;
        $('heardBox').classList.add('d-none');
        $('feedbackBox').classList.add('d-none');
        $('setupBox').classList.add('d-none');
        $('playBox').classList.remove('d-none');
        listen();
    });

    $('listenBtn').addEventListener('click', listen);

    $('recBtn').addEventListener('click', async function () {
        if (recorder && recorder.state === 'recording') { recorder.stop(); return; }
        if (!navigator.mediaDevices || !window.MediaRecorder) {
            DysCo.notify('Recording is not supported in this browser.', 'danger'); return;
        }
        try { stream = await navigator.mediaDevices.getUserMedia({ audio: true }); }
        catch (e) { DysCo.notify('Microphone access was denied.', 'danger'); return; }

        window.speechSynthesis.cancel();
        const chunks = [];
        recorder = new MediaRecorder(stream);
        recorder.ondataavailable = function (e) { if (e.data.size) { chunks.push(e.data); } };
        recorder.onstop = async function () {
            stopStream();
            $('recBtn').textContent = 'Start Recording';
            const blob = new Blob(chunks, { type: recorder.mimeType || 'audio/webm' });
            if (!blob.size) { $('statusLine').textContent = 'Nothing was recorded.'; return; }

            const form = new FormData();
            form.append('file', new File([blob], 'audio.webm', { type: blob.type }));
            form.append('language', langCode());
            $('statusLine').textContent = 'Processing your voice...';
            $('recBtn').disabled = true;
            const res = await DysCo.postForm('/learning/api/transcribe/', form);
            $('recBtn').disabled = false;
            $('statusLine').textContent = '';

            if (!(res.ok && res.data.transcript)) {
                DysCo.notify((res.data && res.data.message) || 'Could not recognise speech.', 'danger');
                return;
            }
            const heard = res.data.transcript;
            const sim = DysCo.similarity(text, heard);
            tries += 1;
            const fb = feedback(sim);
            if (sim >= 0.8) { score += 1; }
            $('heardText').textContent = heard;
            $('matchPercent').textContent = Math.round(sim * 100) + '%';
            $('heardBox').classList.remove('d-none');
            $('feedbackBox').className = 'alert mt-3 alert-' + fb[1];
            $('feedbackBox').textContent = fb[0];
            $('scoreLabel').textContent = score;
            $('triesLabel').textContent = tries;
        };
        recorder.start();
        $('recBtn').textContent = 'Stop Recording';
        $('statusLine').textContent = 'Recording... say the text now (max 15 seconds).';
        timer = setTimeout(function () { if (recorder.state === 'recording') { recorder.stop(); } }, MAX_RECORD_MS);
    });

    $('finishBtn').addEventListener('click', async function () {
        if (recorder && recorder.state === 'recording') { recorder.stop(); }
        window.speechSynthesis.cancel();
        if (tries > 0) {
            // original rule: the game is "passed" if at least one attempt was excellent
            await DysCo.recordProgress('pronunciation', score > 0 ? 1 : 0, 1, score > 0, { text: text, attempts: tries });
            DysCo.notify('Game saved to your progress.', 'success');
        }
        $('playBox').classList.add('d-none');
        $('setupBox').classList.remove('d-none');
    });

    window.addEventListener('beforeunload', function () { stopStream(); window.speechSynthesis.cancel(); });
});
