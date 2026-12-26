(function () {
  var body = document.body;
  body.classList.remove('atlasshop-sidebar-full', 'sidebar-collapse');
  body.classList.add('sidebar-mini');

  function applySidebarDefaults() {
    body.classList.remove('sidebar-collapse');
    var aside = document.getElementById('jazzy-sidebar');
    if (aside) {
      aside.setAttribute('data-enable-persistence', 'false');
    }
  }

  function syncSidebarToggleIcon() {
    var icon = document.querySelector('.atlas-sidebar-toggle-icon');
    if (!icon) {
      return;
    }
    var collapsed = body.classList.contains('sidebar-collapse');
    icon.classList.toggle('fa-chevron-left', !collapsed);
    icon.classList.toggle('fa-chevron-right', collapsed);
  }

  function initSidebarToggleIcon() {
    var link = document.querySelector('[data-lte-toggle="sidebar"]');
    if (!link) {
      return;
    }
    var icon = link.querySelector('i');
    if (icon) {
      icon.classList.remove('fa-bars');
      icon.classList.add('atlas-sidebar-toggle-icon', 'fa-chevron-left');
    }
    link.setAttribute('aria-label', 'Toggle sidebar');
    link.addEventListener('click', function () {
      setTimeout(syncSidebarToggleIcon, 100);
    });
    syncSidebarToggleIcon();
  }

  applySidebarDefaults();
  document.addEventListener('DOMContentLoaded', function () {
    applySidebarDefaults();
    setTimeout(applySidebarDefaults, 0);
    initSidebarToggleIcon();
  });
})();