/* Text-to-Speech page + clickable words */
document.addEventListener('DOMContentLoaded', async function () {
    const $ = function (id) { return document.getElementById(id); };
    const text = $('ttsText'), voiceSelect = $('voiceSelect'), rate = $('rateRange');
    const playBtn = $('playBtn'), pauseBtn = $('pauseBtn'), resumeBtn = $('resumeBtn'), stopBtn = $('stopBtn');
    let voices = [];

    // restore text that came from Speech-to-Text
    const shared = DysCo.getSharedText();
    if (shared.text) { text.value = shared.text; }

    voices = await DysCo.loadVoices();
    DysCo.fillVoiceSelect(voiceSelect, voices);
    if (!voices.length) { DysCo.notify('No browser voices found. Try Chrome or Edge.', 'warning'); }

    function currentVoice() { return voices[parseInt(voiceSelect.value, 10)] || null; }
    function setState(speaking, paused) {
        playBtn.disabled = speaking && !paused;
        pauseBtn.disabled = !speaking || paused;
        resumeBtn.disabled = !paused;
        stopBtn.disabled = !speaking && !paused;
    }

    rate.addEventListener('input', function () { $('rateLabel').textContent = Number(rate.value).toFixed(1); });

    playBtn.addEventListener('click', function () {
        const value = text.value.trim();
        if (!value) { DysCo.notify('Please enter some text.', 'warning'); return; }
        DysCo.speak(value, currentVoice(), parseFloat(rate.value), {
            onstart: function () { setState(true, false); },
            onend: function () { setState(false, false); }
        });
    });
    pauseBtn.addEventListener('click', function () { window.speechSynthesis.pause(); setState(true, true); });
    resumeBtn.addEventListener('click', function () { window.speechSynthesis.resume(); setState(true, false); });
    stopBtn.addEventListener('click', function () { window.speechSynthesis.cancel(); setState(false, false); });
    window.addEventListener('beforeunload', function () { window.speechSynthesis.cancel(); });

    function share(url) {
        const value = text.value.trim();
        if (!value) { DysCo.notify('Please enter some text first.', 'warning'); return; }
        const v = currentVoice();
        DysCo.setSharedText(value, v ? v.lang : '');
        window.location.href = url;
    }
    $('shareListening').addEventListener('click', function () { share('/learning/listening-game/'); });
    $('sharePronunciation').addEventListener('click', function () { share('/learning/pronunciation-game/'); });

    // ---------- clickable words ----------
    const wordArea = $('wordArea'), panel = $('wordPanel');
    let currentWord = '', currentImage = '', currentMeaning = '';

    $('wordsBtn').addEventListener('click', function () {
        const value = text.value.trim();
        if (!value) { DysCo.notify('Please enter some text.', 'warning'); return; }
        wordArea.innerHTML = '';
        value.split(/(\s+)/).forEach(function (part) {
            if (/^\s+$/.test(part) || part === '') { wordArea.appendChild(document.createTextNode(part)); return; }
            const span = document.createElement('span');
            span.textContent = part;
            span.className = 'dysco-word';
            span.style.cssText = 'cursor:pointer;padding:2px 3px;border-radius:5px;';
            span.addEventListener('mouseenter', function () { span.style.background = '#e9e2ff'; });
            span.addEventListener('mouseleave', function () { span.style.background = ''; });
            span.addEventListener('click', function () { openWord(part); });
            wordArea.appendChild(span);
        });
        wordArea.classList.remove('d-none');
    });

    async function openWord(raw) {
        const word = raw.replace(/[^\p{L}\p{N}'-]/gu, '').toLowerCase();
        if (!word) { return; }
        currentWord = word; currentImage = ''; currentMeaning = '';
        $('wordTitle').textContent = word;
        $('wordMeaning').textContent = 'Loading meaning...';
        $('wordImage').classList.add('d-none');
        $('wordImageMsg').textContent = 'Looking for a picture...';
        $('wordSave').disabled = true;
        panel.classList.remove('d-none');
        DysCo.speak(word, currentVoice(), parseFloat(rate.value), {});

        // meaning (free public dictionary)
        fetch('https://api.dictionaryapi.dev/api/v2/entries/en/' + encodeURIComponent(word))
            .then(function (r) { return r.ok ? r.json() : Promise.reject(); })
            .then(function (data) {
                const def = data[0].meanings[0].definitions[0].definition;
                const kind = data[0].meanings[0].partOfSpeech;
                currentMeaning = '(' + kind + ') ' + def;
                $('wordMeaning').textContent = currentMeaning;
            })
            .catch(function () { $('wordMeaning').textContent = 'No meaning found for this word.'; });

        // picture (Unsplash, through our Django server so the key stays secret)
        const res = await DysCo.getJSON('/flashcards/image/' + encodeURIComponent(word) + '/');
        if (word !== currentWord) { return; }
        if (res.ok && res.data.url) {
            currentImage = res.data.url;
            $('wordImage').src = currentImage;
            $('wordImage').alt = word;
            $('wordImage').classList.remove('d-none');
            $('wordImageMsg').textContent = '';
            $('wordSave').disabled = false;
        } else {
            $('wordImageMsg').textContent = (res.data && res.data.message) || 'No picture found.';
        }
    }

    $('wordClose').addEventListener('click', function () { panel.classList.add('d-none'); });
    $('wordSpeak').addEventListener('click', function () {
        if (currentWord) { DysCo.speak(currentWord, currentVoice(), parseFloat(rate.value), {}); }
    });
    $('wordSave').addEventListener('click', async function () {
        if (!currentWord || !currentImage) { return; }
        const res = await DysCo.postJSON('/flashcards/api/add/', {
            name: currentWord, description: currentMeaning, image_url: currentImage
        });
        if (res.ok) { DysCo.notify('Flashcard saved!', 'success'); $('wordSave').disabled = true; }
        else { DysCo.notify((res.data && res.data.message) || 'Could not save the flashcard.', 'danger'); }
    });
});
