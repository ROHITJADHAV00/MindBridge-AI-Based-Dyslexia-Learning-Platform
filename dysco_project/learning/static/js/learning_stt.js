/* Speech-to-Text page: record in the browser, send to Django, show the text */
document.addEventListener('DOMContentLoaded', function () {
    const $ = function (id) { return document.getElementById(id); };
    const MAX_SECONDS = 120;
    let recorder = null, stream = null, chunks = [], blob = null, timer = null;

    function reset() {
        if (recorder && recorder.state === 'recording') { recorder.stop(); }
        stopStream();
        blob = null; chunks = [];
        $('uploadBtn').disabled = true;
        $('preview').classList.add('d-none');
        $('preview').removeAttribute('src');
        $('sttResult').classList.add('d-none');
        $('recBtn').textContent = 'Start Recording';
        $('recStatus').textContent = 'Press "Start Recording" and speak (up to 2 minutes).';
    }
    function stopStream() {
        if (timer) { clearTimeout(timer); timer = null; }
        if (stream) { stream.getTracks().forEach(function (t) { t.stop(); }); stream = null; }
    }

    $('recBtn').addEventListener('click', async function () {
        if (recorder && recorder.state === 'recording') { recorder.stop(); return; }
        if (!navigator.mediaDevices || !window.MediaRecorder) {
            DysCo.notify('Recording is not supported in this browser.', 'danger'); return;
        }
        try {
            stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        } catch (e) {
            DysCo.notify('Microphone access was denied.', 'danger'); return;
        }
        chunks = []; blob = null;
        recorder = new MediaRecorder(stream);
        recorder.ondataavailable = function (e) { if (e.data.size) { chunks.push(e.data); } };
        recorder.onstop = function () {
            blob = new Blob(chunks, { type: recorder.mimeType || 'audio/webm' });
            stopStream();
            $('preview').src = URL.createObjectURL(blob);
            $('preview').classList.remove('d-none');
            $('uploadBtn').disabled = blob.size === 0;
            $('recBtn').textContent = 'Record Again';
            $('recStatus').textContent = 'Recording finished. Press "Convert to Text".';
        };
        recorder.start();
        $('recBtn').textContent = 'Stop Recording';
        $('recStatus').textContent = 'Recording... speak now.';
        timer = setTimeout(function () { if (recorder.state === 'recording') { recorder.stop(); } }, MAX_SECONDS * 1000);
    });

    $('uploadBtn').addEventListener('click', async function () {
        if (!blob) { DysCo.notify('Please record audio first.', 'warning'); return; }
        const lang = $('sttLanguage').value;
        const ext = (blob.type.indexOf('ogg') > -1) ? 'ogg' : (blob.type.indexOf('mp4') > -1 ? 'm4a' : 'webm');
        const form = new FormData();
        form.append('file', new File([blob], 'audio.' + ext, { type: blob.type }));
        form.append('language', lang === 'auto' ? '' : lang);

        $('uploadBtn').disabled = true;
        $('sttSpinner').classList.remove('d-none');
        $('uploadLabel').textContent = 'Converting...';
        const res = await DysCo.postForm('/learning/api/transcribe/', form);
        $('sttSpinner').classList.add('d-none');
        $('uploadLabel').textContent = 'Convert to Text';
        $('uploadBtn').disabled = false;

        if (res.ok && res.data.transcript) {
            $('sttText').value = res.data.transcript;
            $('sttResult').classList.remove('d-none');
            DysCo.notify('Audio transcribed successfully!', 'success');
        } else {
            DysCo.notify((res.data && res.data.message) || 'Could not transcribe the audio.', 'danger');
        }
    });

    $('resetBtn').addEventListener('click', function () { reset(); DysCo.notify('Ready for a new recording.', 'info'); });

    $('sttCopy').addEventListener('click', async function () {
        try { await navigator.clipboard.writeText($('sttText').value); DysCo.notify('Copied.', 'success'); }
        catch (e) { DysCo.notify('Could not copy.', 'warning'); }
    });

    function go(url) {
        const value = $('sttText').value.trim();
        if (!value) { DysCo.notify('There is no text yet.', 'warning'); return; }
        const lang = $('sttLanguage').value;
        DysCo.setSharedText(value, lang === 'auto' ? '' : lang);
        window.location.href = url;
    }
    $('sttToTts').addEventListener('click', function () { go('/learning/text-to-speech/'); });
    $('sttListening').addEventListener('click', function () { go('/learning/listening-game/'); });
    $('sttPronunciation').addEventListener('click', function () { go('/learning/pronunciation-game/'); });

    window.addEventListener('beforeunload', stopStream);
});
