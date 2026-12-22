static inline void _spec_set_win_error(const char* msg) {
    spec_os_set_error(-1, msg ? msg : "Window error");
}

static int _spec_physical_dpi_mode = 0;

void spec_pal_window_set_physical_dpi(long long enabled) {
#if defined(__APPLE__)
    (void)enabled;
    abort();
#else
    _spec_physical_dpi_mode = enabled ? 1 : 0;
#endif
}

#define SPEC_DROP_QUEUE_CAP 64

typedef struct SpecDropQueue {
    char* paths[SPEC_DROP_QUEUE_CAP];
    int head;
    int tail;
    char* last_popped;
} SpecDropQueue;

static void _spec_drop_queue_push(SpecDropQueue* q, const char* path) {
    if (!q || !path || !*path) return;
    int next = (q->tail + 1) % SPEC_DROP_QUEUE_CAP;
    if (next == q->head) {
        free(q->paths[q->head]);
        q->paths[q->head] = NULL;
        q->head = (q->head + 1) % SPEC_DROP_QUEUE_CAP;
    }
    size_t len = strlen(path);
    char* copy = (char*)malloc(len + 1);
    if (!copy) return;
    memcpy(copy, path, len + 1);
    q->paths[q->tail] = copy;
    q->tail = next;
}

static long long _spec_drop_queue_pop(SpecDropQueue* q) {
    if (!q || q->head == q->tail) return 0;
    free(q->last_popped);
    q->last_popped = q->paths[q->head];
    q->paths[q->head] = NULL;
    q->head = (q->head + 1) % SPEC_DROP_QUEUE_CAP;
    return q->last_popped ? (long long)(intptr_t)q->last_popped : 0;
}

static void _spec_drop_queue_free(SpecDropQueue* q) {
    if (!q) return;
    while (q->head != q->tail) {
        free(q->paths[q->head]);
        q->paths[q->head] = NULL;
        q->head = (q->head + 1) % SPEC_DROP_QUEUE_CAP;
    }
    free(q->last_popped);
    q->last_popped = NULL;
}

static int _spec_hex_val(char c) {
    if (c >= '0' && c <= '9') return c - '0';
    if (c >= 'a' && c <= 'f') return 10 + (c - 'a');
    if (c >= 'A' && c <= 'F') return 10 + (c - 'A');
    return -1;
}

static void _spec_push_uri_list(SpecDropQueue* q, const char* data, size_t len, void (*on_item)(void*), void* ctx) {
    if (!q || !data || len == 0) return;
    size_t i = 0;
    while (i < len) {
        size_t start = i;
        while (i < len && data[i] != '\n' && data[i] != '\r') i++;
        size_t line_len = i - start;
        while (i < len && (data[i] == '\n' || data[i] == '\r')) i++;
        if (line_len == 0 || data[start] == '#') continue;
        const char* line = data + start;
        const char* uri = NULL;
        size_t uri_len = 0;
        if (line_len > 7 && strncmp(line, "file://", 7) == 0) {
            uri = line + 7;
            uri_len = line_len - 7;
            if (uri_len > 9 && strncmp(uri, "localhost/", 10) == 0) {
                uri += 9;
                uri_len -= 9;
            }
        } else if (line[0] == '/') {
            uri = line;
            uri_len = line_len;
        }
        if (uri && uri_len > 0) {
            char* decoded = (char*)malloc(uri_len + 1);
            if (decoded) {
                size_t out = 0;
                for (size_t k = 0; k < uri_len; k++) {
                    if (uri[k] == '%' && k + 2 < uri_len) {
                        int h1 = _spec_hex_val(uri[k + 1]);
                        int h2 = _spec_hex_val(uri[k + 2]);
                        if (h1 >= 0 && h2 >= 0) {
                            decoded[out++] = (char)((h1 << 4) | h2);
                            k += 2;
                            continue;
                        }
                    }
                    decoded[out++] = uri[k];
                }
                decoded[out] = '\0';
                _spec_drop_queue_push(q, decoded);
                free(decoded);
                if (on_item) on_item(ctx);
            }
        }
    }
}


#if !defined(__linux__) && !defined(_WIN32) && !(defined(__APPLE__) && defined(__MACH__))

long long spec_pal_window_open(long long title_cstr, long long width, long long height, long long decorated) {
    (void)title_cstr; (void)width; (void)height; (void)decorated;
    _spec_set_win_error("Native windowing is currently implemented for Linux Wayland and Windows");
    return -1;
}

long long spec_pal_window_open_ex(long long title_cstr, long long width, long long height, long long decorated, long long use_vulkan) {
    (void)use_vulkan;
    return spec_pal_window_open(title_cstr, width, height, decorated);
}

long long spec_pal_window_display_handle(long long handle) {
    (void)handle;
    return 0;
}

long long spec_pal_window_surface_handle(long long handle) {
    (void)handle;
    return 0;
}

long long spec_pal_window_dpi(long long handle) {
    (void)handle;
    return 96;
}

long long spec_pal_window_poll_timeout(long long handle, long long timeout_ms) {
    (void)handle;
    (void)timeout_ms;
    return 0;
}

