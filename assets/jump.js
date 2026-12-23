(() => {
  const form = document.getElementById('articlejump');
  if (!form) return;

  form.addEventListener('submit', e => {
    e.preventDefault();

    const n = document
      .getElementById('article-number')
      .value.trim()
      .toLowerCase()
      .replace(/^чл\.\s*/, '')
      .replace(/\.$/, '');

    const target = document.getElementById('чл-' + n);
    const msg = document.getElementById('jump-msg');

    if (target) {
      location.hash = target.id;
      target.scrollIntoView();
      msg.textContent = '';
    } else {
      msg.textContent = 'Няма такъв член.';
    }
  });
})();
