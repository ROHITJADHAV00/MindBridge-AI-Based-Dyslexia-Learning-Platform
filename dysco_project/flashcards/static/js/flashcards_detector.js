/* Object detector: coco-ssd runs in the browser (nothing is uploaded) */
document.addEventListener('DOMContentLoaded', function () {
    const $ = function (id) { return document.getElementById(id); };
    const MIN_SCORE = 0.6, WINDOW = 5, THRESHOLD = 3;
    const video = $('cam'), canvas = $('overlay');
    let model = null, stream = null, loop = null, history = [], best = '', image = '', info = '';

    function status(text) { $('detStatus').textContent = text; }

    function stop() {
        if (loop) { clearInterval(loop); loop = null; }
        if (stream) { stream.getTracks().forEach(function (t) { t.stop(); }); stream = null; }
        video.srcObject = null;
        canvas.getContext('2d').clearRect(0, 0, canvas.width, canvas.height);
        $('startCam').disabled = false; $('stopCam').disabled = true;
        status('Camera is off.');
    }

    $('startCam').addEventListener('click', async function () {
        if (typeof cocoSsd === 'undefined') { DysCo.notify('The detection library could not load. Check your internet.', 'danger'); return; }
        $('startCam').disabled = true;
        try {
            status('Starting camera...');
            stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'environment' }, audio: false });
            video.srcObject = stream;
            await video.play();
        } catch (e) {
            DysCo.notify('Camera access was denied or no camera was found.', 'danger');
            $('startCam').disabled = false; status('Camera is off.'); return;
        }
        if (!model) { status('Loading the detection model (first time only)...'); model = await cocoSsd.load(); }
        canvas.width = video.videoWidth; canvas.height = video.videoHeight;
        $('stopCam').disabled = false;
        status('Looking for objects...');
        history = [];
        loop = setInterval(detect, 700);
    });
    $('stopCam').addEventListener('click', stop);
    window.addEventListener('beforeunload', function () { stop(); window.speechSynthesis.cancel(); });

    async function detect() {
        if (!model || video.readyState < 2) { return; }
        const preds = (await model.detect(video)).filter(function (p) { return p.score >= MIN_SCORE; });
        const ctx = canvas.getContext('2d');
        ctx.clearRect(0, 0, canvas.width, canvas.height);
        ctx.lineWidth = 3; ctx.strokeStyle = '#6546c7'; ctx.font = '18px sans-serif'; ctx.fillStyle = '#6546c7';
        preds.forEach(function (p) {
            ctx.strokeRect(p.bbox[0], p.bbox[1], p.bbox[2], p.bbox[3]);
            ctx.fillText(p.class + ' ' + Math.round(p.score * 100) + '%', p.bbox[0] + 4, Math.max(18, p.bbox[1] - 6));
        });
        const top = preds.sort(function (a, b) { return b.score - a.score; })[0];
        history.push(top ? top.class : null);
        if (history.length > WINDOW) { history.shift(); }

        // only accept an object that stays the same for a few frames (stable)
        const counts = {};
        history.forEach(function (c) { if (c) { counts[c] = (counts[c] || 0) + 1; } });
        const winner = Object.keys(counts).find(function (c) { return counts[c] >= THRESHOLD; });
        if (winner && winner !== best) { onDetected(winner); }
    }

    async function onDetected(name) {
        best = name; image = ''; info = '';
        $('detName').textContent = name;
        $('detInfo').textContent = 'Loading information...';
        $('detImage').classList.add('d-none');
        $('detImgMsg').textContent = 'Looking for a picture...';
        $('detSave').disabled = true;
        $('detResult').classList.remove('d-none');
        status('Detected: ' + name);
        DysCo.speak(name, null, 1, {});

        fetch('https://en.wikipedia.org/api/rest_v1/page/summary/' + encodeURIComponent(name.replace(/\s+/g, '_')))
            .then(function (r) { return r.ok ? r.json() : Promise.reject(); })
            .then(function (d) { info = d.extract || ''; $('detInfo').textContent = info || 'No detailed information found.'; })
            .catch(function () { $('detInfo').textContent = 'No detailed information found.'; });

        const res = await DysCo.getJSON('/flashcards/image/' + encodeURIComponent(name) + '/');
        if (name !== best) { return; }
        if (res.ok && res.data.url) {
            image = res.data.url;
            $('detImage').src = image; $('detImage').alt = name;
            $('detImage').classList.remove('d-none');
            $('detImgMsg').textContent = '';
            $('detSave').disabled = false;
        } else {
            $('detImgMsg').textContent = (res.data && res.data.message) || 'No picture found.';
        }
    }

    $('detSpeak').addEventListener('click', function () { if (best) { DysCo.speak(best, null, 1, {}); } });
    $('detSave').addEventListener('click', async function () {
        if (!best || !image) { return; }
        const res = await DysCo.postJSON('/flashcards/api/add/', {
            name: best, description: info.slice(0, 500), image_url: image
        });
        if (res.ok) { DysCo.notify('Flashcard saved!', 'success'); $('detSave').disabled = true; }
        else { DysCo.notify((res.data && res.data.message) || 'Could not save.', 'danger'); }
    });
});
