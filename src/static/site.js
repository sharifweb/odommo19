// Odommo '19 website: small, dependency-free behaviour.
(function () {
  // mobile nav
  var tt = document.querySelector('.theme-toggle');
  if (tt) tt.addEventListener('click', function () {
    var d = document.documentElement, t = d.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
    d.setAttribute('data-theme', t); try { localStorage.setItem('od-theme', t); } catch (e) {}
  });
  var burger = document.querySelector('.burger'), nav = document.querySelector('nav.main');
  if (burger) burger.addEventListener('click', function () {
    var open = nav.classList.toggle('open'); burger.setAttribute('aria-expanded', open);
  });

  // hero slideshow
  var slides = document.querySelectorAll('.hero .slides img'), dots = document.querySelectorAll('.hero .dots button'),
      cap = document.querySelector('.hero .caption'), cur = 0, timer;
  function show(n) {
    if (!slides.length) return;
    slides[cur].classList.remove('on'); if (dots[cur]) dots[cur].classList.remove('on');
    cur = (n + slides.length) % slides.length;
    slides[cur].classList.add('on'); if (dots[cur]) dots[cur].classList.add('on');
    if (cap) cap.textContent = slides[cur].dataset.cap || '';
  }
  function play() { clearInterval(timer); timer = setInterval(function () { show(cur + 1); }, 6000); }
  dots.forEach(function (d, i) { d.addEventListener('click', function () { show(i); play(); }); });
  if (slides.length > 1) play();

  // reveal on scroll
  var io = 'IntersectionObserver' in window ? new IntersectionObserver(function (es) {
    es.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); } });
  }, { threshold: .12 }) : null;
  document.querySelectorAll('.reveal').forEach(function (el) { io ? io.observe(el) : el.classList.add('in'); });

  // count-up numbers
  var cio = 'IntersectionObserver' in window ? new IntersectionObserver(function (es) {
    es.forEach(function (e) {
      if (!e.isIntersecting) return; cio.unobserve(e.target);
      var el = e.target, txt = el.dataset.n, m = txt.match(/^([^0-9]*)([0-9][0-9,]*)(.*)$/);
      if (!m) return; var end = parseInt(m[2].replace(/,/g, ''), 10), t0 = null;
      if (end < 10 || /^(19|20)\d\d$/.test(m[2])) return;
      function step(ts) { if (!t0) t0 = ts; var p = Math.min((ts - t0) / 1200, 1), v = Math.round(end * (1 - Math.pow(1 - p, 3)));
        el.textContent = m[1] + v.toLocaleString('en-US') + m[3]; if (p < 1) requestAnimationFrame(step); }
      requestAnimationFrame(step);
    });
  }, { threshold: .5 }) : null;
  if (cio) document.querySelectorAll('[data-n]').forEach(function (el) { cio.observe(el); });

  // event list filters (sector chips, year chips, text search)
  var list = document.querySelector('[data-filter-list]');
  if (list) {
    var items = list.querySelectorAll('[data-item]'), q = document.querySelector('.search'), state = { s: 'all', y: 'all', q: '' },
        counter = document.querySelector('[data-count]');
    function apply() {
      var n = 0;
      items.forEach(function (it) {
        var ok = (state.s === 'all' || it.dataset.s === state.s) && (state.y === 'all' || it.dataset.y === state.y) &&
                 (!state.q || it.dataset.text.indexOf(state.q) > -1);
        it.style.display = ok ? '' : 'none'; if (ok) n++;
      });
      list.querySelectorAll('[data-yearblock]').forEach(function (b) {
        b.style.display = b.querySelector('[data-item]:not([style*="none"])') ? '' : 'none';
      });
      if (counter) counter.textContent = n;
    }
    document.querySelectorAll('[data-chip]').forEach(function (c) {
      c.addEventListener('click', function () {
        var k = c.dataset.chip; state[k] = c.dataset.v;
        document.querySelectorAll('[data-chip="' + k + '"]').forEach(function (o) { o.classList.toggle('on', o === c); });
        apply();
      });
    });
    if (q) q.addEventListener('input', function () { state.q = q.value.trim().toLowerCase(); apply(); });
  }

  // lightbox for any image with data-full
  var imgs = Array.prototype.slice.call(document.querySelectorAll('[data-full]'));
  if (imgs.length) {
    var lb = document.createElement('div'); lb.className = 'lightbox'; lb.setAttribute('role', 'dialog');
    lb.innerHTML = '<button class="x" aria-label="Close">×</button><button class="pv" aria-label="Previous">‹</button>' +
      '<img alt=""><p></p><a target="_blank" rel="noopener"></a><button class="nx" aria-label="Next">›</button>';
    document.body.appendChild(lb);
    var li = 0, limg = lb.querySelector('img'), lp = lb.querySelector('p'), la = lb.querySelector('a');
    function open(i) {
      var visible = imgs.filter(function (x) { return x.offsetParent !== null; });
      li = (i + imgs.length) % imgs.length; var el = imgs[li];
      limg.src = el.dataset.full; limg.alt = el.alt || ''; lp.textContent = el.dataset.cap || el.alt || '';
      if (el.dataset.href) { la.href = el.dataset.href; la.textContent = el.dataset.hreftext || 'Open the event page'; la.style.display = ''; }
      else la.style.display = 'none';
      lb.classList.add('open'); document.body.style.overflow = 'hidden';
    }
    function close() { lb.classList.remove('open'); document.body.style.overflow = ''; }
    imgs.forEach(function (el, i) { el.addEventListener('click', function (ev) { ev.preventDefault(); open(i); }); });
    lb.querySelector('.x').onclick = close; lb.querySelector('.pv').onclick = function () { open(li - 1); };
    lb.querySelector('.nx').onclick = function () { open(li + 1); };
    lb.addEventListener('click', function (e) { if (e.target === lb) close(); });
    document.addEventListener('keydown', function (e) {
      if (!lb.classList.contains('open')) return;
      if (e.key === 'Escape') close(); if (e.key === 'ArrowLeft') open(li - 1); if (e.key === 'ArrowRight') open(li + 1);
    });
  }
})();
