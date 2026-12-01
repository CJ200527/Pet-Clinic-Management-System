/* landing-effects.js — scroll reveal, stat count-up and hero parallax
   for the public landing page. */
(function () {
  'use strict';

  var reduceMotion = window.matchMedia &&
    window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var revealObserver = null;
  var countObserver = null;

  function animateCount(node) {
    var target = parseInt(node.dataset.count, 10);
    if (!isFinite(target) || target < 0) return;
    if (reduceMotion || !window.requestAnimationFrame) {
      node.textContent = target;
      return;
    }
    var start = null;
    var duration = 900;
    function step(ts) {
      if (start === null) start = ts;
      var pct = Math.min((ts - start) / duration, 1);
      var eased = 1 - Math.pow(1 - pct, 3);
      node.textContent = Math.round(target * eased);
      if (pct < 1) window.requestAnimationFrame(step);
    }
    window.requestAnimationFrame(step);
  }

  function initHeroParallax() {
    var hero = document.querySelector('.telly-hero');
    var img = hero && hero.querySelector('img.bg');
    if (!img || reduceMotion || !window.requestAnimationFrame) return;
    var ticking = false;
    function update() {
      ticking = false;
      if (window.innerWidth < 768) {
        img.style.transform = '';
        return;
      }
      var y = window.scrollY || window.pageYOffset || 0;
      if (y > hero.offsetHeight + 100) return;
      var shift = Math.min(y * 0.15, 36);
      img.style.transform = 'translate3d(0,' + shift.toFixed(1) + 'px,0) scale(1.12)';
    }
    window.addEventListener('scroll', function () {
      if (!ticking) { ticking = true; window.requestAnimationFrame(update); }
    }, { passive: true });
    window.addEventListener('resize', update);
    update();
  }

  function init() {
    initHeroParallax();
    var reveals = document.querySelectorAll('.reveal');
    var counters = document.querySelectorAll('.stat-num[data-count]');

    if (!('IntersectionObserver' in window)) {
      reveals.forEach(function (el) { el.classList.add('is-visible'); });
      counters.forEach(animateCount);
      return;
    }

    revealObserver = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) return;
        entry.target.classList.add('is-visible');
        revealObserver.unobserve(entry.target);
      });
    }, { threshold: 0.12, rootMargin: '0px 0px -40px 0px' });

    reveals.forEach(function (el) { revealObserver.observe(el); });

    countObserver = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) return;
        animateCount(entry.target);
        countObserver.unobserve(entry.target);
      });
    }, { threshold: 0.4 });

    counters.forEach(function (el) { countObserver.observe(el); });
  }

  // Keep a live root for the observers and release them on unload.
  window.addEventListener('pagehide', function () {
    if (revealObserver) revealObserver.disconnect();
    if (countObserver) countObserver.disconnect();
  });

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
