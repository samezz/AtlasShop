// some scripts

// jquery ready start
$(document).ready(function() {
	// jQuery code


    /* ///////////////////////////////////////

    THESE FOLLOWING SCRIPTS ONLY FOR BASIC USAGE, 
    For sliders, interactions and other

    */ ///////////////////////////////////////
    

	//////////////////////// Prevent closing from click inside account dropdown menu
    $(document).on('click', '.atlas-account-dropdown .dropdown-menu', function (e) {
      e.stopPropagation();
    });



    $('.js-check :radio').change(function () {
        var check_attr_name = $(this).attr('name');
        if ($(this).is(':checked')) {
            $('input[name='+ check_attr_name +']').closest('.js-check').removeClass('active');
            $(this).closest('.js-check').addClass('active');
           // item.find('.radio').find('span').text('Add');

        } else {
            item.removeClass('active');
            // item.find('.radio').find('span').text('Unselect');
        }
    });


    $('.js-check :checkbox').change(function () {
        var check_attr_name = $(this).attr('name');
        if ($(this).is(':checked')) {
            $(this).closest('.js-check').addClass('active');
           // item.find('.radio').find('span').text('Add');
        } else {
            $(this).closest('.js-check').removeClass('active');
            // item.find('.radio').find('span').text('Unselect');
        }
    });



	//////////////////////// Bootstrap tooltip
	if($('[data-toggle="tooltip"]').length>0) {  // check if element exists
		$('[data-toggle="tooltip"]').tooltip()
	} // end if

	//////////////////////// Auto-dismiss flash messages
	(function initAtlasFlashMessages() {
		var $wrap = $('.atlas-flash-wrap');
		if (!$wrap.length) {
			return;
		}
		var dismissMs = 5000;

		function dismissFlash() {
			$wrap.addClass('is-hiding');
			setTimeout(function () {
				$wrap.slideUp(280, function () {
					$wrap.remove();
				});
			}, 350);
		}

		var timer = setTimeout(dismissFlash, dismissMs);
		$wrap.on('click', '.atlas-flash-alert', function () {
			clearTimeout(timer);
			dismissFlash();
		});
	})();




    
}); 
// jquery end