long long spec_pal_window_poll(long long handle) {
    (void)handle;
    return 0;
}

long long spec_pal_window_close(long long handle) {
    (void)handle;
    return 0;
}

long long spec_pal_window_next_key(long long handle) {
    (void)handle;
    return 0;
}

long long spec_pal_window_width(long long handle) {
    (void)handle;
    return 0;
}

long long spec_pal_window_height(long long handle) {
    (void)handle;
    return 0;
}

long long spec_pal_window_pointer_x(long long handle) { (void)handle; return 0; }
long long spec_pal_window_pointer_y(long long handle) { (void)handle; return 0; }
long long spec_pal_window_poll_click(long long handle) { (void)handle; return 0; }
long long spec_pal_window_click_x(long long handle) { (void)handle; return 0; }
long long spec_pal_window_click_y(long long handle) { (void)handle; return 0; }
long long spec_pal_window_poll_right_click(long long handle) { (void)handle; return 0; }
long long spec_pal_window_right_click_x(long long handle) { (void)handle; return 0; }
long long spec_pal_window_right_click_y(long long handle) { (void)handle; return 0; }
long long spec_pal_window_poll_event(long long handle, long long out_5_i32_ptr) { (void)handle; (void)out_5_i32_ptr; return 0; }
long long spec_pal_window_poll_scroll_y(long long handle) { (void)handle; return 0; }
long long spec_pal_window_poll_scroll_x(long long handle) { (void)handle; return 0; }
long long spec_pal_window_pointer_down(long long handle) { (void)handle; return 0; }
long long spec_pal_window_set_title(long long handle, long long title_cstr) { (void)handle; (void)title_cstr; return 0; }
long long spec_pal_window_next_char(long long handle) { (void)handle; return 0; }
long long spec_pal_window_mods(long long handle) { (void)handle; return 0; }
long long spec_pal_window_set_cursor(long long handle, long long kind) { (void)handle; (void)kind; return 0; }
long long spec_pal_window_set_custom_cursor(long long handle, long long pixels_addr, long long width, long long height, long long hot_x, long long hot_y) {
    (void)handle; (void)pixels_addr; (void)width; (void)height; (void)hot_x; (void)hot_y;
    return 0;
}
long long spec_pal_window_set_min_size(long long handle, long long min_w, long long min_h) { (void)handle; (void)min_w; (void)min_h; return 0; }
long long spec_pal_window_set_app_id(long long handle, long long app_id_cstr) { (void)handle; (void)app_id_cstr; return 0; }
long long spec_pal_window_set_icon(long long handle, long long pixels_addr, long long width, long long height) { (void)handle; (void)pixels_addr; (void)width; (void)height; return 0; }
long long spec_pal_window_set_clipboard(long long handle, long long text_cstr) { (void)handle; (void)text_cstr; return 0; }
long long spec_pal_window_get_clipboard(long long handle) { (void)handle; return 0; }
long long spec_pal_window_pop_dropped_file(long long handle) { (void)handle; return 0; }
long long spec_pal_window_set_intercept_close(long long handle, long long enabled) { (void)handle; (void)enabled; return 0; }
long long spec_pal_window_consume_close_request(long long handle) { (void)handle; return 0; }
long long spec_pal_window_screen_width(long long handle) { (void)handle; return 1920; }
long long spec_pal_window_screen_height(long long handle) { (void)handle; return 1080; }
long long spec_pal_window_set_size(long long handle, long long width, long long height) { (void)handle; (void)width; (void)height; return 0; }
long long spec_pal_window_center(long long handle) { (void)handle; return 0; }
long long spec_pal_window_maximize(long long handle) { (void)handle; return 0; }
long long spec_pal_window_start_move(long long handle) { (void)handle; return 0; }
long long spec_pal_window_supports_os_menu_bar(void) { return 0; }
long long spec_pal_window_menu_begin(long long app_title_cstr) { (void)app_title_cstr; return 0; }
long long spec_pal_window_menu_add_menu(long long title_cstr) { (void)title_cstr; return 0; }
long long spec_pal_window_menu_add_item(long long parent_menu_handle, long long item_uid, long long label_cstr, long long kind, long long checked, long long enabled, long long icon_pixels_addr, long long icon_w, long long icon_h, long long has_submenu) {
    (void)parent_menu_handle; (void)item_uid; (void)label_cstr; (void)kind; (void)checked; (void)enabled; (void)icon_pixels_addr; (void)icon_w; (void)icon_h; (void)has_submenu;
    return 0;
}
long long spec_pal_window_menu_update_item(long long item_uid, long long label_cstr, long long checked, long long enabled) {
    (void)item_uid; (void)label_cstr; (void)checked; (void)enabled;
    return 0;
}
long long spec_pal_window_menu_commit(void) { return 0; }
long long spec_pal_window_poll_menu_action(void) { return 0; }

long long spec_pal_window_present(long long handle, long long pixels_addr, long long width, long long height) {
    (void)handle; (void)pixels_addr; (void)width; (void)height;
    return 0;
}

#endif
