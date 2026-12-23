/* "Find image" button on the add / edit flashcard forms */
document.addEventListener('DOMContentLoaded', function () {
    const btn = document.getElementById('findImageBtn');
    if (!btn) { return; }
    const nameInput = document.querySelector('input[name="name"]');
    const urlInput = document.querySelector('input[name="image_url"]');
    const preview = document.getElementById('imagePreview');
    const msg = document.getElementById('imageMsg');

    function showPreview() {
        if (urlInput.value) { preview.src = urlInput.value; preview.classList.remove('d-none'); }
    }
    urlInput.addEventListener('change', showPreview);
    showPreview();

    btn.addEventListener('click', async function () {
        const word = nameInput.value.trim();
        if (!word) { msg.textContent = 'Type the flashcard name first.'; return; }
        btn.disabled = true; msg.textContent = 'Searching...';
        const res = await DysCo.getJSON('/flashcards/image/' + encodeURIComponent(word) + '/');
        btn.disabled = false;
        if (res.ok && res.data.url) {
            urlInput.value = res.data.url; msg.textContent = 'Picture found.'; showPreview();
        } else {
            msg.textContent = (res.data && res.data.message) || 'No picture found.';
        }
    });
});
