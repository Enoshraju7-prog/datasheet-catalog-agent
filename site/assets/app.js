// Embedded Journey: theme toggle, mobile menu, copy buttons, "On this page" highlight and ⌘K search.
(function () {
  'use strict';
  var BASE = window.EJ_BASE || '/';
  var root = document.documentElement;
  var body = document.body;

  // ---- theme ----
  function setTheme(t) {
    root.dataset.theme = t;
    try { localStorage.setItem('dc-theme', t); } catch (e) { /* private mode */ }
    var m = document.querySelector('meta[name="theme-color"]');
    if (m) m.setAttribute('content', t === 'dark' ? '#0a0a0a' : '#f4efe3');
  }
  if (root.dataset.theme === 'dark') setTheme('dark');
  document.querySelectorAll('[data-theme-toggle]').forEach(function (b) {
    b.addEventListener('click', function () { setTheme(root.dataset.theme === 'dark' ? 'light' : 'dark'); });
  });

  // ---- mobile menu ----
  var sidebar = document.getElementById('sidebar');
  function openNav() { body.classList.add('nav-open'); var a = sidebar && sidebar.querySelector('.sb-close'); if (a) a.focus(); }
  function closeNav() { body.classList.remove('nav-open'); }
  document.querySelectorAll('[data-nav-open]').forEach(function (b) { b.addEventListener('click', openNav); });
  document.querySelectorAll('[data-nav-close]').forEach(function (b) { b.addEventListener('click', closeNav); });
  if (sidebar) sidebar.addEventListener('click', function (e) { if (e.target.closest('a')) closeNav(); });
  // ---- desktop: hide / show the sidebar (chip button brings it back) ----
  function setSidebar(hidden) {
    if (hidden) root.dataset.sb = 'hidden'; else delete root.dataset.sb;
    try { localStorage.setItem('dc-sidebar', hidden ? 'hidden' : 'shown'); } catch (e) { /* private mode */ }
    document.querySelectorAll('.sb-collapse').forEach(function (b) { b.setAttribute('aria-expanded', String(!hidden)); });
    document.querySelectorAll('.sb-reopen').forEach(function (b) { b.setAttribute('aria-expanded', String(!hidden)); });
    var target = hidden ? document.querySelector('.sb-reopen') : document.querySelector('.sb-collapse');
    if (target && document.activeElement && document.activeElement.closest && document.activeElement.closest('[data-sb-toggle]')) target.focus();
  }
  function toggleSidebar() { setSidebar(root.dataset.sb !== 'hidden'); }
  document.querySelectorAll('[data-sb-toggle]').forEach(function (b) { b.addEventListener('click', toggleSidebar); });
  // day-logs dropdown: remember whether it was left open or closed
  document.querySelectorAll('details[data-drop="days"]').forEach(function (d) {
    try { if (localStorage.getItem('dc-days') === 'closed' && !d.querySelector('[aria-current]')) d.open = false; } catch (e) {}
    d.addEventListener('toggle', function () { try { localStorage.setItem('dc-days', d.open ? 'open' : 'closed'); } catch (e) {} });
  });
  if (root.dataset.sb === 'hidden') setSidebar(true);
  var active = sidebar && sidebar.querySelector('.sb-link.is-active');
  if (active && active.scrollIntoView) { try { active.scrollIntoView({ block: 'center' }); } catch (e) { /* old browsers */ } window.scrollTo(0, 0); }

  // ---- copy buttons ----
  document.addEventListener('click', function (e) {
    var btn = e.target.closest && e.target.closest('.copy');
    if (!btn) return;
    var code = btn.closest('.code').querySelector('code');
    var label = btn.querySelector('span');
    var done = function (msg) { label.textContent = msg; setTimeout(function () { label.textContent = 'Copy'; }, 1600); };
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(code.innerText).then(function () { done('Copied'); }, function () { done('Select it'); });
    } else done('Select it');
  });

  // ---- "On this page" highlight ----
  var tocLinks = Array.prototype.slice.call(document.querySelectorAll('.toc a'));
  if (tocLinks.length) {
    var heads = tocLinks.map(function (a) { return document.getElementById(decodeURIComponent(a.hash.slice(1))); });
    var current = -1;
    var spy = function () {
      var idx = 0;
      for (var i = 0; i < heads.length; i++) { if (heads[i] && heads[i].getBoundingClientRect().top < 140) idx = i; else if (heads[i]) break; }
      if (idx === current) return;
      current = idx;
      tocLinks.forEach(function (a, i) { a.classList.toggle('is-current', i === idx); });
      var cur = tocLinks[idx];
      var box = cur && cur.closest('.toc');
      if (box && box.scrollHeight > box.clientHeight) {
        var top = cur.offsetTop - box.clientHeight / 2;
        box.scrollTop = Math.max(0, top);
      }
    };
    var ticking = false;
    window.addEventListener('scroll', function () { if (!ticking) { ticking = true; requestAnimationFrame(function () { ticking = false; spy(); }); } }, { passive: true });
    spy();
  }

  // ---- search ----
  var modal = document.getElementById('search');
  var input = document.getElementById('search-q');
  var list = document.getElementById('search-res');
  if (!modal || !input || !list) return;
  var index = null, loading = null, results = [], sel = 0, lastFocus = null;

  function esc(s) { return String(s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function load() {
    if (index) return Promise.resolve(index);
    if (!loading) {
      loading = fetch(BASE + 'search.json').then(function (r) { return r.json(); }).then(function (d) {
        index = d.map(function (e) { return { u: e.u, p: e.p, k: e.k, s: e.s || '', x: e.x || '', pl: e.p.toLowerCase(), sl: (e.s || '').toLowerCase(), xl: (e.x || '').toLowerCase() }; });
        return index;
      }).catch(function () { index = []; return index; });
    }
    return loading;
  }
  function openSearch() {
    lastFocus = document.activeElement;
    closeNav();
    modal.hidden = false;
    body.classList.add('search-open');
    input.focus();
    input.select();
    if (!index) list.innerHTML = '<li class="search-empty">Loading the notes…</li>';
    load().then(run);
  }
  function closeSearch() {
    modal.hidden = true;
    body.classList.remove('search-open');
    if (lastFocus && lastFocus.focus) lastFocus.focus();
  }
  document.querySelectorAll('[data-search-open]').forEach(function (b) { b.addEventListener('click', openSearch); });
  modal.querySelectorAll('[data-search-close]').forEach(function (b) { b.addEventListener('click', closeSearch); });

  function terms(q) { return q.toLowerCase().split(/[\s,;]+/).filter(function (t) { return t.length > 0; }); }
  function count(hay, t) { var n = 0, i = hay.indexOf(t); while (i >= 0 && n < 6) { n++; i = hay.indexOf(t, i + t.length); } return n; }
  function score(e, ts) {
    var total = 0;
    for (var i = 0; i < ts.length; i++) {
      var t = ts[i], s = 0;
      if (e.sl.indexOf(t) >= 0) s += e.sl.indexOf(t) === 0 ? 14 : 9;
      if (e.pl.indexOf(t) >= 0) s += 6;
      var c = count(e.xl, t);
      if (c) s += 2 + c;
      if (!s) return 0;
      total += s;
    }
    if (!e.s) total += 1;
    return total;
  }
  function highlight(text, ts) {
    var parts = ts.filter(function (t) { return t.length > 1; }).map(function (t) { return t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'); });
    if (!parts.length) return esc(text);
    var re = new RegExp('(' + parts.join('|') + ')', 'gi');
    var out = '', last = 0, m;
    while ((m = re.exec(text))) { out += esc(text.slice(last, m.index)) + '<mark>' + esc(m[0]) + '</mark>'; last = re.lastIndex; if (m[0].length === 0) re.lastIndex++; }
    return out + esc(text.slice(last));
  }
  function snippet(e, ts) {
    var first = -1;
    ts.forEach(function (t) { var i = e.xl.indexOf(t); if (i >= 0 && (first < 0 || i < first)) first = i; });
    var start = first > 60 ? first - 50 : 0;
    var s = e.x.slice(start, start + 180);
    return (start ? '…' : '') + s + (start + 180 < e.x.length ? '…' : '');
  }
  function run() {
    var q = input.value.trim();
    var ts = terms(q);
    if (!index) return;
    if (!ts.length) {
      results = index.filter(function (e) { return !e.s; });
      render([], 'Jump to a page');
      return;
    }
    results = index.map(function (e) { return [score(e, ts), e]; })
      .filter(function (x) { return x[0] > 0; })
      .sort(function (a, b) { return b[0] - a[0]; })
      .slice(0, 40).map(function (x) { return x[1]; });
    render(ts, null, q);
  }
  function render(ts, heading, q) {
    sel = 0;
    if (!results.length) {
      list.innerHTML = '<li class="search-empty">Nothing matches “' + esc(q || '') + '”. Try a register like <b>MODER</b>, a part like <b>EXTI</b>, or a word like <b>clock</b>.</li>';
      return;
    }
    list.innerHTML = (heading ? '<li class="search-group" role="presentation">' + esc(heading) + '</li>' : '') + results.map(function (e, i) {
      return '<li class="sr" role="option" id="sr-' + i + '" aria-selected="' + (i === 0) + '"><a href="' + esc(e.u) + '">'
        + '<span class="sr-k">' + esc(e.k) + (e.s ? ' · ' + esc(e.p) : '') + '</span>'
        + '<span class="sr-t">' + highlight(e.s || e.p, ts) + '</span>'
        + '<span class="sr-x">' + highlight(ts.length ? snippet(e, ts) : e.x.slice(0, 140) + (e.x.length > 140 ? '…' : ''), ts) + '</span></a></li>';
    }).join('');
    input.setAttribute('aria-activedescendant', 'sr-0');
  }
  function move(d) {
    var items = list.querySelectorAll('.sr');
    if (!items.length) return;
    sel = (sel + d + items.length) % items.length;
    items.forEach(function (li, i) { li.setAttribute('aria-selected', String(i === sel)); });
    items[sel].scrollIntoView({ block: 'nearest' });
    input.setAttribute('aria-activedescendant', 'sr-' + sel);
  }
  input.addEventListener('input', run);
  list.addEventListener('mousemove', function (e) {
    var li = e.target.closest('.sr');
    if (!li) return;
    var items = Array.prototype.slice.call(list.querySelectorAll('.sr'));
    var i = items.indexOf(li);
    if (i !== sel) { sel = i; items.forEach(function (x, j) { x.setAttribute('aria-selected', String(j === i)); }); }
  });
  list.addEventListener('click', function (e) { if (e.target.closest('a')) closeSearch(); });

  document.addEventListener('keydown', function (e) {
    var k = (e.key || '').toLowerCase();
    if ((e.metaKey || e.ctrlKey) && k === 'k') { e.preventDefault(); if (modal.hidden) openSearch(); else closeSearch(); return; }
    if (modal.hidden) {
      var tag = (document.activeElement && document.activeElement.tagName) || '';
      if (k === '/' && !/input|textarea|select/i.test(tag)) { e.preventDefault(); openSearch(); }
      else if (k === '[' && !e.metaKey && !e.ctrlKey && !e.altKey && !/input|textarea|select/i.test(tag) && window.matchMedia('(min-width: 961px)').matches) { e.preventDefault(); toggleSidebar(); }
      else if (k === 'escape') closeNav();
      return;
    }
    if (k === 'escape') { e.preventDefault(); closeSearch(); }
    else if (k === 'arrowdown') { e.preventDefault(); move(1); }
    else if (k === 'arrowup') { e.preventDefault(); move(-1); }
    else if (k === 'enter') {
      var a = list.querySelector('.sr[aria-selected="true"] a');
      if (a) { e.preventDefault(); closeSearch(); location.href = a.href; }
    } else if (k === 'tab') {
      e.preventDefault();
      input.focus();
    }
  });
})();
