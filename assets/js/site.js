// Odommo '19 website: dependency-free behaviour and effects.
(function () {
  var d = document, de = d.documentElement, $ = function (s, r) { return (r || d).querySelector(s); }, $$ = function (s, r) { return [].slice.call((r || d).querySelectorAll(s)); };
  var still = matchMedia('(prefers-reduced-motion: reduce)').matches, hover = matchMedia('(hover: hover) and (pointer: fine)').matches;

  // theme + mobile menu
  var tt = $('.theme-toggle');
  if (tt) tt.addEventListener('click', function () {
    var t = de.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
    de.setAttribute('data-theme', t); try { localStorage.setItem('od-theme', t); } catch (e) {}
  });
  var burger = $('.burger'), nav = $('nav.main');
  if (burger) burger.addEventListener('click', function () { var o = nav.classList.toggle('open'); burger.setAttribute('aria-expanded', o); burger.classList.toggle('x', o); });

  // scroll progress, header shadow, back to top
  var bar = $('.scroll-prog'), hdr = $('header.site'), top = $('.totop');
  function onScroll() {
    var h = de.scrollHeight - de.clientHeight, p = h > 0 ? de.scrollTop / h : 0;
    if (bar) bar.style.transform = 'scaleX(' + p + ')';
    if (hdr) hdr.classList.toggle('stuck', de.scrollTop > 12);
    if (top) { top.classList.toggle('on', de.scrollTop > 700); top.style.setProperty('--p', (p * 100).toFixed(1) + '%'); }
  }
  addEventListener('scroll', onScroll, { passive: true }); onScroll();
  if (top) top.addEventListener('click', function () { scrollTo({ top: 0, behavior: still ? 'auto' : 'smooth' }); });

  // reveal on scroll
  var io = 'IntersectionObserver' in window ? new IntersectionObserver(function (es) {
    es.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); } });
  }, { threshold: .1, rootMargin: '0px 0px -4% 0px' }) : null;
  $$('.reveal').forEach(function (el, i) { if (io) { el.style.transitionDelay = (i % 3) * 70 + 'ms'; io.observe(el); } else el.classList.add('in'); });

  // count-up numbers
  var cio = 'IntersectionObserver' in window && !still ? new IntersectionObserver(function (es) {
    es.forEach(function (e) {
      if (!e.isIntersecting) return; cio.unobserve(e.target);
      var el = e.target, m = el.dataset.n.match(/^([^0-9]*)([0-9][0-9,]*)(.*)$/);
      if (!m) return; var end = parseInt(m[2].replace(/,/g, ''), 10), t0 = null;
      if (end < 10 || /^(19|20)\d\d$/.test(m[2])) return;
      (function step(ts) { if (!t0) t0 = ts; var p = Math.min((ts - t0) / 1300, 1), v = Math.round(end * (1 - Math.pow(1 - p, 3)));
        el.textContent = m[1] + v.toLocaleString('en-US') + m[3]; if (p < 1) requestAnimationFrame(step); })(performance.now());
    });
  }, { threshold: .6 }) : null;
  if (cio) $$('[data-n]').forEach(function (el) { cio.observe(el); });

  // constellation canvas: drifting dots that link up and reach for the pointer
  function constellation(host, canvas, density) {
    if (!host || !canvas || still) return;
    var ctx = canvas.getContext('2d'), W, H, pts = [], mouse = { x: -999, y: -999 }, on = false;
    function size() {
      var dpr = Math.min(devicePixelRatio || 1, 2); W = host.clientWidth; H = host.clientHeight; canvas.width = W * dpr; canvas.height = H * dpr; ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      var n = Math.min(110, Math.round(W * H / density)); pts = [];
      for (var i = 0; i < n; i++) pts.push({ x: Math.random() * W, y: Math.random() * H, vx: (Math.random() - .5) * .28, vy: (Math.random() - .5) * .28, r: Math.random() * 1.5 + .5 });
    }
    size(); addEventListener('resize', size);
    host.addEventListener('pointermove', function (e) { var r = host.getBoundingClientRect(); mouse = { x: e.clientX - r.left, y: e.clientY - r.top }; });
    host.addEventListener('pointerleave', function () { mouse = { x: -999, y: -999 }; });
    new IntersectionObserver(function (en) { var was = on; on = en[0].isIntersecting; if (on && !was) requestAnimationFrame(draw); }).observe(host);
    function draw() {
      if (!on) return; ctx.clearRect(0, 0, W, H);
      for (var i = 0; i < pts.length; i++) {
        var p = pts[i]; p.x += p.vx; p.y += p.vy; if (p.x < 0 || p.x > W) p.vx *= -1; if (p.y < 0 || p.y > H) p.vy *= -1;
        var dm = Math.hypot(p.x - mouse.x, p.y - mouse.y); if (dm < 130 && dm > 0) { p.x += (p.x - mouse.x) / dm * .7; p.y += (p.y - mouse.y) / dm * .7; }
        ctx.beginPath(); ctx.arc(p.x, p.y, p.r, 0, 7); ctx.fillStyle = 'rgba(190,225,255,.75)'; ctx.fill();
        for (var j = i + 1; j < pts.length; j++) {
          var q = pts[j], dd = Math.hypot(p.x - q.x, p.y - q.y);
          if (dd < 115) { ctx.strokeStyle = 'rgba(120,180,255,' + ((1 - dd / 115) * .3) + ')'; ctx.lineWidth = .7; ctx.beginPath(); ctx.moveTo(p.x, p.y); ctx.lineTo(q.x, q.y); ctx.stroke(); }
        }
        var dg = Math.hypot(p.x - mouse.x, p.y - mouse.y);
        if (dg < 170) { ctx.strokeStyle = 'rgba(255,200,87,' + ((1 - dg / 170) * .55) + ')'; ctx.beginPath(); ctx.moveTo(p.x, p.y); ctx.lineTo(mouse.x, mouse.y); ctx.stroke(); }
      }
      requestAnimationFrame(draw);
    }
  }
  constellation($('.hero'), $('.hcanvas'), 12000);
  // aurora + stars + cursor glow behind every dark section
  $$('.fx-dark').forEach(function (sec) {
    if (sec.classList.contains('hero') || $('.sec-fx', sec)) return;
    sec.classList.add('has-fx');
    sec.insertAdjacentHTML('afterbegin', '<div class="sec-fx" aria-hidden="true"><i class="aur a1"></i><i class="aur a2"></i><canvas></canvas><div class="spot"></div></div>');
    sec.addEventListener('pointermove', function (e) { var r = sec.getBoundingClientRect(); sec.style.setProperty('--mx', e.clientX - r.left + 'px'); sec.style.setProperty('--my', e.clientY - r.top + 'px'); });
    constellation(sec, $('.sec-fx canvas', sec), 22000);
  });
  var hero = $('.hero');
  if (hero) hero.addEventListener('pointermove', function (e) { var r = hero.getBoundingClientRect(); hero.style.setProperty('--mx', e.clientX - r.left + 'px'); hero.style.setProperty('--my', e.clientY - r.top + 'px'); });

  // spotlight glow, 3D tilt and magnetic buttons
  if (hover) {
    d.addEventListener('pointermove', function (e) {
      var t = e.target.closest && e.target.closest('.sp, .tilt');
      if (t) { var r = t.getBoundingClientRect(), x = (e.clientX - r.left) / r.width, y = (e.clientY - r.top) / r.height;
        t.style.setProperty('--sx', e.clientX - r.left + 'px'); t.style.setProperty('--sy', e.clientY - r.top + 'px');
        if (t.classList.contains('tilt') && !still) { t.style.setProperty('--rx', ((.5 - y) * 7).toFixed(2) + 'deg'); t.style.setProperty('--ry', ((x - .5) * 9).toFixed(2) + 'deg'); } }
      var b = e.target.closest && e.target.closest('.btn');
      if (b && !still) { var q = b.getBoundingClientRect(); b.style.translate = (((e.clientX - q.left) / q.width - .5) * 10).toFixed(1) + 'px ' + (((e.clientY - q.top) / q.height - .5) * 8).toFixed(1) + 'px'; }
    }, { passive: true });
    d.addEventListener('pointerout', function (e) {
      var t = e.target.closest && e.target.closest('.tilt'); if (t && !t.contains(e.relatedTarget)) { t.style.setProperty('--rx', '0deg'); t.style.setProperty('--ry', '0deg'); }
      var b = e.target.closest && e.target.closest('.btn'); if (b && !b.contains(e.relatedTarget)) b.style.translate = '';
    });
  }

  // parallax banners
  var para = $$('.parallax');
  if (para.length && !still) {
    var tick = false;
    addEventListener('scroll', function () { if (tick) return; tick = true; requestAnimationFrame(function () {
      para.forEach(function (im) { var r = im.parentNode.getBoundingClientRect(); if (r.bottom < 0 || r.top > innerHeight) return; im.style.transform = 'translate3d(0,' + ((r.top + r.height / 2 - innerHeight / 2) * -.12).toFixed(1) + 'px,0)'; });
      tick = false; }); }, { passive: true });
  }

  // drag-to-scroll rail
  $$('.rail').forEach(function (rail) {
    var down = false, sx = 0, sl = 0, moved = false;
    rail.addEventListener('pointerdown', function (e) { if (e.pointerType === 'touch') return; down = true; moved = false; sx = e.clientX; sl = rail.scrollLeft; rail.classList.add('drag'); });
    addEventListener('pointermove', function (e) { if (!down) return; var dx = e.clientX - sx; if (Math.abs(dx) > 4) moved = true; rail.scrollLeft = sl - dx; });
    addEventListener('pointerup', function () { down = false; rail.classList.remove('drag'); });
    rail.addEventListener('click', function (e) { if (moved) { e.preventDefault(); e.stopPropagation(); } }, true);
  });

  // event list filters
  var list = $('[data-filter-list]');
  if (list) {
    var items = $$('[data-item]', list), q = $('.search'), state = { s: 'all', y: 'all', q: '' }, counter = $('[data-count]');
    var apply = function () {
      var n = 0;
      items.forEach(function (it) {
        var ok = (state.s === 'all' || it.dataset.s === state.s) && (state.y === 'all' || it.dataset.y === state.y) && (!state.q || (it.dataset.text || '').indexOf(state.q) > -1);
        it.style.display = ok ? '' : 'none'; if (ok) n++;
      });
      $$('[data-yearblock]', list).forEach(function (b) { b.style.display = $('[data-item]:not([style*="none"])', b) ? '' : 'none'; });
      if (counter) counter.textContent = n;
    };
    $$('[data-chip]').forEach(function (c) {
      c.addEventListener('click', function () {
        var k = c.dataset.chip; state[k] = c.dataset.v;
        $$('[data-chip="' + k + '"]').forEach(function (o) { o.classList.toggle('on', o === c); }); apply();
      });
    });
    if (q) q.addEventListener('input', function () { state.q = q.value.trim().toLowerCase(); apply(); });
  }

  // lightbox (keyboard, swipe, loops through the page's photos)
  var imgs = $$('[data-full]');
  if (imgs.length) {
    var lb = d.createElement('div'); lb.className = 'lightbox'; lb.setAttribute('role', 'dialog'); lb.setAttribute('aria-label', 'Photo viewer');
    lb.innerHTML = '<button class="x" aria-label="Close">×</button><button class="pv" aria-label="Previous">‹</button><img alt=""><p></p><a target="_blank" rel="noopener"></a><button class="nx" aria-label="Next">›</button>';
    d.body.appendChild(lb);
    var li = 0, limg = $('img', lb), lp = $('p', lb), la = $('a', lb);
    var open = function (i) {
      li = (i + imgs.length) % imgs.length; var el = imgs[li];
      limg.src = el.dataset.full; limg.alt = el.alt || ''; lp.textContent = el.dataset.cap || el.alt || '';
      if (el.dataset.href) { la.href = el.dataset.href; la.textContent = 'Open the event page'; la.style.display = ''; } else la.style.display = 'none';
      lb.classList.add('open'); d.body.style.overflow = 'hidden';
    };
    var close = function () { lb.classList.remove('open'); d.body.style.overflow = ''; };
    imgs.forEach(function (el, i) { el.style.cursor = 'zoom-in'; el.addEventListener('click', function (ev) { ev.preventDefault(); ev.stopPropagation(); open(i); }); });
    $('.x', lb).onclick = close; $('.pv', lb).onclick = function () { open(li - 1); }; $('.nx', lb).onclick = function () { open(li + 1); };
    lb.addEventListener('click', function (e) { if (e.target === lb) close(); });
    var tx = null; lb.addEventListener('touchstart', function (e) { tx = e.touches[0].clientX; }, { passive: true });
    lb.addEventListener('touchend', function (e) { if (tx === null) return; var dx = e.changedTouches[0].clientX - tx; if (Math.abs(dx) > 50) open(li + (dx < 0 ? 1 : -1)); tx = null; });
    d.addEventListener('keydown', function (e) {
      if (!lb.classList.contains('open')) return;
      if (e.key === 'Escape') close(); if (e.key === 'ArrowLeft') open(li - 1); if (e.key === 'ArrowRight') open(li + 1);
    });
  }

  // command palette: Ctrl/Cmd+K or the search button
  var pal = $('.palette'), pin = pal && $('input', pal), pres = pal && $('.pres', pal), idx = null, sel = 0, shown = [];
  function root() { return (window.OD && OD.root) || ''; }
  function render(q) {
    if (!idx) return; var t = q.toLowerCase().split(/\s+/).filter(Boolean), out = [];
    if (!t.length) { out = idx.filter(function (x) { return x.k === 'Page' || x.k === 'Programme'; }).slice(0, 9); }
    else idx.forEach(function (x) {
      var s = 0, ti = x.t.toLowerCase(); for (var i = 0; i < t.length; i++) { var w = t[i]; if (ti.indexOf(w) > -1) s += ti.indexOf(w) === 0 ? 6 : 4; else if (x.x.indexOf(w) > -1) s += 1; else { s = 0; break; } }
      if (s) out.push([s, x]);
    });
    if (t.length) out = out.sort(function (a, b) { return b[0] - a[0]; }).slice(0, 9).map(function (a) { return a[1]; });
    shown = out; sel = 0;
    pres.innerHTML = out.length ? out.map(function (x, i) { return '<li class="' + (i ? '' : 'on') + '"><a href="' + root() + x.u + '"><span class="k">' + x.k + '</span><b>' + x.t.replace(/&/g, '&amp;').replace(/</g, '&lt;') + '</b><small>' + (x.m || '') + '</small></a></li>'; }).join('') : '<li class="none">Nothing found. Try another word.</li>';
  }
  function openPal() {
    if (!pal) return; pal.hidden = false; d.body.style.overflow = 'hidden'; pin.value = ''; pin.focus();
    if (idx) render(''); else fetch(root() + 'assets/data/search.json').then(function (r) { return r.json(); }).then(function (j) { idx = j; render(pin.value); });
  }
  function closePal() { if (pal) { pal.hidden = true; d.body.style.overflow = ''; } }
  $$('.search-open').forEach(function (b) { b.addEventListener('click', openPal); });
  if (pal) {
    pin.addEventListener('input', function () { render(pin.value); });
    pal.addEventListener('click', function (e) { if (e.target === pal) closePal(); });
    pin.addEventListener('keydown', function (e) {
      var lis = $$('li', pres);
      if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); sel = (sel + (e.key === 'ArrowDown' ? 1 : -1) + lis.length) % lis.length; lis.forEach(function (l, i) { l.classList.toggle('on', i === sel); }); lis[sel] && lis[sel].scrollIntoView({ block: 'nearest' }); }
      if (e.key === 'Enter' && shown[sel]) location.href = root() + shown[sel].u;
    });
  }
  d.addEventListener('keydown', function (e) {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') { e.preventDefault(); pal && pal.hidden ? openPal() : closePal(); }
    else if (e.key === 'Escape') closePal();
    else if (e.key === '/' && !/input|textarea/i.test((e.target.tagName || ''))) { e.preventDefault(); openPal(); }
  });
})();
