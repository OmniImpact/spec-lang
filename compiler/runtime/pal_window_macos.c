#if defined(__APPLE__) && defined(__MACH__)
/* macOS uses pure-Spec MacOsWindowAbi (AppKit/QuartzCore/CoreGraphics/libobjc via DynLib).
 * On macOS, abort() stubs satisfy dead else-branches in the shared bootstrap/spec.ll
 * until Linux and Windows port WindowAbi. */
#include <stdlib.h>

static void spec_pal_window_dead_macos(void) { abort(); }

long long spec_pal_window_open(long long title_cstr, long long width, long long height, long long decorated) {
    (void)title_cstr; (void)width; (void)height; (void)decorated;
    spec_pal_window_dead_macos();
    return -1;
}
long long spec_pal_window_open_ex(long long title_cstr, long long width, long long height, long long decorated, long long use_vulkan) {
    (void)title_cstr; (void)width; (void)height; (void)decorated; (void)use_vulkan;
    spec_pal_window_dead_macos();
    return -1;
}
long long spec_pal_window_display_handle(long long handle) { (void)handle; spec_pal_window_dead_macos(); return 0; }
long long spec_pal_window_surface_handle(long long handle) { (void)handle; spec_pal_window_dead_macos(); return 0; }
long long spec_pal_window_dpi(long long handle) { (void)handle; spec_pal_window_dead_macos(); return 96; }
long long spec_pal_window_poll_timeout(long long handle, long long timeout_ms) { (void)handle; (void)timeout_ms; spec_pal_window_dead_macos(); return 0; }
long long spec_pal_window_poll(long long handle) { (void)handle; spec_pal_window_dead_macos(); return 0; }
long long spec_pal_window_close(long long handle) { (void)handle; spec_pal_window_dead_macos(); return 0; }
long long spec_pal_window_next_key(long long handle) { (void)handle; spec_pal_window_dead_macos(); return 0; }
long long spec_pal_window_next_char(long long handle) { (void)handle; spec_pal_window_dead_macos(); return 0; }
long long spec_pal_window_width(long long handle) { (void)handle; spec_pal_window_dead_macos(); return 0; }
long long spec_pal_window_height(long long handle) { (void)handle; spec_pal_window_dead_macos(); return 0; }
long long spec_pal_window_pointer_x(long long handle) { (void)handle; spec_pal_window_dead_macos(); return 0; }
long long spec_pal_window_pointer_y(long long handle) { (void)handle; spec_pal_window_dead_macos(); return 0; }
long long spec_pal_window_poll_click(long long handle) { (void)handle; spec_pal_window_dead_macos(); return 0; }
long long spec_pal_window_click_x(long long handle) { (void)handle; spec_pal_window_dead_macos(); return 0; }
long long spec_pal_window_click_y(long long handle) { (void)handle; spec_pal_window_dead_macos(); return 0; }
long long spec_pal_window_poll_right_click(long long handle) { (void)handle; spec_pal_window_dead_macos(); return 0; }
long long spec_pal_window_right_click_x(long long handle) { (void)handle; spec_pal_window_dead_macos(); return 0; }
long long spec_pal_window_right_click_y(long long handle) { (void)handle; spec_pal_window_dead_macos(); return 0; }
long long spec_pal_window_poll_event(long long handle, long long out_5_i32_ptr) { (void)handle; (void)out_5_i32_ptr; spec_pal_window_dead_macos(); return 0; }
long long spec_pal_window_poll_scroll_y(long long handle) { (void)handle; spec_pal_window_dead_macos(); return 0; }
long long spec_pal_window_poll_scroll_x(long long handle) { (void)handle; spec_pal_window_dead_macos(); return 0; }
long long spec_pal_window_pointer_down(long long handle) { (void)handle; spec_pal_window_dead_macos(); return 0; }
long long spec_pal_window_set_title(long long handle, long long title_cstr) { (void)handle; (void)title_cstr; spec_pal_window_dead_macos(); return 0; }
long long spec_pal_window_mods(long long handle) { (void)handle; spec_pal_window_dead_macos(); return 0; }
long long spec_pal_window_set_cursor(long long handle, long long kind) { (void)handle; (void)kind; spec_pal_window_dead_macos(); return 0; }
long long spec_pal_window_set_custom_cursor(long long handle, long long pixels_addr, long long width, long long height, long long hot_x, long long hot_y) {
    (void)handle; (void)pixels_addr; (void)width; (void)height; (void)hot_x; (void)hot_y;
    spec_pal_window_dead_macos();
    return 0;
}
long long spec_pal_window_set_min_size(long long handle, long long min_w, long long min_h) { (void)handle; (void)min_w; (void)min_h; spec_pal_window_dead_macos(); return 0; }
long long spec_pal_window_set_app_id(long long handle, long long app_id_cstr) { (void)handle; (void)app_id_cstr; spec_pal_window_dead_macos(); return 0; }
long long spec_pal_window_set_icon(long long handle, long long pixels_addr, long long width, long long height) { (void)handle; (void)pixels_addr; (void)width; (void)height; spec_pal_window_dead_macos(); return 0; }
long long spec_pal_window_set_clipboard(long long handle, long long text_cstr) { (void)handle; (void)text_cstr; spec_pal_window_dead_macos(); return 0; }
long long spec_pal_window_get_clipboard(long long handle) { (void)handle; spec_pal_window_dead_macos(); return 0; }
long long spec_pal_window_pop_dropped_file(long long handle) { (void)handle; spec_pal_window_dead_macos(); return 0; }
long long spec_pal_window_present(long long handle, long long pixels_addr, long long width, long long height) { (void)handle; (void)pixels_addr; (void)width; (void)height; spec_pal_window_dead_macos(); return 0; }
long long spec_pal_window_set_intercept_close(long long handle, long long enabled) { (void)handle; (void)enabled; spec_pal_window_dead_macos(); return 0; }
long long spec_pal_window_consume_close_request(long long handle) { (void)handle; spec_pal_window_dead_macos(); return 0; }
long long spec_pal_window_screen_width(long long handle) { (void)handle; spec_pal_window_dead_macos(); return 1920; }
long long spec_pal_window_screen_height(long long handle) { (void)handle; spec_pal_window_dead_macos(); return 1080; }
long long spec_pal_window_set_size(long long handle, long long width, long long height) { (void)handle; (void)width; (void)height; spec_pal_window_dead_macos(); return 0; }
long long spec_pal_window_center(long long handle) { (void)handle; spec_pal_window_dead_macos(); return 0; }
long long spec_pal_window_maximize(long long handle) { (void)handle; spec_pal_window_dead_macos(); return 0; }
long long spec_pal_window_start_move(long long handle) { (void)handle; spec_pal_window_dead_macos(); return 0; }
long long spec_pal_window_supports_os_menu_bar(void) { spec_pal_window_dead_macos(); return 0; }
long long spec_pal_window_menu_begin(long long app_title_cstr) { (void)app_title_cstr; spec_pal_window_dead_macos(); return 0; }
long long spec_pal_window_menu_add_menu(long long title_cstr) { (void)title_cstr; spec_pal_window_dead_macos(); return 0; }
long long spec_pal_window_menu_add_item(
    long long parent_menu_handle, long long item_uid, long long label_cstr, long long kind,
    long long checked, long long enabled, long long icon_pixels_addr, long long icon_w, long long icon_h, long long has_submenu
) {
    (void)parent_menu_handle; (void)item_uid; (void)label_cstr; (void)kind;
    (void)checked; (void)enabled; (void)icon_pixels_addr; (void)icon_w; (void)icon_h; (void)has_submenu;
    spec_pal_window_dead_macos();
    return 0;
}
long long spec_pal_window_menu_update_item(long long item_uid, long long label_cstr, long long checked, long long enabled) {
    (void)item_uid; (void)label_cstr; (void)checked; (void)enabled;
    spec_pal_window_dead_macos();
    return 0;
}
long long spec_pal_window_menu_commit(void) { spec_pal_window_dead_macos(); return 0; }
long long spec_pal_window_poll_menu_action(void) { spec_pal_window_dead_macos(); return 0; }

#endif
