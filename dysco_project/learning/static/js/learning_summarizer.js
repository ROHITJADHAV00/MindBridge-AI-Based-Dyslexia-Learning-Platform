/* Summarizer page */
document.addEventListener('DOMContentLoaded', function () {
    const source = document.getElementById('sourceText');
    const count = document.getElementById('charCount');
    const btn = document.getElementById('summarizeBtn');
    const spinner = document.getElementById('sumSpinner');
    const label = document.getElementById('sumLabel');
    const area = document.getElementById('resultArea');
    const out = document.getElementById('summaryText');
    const badge = document.getElementById('sourceBadge');
    const warning = document.getElementById('summaryWarning');

    source.addEventListener('input', function () { count.textContent = source.value.length; });

    function setBusy(busy) {
        btn.disabled = busy;
        spinner.classList.toggle('d-none', !busy);
        label.textContent = busy ? 'Summarizing...' : 'Summarize';
    }

    btn.addEventListener('click', async function () {
        const text = source.value.trim();
        if (!text) { DysCo.notify('Please enter text to summarize.', 'warning'); return; }

        setBusy(true);
        const res = await DysCo.postJSON('/learning/api/summarize/', { text: text });
        setBusy(false);

        if (!res.ok) {
            DysCo.notify((res.data && res.data.message) || 'Summarization failed.', 'danger');
            return;
        }
        out.textContent = res.data.summary;
        badge.textContent = res.data.source === 'cohere' ? 'AI (Cohere)' : 'Built-in summarizer';
        warning.textContent = res.data.warning || '';
        area.classList.remove('d-none');
        DysCo.notify('Summary generated (' + res.data.compression_ratio + ' of the original).', 'success');
    });

    document.getElementById('copyBtn').addEventListener('click', async function () {
        try {
            await navigator.clipboard.writeText(out.textContent);
            DysCo.notify('Copied to clipboard.', 'success');
        } catch (e) {
            DysCo.notify('Could not copy. Please select the text and copy manually.', 'warning');
        }
    });

    document.getElementById('speakBtn').addEventListener('click', function () {
        DysCo.speak(out.textContent, null, 1, {});
    });

    document.getElementById('saveNoteBtn').addEventListener('click', async function () {
        const summary = out.textContent.trim();
        if (!summary) { DysCo.notify('No summary to save.', 'warning'); return; }
        const title = 'Summary: ' + summary.split(/\s+/).slice(0, 6).join(' ');
        const res = await DysCo.postJSON('/notes/api/add/', { title: title.slice(0, 250), content: summary });
        if (res.ok) {
            DysCo.notify('Saved to your notes.', 'success');
        } else {
            DysCo.notify((res.data && res.data.message) || 'Could not save the note.', 'danger');
        }
    });
});
