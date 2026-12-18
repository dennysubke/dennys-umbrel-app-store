// Adapted from the RadioPlayer index.html by Jailson Bezerra, 2026-12-18.
// Modal de letra (o script sinaliza que há letra disponível
// colocando data-toggle no botão .lyrics)
(function () {
    var modal = document.getElementById('modalLyrics');
    var openButton = document.querySelector('.lyrics');

    function closeModal() {
        if (modal.getAttribute('aria-hidden') === 'true') return;
        modal.style.display = 'none';
        modal.setAttribute('aria-hidden', 'true');
        document.body.classList.remove('modal-open');
        openButton.focus();
    }

    openButton.addEventListener('click', function (event) {
        event.preventDefault();
        if (!openButton.hasAttribute('data-toggle')) return; // sem letra disponível
        modal.style.display = 'flex';
        modal.setAttribute('aria-hidden', 'false');
        document.body.classList.add('modal-open');
        modal.querySelector('.modal-close').focus();
    });

    modal.addEventListener('click', function (event) {
        if (event.target === modal) closeModal();
    });
    modal.querySelector('.modal-close').addEventListener('click', closeModal);
    document.addEventListener('keydown', function (event) {
        if (event.key === 'Escape') closeModal();
    });
})();

// Popover de volume (abre no clique do botão circular, fecha ao clicar fora)
(function () {
    var wrap = document.querySelector('.volume-wrap');
    var toggle = document.querySelector('.volume-toggle');
    var popover = document.querySelector('.volume-popover');
    if (!wrap || !toggle || !popover) return;

    toggle.addEventListener('click', function () {
        popover.hidden = !popover.hidden;
    });
    document.addEventListener('click', function (event) {
        if (!wrap.contains(event.target)) popover.hidden = true;
    });
})();


document.querySelector('.play-btn').addEventListener('click', togglePlay);
audio.addEventListener('error', () => { errorLine.textContent = failed; });
audio.addEventListener('playing', () => { errorLine.textContent = ''; });
