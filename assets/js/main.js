/* ==========================================================================
   Md. Kamrul Islam — portfolio behaviour
   Theme switching · mobile nav · project filters · scroll reveal
   Plain JavaScript, no dependencies.
   ========================================================================== */
(function () {
  'use strict';

  var root = document.documentElement;
  var body = document.body;

  /* ---------------------------------------------------------- Theme ----- */
  var themeToggle = document.getElementById('themeToggle');
  var themeMeta = document.querySelector('meta[name="theme-color"]');

  function applyTheme(theme, persist) {
    root.dataset.theme = theme;
    if (persist) {
      try { localStorage.setItem('theme', theme); } catch (e) {}
    }
    if (themeToggle) {
      themeToggle.setAttribute(
        'aria-label',
        theme === 'dark' ? 'Switch to light theme' : 'Switch to dark theme'
      );
      themeToggle.setAttribute('aria-pressed', theme === 'dark' ? 'true' : 'false');
    }
    if (themeMeta) {
      themeMeta.setAttribute('content', theme === 'dark' ? '#0a1412' : '#ffffff');
    }
    // Swap pre-rendered project covers to the matching theme variant.
    var covers = document.querySelectorAll('img[data-light][data-dark]');
    for (var i = 0; i < covers.length; i++) {
      var next = theme === 'dark' ? covers[i].dataset.dark : covers[i].dataset.light;
      if (covers[i].getAttribute('src') !== next) covers[i].setAttribute('src', next);
    }
  }

  applyTheme(root.dataset.theme || 'light', false);

  if (themeToggle) {
    themeToggle.addEventListener('click', function () {
      applyTheme(root.dataset.theme === 'dark' ? 'light' : 'dark', true);
    });
  }

  // Follow the OS preference until the visitor chooses explicitly.
  var media = window.matchMedia('(prefers-color-scheme: dark)');
  var onSystemChange = function (event) {
    var saved = null;
    try { saved = localStorage.getItem('theme'); } catch (e) {}
    if (!saved) applyTheme(event.matches ? 'dark' : 'light', false);
  };
  if (media.addEventListener) media.addEventListener('change', onSystemChange);
  else if (media.addListener) media.addListener(onSystemChange);

  /* ------------------------------------------------------- Mobile nav ---- */
  var navToggle = document.getElementById('navToggle');
  var siteNav = document.getElementById('siteNav');

  function setNav(open) {
    if (!navToggle) return;
    navToggle.setAttribute('aria-expanded', open ? 'true' : 'false');
    navToggle.setAttribute('aria-label', open ? 'Close menu' : 'Open menu');
    body.classList.toggle('nav-open', open);
  }

  if (navToggle) {
    navToggle.addEventListener('click', function () {
      setNav(navToggle.getAttribute('aria-expanded') !== 'true');
    });
  }

  if (siteNav) {
    siteNav.addEventListener('click', function (event) {
      if (event.target.closest('a')) setNav(false);
    });
  }

  document.addEventListener('keydown', function (event) {
    if (event.key === 'Escape') setNav(false);
  });

  window.addEventListener('resize', function () {
    if (window.innerWidth > 900) setNav(false);
  });

  /* ---------------------------------------------------------- Filters ---- */
  var filterButtons = Array.prototype.slice.call(document.querySelectorAll('[data-filter]'));
  var projects = Array.prototype.slice.call(document.querySelectorAll('.project'));

  function applyFilter(name) {
    projects.forEach(function (card) {
      var cats = (card.dataset.cats || '').split(/\s+/);
      var match = name === 'all' || cats.indexOf(name) !== -1;
      card.classList.toggle('is-hidden', !match);
    });
  }

  filterButtons.forEach(function (button) {
    button.addEventListener('click', function () {
      filterButtons.forEach(function (other) {
        other.classList.remove('is-active');
        other.setAttribute('aria-pressed', 'false');
      });
      button.classList.add('is-active');
      button.setAttribute('aria-pressed', 'true');
      applyFilter(button.dataset.filter);
    });
  });

  /* ------------------------------------------------------ Scroll reveal -- */
  var revealTargets = Array.prototype.slice.call(document.querySelectorAll('[data-reveal]'));
  var reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  if (!('IntersectionObserver' in window) || reduceMotion) {
    revealTargets.forEach(function (el) { el.classList.add('is-in'); });
  } else {
    var revealObserver = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) return;
        entry.target.classList.add('is-in');
        revealObserver.unobserve(entry.target);
      });
    }, { threshold: 0.12, rootMargin: '0px 0px -8% 0px' });
    revealTargets.forEach(function (el) { revealObserver.observe(el); });
  }

  /* --------------------------------------------------- Active nav link --- */
  var navLinks = Array.prototype.slice.call(document.querySelectorAll('.site-nav a[href^="#"]'));
  var sections = navLinks
    .map(function (link) { return document.querySelector(link.getAttribute('href')); })
    .filter(Boolean);

  if (sections.length) {
    var ticking = false;

    function setActive(id) {
      navLinks.forEach(function (link) {
        link.classList.toggle('is-active', link.getAttribute('href') === '#' + id);
      });
    }

    function updateActive() {
      ticking = false;
      if (window.scrollY < 120) { setActive(''); return; }

      var atBottom = window.innerHeight + window.scrollY >= document.documentElement.scrollHeight - 4;
      if (atBottom) { setActive(sections[sections.length - 1].id); return; }

      var current = '';
      sections.forEach(function (section) {
        if (section.getBoundingClientRect().top <= 140) current = section.id;
      });
      setActive(current);
    }

    window.addEventListener('scroll', function () {
      if (ticking) return;
      ticking = true;
      window.requestAnimationFrame(updateActive);
    }, { passive: true });
    window.addEventListener('resize', updateActive);
    updateActive();
  }

  /* ------------------------------------------------------ Copy e-mail ---- */
  var copyButton = document.querySelector('[data-copy]');

  function legacyCopy(text) {
    var field = document.createElement('textarea');
    field.value = text;
    field.setAttribute('readonly', '');
    field.style.position = 'fixed';
    field.style.opacity = '0';
    body.appendChild(field);
    field.select();
    try { document.execCommand('copy'); } catch (e) {}
    body.removeChild(field);
  }

  if (copyButton) {
    var label = copyButton.querySelector('.copy-label');
    var original = label ? label.textContent : '';
    var timer = null;

    copyButton.addEventListener('click', function () {
      var value = copyButton.dataset.copy;

      function done() {
        copyButton.classList.add('is-copied');
        if (label) label.textContent = 'Copied';
        window.clearTimeout(timer);
        timer = window.setTimeout(function () {
          copyButton.classList.remove('is-copied');
          if (label) label.textContent = original;
        }, 2000);
      }

      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(value).then(done, function () {
          legacyCopy(value);
          done();
        });
      } else {
        legacyCopy(value);
        done();
      }
    });
  }

  /* ------------------------------------------------------------- Year ---- */
  var year = document.getElementById('year');
  if (year) year.textContent = String(new Date().getFullYear());
})();
