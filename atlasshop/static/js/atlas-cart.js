(function () {
  'use strict';

  var storageKey = 'atlasCartScrollY';
  var page = document.querySelector('.atlas-cart-page');
  if (!page) {
    return;
  }

  if ('scrollRestoration' in history) {
    history.scrollRestoration = 'manual';
  }

  function restoreScroll() {
    var saved = sessionStorage.getItem(storageKey);
    if (saved === null) {
      return;
    }
    var y = parseInt(saved, 10);
    if (!isNaN(y)) {
      window.scrollTo(0, y);
    }
  }

  restoreScroll();
  window.addEventListener('load', function () {
    restoreScroll();
    sessionStorage.removeItem(storageKey);
  });

  page.querySelectorAll('form[data-atlas-cart-qty]').forEach(function (form) {
    form.addEventListener('submit', function () {
      sessionStorage.setItem(storageKey, String(window.scrollY));
    });
  });
})();
