#! Package base:sysinternal
#! Floor bindings for native OS windows (`spec_pal_window_*`).
#! Only `base:sys:Window` is permitted to call these declarations.

Class is Window{
	replace [String] is namespace: ['base', 'sysinternal'];

	## Opens a native window with [title_cstr], [width]x[height], and optional decorations.
	## Bound to `spec_pal_window_open`.
	Function of Int is pal_window_open(Int is title_cstr, Int is width, Int is height, Int is decorated);

	## Opens a native window with [title_cstr], [width]x[height], optional decorations, and Vulkan mode.
	## Bound to `spec_pal_window_open_ex`.
	Function of Int is pal_window_open_ex(Int is title_cstr, Int is width, Int is height, Int is decorated, Int is use_vulkan);

	## Returns the native display handle (`wl_display*`, etc.).
	## Bound to `spec_pal_window_display_handle`.
	Function of Int is pal_window_display_handle(Int is handle);

	## Returns the native surface handle (`wl_surface*`, etc.).
	## Bound to `spec_pal_window_surface_handle`.
	Function of Int is pal_window_surface_handle(Int is handle);

	## Dispatches pending window events; returns `1` while open or `0` on close.
	## Bound to `spec_pal_window_poll`.
	Function of Int is pal_window_poll(Int is handle);

	## Dispatches pending window events waiting up to `timeout_ms`; returns `1` while open or `0` on close.
	## Bound to `spec_pal_window_poll_timeout`.
	Function of Int is pal_window_poll_timeout(Int is handle, Int is timeout_ms);

	## Returns the window display DPI (96 = 100%, 144 = 150%, 192 = 200%).
	## Bound to `spec_pal_window_dpi`.
	Function of Int is pal_window_dpi(Int is handle);

	## Returns the window content DPI scale factor in thousandths (`1000` = `1.0`).
	## Bound to `spec_pal_window_scale_milli`.
	Function of Int is pal_window_scale_milli(Int is handle);

	## Enables (`1`) or disables (`0`, default) physical EDID/raw monitor DPI mode.
	## Bound to `spec_pal_window_set_physical_dpi`.
	Function is pal_window_set_physical_dpi(Int is enabled);

	## Closes the native window and releases its resources.
	## Bound to `spec_pal_window_close`.
	Function of Int is pal_window_close(Int is handle);

	## Returns the C-string address of the last window error message.
	## Bound to `spec_pal_window_last_error`.
	Function of Int is pal_window_last_error();

	## Returns the next queued key code (`'w'`, `'a'`, `'s'`, `'d'`, `'q'`, `'e'`, `27`), or `0`.
	## Bound to `spec_pal_window_next_key`.
	Function of Int is pal_window_next_key(Int is handle);

	## Returns the current content width in pixels.
	## Bound to `spec_pal_window_width`.
	Function of Int is pal_window_width(Int is handle);

	## Returns the current content height in pixels.
	## Bound to `spec_pal_window_height`.
	Function of Int is pal_window_height(Int is handle);

	Function of Int is pal_window_pointer_x(Int is handle);
	Function of Int is pal_window_pointer_y(Int is handle);
	Function of Int is pal_window_poll_click(Int is handle);
	Function of Int is pal_window_click_x(Int is handle);
	Function of Int is pal_window_click_y(Int is handle);
	Function of Int is pal_window_poll_right_click(Int is handle);
	Function of Int is pal_window_right_click_x(Int is handle);
	Function of Int is pal_window_right_click_y(Int is handle);
	Function of Int is pal_window_poll_event(Int is handle, Int is out_5_i32_ptr);
	Function of Int is pal_window_poll_scroll_y(Int is handle);
	Function of Int is pal_window_poll_scroll_x(Int is handle);
	Function of Int is pal_window_pointer_down(Int is handle);
	Function of Int is pal_window_set_title(Int is handle, Int is title_cstr);
	Function of Int is pal_window_next_char(Int is handle);
	Function of Int is pal_window_mods(Int is handle);
	Function of Int is pal_window_set_cursor(Int is handle, Int is kind);
	Function of Int is pal_window_set_custom_cursor(Int is handle, Int is pixels_addr, Int is width, Int is height, Int is hot_x, Int is hot_y);
	Function of Int is pal_window_set_min_size(Int is handle, Int is min_w, Int is min_h);
	Function of Int is pal_window_set_app_id(Int is handle, Int is app_id_cstr);
	Function of Int is pal_window_set_icon(Int is handle, Int is pixels_addr, Int is width, Int is height);
	Function of Int is pal_window_set_clipboard(Int is handle, Int is text_cstr);
	Function of Int is pal_window_get_clipboard(Int is handle);
	Function of Int is pal_window_pop_dropped_file(Int is handle);
	Function of Int is pal_window_set_intercept_close(Int is handle, Int is enabled);
	Function of Int is pal_window_consume_close_request(Int is handle);
	Function of Int is pal_window_screen_width(Int is handle);
	Function of Int is pal_window_screen_height(Int is handle);
	Function of Int is pal_window_set_size(Int is handle, Int is width, Int is height);
	Function of Int is pal_window_center(Int is handle);
	Function of Int is pal_window_maximize(Int is handle);
	## Bound to `spec_pal_window_start_move`.
	Function of Int is pal_window_start_move(Int is handle);

	## Returns `1` when the host OS provides a native top-level menu bar (e.g. macOS).
	## Bound to `spec_pal_window_supports_os_menu_bar`.
	Function of Int is pal_window_supports_os_menu_bar();

	Function of Int is pal_window_menu_begin(Int is app_title_cstr);
	Function of Int is pal_window_menu_add_menu(Int is title_cstr);
	Function of Int is pal_window_menu_add_item(
		Int is parent_menu_handle,
		Int is item_uid,
		Int is label_cstr,
		Int is kind,
		Int is checked,
		Int is enabled,
		Int is icon_pixels_addr,
		Int is icon_w,
		Int is icon_h,
		Int is has_submenu
	);
	Function of Int is pal_window_menu_update_item(Int is item_uid, Int is label_cstr, Int is checked, Int is enabled);
	Function of Int is pal_window_menu_commit();
	Function of Int is pal_window_poll_menu_action();

	## Presents an ARGB8888 pixel buffer at [pixels_addr] to the window.
	## Bound to `spec_pal_window_present`.
	Function of Int is pal_window_present(Int is handle, Int is pixels_addr, Int is width, Int is height);
}
