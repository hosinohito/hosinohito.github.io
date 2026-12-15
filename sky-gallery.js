(() => {
  const frames = Array.from(document.querySelectorAll('#sky-objects > svg'));
  const caption = document.getElementById('sky-caption');
  if (frames.length < 2 || !caption) return;
  const motion = window.matchMedia?.('(prefers-reduced-motion: reduce)');
  let current = -1;
  let timer = null;
  function showRandom(){
    let next = Math.floor(Math.random() * (frames.length - (current >= 0 ? 1 : 0)));
    if (current >= 0 && next >= current) next++;
    if (current >= 0) frames[current].setAttribute('hidden', '');
    else for (const frame of frames) frame.setAttribute('hidden', '');
    current = next;
    frames[current].removeAttribute('hidden');
    caption.textContent = frames[current].getAttribute('aria-label').replace(/のイラスト$/, '');
  }
  function schedule(){
    if (timer !== null) clearTimeout(timer);
    timer = null;
    if (document.hidden || motion?.matches) return;
    timer = setTimeout(() => {
      if (!document.hidden && !motion?.matches) showRandom();
      schedule();
    }, 10000 + Math.floor(Math.random() * 8001));
  }
  showRandom();
  schedule();
  document.addEventListener('visibilitychange', schedule);
  motion?.addEventListener?.('change', schedule);
})();
