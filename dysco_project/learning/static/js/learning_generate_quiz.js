/* AI Quiz Generator page */
document.addEventListener('DOMContentLoaded', function () {
    const form = document.getElementById('quizForm');
    if (!form) { return; }

    const btn = document.getElementById('generateBtn');
    const spinner = document.getElementById('genSpinner');
    const label = document.getElementById('genLabel');
    const hint = document.getElementById('genHint');

    function setBusy(busy) {
        btn.disabled = busy;
        spinner.classList.toggle('d-none', !busy);
        hint.classList.toggle('d-none', !busy);
        label.textContent = busy ? 'Generating...' : 'Generate Quiz';
    }

    form.addEventListener('submit', async function (e) {
        e.preventDefault();

        const noteId = document.getElementById('noteSelect').value;
        const quizType = document.getElementById('quizType').value;
        const count = parseInt(document.getElementById('questionCount').value, 10);

        if (!noteId) { DysCo.notify('Please select a note.', 'warning'); return; }
        if (!(count >= 1 && count <= 20)) { DysCo.notify('Choose 1 to 20 questions.', 'warning'); return; }

        setBusy(true);
        const res = await DysCo.postJSON('/learning/api/generate-quiz/', {
            note_id: noteId, quiz_type: quizType, question_count: count
        });

        if (res.ok && res.data.redirect_url) {
            DysCo.notify('Quiz generated successfully!', 'success');
            window.location.href = res.data.redirect_url;
            return;
        }
        setBusy(false);
        DysCo.notify((res.data && res.data.message) || 'Could not generate the quiz.', 'danger');
    });
});
