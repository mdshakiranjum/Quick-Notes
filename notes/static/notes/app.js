function fallbackCopy(text) {
    const textarea = document.createElement('textarea');
    textarea.value = text;
    textarea.setAttribute('readonly', '');
    textarea.style.position = 'fixed';
    textarea.style.opacity = '0';
    document.body.appendChild(textarea);
    textarea.select();
    try {
        return document.execCommand('copy');
    } finally {
        textarea.remove();
    }
}

async function copyText(text) {
    if (navigator.clipboard && window.isSecureContext) {
        try {
            await navigator.clipboard.writeText(text);
            return true;
        } catch (_error) {
            return fallbackCopy(text);
        }
    }

    return fallbackCopy(text);
}

document.addEventListener('click', async (event) => {
    const button = event.target.closest('[data-copy-target]');
    if (!button) {
        return;
    }

    const source = document.getElementById(button.dataset.copyTarget);
    if (!source) {
        button.textContent = 'Copy failed';
        return;
    }

    try {
        const copied = await copyText(source.textContent);
        button.textContent = copied ? 'Copied!' : 'Copy failed';
        button.classList.toggle('is-copied', copied);
    } catch (_error) {
        button.textContent = 'Copy failed';
    }

    window.setTimeout(() => {
        button.textContent = button.dataset.copyLabel || 'Copy';
        button.classList.remove('is-copied');
    }, 1600);
});

document.addEventListener('submit', (event) => {
    const form = event.target.closest('form[data-confirm]');
    if (form && !window.confirm(form.dataset.confirm)) {
        event.preventDefault();
    }
});
