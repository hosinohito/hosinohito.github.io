(() => {
  const frames = Array.from(document.querySelectorAll('#sky-objects > svg'));
  const caption = document.getElementById('sky-caption');
  const prev = document.getElementById('sky-prev');
  const next = document.getElementById('sky-next');
  if (frames.length < 2 || !caption || !prev || !next) return;
  let current = 0;
  const move = (step) => {
    frames[current].setAttribute('hidden', '');
    current = (current + step + frames.length) % frames.length;
    const frame = frames[current];
    frame.removeAttribute('hidden');
    const name = frame.getAttribute('aria-label').replace(/のイラスト$/, '');
    caption.textContent = `${name} · ${current + 1} / ${frames.length}`;
  };
  prev.addEventListener('click', () => move(-1));
  next.addEventListener('click', () => move(1));
  prev.hidden = next.hidden = false;
  move(0);
})();
