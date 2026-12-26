/**
 * Categories menu in the search bar (not Bootstrap — BS 4.1 has no programmatic hide).
 */
(function () {
  'use strict';

  function initCategoryDropdown(root) {
    var toggle = root.querySelector('.category-toggle');
    var menu = root.querySelector('.dropdown-menu');
    if (!toggle || !menu) {
      return;
    }

    var closeTimer;

    function isOpen() {
      return root.classList.contains('is-open');
    }

    function openMenu() {
      root.classList.add('is-open');
      toggle.setAttribute('aria-expanded', 'true');
    }

    function closeMenu() {
      root.classList.remove('is-open');
      toggle.setAttribute('aria-expanded', 'false');
    }

    function toggleMenu() {
      if (isOpen()) {
        closeMenu();
      } else {
        openMenu();
      }
    }

    function pointerInsidePanel(clientX, clientY) {
      var el =
        typeof clientX === 'number' && typeof clientY === 'number'
          ? document.elementFromPoint(clientX, clientY)
          : null;
      return Boolean(el && root.contains(el));
    }

    function scheduleCloseUnlessInside() {
      clearTimeout(closeTimer);
      closeTimer = window.setTimeout(function () {
        if (!isOpen()) {
          return;
        }
        if (!root.matches(':hover') && !menu.matches(':hover')) {
          closeMenu();
        }
      }, 80);
    }

    toggle.addEventListener('click', function (event) {
      event.preventDefault();
      event.stopPropagation();
      toggleMenu();
    });

    root.addEventListener('mouseleave', function (event) {
      if (!isOpen()) {
        return;
      }
      var related = event.relatedTarget;
      if (related && root.contains(related)) {
        return;
      }
      scheduleCloseUnlessInside();
    });

    document.addEventListener(
      'mousemove',
      function (event) {
        if (!isOpen()) {
          return;
        }
        if (!pointerInsidePanel(event.clientX, event.clientY)) {
          closeMenu();
        }
      },
      true
    );

    document.addEventListener(
      'mousedown',
      function (event) {
        if (!isOpen()) {
          return;
        }
        if (!root.contains(event.target)) {
          closeMenu();
        }
      },
      true
    );

    document.addEventListener('keydown', function (event) {
      if (event.key === 'Escape' && isOpen()) {
        closeMenu();
        toggle.focus();
      }
    });

    var searchWrap = root.closest('.atlas-search-wrap');
    if (searchWrap) {
      var searchFields = searchWrap.querySelectorAll('input, .btn-search');
      for (var j = 0; j < searchFields.length; j += 1) {
        searchFields[j].addEventListener('mouseenter', function () {
          if (isOpen()) {
            closeMenu();
          }
        });
      }
    }
  }

  function init() {
    var roots = document.querySelectorAll('[data-atlas-category-dropdown]');
    for (var i = 0; i < roots.length; i += 1) {
      initCategoryDropdown(roots[i]);
    }
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();