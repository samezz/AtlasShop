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

    // Search wrap: This wrap is used to display the search form
    // It returns the products that match the query
    // search_suggest: The view to search for products
    // store: The view to display the products by category§
    var searchWrap = root.closest('.atlas-search-wrap');
    // If the search wrap is not empty, display the search fields
    if (searchWrap) {
      // Get the search fields
      var searchFields = searchWrap.querySelectorAll('input, .btn-search');
      // Loop through the search fields and add an event listener to the search fields
      for (var j = 0; j < searchFields.length; j += 1) {
        // Add an event listener to the search fields
        searchFields[j].addEventListener('mouseenter', function () {
          // If the menu is open, close the menu
          if (isOpen()) {
            // Close the menu
            closeMenu();
          }
        });
      }
    }
  }

  // initLiveSearch: This function is used to initialize the live search
  // It returns the live search
  // form: The form to initialize the live search
  function initLiveSearch(form) {
    // Get the input field
    var input = form.querySelector('#atlasSearchInput');
    // Get the panel field
    var panel = form.querySelector('#atlasSearchSuggest');
    // Get the list field
    var list = form.querySelector('#atlasSearchSuggestList');
    // Get the search url
    var searchUrl = form.getAttribute('data-search-url');
    // If the input, panel, list, or search url is not empty, return
    if (!input || !panel || !list || !searchUrl) {
      return;
    }

    // Initialize the debounce timer
    var debounceTimer;
    // Initialize the abort controller
    var abortController;
    // Initialize the active index
    var activeIndex = -1;
    // Initialize the items
    var items = [];

    // setExpanded: This function is used to set the expanded state of the search form
    function setExpanded(isOpen) {
      input.setAttribute('aria-expanded', isOpen ? 'true' : 'false');
      panel.hidden = !isOpen;
    }

    function closeSuggestions() {
      setExpanded(false);
      activeIndex = -1;
      items = [];
    }

    function optionLinks() {
      return list.querySelectorAll('[data-suggest-option]');
    }

    function setActive(index) {
      var links = optionLinks();
      activeIndex = index;
      for (var i = 0; i < links.length; i += 1) {
        links[i].classList.toggle('is-active', i === index);
      }
      if (index >= 0 && links[index]) {
        input.setAttribute('aria-activedescendant', links[index].id);
        links[index].scrollIntoView({ block: 'nearest' });
      } else {
        input.removeAttribute('aria-activedescendant');
      }
    }

    function renderResults(query, results) {
      list.innerHTML = '';
      items = results;

      if (!results.length) {
        var empty = document.createElement('li');
        empty.className = 'atlas-search-suggest-empty';
        empty.textContent = 'No products found';
        list.appendChild(empty);
        setExpanded(true);
        setActive(-1);
        return;
      }

      results.forEach(function (product, index) {
        var li = document.createElement('li');
        var link = document.createElement('a');
        link.href = product.url;
        link.className = 'atlas-search-suggest-item';
        link.id = 'atlasSearchOption' + index;
        link.setAttribute('role', 'option');
        link.setAttribute('data-suggest-option', '');

        if (product.image) {
          var img = document.createElement('img');
          img.src = product.image;
          img.alt = '';
          img.className = 'atlas-search-suggest-thumb';
          link.appendChild(img);
        }

        var meta = document.createElement('span');
        meta.className = 'atlas-search-suggest-meta';
        var name = document.createElement('span');
        name.className = 'atlas-search-suggest-name';
        name.textContent = product.name;
        var category = document.createElement('span');
        category.className = 'atlas-search-suggest-category';
        category.textContent = product.category;
        meta.appendChild(name);
        meta.appendChild(category);

        var price = document.createElement('span');
        price.className = 'atlas-search-suggest-price';
        price.textContent = '$' + product.price;

        link.appendChild(meta);
        link.appendChild(price);
        li.appendChild(link);
        list.appendChild(li);
      });

      var allItem = document.createElement('li');
      var allLink = document.createElement('a');
      allLink.href = form.getAttribute('action') + '?q=' + encodeURIComponent(query);
      allLink.className = 'atlas-search-suggest-all';
      allLink.id = 'atlasSearchOptionAll';
      allLink.setAttribute('role', 'option');
      allLink.setAttribute('data-suggest-option', '');
      allLink.textContent = 'See all results for “' + query + '”';
      allItem.appendChild(allLink);
      list.appendChild(allItem);

      setExpanded(true);
      setActive(-1);
    }

    function fetchSuggestions(query) {
      if (abortController) {
        abortController.abort();
      }
      abortController = new AbortController();
      fetch(searchUrl + '?q=' + encodeURIComponent(query), {
        headers: { Accept: 'application/json' },
        signal: abortController.signal,
      })
        .then(function (response) {
          if (!response.ok) {
            throw new Error('Search failed');
          }
          return response.json();
        })
        .then(function (data) {
          if (input.value.trim() !== query) {
            return;
          }
          renderResults(query, data.results || []);
        })
        .catch(function (error) {
          if (error.name !== 'AbortError') {
            closeSuggestions();
          }
        });
    }

    function scheduleSearch() {
      var query = input.value.trim();
      clearTimeout(debounceTimer);
      if (!query) {
        if (abortController) {
          abortController.abort();
        }
        closeSuggestions();
        return;
      }
      debounceTimer = window.setTimeout(function () {
        fetchSuggestions(query);
      }, 180);
    }

    input.addEventListener('input', scheduleSearch);

    input.addEventListener('focus', function () {
      if (input.value.trim() && list.children.length) {
        setExpanded(true);
      } else if (input.value.trim()) {
        scheduleSearch();
      }
    });

    input.addEventListener('keydown', function (event) {
      var links = optionLinks();
      if (event.key === 'Escape') {
        closeSuggestions();
        return;
      }
      if (panel.hidden || !links.length) {
        return;
      }
      if (event.key === 'ArrowDown') {
        event.preventDefault();
        setActive(activeIndex < links.length - 1 ? activeIndex + 1 : 0);
      } else if (event.key === 'ArrowUp') {
        event.preventDefault();
        setActive(activeIndex > 0 ? activeIndex - 1 : links.length - 1);
      } else if (event.key === 'Enter' && activeIndex >= 0 && links[activeIndex]) {
        event.preventDefault();
        window.location.href = links[activeIndex].href;
      }
    });

    document.addEventListener('mousedown', function (event) {
      if (!form.contains(event.target)) {
        closeSuggestions();
      }
    });
  }

  function init() {
    var roots = document.querySelectorAll('[data-atlas-category-dropdown]');
    for (var i = 0; i < roots.length; i += 1) {
      initCategoryDropdown(roots[i]);
    }
    var searchForms = document.querySelectorAll('[data-atlas-search]');
    for (var s = 0; s < searchForms.length; s += 1) {
      initLiveSearch(searchForms[s]);
    }
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();