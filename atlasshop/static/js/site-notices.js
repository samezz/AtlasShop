$(function () {
  $(document).on('click', '.atlas-account-dropdown .dropdown-menu', function (event) {
    event.stopPropagation();
  });

  const $flash = $('.atlas-flash-wrap');
  if (!$flash.length) {
    return;
  }

  function dismissFlash() {
    $flash.addClass('is-hiding');
    setTimeout(function () {
      $flash.slideUp(280, function () {
        $flash.remove();
      });
    }, 350);
  }

  const timer = setTimeout(dismissFlash, 5000);
  $flash.one('click', '.atlas-flash-alert', function () {
    clearTimeout(timer);
    if (!$flash.hasClass('is-hiding')) {
      dismissFlash();
    }
  });
});
