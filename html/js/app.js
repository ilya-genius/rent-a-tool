/* Меню категорий на мобильном и поиск по каталогу. Больше ничего. */
(() => {
  const burger = document.querySelector('[data-menu]');
  const nav = document.getElementById('catnav');
  burger?.addEventListener('click', () => {
    const open = nav.classList.toggle('open');
    burger.setAttribute('aria-expanded', open);
  });

  const grid = document.querySelector('[data-grid]');
  const q = new URLSearchParams(location.search).get('q')?.trim();
  if (!grid || !q) return;

  document.querySelectorAll('.hsearch input').forEach(i => (i.value = q));
  // грубая «основа» слова, чтобы «перфораторы» находило «перфоратор»
  const words = q.toLowerCase().split(/\s+/).map(w => w.replace(/(ами|ями|ов|ев|ей|ы|и|а|я|у|ю|е|ом)$/, '')).filter(Boolean);
  let n = 0;
  grid.querySelectorAll('.card').forEach(c => {
    const ok = words.every(w => c.dataset.search.includes(w));
    c.hidden = !ok;
    if (ok) n++;
  });
  const found = document.querySelector('[data-found]');
  found.textContent = `Поиск «${q}»: найдено ${n}`;
  found.hidden = false;
  document.querySelector('[data-empty]').hidden = n > 0;
})();
