'use strict';
document.querySelectorAll('[data-filter]').forEach(container => {
  const form = container.querySelector('form');
  const rows = [...container.querySelectorAll('[data-row]')];
  const empty = container.querySelector('.zero');
  const count = form.querySelector('output');
  const normalize = s => s.normalize('NFC').toLocaleLowerCase('bg').trim();
  const text = rows.map(row => normalize(row.dataset.words));
  function apply() {
    const data = new FormData(form);
    const words = normalize(data.get('q')).split(/\s+/);
    data.delete('q');
    const exact = [...data].filter(([, value]) => value);
    let shown = 0;
    rows.forEach((row, i) => {
      row.hidden = !words.every(word => text[i].includes(word)) ||
        !exact.every(([key, value]) => row.dataset[key] === value);
      if (!row.hidden) shown++;
    });
    empty.hidden = shown !== 0;
    count.textContent = shown + ' / ' + rows.length;
  }
  form.hidden = false;
  form.addEventListener('input', apply);
  form.addEventListener('change', apply);
  form.addEventListener('submit', event => { event.preventDefault(); apply(); });
  form.addEventListener('reset', () => requestAnimationFrame(apply));
  window.addEventListener('pageshow', apply);
  apply();
});
