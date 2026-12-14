static __thread char _spec_last_win_err[256] = "";

static inline void _spec_set_win_error(const char* msg) {
    const char* m = msg ? msg : "Window error";
    snprintf(_spec_last_win_err, sizeof(_spec_last_win_err), "%s", m);
}

long long spec_pal_window_last_error(void) {
    return (long long)(intptr_t)_spec_last_win_err;
}

static int _spec_physical_dpi_mode = 0;

void spec_pal_window_set_physical_dpi(long long enabled) {
    _spec_physical_dpi_mode = enabled ? 1 : 0;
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

#if defined(__linux__)

/* Minimal Wayland + libdecor ABI declarations loaded dynamically via dlopen
 * so binaries without windowing have zero link-time dependencies. */
struct wl_display;
struct wl_registry;
struct wl_compositor;
struct wl_shm;
struct wl_shm_pool;
struct wl_buffer;
struct wl_surface;
struct wl_seat;
struct wl_keyboard;
struct wl_pointer;
struct wl_touch;
struct wl_data_device_manager;
struct wl_data_device;
struct wl_data_source;
struct wl_data_offer;
struct wl_proxy;
struct wl_interface;

struct spec_wl_message {
    const char* name;
    const char* signature;
    const struct wl_interface** types;
};

struct spec_wl_interface_def {
    const char* name;
    int version;
    int method_count;
    const struct spec_wl_message* methods;
    int event_count;
    const struct spec_wl_message* events;
};

struct libdecor;
struct libdecor_frame;
struct libdecor_state;
struct libdecor_configuration;

struct spec_wl_registry_listener {
    void (*global)(void* data, struct wl_registry* registry, uint32_t name, const char* interface, uint32_t version);
    void (*global_remove)(void* data, struct wl_registry* registry, uint32_t name);
};

struct spec_wl_seat_listener {
    void (*capabilities)(void* data, struct wl_seat* seat, uint32_t capabilities);
    void (*name)(void* data, struct wl_seat* seat, const char* name);
};

struct spec_wl_keyboard_listener {
    void (*keymap)(void* data, struct wl_keyboard* kb, uint32_t format, int32_t fd, uint32_t size);
    void (*enter)(void* data, struct wl_keyboard* kb, uint32_t serial, struct wl_surface* surface, void* keys);
    void (*leave)(void* data, struct wl_keyboard* kb, uint32_t serial, struct wl_surface* surface);
    void (*key)(void* data, struct wl_keyboard* kb, uint32_t serial, uint32_t time, uint32_t key, uint32_t state);
    void (*modifiers)(void* data, struct wl_keyboard* kb, uint32_t serial, uint32_t mods_depressed, uint32_t mods_latched, uint32_t mods_locked, uint32_t group);
    void (*repeat_info)(void* data, struct wl_keyboard* kb, int32_t rate, int32_t delay);
};

struct spec_wl_pointer_listener {
    void (*enter)(void* data, struct wl_pointer* ptr, uint32_t serial, struct wl_surface* surface, int32_t sx, int32_t sy);
    void (*leave)(void* data, struct wl_pointer* ptr, uint32_t serial, struct wl_surface* surface);
    void (*motion)(void* data, struct wl_pointer* ptr, uint32_t time, int32_t sx, int32_t sy);
    void (*button)(void* data, struct wl_pointer* ptr, uint32_t serial, uint32_t time, uint32_t button, uint32_t state);
    void (*axis)(void* data, struct wl_pointer* ptr, uint32_t time, uint32_t axis, int32_t value);
    void (*frame)(void* data, struct wl_pointer* ptr);
    void (*axis_source)(void* data, struct wl_pointer* ptr, uint32_t axis_source);
    void (*axis_stop)(void* data, struct wl_pointer* ptr, uint32_t time, uint32_t axis);
    void (*axis_discrete)(void* data, struct wl_pointer* ptr, uint32_t axis, int32_t discrete);
    void (*axis_value120)(void* data, struct wl_pointer* ptr, uint32_t axis, int32_t value120);
    void (*axis_relative_direction)(void* data, struct wl_pointer* ptr, uint32_t axis, uint32_t direction);
};

struct spec_wl_touch_listener {
    void (*down)(void* data, struct wl_touch* touch, uint32_t serial, uint32_t time, struct wl_surface* surface, int32_t id, int32_t sx, int32_t sy);
    void (*up)(void* data, struct wl_touch* touch, uint32_t serial, uint32_t time, int32_t id);
    void (*motion)(void* data, struct wl_touch* touch, uint32_t time, int32_t id, int32_t sx, int32_t sy);
    void (*frame)(void* data, struct wl_touch* touch);
    void (*cancel)(void* data, struct wl_touch* touch);
    void (*shape)(void* data, struct wl_touch* touch, int32_t id, int32_t major, int32_t minor);
    void (*orientation)(void* data, struct wl_touch* touch, int32_t id, int32_t orientation);
};

struct spec_wl_data_offer_listener {
    void (*offer)(void* data, struct wl_data_offer* offer, const char* mime_type);
    void (*source_actions)(void* data, struct wl_data_offer* offer, uint32_t source_actions);
    void (*action)(void* data, struct wl_data_offer* offer, uint32_t dnd_action);
};

struct spec_wl_data_source_listener {
    void (*target)(void* data, struct wl_data_source* source, const char* mime_type);
    void (*send)(void* data, struct wl_data_source* source, const char* mime_type, int32_t fd);
    void (*cancelled)(void* data, struct wl_data_source* source);
    void (*dnd_drop_performed)(void* data, struct wl_data_source* source);
    void (*dnd_finished)(void* data, struct wl_data_source* source);
    void (*action)(void* data, struct wl_data_source* source, uint32_t dnd_action);
};

struct spec_wl_data_device_listener {
    void (*data_offer)(void* data, struct wl_data_device* dev, struct wl_data_offer* id);
    void (*enter)(void* data, struct wl_data_device* dev, uint32_t serial, struct wl_surface* surface, int32_t x, int32_t y, struct wl_data_offer* id);
    void (*leave)(void* data, struct wl_data_device* dev);
    void (*motion)(void* data, struct wl_data_device* dev, uint32_t time, int32_t x, int32_t y);
    void (*drop)(void* data, struct wl_data_device* dev);
    void (*selection)(void* data, struct wl_data_device* dev, struct wl_data_offer* id);
};

struct spec_libdecor_interface {
    void (*error)(struct libdecor* context, int error, const char* message);
    void (*reserved0)(void);
    void (*reserved1)(void);
    void (*reserved2)(void);
    void (*reserved3)(void);
    void (*reserved4)(void);
    void (*reserved5)(void);
    void (*reserved6)(void);
    void (*reserved7)(void);
    void (*reserved8)(void);
    void (*reserved9)(void);
};

struct spec_libdecor_frame_interface {
    void (*configure)(struct libdecor_frame* frame, struct libdecor_configuration* configuration, void* user_data);
    void (*close)(struct libdecor_frame* frame, void* user_data);
    void (*commit)(struct libdecor_frame* frame, void* user_data);
    void (*dismiss_popup)(struct libdecor_frame* frame, const char* seat_name, void* user_data);
    void (*reserved0)(void);
    void (*reserved1)(void);
    void (*reserved2)(void);
    void (*reserved3)(void);
    void (*reserved4)(void);
    void (*reserved5)(void);
    void (*reserved6)(void);
    void (*reserved7)(void);
    void (*reserved8)(void);
    void (*reserved9)(void);
};

static void* _spec_wl_so = NULL;
static void* _spec_decor_so = NULL;
static void* _spec_xkb_so = NULL;

static void* (*_xkb_context_new)(int) = NULL;
static void (*_xkb_context_unref)(void*) = NULL;
static void* (*_xkb_keymap_new_from_string)(void*, const char*, int, int) = NULL;
static void (*_xkb_keymap_unref)(void*) = NULL;
static void* (*_xkb_state_new)(void*) = NULL;
static void (*_xkb_state_unref)(void*) = NULL;
static int (*_xkb_state_update_mask)(void*, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t) = NULL;
static uint32_t (*_xkb_state_key_get_one_sym)(void*, uint32_t) = NULL;
static int (*_xkb_state_key_get_utf8)(void*, uint32_t, char*, size_t) = NULL;
static int (*_xkb_state_mod_name_is_active)(void*, const char*, int) = NULL;

static struct wl_display* (*_wl_display_connect)(const char*) = NULL;
static void (*_wl_display_disconnect)(struct wl_display*) = NULL;
static int (*_wl_display_roundtrip)(struct wl_display*) = NULL;
static int (*_wl_display_flush)(struct wl_display*) = NULL;
static int (*_wl_display_dispatch_pending)(struct wl_display*) = NULL;
static int (*_wl_display_prepare_read)(struct wl_display*) = NULL;
static int (*_wl_display_read_events)(struct wl_display*) = NULL;
static void (*_wl_display_cancel_read)(struct wl_display*) = NULL;
static int (*_wl_display_get_fd)(struct wl_display*) = NULL;
static struct wl_proxy* (*_wl_proxy_marshal_flags)(struct wl_proxy*, uint32_t, const struct wl_interface*, uint32_t, uint32_t, ...) = NULL;
static int (*_wl_proxy_add_listener)(struct wl_proxy*, void (**)(void), void*) = NULL;
static void (*_wl_proxy_destroy)(struct wl_proxy*) = NULL;
static uint32_t (*_wl_proxy_get_version)(struct wl_proxy*) = NULL;

static const struct wl_interface* _wl_registry_iface = NULL;
static const struct wl_interface* _wl_compositor_iface = NULL;
static const struct wl_interface* _wl_shm_iface = NULL;
static const struct wl_interface* _wl_shm_pool_iface = NULL;
static const struct wl_interface* _wl_buffer_iface = NULL;
static const struct wl_interface* _wl_surface_iface = NULL;
static const struct wl_interface* _wl_seat_iface = NULL;
static const struct wl_interface* _wl_keyboard_iface = NULL;
static const struct wl_interface* _wl_pointer_iface = NULL;
static const struct wl_interface* _wl_touch_iface = NULL;
static const struct wl_interface* _wl_data_device_manager_iface = NULL;
static const struct wl_interface* _wl_data_device_iface = NULL;
static const struct wl_interface* _wl_data_source_iface = NULL;
static const struct wl_interface* _wl_data_offer_iface = NULL;
static const struct wl_interface* _wl_output_iface = NULL;

/* Minimal xdg-shell + xdg-decoration ABI interfaces (loaded zero-dep) */
static const struct wl_interface* _spec_xdg_surface_types[2] = { NULL, NULL };
static const struct wl_interface* _spec_xdg_toplevel_types[1] = { NULL };
static const struct wl_interface* _spec_zxdg_deco_types[2] = { NULL, NULL };
static const struct wl_interface* _spec_null_types[4] = { NULL, NULL, NULL, NULL };

static const struct spec_wl_message _spec_xdg_wm_base_reqs[] = {
    { "destroy", "", _spec_null_types },
    { "create_positioner", "n", _spec_null_types },
    { "get_xdg_surface", "no", _spec_xdg_surface_types },
    { "pong", "u", _spec_null_types }
};
static const struct spec_wl_message _spec_xdg_wm_base_evts[] = {
    { "ping", "u", _spec_null_types }
};
static const struct spec_wl_interface_def _spec_xdg_wm_base_iface_def = {
    "xdg_wm_base", 1, 4, _spec_xdg_wm_base_reqs, 1, _spec_xdg_wm_base_evts
};

static const struct spec_wl_message _spec_xdg_surface_reqs[] = {
    { "destroy", "", _spec_null_types },
    { "get_toplevel", "n", _spec_xdg_toplevel_types },
    { "get_popup", "n?oo", _spec_null_types },
    { "set_window_geometry", "iiii", _spec_null_types },
    { "ack_configure", "u", _spec_null_types }
};
static const struct spec_wl_message _spec_xdg_surface_evts[] = {
    { "configure", "u", _spec_null_types }
};
static const struct spec_wl_interface_def _spec_xdg_surface_iface_def = {
    "xdg_surface", 1, 5, _spec_xdg_surface_reqs, 1, _spec_xdg_surface_evts
};

static const struct spec_wl_message _spec_xdg_toplevel_reqs[] = {
    { "destroy", "", _spec_null_types },
    { "set_parent", "?o", _spec_null_types },
    { "set_title", "s", _spec_null_types },
    { "set_app_id", "s", _spec_null_types },
    { "show_window_menu", "ouii", _spec_null_types },
    { "move", "ou", _spec_null_types },
    { "resize", "ouu", _spec_null_types },
    { "set_max_size", "ii", _spec_null_types },
    { "set_min_size", "ii", _spec_null_types },
    { "set_maximized", "", _spec_null_types },
    { "unset_maximized", "", _spec_null_types },
    { "set_fullscreen", "?o", _spec_null_types },
    { "unset_fullscreen", "", _spec_null_types },
    { "set_minimized", "", _spec_null_types }
};
static const struct spec_wl_message _spec_xdg_toplevel_evts[] = {
    { "configure", "iia", _spec_null_types },
    { "close", "", _spec_null_types },
    { "configure_bounds", "ii", _spec_null_types },
    { "wm_capabilities", "a", _spec_null_types }
};
static const struct spec_wl_interface_def _spec_xdg_toplevel_iface_def = {
    "xdg_toplevel", 1, 14, _spec_xdg_toplevel_reqs, 4, _spec_xdg_toplevel_evts
};

static const struct spec_wl_message _spec_zxdg_deco_mgr_reqs[] = {
    { "destroy", "", _spec_null_types },
    { "get_toplevel_decoration", "no", _spec_zxdg_deco_types }
};
static const struct spec_wl_interface_def _spec_zxdg_deco_mgr_iface_def = {
    "zxdg_decoration_manager_v1", 1, 2, _spec_zxdg_deco_mgr_reqs, 0, NULL
};

static const struct spec_wl_message _spec_zxdg_deco_reqs[] = {
    { "destroy", "", _spec_null_types },
    { "set_mode", "u", _spec_null_types },
    { "unset_mode", "", _spec_null_types }
};
static const struct spec_wl_message _spec_zxdg_deco_evts[] = {
    { "configure", "u", _spec_null_types }
};
static const struct spec_wl_interface_def _spec_zxdg_deco_iface_def = {
    "zxdg_toplevel_decoration_v1", 1, 3, _spec_zxdg_deco_reqs, 1, _spec_zxdg_deco_evts
};

static const struct wl_interface* _spec_wp_cursor_dev_types[2] = { NULL, NULL };
static const struct spec_wl_message _spec_wp_cursor_mgr_reqs[] = {
    { "destroy", "", _spec_null_types },
    { "get_pointer", "no", _spec_wp_cursor_dev_types },
    { "get_tablet_tool_v2", "no", _spec_null_types }
};
static const struct spec_wl_interface_def _spec_wp_cursor_mgr_iface_def = {
    "wp_cursor_shape_manager_v1", 1, 3, _spec_wp_cursor_mgr_reqs, 0, NULL
};

static const struct wl_interface* _spec_xdg_icon_create_types[1] = { NULL };
static const struct wl_interface* _spec_xdg_icon_set_types[2] = { NULL, NULL };
static const struct wl_interface* _spec_xdg_icon_buf_types[2] = { NULL, NULL };
static const struct spec_wl_message _spec_xdg_icon_mgr_reqs[] = {
    { "destroy", "", _spec_null_types },
    { "create_icon", "n", _spec_xdg_icon_create_types },
    { "set_icon", "oo", _spec_xdg_icon_set_types }
};
static const struct spec_wl_message _spec_xdg_icon_mgr_evts[] = {
    { "icon_size", "i", _spec_null_types },
    { "done", "", _spec_null_types }
};
static const struct spec_wl_interface_def _spec_xdg_icon_mgr_iface_def = {
    "xdg_toplevel_icon_manager_v1", 1, 3, _spec_xdg_icon_mgr_reqs, 2, _spec_xdg_icon_mgr_evts
};
static const struct spec_wl_message _spec_xdg_icon_reqs[] = {
    { "destroy", "", _spec_null_types },
    { "set_name", "s", _spec_null_types },
    { "add_buffer", "oi", _spec_xdg_icon_buf_types }
};
static const struct spec_wl_interface_def _spec_xdg_icon_iface_def = {
    "xdg_toplevel_icon_v1", 1, 3, _spec_xdg_icon_reqs, 0, NULL
};
static const struct spec_wl_message _spec_wp_cursor_dev_reqs[] = {
    { "destroy", "", _spec_null_types },
    { "set_shape", "uu", _spec_null_types }
};
static const struct spec_wl_interface_def _spec_wp_cursor_dev_iface_def = {
    "wp_cursor_shape_device_v1", 1, 2, _spec_wp_cursor_dev_reqs, 0, NULL
};

static const struct wl_interface* _spec_wp_frac_get_types[2] = { NULL, NULL };
static const struct spec_wl_message _spec_wp_frac_mgr_reqs[] = {
    { "destroy", "", _spec_null_types },
    { "get_fractional_scale", "no", _spec_wp_frac_get_types }
};
static const struct spec_wl_interface_def _spec_wp_frac_mgr_iface_def = {
    "wp_fractional_scale_manager_v1", 1, 2, _spec_wp_frac_mgr_reqs, 0, NULL
};
static const struct spec_wl_message _spec_wp_frac_scale_reqs[] = {
    { "destroy", "", _spec_null_types }
};
static const struct spec_wl_message _spec_wp_frac_scale_evts[] = {
    { "preferred_scale", "u", _spec_null_types }
};
static const struct spec_wl_interface_def _spec_wp_frac_scale_iface_def = {
    "wp_fractional_scale_v1", 1, 1, _spec_wp_frac_scale_reqs, 1, _spec_wp_frac_scale_evts
};

static const struct wl_interface* _spec_wp_vp_surf_types[2] = { NULL, NULL };
static const struct wl_interface* _spec_zwp_pinch_types[2] = { NULL, NULL };
static const struct wl_interface* _spec_zwp_swipe_types[2] = { NULL, NULL };
static const struct wl_interface* _spec_zwp_hold_types[2] = { NULL, NULL };
static const struct spec_wl_message _spec_wp_viewporter_reqs[] = {
    { "destroy", "", _spec_null_types },
    { "get_viewport", "no", _spec_wp_vp_surf_types }
};
static const struct spec_wl_interface_def _spec_wp_viewporter_iface_def = {
    "wp_viewporter", 1, 2, _spec_wp_viewporter_reqs, 0, NULL
};
static const struct spec_wl_message _spec_wp_viewport_reqs[] = {
    { "destroy", "", _spec_null_types },
    { "set_source", "ffff", _spec_null_types },
    { "set_destination", "ii", _spec_null_types }
};
static const struct spec_wl_interface_def _spec_wp_viewport_iface_def = {
    "wp_viewport", 1, 3, _spec_wp_viewport_reqs, 0, NULL
};

struct spec_zwp_pinch_listener {
    void (*begin)(void* data, void* pinch, uint32_t serial, uint32_t time, struct wl_surface* surface, uint32_t fingers);
    void (*update)(void* data, void* pinch, uint32_t time, int32_t dx, int32_t dy, int32_t scale, int32_t rotation);
    void (*end)(void* data, void* pinch, uint32_t serial, uint32_t time, int32_t cancelled);
};
static const struct spec_wl_message _spec_zwp_gestures_reqs[] = {
    { "get_swipe_gesture", "no", _spec_zwp_swipe_types },
    { "get_pinch_gesture", "no", _spec_zwp_pinch_types },
    { "release", "", _spec_null_types },
    { "get_hold_gesture", "no", _spec_zwp_hold_types }
};
static const struct spec_wl_interface_def _spec_zwp_gestures_iface_def = {
    "zwp_pointer_gestures_v1", 3, 4, _spec_zwp_gestures_reqs, 0, NULL
};
static const struct spec_wl_message _spec_zwp_pinch_reqs[] = {
    { "destroy", "", _spec_null_types }
};
static const struct spec_wl_message _spec_zwp_pinch_evts[] = {
    { "begin", "uuou", _spec_null_types },
    { "update", "uffff", _spec_null_types },
    { "end", "uui", _spec_null_types }
};
static const struct spec_wl_interface_def _spec_zwp_pinch_iface_def = {
    "zwp_pointer_gesture_pinch_v1", 1, 1, _spec_zwp_pinch_reqs, 3, _spec_zwp_pinch_evts
};

static struct libdecor* (*_libdecor_new)(struct wl_display*, struct spec_libdecor_interface*) = NULL;
static void (*_libdecor_unref)(struct libdecor*) = NULL;
static struct libdecor_frame* (*_libdecor_decorate)(struct libdecor*, struct wl_surface*, struct spec_libdecor_frame_interface*, void*) = NULL;
static void (*_libdecor_frame_unref)(struct libdecor_frame*) = NULL;
static void (*_libdecor_frame_set_title)(struct libdecor_frame*, const char*) = NULL;
static void (*_libdecor_frame_set_app_id)(struct libdecor_frame*, const char*) = NULL;
static void (*_libdecor_frame_set_visibility)(struct libdecor_frame*, bool) = NULL;
static void (*_libdecor_frame_map)(struct libdecor_frame*) = NULL;
static void (*_libdecor_frame_commit)(struct libdecor_frame*, struct libdecor_state*, struct libdecor_configuration*) = NULL;
static void (*_libdecor_frame_move)(struct libdecor_frame*, struct wl_seat*, uint32_t) = NULL;
static void* (*_libdecor_frame_get_xdg_toplevel)(struct libdecor_frame*) = NULL;
static int (*_libdecor_dispatch)(struct libdecor*, int) = NULL;
static struct libdecor_state* (*_libdecor_state_new)(int, int) = NULL;
static void (*_libdecor_state_free)(struct libdecor_state*) = NULL;
static bool (*_libdecor_configuration_get_content_size)(struct libdecor_configuration*, struct libdecor_frame*, int*, int*) = NULL;

static bool _spec_win_init_libs(void) {
    if (_spec_wl_so) return true;
    _spec_wl_so = dlopen("libwayland-client.so.0", RTLD_LAZY | RTLD_LOCAL);
    if (!_spec_wl_so) {
        _spec_set_win_error("Failed to load libwayland-client.so.0");
        return false;
    }

    _wl_display_connect = dlsym(_spec_wl_so, "wl_display_connect");
    _wl_display_disconnect = dlsym(_spec_wl_so, "wl_display_disconnect");
    _wl_display_roundtrip = dlsym(_spec_wl_so, "wl_display_roundtrip");
    _wl_display_flush = dlsym(_spec_wl_so, "wl_display_flush");
    _wl_display_dispatch_pending = dlsym(_spec_wl_so, "wl_display_dispatch_pending");
    _wl_display_prepare_read = dlsym(_spec_wl_so, "wl_display_prepare_read");
    _wl_display_read_events = dlsym(_spec_wl_so, "wl_display_read_events");
    _wl_display_cancel_read = dlsym(_spec_wl_so, "wl_display_cancel_read");
    _wl_display_get_fd = dlsym(_spec_wl_so, "wl_display_get_fd");
    _wl_proxy_marshal_flags = dlsym(_spec_wl_so, "wl_proxy_marshal_flags");
    _wl_proxy_add_listener = dlsym(_spec_wl_so, "wl_proxy_add_listener");
    _wl_proxy_destroy = dlsym(_spec_wl_so, "wl_proxy_destroy");
    _wl_proxy_get_version = dlsym(_spec_wl_so, "wl_proxy_get_version");

    _wl_registry_iface = (const struct wl_interface*)dlsym(_spec_wl_so, "wl_registry_interface");
    _wl_compositor_iface = (const struct wl_interface*)dlsym(_spec_wl_so, "wl_compositor_interface");
    _wl_shm_iface = (const struct wl_interface*)dlsym(_spec_wl_so, "wl_shm_interface");
    _wl_shm_pool_iface = (const struct wl_interface*)dlsym(_spec_wl_so, "wl_shm_pool_interface");
    _wl_buffer_iface = (const struct wl_interface*)dlsym(_spec_wl_so, "wl_buffer_interface");
    _wl_surface_iface = (const struct wl_interface*)dlsym(_spec_wl_so, "wl_surface_interface");
    _wl_seat_iface = (const struct wl_interface*)dlsym(_spec_wl_so, "wl_seat_interface");
    _wl_keyboard_iface = (const struct wl_interface*)dlsym(_spec_wl_so, "wl_keyboard_interface");
    _wl_pointer_iface = (const struct wl_interface*)dlsym(_spec_wl_so, "wl_pointer_interface");
    _wl_touch_iface = (const struct wl_interface*)dlsym(_spec_wl_so, "wl_touch_interface");
    _wl_data_device_manager_iface = (const struct wl_interface*)dlsym(_spec_wl_so, "wl_data_device_manager_interface");
    _wl_data_device_iface = (const struct wl_interface*)dlsym(_spec_wl_so, "wl_data_device_interface");
    _wl_data_source_iface = (const struct wl_interface*)dlsym(_spec_wl_so, "wl_data_source_interface");
    _wl_data_offer_iface = (const struct wl_interface*)dlsym(_spec_wl_so, "wl_data_offer_interface");
    _wl_output_iface = (const struct wl_interface*)dlsym(_spec_wl_so, "wl_output_interface");

    _spec_xdg_surface_types[0] = (const struct wl_interface*)&_spec_xdg_surface_iface_def;
    _spec_xdg_surface_types[1] = _wl_surface_iface;
    _spec_xdg_toplevel_types[0] = (const struct wl_interface*)&_spec_xdg_toplevel_iface_def;
    _spec_zxdg_deco_types[0] = (const struct wl_interface*)&_spec_zxdg_deco_iface_def;
    _spec_zxdg_deco_types[1] = (const struct wl_interface*)&_spec_xdg_toplevel_iface_def;
    _spec_wp_cursor_dev_types[0] = (const struct wl_interface*)&_spec_wp_cursor_dev_iface_def;
    _spec_wp_cursor_dev_types[1] = _wl_pointer_iface;
    _spec_xdg_icon_create_types[0] = (const struct wl_interface*)&_spec_xdg_icon_iface_def;
    _spec_xdg_icon_set_types[0] = (const struct wl_interface*)&_spec_xdg_toplevel_iface_def;
    _spec_xdg_icon_set_types[1] = (const struct wl_interface*)&_spec_xdg_icon_iface_def;
    _spec_xdg_icon_buf_types[0] = _wl_buffer_iface;
    _spec_zwp_pinch_types[0] = (const struct wl_interface*)&_spec_zwp_pinch_iface_def;
    _spec_zwp_pinch_types[1] = _wl_pointer_iface;

    if (!_spec_xkb_so) {
        _spec_xkb_so = dlopen("libxkbcommon.so.0", RTLD_LAZY | RTLD_LOCAL);
        if (_spec_xkb_so) {
            _xkb_context_new = dlsym(_spec_xkb_so, "xkb_context_new");
            _xkb_context_unref = dlsym(_spec_xkb_so, "xkb_context_unref");
            _xkb_keymap_new_from_string = dlsym(_spec_xkb_so, "xkb_keymap_new_from_string");
            _xkb_keymap_unref = dlsym(_spec_xkb_so, "xkb_keymap_unref");
            _xkb_state_new = dlsym(_spec_xkb_so, "xkb_state_new");
            _xkb_state_unref = dlsym(_spec_xkb_so, "xkb_state_unref");
            _xkb_state_update_mask = dlsym(_spec_xkb_so, "xkb_state_update_mask");
            _xkb_state_key_get_one_sym = dlsym(_spec_xkb_so, "xkb_state_key_get_one_sym");
            _xkb_state_key_get_utf8 = dlsym(_spec_xkb_so, "xkb_state_key_get_utf8");
            _xkb_state_mod_name_is_active = dlsym(_spec_xkb_so, "xkb_state_mod_name_is_active");
        }
    }

    if (!_wl_display_connect || !_wl_proxy_marshal_flags || !_wl_surface_iface) {
        _spec_set_win_error("Missing required Wayland symbols");
        return false;
    }
    return true;
}

static bool _spec_win_init_libdecor(void) {
    if (_spec_decor_so) return true;
    _spec_decor_so = dlopen("libdecor-0.so.0", RTLD_LAZY | RTLD_LOCAL);
    if (!_spec_decor_so) {
        _spec_set_win_error("Failed to load libdecor-0.so.0");
        return false;
    }
    _libdecor_new = dlsym(_spec_decor_so, "libdecor_new");
    _libdecor_unref = dlsym(_spec_decor_so, "libdecor_unref");
    _libdecor_decorate = dlsym(_spec_decor_so, "libdecor_decorate");
    _libdecor_frame_unref = dlsym(_spec_decor_so, "libdecor_frame_unref");
    _libdecor_frame_set_title = dlsym(_spec_decor_so, "libdecor_frame_set_title");
    _libdecor_frame_set_app_id = dlsym(_spec_decor_so, "libdecor_frame_set_app_id");
    _libdecor_frame_set_visibility = dlsym(_spec_decor_so, "libdecor_frame_set_visibility");
    _libdecor_frame_map = dlsym(_spec_decor_so, "libdecor_frame_map");
    _libdecor_frame_commit = dlsym(_spec_decor_so, "libdecor_frame_commit");
    _libdecor_frame_move = dlsym(_spec_decor_so, "libdecor_frame_move");
    _libdecor_frame_get_xdg_toplevel = dlsym(_spec_decor_so, "libdecor_frame_get_xdg_toplevel");
    _libdecor_dispatch = dlsym(_spec_decor_so, "libdecor_dispatch");
    _libdecor_state_new = dlsym(_spec_decor_so, "libdecor_state_new");
    _libdecor_state_free = dlsym(_spec_decor_so, "libdecor_state_free");
    _libdecor_configuration_get_content_size = dlsym(_spec_decor_so, "libdecor_configuration_get_content_size");
    if (!_libdecor_new || !_libdecor_decorate || !_libdecor_dispatch || !_libdecor_state_new) {
        _spec_set_win_error("Missing required libdecor symbols");
        return false;
    }
    return true;
}

typedef struct SpecInputEvent {
    int32_t kind;
    int32_t a;
    int32_t b;
    int32_t c;
    int32_t d;
} SpecInputEvent;

typedef struct SpecWaylandWindow {
    bool in_use;
    bool configured;
    bool should_close;
    bool intercept_close;
    bool close_requested;
    bool use_vulkan;
    bool use_xdg;
    bool has_compositor_size;
    long long req_w;
    long long req_h;
    int width;
    int height;
    int logical_w;
    int logical_h;
    int pending_w;
    int pending_h;
    int requested_w;
    int requested_h;
    int requested_guard;
    int output_scale;
    int output_phys_w_mm;
    int output_mode_w;
    int output_mode_h;
    void* active_output;
    struct SpecWaylandOutput** outputs;
    int outputs_len;
    int outputs_cap;
    int fractional_scale_120;
    int surface_pref_scale;
    void* frac_mgr;
    void* frac_scale;
    void* viewporter;
    void* viewport;
    struct wl_display* display;
    struct wl_registry* registry;
    struct wl_compositor* compositor;
    struct wl_shm* shm;
    struct wl_surface* surface;
    void* xdg_wm_base;
    void* xdg_surface;
    void* xdg_toplevel;
    void* decor_mgr;
    void* xdg_decoration;
    void* icon_mgr;
    struct wl_seat* seat;
    struct wl_keyboard* keyboard;
    struct wl_pointer* pointer;
    struct wl_touch* touch;
    void* pointer_gestures;
    void* pinch_gesture;
    bool pointer_on_surface;
    bool touch_on_surface;
    bool pinch_on_surface;
    double pinch_dx_rem;
    double pinch_dy_rem;
    SpecInputEvent* ev_queue;
    int ev_head;
    int ev_tail;
    int ev_cap;
    int pointer_x;
    int pointer_y;
    bool has_click;
    bool has_right_click;
    bool pointer_down;
    int click_x;
    int click_y;
    int right_click_x;
    int right_click_y;
    int scroll_x;
    int scroll_y;
    uint32_t seat_version;
    int axis_source;
    bool axis_has_v[2];
    double axis_pending_v[2];
    bool axis_has_disc[2];
    int32_t axis_pending_disc[2];
    bool axis_has_v120[2];
    int32_t axis_pending_v120[2];
    double scroll_rem_x;
    double scroll_rem_y;
    int32_t wheel_rem_120[2];
    uint32_t last_ptr_serial;
    uint32_t last_input_serial;
    struct wl_data_device_manager* data_mgr;
    struct wl_data_device* data_device;
    struct wl_data_source* data_source;
    struct wl_data_offer* current_offer;
    struct wl_data_offer* pending_offer;
    struct wl_data_offer* dnd_offer;
    bool pending_has_utf8;
    bool pending_has_plain;
    bool pending_has_uri_list;
    bool offer_has_utf8;
    bool offer_has_plain;
    bool dnd_has_uri_list;
    uint32_t dnd_serial;
    int dnd_x;
    int dnd_y;
    SpecDropQueue drop_q;
    char* clipboard_out;
    char* clipboard_in;
    void* cursor_mgr;
    void* cursor_dev;
    struct wl_surface* custom_cursor_surface;
    struct wl_buffer* custom_cursor_buf;
    void* xkb_ctx;
    void* xkb_keymap;
    void* xkb_state;
    int mods;
    int* char_queue;
    size_t char_len;
    size_t char_cap;
    struct wl_shm_pool* shm_pool;
    struct wl_buffer* buffer;
    void* shm_data;
    size_t shm_size;
    int shm_fd;
    int* key_queue;
    size_t key_len;
    size_t key_cap;
    struct libdecor* decor;
    struct libdecor_frame* frame;
} SpecWaylandWindow;

static SpecWaylandWindow** _spec_windows = NULL;
static size_t _spec_windows_cap = 0;

static long long _spec_alloc_window_slot(SpecWaylandWindow* win) {
    for (size_t i = 0; i < _spec_windows_cap; i++) {
        if (!_spec_windows[i]) {
            _spec_windows[i] = win;
            return (long long)(i + 1);
        }
    }
    size_t new_cap = _spec_windows_cap == 0 ? 8 : _spec_windows_cap * 2;
    SpecWaylandWindow** next = (SpecWaylandWindow**)realloc(_spec_windows, new_cap * sizeof(SpecWaylandWindow*));
    if (!next) return -1;
    for (size_t i = _spec_windows_cap; i < new_cap; i++) next[i] = NULL;
    _spec_windows = next;
    size_t idx = _spec_windows_cap;
    _spec_windows_cap = new_cap;
    _spec_windows[idx] = win;
    return (long long)(idx + 1);
}

static SpecWaylandWindow* _spec_get_window(long long handle) {
    if (handle <= 0) return NULL;
    size_t idx = (size_t)(handle - 1);
    if (idx >= _spec_windows_cap) return NULL;
    return _spec_windows[idx];
}

static void _spec_push_key(SpecWaylandWindow* w, int code) {
    if (!w || code <= 0) return;
    if (w->key_len >= w->key_cap) {
        size_t new_cap = w->key_cap == 0 ? 16 : w->key_cap * 2;
        int* next = (int*)realloc(w->key_queue, new_cap * sizeof(int));
        if (!next) return;
        w->key_queue = next;
        w->key_cap = new_cap;
    }
    w->key_queue[w->key_len++] = code;
}

static int _spec_evdev_to_ascii(uint32_t key) {
    switch (key) {
        case 1: return 27;     /* KEY_ESC */
        case 14: return 8;     /* KEY_BACKSPACE */
        case 15: return 9;     /* KEY_TAB */
        case 28: return 13;    /* KEY_ENTER */
        case 102: return 1005; /* KEY_HOME */
        case 103: return 1001; /* KEY_UP */
        case 104: return 1007; /* KEY_PAGEUP */
        case 105: return 1003; /* KEY_LEFT */
        case 106: return 1004; /* KEY_RIGHT */
        case 107: return 1006; /* KEY_END */
        case 108: return 1002; /* KEY_DOWN */
        case 109: return 1008; /* KEY_PAGEDOWN */
        case 111: return 127;  /* KEY_DELETE */
        case 16: return 'q';
        case 17: return 'w';
        case 18: return 'e';
        case 30: return 'a';
        case 31: return 's';
        case 32: return 'd';
        default: return 0;
    }
}

static void _spec_push_char(SpecWaylandWindow* w, int cp) {
    if (!w || cp <= 0) return;
    if (w->char_len >= w->char_cap) {
        size_t new_cap = w->char_cap == 0 ? 16 : w->char_cap * 2;
        int* next = (int*)realloc(w->char_queue, new_cap * sizeof(int));
        if (!next) return;
        w->char_queue = next;
        w->char_cap = new_cap;
    }
    w->char_queue[w->char_len++] = cp;
}

static void _spec_push_event(SpecWaylandWindow* w, int32_t kind, int32_t a, int32_t b, int32_t c, int32_t d) {
    if (!w) return;
    if (!w->ev_queue) {
        w->ev_cap = 64;
        w->ev_queue = (SpecInputEvent*)malloc(sizeof(SpecInputEvent) * (size_t)w->ev_cap);
        if (!w->ev_queue) return;
        w->ev_head = 0;
        w->ev_tail = 0;
    }
    int count = (w->ev_tail - w->ev_head + w->ev_cap) % w->ev_cap;
    if (count + 1 >= w->ev_cap) {
        int new_cap = w->ev_cap * 2;
        SpecInputEvent* next = (SpecInputEvent*)malloc(sizeof(SpecInputEvent) * (size_t)new_cap);
        if (!next) return;
        for (int i = 0; i < count; i++) {
            next[i] = w->ev_queue[(w->ev_head + i) % w->ev_cap];
        }
        free(w->ev_queue);
        w->ev_queue = next;
        w->ev_cap = new_cap;
        w->ev_head = 0;
        w->ev_tail = count;
    }
    w->ev_queue[w->ev_tail].kind = kind;
    w->ev_queue[w->ev_tail].a = a;
    w->ev_queue[w->ev_tail].b = b;
    w->ev_queue[w->ev_tail].c = c;
    w->ev_queue[w->ev_tail].d = d;
    w->ev_tail = (w->ev_tail + 1) % w->ev_cap;
}

static void _spec_kb_keymap(void* data, struct wl_keyboard* kb, uint32_t fmt, int32_t fd, uint32_t sz) {
    (void)kb;
    SpecWaylandWindow* w = (SpecWaylandWindow*)data;
    if (w && fmt == 1 /* WL_KEYBOARD_KEYMAP_FORMAT_XKB_V1 */ && fd >= 0 && sz > 0 &&
        _xkb_context_new && _xkb_keymap_new_from_string && _xkb_state_new) {
        char* map_str = (char*)mmap(NULL, (size_t)sz, PROT_READ, MAP_PRIVATE, fd, 0);
        if (map_str != MAP_FAILED) {
            if (w->xkb_state && _xkb_state_unref) { _xkb_state_unref(w->xkb_state); w->xkb_state = NULL; }
            if (w->xkb_keymap && _xkb_keymap_unref) { _xkb_keymap_unref(w->xkb_keymap); w->xkb_keymap = NULL; }
            if (!w->xkb_ctx) w->xkb_ctx = _xkb_context_new(0);
            if (w->xkb_ctx) {
                w->xkb_keymap = _xkb_keymap_new_from_string(w->xkb_ctx, map_str, 1, 0);
                if (w->xkb_keymap) w->xkb_state = _xkb_state_new(w->xkb_keymap);
            }
            munmap(map_str, (size_t)sz);
        }
    }
    if (fd >= 0) close(fd);
}
static void _spec_kb_enter(void* data, struct wl_keyboard* kb, uint32_t serial, struct wl_surface* s, void* keys) {
    (void)kb; (void)keys;
    SpecWaylandWindow* w = (SpecWaylandWindow*)data;
    if (w) {
        w->last_input_serial = serial;
        if (s == w->surface) _spec_push_event(w, 11, 1, 0, 0, 0);
    }
}
static void _spec_kb_leave(void* data, struct wl_keyboard* kb, uint32_t serial, struct wl_surface* s) {
    (void)kb; (void)serial;
    SpecWaylandWindow* w = (SpecWaylandWindow*)data;
    if (w && s == w->surface) _spec_push_event(w, 11, 0, 0, 0, 0);
}
static void _spec_kb_key(void* data, struct wl_keyboard* kb, uint32_t serial, uint32_t time, uint32_t key, uint32_t state) {
    (void)kb; (void)time;
    SpecWaylandWindow* w = (SpecWaylandWindow*)data;
    if (!w) return;
    w->last_input_serial = serial;
    if (state == 1 || state == 2) {
        int nav = _spec_evdev_to_ascii(key);
        if (w->xkb_state && _xkb_state_key_get_one_sym && _xkb_state_key_get_utf8) {
            uint32_t xkb_code = key + 8U;
            uint32_t sym = _xkb_state_key_get_one_sym(w->xkb_state, xkb_code);
            if (sym == 0xff1b) nav = 27;       /* XKB_KEY_Escape */
            else if (sym == 0xff0d) nav = 13;  /* XKB_KEY_Return */
            else if (sym == 0xff08) nav = 8;   /* XKB_KEY_BackSpace */
            else if (sym == 0xff09) nav = 9;   /* XKB_KEY_Tab */
            else if (sym == 0xffff) nav = 127; /* XKB_KEY_Delete */
            else if (sym == 0xff52) nav = 1001;/* Up */
            else if (sym == 0xff54) nav = 1002;/* Down */
            else if (sym == 0xff51) nav = 1003;/* Left */
            else if (sym == 0xff53) nav = 1004;/* Right */
            else if (sym == 0xff50) nav = 1005;/* Home */
            else if (sym == 0xff57) nav = 1006;/* End */
            else if (sym == 0xff55) nav = 1007;/* Page_Up */
            else if (sym == 0xff56) nav = 1008;/* Page_Down */
            else if (sym >= 32 && sym < 127) nav = (int)sym;

            char ubuf[16];
            int ulen = _xkb_state_key_get_utf8(w->xkb_state, xkb_code, ubuf, sizeof(ubuf));
            if (ulen > 0 && !(w->mods & 2) && (unsigned char)ubuf[0] >= 32 && (unsigned char)ubuf[0] != 127) {
                uint32_t cp = (unsigned char)ubuf[0];
                if (ulen >= 2 && (cp & 0xE0) == 0xC0) cp = ((cp & 0x1F) << 6) | ((unsigned char)ubuf[1] & 0x3F);
                else if (ulen >= 3 && (cp & 0xF0) == 0xE0) cp = ((cp & 0x0F) << 12) | (((unsigned char)ubuf[1] & 0x3F) << 6) | ((unsigned char)ubuf[2] & 0x3F);
                else if (ulen >= 4 && (cp & 0xF8) == 0xF0) cp = ((cp & 0x07) << 18) | (((unsigned char)ubuf[1] & 0x3F) << 12) | (((unsigned char)ubuf[2] & 0x3F) << 6) | ((unsigned char)ubuf[3] & 0x3F);
                _spec_push_char(w, (int)cp);
                _spec_push_event(w, 5, (int32_t)cp, (int32_t)w->mods, 0, 0);
            }
        }
        if (nav > 0) {
            _spec_push_key(w, nav);
            _spec_push_event(w, 4, (int32_t)nav, (int32_t)state, (int32_t)w->mods, 0);
        }
    } else if (state == 0) {
        int nav = _spec_evdev_to_ascii(key);
        if (w->xkb_state && _xkb_state_key_get_one_sym) {
            uint32_t sym = _xkb_state_key_get_one_sym(w->xkb_state, key + 8U);
            if (sym >= 32 && sym < 127) nav = (int)sym;
        }
        if (nav > 0) _spec_push_event(w, 4, (int32_t)nav, 0, (int32_t)w->mods, 0);
    }
}
static void _spec_kb_mods(void* data, struct wl_keyboard* kb, uint32_t serial, uint32_t d, uint32_t l, uint32_t lo, uint32_t g) {
    (void)kb; (void)serial;
    SpecWaylandWindow* w = (SpecWaylandWindow*)data;
    if (!w || !w->xkb_state || !_xkb_state_update_mask) return;
    _xkb_state_update_mask(w->xkb_state, d, l, lo, 0, 0, g);
    if (_xkb_state_mod_name_is_active) {
        int m = 0;
        if (_xkb_state_mod_name_is_active(w->xkb_state, "Shift", 3) > 0) m |= 1;
        if (_xkb_state_mod_name_is_active(w->xkb_state, "Control", 3) > 0) m |= 2;
        if (_xkb_state_mod_name_is_active(w->xkb_state, "Mod1", 3) > 0) m |= 4;
        if (_xkb_state_mod_name_is_active(w->xkb_state, "Mod4", 3) > 0) m |= 8;
        w->mods = m;
    }
}
static void _spec_kb_repeat(void* data, struct wl_keyboard* kb, int32_t rate, int32_t delay) {
    (void)data; (void)kb; (void)rate; (void)delay;
}

static const struct spec_wl_keyboard_listener _spec_kb_listener = {
    _spec_kb_keymap,
    _spec_kb_enter,
    _spec_kb_leave,
    _spec_kb_key,
    _spec_kb_mods,
    _spec_kb_repeat
};

static long long _spec_effective_scale_milli(SpecWaylandWindow* w) {
    if (!w) return 1000;
    if (w->fractional_scale_120 > 0) {
        return ((long long)w->fractional_scale_120 * 1000LL + 60LL) / 120LL;
    }
    if (w->surface_pref_scale > 0) {
        return (long long)w->surface_pref_scale * 1000LL;
    }
    if (w->output_scale > 1) return (long long)w->output_scale * 1000LL;
    return 1000;
}

static long long _spec_effective_dpi(SpecWaylandWindow* w) {
    double base_dpi = 0.0;
    if (_spec_physical_dpi_mode && w && w->output_phys_w_mm > 0 && w->output_mode_w > 0) {
        double dpi = ((double)w->output_mode_w * 25.4) / (double)w->output_phys_w_mm;
        if (dpi > 0.0) {
            base_dpi = dpi;
        }
    }
    if (base_dpi <= 0.0) {
        base_dpi = 96.0;
        long long sm = _spec_effective_scale_milli(w);
        if (sm > 0) {
            base_dpi *= (double)sm / 1000.0;
        }
    }
    const char* env = getenv("SPEC_UI_SCALE");
    if (!env || !*env) env = getenv("GDK_SCALE");
    if (!env || !*env) env = getenv("QT_SCALE_FACTOR");
    if (env && *env) {
        double v = atof(env);
        if (v > 0.25 && v < 8.0) {
            base_dpi *= v;
        }
    }
    return (long long)(base_dpi + 0.5);
}

static inline int _spec_scale_fixed(SpecWaylandWindow* w, int32_t fixed_val) {
    long long sm = _spec_effective_scale_milli(w);
    double v = ((double)fixed_val / 256.0) * ((double)sm / 1000.0);
    return (int)(v >= 0.0 ? (v + 0.5) : (v - 0.5));
}

static void _spec_ptr_enter(void* data, struct wl_pointer* ptr, uint32_t serial, struct wl_surface* surface, int32_t sx, int32_t sy) {
    (void)ptr; (void)serial;
    SpecWaylandWindow* w = (SpecWaylandWindow*)data;
    if (w && surface == w->surface) {
        w->pointer_on_surface = true;
        w->last_ptr_serial = serial;
        w->pointer_x = _spec_scale_fixed(w, sx);
        w->pointer_y = _spec_scale_fixed(w, sy);
        _spec_push_event(w, 10, 1, w->pointer_x, w->pointer_y, 0);
    } else if (w) {
        w->pointer_on_surface = false;
    }
}
static void _spec_ptr_leave(void* data, struct wl_pointer* ptr, uint32_t serial, struct wl_surface* surface) {
    (void)ptr; (void)serial;
    SpecWaylandWindow* w = (SpecWaylandWindow*)data;
    if (w && surface == w->surface) {
        w->pointer_on_surface = false;
        _spec_push_event(w, 10, 0, w->pointer_x, w->pointer_y, 0);
    }
}
static void _spec_ptr_motion(void* data, struct wl_pointer* ptr, uint32_t time, int32_t sx, int32_t sy) {
    (void)ptr; (void)time;
    SpecWaylandWindow* w = (SpecWaylandWindow*)data;
    if (w && w->pointer_on_surface) {
        w->pointer_x = _spec_scale_fixed(w, sx);
        w->pointer_y = _spec_scale_fixed(w, sy);
        _spec_push_event(w, 1, w->pointer_x, w->pointer_y, 0, 0);
    }
}
static void _spec_ptr_button(void* data, struct wl_pointer* ptr, uint32_t serial, uint32_t time, uint32_t button, uint32_t state) {
    (void)ptr; (void)time;
    SpecWaylandWindow* w = (SpecWaylandWindow*)data;
    if (!w) return;
    w->last_input_serial = serial;
    if (w->pointer_on_surface || state == 0U) {
        _spec_push_event(w, 2, (int32_t)button, (int32_t)state, w->pointer_x, w->pointer_y);
    }
    if (button == 0x110U /* BTN_LEFT */) {
        if (state == 1U /* PRESSED */ && w->pointer_on_surface) {
            w->pointer_down = true;
            w->has_click = true;
            w->click_x = w->pointer_x;
            w->click_y = w->pointer_y;
        } else if (state == 0U /* RELEASED */) {
            w->pointer_down = false;
        }
    } else if (button == 0x111U /* BTN_RIGHT */ && state == 1U /* PRESSED */ && w->pointer_on_surface) {
        w->has_right_click = true;
        w->right_click_x = w->pointer_x;
        w->right_click_y = w->pointer_y;
    }
}
static void _spec_flush_axis_frame(SpecWaylandWindow* w) {
    if (!w) return;
    if (w->pinch_on_surface) {
        w->scroll_rem_x = 0.0;
        w->scroll_rem_y = 0.0;
        for (uint32_t a = 0; a < 2; a++) {
            w->axis_has_v[a] = false;
            w->axis_pending_v[a] = 0.0;
            w->axis_has_disc[a] = false;
            w->axis_pending_disc[a] = 0;
            w->axis_has_v120[a] = false;
            w->axis_pending_v120[a] = 0;
        }
        w->axis_source = -1;
        return;
    }
    double sf = (double)_spec_effective_scale_milli(w) / 1000.0;
    if (sf <= 0.0) sf = 1.0;
    for (uint32_t a = 0; a < 2; a++) {
        if (!w->axis_has_v[a] && !w->axis_has_disc[a] && !w->axis_has_v120[a]) continue;
        if (w->pointer_on_surface) {
            uint32_t eff_axis = a;
            if (eff_axis == 0 && (w->mods & 1)) eff_axis = 1;
            bool is_touchpad = (w->axis_source == 1 /* FINGER */ || w->axis_source == 2 /* CONTINUOUS */);
            bool is_wheel = !is_touchpad && (w->axis_source == 0 /* WHEEL */ || w->axis_source == 3 /* WHEEL_TILT */ || w->axis_has_disc[a] || w->axis_has_v120[a]);
            int32_t out_delta = 0;
            int32_t out_precise = 0;
            if (is_wheel && w->axis_has_v120[a]) {
                w->wheel_rem_120[a] += w->axis_pending_v120[a];
                out_delta = w->wheel_rem_120[a] / 60;
                w->wheel_rem_120[a] -= out_delta * 60;
                out_precise = 0;
            } else if (is_wheel && w->axis_has_disc[a]) {
                out_delta = w->axis_pending_disc[a] * 2;
                out_precise = 0;
            } else if (w->axis_has_v[a]) {
                double scaled = w->axis_pending_v[a] * sf;
                if (eff_axis == 0) {
                    w->scroll_rem_y += scaled;
                    out_delta = (int32_t)w->scroll_rem_y;
                    w->scroll_rem_y -= (double)out_delta;
                } else {
                    w->scroll_rem_x += scaled;
                    out_delta = (int32_t)w->scroll_rem_x;
                    w->scroll_rem_x -= (double)out_delta;
                }
                out_precise = 1;
            }
            if (out_delta != 0) {
                _spec_push_event(w, 3, (int32_t)eff_axis, out_delta, out_precise, 0);
                if (eff_axis == 0) w->scroll_y += out_delta;
                else w->scroll_x += out_delta;
            }
        }
        w->axis_has_v[a] = false;
        w->axis_pending_v[a] = 0.0;
        w->axis_has_disc[a] = false;
        w->axis_pending_disc[a] = 0;
        w->axis_has_v120[a] = false;
        w->axis_pending_v120[a] = 0;
    }
    w->axis_source = -1;
}
static void _spec_ptr_axis(void* d, struct wl_pointer* p, uint32_t t, uint32_t a, int32_t v) {
    (void)p; (void)t;
    SpecWaylandWindow* w = (SpecWaylandWindow*)d;
    if (w && a < 2) {
        w->axis_has_v[a] = true;
        w->axis_pending_v[a] += (double)v / 256.0;
        if (w->seat_version < 5) {
            _spec_flush_axis_frame(w);
        }
    }
}
static void _spec_ptr_frame(void* d, struct wl_pointer* p) {
    (void)p;
    _spec_flush_axis_frame((SpecWaylandWindow*)d);
}
static void _spec_ptr_axis_src(void* d, struct wl_pointer* p, uint32_t s) {
    (void)p;
    SpecWaylandWindow* w = (SpecWaylandWindow*)d;
    if (w) w->axis_source = (int)s;
}
static void _spec_ptr_axis_stop(void* d, struct wl_pointer* p, uint32_t t, uint32_t a) {
    (void)p; (void)t;
    SpecWaylandWindow* w = (SpecWaylandWindow*)d;
    if (!w) return;
    if (a == 0) {
        w->scroll_rem_y = 0.0;
        w->wheel_rem_120[0] = 0;
    } else if (a == 1) {
        w->scroll_rem_x = 0.0;
        w->wheel_rem_120[1] = 0;
    }
}
static void _spec_ptr_axis_disc(void* d, struct wl_pointer* p, uint32_t a, int32_t di) {
    (void)p;
    SpecWaylandWindow* w = (SpecWaylandWindow*)d;
    if (w && a < 2) {
        w->axis_has_disc[a] = true;
        w->axis_pending_disc[a] += di;
    }
}
static void _spec_ptr_axis_v120(void* d, struct wl_pointer* p, uint32_t a, int32_t v) {
    (void)p;
    SpecWaylandWindow* w = (SpecWaylandWindow*)d;
    if (w && a < 2) {
        w->axis_has_v120[a] = true;
        w->axis_pending_v120[a] += v;
    }
}
static void _spec_ptr_axis_rel(void* d, struct wl_pointer* p, uint32_t a, uint32_t dir) { (void)d;(void)p;(void)a;(void)dir; }

static const struct spec_wl_pointer_listener _spec_ptr_listener = {
    _spec_ptr_enter,
    _spec_ptr_leave,
    _spec_ptr_motion,
    _spec_ptr_button,
    _spec_ptr_axis,
    _spec_ptr_frame,
    _spec_ptr_axis_src,
    _spec_ptr_axis_stop,
    _spec_ptr_axis_disc,
    _spec_ptr_axis_v120,
    _spec_ptr_axis_rel
};

static void _spec_touch_down(void* data, struct wl_touch* touch, uint32_t serial, uint32_t time, struct wl_surface* surface, int32_t id, int32_t sx, int32_t sy) {
    (void)touch; (void)time;
    SpecWaylandWindow* w = (SpecWaylandWindow*)data;
    if (w) {
        w->last_input_serial = serial;
        if (surface == w->surface) {
            w->touch_on_surface = true;
            _spec_push_event(w, 6, id, _spec_scale_fixed(w, sx), _spec_scale_fixed(w, sy), 0);
        }
    }
}
static void _spec_touch_up(void* data, struct wl_touch* touch, uint32_t serial, uint32_t time, int32_t id) {
    (void)touch; (void)serial; (void)time;
    SpecWaylandWindow* w = (SpecWaylandWindow*)data;
    if (w && w->touch_on_surface) {
        _spec_push_event(w, 7, id, 0, 0, 0);
    }
}
static void _spec_touch_motion(void* data, struct wl_touch* touch, uint32_t time, int32_t id, int32_t sx, int32_t sy) {
    (void)touch; (void)time;
    SpecWaylandWindow* w = (SpecWaylandWindow*)data;
    if (w && w->touch_on_surface) {
        _spec_push_event(w, 8, id, _spec_scale_fixed(w, sx), _spec_scale_fixed(w, sy), 0);
    }
}
static void _spec_touch_frame(void* data, struct wl_touch* touch) { (void)data; (void)touch; }
static void _spec_touch_cancel(void* data, struct wl_touch* touch) {
    (void)touch;
    SpecWaylandWindow* w = (SpecWaylandWindow*)data;
    if (w) {
        w->touch_on_surface = false;
        _spec_push_event(w, 9, 0, 0, 0, 0);
    }
}
static void _spec_touch_shape(void* data, struct wl_touch* touch, int32_t id, int32_t maj, int32_t min) { (void)data; (void)touch; (void)id; (void)maj; (void)min; }
static void _spec_touch_orientation(void* data, struct wl_touch* touch, int32_t id, int32_t ori) { (void)data; (void)touch; (void)id; (void)ori; }

static const struct spec_wl_touch_listener _spec_touch_listener = {
    _spec_touch_down,
    _spec_touch_up,
    _spec_touch_motion,
    _spec_touch_frame,
    _spec_touch_cancel,
    _spec_touch_shape,
    _spec_touch_orientation
};

static void _spec_pinch_begin(void* data, void* pinch, uint32_t serial, uint32_t time, struct wl_surface* surface, uint32_t fingers) {
    (void)pinch; (void)time;
    SpecWaylandWindow* w = (SpecWaylandWindow*)data;
    if (w) {
        w->last_input_serial = serial;
        if (surface == w->surface) {
            w->pinch_on_surface = true;
            w->pinch_dx_rem = 0.0;
            w->pinch_dy_rem = 0.0;
            _spec_push_event(w, 12, 0, 1000, (int)fingers, 0);
        }
    }
}
static void _spec_pinch_update(void* data, void* pinch, uint32_t time, int32_t dx_f, int32_t dy_f, int32_t scale_f, int32_t rot_f) {
    (void)pinch; (void)time; (void)rot_f;
    SpecWaylandWindow* w = (SpecWaylandWindow*)data;
    if (w && w->pinch_on_surface) {
        double scale = (double)scale_f / 256.0;
        int scale_permille = (int)(scale * 1000.0 + (scale >= 0.0 ? 0.5 : -0.5));
        double sf = (double)_spec_effective_scale_milli(w) / 1000.0;
        if (sf <= 0.0) sf = 1.0;
        double fdx = ((double)dx_f / 256.0) * sf + w->pinch_dx_rem;
        double fdy = ((double)dy_f / 256.0) * sf + w->pinch_dy_rem;
        int dx = (int)fdx;
        int dy = (int)fdy;
        w->pinch_dx_rem = fdx - (double)dx;
        w->pinch_dy_rem = fdy - (double)dy;
        _spec_push_event(w, 12, 1, scale_permille, dx, dy);
    }
}
static void _spec_pinch_end(void* data, void* pinch, uint32_t serial, uint32_t time, int32_t cancelled) {
    (void)pinch; (void)serial; (void)time;
    SpecWaylandWindow* w = (SpecWaylandWindow*)data;
    if (w && w->pinch_on_surface) {
        w->pinch_on_surface = false;
        w->pinch_dx_rem = 0.0;
        w->pinch_dy_rem = 0.0;
        _spec_push_event(w, 12, 2, 1000, cancelled, 0);
    }
}
static const struct spec_zwp_pinch_listener _spec_pinch_listener = {
    _spec_pinch_begin,
    _spec_pinch_update,
    _spec_pinch_end
};
static void _spec_ensure_pinch_gesture(SpecWaylandWindow* w) {
    if (!w || !w->pointer_gestures || !w->pointer || w->pinch_gesture) return;
    w->pinch_gesture = _wl_proxy_marshal_flags(
        (struct wl_proxy*)w->pointer_gestures, 1 /* GET_PINCH_GESTURE */,
        (const struct wl_interface*)&_spec_zwp_pinch_iface_def, 1, 0,
        NULL, w->pointer);
    if (w->pinch_gesture) {
        _wl_proxy_add_listener((struct wl_proxy*)w->pinch_gesture, (void (**)(void))&_spec_pinch_listener, w);
    }
}

static void _spec_seat_caps(void* data, struct wl_seat* seat, uint32_t caps) {
    SpecWaylandWindow* w = (SpecWaylandWindow*)data;
    if ((caps & 1u /* WL_SEAT_CAPABILITY_POINTER */) && !w->pointer && _wl_pointer_iface) {
        uint32_t sv = _wl_proxy_get_version((struct wl_proxy*)seat);
        w->pointer = (struct wl_pointer*)_wl_proxy_marshal_flags(
            (struct wl_proxy*)seat, 0 /* WL_SEAT_GET_POINTER */, _wl_pointer_iface, sv, 0, NULL);
        if (w->pointer) {
            _wl_proxy_add_listener((struct wl_proxy*)w->pointer, (void (**)(void))&_spec_ptr_listener, w);
            _spec_ensure_pinch_gesture(w);
        }
    }
    if ((caps & 2u /* WL_SEAT_CAPABILITY_KEYBOARD */) && !w->keyboard && _wl_keyboard_iface) {
        uint32_t sv = _wl_proxy_get_version((struct wl_proxy*)seat);
        w->keyboard = (struct wl_keyboard*)_wl_proxy_marshal_flags(
            (struct wl_proxy*)seat, 1 /* WL_SEAT_GET_KEYBOARD */, _wl_keyboard_iface, sv, 0, NULL);
        if (w->keyboard) {
            _wl_proxy_add_listener((struct wl_proxy*)w->keyboard, (void (**)(void))&_spec_kb_listener, w);
        }
    }
    if ((caps & 4u /* WL_SEAT_CAPABILITY_TOUCH */) && !w->touch && _wl_touch_iface) {
        uint32_t sv = _wl_proxy_get_version((struct wl_proxy*)seat);
        w->touch = (struct wl_touch*)_wl_proxy_marshal_flags(
            (struct wl_proxy*)seat, 2 /* WL_SEAT_GET_TOUCH */, _wl_touch_iface, sv, 0, NULL);
        if (w->touch) {
            _wl_proxy_add_listener((struct wl_proxy*)w->touch, (void (**)(void))&_spec_touch_listener, w);
        }
    }
}

static void _spec_seat_name(void* data, struct wl_seat* seat, const char* name) {
    (void)data; (void)seat; (void)name;
}

static const struct spec_wl_seat_listener _spec_seat_listener = {
    _spec_seat_caps,
    _spec_seat_name
};

static void _spec_data_offer_offer(void* data, struct wl_data_offer* offer, const char* mime_type) {
    SpecWaylandWindow* w = (SpecWaylandWindow*)data;
    if (!w || !mime_type) return;
    if (offer == w->pending_offer) {
        if (strcmp(mime_type, "text/plain;charset=utf-8") == 0) w->pending_has_utf8 = true;
        else if (strcmp(mime_type, "text/plain") == 0 || strcmp(mime_type, "UTF8_STRING") == 0) w->pending_has_plain = true;
        else if (strcmp(mime_type, "text/uri-list") == 0) w->pending_has_uri_list = true;
    } else if (offer == w->dnd_offer) {
        if (strcmp(mime_type, "text/uri-list") == 0) w->dnd_has_uri_list = true;
    }
}
static void _spec_data_offer_source_actions(void* d, struct wl_data_offer* o, uint32_t a) { (void)d;(void)o;(void)a; }
static void _spec_data_offer_action(void* d, struct wl_data_offer* o, uint32_t a) { (void)d;(void)o;(void)a; }
static const struct spec_wl_data_offer_listener _spec_data_offer_listener = {
    _spec_data_offer_offer,
    _spec_data_offer_source_actions,
    _spec_data_offer_action
};

static void _spec_wl_on_drop_item(void* ctx) {
    SpecWaylandWindow* w = (SpecWaylandWindow*)ctx;
    if (w) _spec_push_event(w, 13, w->dnd_x, w->dnd_y, 0, 0);
}

static void _spec_data_dev_offer(void* data, struct wl_data_device* dev, struct wl_data_offer* id) {
    (void)dev;
    SpecWaylandWindow* w = (SpecWaylandWindow*)data;
    if (!w || !id) return;
    if (w->pending_offer && w->pending_offer != w->current_offer && w->pending_offer != w->dnd_offer) {
        _wl_proxy_destroy((struct wl_proxy*)w->pending_offer);
    }
    w->pending_offer = id;
    w->pending_has_utf8 = false;
    w->pending_has_plain = false;
    w->pending_has_uri_list = false;
    _wl_proxy_add_listener((struct wl_proxy*)id, (void (**)(void))&_spec_data_offer_listener, w);
}
static void _spec_data_dev_enter(void* d, struct wl_data_device* dev, uint32_t s, struct wl_surface* sf, int32_t x, int32_t y, struct wl_data_offer* id) {
    (void)dev; (void)sf;
    SpecWaylandWindow* w = (SpecWaylandWindow*)d;
    if (!w) {
        if (id) _wl_proxy_destroy((struct wl_proxy*)id);
        return;
    }
    if (w->dnd_offer && w->dnd_offer != id) {
        _wl_proxy_destroy((struct wl_proxy*)w->dnd_offer);
    }
    w->dnd_offer = id;
    w->dnd_serial = s;
    w->dnd_x = _spec_scale_fixed(w, x);
    w->dnd_y = _spec_scale_fixed(w, y);
    if (id && id == w->pending_offer) {
        w->dnd_has_uri_list = w->pending_has_uri_list;
        w->pending_offer = NULL;
    } else {
        w->dnd_has_uri_list = false;
    }
    if (id) {
        uint32_t ov = _wl_proxy_get_version((struct wl_proxy*)id);
        const char* mime = w->dnd_has_uri_list ? "text/uri-list" : "text/uri-list";
        _wl_proxy_marshal_flags((struct wl_proxy*)id, 0 /* ACCEPT */, NULL, ov, 0, s, mime);
        if (ov >= 3) {
            _wl_proxy_marshal_flags((struct wl_proxy*)id, 4 /* SET_ACTIONS */, NULL, ov, 0, 7u, 1u);
        }
    }
}
static void _spec_data_dev_leave(void* d, struct wl_data_device* dev) {
    (void)dev;
    SpecWaylandWindow* w = (SpecWaylandWindow*)d;
    if (w && w->dnd_offer) {
        _wl_proxy_destroy((struct wl_proxy*)w->dnd_offer);
        w->dnd_offer = NULL;
        w->dnd_has_uri_list = false;
    }
}
static void _spec_data_dev_motion(void* d, struct wl_data_device* dev, uint32_t t, int32_t x, int32_t y) {
    (void)dev; (void)t;
    SpecWaylandWindow* w = (SpecWaylandWindow*)d;
    if (!w) return;
    w->dnd_x = _spec_scale_fixed(w, x);
    w->dnd_y = _spec_scale_fixed(w, y);
    if (w->dnd_offer) {
        uint32_t ov = _wl_proxy_get_version((struct wl_proxy*)w->dnd_offer);
        _wl_proxy_marshal_flags((struct wl_proxy*)w->dnd_offer, 0 /* ACCEPT */, NULL, ov, 0, w->dnd_serial, "text/uri-list");
    }
}
static void _spec_data_dev_drop(void* d, struct wl_data_device* dev) {
    (void)dev;
    SpecWaylandWindow* w = (SpecWaylandWindow*)d;
    if (!w || !w->dnd_offer) return;
    int fds[2];
    if (pipe(fds) == 0) {
        uint32_t ov = _wl_proxy_get_version((struct wl_proxy*)w->dnd_offer);
        _wl_proxy_marshal_flags((struct wl_proxy*)w->dnd_offer, 1 /* RECEIVE */, NULL, ov, 0, "text/uri-list", fds[1]);
        close(fds[1]);
        _wl_display_flush(w->display);
        size_t cap = 512;
        size_t len = 0;
        char* buf = (char*)malloc(cap);
        if (buf) {
            for (;;) {
                if (len + 1 >= cap) {
                    size_t next_cap = cap * 2;
                    char* nb = (char*)realloc(buf, next_cap);
                    if (!nb) break;
                    buf = nb;
                    cap = next_cap;
                }
                ssize_t n = read(fds[0], buf + len, cap - 1 - len);
                if (n <= 0) break;
                len += (size_t)n;
            }
            buf[len] = '\0';
            _spec_push_uri_list(&w->drop_q, buf, len, _spec_wl_on_drop_item, w);
            free(buf);
        }
        close(fds[0]);
        if (ov >= 3) {
            _wl_proxy_marshal_flags((struct wl_proxy*)w->dnd_offer, 3 /* FINISH */, NULL, ov, 0);
        }
    }
    _wl_proxy_destroy((struct wl_proxy*)w->dnd_offer);
    w->dnd_offer = NULL;
    w->dnd_has_uri_list = false;
}
static void _spec_data_dev_selection(void* data, struct wl_data_device* dev, struct wl_data_offer* id) {
    (void)dev;
    SpecWaylandWindow* w = (SpecWaylandWindow*)data;
    if (!w) return;
    if (w->current_offer && w->current_offer != id) {
        _wl_proxy_destroy((struct wl_proxy*)w->current_offer);
    }
    w->current_offer = id;
    if (id && id == w->pending_offer) {
        w->offer_has_utf8 = w->pending_has_utf8;
        w->offer_has_plain = w->pending_has_plain;
        w->pending_offer = NULL;
    } else {
        w->offer_has_utf8 = false;
        w->offer_has_plain = false;
    }
}
static const struct spec_wl_data_device_listener _spec_data_device_listener = {
    _spec_data_dev_offer,
    _spec_data_dev_enter,
    _spec_data_dev_leave,
    _spec_data_dev_motion,
    _spec_data_dev_drop,
    _spec_data_dev_selection
};

static void _spec_data_source_target(void* d, struct wl_data_source* s, const char* m) { (void)d;(void)s;(void)m; }
static void _spec_data_source_send(void* data, struct wl_data_source* source, const char* mime_type, int32_t fd) {
    (void)source; (void)mime_type;
    SpecWaylandWindow* w = (SpecWaylandWindow*)data;
    if (w && w->clipboard_out && fd >= 0) {
        size_t len = strlen(w->clipboard_out);
        size_t off = 0;
        while (off < len) {
            ssize_t n = write(fd, w->clipboard_out + off, len - off);
            if (n <= 0) break;
            off += (size_t)n;
        }
    }
    if (fd >= 0) close(fd);
}
static void _spec_data_source_cancelled(void* data, struct wl_data_source* source) {
    SpecWaylandWindow* w = (SpecWaylandWindow*)data;
    if (w && w->data_source == source) w->data_source = NULL;
    if (source) _wl_proxy_destroy((struct wl_proxy*)source);
}
static void _spec_data_source_dnd_drop(void* d, struct wl_data_source* s) { (void)d;(void)s; }
static void _spec_data_source_dnd_fin(void* d, struct wl_data_source* s) { (void)d;(void)s; }
static void _spec_data_source_action(void* d, struct wl_data_source* s, uint32_t a) { (void)d;(void)s;(void)a; }
static const struct spec_wl_data_source_listener _spec_data_source_listener = {
    _spec_data_source_target,
    _spec_data_source_send,
    _spec_data_source_cancelled,
    _spec_data_source_dnd_drop,
    _spec_data_source_dnd_fin,
    _spec_data_source_action
};

static void _spec_ensure_data_device(SpecWaylandWindow* w) {
    if (!w || w->data_device || !w->data_mgr || !w->seat || !_wl_data_device_iface) return;
    uint32_t v = _wl_proxy_get_version((struct wl_proxy*)w->data_mgr);
    w->data_device = (struct wl_data_device*)_wl_proxy_marshal_flags(
        (struct wl_proxy*)w->data_mgr, 1 /* GET_DATA_DEVICE */, _wl_data_device_iface, v, 0,
        NULL, w->seat);
    if (w->data_device) {
        _wl_proxy_add_listener((struct wl_proxy*)w->data_device, (void (**)(void))&_spec_data_device_listener, w);
    }
}

struct spec_wl_output_listener {
    void (*geometry)(void* data, void* output, int32_t x, int32_t y, int32_t phys_w, int32_t phys_h, int32_t subpixel, const char* make, const char* model, int32_t transform);
    void (*mode)(void* data, void* output, uint32_t flags, int32_t width, int32_t height, int32_t refresh);
    void (*done)(void* data, void* output);
    void (*scale)(void* data, void* output, int32_t factor);
};

static void _spec_sync_buffer_scale_and_size(SpecWaylandWindow* w);

typedef struct SpecWaylandOutput {
    SpecWaylandWindow* win;
    void* wl_output;
    uint32_t name;
    int phys_w_mm;
    int mode_w;
    int mode_h;
    int scale;
} SpecWaylandOutput;

static void _spec_sync_active_output(SpecWaylandWindow* w) {
    if (!w) return;
    SpecWaylandOutput* chosen = NULL;
    if (w->active_output) {
        for (int i = 0; i < w->outputs_len; i++) {
            if (w->outputs[i] && w->outputs[i]->wl_output == w->active_output) {
                chosen = w->outputs[i];
                break;
            }
        }
    }
    if (!chosen) {
        for (int i = 0; i < w->outputs_len; i++) {
            if (w->outputs[i] && (w->outputs[i]->mode_w > 0 || w->outputs[i]->phys_w_mm > 0)) {
                chosen = w->outputs[i];
                break;
            }
        }
    }
    if (chosen) {
        if (chosen->phys_w_mm > 0) w->output_phys_w_mm = chosen->phys_w_mm;
        if (chosen->mode_w > 0) w->output_mode_w = chosen->mode_w;
        if (chosen->mode_h > 0) w->output_mode_h = chosen->mode_h;
        w->output_scale = chosen->scale > 0 ? chosen->scale : 1;
    }
}

static void _spec_output_geometry(void* data, void* output, int32_t x, int32_t y, int32_t phys_w, int32_t phys_h, int32_t subpixel, const char* make, const char* model, int32_t transform) {
    (void)output; (void)x; (void)y; (void)phys_h; (void)subpixel; (void)make; (void)model; (void)transform;
    SpecWaylandOutput* o = (SpecWaylandOutput*)data;
    if (o && phys_w > 0) {
        o->phys_w_mm = phys_w;
        _spec_sync_active_output(o->win);
    }
}

static void _spec_output_mode(void* data, void* output, uint32_t flags, int32_t width, int32_t height, int32_t refresh) {
    (void)output; (void)refresh;
    SpecWaylandOutput* o = (SpecWaylandOutput*)data;
    if (o && (flags & 1)) {
        if (width > 0) o->mode_w = width;
        if (height > 0) o->mode_h = height;
        _spec_sync_active_output(o->win);
    }
}

static void _spec_output_done(void* data, void* output) {
    (void)data; (void)output;
}

static void _spec_output_scale(void* data, void* output, int32_t factor) {
    (void)output;
    SpecWaylandOutput* o = (SpecWaylandOutput*)data;
    if (o && factor > 0) {
        o->scale = factor;
        _spec_sync_active_output(o->win);
        if (o->win && o->win->configured && o->wl_output == o->win->active_output) {
            _spec_sync_buffer_scale_and_size(o->win);
        }
    }
}

static const struct spec_wl_output_listener _spec_output_listener = {
    _spec_output_geometry,
    _spec_output_mode,
    _spec_output_done,
    _spec_output_scale
};

static void _spec_surf_enter(void* data, void* surf, void* out) {
    (void)surf;
    SpecWaylandWindow* w = (SpecWaylandWindow*)data;
    if (w && out) {
        w->active_output = out;
        _spec_sync_active_output(w);
        if (w->configured) _spec_sync_buffer_scale_and_size(w);
    }
}
static void _spec_surf_leave(void* data, void* surf, void* out) {
    (void)surf;
    SpecWaylandWindow* w = (SpecWaylandWindow*)data;
    if (w && w->active_output == out) {
        w->active_output = NULL;
    }
}
static void _spec_surf_pref_scale(void* data, void* surf, int32_t factor) {
    (void)surf;
    SpecWaylandWindow* w = (SpecWaylandWindow*)data;
    if (w && factor > 0 && w->surface_pref_scale != factor) {
        w->surface_pref_scale = factor;
        if (w->configured) _spec_sync_buffer_scale_and_size(w);
    }
}
static void _spec_surf_pref_transform(void* d, void* surf, uint32_t t) { (void)d; (void)surf; (void)t; }
static const struct {
    void (*enter)(void*, void*, void*);
    void (*leave)(void*, void*, void*);
    void (*preferred_buffer_scale)(void*, void*, int32_t);
    void (*preferred_buffer_transform)(void*, void*, uint32_t);
} _spec_wl_surface_listener = {
    _spec_surf_enter,
    _spec_surf_leave,
    _spec_surf_pref_scale,
    _spec_surf_pref_transform
};

static void _spec_frac_pref_scale(void* data, void* fs, uint32_t scale_120) {
    (void)fs;
    SpecWaylandWindow* w = (SpecWaylandWindow*)data;
    if (w && scale_120 > 0 && w->fractional_scale_120 != (int)scale_120) {
        w->fractional_scale_120 = (int)scale_120;
        if (w->configured) _spec_sync_buffer_scale_and_size(w);
    }
}
static const struct {
    void (*preferred_scale)(void*, void*, uint32_t);
} _spec_wp_frac_scale_listener = {
    _spec_frac_pref_scale
};

static void _spec_wl_reg_global(void* data, struct wl_registry* reg, uint32_t name, const char* iface, uint32_t version) {
    SpecWaylandWindow* w = (SpecWaylandWindow*)data;
    if (strcmp(iface, "wl_compositor") == 0 && _wl_compositor_iface) {
        uint32_t v = version < 6 ? version : 6;
        w->compositor = (struct wl_compositor*)_wl_proxy_marshal_flags(
            (struct wl_proxy*)reg, 0 /* WL_REGISTRY_BIND */, _wl_compositor_iface, v, 0,
            name, iface, v, NULL);
    } else if (strcmp(iface, "wl_shm") == 0 && _wl_shm_iface) {
        w->shm = (struct wl_shm*)_wl_proxy_marshal_flags(
            (struct wl_proxy*)reg, 0 /* WL_REGISTRY_BIND */, _wl_shm_iface, 1, 0,
            name, iface, 1, NULL);
    } else if (strcmp(iface, "wl_seat") == 0 && _wl_seat_iface && !w->seat) {
        uint32_t v = version < 8 ? version : 8;
        w->seat_version = v;
        w->axis_source = -1;
        w->seat = (struct wl_seat*)_wl_proxy_marshal_flags(
            (struct wl_proxy*)reg, 0 /* WL_REGISTRY_BIND */, _wl_seat_iface, v, 0,
            name, iface, v, NULL);
        if (w->seat) {
            _wl_proxy_add_listener((struct wl_proxy*)w->seat, (void (**)(void))&_spec_seat_listener, w);
            _spec_ensure_data_device(w);
        }
    } else if (strcmp(iface, "wl_data_device_manager") == 0 && _wl_data_device_manager_iface && !w->data_mgr) {
        uint32_t v = version < 3 ? version : 3;
        w->data_mgr = (struct wl_data_device_manager*)_wl_proxy_marshal_flags(
            (struct wl_proxy*)reg, 0 /* WL_REGISTRY_BIND */, _wl_data_device_manager_iface, v, 0,
            name, iface, v, NULL);
        _spec_ensure_data_device(w);
    } else if (strcmp(iface, "wl_output") == 0 && _wl_output_iface) {
        uint32_t v = version < 2 ? version : 2;
        void* out = _wl_proxy_marshal_flags(
            (struct wl_proxy*)reg, 0 /* WL_REGISTRY_BIND */, _wl_output_iface, v, 0,
            name, iface, v, NULL);
        if (out) {
            SpecWaylandOutput* entry = (SpecWaylandOutput*)calloc(1, sizeof(SpecWaylandOutput));
            if (entry) {
                entry->win = w;
                entry->wl_output = out;
                entry->name = name;
                entry->scale = 1;
                if (w->outputs_len >= w->outputs_cap) {
                    int next_cap = w->outputs_cap > 0 ? w->outputs_cap * 2 : 4;
                    SpecWaylandOutput** next = (SpecWaylandOutput**)realloc(w->outputs, (size_t)next_cap * sizeof(SpecWaylandOutput*));
                    if (next) {
                        w->outputs = next;
                        w->outputs_cap = next_cap;
                    }
                }
                if (w->outputs_len < w->outputs_cap) {
                    w->outputs[w->outputs_len++] = entry;
                    _wl_proxy_add_listener((struct wl_proxy*)out, (void (**)(void))&_spec_output_listener, entry);
                } else {
                    free(entry);
                }
            }
        }
    } else if (strcmp(iface, "xdg_wm_base") == 0 && !w->xdg_wm_base) {
        w->xdg_wm_base = _wl_proxy_marshal_flags(
            (struct wl_proxy*)reg, 0 /* WL_REGISTRY_BIND */,
            (const struct wl_interface*)&_spec_xdg_wm_base_iface_def, 1, 0,
            name, iface, 1, NULL);
    } else if (strcmp(iface, "zxdg_decoration_manager_v1") == 0 && !w->decor_mgr) {
        w->decor_mgr = _wl_proxy_marshal_flags(
            (struct wl_proxy*)reg, 0 /* WL_REGISTRY_BIND */,
            (const struct wl_interface*)&_spec_zxdg_deco_mgr_iface_def, 1, 0,
            name, iface, 1, NULL);
    } else if (strcmp(iface, "wp_cursor_shape_manager_v1") == 0 && !w->cursor_mgr) {
        w->cursor_mgr = _wl_proxy_marshal_flags(
            (struct wl_proxy*)reg, 0 /* WL_REGISTRY_BIND */,
            (const struct wl_interface*)&_spec_wp_cursor_mgr_iface_def, 1, 0,
            name, iface, 1, NULL);
    } else if (strcmp(iface, "xdg_toplevel_icon_manager_v1") == 0 && !w->icon_mgr) {
        w->icon_mgr = _wl_proxy_marshal_flags(
            (struct wl_proxy*)reg, 0 /* WL_REGISTRY_BIND */,
            (const struct wl_interface*)&_spec_xdg_icon_mgr_iface_def, 1, 0,
            name, iface, 1, NULL);
    } else if (strcmp(iface, "wp_fractional_scale_manager_v1") == 0 && !w->frac_mgr) {
        w->frac_mgr = _wl_proxy_marshal_flags(
            (struct wl_proxy*)reg, 0 /* WL_REGISTRY_BIND */,
            (const struct wl_interface*)&_spec_wp_frac_mgr_iface_def, 1, 0,
            name, iface, 1, NULL);
    } else if (strcmp(iface, "wp_viewporter") == 0 && !w->viewporter) {
        w->viewporter = _wl_proxy_marshal_flags(
            (struct wl_proxy*)reg, 0 /* WL_REGISTRY_BIND */,
            (const struct wl_interface*)&_spec_wp_viewporter_iface_def, 1, 0,
            name, iface, 1, NULL);
    } else if (strcmp(iface, "zwp_pointer_gestures_v1") == 0 && !w->pointer_gestures) {
        uint32_t v = version < 3 ? version : 3;
        w->pointer_gestures = _wl_proxy_marshal_flags(
            (struct wl_proxy*)reg, 0 /* WL_REGISTRY_BIND */,
            (const struct wl_interface*)&_spec_zwp_gestures_iface_def, v, 0,
            name, iface, v, NULL);
        _spec_ensure_pinch_gesture(w);
    }
}

static void _spec_wl_reg_remove(void* data, struct wl_registry* reg, uint32_t name) {
    (void)reg;
    SpecWaylandWindow* w = (SpecWaylandWindow*)data;
    if (!w || !w->outputs) return;
    for (int i = 0; i < w->outputs_len; i++) {
        SpecWaylandOutput* o = w->outputs[i];
        if (o && o->name == name) {
            if (w->active_output == o->wl_output) w->active_output = NULL;
            if (o->wl_output && _wl_proxy_destroy) _wl_proxy_destroy((struct wl_proxy*)o->wl_output);
            free(o);
            for (int j = i + 1; j < w->outputs_len; j++) {
                w->outputs[j - 1] = w->outputs[j];
            }
            w->outputs_len--;
            _spec_sync_active_output(w);
            break;
        }
    }
}

static const struct spec_wl_registry_listener _spec_reg_listener = {
    _spec_wl_reg_global,
    _spec_wl_reg_remove
};

static void _spec_decor_error(struct libdecor* ctx, int err, const char* msg) {
    (void)ctx; (void)err;
    _spec_set_win_error(msg ? msg : "libdecor error");
}

static struct spec_libdecor_interface _spec_decor_iface = {
    _spec_decor_error, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL
};

static void _spec_release_shm(SpecWaylandWindow* w) {
    if (w->buffer) {
        _wl_proxy_destroy((struct wl_proxy*)w->buffer);
        w->buffer = NULL;
    }
    if (w->shm_pool) {
        _wl_proxy_destroy((struct wl_proxy*)w->shm_pool);
        w->shm_pool = NULL;
    }
    if (w->shm_data && w->shm_data != MAP_FAILED && w->shm_size > 0) {
        munmap(w->shm_data, w->shm_size);
        w->shm_data = NULL;
        w->shm_size = 0;
    }
    if (w->shm_fd >= 0) {
        close(w->shm_fd);
        w->shm_fd = -1;
    }
}

static bool _spec_ensure_shm_buffer(SpecWaylandWindow* w, int width, int height) {
    if (width <= 0) width = 800;
    if (height <= 0) height = 600;
    if (w->buffer && w->width == width && w->height == height) return true;

    struct wl_buffer* old_buf = w->buffer;
    struct wl_shm_pool* old_pool = w->shm_pool;
    void* old_data = w->shm_data;
    size_t old_size = w->shm_size;
    int old_fd = w->shm_fd;
    int old_w = w->width;
    int old_h = w->height;

    w->buffer = NULL;
    w->shm_pool = NULL;
    w->shm_data = NULL;
    w->shm_size = 0;
    w->shm_fd = -1;

    int stride = width * 4;
    size_t size = (size_t)stride * (size_t)height;

    char tmpl[] = "/tmp/spec_suit_shm_XXXXXX";
    int fd = mkstemp(tmpl);
    if (fd < 0) {
        w->buffer = old_buf; w->shm_pool = old_pool; w->shm_data = old_data; w->shm_size = old_size; w->shm_fd = old_fd;
        return false;
    }
    unlink(tmpl);
    if (ftruncate(fd, (off_t)size) < 0 || posix_fallocate(fd, 0, (off_t)size) != 0) {
        close(fd);
        w->buffer = old_buf; w->shm_pool = old_pool; w->shm_data = old_data; w->shm_size = old_size; w->shm_fd = old_fd;
        return false;
    }
    void* ptr = mmap(NULL, size, PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
    if (ptr == MAP_FAILED) {
        close(fd);
        w->buffer = old_buf; w->shm_pool = old_pool; w->shm_data = old_data; w->shm_size = old_size; w->shm_fd = old_fd;
        return false;
    }

    uint32_t* px = (uint32_t*)ptr;
    size_t count = (size_t)width * (size_t)height;
    uint32_t fill = 0xFF181C24u;
    bool has_old_pixels = (old_data && old_data != MAP_FAILED && old_w > 0 && old_h > 0 &&
        old_size >= (size_t)old_h * (size_t)old_w * 4);
    if (has_old_pixels) {
        const uint32_t* opx = (const uint32_t*)old_data;
        fill = opx[(size_t)(old_h - 1) * (size_t)old_w + (size_t)(old_w - 1)];
    }
    for (size_t i = 0; i < count; i++) {
        px[i] = fill;
    }
    if (has_old_pixels) {
        const uint32_t* opx = (const uint32_t*)old_data;
        int copy_w = old_w < width ? old_w : width;
        int copy_h = old_h < height ? old_h : height;
        for (int row = 0; row < copy_h; row++) {
            memcpy(px + (size_t)row * (size_t)width, opx + (size_t)row * (size_t)old_w, (size_t)copy_w * 4);
        }
    }

    if (old_buf) _wl_proxy_destroy((struct wl_proxy*)old_buf);
    if (old_pool) _wl_proxy_destroy((struct wl_proxy*)old_pool);
    if (old_data && old_data != MAP_FAILED && old_size > 0) munmap(old_data, old_size);
    if (old_fd >= 0) close(old_fd);

    uint32_t shm_ver = _wl_proxy_get_version((struct wl_proxy*)w->shm);
    struct wl_shm_pool* pool = (struct wl_shm_pool*)_wl_proxy_marshal_flags(
        (struct wl_proxy*)w->shm, 0 /* WL_SHM_CREATE_POOL */, _wl_shm_pool_iface, shm_ver, 0,
        NULL, fd, (int32_t)size);
    if (!pool) {
        munmap(ptr, size);
        close(fd);
        return false;
    }

    uint32_t pool_ver = _wl_proxy_get_version((struct wl_proxy*)pool);
    struct wl_buffer* buf = (struct wl_buffer*)_wl_proxy_marshal_flags(
        (struct wl_proxy*)pool, 0 /* WL_SHM_POOL_CREATE_BUFFER */, _wl_buffer_iface, pool_ver, 0,
        NULL, 0, width, height, stride, 0 /* WL_SHM_FORMAT_ARGB8888 */);
    if (!buf) {
        _wl_proxy_destroy((struct wl_proxy*)pool);
        munmap(ptr, size);
        close(fd);
        return false;
    }

    w->width = width;
    w->height = height;
    w->shm_fd = fd;
    w->shm_data = ptr;
    w->shm_size = size;
    w->shm_pool = pool;
    w->buffer = buf;
    return true;
}

static void _spec_compute_initial_logical_size(SpecWaylandWindow* w, long long req_w, long long req_h, int* out_lw, int* out_lh) {
    long long sm = _spec_effective_scale_milli(w);
    if (sm <= 0) sm = 1000;
    int out_log_w = (w->output_mode_w > 0) ? (int)(((long long)w->output_mode_w * 1000LL + sm / 2) / sm) : 1920;
    int out_log_h = (w->output_mode_h > 0) ? (int)(((long long)w->output_mode_h * 1000LL + sm / 2) / sm) : 1080;
    long long lw = req_w;
    long long lh = req_h;
    if (lw <= 0) lw = 800;
    if (lh <= 0) lh = 600;
    if (req_w < 0) {
        lw = ((long long)out_log_w * (-req_w)) / 1000LL;
    }
    if (req_h < 0) {
        lh = ((long long)out_log_h * (-req_h)) / 1000LL;
    }
    if (lw <= 0) lw = 800;
    if (lh <= 0) lh = 600;
    if (out_log_w > 0 && lw > (out_log_w * 95) / 100) lw = (out_log_w * 95) / 100;
    if (out_log_h > 0 && lh > (out_log_h * 95) / 100) lh = (out_log_h * 95) / 100;
    *out_lw = (int)lw;
    *out_lh = (int)lh;
}

static void _spec_sync_buffer_scale_and_size(SpecWaylandWindow* w) {
    if (!w) return;
    if (w->logical_w <= 0) w->logical_w = 800;
    if (w->logical_h <= 0) w->logical_h = 600;
    long long sm = _spec_effective_scale_milli(w);
    int pw = (int)(((long long)w->logical_w * sm + 500LL) / 1000LL);
    int ph = (int)(((long long)w->logical_h * sm + 500LL) / 1000LL);
    if (pw <= 0) pw = w->logical_w;
    if (ph <= 0) ph = w->logical_h;
    if (w->viewport) {
        _wl_proxy_marshal_flags((struct wl_proxy*)w->viewport, 2 /* SET_DESTINATION */, NULL, 1, 0, (int32_t)w->logical_w, (int32_t)w->logical_h);
    } else if (w->surface) {
        uint32_t sv = _wl_proxy_get_version((struct wl_proxy*)w->surface);
        if (sv >= 3) {
            int32_t int_scale = (sm >= 1500 && (sm % 1000) == 0) ? (int32_t)(sm / 1000LL) : 1;
            _wl_proxy_marshal_flags((struct wl_proxy*)w->surface, 8 /* WL_SURFACE_SET_BUFFER_SCALE */, NULL, sv, 0, int_scale);
            if (int_scale > 1) {
                pw = w->logical_w * int_scale;
                ph = w->logical_h * int_scale;
            } else {
                pw = w->logical_w;
                ph = w->logical_h;
            }
        }
    }
    if (!w->use_vulkan) {
        if (!w->buffer || pw != w->width || ph != w->height) {
            _spec_ensure_shm_buffer(w, pw, ph);
        }
    } else {
        w->width = pw;
        w->height = ph;
    }
}

static void _spec_surface_present(SpecWaylandWindow* w) {
    if (!w->surface || !w->buffer) return;
    uint32_t sv = _wl_proxy_get_version((struct wl_proxy*)w->surface);
    if (w->viewport && w->logical_w > 0 && w->logical_h > 0) {
        _wl_proxy_marshal_flags((struct wl_proxy*)w->viewport, 2 /* SET_DESTINATION */, NULL, 1, 0, (int32_t)w->logical_w, (int32_t)w->logical_h);
    }
    _wl_proxy_marshal_flags((struct wl_proxy*)w->surface, 1 /* WL_SURFACE_ATTACH */, NULL, sv, 0, w->buffer, 0, 0);
    if (sv >= 4) {
        _wl_proxy_marshal_flags((struct wl_proxy*)w->surface, 9 /* WL_SURFACE_DAMAGE_BUFFER */, NULL, sv, 0, 0, 0, w->width, w->height);
    }
    _wl_proxy_marshal_flags((struct wl_proxy*)w->surface, 6 /* WL_SURFACE_COMMIT */, NULL, sv, 0);
}

static void _spec_frame_configure(struct libdecor_frame* frame, struct libdecor_configuration* cfg, void* user_data) {
    SpecWaylandWindow* w = (SpecWaylandWindow*)user_data;
    int cw = w->logical_w > 0 ? w->logical_w : w->width;
    int ch = w->logical_h > 0 ? w->logical_h : w->height;
    bool got_size = false;
    if (_libdecor_configuration_get_content_size && cfg) {
        int gw = 0, gh = 0;
        if (_libdecor_configuration_get_content_size(cfg, frame, &gw, &gh) && gw > 0 && gh > 0) {
            got_size = true;
            if (w->requested_guard > 0) {
                if (gw == w->requested_w && gh == w->requested_h) {
                    w->requested_guard = 0;
                    cw = gw;
                    ch = gh;
                } else {
                    w->requested_guard--;
                    cw = w->requested_w;
                    ch = w->requested_h;
                }
            } else {
                cw = gw;
                ch = gh;
            }
        }
    }
    if (!w->configured && !got_size && (w->req_w < 0 || w->req_h < 0)) {
        _spec_compute_initial_logical_size(w, w->req_w, w->req_h, &cw, &ch);
    }
    if (cw <= 0) cw = 800;
    if (ch <= 0) ch = 600;
    w->logical_w = cw;
    w->logical_h = ch;

    _spec_sync_buffer_scale_and_size(w);
    if (!w->use_vulkan) {
        uint32_t sv = _wl_proxy_get_version((struct wl_proxy*)w->surface);
        if (w->buffer) {
            _wl_proxy_marshal_flags((struct wl_proxy*)w->surface, 1 /* WL_SURFACE_ATTACH */, NULL, sv, 0, w->buffer, 0, 0);
            if (sv >= 4) {
                _wl_proxy_marshal_flags((struct wl_proxy*)w->surface, 9 /* WL_SURFACE_DAMAGE_BUFFER */, NULL, sv, 0, 0, 0, w->width, w->height);
            }
        }
    }
    struct libdecor_state* st = _libdecor_state_new(cw, ch);
    _libdecor_frame_commit(frame, st, cfg);
    _libdecor_state_free(st);
    w->configured = true;
}

static void _spec_frame_close(struct libdecor_frame* frame, void* user_data) {
    (void)frame;
    SpecWaylandWindow* w = (SpecWaylandWindow*)user_data;
    if (!w) return;
    if (w->intercept_close) {
        w->close_requested = true;
    } else {
        w->should_close = true;
    }
}

static void _spec_frame_commit(struct libdecor_frame* frame, void* user_data) {
    (void)frame;
    SpecWaylandWindow* w = (SpecWaylandWindow*)user_data;
    if (w->surface) {
        uint32_t sv = _wl_proxy_get_version((struct wl_proxy*)w->surface);
        _wl_proxy_marshal_flags((struct wl_proxy*)w->surface, 6 /* WL_SURFACE_COMMIT */, NULL, sv, 0);
    }
}

static void _spec_frame_dismiss_popup(struct libdecor_frame* frame, const char* seat, void* user_data) {
    (void)frame; (void)seat; (void)user_data;
}

static struct spec_libdecor_frame_interface _spec_frame_iface = {
    _spec_frame_configure,
    _spec_frame_close,
    _spec_frame_commit,
    _spec_frame_dismiss_popup,
    NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL
};

static void _spec_xdg_wm_ping(void* data, void* wm_base, uint32_t serial) {
    (void)data;
    uint32_t v = _wl_proxy_get_version((struct wl_proxy*)wm_base);
    _wl_proxy_marshal_flags((struct wl_proxy*)wm_base, 3 /* XDG_WM_BASE_PONG */, NULL, v, 0, serial);
}
static const struct { void (*ping)(void*, void*, uint32_t); } _spec_xdg_wm_listener = { _spec_xdg_wm_ping };

static void _spec_xdg_surf_configure(void* data, void* xdg_surf, uint32_t serial) {
    SpecWaylandWindow* w = (SpecWaylandWindow*)data;
    uint32_t v = _wl_proxy_get_version((struct wl_proxy*)xdg_surf);
    _wl_proxy_marshal_flags((struct wl_proxy*)xdg_surf, 4 /* XDG_SURFACE_ACK_CONFIGURE */, NULL, v, 0, serial);
    if (!w) return;
    int cw = w->pending_w > 0 ? w->pending_w : (w->logical_w > 0 ? w->logical_w : w->width);
    int ch = w->pending_h > 0 ? w->pending_h : (w->logical_h > 0 ? w->logical_h : w->height);
    if (!w->configured && !w->has_compositor_size && (w->req_w < 0 || w->req_h < 0)) {
        _spec_compute_initial_logical_size(w, w->req_w, w->req_h, &cw, &ch);
    }
    if (cw <= 0) cw = 800;
    if (ch <= 0) ch = 600;
    w->logical_w = cw;
    w->logical_h = ch;
    _spec_sync_buffer_scale_and_size(w);
    if (!w->use_vulkan && w->buffer) {
        uint32_t sv = _wl_proxy_get_version((struct wl_proxy*)w->surface);
        _wl_proxy_marshal_flags((struct wl_proxy*)w->surface, 1 /* WL_SURFACE_ATTACH */, NULL, sv, 0, w->buffer, 0, 0);
        if (sv >= 4) {
            _wl_proxy_marshal_flags((struct wl_proxy*)w->surface, 9 /* WL_SURFACE_DAMAGE_BUFFER */, NULL, sv, 0, 0, 0, w->width, w->height);
        }
    }
    if (w->surface && (!w->use_vulkan || !w->configured)) {
        uint32_t sv = _wl_proxy_get_version((struct wl_proxy*)w->surface);
        _wl_proxy_marshal_flags((struct wl_proxy*)w->surface, 6 /* WL_SURFACE_COMMIT */, NULL, sv, 0);
    }
    w->configured = true;
}
static const struct { void (*configure)(void*, void*, uint32_t); } _spec_xdg_surf_listener = { _spec_xdg_surf_configure };

static void _spec_xdg_top_configure(void* data, void* top, int32_t width, int32_t height, void* states) {
    (void)top; (void)states;
    SpecWaylandWindow* w = (SpecWaylandWindow*)data;
    if (w && width > 0 && height > 0) {
        if (w->requested_guard > 0) {
            if (width == w->requested_w && height == w->requested_h) {
                w->requested_guard = 0;
            } else {
                w->requested_guard--;
                w->pending_w = w->requested_w;
                w->pending_h = w->requested_h;
                return;
            }
        }
        w->has_compositor_size = true;
        w->pending_w = width;
        w->pending_h = height;
    }
}
static void _spec_xdg_top_close(void* data, void* top) {
    (void)top;
    SpecWaylandWindow* w = (SpecWaylandWindow*)data;
    if (!w) return;
    if (w->intercept_close) {
        w->close_requested = true;
    } else {
        w->should_close = true;
    }
}
static void _spec_xdg_top_bounds(void* d, void* t, int32_t w, int32_t h) { (void)d;(void)t;(void)w;(void)h; }
static void _spec_xdg_top_caps(void* d, void* t, void* a) { (void)d;(void)t;(void)a; }
static const struct {
    void (*configure)(void*, void*, int32_t, int32_t, void*);
    void (*close)(void*, void*);
    void (*configure_bounds)(void*, void*, int32_t, int32_t);
    void (*wm_capabilities)(void*, void*, void*);
} _spec_xdg_top_listener = {
    _spec_xdg_top_configure,
    _spec_xdg_top_close,
    _spec_xdg_top_bounds,
    _spec_xdg_top_caps
};

static void _spec_zxdg_deco_configure(void* d, void* deco, uint32_t mode) { (void)d;(void)deco;(void)mode; }
static const struct { void (*configure)(void*, void*, uint32_t); } _spec_zxdg_deco_listener = { _spec_zxdg_deco_configure };

long long spec_pal_window_close(long long handle) {
    if (handle <= 0) return 0;
    size_t idx = (size_t)(handle - 1);
    if (idx >= _spec_windows_cap || !_spec_windows[idx]) return 0;
    SpecWaylandWindow* w = _spec_windows[idx];
    _spec_windows[idx] = NULL;

    _spec_release_shm(w);
    if (w->key_queue) free(w->key_queue);
    if (w->char_queue) free(w->char_queue);
    _spec_drop_queue_free(&w->drop_q);
    if (w->ev_queue) free(w->ev_queue);
    if (w->clipboard_out) free(w->clipboard_out);
    if (w->clipboard_in) free(w->clipboard_in);
    if (w->data_source) _wl_proxy_destroy((struct wl_proxy*)w->data_source);
    if (w->current_offer) _wl_proxy_destroy((struct wl_proxy*)w->current_offer);
    if (w->pending_offer && w->pending_offer != w->current_offer) _wl_proxy_destroy((struct wl_proxy*)w->pending_offer);
    if (w->data_device) _wl_proxy_destroy((struct wl_proxy*)w->data_device);
    if (w->data_mgr) _wl_proxy_destroy((struct wl_proxy*)w->data_mgr);
    if (w->touch) _wl_proxy_destroy((struct wl_proxy*)w->touch);
    if (w->xkb_state && _xkb_state_unref) _xkb_state_unref(w->xkb_state);
    if (w->xkb_keymap && _xkb_keymap_unref) _xkb_keymap_unref(w->xkb_keymap);
    if (w->xkb_ctx && _xkb_context_unref) _xkb_context_unref(w->xkb_ctx);
    if (w->custom_cursor_buf && _wl_proxy_destroy) {
        _wl_proxy_destroy((struct wl_proxy*)w->custom_cursor_buf);
    }
    if (w->custom_cursor_surface && _wl_proxy_destroy) {
        _wl_proxy_marshal_flags((struct wl_proxy*)w->custom_cursor_surface, 0 /* DESTROY */, NULL, 1, 1);
    }
    if (w->cursor_dev && _wl_proxy_destroy) {
        _wl_proxy_marshal_flags((struct wl_proxy*)w->cursor_dev, 0 /* DESTROY */, NULL, 1, 1);
    }
    if (w->cursor_mgr && _wl_proxy_destroy) {
        _wl_proxy_marshal_flags((struct wl_proxy*)w->cursor_mgr, 0 /* DESTROY */, NULL, 1, 1);
    }
    if (w->xdg_decoration && _wl_proxy_destroy) {
        _wl_proxy_marshal_flags((struct wl_proxy*)w->xdg_decoration, 0 /* DESTROY */, NULL, 1, 1 /* WL_MARSHAL_FLAG_DESTROY */);
    }
    if (w->xdg_toplevel && _wl_proxy_destroy) {
        _wl_proxy_marshal_flags((struct wl_proxy*)w->xdg_toplevel, 0 /* DESTROY */, NULL, 1, 1);
    }
    if (w->xdg_surface && _wl_proxy_destroy) {
        _wl_proxy_marshal_flags((struct wl_proxy*)w->xdg_surface, 0 /* DESTROY */, NULL, 1, 1);
    }
    if (w->decor_mgr && _wl_proxy_destroy) {
        _wl_proxy_marshal_flags((struct wl_proxy*)w->decor_mgr, 0 /* DESTROY */, NULL, 1, 1);
    }
    if (w->xdg_wm_base && _wl_proxy_destroy) {
        _wl_proxy_marshal_flags((struct wl_proxy*)w->xdg_wm_base, 0 /* DESTROY */, NULL, 1, 1);
    }
    if (w->frame && _libdecor_frame_unref) _libdecor_frame_unref(w->frame);
    if (w->decor && _libdecor_unref) _libdecor_unref(w->decor);
    if (w->pinch_gesture && _wl_proxy_destroy) {
        _wl_proxy_marshal_flags((struct wl_proxy*)w->pinch_gesture, 0 /* DESTROY */, NULL, 1, 1);
    }
    if (w->pointer_gestures && _wl_proxy_destroy) _wl_proxy_destroy((struct wl_proxy*)w->pointer_gestures);
    if (w->pointer && _wl_proxy_destroy) _wl_proxy_destroy((struct wl_proxy*)w->pointer);
    if (w->keyboard && _wl_proxy_destroy) _wl_proxy_destroy((struct wl_proxy*)w->keyboard);
    if (w->seat && _wl_proxy_destroy) _wl_proxy_destroy((struct wl_proxy*)w->seat);
    if (w->viewport && _wl_proxy_destroy) {
        _wl_proxy_marshal_flags((struct wl_proxy*)w->viewport, 0 /* DESTROY */, NULL, 1, 1);
    }
    if (w->viewporter && _wl_proxy_destroy) {
        _wl_proxy_marshal_flags((struct wl_proxy*)w->viewporter, 0 /* DESTROY */, NULL, 1, 1);
    }
    if (w->frac_scale && _wl_proxy_destroy) {
        _wl_proxy_marshal_flags((struct wl_proxy*)w->frac_scale, 0 /* DESTROY */, NULL, 1, 1);
    }
    if (w->frac_mgr && _wl_proxy_destroy) {
        _wl_proxy_marshal_flags((struct wl_proxy*)w->frac_mgr, 0 /* DESTROY */, NULL, 1, 1);
    }
    if (w->outputs) {
        for (int i = 0; i < w->outputs_len; i++) {
            SpecWaylandOutput* o = w->outputs[i];
            if (o) {
                if (o->wl_output && _wl_proxy_destroy) _wl_proxy_destroy((struct wl_proxy*)o->wl_output);
                free(o);
            }
        }
        free(w->outputs);
        w->outputs = NULL;
        w->outputs_len = 0;
        w->outputs_cap = 0;
    }
    if (w->surface && _wl_proxy_destroy) _wl_proxy_destroy((struct wl_proxy*)w->surface);
    if (w->shm && _wl_proxy_destroy) _wl_proxy_destroy((struct wl_proxy*)w->shm);
    if (w->compositor && _wl_proxy_destroy) _wl_proxy_destroy((struct wl_proxy*)w->compositor);
    if (w->registry && _wl_proxy_destroy) _wl_proxy_destroy((struct wl_proxy*)w->registry);
    if (w->display && _wl_display_disconnect) _wl_display_disconnect(w->display);
    free(w);
    return 0;
}

long long spec_pal_window_open_ex(long long title_cstr, long long width, long long height, long long decorated, long long use_vulkan) {
    if (!_spec_win_init_libs()) return -1;
    const char* title = title_cstr ? (const char*)(intptr_t)title_cstr : "Suit";
    long long req_w = width;
    long long req_h = height;
    if (width <= 0) width = 800;
    if (height <= 0) height = 600;

    SpecWaylandWindow* w = (SpecWaylandWindow*)calloc(1, sizeof(SpecWaylandWindow));
    if (!w) {
        _spec_set_win_error("Out of memory");
        return -1;
    }
    w->in_use = true;
    w->use_vulkan = (use_vulkan != 0);
    w->shm_fd = -1;
    w->width = (int)width;
    w->height = (int)height;

    w->display = _wl_display_connect(NULL);
    if (!w->display) {
        _spec_set_win_error("Failed to connect to Wayland display");
        free(w);
        return -1;
    }

    uint32_t dv = _wl_proxy_get_version((struct wl_proxy*)w->display);
    w->registry = (struct wl_registry*)_wl_proxy_marshal_flags(
        (struct wl_proxy*)w->display, 1 /* WL_DISPLAY_GET_REGISTRY */, _wl_registry_iface, dv, 0, NULL);
    _wl_proxy_add_listener((struct wl_proxy*)w->registry, (void (**)(void))&_spec_reg_listener, w);
    _wl_display_roundtrip(w->display);

    if (!w->compositor || !w->shm) {
        _spec_set_win_error("Wayland compositor or wl_shm unavailable");
        if (w->registry) _wl_proxy_destroy((struct wl_proxy*)w->registry);
        _wl_display_disconnect(w->display);
        free(w);
        return -1;
    }

    uint32_t cv = _wl_proxy_get_version((struct wl_proxy*)w->compositor);
    w->surface = (struct wl_surface*)_wl_proxy_marshal_flags(
        (struct wl_proxy*)w->compositor, 0 /* WL_COMPOSITOR_CREATE_SURFACE */, _wl_surface_iface, cv, 0, NULL);
    if (!w->surface) {
        _spec_set_win_error("Failed to create wl_surface");
        if (w->shm) _wl_proxy_destroy((struct wl_proxy*)w->shm);
        if (w->compositor) _wl_proxy_destroy((struct wl_proxy*)w->compositor);
        if (w->registry) _wl_proxy_destroy((struct wl_proxy*)w->registry);
        _wl_display_disconnect(w->display);
        free(w);
        return -1;
    }
    _wl_proxy_add_listener((struct wl_proxy*)w->surface, (void (**)(void))&_spec_wl_surface_listener, w);
    if (w->frac_mgr) {
        w->frac_scale = _wl_proxy_marshal_flags(
            (struct wl_proxy*)w->frac_mgr, 1 /* GET_FRACTIONAL_SCALE */,
            (const struct wl_interface*)&_spec_wp_frac_scale_iface_def, 1, 0, NULL, w->surface);
        if (w->frac_scale) {
            _wl_proxy_add_listener((struct wl_proxy*)w->frac_scale, (void (**)(void))&_spec_wp_frac_scale_listener, w);
        }
    }
    if (w->viewporter) {
        w->viewport = _wl_proxy_marshal_flags(
            (struct wl_proxy*)w->viewporter, 1 /* GET_VIEWPORT */,
            (const struct wl_interface*)&_spec_wp_viewport_iface_def, 1, 0, NULL, w->surface);
    }
    /* Second roundtrip so wl_output mode/scale and wp_fractional_scale preferred_scale
       arrive before we compute the initial logical window size and map the surface. */
    _wl_display_roundtrip(w->display);
    w->req_w = req_w;
    w->req_h = req_h;
    {
        int lw = 800, lh = 600;
        _spec_compute_initial_logical_size(w, req_w, req_h, &lw, &lh);
        long long sm = _spec_effective_scale_milli(w);
        if (sm <= 0) sm = 1000;
        width = lw;
        height = lh;
        w->logical_w = lw;
        w->logical_h = lh;
        w->width = (int)(((long long)w->logical_w * sm + 500) / 1000);
        w->height = (int)(((long long)w->logical_h * sm + 500) / 1000);
    }

    if (w->xdg_wm_base && w->decor_mgr) {
        w->use_xdg = true;
        w->pending_w = (int)width;
        w->pending_h = (int)height;
        _wl_proxy_add_listener((struct wl_proxy*)w->xdg_wm_base, (void (**)(void))&_spec_xdg_wm_listener, w);

        w->xdg_surface = _wl_proxy_marshal_flags(
            (struct wl_proxy*)w->xdg_wm_base, 2 /* GET_XDG_SURFACE */,
            (const struct wl_interface*)&_spec_xdg_surface_iface_def, 1, 0, NULL, w->surface);
        if (!w->xdg_surface) {
            _spec_set_win_error("Failed to create xdg_surface");
            _wl_display_disconnect(w->display);
            free(w);
            return -1;
        }
        _wl_proxy_add_listener((struct wl_proxy*)w->xdg_surface, (void (**)(void))&_spec_xdg_surf_listener, w);

        w->xdg_toplevel = _wl_proxy_marshal_flags(
            (struct wl_proxy*)w->xdg_surface, 1 /* GET_TOPLEVEL */,
            (const struct wl_interface*)&_spec_xdg_toplevel_iface_def, 1, 0, NULL);
        if (!w->xdg_toplevel) {
            _spec_set_win_error("Failed to create xdg_toplevel");
            _wl_display_disconnect(w->display);
            free(w);
            return -1;
        }
        _wl_proxy_add_listener((struct wl_proxy*)w->xdg_toplevel, (void (**)(void))&_spec_xdg_top_listener, w);
        _wl_proxy_marshal_flags((struct wl_proxy*)w->xdg_toplevel, 2 /* SET_TITLE */, NULL, 1, 0, title);
        _wl_proxy_marshal_flags((struct wl_proxy*)w->xdg_toplevel, 3 /* SET_APP_ID */, NULL, 1, 0, "spec.suit");

        w->xdg_decoration = _wl_proxy_marshal_flags(
            (struct wl_proxy*)w->decor_mgr, 1 /* GET_TOPLEVEL_DECORATION */,
            (const struct wl_interface*)&_spec_zxdg_deco_iface_def, 1, 0, NULL, w->xdg_toplevel);
        if (w->xdg_decoration) {
            _wl_proxy_add_listener((struct wl_proxy*)w->xdg_decoration, (void (**)(void))&_spec_zxdg_deco_listener, w);
            if (decorated) {
                _wl_proxy_marshal_flags((struct wl_proxy*)w->xdg_decoration, 1 /* SET_MODE */, NULL, 1, 0, 2U /* SERVER_SIDE */);
            } else {
                _wl_proxy_marshal_flags((struct wl_proxy*)w->xdg_decoration, 1 /* SET_MODE */, NULL, 1, 0, 1U /* CLIENT_SIDE */);
            }
        }

        uint32_t sv = _wl_proxy_get_version((struct wl_proxy*)w->surface);
        _wl_proxy_marshal_flags((struct wl_proxy*)w->surface, 6 /* WL_SURFACE_COMMIT */, NULL, sv, 0);
        _wl_display_flush(w->display);

        int guard = 0;
        while (!w->configured && !w->should_close && guard < 200) {
            if (_wl_display_roundtrip(w->display) < 0) break;
            guard++;
        }
    } else {
        if (!_spec_win_init_libdecor()) {
            _wl_proxy_destroy((struct wl_proxy*)w->surface);
            _wl_proxy_destroy((struct wl_proxy*)w->shm);
            _wl_proxy_destroy((struct wl_proxy*)w->compositor);
            _wl_proxy_destroy((struct wl_proxy*)w->registry);
            _wl_display_disconnect(w->display);
            free(w);
            return -1;
        }
        w->decor = _libdecor_new(w->display, &_spec_decor_iface);
        if (!w->decor) {
            _spec_set_win_error("libdecor_new failed");
            _wl_proxy_destroy((struct wl_proxy*)w->surface);
            _wl_proxy_destroy((struct wl_proxy*)w->shm);
            _wl_proxy_destroy((struct wl_proxy*)w->compositor);
            _wl_proxy_destroy((struct wl_proxy*)w->registry);
            _wl_display_disconnect(w->display);
            free(w);
            return -1;
        }

        w->frame = _libdecor_decorate(w->decor, w->surface, &_spec_frame_iface, w);
        if (!w->frame) {
            _spec_set_win_error("libdecor_decorate failed");
            _libdecor_unref(w->decor);
            _wl_proxy_destroy((struct wl_proxy*)w->surface);
            _wl_proxy_destroy((struct wl_proxy*)w->shm);
            _wl_proxy_destroy((struct wl_proxy*)w->compositor);
            _wl_proxy_destroy((struct wl_proxy*)w->registry);
            _wl_display_disconnect(w->display);
            free(w);
            return -1;
        }

        if (_libdecor_frame_set_app_id) _libdecor_frame_set_app_id(w->frame, "spec.suit");
        if (_libdecor_frame_set_title) _libdecor_frame_set_title(w->frame, title);
        if (!decorated && _libdecor_frame_set_visibility) _libdecor_frame_set_visibility(w->frame, false);
        _libdecor_frame_map(w->frame);
        _wl_display_flush(w->display);

        int guard = 0;
        while (!w->configured && !w->should_close && guard < 200) {
            if (_libdecor_dispatch(w->decor, 16) < 0) break;
            guard++;
        }
    }
    if (!w->use_vulkan) {
        _spec_surface_present(w);
    }
    _wl_display_flush(w->display);

    long long handle = _spec_alloc_window_slot(w);
    if (handle <= 0) {
        _libdecor_frame_unref(w->frame);
        _libdecor_unref(w->decor);
        _wl_proxy_destroy((struct wl_proxy*)w->surface);
        _wl_proxy_destroy((struct wl_proxy*)w->shm);
        _wl_proxy_destroy((struct wl_proxy*)w->compositor);
        _wl_proxy_destroy((struct wl_proxy*)w->registry);
        _wl_display_disconnect(w->display);
        free(w);
        return -1;
    }
    return handle;
}

long long spec_pal_window_open(long long title_cstr, long long width, long long height, long long decorated) {
    return spec_pal_window_open_ex(title_cstr, width, height, decorated, 0);
}

long long spec_pal_window_display_handle(long long handle) {
    SpecWaylandWindow* w = _spec_get_window(handle);
    return w ? (long long)(intptr_t)w->display : 0;
}

long long spec_pal_window_surface_handle(long long handle) {
    SpecWaylandWindow* w = _spec_get_window(handle);
    return w ? (long long)(intptr_t)w->surface : 0;
}

long long spec_pal_window_dpi(long long handle) {
    SpecWaylandWindow* w = _spec_get_window(handle);
    return _spec_effective_dpi(w);
}

long long spec_pal_window_scale_milli(long long handle) {
    SpecWaylandWindow* w = _spec_get_window(handle);
    long long d = _spec_effective_dpi(w);
    if (d <= 0) d = 96;
    return (d * 1000LL + 36LL) / 72LL;
}

long long spec_pal_window_poll_timeout(long long handle, long long timeout_ms) {
    SpecWaylandWindow* w = _spec_get_window(handle);
    if (!w || w->should_close) return 0;
    int t = timeout_ms < 0 ? 0 : (int)timeout_ms;
    if (w->use_xdg) {
        if (_wl_display_dispatch_pending) {
            if (_wl_display_dispatch_pending(w->display) < 0) {
                w->should_close = true;
                return 0;
            }
        }
        _wl_display_flush(w->display);
        if (_wl_display_prepare_read && _wl_display_read_events && _wl_display_get_fd) {
            if (_wl_display_prepare_read(w->display) == 0) {
                struct pollfd pfd;
                pfd.fd = _wl_display_get_fd(w->display);
                pfd.events = POLLIN;
                pfd.revents = 0;
                int pr = poll(&pfd, 1, t);
                if (pr > 0 && (pfd.revents & POLLIN)) {
                    _wl_display_read_events(w->display);
                    if (_wl_display_dispatch_pending) _wl_display_dispatch_pending(w->display);
                } else {
                    if (_wl_display_cancel_read) _wl_display_cancel_read(w->display);
                }
            } else if (_wl_display_dispatch_pending) {
                _wl_display_dispatch_pending(w->display);
            }
        }
        if (w->should_close) return 0;
        _wl_display_flush(w->display);
        return 1;
    }
    if (_libdecor_dispatch(w->decor, t) < 0) {
        w->should_close = true;
        return 0;
    }
    if (w->should_close) return 0;
    _wl_display_flush(w->display);
    return 1;
}

long long spec_pal_window_poll(long long handle) {
    SpecWaylandWindow* w = _spec_get_window(handle);
    if (!w || w->should_close) return 0;
    long long default_ms = w->use_vulkan ? 0 : (w->use_xdg ? 4 : 16);
    return spec_pal_window_poll_timeout(handle, default_ms);
}

long long spec_pal_window_next_key(long long handle) {
    SpecWaylandWindow* w = _spec_get_window(handle);
    if (!w || w->key_len == 0) return 0;
    int ch = w->key_queue[0];
    if (w->key_len > 1) {
        memmove(w->key_queue, w->key_queue + 1, (w->key_len - 1) * sizeof(int));
    }
    w->key_len--;
    return (long long)ch;
}

long long spec_pal_window_width(long long handle) {
    SpecWaylandWindow* w = _spec_get_window(handle);
    return w ? (long long)w->width : 0;
}

long long spec_pal_window_height(long long handle) {
    SpecWaylandWindow* w = _spec_get_window(handle);
    return w ? (long long)w->height : 0;
}

long long spec_pal_window_pointer_x(long long handle) {
    SpecWaylandWindow* w = _spec_get_window(handle);
    return w ? (long long)w->pointer_x : 0;
}

long long spec_pal_window_pointer_y(long long handle) {
    SpecWaylandWindow* w = _spec_get_window(handle);
    return w ? (long long)w->pointer_y : 0;
}

long long spec_pal_window_poll_click(long long handle) {
    SpecWaylandWindow* w = _spec_get_window(handle);
    if (!w || !w->has_click) return 0;
    w->has_click = false;
    return 1;
}

long long spec_pal_window_click_x(long long handle) {
    SpecWaylandWindow* w = _spec_get_window(handle);
    return w ? (long long)w->click_x : 0;
}

long long spec_pal_window_click_y(long long handle) {
    SpecWaylandWindow* w = _spec_get_window(handle);
    return w ? (long long)w->click_y : 0;
}

long long spec_pal_window_poll_right_click(long long handle) {
    SpecWaylandWindow* w = _spec_get_window(handle);
    if (!w || !w->has_right_click) return 0;
    w->has_right_click = false;
    return 1;
}

long long spec_pal_window_right_click_x(long long handle) {
    SpecWaylandWindow* w = _spec_get_window(handle);
    return w ? (long long)w->right_click_x : 0;
}

long long spec_pal_window_right_click_y(long long handle) {
    SpecWaylandWindow* w = _spec_get_window(handle);
    return w ? (long long)w->right_click_y : 0;
}

long long spec_pal_window_poll_event(long long handle, long long out_5_i32_ptr) {
    SpecWaylandWindow* w = _spec_get_window(handle);
    if (!w || !out_5_i32_ptr || !w->ev_queue || w->ev_head == w->ev_tail) return 0;
    SpecInputEvent ev = w->ev_queue[w->ev_head];
    w->ev_head = (w->ev_head + 1) % w->ev_cap;
    int32_t* out = (int32_t*)(intptr_t)out_5_i32_ptr;
    out[0] = ev.kind;
    out[1] = ev.a;
    out[2] = ev.b;
    out[3] = ev.c;
    out[4] = ev.d;
    return 1;
}

long long spec_pal_window_poll_scroll_y(long long handle) {
    SpecWaylandWindow* w = _spec_get_window(handle);
    if (!w) return 0;
    long long dy = (long long)w->scroll_y;
    w->scroll_y = 0;
    return dy;
}

long long spec_pal_window_poll_scroll_x(long long handle) {
    SpecWaylandWindow* w = _spec_get_window(handle);
    if (!w) return 0;
    long long dx = (long long)w->scroll_x;
    w->scroll_x = 0;
    return dx;
}

long long spec_pal_window_pointer_down(long long handle) {
    SpecWaylandWindow* w = _spec_get_window(handle);
    return (w && w->pointer_down) ? 1 : 0;
}

long long spec_pal_window_set_title(long long handle, long long title_cstr) {
    SpecWaylandWindow* w = _spec_get_window(handle);
    if (!w || !title_cstr) return 0;
    const char* title = (const char*)(intptr_t)title_cstr;
    if (w->use_xdg && w->xdg_toplevel) {
        _wl_proxy_marshal_flags((struct wl_proxy*)w->xdg_toplevel, 2 /* SET_TITLE */, NULL, 1, 0, title);
        _wl_display_flush(w->display);
        return 1;
    }
    if (w->frame && _libdecor_frame_set_title) {
        _libdecor_frame_set_title(w->frame, title);
        _wl_display_flush(w->display);
        return 1;
    }
    return 0;
}

long long spec_pal_window_set_clipboard(long long handle, long long text_cstr) {
    SpecWaylandWindow* w = _spec_get_window(handle);
    if (!w || !text_cstr) return 0;
    const char* txt = (const char*)(intptr_t)text_cstr;
    free(w->clipboard_out);
    w->clipboard_out = strdup(txt);
    if (!w->clipboard_out) return 0;
    if (!w->data_mgr || !w->data_device || !_wl_data_source_iface) return 0;
    if (w->data_source) {
        _wl_proxy_destroy((struct wl_proxy*)w->data_source);
        w->data_source = NULL;
    }
    uint32_t mgr_v = _wl_proxy_get_version((struct wl_proxy*)w->data_mgr);
    w->data_source = (struct wl_data_source*)_wl_proxy_marshal_flags(
        (struct wl_proxy*)w->data_mgr, 0 /* CREATE_DATA_SOURCE */, _wl_data_source_iface, mgr_v, 0, NULL);
    if (!w->data_source) return 0;
    _wl_proxy_add_listener((struct wl_proxy*)w->data_source, (void (**)(void))&_spec_data_source_listener, w);
    uint32_t src_v = _wl_proxy_get_version((struct wl_proxy*)w->data_source);
    _wl_proxy_marshal_flags((struct wl_proxy*)w->data_source, 0 /* OFFER */, NULL, src_v, 0, "text/plain;charset=utf-8");
    _wl_proxy_marshal_flags((struct wl_proxy*)w->data_source, 0 /* OFFER */, NULL, src_v, 0, "text/plain");
    _wl_proxy_marshal_flags((struct wl_proxy*)w->data_source, 0 /* OFFER */, NULL, src_v, 0, "UTF8_STRING");
    uint32_t dev_v = _wl_proxy_get_version((struct wl_proxy*)w->data_device);
    _wl_proxy_marshal_flags((struct wl_proxy*)w->data_device, 1 /* SET_SELECTION */, NULL, dev_v, 0, w->data_source, w->last_input_serial);
    _wl_display_flush(w->display);
    return 1;
}

long long spec_pal_window_get_clipboard(long long handle) {
    SpecWaylandWindow* w = _spec_get_window(handle);
    if (!w) return 0;
    if (w->data_source && w->clipboard_out) {
        return (long long)(intptr_t)w->clipboard_out;
    }
    if (!w->current_offer || (!w->offer_has_utf8 && !w->offer_has_plain)) return 0;
    const char* mime = w->offer_has_utf8 ? "text/plain;charset=utf-8" : "text/plain";
    int fds[2];
    if (pipe(fds) != 0) return 0;
    uint32_t ov = _wl_proxy_get_version((struct wl_proxy*)w->current_offer);
    _wl_proxy_marshal_flags((struct wl_proxy*)w->current_offer, 1 /* RECEIVE */, NULL, ov, 0, mime, fds[1]);
    close(fds[1]);
    _wl_display_flush(w->display);

    size_t cap = 256;
    size_t len = 0;
    char* buf = (char*)malloc(cap);
    if (!buf) {
        close(fds[0]);
        return 0;
    }
    for (;;) {
        if (len + 1 >= cap) {
            size_t next_cap = cap * 2;
            char* nb = (char*)realloc(buf, next_cap);
            if (!nb) break;
            buf = nb;
            cap = next_cap;
        }
        ssize_t n = read(fds[0], buf + len, cap - 1 - len);
        if (n <= 0) break;
        len += (size_t)n;
    }
    close(fds[0]);
    buf[len] = '\0';
    free(w->clipboard_in);
    w->clipboard_in = buf;
    return (long long)(intptr_t)w->clipboard_in;
}

long long spec_pal_window_pop_dropped_file(long long handle) {
    SpecWaylandWindow* w = _spec_get_window(handle);
    if (!w) return 0;
    return _spec_drop_queue_pop(&w->drop_q);
}

long long spec_pal_window_present(long long handle, long long pixels_addr, long long width, long long height) {
    SpecWaylandWindow* w = _spec_get_window(handle);
    if (!w || !pixels_addr || width <= 0 || height <= 0) return 0;
    if (!w->shm_data || w->width <= 0 || w->height <= 0) return 0;
    const uint32_t* src = (const uint32_t*)(intptr_t)pixels_addr;
    uint32_t* dst = (uint32_t*)w->shm_data;
    int copy_w = (int)width < w->width ? (int)width : w->width;
    int copy_h = (int)height < w->height ? (int)height : w->height;
    if (copy_w == (int)width && copy_w == w->width) {
        memcpy(dst, src, (size_t)copy_w * (size_t)copy_h * 4);
    } else {
        size_t row_bytes = (size_t)copy_w * 4;
        for (int y = 0; y < copy_h; y++) {
            const uint32_t* srow = src + (size_t)y * (size_t)width;
            uint32_t* drow = dst + (size_t)y * (size_t)w->width;
            memcpy(drow, srow, row_bytes);
        }
    }
    _spec_surface_present(w);
    _wl_display_flush(w->display);
    return 1;
}

long long spec_pal_window_next_char(long long handle) {
    SpecWaylandWindow* w = _spec_get_window(handle);
    if (!w || w->char_len == 0) return 0;
    int cp = w->char_queue[0];
    if (w->char_len > 1) {
        memmove(w->char_queue, w->char_queue + 1, (w->char_len - 1) * sizeof(int));
    }
    w->char_len--;
    return (long long)cp;
}

long long spec_pal_window_mods(long long handle) {
    SpecWaylandWindow* w = _spec_get_window(handle);
    return w ? (long long)w->mods : 0;
}

long long spec_pal_window_set_cursor(long long handle, long long kind) {
    SpecWaylandWindow* w = _spec_get_window(handle);
    if (!w || !w->pointer || !w->last_ptr_serial) return 0;
    if (kind == 11) {
        _wl_proxy_marshal_flags((struct wl_proxy*)w->pointer, 0 /* SET_CURSOR */, NULL, 1, 0, w->last_ptr_serial, NULL, 0, 0);
        _wl_display_flush(w->display);
        return 1;
    }
    if (!w->cursor_mgr) return 0;
    if (!w->cursor_dev) {
        w->cursor_dev = _wl_proxy_marshal_flags(
            (struct wl_proxy*)w->cursor_mgr, 1 /* GET_POINTER */,
            (const struct wl_interface*)&_spec_wp_cursor_dev_iface_def, 1, 0, NULL, w->pointer);
    }
    if (!w->cursor_dev) return 0;
    uint32_t shape = 1; /* default */
    if (kind == 1) shape = 9;       /* text */
    else if (kind == 2) shape = 4;  /* pointer */
    else if (kind == 3) shape = 26; /* ew_resize */
    else if (kind == 4) shape = 27; /* ns_resize */
    else if (kind == 5) shape = 29; /* nwse_resize */
    else if (kind == 6) shape = 28; /* nesw_resize */
    else if (kind == 7) shape = 7;  /* crosshair */
    else if (kind == 8) shape = 14; /* move */
    else if (kind == 9) shape = 6;  /* wait */
    else if (kind == 10) shape = 19; /* not_allowed */
    _wl_proxy_marshal_flags((struct wl_proxy*)w->cursor_dev, 1 /* SET_SHAPE */, NULL, 1, 0, w->last_ptr_serial, shape);
    _wl_display_flush(w->display);
    return 1;
}

long long spec_pal_window_set_custom_cursor(long long handle, long long pixels_addr, long long width, long long height, long long hot_x, long long hot_y) {
    SpecWaylandWindow* w = _spec_get_window(handle);
    if (!w || !w->pointer || !w->last_ptr_serial || !w->compositor || !w->shm || !_wl_shm_pool_iface || !_wl_buffer_iface || !_wl_surface_iface) return 0;
    if (!pixels_addr || width <= 0 || height <= 0) {
        return spec_pal_window_set_cursor(handle, 0);
    }
    int cw = (int)width;
    int ch = (int)height;
    int stride = cw * 4;
    size_t size = (size_t)stride * (size_t)ch;
    char tmpl[] = "/tmp/spec_cursor_shm_XXXXXX";
    int fd = mkstemp(tmpl);
    if (fd < 0) return 0;
    unlink(tmpl);
    if (ftruncate(fd, (off_t)size) < 0) { close(fd); return 0; }
    void* ptr = mmap(NULL, size, PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
    if (ptr == MAP_FAILED) { close(fd); return 0; }
    memcpy(ptr, (const void*)(intptr_t)pixels_addr, size);
    uint32_t shm_ver = _wl_proxy_get_version((struct wl_proxy*)w->shm);
    struct wl_shm_pool* pool = (struct wl_shm_pool*)_wl_proxy_marshal_flags(
        (struct wl_proxy*)w->shm, 0 /* WL_SHM_CREATE_POOL */, _wl_shm_pool_iface, shm_ver, 0,
        NULL, fd, (int32_t)size);
    if (!pool) { munmap(ptr, size); close(fd); return 0; }
    uint32_t pool_ver = _wl_proxy_get_version((struct wl_proxy*)pool);
    struct wl_buffer* wl_buf = (struct wl_buffer*)_wl_proxy_marshal_flags(
        (struct wl_proxy*)pool, 0 /* WL_SHM_POOL_CREATE_BUFFER */, _wl_buffer_iface, pool_ver, 0,
        NULL, 0, cw, ch, stride, 0 /* WL_SHM_FORMAT_ARGB8888 */);
    _wl_proxy_destroy((struct wl_proxy*)pool);
    munmap(ptr, size);
    close(fd);
    if (!wl_buf) return 0;

    if (!w->custom_cursor_surface) {
        uint32_t comp_ver = _wl_proxy_get_version((struct wl_proxy*)w->compositor);
        w->custom_cursor_surface = (struct wl_surface*)_wl_proxy_marshal_flags(
            (struct wl_proxy*)w->compositor, 0 /* WL_COMPOSITOR_CREATE_SURFACE */, _wl_surface_iface, comp_ver, 0, NULL);
        if (!w->custom_cursor_surface) {
            _wl_proxy_destroy((struct wl_proxy*)wl_buf);
            return 0;
        }
    }
    if (w->custom_cursor_buf && _wl_proxy_destroy) {
        _wl_proxy_destroy((struct wl_proxy*)w->custom_cursor_buf);
    }
    w->custom_cursor_buf = wl_buf;
    _wl_proxy_marshal_flags((struct wl_proxy*)w->custom_cursor_surface, 1 /* ATTACH */, NULL, 1, 0, wl_buf, 0, 0);
    _wl_proxy_marshal_flags((struct wl_proxy*)w->custom_cursor_surface, 2 /* DAMAGE */, NULL, 1, 0, 0, 0, cw, ch);
    _wl_proxy_marshal_flags((struct wl_proxy*)w->custom_cursor_surface, 6 /* COMMIT */, NULL, 1, 0);
    _wl_proxy_marshal_flags((struct wl_proxy*)w->pointer, 0 /* SET_CURSOR */, NULL, 1, 0, w->last_ptr_serial, w->custom_cursor_surface, (int32_t)hot_x, (int32_t)hot_y);
    _wl_display_flush(w->display);
    return 1;
}

long long spec_pal_window_set_min_size(long long handle, long long min_w, long long min_h) {
    SpecWaylandWindow* w = _spec_get_window(handle);
    if (!w) return 0;
    if (w->use_xdg && w->xdg_toplevel) {
        long long sm = _spec_effective_scale_milli(w);
        int32_t lmin_w = (int32_t)((min_w * 1000LL + sm / 2) / (sm > 0 ? sm : 1000LL));
        int32_t lmin_h = (int32_t)((min_h * 1000LL + sm / 2) / (sm > 0 ? sm : 1000LL));
        _wl_proxy_marshal_flags((struct wl_proxy*)w->xdg_toplevel, 8 /* SET_MIN_SIZE */, NULL, 1, 0, lmin_w, lmin_h);
        _wl_display_flush(w->display);
        return 1;
    }
    return 0;
}

long long spec_pal_window_set_app_id(long long handle, long long app_id_cstr) {
    SpecWaylandWindow* w = _spec_get_window(handle);
    if (!w || !app_id_cstr) return 0;
    const char* app_id = (const char*)(intptr_t)app_id_cstr;
    if (w->use_xdg && w->xdg_toplevel) {
        _wl_proxy_marshal_flags((struct wl_proxy*)w->xdg_toplevel, 3 /* SET_APP_ID */, NULL, 1, 0, app_id);
        _wl_display_flush(w->display);
        return 1;
    }
    if (w->frame && _libdecor_frame_set_app_id) {
        _libdecor_frame_set_app_id(w->frame, app_id);
        _wl_display_flush(w->display);
        return 1;
    }
    return 0;
}

long long spec_pal_window_set_icon(long long handle, long long pixels_addr, long long width, long long height) {
    SpecWaylandWindow* w = _spec_get_window(handle);
    if (!w || !pixels_addr || width <= 0 || height <= 0) return 0;
    void* toplevel = w->xdg_toplevel;
    if (!toplevel && w->frame && _libdecor_frame_get_xdg_toplevel) {
        toplevel = _libdecor_frame_get_xdg_toplevel(w->frame);
    }
    if (!w->icon_mgr || !toplevel || !w->shm || !_wl_shm_pool_iface || !_wl_buffer_iface) return 0;
    int iw = (int)width;
    int ih = (int)height;
    int stride = iw * 4;
    size_t size = (size_t)stride * (size_t)ih;
    char tmpl[] = "/tmp/spec_icon_shm_XXXXXX";
    int fd = mkstemp(tmpl);
    if (fd < 0) return 0;
    unlink(tmpl);
    if (ftruncate(fd, (off_t)size) < 0) { close(fd); return 0; }
    void* ptr = mmap(NULL, size, PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
    if (ptr == MAP_FAILED) { close(fd); return 0; }
    memcpy(ptr, (const void*)(intptr_t)pixels_addr, size);
    uint32_t shm_ver = _wl_proxy_get_version((struct wl_proxy*)w->shm);
    struct wl_shm_pool* pool = (struct wl_shm_pool*)_wl_proxy_marshal_flags(
        (struct wl_proxy*)w->shm, 0 /* WL_SHM_CREATE_POOL */, _wl_shm_pool_iface, shm_ver, 0,
        NULL, fd, (int32_t)size);
    if (!pool) { munmap(ptr, size); close(fd); return 0; }
    uint32_t pool_ver = _wl_proxy_get_version((struct wl_proxy*)pool);
    struct wl_buffer* wl_buf = (struct wl_buffer*)_wl_proxy_marshal_flags(
        (struct wl_proxy*)pool, 0 /* WL_SHM_POOL_CREATE_BUFFER */, _wl_buffer_iface, pool_ver, 0,
        NULL, 0, iw, ih, stride, 0 /* WL_SHM_FORMAT_ARGB8888 */);
    _wl_proxy_destroy((struct wl_proxy*)pool);
    munmap(ptr, size);
    close(fd);
    if (!wl_buf) return 0;
    void* icon = _wl_proxy_marshal_flags(
        (struct wl_proxy*)w->icon_mgr, 1 /* CREATE_ICON */,
        (const struct wl_interface*)&_spec_xdg_icon_iface_def, 1, 0, NULL);
    if (icon) {
        _wl_proxy_marshal_flags((struct wl_proxy*)icon, 2 /* ADD_BUFFER */, NULL, 1, 0, wl_buf, 1);
        _wl_proxy_marshal_flags((struct wl_proxy*)w->icon_mgr, 2 /* SET_ICON */, NULL, 1, 0, toplevel, icon);
        _wl_proxy_marshal_flags((struct wl_proxy*)icon, 0 /* DESTROY */, NULL, 1, 1);
        _wl_display_flush(w->display);
        return 1;
    }
    _wl_proxy_destroy((struct wl_proxy*)wl_buf);
    return 0;
}

long long spec_pal_window_set_intercept_close(long long handle, long long enabled) {
    SpecWaylandWindow* w = _spec_get_window(handle);
    if (!w) return 0;
    w->intercept_close = enabled != 0;
    if (!w->intercept_close) w->close_requested = false;
    return 1;
}

long long spec_pal_window_consume_close_request(long long handle) {
    SpecWaylandWindow* w = _spec_get_window(handle);
    if (!w || !w->close_requested) return 0;
    w->close_requested = false;
    return 1;
}

long long spec_pal_window_screen_width(long long handle) {
    SpecWaylandWindow* w = _spec_get_window(handle);
    return (w && w->output_mode_w > 0) ? (long long)w->output_mode_w : 1920;
}

long long spec_pal_window_screen_height(long long handle) {
    SpecWaylandWindow* w = _spec_get_window(handle);
    return (w && w->output_mode_h > 0) ? (long long)w->output_mode_h : 1080;
}

long long spec_pal_window_set_size(long long handle, long long width, long long height) {
    SpecWaylandWindow* w = _spec_get_window(handle);
    if (!w || width <= 0 || height <= 0) return 0;
    long long sm = _spec_effective_scale_milli(w);
    if (sm <= 0) sm = 1000;
    w->logical_w = (int)((width * 1000LL + sm / 2) / sm);
    w->logical_h = (int)((height * 1000LL + sm / 2) / sm);
    if (w->logical_w <= 0) w->logical_w = 1;
    if (w->logical_h <= 0) w->logical_h = 1;
    w->pending_w = w->logical_w;
    w->pending_h = w->logical_h;
    w->requested_w = w->logical_w;
    w->requested_h = w->logical_h;
    w->requested_guard = 4;
    _spec_sync_buffer_scale_and_size(w);
    if (w->configured && !w->use_xdg && w->frame && _libdecor_state_new && _libdecor_frame_commit && _libdecor_state_free) {
        if (!w->use_vulkan && w->buffer) {
            uint32_t sv = _wl_proxy_get_version((struct wl_proxy*)w->surface);
            if (w->viewport && w->logical_w > 0 && w->logical_h > 0) {
                _wl_proxy_marshal_flags((struct wl_proxy*)w->viewport, 2 /* SET_DESTINATION */, NULL, 1, 0, (int32_t)w->logical_w, (int32_t)w->logical_h);
            }
            _wl_proxy_marshal_flags((struct wl_proxy*)w->surface, 1 /* WL_SURFACE_ATTACH */, NULL, sv, 0, w->buffer, 0, 0);
            if (sv >= 4) {
                _wl_proxy_marshal_flags((struct wl_proxy*)w->surface, 9 /* WL_SURFACE_DAMAGE_BUFFER */, NULL, sv, 0, 0, 0, w->width, w->height);
            }
        }
        struct libdecor_state* st = _libdecor_state_new(w->logical_w, w->logical_h);
        _libdecor_frame_commit(w->frame, st, NULL);
        _libdecor_state_free(st);
        _wl_display_roundtrip(w->display);
    } else if (w->configured && !w->use_vulkan && w->buffer) {
        _spec_surface_present(w);
        _wl_display_roundtrip(w->display);
    }
    w->requested_guard = 0;
    _wl_display_flush(w->display);
    return 1;
}

long long spec_pal_window_center(long long handle) {
    (void)handle;
    return 0;
}

long long spec_pal_window_maximize(long long handle) {
    SpecWaylandWindow* w = _spec_get_window(handle);
    if (!w) return 0;
    if (w->use_xdg && w->xdg_toplevel) {
        _wl_proxy_marshal_flags((struct wl_proxy*)w->xdg_toplevel, 9 /* SET_MAXIMIZED */, NULL, 1, 0);
        _wl_display_flush(w->display);
        return 1;
    }
    return 0;
}

long long spec_pal_window_start_move(long long handle) {
    SpecWaylandWindow* w = _spec_get_window(handle);
    if (!w || !w->seat || !w->last_input_serial) return 0;
    if (w->use_xdg && w->xdg_toplevel) {
        _wl_proxy_marshal_flags((struct wl_proxy*)w->xdg_toplevel, 5 /* MOVE */, NULL, 1, 0, w->seat, w->last_input_serial);
        _wl_display_flush(w->display);
        return 1;
    }
    if (w->frame && _libdecor_frame_move) {
        _libdecor_frame_move(w->frame, w->seat, w->last_input_serial);
        _wl_display_flush(w->display);
        return 1;
    }
    return 0;
}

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

#elif defined(_WIN32)

#include <directmanipulation.h>

#ifndef WM_DPICHANGED
#define WM_DPICHANGED 0x02E0
#endif
#ifndef WM_POINTERUPDATE
#define WM_POINTERUPDATE 0x0245
#endif
#ifndef WM_POINTERDOWN
#define WM_POINTERDOWN 0x0246
#endif
#ifndef WM_POINTERUP
#define WM_POINTERUP 0x0247
#endif
#ifndef WM_POINTERCAPTURECHANGED
#define WM_POINTERCAPTURECHANGED 0x024C
#endif
#ifndef DM_POINTERHITTEST
#define DM_POINTERHITTEST 0x0250
#endif
#ifndef PT_TOUCH
#define PT_TOUCH 2
#endif
#ifndef PT_TOUCHPAD
#define PT_TOUCHPAD 5
#endif

static const GUID _spec_CLSID_DirectManipulationManager = { 0x54e211b6, 0x3650, 0x4f75, { 0x83, 0x34, 0xfa, 0x35, 0x95, 0x98, 0xe1, 0xc5 } };
static const GUID _spec_IID_IDirectManipulationManager = { 0xfbf5d3b4, 0x70c7, 0x4163, { 0x93, 0x22, 0x5a, 0x6f, 0x66, 0x0d, 0x6f, 0xbc } };
static const GUID _spec_IID_IDirectManipulationUpdateManager = { 0xb0ae62fd, 0xbe34, 0x46e7, { 0x9c, 0xaa, 0xd3, 0x61, 0xfa, 0xcb, 0xb9, 0xcc } };
static const GUID _spec_IID_IDirectManipulationViewport = { 0x28b85a3d, 0x60a0, 0x48bd, { 0x9b, 0xa1, 0x5c, 0xe8, 0xd9, 0xea, 0x3a, 0x6d } };
static const GUID _spec_IID_IDirectManipulationViewportEventHandler = { 0x952121da, 0xd69f, 0x45f9, { 0xb0, 0xf9, 0xf2, 0x39, 0x44, 0x32, 0x1a, 0x6d } };
static const GUID _spec_IID_IDirectManipulationContent = { 0xb89962cb, 0x3d89, 0x442b, { 0xbb, 0x58, 0x50, 0x98, 0xfa, 0x0f, 0x9f, 0x16 } };
static const GUID _spec_IID_IUnknown = { 0x00000000, 0x0000, 0x0000, { 0xc0, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x46 } };

#define SPEC_WIN32_MAX_WINDOWS 32

typedef struct {
    int32_t kind;
    int32_t a;
    int32_t b;
    int32_t c;
    int32_t d;
} SpecWin32Event;

typedef struct {
    bool active;
    bool closed;
    bool intercept_close;
    bool close_requested;
    bool pointer_down;
    bool pointer_on_surface;
    bool has_click;
    bool has_right_click;
    HWND hwnd;
    HINSTANCE hinst;
    HCURSOR cur_cursor;
    HCURSOR custom_cursor;
    HCURSOR hidden_cursor;
    HICON cur_icon;
    bool has_compositor_size;
    long long req_w;
    long long req_h;
    int width;
    int height;
    int min_w;
    int min_h;
    int dpi;
    int pointer_x;
    int pointer_y;
    int click_x;
    int click_y;
    int right_click_x;
    int right_click_y;
    int scroll_x;
    int scroll_y;
    int wheel_rem_x;
    int wheel_rem_y;
    int mods;
    uint16_t high_surrogate;
    int* key_queue;
    size_t key_len;
    size_t key_cap;
    int* char_queue;
    size_t char_len;
    size_t char_cap;
    SpecWin32Event* ev_queue;
    int ev_head;
    int ev_tail;
    int ev_cap;
    SpecDropQueue drop_q;
    char* clip_buf;
    void* last_pixels;
    int last_pix_w;
    int last_pix_h;
    size_t last_pix_cap;
    bool layered;
    IDirectManipulationManager* dm_mgr;
    IDirectManipulationUpdateManager* dm_update;
    IDirectManipulationViewport* dm_vp;
    void* dm_handler;
    DWORD dm_cookie;
    bool dm_active;
    bool dm_pinching;
    int dm_last_permille;
    float dm_last_tx;
    float dm_last_ty;
} SpecWin32Window;

static SpecWin32Window _spec_win32_windows[SPEC_WIN32_MAX_WINDOWS];
static bool _spec_win32_class_reg = false;
static bool _spec_win32_dpi_init = false;
static LPVOID _spec_main_fiber = NULL;
static LPVOID _spec_msg_fiber = NULL;
static bool _spec_in_modal_loop = false;
static DWORD _spec_modal_timeout_ms = 0;

static SpecWin32Window* _spec_win32_get(long long handle) {
    if (handle <= 0 || handle > SPEC_WIN32_MAX_WINDOWS) return NULL;
    SpecWin32Window* w = &_spec_win32_windows[handle - 1];
    return w->active ? w : NULL;
}

typedef DWORD SpecWin32PointerInputType;
typedef struct {
    SpecWin32PointerInputType pointerType;
    UINT32 pointerId;
    UINT32 frameId;
    UINT32 pointerFlags;
    HANDLE sourceDevice;
    HWND hwndTarget;
    POINT ptPixelLocation;
    POINT ptHimetricLocation;
    POINT ptPixelLocationRaw;
    POINT ptHimetricLocationRaw;
    DWORD dwTime;
    UINT32 historyCount;
    INT32 InputData;
    DWORD dwKeyStates;
    UINT64 PerformanceCount;
    int ButtonChangeType;
} SpecWin32PointerInfo;

typedef BOOL (WINAPI *SpecGetPointerTypeFn)(UINT32 pointerId, SpecWin32PointerInputType* pointerType);
typedef BOOL (WINAPI *SpecGetPointerInfoFn)(UINT32 pointerId, SpecWin32PointerInfo* pointerInfo);
typedef HRESULT (WINAPI *SpecCoInitializeExFn)(LPVOID pvReserved, DWORD dwCoInit);
typedef HRESULT (WINAPI *SpecCoCreateInstanceFn)(REFCLSID rclsid, LPUNKNOWN pUnkOuter, DWORD dwClsContext, REFIID riid, LPVOID* ppv);

static SpecGetPointerTypeFn _spec_GetPointerType = NULL;
static SpecGetPointerInfoFn _spec_GetPointerInfo = NULL;
static bool _spec_pointer_api_init = false;

static void _spec_win32_init_pointer_api(void) {
    if (_spec_pointer_api_init) return;
    _spec_pointer_api_init = true;
    HMODULE u32 = GetModuleHandleW(L"user32.dll");
    if (u32) {
        _spec_GetPointerType = (SpecGetPointerTypeFn)(void*)GetProcAddress(u32, "GetPointerType");
        _spec_GetPointerInfo = (SpecGetPointerInfoFn)(void*)GetProcAddress(u32, "GetPointerInfo");
    }
}

typedef struct {
    const IDirectManipulationViewportEventHandlerVtbl* lpVtbl;
    LONG ref_count;
    SpecWin32Window* win;
} SpecWin32DmHandler;

static void _spec_win32_push_event(SpecWin32Window* w, int32_t kind, int32_t a, int32_t b, int32_t c, int32_t d);

static HRESULT STDMETHODCALLTYPE _spec_dm_qi(IDirectManipulationViewportEventHandler* This, REFIID riid, void** ppv) {
    if (!ppv) return E_POINTER;
    if (IsEqualGUID(riid, &_spec_IID_IUnknown) || IsEqualGUID(riid, &_spec_IID_IDirectManipulationViewportEventHandler)) {
        *ppv = This;
        This->lpVtbl->AddRef(This);
        return S_OK;
    }
    *ppv = NULL;
    return E_NOINTERFACE;
}

static ULONG STDMETHODCALLTYPE _spec_dm_addref(IDirectManipulationViewportEventHandler* This) {
    SpecWin32DmHandler* h = (SpecWin32DmHandler*)This;
    return (ULONG)InterlockedIncrement(&h->ref_count);
}

static ULONG STDMETHODCALLTYPE _spec_dm_release(IDirectManipulationViewportEventHandler* This) {
    SpecWin32DmHandler* h = (SpecWin32DmHandler*)This;
    ULONG rc = (ULONG)InterlockedDecrement(&h->ref_count);
    if (rc == 0) free(h);
    return rc;
}

static HRESULT STDMETHODCALLTYPE _spec_dm_status(IDirectManipulationViewportEventHandler* This, IDirectManipulationViewport* viewport, DIRECTMANIPULATION_STATUS current, DIRECTMANIPULATION_STATUS previous) {
    (void)previous;
    SpecWin32DmHandler* h = (SpecWin32DmHandler*)This;
    SpecWin32Window* w = h ? h->win : NULL;
    if (!w || !w->active) return S_OK;
    if (current == DIRECTMANIPULATION_RUNNING && !w->dm_active) {
        w->dm_active = true;
        w->dm_pinching = false;
        w->dm_last_permille = 1000;
        w->dm_last_tx = 0.0f;
        w->dm_last_ty = 0.0f;
    } else if ((current == DIRECTMANIPULATION_READY || current == DIRECTMANIPULATION_ENABLED || current == DIRECTMANIPULATION_SUSPENDED) && w->dm_active) {
        w->dm_active = false;
        if (w->dm_pinching) {
            w->dm_pinching = false;
            _spec_win32_push_event(w, 12, 2, 1000, 0, 0);
        }
        if (viewport) {
            float vw = (float)(w->width > 0 ? w->width : 1);
            float vh = (float)(w->height > 0 ? w->height : 1);
            viewport->lpVtbl->ZoomToRect(viewport, 0.0f, 0.0f, vw, vh, FALSE);
        }
    }
    return S_OK;
}

static HRESULT STDMETHODCALLTYPE _spec_dm_vp_updated(IDirectManipulationViewportEventHandler* This, IDirectManipulationViewport* viewport) {
    (void)This; (void)viewport;
    return S_OK;
}

static HRESULT STDMETHODCALLTYPE _spec_dm_content_updated(IDirectManipulationViewportEventHandler* This, IDirectManipulationViewport* viewport, IDirectManipulationContent* content) {
    (void)viewport;
    SpecWin32DmHandler* h = (SpecWin32DmHandler*)This;
    SpecWin32Window* w = h ? h->win : NULL;
    if (!w || !w->active || !w->dm_active || !content) return S_OK;
    float m[6] = { 1.0f, 0.0f, 0.0f, 1.0f, 0.0f, 0.0f };
    if (SUCCEEDED(content->lpVtbl->GetContentTransform(content, m, 6))) {
        float scale = m[0];
        float tx = m[4];
        float ty = m[5];
        float dxf = tx - w->dm_last_tx;
        float dyf = ty - w->dm_last_ty;
        int dx = (int)(dxf + (dxf >= 0.0f ? 0.5f : -0.5f));
        int dy = (int)(dyf + (dyf >= 0.0f ? 0.5f : -0.5f));
        w->dm_last_tx += (float)dx;
        w->dm_last_ty += (float)dy;
        float ds = scale - 1.0f;
        if (ds < 0.0f) ds = -ds;
        if (!w->dm_pinching && ds > 0.005f) {
            w->dm_pinching = true;
            w->dm_last_permille = 1000;
            _spec_win32_push_event(w, 12, 0, 1000, 2, 0);
        }
        if (w->dm_pinching) {
            if (scale > 0.01f) {
                int permille = (int)(scale * 1000.0f + 0.5f);
                if (permille != w->dm_last_permille || dx != 0 || dy != 0) {
                    w->dm_last_permille = permille;
                    _spec_win32_push_event(w, 12, 1, permille, dx, dy);
                }
            }
        } else {
            if (dy != 0) {
                int ady = -dy;
                w->scroll_y += ady;
                _spec_win32_push_event(w, 3, 0, ady, 1, 0);
            }
            if (dx != 0) {
                int adx = -dx;
                w->scroll_x += adx;
                _spec_win32_push_event(w, 3, 1, adx, 1, 0);
            }
        }
    }
    return S_OK;
}

static const IDirectManipulationViewportEventHandlerVtbl _spec_dm_handler_vtbl = {
    _spec_dm_qi,
    _spec_dm_addref,
    _spec_dm_release,
    _spec_dm_status,
    _spec_dm_vp_updated,
    _spec_dm_content_updated
};

static void _spec_win32_dm_init(SpecWin32Window* w) {
    if (!w || !w->hwnd) return;
    _spec_win32_init_pointer_api();
    HMODULE ole32 = LoadLibraryW(L"ole32.dll");
    if (!ole32) return;
    SpecCoInitializeExFn co_init = (SpecCoInitializeExFn)(void*)GetProcAddress(ole32, "CoInitializeEx");
    SpecCoCreateInstanceFn co_create = (SpecCoCreateInstanceFn)(void*)GetProcAddress(ole32, "CoCreateInstance");
    if (!co_init || !co_create) return;
    co_init(NULL, 0x2 /* COINIT_APARTMENTTHREADED */);

    IDirectManipulationManager* mgr = NULL;
    if (FAILED(co_create(&_spec_CLSID_DirectManipulationManager, NULL, 1 /* CLSCTX_INPROC_SERVER */, &_spec_IID_IDirectManipulationManager, (void**)&mgr)) || !mgr) {
        return;
    }
    IDirectManipulationUpdateManager* upd = NULL;
    IDirectManipulationViewport* vp = NULL;
    if (FAILED(mgr->lpVtbl->GetUpdateManager(mgr, &_spec_IID_IDirectManipulationUpdateManager, (void**)&upd)) || !upd ||
        FAILED(mgr->lpVtbl->CreateViewport(mgr, NULL, w->hwnd, &_spec_IID_IDirectManipulationViewport, (void**)&vp)) || !vp) {
        if (vp) vp->lpVtbl->Release(vp);
        if (upd) upd->lpVtbl->Release(upd);
        mgr->lpVtbl->Release(mgr);
        return;
    }

    DIRECTMANIPULATION_CONFIGURATION cfg = (DIRECTMANIPULATION_CONFIGURATION)(
        DIRECTMANIPULATION_CONFIGURATION_INTERACTION |
        DIRECTMANIPULATION_CONFIGURATION_TRANSLATION_X |
        DIRECTMANIPULATION_CONFIGURATION_TRANSLATION_Y |
        DIRECTMANIPULATION_CONFIGURATION_SCALING
    );
    vp->lpVtbl->ActivateConfiguration(vp, cfg);
    vp->lpVtbl->SetViewportOptions(vp, DIRECTMANIPULATION_VIEWPORT_OPTIONS_MANUALUPDATE);
    RECT vrc = { 0, 0, w->width > 0 ? w->width : 1, w->height > 0 ? w->height : 1 };
    vp->lpVtbl->SetViewportRect(vp, &vrc);
    IDirectManipulationContent* content = NULL;
    if (SUCCEEDED(vp->lpVtbl->GetPrimaryContent(vp, &_spec_IID_IDirectManipulationContent, (void**)&content)) && content) {
        RECT crc = { -100000, -100000, 100000, 100000 };
        content->lpVtbl->SetContentRect(content, &crc);
        content->lpVtbl->Release(content);
    }

    SpecWin32DmHandler* handler = (SpecWin32DmHandler*)calloc(1, sizeof(SpecWin32DmHandler));
    if (handler) {
        handler->lpVtbl = &_spec_dm_handler_vtbl;
        handler->ref_count = 1;
        handler->win = w;
        DWORD cookie = 0;
        if (SUCCEEDED(vp->lpVtbl->AddEventHandler(vp, w->hwnd, (IDirectManipulationViewportEventHandler*)handler, &cookie))) {
            w->dm_handler = handler;
            w->dm_cookie = cookie;
        } else {
            free(handler);
        }
    }
    vp->lpVtbl->Enable(vp);
    mgr->lpVtbl->Activate(mgr, w->hwnd);
    w->dm_mgr = mgr;
    w->dm_update = upd;
    w->dm_vp = vp;
}

static void _spec_win32_dm_shutdown(SpecWin32Window* w) {
    if (!w) return;
    if (w->dm_vp) {
        if (w->dm_cookie) {
            w->dm_vp->lpVtbl->RemoveEventHandler(w->dm_vp, w->dm_cookie);
            w->dm_cookie = 0;
        }
        w->dm_vp->lpVtbl->Disable(w->dm_vp);
        w->dm_vp->lpVtbl->Release(w->dm_vp);
        w->dm_vp = NULL;
    }
    if (w->dm_handler) {
        SpecWin32DmHandler* h = (SpecWin32DmHandler*)w->dm_handler;
        h->win = NULL;
        ((IDirectManipulationViewportEventHandler*)h)->lpVtbl->Release((IDirectManipulationViewportEventHandler*)h);
        w->dm_handler = NULL;
    }
    if (w->dm_update) {
        w->dm_update->lpVtbl->Release(w->dm_update);
        w->dm_update = NULL;
    }
    if (w->dm_mgr) {
        if (w->hwnd) w->dm_mgr->lpVtbl->Deactivate(w->dm_mgr, w->hwnd);
        w->dm_mgr->lpVtbl->Release(w->dm_mgr);
        w->dm_mgr = NULL;
    }
}

static void _spec_win32_push_key(SpecWin32Window* w, int code) {
    if (!w || code <= 0) return;
    if (w->key_len >= w->key_cap) {
        size_t new_cap = w->key_cap == 0 ? 16 : w->key_cap * 2;
        int* next = (int*)realloc(w->key_queue, new_cap * sizeof(int));
        if (!next) return;
        w->key_queue = next;
        w->key_cap = new_cap;
    }
    w->key_queue[w->key_len++] = code;
}

static void _spec_win32_push_char(SpecWin32Window* w, int cp) {
    if (!w || cp <= 0) return;
    if (w->char_len >= w->char_cap) {
        size_t new_cap = w->char_cap == 0 ? 16 : w->char_cap * 2;
        int* next = (int*)realloc(w->char_queue, new_cap * sizeof(int));
        if (!next) return;
        w->char_queue = next;
        w->char_cap = new_cap;
    }
    w->char_queue[w->char_len++] = cp;
}

static void _spec_win32_push_event(SpecWin32Window* w, int32_t kind, int32_t a, int32_t b, int32_t c, int32_t d) {
    if (!w) return;
    if (!w->ev_queue) {
        w->ev_cap = 64;
        w->ev_queue = (SpecWin32Event*)malloc(sizeof(SpecWin32Event) * (size_t)w->ev_cap);
        if (!w->ev_queue) return;
        w->ev_head = 0;
        w->ev_tail = 0;
    }
    int count = (w->ev_tail - w->ev_head + w->ev_cap) % w->ev_cap;
    if (count + 1 >= w->ev_cap) {
        int new_cap = w->ev_cap * 2;
        SpecWin32Event* next = (SpecWin32Event*)malloc(sizeof(SpecWin32Event) * (size_t)new_cap);
        if (!next) return;
        for (int i = 0; i < count; i++) {
            next[i] = w->ev_queue[(w->ev_head + i) % w->ev_cap];
        }
        free(w->ev_queue);
        w->ev_queue = next;
        w->ev_cap = new_cap;
        w->ev_head = 0;
        w->ev_tail = count;
    }
    w->ev_queue[w->ev_tail].kind = kind;
    w->ev_queue[w->ev_tail].a = a;
    w->ev_queue[w->ev_tail].b = b;
    w->ev_queue[w->ev_tail].c = c;
    w->ev_queue[w->ev_tail].d = d;
    w->ev_tail = (w->ev_tail + 1) % w->ev_cap;
}

static int _spec_win32_mods(void) {
    int m = 0;
    if (GetKeyState(VK_SHIFT) & 0x8000) m |= 1;
    if (GetKeyState(VK_CONTROL) & 0x8000) m |= 2;
    if (GetKeyState(VK_MENU) & 0x8000) m |= 4;
    if ((GetKeyState(VK_LWIN) & 0x8000) || (GetKeyState(VK_RWIN) & 0x8000)) m |= 8;
    return m;
}

static int _spec_win32_vk_to_nav(WPARAM vk) {
    switch (vk) {
        case VK_ESCAPE: return 27;
        case VK_RETURN: return 13;
        case VK_BACK:   return 8;
        case VK_TAB:    return 9;
        case VK_DELETE: return 127;
        case VK_UP:     return 1001;
        case VK_DOWN:   return 1002;
        case VK_LEFT:   return 1003;
        case VK_RIGHT:  return 1004;
        case VK_HOME:   return 1005;
        case VK_END:    return 1006;
        case VK_PRIOR:  return 1007;
        case VK_NEXT:   return 1008;
        default: break;
    }
    if (vk >= 'A' && vk <= 'Z') return (int)(vk - 'A' + 'a');
    if (vk >= '0' && vk <= '9') return (int)vk;
    if (vk == VK_SPACE) return ' ';
    UINT ch = MapVirtualKeyW((UINT)vk, MAPVK_VK_TO_CHAR) & 0xFFFFU;
    if (ch >= 32 && ch < 127) return (int)ch;
    return 0;
}

static int _spec_win32_compute_dpi(HWND hwnd) {
    const char* env = getenv("SPEC_UI_SCALE");
    if (env && *env) {
        double v = atof(env);
        if (v > 0.25 && v < 8.0) return (int)(v * 96.0 + 0.5);
    }
    HMODULE shcore = LoadLibraryA("shcore.dll");
    if (shcore) {
        typedef HRESULT (WINAPI *PFN_GetDpiForMonitor)(HMONITOR, int, UINT*, UINT*);
        PFN_GetDpiForMonitor pGetMonDpi = (PFN_GetDpiForMonitor)GetProcAddress(shcore, "GetDpiForMonitor");
        if (pGetMonDpi) {
            HMONITOR mon = MonitorFromWindow(hwnd, MONITOR_DEFAULTTONEAREST);
            if (mon) {
                UINT dpiX = 0, dpiY = 0;
                int primaryType = _spec_physical_dpi_mode ? 2 /* MDT_RAW_DPI */ : 0 /* MDT_EFFECTIVE_DPI */;
                if (pGetMonDpi(mon, primaryType, &dpiX, &dpiY) == 0 && dpiX > 0) {
                    FreeLibrary(shcore);
                    return (int)dpiX;
                }
                if (_spec_physical_dpi_mode && pGetMonDpi(mon, 0 /* MDT_EFFECTIVE_DPI */, &dpiX, &dpiY) == 0 && dpiX > 0) {
                    FreeLibrary(shcore);
                    return (int)dpiX;
                }
            }
        }
        FreeLibrary(shcore);
    }
    HDC hdc = GetDC(hwnd);
    if (hdc) {
        int horz_res = GetDeviceCaps(hdc, HORZRES);
        int horz_mm = GetDeviceCaps(hdc, HORZSIZE);
        if (horz_res > 0 && horz_mm > 0) {
            double phys_dpi = ((double)horz_res * 25.4) / (double)horz_mm;
            if (phys_dpi > 0.0) {
                ReleaseDC(hwnd, hdc);
                return (int)(phys_dpi + 0.5);
            }
        }
        int cap_dpi = GetDeviceCaps(hdc, LOGPIXELSX);
        ReleaseDC(hwnd, hdc);
        if (cap_dpi > 0) return cap_dpi;
    }
    HMODULE u32 = GetModuleHandleA("user32.dll");
    if (u32) {
        typedef UINT (WINAPI *PFN_GetDpiForWindow)(HWND);
        PFN_GetDpiForWindow pGetDpi = (PFN_GetDpiForWindow)GetProcAddress(u32, "GetDpiForWindow");
        if (pGetDpi) {
            UINT dpi = pGetDpi(hwnd);
            if (dpi > 0) return (int)dpi;
        }
    }
    return 96;
}

static LRESULT CALLBACK _spec_win32_wndproc(HWND hwnd, UINT msg, WPARAM wp, LPARAM lp) {
    SpecWin32Window* w = (SpecWin32Window*)GetWindowLongPtrW(hwnd, GWLP_USERDATA);
    if (!w) return DefWindowProcW(hwnd, msg, wp, lp);

    switch (msg) {
        case WM_CLOSE:
            if (w->intercept_close) {
                w->close_requested = true;
                return 0;
            }
            w->closed = true;
            return 0;
        case WM_DESTROY:
            w->closed = true;
            return 0;
        case WM_ERASEBKGND:
            return 1;
        case WM_DROPFILES: {
            HDROP hDrop = (HDROP)wp;
            POINT pt;
            pt.x = 0;
            pt.y = 0;
            DragQueryPoint(hDrop, &pt);
            UINT count = DragQueryFileW(hDrop, 0xFFFFFFFFu, NULL, 0);
            for (UINT i = 0; i < count; i++) {
                UINT wlen = DragQueryFileW(hDrop, i, NULL, 0);
                if (wlen > 0) {
                    wchar_t* wbuf = (wchar_t*)malloc(((size_t)wlen + 1) * sizeof(wchar_t));
                    if (wbuf) {
                        if (DragQueryFileW(hDrop, i, wbuf, wlen + 1) > 0) {
                            int ulen = WideCharToMultiByte(CP_UTF8, 0, wbuf, -1, NULL, 0, NULL, NULL);
                            if (ulen > 1) {
                                char* ubuf = (char*)malloc((size_t)ulen);
                                if (ubuf) {
                                    WideCharToMultiByte(CP_UTF8, 0, wbuf, -1, ubuf, ulen, NULL, NULL);
                                    _spec_drop_queue_push(&w->drop_q, ubuf);
                                    _spec_win32_push_event(w, 13, (int32_t)pt.x, (int32_t)pt.y, 0, 0);
                                    free(ubuf);
                                }
                            }
                        }
                        free(wbuf);
                    }
                }
            }
            DragFinish(hDrop);
            return 0;
        }
        case WM_PAINT: {
            if (w->layered) {
                ValidateRect(hwnd, NULL);
                return 0;
            }
            PAINTSTRUCT ps;
            HDC hdc = BeginPaint(hwnd, &ps);
            if (hdc && w->last_pixels && w->last_pix_w > 0 && w->last_pix_h > 0) {
                BITMAPINFO bmi;
                memset(&bmi, 0, sizeof(bmi));
                bmi.bmiHeader.biSize = sizeof(BITMAPINFOHEADER);
                bmi.bmiHeader.biWidth = (LONG)w->last_pix_w;
                bmi.bmiHeader.biHeight = -(LONG)w->last_pix_h;
                bmi.bmiHeader.biPlanes = 1;
                bmi.bmiHeader.biBitCount = 32;
                bmi.bmiHeader.biCompression = BI_RGB;
                int dst_w = w->width > 0 ? w->width : w->last_pix_w;
                int dst_h = w->height > 0 ? w->height : w->last_pix_h;
                StretchDIBits(
                    hdc, 0, 0, dst_w, dst_h,
                    0, 0, w->last_pix_w, w->last_pix_h,
                    w->last_pixels, &bmi, DIB_RGB_COLORS, SRCCOPY
                );
            }
            EndPaint(hwnd, &ps);
            return 0;
        }
        case WM_ENTERSIZEMOVE:
            _spec_in_modal_loop = true;
            SetTimer(hwnd, 1, 16, NULL);
            return 0;
        case WM_EXITSIZEMOVE:
            KillTimer(hwnd, 1);
            _spec_in_modal_loop = false;
            return 0;
        case WM_SIZE:
            w->width = (int)LOWORD(lp);
            w->height = (int)HIWORD(lp);
            if (w->dm_vp && w->width > 0 && w->height > 0) {
                RECT vrc = { 0, 0, w->width, w->height };
                w->dm_vp->lpVtbl->SetViewportRect(w->dm_vp, &vrc);
            }
            if (_spec_in_modal_loop && _spec_main_fiber) {
                SwitchToFiber(_spec_main_fiber);
            }
            return 0;
        case WM_TIMER:
            if (wp == 1 && _spec_in_modal_loop && _spec_main_fiber) {
                SwitchToFiber(_spec_main_fiber);
                return 0;
            }
            break;
        case WM_DPICHANGED: {
            w->dpi = _spec_win32_compute_dpi(hwnd);
            RECT* pr = (RECT*)lp;
            if (pr) {
                SetWindowPos(hwnd, NULL, pr->left, pr->top, pr->right - pr->left, pr->bottom - pr->top, SWP_NOZORDER | SWP_NOACTIVATE);
            }
            return 0;
        }
        case WM_GETMINMAXINFO: {
            if (w->min_w > 0 || w->min_h > 0) {
                MINMAXINFO* mmi = (MINMAXINFO*)lp;
                RECT rc = { 0, 0, w->min_w > 0 ? w->min_w : 1, w->min_h > 0 ? w->min_h : 1 };
                DWORD style = (DWORD)GetWindowLongPtrW(hwnd, GWL_STYLE);
                DWORD exStyle = (DWORD)GetWindowLongPtrW(hwnd, GWL_EXSTYLE);
                AdjustWindowRectEx(&rc, style, FALSE, exStyle);
                if (w->min_w > 0) mmi->ptMinTrackSize.x = rc.right - rc.left;
                if (w->min_h > 0) mmi->ptMinTrackSize.y = rc.bottom - rc.top;
                return 0;
            }
            break;
        }
        case WM_SETFOCUS:
            _spec_win32_push_event(w, 11, 1, 0, 0, 0);
            return 0;
        case WM_KILLFOCUS:
            _spec_win32_push_event(w, 11, 0, 0, 0, 0);
            return 0;
        case WM_MOUSEMOVE: {
            int x = (int)(short)LOWORD(lp);
            int y = (int)(short)HIWORD(lp);
            if (!w->pointer_on_surface) {
                TRACKMOUSEEVENT tme;
                memset(&tme, 0, sizeof(tme));
                tme.cbSize = sizeof(tme);
                tme.dwFlags = TME_LEAVE;
                tme.hwndTrack = hwnd;
                TrackMouseEvent(&tme);
                w->pointer_on_surface = true;
                _spec_win32_push_event(w, 10, 1, x, y, 0);
            }
            w->pointer_x = x;
            w->pointer_y = y;
            _spec_win32_push_event(w, 1, x, y, 0, 0);
            return 0;
        }
        case WM_MOUSELEAVE:
            w->pointer_on_surface = false;
            _spec_win32_push_event(w, 10, 0, w->pointer_x, w->pointer_y, 0);
            return 0;
        case WM_LBUTTONDOWN:
        case WM_LBUTTONUP:
        case WM_RBUTTONDOWN:
        case WM_RBUTTONUP:
        case WM_MBUTTONDOWN:
        case WM_MBUTTONUP: {
            int x = (int)(short)LOWORD(lp);
            int y = (int)(short)HIWORD(lp);
            w->pointer_x = x;
            w->pointer_y = y;
            int32_t btn = 0x110;
            if (msg == WM_RBUTTONDOWN || msg == WM_RBUTTONUP) btn = 0x111;
            else if (msg == WM_MBUTTONDOWN || msg == WM_MBUTTONUP) btn = 0x112;
            int32_t state = (msg == WM_LBUTTONDOWN || msg == WM_RBUTTONDOWN || msg == WM_MBUTTONDOWN) ? 1 : 0;
            _spec_win32_push_event(w, 2, btn, state, x, y);
            if (btn == 0x110) {
                if (state == 1) {
                    SetCapture(hwnd);
                    w->pointer_down = true;
                    w->has_click = true;
                    w->click_x = x;
                    w->click_y = y;
                } else {
                    ReleaseCapture();
                    w->pointer_down = false;
                }
            } else if (btn == 0x111 && state == 1) {
                w->has_right_click = true;
                w->right_click_x = x;
                w->right_click_y = y;
            }
            return 0;
        }
        case WM_MOUSEWHEEL: {
            int raw = -(int)(short)HIWORD(wp);
            int axis = (GetKeyState(VK_SHIFT) & 0x8000) ? 1 : 0;
            int precise = (raw % 120 != 0) ? 1 : 0;
            int delta = 0;
            if (axis == 1) {
                w->wheel_rem_x += raw;
                delta = w->wheel_rem_x / 12;
                w->wheel_rem_x -= delta * 12;
                w->scroll_x += delta;
            } else {
                w->wheel_rem_y += raw;
                delta = w->wheel_rem_y / 12;
                w->wheel_rem_y -= delta * 12;
                w->scroll_y += delta;
            }
            if (delta != 0) _spec_win32_push_event(w, 3, axis, delta, precise, 0);
            return 0;
        }
        case WM_MOUSEHWHEEL: {
            int raw = (int)(short)HIWORD(wp);
            int precise = (raw % 120 != 0) ? 1 : 0;
            w->wheel_rem_x += raw;
            int delta = w->wheel_rem_x / 12;
            w->wheel_rem_x -= delta * 12;
            w->scroll_x += delta;
            if (delta != 0) _spec_win32_push_event(w, 3, 1, delta, precise, 0);
            return 0;
        }
        case DM_POINTERHITTEST: {
            if (w->dm_vp && _spec_GetPointerType) {
                UINT32 pid = (UINT32)LOWORD(wp);
                SpecWin32PointerInputType pt = 0;
                if (_spec_GetPointerType(pid, &pt) && pt == PT_TOUCHPAD) {
                    w->dm_vp->lpVtbl->SetContact(w->dm_vp, pid);
                    return 0;
                }
            }
            break;
        }
        case WM_POINTERDOWN: {
            if (_spec_GetPointerType && _spec_GetPointerInfo) {
                UINT32 pid = (UINT32)LOWORD(wp);
                SpecWin32PointerInputType pt = 0;
                SpecWin32PointerInfo pi;
                if (_spec_GetPointerType(pid, &pt) && pt == PT_TOUCH && _spec_GetPointerInfo(pid, &pi)) {
                    POINT p = pi.ptPixelLocation;
                    ScreenToClient(hwnd, &p);
                    _spec_win32_push_event(w, 6, (int32_t)pid, p.x, p.y, 0);
                }
            }
            break;
        }
        case WM_POINTERUPDATE: {
            if (_spec_GetPointerType && _spec_GetPointerInfo) {
                UINT32 pid = (UINT32)LOWORD(wp);
                SpecWin32PointerInputType pt = 0;
                SpecWin32PointerInfo pi;
                if (_spec_GetPointerType(pid, &pt) && pt == PT_TOUCH && _spec_GetPointerInfo(pid, &pi)) {
                    POINT p = pi.ptPixelLocation;
                    ScreenToClient(hwnd, &p);
                    _spec_win32_push_event(w, 8, (int32_t)pid, p.x, p.y, 0);
                }
            }
            break;
        }
        case WM_POINTERUP: {
            if (_spec_GetPointerType) {
                UINT32 pid = (UINT32)LOWORD(wp);
                SpecWin32PointerInputType pt = 0;
                if (_spec_GetPointerType(pid, &pt) && pt == PT_TOUCH) {
                    _spec_win32_push_event(w, 7, (int32_t)pid, 0, 0, 0);
                }
            }
            break;
        }
        case WM_POINTERCAPTURECHANGED: {
            if (_spec_GetPointerType) {
                UINT32 pid = (UINT32)LOWORD(wp);
                SpecWin32PointerInputType pt = 0;
                if (_spec_GetPointerType(pid, &pt) && pt == PT_TOUCH) {
                    _spec_win32_push_event(w, 9, 0, 0, 0, 0);
                }
            }
            break;
        }
        case WM_KEYDOWN:
        case WM_SYSKEYDOWN: {
            w->mods = _spec_win32_mods();
            int32_t state = (lp & (1 << 30)) ? 2 : 1;
            int nav = _spec_win32_vk_to_nav(wp);
            if (nav > 0) {
                _spec_win32_push_key(w, nav);
                _spec_win32_push_event(w, 4, nav, state, w->mods, 0);
            }
            if (msg == WM_SYSKEYDOWN && wp == VK_F4) break;
            return 0;
        }
        case WM_KEYUP:
        case WM_SYSKEYUP: {
            w->mods = _spec_win32_mods();
            int nav = _spec_win32_vk_to_nav(wp);
            if (nav > 0) {
                _spec_win32_push_event(w, 4, nav, 0, w->mods, 0);
            }
            return 0;
        }
        case WM_CHAR: {
            w->mods = _spec_win32_mods();
            uint16_t u16 = (uint16_t)wp;
            if (u16 >= 0xD800 && u16 <= 0xDBFF) {
                w->high_surrogate = u16;
                return 0;
            }
            uint32_t cp = u16;
            if (u16 >= 0xDC00 && u16 <= 0xDFFF && w->high_surrogate) {
                cp = 0x10000U + (((uint32_t)(w->high_surrogate - 0xD800U) << 10) | (uint32_t)(u16 - 0xDC00U));
                w->high_surrogate = 0;
            } else {
                w->high_surrogate = 0;
            }
            if (!(w->mods & 2) && cp >= 32 && cp != 127) {
                _spec_win32_push_char(w, (int)cp);
                _spec_win32_push_event(w, 5, (int32_t)cp, w->mods, 0, 0);
            }
            return 0;
        }
        case WM_SETCURSOR:
            if (LOWORD(lp) == HTCLIENT && w->cur_cursor) {
                SetCursor(w->cur_cursor);
                return TRUE;
            }
            break;
    }
    return DefWindowProcW(hwnd, msg, wp, lp);
}

long long spec_pal_window_open_ex(long long title_cstr, long long width, long long height, long long decorated, long long use_vulkan) {
    (void)use_vulkan;
    if (!_spec_win32_dpi_init) {
        _spec_win32_dpi_init = true;
        HMODULE u32 = GetModuleHandleA("user32.dll");
        if (u32) {
            typedef BOOL (WINAPI *PFN_SetProcessDpiAwarenessContext)(HANDLE);
            PFN_SetProcessDpiAwarenessContext pSetCtx = (PFN_SetProcessDpiAwarenessContext)GetProcAddress(u32, "SetProcessDpiAwarenessContext");
            if (pSetCtx) {
                pSetCtx((HANDLE)(intptr_t)-4); /* DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2 */
            } else {
                SetProcessDPIAware();
            }
        }
    }

    int slot = -1;
    for (int i = 0; i < SPEC_WIN32_MAX_WINDOWS; i++) {
        if (!_spec_win32_windows[i].active) { slot = i; break; }
    }
    if (slot < 0) {
        _spec_set_win_error("Too many open windows");
        return -1;
    }

    HINSTANCE hinst = GetModuleHandleW(NULL);
    const wchar_t* cls_name = L"SpecSuitWindowClass";
    if (!_spec_win32_class_reg) {
        WNDCLASSEXW wc;
        memset(&wc, 0, sizeof(wc));
        wc.cbSize = sizeof(wc);
        wc.style = CS_OWNDC | CS_HREDRAW | CS_VREDRAW;
        wc.lpfnWndProc = _spec_win32_wndproc;
        wc.hInstance = hinst;
        wc.hCursor = LoadCursorW(NULL, (LPCWSTR)IDC_ARROW);
        wc.lpszClassName = cls_name;
        if (!RegisterClassExW(&wc)) {
            _spec_set_win_error("RegisterClassExW failed");
            return -1;
        }
        _spec_win32_class_reg = true;
    }

    int req_w = width > 0 ? (int)width : 640;
    int req_h = height > 0 ? (int)height : 480;
    bool use_layered = (decorated == 0 && use_vulkan == 0);
    DWORD style = decorated ? WS_OVERLAPPEDWINDOW : (WS_POPUP | WS_SYSMENU);
    DWORD ex_style = use_layered ? WS_EX_LAYERED : 0;
    RECT rc = { 0, 0, req_w, req_h };
    AdjustWindowRectEx(&rc, style, FALSE, ex_style);

    const char* title = title_cstr ? (const char*)(intptr_t)title_cstr : "Spec";
    wchar_t* wtitle = spec_win_utf8_to_wide(title);
    HWND hwnd = CreateWindowExW(
        ex_style, cls_name, wtitle ? wtitle : L"Spec", style,
        CW_USEDEFAULT, CW_USEDEFAULT, rc.right - rc.left, rc.bottom - rc.top,
        NULL, NULL, hinst, NULL
    );
    if (wtitle) free(wtitle);
    if (!hwnd) {
        _spec_set_win_error("CreateWindowExW failed");
        return -1;
    }

    SpecWin32Window* w = &_spec_win32_windows[slot];
    memset(w, 0, sizeof(*w));
    w->active = true;
    w->layered = use_layered;
    w->hwnd = hwnd;
    w->hinst = hinst;
    w->cur_cursor = LoadCursorW(NULL, (LPCWSTR)IDC_ARROW);
    w->width = req_w;
    w->height = req_h;
    w->dpi = _spec_win32_compute_dpi(hwnd);

    SetWindowLongPtrW(hwnd, GWLP_USERDATA, (LONG_PTR)w);
    DragAcceptFiles(hwnd, TRUE);
    _spec_win32_dm_init(w);
    ShowWindow(hwnd, SW_SHOW);
    UpdateWindow(hwnd);
    return (long long)(slot + 1);
}

long long spec_pal_window_open(long long title_cstr, long long width, long long height, long long decorated) {
    return spec_pal_window_open_ex(title_cstr, width, height, decorated, 0);
}

long long spec_pal_window_display_handle(long long handle) {
    SpecWin32Window* w = _spec_win32_get(handle);
    return w ? (long long)(intptr_t)w->hinst : 0;
}

long long spec_pal_window_surface_handle(long long handle) {
    SpecWin32Window* w = _spec_win32_get(handle);
    return w ? (long long)(intptr_t)w->hwnd : 0;
}

long long spec_pal_window_dpi(long long handle) {
    SpecWin32Window* w = _spec_win32_get(handle);
    return (w && w->dpi > 0) ? (long long)w->dpi : 96;
}

long long spec_pal_window_scale_milli(long long handle) {
    SpecWin32Window* w = _spec_win32_get(handle);
    long long d = (w && w->dpi > 0) ? (long long)w->dpi : 96;
    return (d * 1000LL + 48LL) / 96LL;
}

static VOID CALLBACK _spec_win32_msg_fiber_proc(LPVOID param) {
    (void)param;
    for (;;) {
        MSG msg;
        if (_spec_modal_timeout_ms > 0 && !PeekMessageW(&msg, NULL, 0, 0, PM_NOREMOVE)) {
            MsgWaitForMultipleObjects(0, NULL, FALSE, _spec_modal_timeout_ms, QS_ALLINPUT);
        }
        while (PeekMessageW(&msg, NULL, 0, 0, PM_REMOVE)) {
            TranslateMessage(&msg);
            DispatchMessageW(&msg);
        }
        _spec_in_modal_loop = false;
        SwitchToFiber(_spec_main_fiber);
    }
}

long long spec_pal_window_poll_timeout(long long handle, long long timeout_ms) {
    SpecWin32Window* w = _spec_win32_get(handle);
    if (!w || w->closed) return 0;
    if (!_spec_main_fiber) {
        _spec_main_fiber = IsThreadAFiber() ? GetCurrentFiber() : ConvertThreadToFiber(NULL);
    }
    if (!_spec_msg_fiber && _spec_main_fiber) {
        _spec_msg_fiber = CreateFiber(0, _spec_win32_msg_fiber_proc, NULL);
    }
    if (_spec_msg_fiber) {
        _spec_modal_timeout_ms = timeout_ms > 0 ? (DWORD)timeout_ms : 0;
        SwitchToFiber(_spec_msg_fiber);
    } else {
        MSG msg;
        if (timeout_ms > 0 && !PeekMessageW(&msg, NULL, 0, 0, PM_NOREMOVE)) {
            MsgWaitForMultipleObjects(0, NULL, FALSE, (DWORD)timeout_ms, QS_ALLINPUT);
        }
        while (PeekMessageW(&msg, NULL, 0, 0, PM_REMOVE)) {
            TranslateMessage(&msg);
            DispatchMessageW(&msg);
        }
    }
    if (w->dm_update) {
        w->dm_update->lpVtbl->Update(w->dm_update, NULL);
    }
    return w->closed ? 0 : 1;
}

long long spec_pal_window_poll(long long handle) {
    return spec_pal_window_poll_timeout(handle, 0);
}

long long spec_pal_window_close(long long handle) {
    SpecWin32Window* w = _spec_win32_get(handle);
    if (!w) return 0;
    _spec_win32_dm_shutdown(w);
    if (w->hwnd) {
        SetWindowLongPtrW(w->hwnd, GWLP_USERDATA, 0);
        DestroyWindow(w->hwnd);
        w->hwnd = NULL;
    }
    if (w->cur_icon) { DestroyIcon(w->cur_icon); w->cur_icon = NULL; }
    if (w->custom_cursor) { DestroyCursor(w->custom_cursor); w->custom_cursor = NULL; }
    if (w->hidden_cursor) { DestroyCursor(w->hidden_cursor); w->hidden_cursor = NULL; }
    if (w->key_queue) free(w->key_queue);
    if (w->char_queue) free(w->char_queue);
    _spec_drop_queue_free(&w->drop_q);
    if (w->ev_queue) free(w->ev_queue);
    if (w->clip_buf) free(w->clip_buf);
    if (w->last_pixels) free(w->last_pixels);
    memset(w, 0, sizeof(*w));
    return 1;
}

long long spec_pal_window_next_key(long long handle) {
    SpecWin32Window* w = _spec_win32_get(handle);
    if (!w || w->key_len == 0) return 0;
    int k = w->key_queue[0];
    if (w->key_len > 1) memmove(w->key_queue, w->key_queue + 1, (w->key_len - 1) * sizeof(int));
    w->key_len--;
    return (long long)k;
}

long long spec_pal_window_width(long long handle) {
    SpecWin32Window* w = _spec_win32_get(handle);
    return w ? (long long)w->width : 0;
}

long long spec_pal_window_height(long long handle) {
    SpecWin32Window* w = _spec_win32_get(handle);
    return w ? (long long)w->height : 0;
}

long long spec_pal_window_pointer_x(long long handle) {
    SpecWin32Window* w = _spec_win32_get(handle);
    return w ? (long long)w->pointer_x : 0;
}

long long spec_pal_window_pointer_y(long long handle) {
    SpecWin32Window* w = _spec_win32_get(handle);
    return w ? (long long)w->pointer_y : 0;
}

long long spec_pal_window_poll_click(long long handle) {
    SpecWin32Window* w = _spec_win32_get(handle);
    if (!w || !w->has_click) return 0;
    w->has_click = false;
    return 1;
}

long long spec_pal_window_click_x(long long handle) {
    SpecWin32Window* w = _spec_win32_get(handle);
    return w ? (long long)w->click_x : 0;
}

long long spec_pal_window_click_y(long long handle) {
    SpecWin32Window* w = _spec_win32_get(handle);
    return w ? (long long)w->click_y : 0;
}

long long spec_pal_window_poll_right_click(long long handle) {
    SpecWin32Window* w = _spec_win32_get(handle);
    if (!w || !w->has_right_click) return 0;
    w->has_right_click = false;
    return 1;
}

long long spec_pal_window_right_click_x(long long handle) {
    SpecWin32Window* w = _spec_win32_get(handle);
    return w ? (long long)w->right_click_x : 0;
}

long long spec_pal_window_right_click_y(long long handle) {
    SpecWin32Window* w = _spec_win32_get(handle);
    return w ? (long long)w->right_click_y : 0;
}

long long spec_pal_window_poll_event(long long handle, long long out_5_i32_ptr) {
    SpecWin32Window* w = _spec_win32_get(handle);
    if (!w || !out_5_i32_ptr || !w->ev_queue || w->ev_head == w->ev_tail) return 0;
    SpecWin32Event ev = w->ev_queue[w->ev_head];
    w->ev_head = (w->ev_head + 1) % w->ev_cap;
    int32_t* out = (int32_t*)(intptr_t)out_5_i32_ptr;
    out[0] = ev.kind;
    out[1] = ev.a;
    out[2] = ev.b;
    out[3] = ev.c;
    out[4] = ev.d;
    return 1;
}

long long spec_pal_window_poll_scroll_y(long long handle) {
    SpecWin32Window* w = _spec_win32_get(handle);
    if (!w) return 0;
    long long dy = (long long)w->scroll_y;
    w->scroll_y = 0;
    return dy;
}

long long spec_pal_window_poll_scroll_x(long long handle) {
    SpecWin32Window* w = _spec_win32_get(handle);
    if (!w) return 0;
    long long dx = (long long)w->scroll_x;
    w->scroll_x = 0;
    return dx;
}

long long spec_pal_window_pointer_down(long long handle) {
    SpecWin32Window* w = _spec_win32_get(handle);
    return (w && w->pointer_down) ? 1 : 0;
}

long long spec_pal_window_set_title(long long handle, long long title_cstr) {
    SpecWin32Window* w = _spec_win32_get(handle);
    if (!w || !w->hwnd || !title_cstr) return 0;
    wchar_t* wt = spec_win_utf8_to_wide((const char*)(intptr_t)title_cstr);
    if (!wt) return 0;
    BOOL ok = SetWindowTextW(w->hwnd, wt);
    free(wt);
    return ok ? 1 : 0;
}

long long spec_pal_window_next_char(long long handle) {
    SpecWin32Window* w = _spec_win32_get(handle);
    if (!w || w->char_len == 0) return 0;
    int cp = w->char_queue[0];
    if (w->char_len > 1) memmove(w->char_queue, w->char_queue + 1, (w->char_len - 1) * sizeof(int));
    w->char_len--;
    return (long long)cp;
}

long long spec_pal_window_mods(long long handle) {
    SpecWin32Window* w = _spec_win32_get(handle);
    return w ? (long long)w->mods : 0;
}

static HCURSOR _spec_win32_make_cursor_from_argb(const void* pixels, int cw, int ch, int hot_x, int hot_y) {
    BITMAPV5HEADER bi;
    memset(&bi, 0, sizeof(bi));
    bi.bV5Size = sizeof(bi);
    bi.bV5Width = cw;
    bi.bV5Height = -ch;
    bi.bV5Planes = 1;
    bi.bV5BitCount = 32;
    bi.bV5Compression = BI_BITFIELDS;
    bi.bV5RedMask = 0x00FF0000;
    bi.bV5GreenMask = 0x0000FF00;
    bi.bV5BlueMask = 0x000000FF;
    bi.bV5AlphaMask = 0xFF000000;
    void* bits = NULL;
    HDC hdc = GetDC(NULL);
    HBITMAP color_bmp = CreateDIBSection(hdc, (BITMAPINFO*)&bi, DIB_RGB_COLORS, &bits, NULL, 0);
    ReleaseDC(NULL, hdc);
    if (!color_bmp || !bits) {
        if (color_bmp) DeleteObject(color_bmp);
        return NULL;
    }
    if (pixels) {
        memcpy(bits, pixels, (size_t)cw * (size_t)ch * 4);
    } else {
        memset(bits, 0, (size_t)cw * (size_t)ch * 4);
    }
    HBITMAP mask_bmp = CreateBitmap(cw, ch, 1, 1, NULL);
    ICONINFO ii;
    memset(&ii, 0, sizeof(ii));
    ii.fIcon = FALSE;
    ii.xHotspot = (DWORD)(hot_x >= 0 ? hot_x : 0);
    ii.yHotspot = (DWORD)(hot_y >= 0 ? hot_y : 0);
    ii.hbmMask = mask_bmp;
    ii.hbmColor = color_bmp;
    HCURSOR cur = (HCURSOR)CreateIconIndirect(&ii);
    DeleteObject(color_bmp);
    if (mask_bmp) DeleteObject(mask_bmp);
    return cur;
}

long long spec_pal_window_set_cursor(long long handle, long long kind) {
    SpecWin32Window* w = _spec_win32_get(handle);
    if (!w) return 0;
    if (kind == 11) {
        if (!w->hidden_cursor) {
            w->hidden_cursor = _spec_win32_make_cursor_from_argb(NULL, 1, 1, 0, 0);
        }
        if (w->hidden_cursor) {
            w->cur_cursor = w->hidden_cursor;
            if (w->pointer_on_surface) SetCursor(w->cur_cursor);
            return 1;
        }
        return 0;
    }
    LPCWSTR id = (LPCWSTR)IDC_ARROW;
    if (kind == 1) id = (LPCWSTR)IDC_IBEAM;
    else if (kind == 2) id = (LPCWSTR)IDC_HAND;
    else if (kind == 3) id = (LPCWSTR)IDC_SIZEWE;
    else if (kind == 4) id = (LPCWSTR)IDC_SIZENS;
    else if (kind == 5) id = (LPCWSTR)IDC_SIZENWSE;
    else if (kind == 6) id = (LPCWSTR)IDC_SIZENESW;
    else if (kind == 7) id = (LPCWSTR)IDC_CROSS;
    else if (kind == 8) id = (LPCWSTR)IDC_SIZEALL;
    else if (kind == 9) id = (LPCWSTR)IDC_WAIT;
    else if (kind == 10) id = (LPCWSTR)IDC_NO;
    w->cur_cursor = LoadCursorW(NULL, id);
    if (w->pointer_on_surface && w->cur_cursor) SetCursor(w->cur_cursor);
    return 1;
}

long long spec_pal_window_set_custom_cursor(long long handle, long long pixels_addr, long long width, long long height, long long hot_x, long long hot_y) {
    SpecWin32Window* w = _spec_win32_get(handle);
    if (!w) return 0;
    if (!pixels_addr || width <= 0 || height <= 0) {
        return spec_pal_window_set_cursor(handle, 0);
    }
    HCURSOR next_cur = _spec_win32_make_cursor_from_argb((const void*)(intptr_t)pixels_addr, (int)width, (int)height, (int)hot_x, (int)hot_y);
    if (!next_cur) return 0;
    HCURSOR old_cur = w->custom_cursor;
    w->custom_cursor = next_cur;
    w->cur_cursor = next_cur;
    if (w->pointer_on_surface) SetCursor(w->cur_cursor);
    if (old_cur) DestroyCursor(old_cur);
    return 1;
}

long long spec_pal_window_set_min_size(long long handle, long long min_w, long long min_h) {
    SpecWin32Window* w = _spec_win32_get(handle);
    if (!w) return 0;
    w->min_w = (int)min_w;
    w->min_h = (int)min_h;
    return 1;
}

long long spec_pal_window_set_app_id(long long handle, long long app_id_cstr) {
    (void)handle; (void)app_id_cstr;
    return 1;
}

long long spec_pal_window_set_icon(long long handle, long long pixels_addr, long long width, long long height) {
    SpecWin32Window* w = _spec_win32_get(handle);
    if (!w || !w->hwnd || !pixels_addr || width <= 0 || height <= 0) return 0;
    int iw = (int)width;
    int ih = (int)height;
    BITMAPV5HEADER bi;
    memset(&bi, 0, sizeof(bi));
    bi.bV5Size = sizeof(bi);
    bi.bV5Width = iw;
    bi.bV5Height = -ih;
    bi.bV5Planes = 1;
    bi.bV5BitCount = 32;
    bi.bV5Compression = BI_BITFIELDS;
    bi.bV5RedMask = 0x00FF0000;
    bi.bV5GreenMask = 0x0000FF00;
    bi.bV5BlueMask = 0x000000FF;
    bi.bV5AlphaMask = 0xFF000000;
    void* bits = NULL;
    HDC hdc = GetDC(NULL);
    HBITMAP color_bmp = CreateDIBSection(hdc, (BITMAPINFO*)&bi, DIB_RGB_COLORS, &bits, NULL, 0);
    ReleaseDC(NULL, hdc);
    if (!color_bmp || !bits) {
        if (color_bmp) DeleteObject(color_bmp);
        return 0;
    }
    memcpy(bits, (const void*)(intptr_t)pixels_addr, (size_t)iw * (size_t)ih * 4);
    HBITMAP mask_bmp = CreateBitmap(iw, ih, 1, 1, NULL);
    ICONINFO ii;
    memset(&ii, 0, sizeof(ii));
    ii.fIcon = TRUE;
    ii.hbmMask = mask_bmp;
    ii.hbmColor = color_bmp;
    HICON icon = CreateIconIndirect(&ii);
    DeleteObject(color_bmp);
    if (mask_bmp) DeleteObject(mask_bmp);
    if (!icon) return 0;
    if (w->cur_icon) DestroyIcon(w->cur_icon);
    w->cur_icon = icon;
    SendMessageW(w->hwnd, WM_SETICON, ICON_BIG, (LPARAM)icon);
    SendMessageW(w->hwnd, WM_SETICON, ICON_SMALL, (LPARAM)icon);
    return 1;
}

long long spec_pal_window_set_clipboard(long long handle, long long text_cstr) {
    SpecWin32Window* w = _spec_win32_get(handle);
    if (!w || !text_cstr) return 0;
    wchar_t* wt = spec_win_utf8_to_wide((const char*)(intptr_t)text_cstr);
    if (!wt) return 0;
    size_t bytes = (wcslen(wt) + 1) * sizeof(wchar_t);
    HGLOBAL hmem = GlobalAlloc(GMEM_MOVEABLE, bytes);
    if (!hmem) { free(wt); return 0; }
    void* dst = GlobalLock(hmem);
    if (dst) {
        memcpy(dst, wt, bytes);
        GlobalUnlock(hmem);
    }
    free(wt);
    if (!OpenClipboard(w->hwnd)) { GlobalFree(hmem); return 0; }
    EmptyClipboard();
    if (!SetClipboardData(CF_UNICODETEXT, hmem)) {
        CloseClipboard();
        GlobalFree(hmem);
        return 0;
    }
    CloseClipboard();
    return 1;
}

long long spec_pal_window_get_clipboard(long long handle) {
    SpecWin32Window* w = _spec_win32_get(handle);
    if (!w) return 0;
    if (!OpenClipboard(w->hwnd)) return 0;
    HANDLE hdata = GetClipboardData(CF_UNICODETEXT);
    if (!hdata) { CloseClipboard(); return 0; }
    const wchar_t* wt = (const wchar_t*)GlobalLock(hdata);
    if (!wt) { CloseClipboard(); return 0; }
    int n = WideCharToMultiByte(CP_UTF8, 0, wt, -1, NULL, 0, NULL, NULL);
    if (n > 0) {
        char* next = (char*)realloc(w->clip_buf, (size_t)n);
        if (next) {
            w->clip_buf = next;
            WideCharToMultiByte(CP_UTF8, 0, wt, -1, w->clip_buf, n, NULL, NULL);
        }
    }
    GlobalUnlock(hdata);
    CloseClipboard();
    return w->clip_buf ? (long long)(intptr_t)w->clip_buf : 0;
}

long long spec_pal_window_pop_dropped_file(long long handle) {
    SpecWin32Window* w = _spec_win32_get(handle);
    if (!w) return 0;
    return _spec_drop_queue_pop(&w->drop_q);
}

long long spec_pal_window_present(long long handle, long long pixels_addr, long long width, long long height) {
    SpecWin32Window* w = _spec_win32_get(handle);
    if (!w || !w->hwnd || !pixels_addr || width <= 0 || height <= 0) return 0;
    size_t needed = (size_t)width * (size_t)height * 4;
    if (needed > w->last_pix_cap) {
        void* next = realloc(w->last_pixels, needed);
        if (next) {
            w->last_pixels = next;
            w->last_pix_cap = needed;
        }
    }
    if (w->last_pixels && needed <= w->last_pix_cap) {
        memcpy(w->last_pixels, (const void*)(intptr_t)pixels_addr, needed);
        w->last_pix_w = (int)width;
        w->last_pix_h = (int)height;
    }
    if (w->layered) {
        HDC screen_dc = GetDC(NULL);
        if (!screen_dc) return 0;
        HDC mem_dc = CreateCompatibleDC(screen_dc);
        if (!mem_dc) {
            ReleaseDC(NULL, screen_dc);
            return 0;
        }
        BITMAPINFO bmi;
        memset(&bmi, 0, sizeof(bmi));
        bmi.bmiHeader.biSize = sizeof(BITMAPINFOHEADER);
        bmi.bmiHeader.biWidth = (LONG)width;
        bmi.bmiHeader.biHeight = -(LONG)height;
        bmi.bmiHeader.biPlanes = 1;
        bmi.bmiHeader.biBitCount = 32;
        bmi.bmiHeader.biCompression = BI_RGB;
        void* dib_bits = NULL;
        HBITMAP hbmp = CreateDIBSection(mem_dc, &bmi, DIB_RGB_COLORS, &dib_bits, NULL, 0);
        BOOL ok = FALSE;
        if (hbmp && dib_bits) {
            memcpy(dib_bits, (const void*)(intptr_t)pixels_addr, needed);
            HGDIOBJ old_bmp = SelectObject(mem_dc, hbmp);
            RECT wr;
            GetWindowRect(w->hwnd, &wr);
            POINT pt_dst = { wr.left, wr.top };
            SIZE sz = { (LONG)width, (LONG)height };
            POINT pt_src = { 0, 0 };
            BLENDFUNCTION bf;
            bf.BlendOp = AC_SRC_OVER;
            bf.BlendFlags = 0;
            bf.SourceConstantAlpha = 255;
            bf.AlphaFormat = AC_SRC_ALPHA;
            ok = UpdateLayeredWindow(w->hwnd, screen_dc, &pt_dst, &sz, mem_dc, &pt_src, 0, &bf, ULW_ALPHA);
            SelectObject(mem_dc, old_bmp);
        }
        if (hbmp) DeleteObject(hbmp);
        DeleteDC(mem_dc);
        ReleaseDC(NULL, screen_dc);
        return ok ? 1 : 0;
    }
    HDC hdc = GetDC(w->hwnd);
    if (!hdc) return 0;
    BITMAPINFO bmi;
    memset(&bmi, 0, sizeof(bmi));
    bmi.bmiHeader.biSize = sizeof(BITMAPINFOHEADER);
    bmi.bmiHeader.biWidth = (LONG)width;
    bmi.bmiHeader.biHeight = -(LONG)height;
    bmi.bmiHeader.biPlanes = 1;
    bmi.bmiHeader.biBitCount = 32;
    bmi.bmiHeader.biCompression = BI_RGB;
    int dst_w = w->width > 0 ? w->width : (int)width;
    int dst_h = w->height > 0 ? w->height : (int)height;
    int drawn = StretchDIBits(
        hdc, 0, 0, dst_w, dst_h,
        0, 0, (int)width, (int)height,
        (const void*)(intptr_t)pixels_addr, &bmi, DIB_RGB_COLORS, SRCCOPY
    );
    ReleaseDC(w->hwnd, hdc);
    return drawn > 0 ? 1 : 0;
}

long long spec_pal_window_set_intercept_close(long long handle, long long enabled) {
    SpecWin32Window* w = _spec_win32_get(handle);
    if (!w) return 0;
    w->intercept_close = enabled != 0;
    if (!w->intercept_close) w->close_requested = false;
    return 1;
}

long long spec_pal_window_consume_close_request(long long handle) {
    SpecWin32Window* w = _spec_win32_get(handle);
    if (!w || !w->close_requested) return 0;
    w->close_requested = false;
    return 1;
}

long long spec_pal_window_screen_width(long long handle) {
    SpecWin32Window* w = _spec_win32_get(handle);
    if (w && w->hwnd) {
        HMONITOR mon = MonitorFromWindow(w->hwnd, MONITOR_DEFAULTTONEAREST);
        if (mon) {
            MONITORINFO mi;
            memset(&mi, 0, sizeof(mi));
            mi.cbSize = sizeof(mi);
            if (GetMonitorInfoW(mon, &mi)) {
                return (long long)(mi.rcWork.right - mi.rcWork.left);
            }
        }
    }
    int cx = GetSystemMetrics(SM_CXSCREEN);
    return cx > 0 ? (long long)cx : 1920;
}

long long spec_pal_window_screen_height(long long handle) {
    SpecWin32Window* w = _spec_win32_get(handle);
    if (w && w->hwnd) {
        HMONITOR mon = MonitorFromWindow(w->hwnd, MONITOR_DEFAULTTONEAREST);
        if (mon) {
            MONITORINFO mi;
            memset(&mi, 0, sizeof(mi));
            mi.cbSize = sizeof(mi);
            if (GetMonitorInfoW(mon, &mi)) {
                return (long long)(mi.rcWork.bottom - mi.rcWork.top);
            }
        }
    }
    int cy = GetSystemMetrics(SM_CYSCREEN);
    return cy > 0 ? (long long)cy : 1080;
}

long long spec_pal_window_set_size(long long handle, long long width, long long height) {
    SpecWin32Window* w = _spec_win32_get(handle);
    if (!w || !w->hwnd || width <= 0 || height <= 0) return 0;
    DWORD style = (DWORD)GetWindowLongPtrW(w->hwnd, GWL_STYLE);
    DWORD exStyle = (DWORD)GetWindowLongPtrW(w->hwnd, GWL_EXSTYLE);
    RECT rc = { 0, 0, (LONG)width, (LONG)height };
    AdjustWindowRectEx(&rc, style, FALSE, exStyle);
    SetWindowPos(w->hwnd, NULL, 0, 0, rc.right - rc.left, rc.bottom - rc.top, SWP_NOMOVE | SWP_NOZORDER | SWP_NOACTIVATE);
    RECT cr;
    if (GetClientRect(w->hwnd, &cr)) {
        w->width = (int)(cr.right - cr.left);
        w->height = (int)(cr.bottom - cr.top);
    } else {
        w->width = (int)width;
        w->height = (int)height;
    }
    return 1;
}

long long spec_pal_window_center(long long handle) {
    SpecWin32Window* w = _spec_win32_get(handle);
    if (!w || !w->hwnd) return 0;
    RECT wr;
    if (!GetWindowRect(w->hwnd, &wr)) return 0;
    int win_w = (int)(wr.right - wr.left);
    int win_h = (int)(wr.bottom - wr.top);
    RECT work = { 0, 0, GetSystemMetrics(SM_CXSCREEN), GetSystemMetrics(SM_CYSCREEN) };
    HMONITOR mon = MonitorFromWindow(w->hwnd, MONITOR_DEFAULTTONEAREST);
    if (mon) {
        MONITORINFO mi;
        memset(&mi, 0, sizeof(mi));
        mi.cbSize = sizeof(mi);
        if (GetMonitorInfoW(mon, &mi)) {
            work = mi.rcWork;
        }
    }
    int x = (int)work.left + (((int)(work.right - work.left) - win_w) / 2);
    int y = (int)work.top + (((int)(work.bottom - work.top) - win_h) / 2);
    if (x < (int)work.left) x = (int)work.left;
    if (y < (int)work.top) y = (int)work.top;
    SetWindowPos(w->hwnd, NULL, x, y, 0, 0, SWP_NOSIZE | SWP_NOZORDER | SWP_NOACTIVATE);
    return 1;
}

long long spec_pal_window_maximize(long long handle) {
    SpecWin32Window* w = _spec_win32_get(handle);
    if (!w || !w->hwnd) return 0;
    ShowWindow(w->hwnd, SW_MAXIMIZE);
    RECT cr;
    if (GetClientRect(w->hwnd, &cr)) {
        w->width = (int)(cr.right - cr.left);
        w->height = (int)(cr.bottom - cr.top);
    }
    return 1;
}

long long spec_pal_window_start_move(long long handle) {
    SpecWin32Window* w = _spec_win32_get(handle);
    if (!w || !w->hwnd) return 0;
    ReleaseCapture();
    SendMessageW(w->hwnd, WM_NCLBUTTONDOWN, HTCAPTION, 0);
    return 1;
}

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

#elif defined(__APPLE__) && defined(__MACH__)

#include <objc/objc.h>
#include <CoreGraphics/CoreGraphics.h>
#include <dispatch/dispatch.h>
#include <ucontext.h>

typedef struct {
    int type;
    int a;
    int b;
    int c;
    int d;
} SpecMacEvent;

#define SPEC_MAC_KEY_QUEUE_CAP 64
#define SPEC_MAC_EV_QUEUE_CAP 128

typedef struct SpecMacWindow {
    id nswindow;
    id content_view;
    id metal_layer;
    bool has_compositor_size;
    long long req_w;
    long long req_h;
    int width;
    int height;
    int min_w;
    int min_h;
    int dpi;
    int scale_milli;
    int pointer_x;
    int pointer_y;
    int pointer_down;
    int pointer_on_surface;
    int scroll_y;
    int scroll_x;
    double scroll_rem_y;
    double scroll_rem_x;
    int mods;
    int closed;
    int decorated;
    int use_vulkan;
    int pinch_active;
    double pinch_scale;
    int touch_centroid_valid;
    int touch_count;
    double touch_cx;
    double touch_cy;
    double pinch_dx_rem;
    double pinch_dy_rem;
    double pinch_pending_dx;
    double pinch_pending_dy;
    id last_mouse_down_ev;
    int click_pending;
    int click_x;
    int click_y;
    int rclick_pending;
    int rclick_x;
    int rclick_y;
    int key_queue[SPEC_MAC_KEY_QUEUE_CAP];
    int key_head;
    int key_tail;
    int char_queue[SPEC_MAC_KEY_QUEUE_CAP];
    int char_head;
    int char_tail;
    SpecMacEvent ev_queue[SPEC_MAC_EV_QUEUE_CAP];
    int ev_head;
    int ev_tail;
    SpecDropQueue drop_q;
    char* clip_utf8;
} SpecMacWindow;

static void* _spec_mac_objc = NULL;
static void* _spec_mac_appkit = NULL;
static void* _spec_mac_quartz = NULL;
static void* _spec_mac_cg = NULL;
static void* _spec_mac_cf = NULL;
static id _spec_mac_nsapp = nil;
static id _spec_mac_default_mode = nil;
static id _spec_mac_pb_string_type = nil;
static id _spec_mac_gravity_topleft = nil;

typedef void* (*PFN_CFRunLoopGetMain)(void);
typedef void (*PFN_CFRunLoopObserverCallBack)(void* observer, unsigned long activity, void* info);
typedef void* (*PFN_CFRunLoopObserverCreate)(void* allocator, unsigned long activities, signed char repeats, long order, PFN_CFRunLoopObserverCallBack callout, void* context);
typedef void (*PFN_CFRunLoopAddObserver)(void* rl, void* observer, void* mode);

static PFN_CFRunLoopGetMain _spec_cf_rl_main = NULL;
static PFN_CFRunLoopObserverCreate _spec_cf_obs_create = NULL;
static PFN_CFRunLoopAddObserver _spec_cf_rl_add_obs = NULL;
static void* _spec_cf_common_modes = NULL;

static ucontext_t _spec_mac_main_ctx;
static ucontext_t _spec_mac_ev_ctx;
static void* _spec_mac_ev_stack = NULL;
static bool _spec_mac_fiber_ready = false;
static bool _spec_mac_in_send_event = false;
static SpecMacWindow* _spec_mac_poll_win = NULL;
static long long _spec_mac_poll_timeout_ms = 0;

#define SPEC_MAC_MAX_WINDOWS 32
static SpecMacWindow* _spec_mac_windows[SPEC_MAC_MAX_WINDOWS];

static void _spec_mac_register_win(SpecMacWindow* w) {
    if (!w) return;
    for (int i = 0; i < SPEC_MAC_MAX_WINDOWS; i++) {
        if (_spec_mac_windows[i] == w) return;
    }
    for (int i = 0; i < SPEC_MAC_MAX_WINDOWS; i++) {
        if (_spec_mac_windows[i] == NULL) {
            _spec_mac_windows[i] = w;
            return;
        }
    }
}

static void _spec_mac_unregister_win(SpecMacWindow* w) {
    if (!w) return;
    for (int i = 0; i < SPEC_MAC_MAX_WINDOWS; i++) {
        if (_spec_mac_windows[i] == w) {
            _spec_mac_windows[i] = NULL;
        }
    }
    if (_spec_mac_poll_win == w) _spec_mac_poll_win = NULL;
}

static SpecMacWindow* _spec_mac_find_by_nswindow(id nswin) {
    if (!nswin) return NULL;
    for (int i = 0; i < SPEC_MAC_MAX_WINDOWS; i++) {
        SpecMacWindow* w = _spec_mac_windows[i];
        if (w && !w->closed && w->nswindow == nswin) return w;
    }
    return NULL;
}

typedef id (*PFN_spec_objc_getClass)(const char*);
typedef SEL (*PFN_spec_sel_registerName)(const char*);
static PFN_spec_objc_getClass _spec_objc_getClass = NULL;
static PFN_spec_sel_registerName _spec_sel_registerName = NULL;
static void* _spec_objc_msgSend = NULL;
#if defined(__x86_64__)
static void* _spec_objc_msgSend_stret = NULL;
static void* _spec_objc_msgSend_fpret = NULL;
#endif

typedef CGColorSpaceRef (*PFN_CGColorSpaceCreateDeviceRGB)(void);
typedef void (*PFN_CGColorSpaceRelease)(CGColorSpaceRef);
typedef CGDataProviderRef (*PFN_CGDataProviderCreateWithData)(void*, const void*, size_t, CGDataProviderReleaseDataCallback);
typedef void (*PFN_CGDataProviderRelease)(CGDataProviderRef);
typedef CGImageRef (*PFN_CGImageCreate)(size_t, size_t, size_t, size_t, size_t, CGColorSpaceRef, CGBitmapInfo, CGDataProviderRef, const CGFloat*, bool, CGColorRenderingIntent);
typedef void (*PFN_CGImageRelease)(CGImageRef);

static PFN_CGColorSpaceCreateDeviceRGB _spec_cg_cs_rgb = NULL;
static PFN_CGColorSpaceRelease _spec_cg_cs_rel = NULL;
static PFN_CGDataProviderCreateWithData _spec_cg_dp_create = NULL;
static PFN_CGDataProviderRelease _spec_cg_dp_rel = NULL;
static PFN_CGImageCreate _spec_cg_img_create = NULL;
static PFN_CGImageRelease _spec_cg_img_rel = NULL;

#define _spec_m0(o, s) ((id (*)(id, SEL))_spec_objc_msgSend)((id)(o), _spec_sel_registerName(s))
#define _spec_m1_id(o, s, a) ((id (*)(id, SEL, id))_spec_objc_msgSend)((id)(o), _spec_sel_registerName(s), (id)(a))
#define _spec_m1_ptr(o, s, a) ((id (*)(id, SEL, const void*))_spec_objc_msgSend)((id)(o), _spec_sel_registerName(s), (const void*)(a))
#define _spec_m1_ll(o, s, a) ((id (*)(id, SEL, long long))_spec_objc_msgSend)((id)(o), _spec_sel_registerName(s), (long long)(a))
#define _spec_m1_u64(o, s, a) ((id (*)(id, SEL, unsigned long))_spec_objc_msgSend)((id)(o), _spec_sel_registerName(s), (unsigned long)(a))
#define _spec_m1_bool(o, s, a) ((void (*)(id, SEL, signed char))_spec_objc_msgSend)((id)(o), _spec_sel_registerName(s), (signed char)(a))
#define _spec_m1_dbl(o, s, a) ((id (*)(id, SEL, double))_spec_objc_msgSend)((id)(o), _spec_sel_registerName(s), (double)(a))
#define _spec_m1_void_dbl(o, s, a) ((void (*)(id, SEL, double))_spec_objc_msgSend)((id)(o), _spec_sel_registerName(s), (double)(a))
#define _spec_m0_ll(o, s) ((long long (*)(id, SEL))_spec_objc_msgSend)((id)(o), _spec_sel_registerName(s))
#define _spec_m0_u64(o, s) ((unsigned long (*)(id, SEL))_spec_objc_msgSend)((id)(o), _spec_sel_registerName(s))
#if defined(__x86_64__)
#define _spec_m0_dbl(o, s) ((double (*)(id, SEL))_spec_objc_msgSend_fpret)((id)(o), _spec_sel_registerName(s))
#else
#define _spec_m0_dbl(o, s) ((double (*)(id, SEL))_spec_objc_msgSend)((id)(o), _spec_sel_registerName(s))
#endif
#define _spec_m0_bool(o, s) ((signed char (*)(id, SEL))_spec_objc_msgSend)((id)(o), _spec_sel_registerName(s))
#define _spec_m0_cstr(o, s) ((const char* (*)(id, SEL))_spec_objc_msgSend)((id)(o), _spec_sel_registerName(s))
#define _spec_m0_pt(o, s) ((CGPoint (*)(id, SEL))_spec_objc_msgSend)((id)(o), _spec_sel_registerName(s))
#define _spec_m0_sz(o, s) ((CGSize (*)(id, SEL))_spec_objc_msgSend)((id)(o), _spec_sel_registerName(s))

static inline int _spec_mac_round_px(double v) {
    return (int)(v >= 0.0 ? (v + 0.5) : (v - 0.5));
}

static inline double _spec_mac_scale(SpecMacWindow* w) {
    if (w && w->scale_milli > 0) return (double)w->scale_milli / 1000.0;
    return 1.0;
}

static void _spec_mac_free_pixels(void* info, const void* data, size_t size) {
    (void)info;
    (void)size;
    free((void*)data);
}

static inline CGRect _spec_m0_rect(id o, const char* s) {
#if defined(__x86_64__)
    CGRect r;
    ((void (*)(CGRect*, id, SEL))_spec_objc_msgSend_stret)(&r, o, _spec_sel_registerName(s));
    return r;
#else
    return ((CGRect (*)(id, SEL))_spec_objc_msgSend)(o, _spec_sel_registerName(s));
#endif
}

static bool _spec_mac_cursor_over_content(SpecMacWindow* w) {
    if (!w || !w->nswindow || !w->content_view) return false;
    id ev_cls = (id)_spec_objc_getClass("NSEvent");
    id win_cls = (id)_spec_objc_getClass("NSWindow");
    if (!ev_cls || !win_cls) return false;
    CGPoint ml = _spec_m0_pt(ev_cls, "mouseLocation");
    long top_wnum = ((long (*)(id, SEL, CGPoint, long))_spec_objc_msgSend)(
        win_cls,
        _spec_sel_registerName("windowNumberAtPoint:belowWindowWithWindowNumber:"),
        ml, 0L
    );
    long my_wnum = (long)_spec_m0_ll(w->nswindow, "windowNumber");
    if (top_wnum != my_wnum) return false;
    CGRect wframe = _spec_m0_rect(w->nswindow, "frame");
    CGRect crect;
#if defined(__x86_64__)
    ((void (*)(CGRect*, id, SEL, CGRect))_spec_objc_msgSend_stret)(
        &crect, w->nswindow, _spec_sel_registerName("contentRectForFrameRect:"), wframe
    );
#else
    crect = ((CGRect (*)(id, SEL, CGRect))_spec_objc_msgSend)(
        w->nswindow, _spec_sel_registerName("contentRectForFrameRect:"), wframe
    );
#endif
    return (ml.x >= crect.origin.x && ml.x < crect.origin.x + crect.size.width &&
            ml.y >= crect.origin.y && ml.y < crect.origin.y + crect.size.height);
}

static void _spec_mac_sync_metrics(SpecMacWindow* w) {
    if (!w || !w->nswindow || !w->content_view) return;
    double sf = _spec_m0_dbl(w->nswindow, "backingScaleFactor");
    if (sf <= 0.0) sf = 1.0;
    w->scale_milli = (int)(sf * 1000.0 + 0.5);
    CGRect cr = _spec_m0_rect(w->content_view, "bounds");
    if (cr.size.width > 0.0 && cr.size.height > 0.0) {
        int pw = _spec_mac_round_px(cr.size.width * sf);
        int ph = _spec_mac_round_px(cr.size.height * sf);
        if (pw > 0 && ph > 0) {
            w->width = pw;
            w->height = ph;
        }
    }
    id layer = w->use_vulkan ? w->metal_layer : _spec_m0(w->content_view, "layer");
    if (layer) {
        _spec_m1_void_dbl(layer, "setContentsScale:", sf);
        if (_spec_mac_gravity_topleft) {
            _spec_m1_id(layer, "setContentsGravity:", _spec_mac_gravity_topleft);
        }
        _spec_m1_bool(layer, "setMasksToBounds:", 1);
        if (w->use_vulkan && w->width > 0 && w->height > 0) {
            CGSize dsz = CGSizeMake((double)w->width, (double)w->height);
            ((void (*)(id, SEL, CGSize))_spec_objc_msgSend)(layer, _spec_sel_registerName("setDrawableSize:"), dsz);
        }
    }
}

#pragma clang diagnostic push
#pragma clang diagnostic ignored "-Wdeprecated-declarations"

static void _spec_mac_runloop_cb(void* observer, unsigned long activity, void* info) {
    (void)observer; (void)activity; (void)info;
    if (!_spec_mac_in_send_event) return;
    bool resizing = false;
    for (int i = 0; i < SPEC_MAC_MAX_WINDOWS; i++) {
        SpecMacWindow* w = _spec_mac_windows[i];
        if (w && !w->closed && w->nswindow && _spec_m0_bool(w->nswindow, "inLiveResize")) {
            _spec_mac_sync_metrics(w);
            resizing = true;
        }
    }
    if (resizing) {
        swapcontext(&_spec_mac_ev_ctx, &_spec_mac_main_ctx);
    }
}

#pragma clang diagnostic pop

static bool _spec_mac_ensure_init(void) {
    if (_spec_mac_nsapp) return true;
    _spec_mac_objc = dlopen("/usr/lib/libobjc.A.dylib", RTLD_LAZY | RTLD_GLOBAL);
    _spec_mac_appkit = dlopen("/System/Library/Frameworks/AppKit.framework/AppKit", RTLD_LAZY | RTLD_GLOBAL);
    _spec_mac_quartz = dlopen("/System/Library/Frameworks/QuartzCore.framework/QuartzCore", RTLD_LAZY | RTLD_GLOBAL);
    _spec_mac_cg = dlopen("/System/Library/Frameworks/CoreGraphics.framework/CoreGraphics", RTLD_LAZY | RTLD_GLOBAL);
    _spec_mac_cf = dlopen("/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation", RTLD_LAZY | RTLD_GLOBAL);
    if (!_spec_mac_objc || !_spec_mac_appkit || !_spec_mac_quartz || !_spec_mac_cg) {
        _spec_set_win_error("Failed to dlopen macOS libobjc/AppKit/QuartzCore/CoreGraphics frameworks");
        return false;
    }
    _spec_objc_getClass = (PFN_spec_objc_getClass)dlsym(_spec_mac_objc, "objc_getClass");
    _spec_sel_registerName = (PFN_spec_sel_registerName)dlsym(_spec_mac_objc, "sel_registerName");
    _spec_objc_msgSend = dlsym(_spec_mac_objc, "objc_msgSend");
#if defined(__x86_64__)
    _spec_objc_msgSend_stret = dlsym(_spec_mac_objc, "objc_msgSend_stret");
    _spec_objc_msgSend_fpret = dlsym(_spec_mac_objc, "objc_msgSend_fpret");
#endif
    if (!_spec_objc_getClass || !_spec_sel_registerName || !_spec_objc_msgSend) {
        _spec_set_win_error("Failed to resolve libobjc runtime symbols");
        return false;
    }
    _spec_cg_cs_rgb = (PFN_CGColorSpaceCreateDeviceRGB)dlsym(_spec_mac_cg, "CGColorSpaceCreateDeviceRGB");
    _spec_cg_cs_rel = (PFN_CGColorSpaceRelease)dlsym(_spec_mac_cg, "CGColorSpaceRelease");
    _spec_cg_dp_create = (PFN_CGDataProviderCreateWithData)dlsym(_spec_mac_cg, "CGDataProviderCreateWithData");
    _spec_cg_dp_rel = (PFN_CGDataProviderRelease)dlsym(_spec_mac_cg, "CGDataProviderRelease");
    _spec_cg_img_create = (PFN_CGImageCreate)dlsym(_spec_mac_cg, "CGImageCreate");
    _spec_cg_img_rel = (PFN_CGImageRelease)dlsym(_spec_mac_cg, "CGImageRelease");

    if (_spec_mac_cf) {
        _spec_cf_rl_main = (PFN_CFRunLoopGetMain)dlsym(_spec_mac_cf, "CFRunLoopGetMain");
        _spec_cf_obs_create = (PFN_CFRunLoopObserverCreate)dlsym(_spec_mac_cf, "CFRunLoopObserverCreate");
        _spec_cf_rl_add_obs = (PFN_CFRunLoopAddObserver)dlsym(_spec_mac_cf, "CFRunLoopAddObserver");
        void** pCommon = (void**)dlsym(_spec_mac_cf, "kCFRunLoopCommonModes");
        if (pCommon) _spec_cf_common_modes = *pCommon;
        if (_spec_cf_rl_main && _spec_cf_obs_create && _spec_cf_rl_add_obs && _spec_cf_common_modes) {
            void* rl = _spec_cf_rl_main();
            void* obs = _spec_cf_obs_create(NULL, 32 /* kCFRunLoopBeforeWaiting */, 1, 0, _spec_mac_runloop_cb, NULL);
            if (rl && obs) {
                _spec_cf_rl_add_obs(rl, obs, _spec_cf_common_modes);
            }
        }
    }

    id cls_app = (id)_spec_objc_getClass("NSApplication");
    if (!cls_app) {
        _spec_set_win_error("NSApplication class not found");
        return false;
    }
    _spec_mac_nsapp = _spec_m0(cls_app, "sharedApplication");
    _spec_m1_ll(_spec_mac_nsapp, "setActivationPolicy:", 0);
    _spec_m0(_spec_mac_nsapp, "finishLaunching");
    _spec_m1_bool(_spec_mac_nsapp, "activateIgnoringOtherApps:", 1);

    id cls_str = (id)_spec_objc_getClass("NSString");
    _spec_mac_default_mode = _spec_m1_ptr(cls_str, "stringWithUTF8String:", "kCFRunLoopDefaultMode");
    _spec_m0(_spec_mac_default_mode, "retain");
    _spec_mac_pb_string_type = _spec_m1_ptr(cls_str, "stringWithUTF8String:", "public.utf8-plain-text");
    _spec_m0(_spec_mac_pb_string_type, "retain");
    _spec_mac_gravity_topleft = _spec_m1_ptr(cls_str, "stringWithUTF8String:", "topLeft");
    _spec_m0(_spec_mac_gravity_topleft, "retain");
    return true;
}

static void* _spec_mac_objc_alloc_cls_pair = NULL;
static void* _spec_mac_objc_reg_cls_pair = NULL;
static void* _spec_mac_class_add_method = NULL;

static void _spec_mac_push_ev(SpecMacWindow* w, int type, int a, int b, int c, int d);

static unsigned long _spec_mac_drag_entered(id self, SEL _cmd, id sender) {
    (void)self; (void)_cmd; (void)sender;
    return 1UL; /* NSDragOperationCopy */
}

static unsigned long _spec_mac_drag_updated(id self, SEL _cmd, id sender) {
    (void)self; (void)_cmd; (void)sender;
    return 1UL; /* NSDragOperationCopy */
}

static signed char _spec_mac_perform_drop(id self, SEL _cmd, id sender) {
    (void)_cmd;
    id nswin = _spec_m0(self, "window");
    SpecMacWindow* w = nswin ? _spec_mac_find_by_nswindow(nswin) : NULL;
    if (!w) return 0;
    id pb = _spec_m0(sender, "draggingPasteboard");
    if (!pb) return 0;
    CGPoint loc = _spec_m0_pt(sender, "draggingLocation");
    double sf = _spec_mac_scale(w);
    int px = (int)llround(loc.x * sf);
    int py = w->height - (int)llround(loc.y * sf);
    id ptype = _spec_m1_ptr((id)_spec_objc_getClass("NSString"), "stringWithUTF8String:", "NSFilenamesPboardType");
    id list = ptype ? _spec_m1_id(pb, "propertyListForType:", ptype) : nil;
    if (!list) return 0;
    long count = (long)_spec_m0_ll(list, "count");
    for (long i = 0; i < count; i++) {
        id item = ((id (*)(id, SEL, unsigned long))_spec_objc_msgSend)(list, _spec_sel_registerName("objectAtIndex:"), (unsigned long)i);
        const char* u8 = item ? _spec_m0_cstr(item, "UTF8String") : NULL;
        if (u8 && *u8) {
            _spec_drop_queue_push(&w->drop_q, u8);
            _spec_mac_push_ev(w, 13, px, py, 0, 0);
        }
    }
    return count > 0 ? 1 : 0;
}

static id _spec_mac_create_drop_view(CGRect frame) {
    if (!_spec_mac_objc_alloc_cls_pair) {
        _spec_mac_objc_alloc_cls_pair = dlsym(_spec_mac_objc, "objc_allocateClassPair");
        _spec_mac_objc_reg_cls_pair = dlsym(_spec_mac_objc, "objc_registerClassPair");
        _spec_mac_class_add_method = dlsym(_spec_mac_objc, "class_addMethod");
    }
    id drop_cls = (id)_spec_objc_getClass("SpecMacDropView");
    if (!drop_cls && _spec_mac_objc_alloc_cls_pair && _spec_mac_objc_reg_cls_pair && _spec_mac_class_add_method) {
        id nsview_cls = (id)_spec_objc_getClass("NSView");
        drop_cls = ((id (*)(id, const char*, size_t))_spec_mac_objc_alloc_cls_pair)(nsview_cls, "SpecMacDropView", 0);
        if (drop_cls) {
            ((signed char (*)(id, SEL, void*, const char*))_spec_mac_class_add_method)(
                drop_cls, _spec_sel_registerName("draggingEntered:"), (void*)_spec_mac_drag_entered, "Q@:@"
            );
            ((signed char (*)(id, SEL, void*, const char*))_spec_mac_class_add_method)(
                drop_cls, _spec_sel_registerName("draggingUpdated:"), (void*)_spec_mac_drag_updated, "Q@:@"
            );
            ((signed char (*)(id, SEL, void*, const char*))_spec_mac_class_add_method)(
                drop_cls, _spec_sel_registerName("performDragOperation:"), (void*)_spec_mac_perform_drop, "c@:@"
            );
            ((void (*)(id))_spec_mac_objc_reg_cls_pair)(drop_cls);
        }
    }
    if (!drop_cls) return nil;
    id view = _spec_m0(drop_cls, "alloc");
    view = ((id (*)(id, SEL, CGRect))_spec_objc_msgSend)(
        view, _spec_sel_registerName("initWithFrame:"), frame
    );
    if (view) {
        id ptype = _spec_m1_ptr((id)_spec_objc_getClass("NSString"), "stringWithUTF8String:", "NSFilenamesPboardType");
        if (ptype) {
            id arr = ((id (*)(id, SEL, id))_spec_objc_msgSend)(
                (id)_spec_objc_getClass("NSArray"), _spec_sel_registerName("arrayWithObject:"), ptype
            );
            if (arr) _spec_m1_id(view, "registerForDraggedTypes:", arr);
        }
    }
    return view;
}

static void _spec_mac_push_key(SpecMacWindow* w, int k) {
    int next = (w->key_tail + 1) % SPEC_MAC_KEY_QUEUE_CAP;
    if (next != w->key_head) { w->key_queue[w->key_tail] = k; w->key_tail = next; }
}

static void _spec_mac_push_char(SpecMacWindow* w, int ch) {
    int next = (w->char_tail + 1) % SPEC_MAC_KEY_QUEUE_CAP;
    if (next != w->char_head) { w->char_queue[w->char_tail] = ch; w->char_tail = next; }
}

static void _spec_mac_push_ev(SpecMacWindow* w, int type, int a, int b, int c, int d) {
    if (type == 3 && w->ev_head != w->ev_tail) {
        int idx = w->ev_tail;
        while (idx != w->ev_head) {
            idx = (idx - 1 + SPEC_MAC_EV_QUEUE_CAP) % SPEC_MAC_EV_QUEUE_CAP;
            if (w->ev_queue[idx].type != 3) break;
            if (w->ev_queue[idx].a == a && w->ev_queue[idx].c == c) {
                w->ev_queue[idx].b += b;
                return;
            }
        }
    }
    int next = (w->ev_tail + 1) % SPEC_MAC_EV_QUEUE_CAP;
    if (next != w->ev_head) {
        w->ev_queue[w->ev_tail].type = type;
        w->ev_queue[w->ev_tail].a = a;
        w->ev_queue[w->ev_tail].b = b;
        w->ev_queue[w->ev_tail].c = c;
        w->ev_queue[w->ev_tail].d = d;
        w->ev_tail = next;
    }
}

static int _spec_mac_translate_keycode(unsigned short kc, id ev) {
    switch (kc) {
        case 36:  return 13;   /* Return */
        case 76:  return 13;   /* Keypad Enter */
        case 48:  return 9;    /* Tab */
        case 51:  return 8;    /* Backspace */
        case 53:  return 27;   /* Escape */
        case 117: return 127;  /* Delete */
        case 126: return 1001; /* Up */
        case 125: return 1002; /* Down */
        case 123: return 1003; /* Left */
        case 124: return 1004; /* Right */
        case 115: return 1005; /* Home */
        case 119: return 1006; /* End */
        case 116: return 1007; /* PageUp */
        case 121: return 1008; /* PageDown */
        default: break;
    }
    if (ev) {
        id chars = _spec_m0(ev, "charactersIgnoringModifiers");
        const char* u8 = chars ? _spec_m0_cstr(chars, "UTF8String") : NULL;
        if (u8) {
            unsigned char c = (unsigned char)u8[0];
            if (c >= 'A' && c <= 'Z') c = (unsigned char)(c - 'A' + 'a');
            if (c >= 32 && c < 127) return (int)c;
        }
    }
    return 0;
}

static void _spec_mac_update_touch_centroid(SpecMacWindow* target, id ev, double sf) {
    if (!target || !ev) return;
    id touches = ((id (*)(id, SEL, unsigned long, id))_spec_objc_msgSend)(
        ev, _spec_sel_registerName("touchesMatchingPhase:inView:"), 7UL, nil);
    if (!touches) {
        target->touch_centroid_valid = 0;
        target->touch_count = 0;
        return;
    }
    unsigned long count = _spec_m0_u64(touches, "count");
    if (count < 2) {
        target->touch_centroid_valid = 0;
        target->touch_count = 0;
        return;
    }
    id arr = _spec_m0(touches, "allObjects");
    if (!arr) {
        target->touch_centroid_valid = 0;
        target->touch_count = 0;
        return;
    }
    double sum_x = 0.0;
    double sum_y = 0.0;
    int valid_count = 0;
    for (unsigned long i = 0; i < count; i++) {
        id touch = ((id (*)(id, SEL, unsigned long))_spec_objc_msgSend)(
            arr, _spec_sel_registerName("objectAtIndex:"), i);
        if (!touch) continue;
        CGPoint np = _spec_m0_pt(touch, "normalizedPosition");
        CGSize dsz = _spec_m0_sz(touch, "deviceSize");
        if (dsz.width <= 0.0 || dsz.height <= 0.0) continue;
        sum_x += np.x * dsz.width;
        sum_y += (1.0 - np.y) * dsz.height;
        valid_count++;
    }
    if (valid_count < 2) {
        target->touch_centroid_valid = 0;
        target->touch_count = 0;
        return;
    }
    double cx = sum_x / (double)valid_count;
    double cy = sum_y / (double)valid_count;
    if (target->touch_centroid_valid && target->touch_count == valid_count) {
        double gain = 2.5;
        target->pinch_pending_dx += (cx - target->touch_cx) * sf * gain;
        target->pinch_pending_dy += (cy - target->touch_cy) * sf * gain;
    }
    target->touch_cx = cx;
    target->touch_cy = cy;
    target->touch_count = valid_count;
    target->touch_centroid_valid = 1;
}

static int _spec_mac_translate_mods(unsigned long flags) {
    int m = 0;
    if (flags & (1UL << 17)) m |= 1; /* Shift */
    if (flags & (1UL << 18)) m |= 2; /* Control */
    if (flags & (1UL << 19)) m |= 4; /* Option/Alt */
    if (flags & (1UL << 20)) m |= 8; /* Command/Super */
    return m;
}

typedef struct {
    long long title_cstr;
    long long width;
    long long height;
    long long decorated;
    long long use_vulkan;
    long long result;
} SpecMacOpenExCtx;

static long long _spec_mac_open_ex_impl(long long title_cstr, long long width, long long height, long long decorated, long long use_vulkan) {
    if (!_spec_mac_ensure_init()) return -1;
    int wpx = width > 0 ? (int)width : 800;
    int hpx = height > 0 ? (int)height : 600;
    CGRect frame = CGRectMake(100.0, 100.0, (double)wpx, (double)hpx);
    unsigned long style = decorated ? (1UL | 2UL | 4UL | 8UL) : 0UL;

    id cls_win = (id)_spec_objc_getClass("NSWindow");
    id win = _spec_m0(cls_win, "alloc");
    win = ((id (*)(id, SEL, CGRect, unsigned long, unsigned long, signed char))_spec_objc_msgSend)(
        win, _spec_sel_registerName("initWithContentRect:styleMask:backing:defer:"),
        frame, style, 2UL, 0
    );
    if (!win) {
        _spec_set_win_error("Failed to create NSWindow");
        return -1;
    }
    _spec_m1_bool(win, "setReleasedWhenClosed:", 0);
    _spec_m1_bool(win, "setAcceptsMouseMovedEvents:", 1);
    if (!decorated) {
        _spec_m1_bool(win, "setOpaque:", 0);
        id cls_color = (id)_spec_objc_getClass("NSColor");
        if (cls_color) {
            id clear_col = _spec_m0(cls_color, "clearColor");
            if (clear_col) _spec_m1_id(win, "setBackgroundColor:", clear_col);
        }
        _spec_m1_bool(win, "setHasShadow:", 0);
        _spec_m1_bool(win, "setMovableByWindowBackground:", 1);
    }
    const char* t = (const char*)(intptr_t)title_cstr;
    if (t && *t) {
        id ns_title = _spec_m1_ptr((id)_spec_objc_getClass("NSString"), "stringWithUTF8String:", t);
        _spec_m1_id(win, "setTitle:", ns_title);
    }

    id cv = _spec_mac_create_drop_view(frame);
    if (cv) {
        _spec_m1_id(win, "setContentView:", cv);
        _spec_m0(cv, "release");
    } else {
        cv = _spec_m0(win, "contentView");
    }
    _spec_m1_bool(cv, "setWantsLayer:", 1);
    _spec_m1_bool(cv, "setAcceptsTouchEvents:", 1);
    _spec_m1_bool(cv, "setWantsRestingTouches:", 0);
    id layer = nil;
    if (use_vulkan) {
        id cls_metal = (id)_spec_objc_getClass("CAMetalLayer");
        if (cls_metal) {
            layer = _spec_m0(cls_metal, "layer");
            _spec_m1_id(cv, "setLayer:", layer);
        }
    } else {
        layer = _spec_m0(cv, "layer");
    }

    _spec_m1_id(win, "makeKeyAndOrderFront:", nil);
    _spec_m1_bool(_spec_mac_nsapp, "activateIgnoringOtherApps:", 1);

    SpecMacWindow* sw = (SpecMacWindow*)calloc(1, sizeof(SpecMacWindow));
    if (!sw) return -1;
    sw->nswindow = win;
    sw->content_view = cv;
    sw->metal_layer = layer;
    sw->width = wpx;
    sw->height = hpx;
    sw->decorated = decorated ? 1 : 0;
    sw->use_vulkan = use_vulkan ? 1 : 0;
    sw->scale_milli = 1000;
    _spec_mac_sync_metrics(sw);
    _spec_mac_register_win(sw);
    return (long long)(intptr_t)sw;
}

static void _spec_mac_open_ex_main(void* arg) {
    SpecMacOpenExCtx* c = (SpecMacOpenExCtx*)arg;
    c->result = _spec_mac_open_ex_impl(c->title_cstr, c->width, c->height, c->decorated, c->use_vulkan);
}

long long spec_pal_window_open_ex(long long title_cstr, long long width, long long height, long long decorated, long long use_vulkan) {
    if (pthread_main_np()) {
        return _spec_mac_open_ex_impl(title_cstr, width, height, decorated, use_vulkan);
    }
    SpecMacOpenExCtx ctx = { title_cstr, width, height, decorated, use_vulkan, -1 };
    dispatch_sync_f(dispatch_get_main_queue(), &ctx, _spec_mac_open_ex_main);
    return ctx.result;
}

long long spec_pal_window_open(long long title_cstr, long long width, long long height, long long decorated) {
    return spec_pal_window_open_ex(title_cstr, width, height, decorated, 0);
}

long long spec_pal_window_display_handle(long long handle) {
    (void)handle;
    return 0;
}

long long spec_pal_window_surface_handle(long long handle) {
    SpecMacWindow* w = (SpecMacWindow*)(intptr_t)handle;
    return w ? (long long)(intptr_t)w->metal_layer : 0;
}

long long spec_pal_window_dpi(long long handle) {
    SpecMacWindow* w = (SpecMacWindow*)(intptr_t)handle;
    if (!w || w->scale_milli <= 0) return 96;
    return ((long long)w->scale_milli * 96LL + 500LL) / 1000LL;
}

long long spec_pal_window_scale_milli(long long handle) {
    SpecMacWindow* w = (SpecMacWindow*)(intptr_t)handle;
    return w ? (long long)w->scale_milli : 1000;
}

#pragma clang diagnostic push
#pragma clang diagnostic ignored "-Wdeprecated-declarations"

static void _spec_mac_ev_fiber_proc(void) {
    for (;;) {
        SpecMacWindow* w = _spec_mac_poll_win;
        if (w && !w->closed) {
            id until = nil;
            if (_spec_mac_poll_timeout_ms > 0) {
                until = _spec_m1_dbl((id)_spec_objc_getClass("NSDate"), "dateWithTimeIntervalSinceNow:", (double)_spec_mac_poll_timeout_ms / 1000.0);
            } else {
                until = _spec_m0((id)_spec_objc_getClass("NSDate"), "distantPast");
            }

            for (;;) {
                id ev = ((id (*)(id, SEL, unsigned long, id, id, signed char))_spec_objc_msgSend)(
                    _spec_mac_nsapp,
                    _spec_sel_registerName("nextEventMatchingMask:untilDate:inMode:dequeue:"),
                    0xFFFFFFFFFFFFFFFFULL, until, _spec_mac_default_mode, 1
                );
                if (!ev) break;
                until = _spec_m0((id)_spec_objc_getClass("NSDate"), "distantPast");

                unsigned long etype = _spec_m0_u64(ev, "type");
                unsigned long mflags = _spec_m0_u64(ev, "modifierFlags");
                id ev_win = _spec_m0(ev, "window");
                SpecMacWindow* target = ev_win ? _spec_mac_find_by_nswindow(ev_win) : NULL;
                if (!target) {
                    id kw = _spec_m0(_spec_mac_nsapp, "keyWindow");
                    if (kw) target = _spec_mac_find_by_nswindow(kw);
                }
                if (!target) target = w;

                target->mods = _spec_mac_translate_mods(mflags);
                _spec_mac_sync_metrics(target);
                double sf = _spec_mac_scale(target);

                if (etype == 1 || etype == 2 || etype == 3 || etype == 4 || etype == 5 || etype == 6 || etype == 7 || etype == 25 || etype == 26 || etype == 27) {
                    CGPoint pt = _spec_m0_pt(ev, "locationInWindow");
                    int px = _spec_mac_round_px(pt.x * sf);
                    int py = target->height - _spec_mac_round_px(pt.y * sf);
                    bool own_win = (ev_win == target->nswindow);
                    bool in_bounds = own_win && (px >= 0 && px < target->width && py >= 0 && py < target->height);
                    if (etype == 5) {
                        if (in_bounds && _spec_mac_cursor_over_content(target)) {
                            target->pointer_x = px;
                            target->pointer_y = py;
                            if (!target->pointer_on_surface) {
                                target->pointer_on_surface = 1;
                                _spec_mac_push_ev(target, 10, 1, px, py, 0);
                            }
                            _spec_mac_push_ev(target, 1, px, py, 0, 0);
                        } else if (target->pointer_on_surface) {
                            target->pointer_on_surface = 0;
                            _spec_mac_push_ev(target, 10, 0, -1, -1, 0);
                            _spec_mac_push_ev(target, 1, -1, -1, 0, 0);
                        }
                    } else if (etype == 1 || etype == 3 || etype == 25) {
                        if (in_bounds) {
                            target->pointer_x = px;
                            target->pointer_y = py;
                            if (!target->pointer_on_surface) {
                                target->pointer_on_surface = 1;
                                _spec_mac_push_ev(target, 10, 1, px, py, 0);
                            }
                            if (etype == 1) {
                                target->pointer_down = 1;
                                if (target->last_mouse_down_ev) _spec_m0(target->last_mouse_down_ev, "release");
                                target->last_mouse_down_ev = _spec_m0(ev, "retain");
                                target->click_pending = 1;
                                target->click_x = px;
                                target->click_y = py;
                                _spec_mac_push_ev(target, 2, 0x110, 1, px, py);
                            } else if (etype == 3) {
                                target->rclick_pending = 1;
                                target->rclick_x = px;
                                target->rclick_y = py;
                                _spec_mac_push_ev(target, 2, 0x111, 1, px, py);
                            } else {
                                _spec_mac_push_ev(target, 2, 0x112, 1, px, py);
                            }
                        }
                    } else if (own_win || target->pointer_down) {
                        target->pointer_x = px;
                        target->pointer_y = py;
                        if (etype == 2) {
                            target->pointer_down = 0;
                            _spec_mac_push_ev(target, 2, 0x110, 0, px, py);
                        } else if (etype == 4) {
                            _spec_mac_push_ev(target, 2, 0x111, 0, px, py);
                        } else if (etype == 26) {
                            _spec_mac_push_ev(target, 2, 0x112, 0, px, py);
                        } else {
                            _spec_mac_push_ev(target, 1, px, py, 0, 0);
                        }
                    }
                } else if (etype == 10) { /* KeyDown */
                    unsigned short kc = (unsigned short)_spec_m0_u64(ev, "keyCode");
                    int tk = _spec_mac_translate_keycode(kc, ev);
                    if (tk != 0) {
                        _spec_mac_push_key(target, tk);
                        _spec_mac_push_ev(target, 4, tk, 1, target->mods, 0);
                    }
                    if (!(target->mods & (2 | 8)) && tk < 1000) {
                        id chars = _spec_m0(ev, "characters");
                        const char* u8 = chars ? _spec_m0_cstr(chars, "UTF8String") : NULL;
                        if (u8 && (unsigned char)u8[0] >= 32 && (unsigned char)u8[0] != 127) {
                            unsigned int cp = (unsigned char)u8[0];
                            if ((cp & 0xE0) == 0xC0 && u8[1]) cp = ((cp & 0x1F) << 6) | ((unsigned char)u8[1] & 0x3F);
                            else if ((cp & 0xF0) == 0xE0 && u8[1] && u8[2]) cp = ((cp & 0x0F) << 12) | (((unsigned char)u8[1] & 0x3F) << 6) | ((unsigned char)u8[2] & 0x3F);
                            else if ((cp & 0xF8) == 0xF0 && u8[1] && u8[2] && u8[3]) cp = ((cp & 0x07) << 18) | (((unsigned char)u8[1] & 0x3F) << 12) | (((unsigned char)u8[2] & 0x3F) << 6) | ((unsigned char)u8[3] & 0x3F);
                            if (cp < 0xF700 || cp > 0xF8FF) {
                                _spec_mac_push_char(target, (int)cp);
                                _spec_mac_push_ev(target, 5, (int)cp, target->mods, 0, 0);
                            }
                        }
                    }
                } else if (etype == 11) { /* KeyUp */
                    unsigned short kc = (unsigned short)_spec_m0_u64(ev, "keyCode");
                    int tk = _spec_mac_translate_keycode(kc, ev);
                    if (tk != 0) {
                        _spec_mac_push_ev(target, 4, tk, 0, target->mods, 0);
                    }
                } else if (etype == 29) { /* NSEventTypeGesture */
                    if (target->pinch_active) {
                        _spec_mac_update_touch_centroid(target, ev, sf);
                    }
                } else if (etype == 30) { /* NSEventTypeMagnify */
                    unsigned long phase = _spec_m0_u64(ev, "phase");
                    double mag = _spec_m0_dbl(ev, "magnification");
                    if (phase == 1 || (!target->pinch_active && phase != 8 && phase != 16)) {
                        target->pinch_active = 1;
                        target->pinch_scale = 1.0;
                        target->touch_centroid_valid = 0;
                        target->touch_count = 0;
                        target->pinch_dx_rem = 0.0;
                        target->pinch_dy_rem = 0.0;
                        target->pinch_pending_dx = 0.0;
                        target->pinch_pending_dy = 0.0;
                        _spec_mac_push_ev(target, 12, 0, 1000, 2, 0);
                        _spec_mac_update_touch_centroid(target, ev, sf);
                    }
                    if (phase == 4 || (phase == 0 && target->pinch_active)) {
                        _spec_mac_update_touch_centroid(target, ev, sf);
                        target->pinch_scale *= (1.0 + mag);
                        if (target->pinch_scale < 0.05) target->pinch_scale = 0.05;
                        int permille = (int)(target->pinch_scale * 1000.0 + 0.5);
                        double total_dx = target->pinch_pending_dx + target->pinch_dx_rem;
                        double total_dy = target->pinch_pending_dy + target->pinch_dy_rem;
                        int dx = (int)total_dx;
                        int dy = (int)total_dy;
                        target->pinch_dx_rem = total_dx - (double)dx;
                        target->pinch_dy_rem = total_dy - (double)dy;
                        target->pinch_pending_dx = 0.0;
                        target->pinch_pending_dy = 0.0;
                        _spec_mac_push_ev(target, 12, 1, permille, dx, dy);
                    }
                    if (phase == 8 || phase == 16) {
                        if (target->pinch_active) {
                            target->pinch_active = 0;
                            target->touch_centroid_valid = 0;
                            target->touch_count = 0;
                            target->pinch_dx_rem = 0.0;
                            target->pinch_dy_rem = 0.0;
                            target->pinch_pending_dx = 0.0;
                            target->pinch_pending_dy = 0.0;
                            _spec_mac_push_ev(target, 12, 2, 1000, (phase == 16) ? 1 : 0, 0);
                        }
                    }
                } else if (etype == 22) { /* ScrollWheel */
                    if (target->pinch_active) {
                        target->scroll_rem_x = 0.0;
                        target->scroll_rem_y = 0.0;
                    } else {
                    double dx = _spec_m0_dbl(ev, "scrollingDeltaX");
                    double dy = _spec_m0_dbl(ev, "scrollingDeltaY");
                    int precise = _spec_m0_bool(ev, "hasPreciseScrollingDeltas") ? 1 : 0;
                    int idy = 0;
                    int idx = 0;
                    if (precise) {
                        target->scroll_rem_y += dy * sf;
                        target->scroll_rem_x += dx * sf;
                        idy = (int)target->scroll_rem_y;
                        idx = (int)target->scroll_rem_x;
                        target->scroll_rem_y -= (double)idy;
                        target->scroll_rem_x -= (double)idx;
                    } else {
                        target->scroll_rem_y = 0.0;
                        target->scroll_rem_x = 0.0;
                        idy = (int)(dy > 0.0 ? dy + 0.5 : (dy < 0.0 ? dy - 0.5 : 0.0));
                        if (idy == 0 && dy != 0.0) idy = (dy > 0.0) ? 1 : -1;
                        idx = (int)(dx > 0.0 ? dx + 0.5 : (dx < 0.0 ? dx - 0.5 : 0.0));
                        if (idx == 0 && dx != 0.0) idx = (dx > 0.0) ? 1 : -1;
                    }
                    target->scroll_x += idx;
                    target->scroll_y += idy;
                    if (idy != 0) {
                        int axis = (target->mods & 1) ? 1 : 0;
                        _spec_mac_push_ev(target, 3, axis, -idy, precise, 0);
                    }
                    if (idx != 0) {
                        _spec_mac_push_ev(target, 3, 1, -idx, precise, 0);
                    }
                    }
                }

                if (etype == 10 && (target->mods & 8)) {
                    id mm = _spec_m0(_spec_mac_nsapp, "mainMenu");
                    if (mm) {
                        ((signed char (*)(id, SEL, id))_spec_objc_msgSend)(mm, _spec_sel_registerName("performKeyEquivalent:"), ev);
                    }
                } else if (etype != 10 && etype != 11 && etype != 22) {
                    _spec_mac_in_send_event = true;
                    _spec_m1_id(_spec_mac_nsapp, "sendEvent:", ev);
                    _spec_mac_in_send_event = false;
                }
            }
            _spec_m0(_spec_mac_nsapp, "updateWindows");
            for (int i = 0; i < SPEC_MAC_MAX_WINDOWS; i++) {
                SpecMacWindow* mw = _spec_mac_windows[i];
                if (mw && !mw->closed) {
                    _spec_mac_sync_metrics(mw);
                    if (mw->pointer_on_surface && !mw->pointer_down && !_spec_mac_cursor_over_content(mw)) {
                        mw->pointer_on_surface = 0;
                        _spec_mac_push_ev(mw, 10, 0, -1, -1, 0);
                        _spec_mac_push_ev(mw, 1, -1, -1, 0, 0);
                    }
                }
            }
        }
        swapcontext(&_spec_mac_ev_ctx, &_spec_mac_main_ctx);
    }
}

long long spec_pal_window_poll_timeout(long long handle, long long timeout_ms) {
    SpecMacWindow* w = (SpecMacWindow*)(intptr_t)handle;
    if (!w || w->closed) return 0;
    if (!_spec_m0_bool(w->nswindow, "isVisible")) {
        w->closed = 1;
        return 0;
    }

    _spec_mac_poll_win = w;
    _spec_mac_poll_timeout_ms = timeout_ms;
    if (!_spec_mac_fiber_ready) {
        if (!_spec_mac_ev_stack) {
            _spec_mac_ev_stack = malloc(2 * 1024 * 1024);
        }
        if (_spec_mac_ev_stack) {
            getcontext(&_spec_mac_ev_ctx);
            _spec_mac_ev_ctx.uc_stack.ss_sp = _spec_mac_ev_stack;
            _spec_mac_ev_ctx.uc_stack.ss_size = 2 * 1024 * 1024;
            _spec_mac_ev_ctx.uc_link = &_spec_mac_main_ctx;
            makecontext(&_spec_mac_ev_ctx, _spec_mac_ev_fiber_proc, 0);
            _spec_mac_fiber_ready = true;
        }
    }
    if (_spec_mac_fiber_ready) {
        swapcontext(&_spec_mac_main_ctx, &_spec_mac_ev_ctx);
    }

    if (!_spec_m0_bool(w->nswindow, "isVisible")) {
        w->closed = 1;
        return 0;
    }
    return 1;
}

#pragma clang diagnostic pop

long long spec_pal_window_poll(long long handle) {
    return spec_pal_window_poll_timeout(handle, 0);
}

static void _spec_mac_close_win_main(void* arg) {
    id win = (id)arg;
    if (win) {
        _spec_m1_id(win, "close", nil);
        _spec_m0(win, "release");
    }
}

long long spec_pal_window_close(long long handle) {
    SpecMacWindow* w = (SpecMacWindow*)(intptr_t)handle;
    if (!w) return 0;
    _spec_mac_unregister_win(w);
    if (!w->closed && w->nswindow) {
        if (pthread_main_np()) {
            _spec_m1_id(w->nswindow, "close", nil);
            _spec_m0(w->nswindow, "release");
        } else {
            dispatch_async_f(dispatch_get_main_queue(), (void*)w->nswindow, _spec_mac_close_win_main);
        }
    }
    if (w->last_mouse_down_ev) _spec_m0(w->last_mouse_down_ev, "release");
    _spec_drop_queue_free(&w->drop_q);
    if (w->clip_utf8) free(w->clip_utf8);
    free(w);
    return 0;
}

long long spec_pal_window_next_key(long long handle) {
    SpecMacWindow* w = (SpecMacWindow*)(intptr_t)handle;
    if (!w || w->key_head == w->key_tail) return 0;
    int k = w->key_queue[w->key_head];
    w->key_head = (w->key_head + 1) % SPEC_MAC_KEY_QUEUE_CAP;
    return (long long)k;
}

long long spec_pal_window_next_char(long long handle) {
    SpecMacWindow* w = (SpecMacWindow*)(intptr_t)handle;
    if (!w || w->char_head == w->char_tail) return 0;
    int ch = w->char_queue[w->char_head];
    w->char_head = (w->char_head + 1) % SPEC_MAC_KEY_QUEUE_CAP;
    return (long long)ch;
}

long long spec_pal_window_width(long long handle) {
    SpecMacWindow* w = (SpecMacWindow*)(intptr_t)handle;
    return w ? (long long)w->width : 0;
}

long long spec_pal_window_height(long long handle) {
    SpecMacWindow* w = (SpecMacWindow*)(intptr_t)handle;
    return w ? (long long)w->height : 0;
}

long long spec_pal_window_pointer_x(long long handle) {
    SpecMacWindow* w = (SpecMacWindow*)(intptr_t)handle;
    return w ? (long long)w->pointer_x : 0;
}

long long spec_pal_window_pointer_y(long long handle) {
    SpecMacWindow* w = (SpecMacWindow*)(intptr_t)handle;
    return w ? (long long)w->pointer_y : 0;
}

long long spec_pal_window_poll_click(long long handle) {
    SpecMacWindow* w = (SpecMacWindow*)(intptr_t)handle;
    if (!w || !w->click_pending) return 0;
    w->click_pending = 0;
    return 1;
}

long long spec_pal_window_click_x(long long handle) {
    SpecMacWindow* w = (SpecMacWindow*)(intptr_t)handle;
    return w ? (long long)w->click_x : 0;
}

long long spec_pal_window_click_y(long long handle) {
    SpecMacWindow* w = (SpecMacWindow*)(intptr_t)handle;
    return w ? (long long)w->click_y : 0;
}

long long spec_pal_window_poll_right_click(long long handle) {
    SpecMacWindow* w = (SpecMacWindow*)(intptr_t)handle;
    if (!w || !w->rclick_pending) return 0;
    w->rclick_pending = 0;
    return 1;
}

long long spec_pal_window_right_click_x(long long handle) {
    SpecMacWindow* w = (SpecMacWindow*)(intptr_t)handle;
    return w ? (long long)w->rclick_x : 0;
}

long long spec_pal_window_right_click_y(long long handle) {
    SpecMacWindow* w = (SpecMacWindow*)(intptr_t)handle;
    return w ? (long long)w->rclick_y : 0;
}

long long spec_pal_window_poll_event(long long handle, long long out_5_i32_ptr) {
    SpecMacWindow* w = (SpecMacWindow*)(intptr_t)handle;
    if (!w || w->ev_head == w->ev_tail || !out_5_i32_ptr) return 0;
    int* out = (int*)(intptr_t)out_5_i32_ptr;
    SpecMacEvent e = w->ev_queue[w->ev_head];
    w->ev_head = (w->ev_head + 1) % SPEC_MAC_EV_QUEUE_CAP;
    out[0] = e.type; out[1] = e.a; out[2] = e.b; out[3] = e.c; out[4] = e.d;
    return 1;
}

long long spec_pal_window_poll_scroll_y(long long handle) {
    SpecMacWindow* w = (SpecMacWindow*)(intptr_t)handle;
    if (!w) return 0;
    int v = w->scroll_y;
    w->scroll_y = 0;
    return (long long)v;
}

long long spec_pal_window_poll_scroll_x(long long handle) {
    SpecMacWindow* w = (SpecMacWindow*)(intptr_t)handle;
    if (!w) return 0;
    int v = w->scroll_x;
    w->scroll_x = 0;
    return (long long)v;
}

long long spec_pal_window_pointer_down(long long handle) {
    SpecMacWindow* w = (SpecMacWindow*)(intptr_t)handle;
    return w ? (long long)w->pointer_down : 0;
}

typedef struct {
    id win;
    char* title;
} SpecMacSetTitleCtx;

static void _spec_mac_set_title_main(void* arg) {
    SpecMacSetTitleCtx* c = (SpecMacSetTitleCtx*)arg;
    if (c) {
        if (c->win && c->title) {
            id ns = _spec_m1_ptr((id)_spec_objc_getClass("NSString"), "stringWithUTF8String:", c->title);
            _spec_m1_id(c->win, "setTitle:", ns);
        }
        if (c->win) _spec_m0(c->win, "release");
        free(c->title);
        free(c);
    }
}

long long spec_pal_window_set_title(long long handle, long long title_cstr) {
    SpecMacWindow* w = (SpecMacWindow*)(intptr_t)handle;
    const char* t = (const char*)(intptr_t)title_cstr;
    if (!w || !w->nswindow || !t) return 0;
    if (pthread_main_np()) {
        id ns = _spec_m1_ptr((id)_spec_objc_getClass("NSString"), "stringWithUTF8String:", t);
        _spec_m1_id(w->nswindow, "setTitle:", ns);
        return 1;
    }
    SpecMacSetTitleCtx* ctx = (SpecMacSetTitleCtx*)malloc(sizeof(SpecMacSetTitleCtx));
    if (!ctx) return 0;
    ctx->win = _spec_m0(w->nswindow, "retain");
    ctx->title = strdup(t);
    dispatch_async_f(dispatch_get_main_queue(), ctx, _spec_mac_set_title_main);
    return 1;
}

long long spec_pal_window_mods(long long handle) {
    SpecMacWindow* w = (SpecMacWindow*)(intptr_t)handle;
    return w ? (long long)w->mods : 0;
}

static bool _spec_mac_cursor_hidden = false;

static void _spec_mac_set_cursor_main(void* arg) {
    long long kind = (long long)(intptr_t)arg;
    id cls = (id)_spec_objc_getClass("NSCursor");
    if (!cls) return;
    if (kind == 11) {
        if (!_spec_mac_cursor_hidden) {
            _spec_m0(cls, "hide");
            _spec_mac_cursor_hidden = true;
        }
        return;
    }
    if (_spec_mac_cursor_hidden) {
        _spec_m0(cls, "unhide");
        _spec_mac_cursor_hidden = false;
    }
    id cur = nil;
    if (kind == 1) cur = _spec_m0(cls, "IBeamCursor");
    else if (kind == 2) cur = _spec_m0(cls, "pointingHandCursor");
    else if (kind == 3) cur = _spec_m0(cls, "resizeLeftRightCursor");
    else if (kind == 4) cur = _spec_m0(cls, "resizeUpDownCursor");
    else if (kind == 5) cur = _spec_m0(cls, "resizeLeftRightCursor");
    else if (kind == 6) cur = _spec_m0(cls, "resizeLeftRightCursor");
    else if (kind == 7) cur = _spec_m0(cls, "crosshairCursor");
    else if (kind == 8) cur = _spec_m0(cls, "openHandCursor");
    else if (kind == 9) cur = _spec_m0(cls, "arrowCursor");
    else if (kind == 10) cur = _spec_m0(cls, "operationNotAllowedCursor");
    else cur = _spec_m0(cls, "arrowCursor");
    if (cur) _spec_m0(cur, "set");
}

long long spec_pal_window_set_cursor(long long handle, long long kind) {
    (void)handle;
    if (pthread_main_np()) {
        _spec_mac_set_cursor_main((void*)(intptr_t)kind);
        return 1;
    }
    dispatch_async_f(dispatch_get_main_queue(), (void*)(intptr_t)kind, _spec_mac_set_cursor_main);
    return 1;
}

typedef struct {
    void* copy;
    int width;
    int height;
    double pt_w;
    double pt_h;
    double hot_x;
    double hot_y;
} SpecMacCustomCursorCtx;

static void _spec_mac_set_custom_cursor_main(void* arg) {
    SpecMacCustomCursorCtx* c = (SpecMacCustomCursorCtx*)arg;
    if (!c) return;
    id cls_cur = (id)_spec_objc_getClass("NSCursor");
    if (cls_cur && _spec_mac_cursor_hidden) {
        _spec_m0(cls_cur, "unhide");
        _spec_mac_cursor_hidden = false;
    }
    if (_spec_cg_cs_rgb && _spec_cg_dp_create && _spec_cg_img_create && cls_cur) {
        size_t byte_len = (size_t)c->width * (size_t)c->height * 4;
        CGColorSpaceRef cs = _spec_cg_cs_rgb();
        CGDataProviderRef dp = _spec_cg_dp_create(NULL, c->copy, byte_len, _spec_mac_free_pixels);
        if (dp) {
            CGImageRef img = _spec_cg_img_create(
                (size_t)c->width, (size_t)c->height, 8, 32, (size_t)c->width * 4,
                cs, (CGBitmapInfo)(kCGBitmapByteOrder32Little | kCGImageAlphaFirst),
                dp, NULL, true, kCGRenderingIntentDefault
            );
            if (img) {
                id cls_img = (id)_spec_objc_getClass("NSImage");
                if (cls_img) {
                    id nsimg = _spec_m0(cls_img, "alloc");
                    CGSize sz = CGSizeMake(c->pt_w, c->pt_h);
                    nsimg = ((id (*)(id, SEL, CGImageRef, CGSize))_spec_objc_msgSend)(
                        nsimg, _spec_sel_registerName("initWithCGImage:size:"), img, sz
                    );
                    if (nsimg) {
                        id nscur = _spec_m0(cls_cur, "alloc");
                        CGPoint hot = CGPointMake(c->hot_x, c->hot_y);
                        nscur = ((id (*)(id, SEL, id, CGPoint))_spec_objc_msgSend)(
                            nscur, _spec_sel_registerName("initWithImage:hotSpot:"), nsimg, hot
                        );
                        if (nscur) {
                            _spec_m0(nscur, "set");
                            _spec_m0(nscur, "release");
                        }
                        _spec_m0(nsimg, "release");
                    }
                }
                _spec_cg_img_rel(img);
            }
            _spec_cg_dp_rel(dp);
        } else {
            free(c->copy);
        }
        if (cs) _spec_cg_cs_rel(cs);
    } else {
        free(c->copy);
    }
    free(c);
}

long long spec_pal_window_set_custom_cursor(long long handle, long long pixels_addr, long long width, long long height, long long hot_x, long long hot_y) {
    SpecMacWindow* w = (SpecMacWindow*)(intptr_t)handle;
    if (!pixels_addr || width <= 0 || height <= 0) {
        return spec_pal_window_set_cursor(handle, 0);
    }
    size_t byte_len = (size_t)width * (size_t)height * 4;
    void* copy = malloc(byte_len);
    if (!copy) return 0;
    memcpy(copy, (const void*)(intptr_t)pixels_addr, byte_len);
    double sf = w ? _spec_mac_scale(w) : 1.0;
    if (sf <= 0.0) sf = 1.0;
    SpecMacCustomCursorCtx* ctx = (SpecMacCustomCursorCtx*)malloc(sizeof(SpecMacCustomCursorCtx));
    if (!ctx) { free(copy); return 0; }
    ctx->copy = copy;
    ctx->width = (int)width;
    ctx->height = (int)height;
    ctx->pt_w = (double)width / sf;
    ctx->pt_h = (double)height / sf;
    ctx->hot_x = (double)hot_x / sf;
    ctx->hot_y = (double)hot_y / sf;
    if (pthread_main_np()) {
        _spec_mac_set_custom_cursor_main(ctx);
        return 1;
    }
    dispatch_async_f(dispatch_get_main_queue(), ctx, _spec_mac_set_custom_cursor_main);
    return 1;
}

typedef struct {
    id win;
    double pt_w;
    double pt_h;
} SpecMacSetMinSizeCtx;

static void _spec_mac_set_min_size_main(void* arg) {
    SpecMacSetMinSizeCtx* c = (SpecMacSetMinSizeCtx*)arg;
    if (c) {
        if (c->win) {
            CGSize sz = CGSizeMake(c->pt_w, c->pt_h);
            ((void (*)(id, SEL, CGSize))_spec_objc_msgSend)(c->win, _spec_sel_registerName("setContentMinSize:"), sz);
            _spec_m0(c->win, "release");
        }
        free(c);
    }
}

long long spec_pal_window_set_min_size(long long handle, long long min_w, long long min_h) {
    SpecMacWindow* w = (SpecMacWindow*)(intptr_t)handle;
    if (!w || !w->nswindow) return 0;
    w->min_w = (int)min_w;
    w->min_h = (int)min_h;
    double sf = _spec_mac_scale(w);
    double pt_w = min_w > 0 ? ((double)min_w / sf) : 0.0;
    double pt_h = min_h > 0 ? ((double)min_h / sf) : 0.0;
    if (pthread_main_np()) {
        CGSize sz = CGSizeMake(pt_w, pt_h);
        ((void (*)(id, SEL, CGSize))_spec_objc_msgSend)(w->nswindow, _spec_sel_registerName("setContentMinSize:"), sz);
        return 1;
    }
    SpecMacSetMinSizeCtx* ctx = (SpecMacSetMinSizeCtx*)malloc(sizeof(SpecMacSetMinSizeCtx));
    if (!ctx) return 0;
    ctx->win = _spec_m0(w->nswindow, "retain");
    ctx->pt_w = pt_w;
    ctx->pt_h = pt_h;
    dispatch_async_f(dispatch_get_main_queue(), ctx, _spec_mac_set_min_size_main);
    return 1;
}

long long spec_pal_window_set_app_id(long long handle, long long app_id_cstr) {
    (void)handle; (void)app_id_cstr;
    return 1;
}

long long spec_pal_window_set_icon(long long handle, long long pixels_addr, long long width, long long height) {
    (void)handle;
    if (!_spec_mac_nsapp || !pixels_addr || width <= 0 || height <= 0) return 0;
    /* When running from a .app bundle that already declares its icon in Info.plist,
     * preserve the bundle icon in the Dock so macOS icon tinting / Dark / Clear styles apply. */
    id cls_bundle = (id)_spec_objc_getClass("NSBundle");
    if (cls_bundle) {
        id main_bundle = _spec_m0(cls_bundle, "mainBundle");
        if (main_bundle) {
            id cls_str = (id)_spec_objc_getClass("NSString");
            id k_file = cls_str ? _spec_m1_ptr(cls_str, "stringWithUTF8String:", "CFBundleIconFile") : nil;
            id k_name = cls_str ? _spec_m1_ptr(cls_str, "stringWithUTF8String:", "CFBundleIconName") : nil;
            id has_file = k_file ? _spec_m1_id(main_bundle, "objectForInfoDictionaryKey:", k_file) : nil;
            id has_name = k_name ? _spec_m1_id(main_bundle, "objectForInfoDictionaryKey:", k_name) : nil;
            if (has_file || has_name) return 1;
        }
    }
    if (!_spec_cg_cs_rgb || !_spec_cg_dp_create || !_spec_cg_img_create) return 0;
    size_t byte_len = (size_t)width * (size_t)height * 4;
    void* copy = malloc(byte_len);
    if (!copy) return 0;
    memcpy(copy, (const void*)(intptr_t)pixels_addr, byte_len);
    CGColorSpaceRef cs = _spec_cg_cs_rgb();
    CGDataProviderRef dp = _spec_cg_dp_create(NULL, copy, byte_len, _spec_mac_free_pixels);
    if (!dp) {
        free(copy);
        if (cs) _spec_cg_cs_rel(cs);
        return 0;
    }
    CGImageRef img = _spec_cg_img_create(
        (size_t)width, (size_t)height, 8, 32, (size_t)width * 4,
        cs, (CGBitmapInfo)(kCGBitmapByteOrder32Little | kCGImageAlphaFirst),
        dp, NULL, true, kCGRenderingIntentDefault
    );
    if (img) {
        id cls_img = (id)_spec_objc_getClass("NSImage");
        if (cls_img) {
            id nsimg = _spec_m0(cls_img, "alloc");
            CGSize sz = CGSizeMake((double)width, (double)height);
            nsimg = ((id (*)(id, SEL, CGImageRef, CGSize))_spec_objc_msgSend)(
                nsimg, _spec_sel_registerName("initWithCGImage:size:"), img, sz
            );
            if (nsimg) {
                _spec_m1_id(_spec_mac_nsapp, "setApplicationIconImage:", nsimg);
                _spec_m0(nsimg, "release");
            }
        }
        _spec_cg_img_rel(img);
    }
    _spec_cg_dp_rel(dp);
    if (cs) _spec_cg_cs_rel(cs);
    return img ? 1 : 0;
}

long long spec_pal_window_set_clipboard(long long handle, long long text_cstr) {
    (void)handle;
    const char* t = (const char*)(intptr_t)text_cstr;
    if (!t || !_spec_mac_pb_string_type) return 0;
    id pb = _spec_m0((id)_spec_objc_getClass("NSPasteboard"), "generalPasteboard");
    if (!pb) return 0;
    _spec_m0(pb, "clearContents");
    id ns = _spec_m1_ptr((id)_spec_objc_getClass("NSString"), "stringWithUTF8String:", t);
    ((signed char (*)(id, SEL, id, id))_spec_objc_msgSend)(pb, _spec_sel_registerName("setString:forType:"), ns, _spec_mac_pb_string_type);
    return 1;
}

long long spec_pal_window_get_clipboard(long long handle) {
    SpecMacWindow* w = (SpecMacWindow*)(intptr_t)handle;
    if (!w || !_spec_mac_pb_string_type) return 0;
    id pb = _spec_m0((id)_spec_objc_getClass("NSPasteboard"), "generalPasteboard");
    if (!pb) return 0;
    id ns = _spec_m1_id(pb, "stringForType:", _spec_mac_pb_string_type);
    const char* u8 = ns ? _spec_m0_cstr(ns, "UTF8String") : NULL;
    if (!u8) return 0;
    if (w->clip_utf8) free(w->clip_utf8);
    w->clip_utf8 = strdup(u8);
    return (long long)(intptr_t)w->clip_utf8;
}

long long spec_pal_window_pop_dropped_file(long long handle) {
    SpecMacWindow* w = (SpecMacWindow*)(intptr_t)handle;
    if (!w) return 0;
    return _spec_drop_queue_pop(&w->drop_q);
}

long long spec_pal_window_present(long long handle, long long pixels_addr, long long width, long long height) {
    SpecMacWindow* w = (SpecMacWindow*)(intptr_t)handle;
    if (!w || !w->content_view || !pixels_addr || width <= 0 || height <= 0) return 0;
    if (!_spec_cg_cs_rgb || !_spec_cg_dp_create || !_spec_cg_img_create) return 0;
    id layer = _spec_m0(w->content_view, "layer");
    if (!layer) return 0;
    double sf = _spec_mac_scale(w);
    _spec_m1_void_dbl(layer, "setContentsScale:", sf);
    size_t byte_len = (size_t)width * (size_t)height * 4;
    void* copy = malloc(byte_len);
    if (!copy) return 0;
    memcpy(copy, (const void*)(intptr_t)pixels_addr, byte_len);
    CGColorSpaceRef cs = _spec_cg_cs_rgb();
    CGDataProviderRef dp = _spec_cg_dp_create(NULL, copy, byte_len, _spec_mac_free_pixels);
    if (!dp) {
        free(copy);
        if (cs) _spec_cg_cs_rel(cs);
        return 0;
    }
    CGBitmapInfo bmp_info = (CGBitmapInfo)(kCGBitmapByteOrder32Little | (w->decorated ? kCGImageAlphaNoneSkipFirst : kCGImageAlphaPremultipliedFirst));
    CGImageRef img = _spec_cg_img_create(
        (size_t)width, (size_t)height, 8, 32, (size_t)width * 4,
        cs, bmp_info,
        dp, NULL, false, kCGRenderingIntentDefault
    );
    if (img) {
        _spec_m1_ptr(layer, "setContents:", (const void*)img);
        _spec_cg_img_rel(img);
    }
    _spec_cg_dp_rel(dp);
    if (cs) _spec_cg_cs_rel(cs);
    return img ? 1 : 0;
}

long long spec_pal_window_set_intercept_close(long long handle, long long enabled) {
    (void)handle; (void)enabled;
    return 0;
}

long long spec_pal_window_consume_close_request(long long handle) {
    (void)handle;
    return 0;
}

static id _spec_mac_screen_for_window(SpecMacWindow* w) {
    id scr = (w && w->nswindow) ? _spec_m0(w->nswindow, "screen") : nil;
    if (!scr) {
        id cls_scr = (id)_spec_objc_getClass("NSScreen");
        if (cls_scr) scr = _spec_m0(cls_scr, "mainScreen");
    }
    return scr;
}

long long spec_pal_window_screen_width(long long handle) {
    SpecMacWindow* w = (SpecMacWindow*)(intptr_t)handle;
    id scr = _spec_mac_screen_for_window(w);
    if (!scr) return 1920;
    CGRect fr = _spec_m0_rect(scr, "frame");
    double sf = _spec_m0_dbl(scr, "backingScaleFactor");
    if (sf <= 0.0) sf = _spec_mac_scale(w);
    int pw = _spec_mac_round_px(fr.size.width * sf);
    return pw > 0 ? (long long)pw : 1920;
}

long long spec_pal_window_screen_height(long long handle) {
    SpecMacWindow* w = (SpecMacWindow*)(intptr_t)handle;
    id scr = _spec_mac_screen_for_window(w);
    if (!scr) return 1080;
    CGRect fr = _spec_m0_rect(scr, "frame");
    double sf = _spec_m0_dbl(scr, "backingScaleFactor");
    if (sf <= 0.0) sf = _spec_mac_scale(w);
    int ph = _spec_mac_round_px(fr.size.height * sf);
    return ph > 0 ? (long long)ph : 1080;
}

long long spec_pal_window_set_size(long long handle, long long width, long long height) {
    SpecMacWindow* w = (SpecMacWindow*)(intptr_t)handle;
    if (!w || !w->nswindow || width <= 0 || height <= 0) return 0;
    double sf = _spec_mac_scale(w);
    double pt_w = (double)width / sf;
    double pt_h = (double)height / sf;
    if (pt_w < 1.0) pt_w = 1.0;
    if (pt_h < 1.0) pt_h = 1.0;
    CGSize sz = CGSizeMake(pt_w, pt_h);
    ((void (*)(id, SEL, CGSize))_spec_objc_msgSend)(w->nswindow, _spec_sel_registerName("setContentSize:"), sz);
    _spec_mac_sync_metrics(w);
    return 1;
}

long long spec_pal_window_center(long long handle) {
    SpecMacWindow* w = (SpecMacWindow*)(intptr_t)handle;
    if (!w || !w->nswindow) return 0;
    _spec_m0(w->nswindow, "center");
    return 1;
}

long long spec_pal_window_maximize(long long handle) {
    SpecMacWindow* w = (SpecMacWindow*)(intptr_t)handle;
    if (!w || !w->nswindow) return 0;
    if (!_spec_m0_bool(w->nswindow, "isZoomed")) {
        _spec_m1_id(w->nswindow, "zoom:", nil);
    }
    _spec_mac_sync_metrics(w);
    return 1;
}

typedef struct {
    id win;
    id ev;
} SpecMacStartMoveCtx;

static void _spec_mac_start_move_main(void* arg) {
    SpecMacStartMoveCtx* c = (SpecMacStartMoveCtx*)arg;
    if (c) {
        if (c->win && c->ev) {
            _spec_m1_id(c->win, "performWindowDragWithEvent:", c->ev);
        }
        if (c->ev) _spec_m0(c->ev, "release");
        if (c->win) _spec_m0(c->win, "release");
        free(c);
    }
}

long long spec_pal_window_start_move(long long handle) {
    SpecMacWindow* w = (SpecMacWindow*)(intptr_t)handle;
    if (!w || !w->nswindow || !w->last_mouse_down_ev) return 0;
    if (pthread_main_np()) {
        _spec_m1_id(w->nswindow, "performWindowDragWithEvent:", w->last_mouse_down_ev);
        return 1;
    }
    SpecMacStartMoveCtx* ctx = (SpecMacStartMoveCtx*)malloc(sizeof(SpecMacStartMoveCtx));
    if (!ctx) return 0;
    ctx->win = _spec_m0(w->nswindow, "retain");
    ctx->ev = _spec_m0(w->last_mouse_down_ev, "retain");
    dispatch_async_f(dispatch_get_main_queue(), ctx, _spec_mac_start_move_main);
    return 1;
}

#define SPEC_MAC_MENU_QUEUE_CAP 64
#define SPEC_MAC_MAX_MENU_HANDLES 128
#define SPEC_MAC_MAX_MENU_ITEMS 512

typedef id (*PFN_spec_objc_allocateClassPair)(id, const char*, size_t);
typedef signed char (*PFN_spec_class_addMethod)(id, SEL, void*, const char*);
typedef void (*PFN_spec_objc_registerClassPair)(id);

static id _spec_mac_menu_target = nil;
static id _spec_mac_main_menu = nil;
static id _spec_mac_menu_handles[SPEC_MAC_MAX_MENU_HANDLES];
static int _spec_mac_menu_handle_count = 0;
static id _spec_mac_menu_items[SPEC_MAC_MAX_MENU_ITEMS];
static long long _spec_mac_menu_queue[SPEC_MAC_MENU_QUEUE_CAP];
static int _spec_mac_menu_q_head = 0;
static int _spec_mac_menu_q_tail = 0;

static void _spec_mac_menu_action_imp(id self, SEL _cmd, id sender) {
    (void)self; (void)_cmd;
    if (!sender) return;
    long long tag = _spec_m0_ll(sender, "tag");
    if (tag == 0) return;
    if (tag == -1) {
        int closed_any = 0;
        for (int i = 0; i < SPEC_MAC_MAX_WINDOWS; i++) {
            SpecMacWindow* mw = _spec_mac_windows[i];
            if (mw && !mw->closed && mw->nswindow) {
                _spec_m1_id(mw->nswindow, "performClose:", nil);
                closed_any = 1;
            }
        }
        if (!closed_any && _spec_mac_nsapp) {
            _spec_m1_id(_spec_mac_nsapp, "terminate:", nil);
        }
        return;
    }
    int next = (_spec_mac_menu_q_tail + 1) % SPEC_MAC_MENU_QUEUE_CAP;
    if (next != _spec_mac_menu_q_head) {
        _spec_mac_menu_queue[_spec_mac_menu_q_tail] = tag;
        _spec_mac_menu_q_tail = next;
    }
}

static void _spec_mac_ensure_menu_target(void) {
    if (_spec_mac_menu_target) return;
    if (!_spec_mac_ensure_init()) return;
    id cls_obj = (id)_spec_objc_getClass("NSObject");
    id existing = (id)_spec_objc_getClass("SpecMacMenuTarget");
    if (!existing && cls_obj) {
        PFN_spec_objc_allocateClassPair pAlloc = (PFN_spec_objc_allocateClassPair)dlsym(_spec_mac_objc, "objc_allocateClassPair");
        PFN_spec_class_addMethod pAdd = (PFN_spec_class_addMethod)dlsym(_spec_mac_objc, "class_addMethod");
        PFN_spec_objc_registerClassPair pReg = (PFN_spec_objc_registerClassPair)dlsym(_spec_mac_objc, "objc_registerClassPair");
        if (pAlloc && pAdd && pReg) {
            id cls = pAlloc(cls_obj, "SpecMacMenuTarget", 0);
            if (cls) {
                pAdd(cls, _spec_sel_registerName("onMenuItem:"), (void*)_spec_mac_menu_action_imp, "v@:@");
                pReg(cls);
                existing = cls;
            }
        }
    }
    if (existing) {
        _spec_mac_menu_target = _spec_m0(_spec_m0(existing, "alloc"), "init");
    }
}

static id _spec_mac_nsimage_from_argb(long long pixels_addr, long long width, long long height, double pt_w, double pt_h) {
    if (!pixels_addr || width <= 0 || height <= 0) return nil;
    if (!_spec_cg_cs_rgb || !_spec_cg_dp_create || !_spec_cg_img_create) return nil;
    size_t byte_len = (size_t)width * (size_t)height * 4;
    void* copy = malloc(byte_len);
    if (!copy) return nil;
    memcpy(copy, (const void*)(intptr_t)pixels_addr, byte_len);
    CGColorSpaceRef cs = _spec_cg_cs_rgb();
    CGDataProviderRef dp = _spec_cg_dp_create(NULL, copy, byte_len, _spec_mac_free_pixels);
    if (!dp) {
        free(copy);
        if (cs) _spec_cg_cs_rel(cs);
        return nil;
    }
    CGImageRef img = _spec_cg_img_create(
        (size_t)width, (size_t)height, 8, 32, (size_t)width * 4,
        cs, (CGBitmapInfo)(kCGBitmapByteOrder32Little | kCGImageAlphaFirst),
        dp, NULL, true, kCGRenderingIntentDefault
    );
    id nsimg = nil;
    if (img) {
        id cls_img = (id)_spec_objc_getClass("NSImage");
        if (cls_img) {
            nsimg = _spec_m0(cls_img, "alloc");
            CGSize sz = CGSizeMake(pt_w, pt_h);
            nsimg = ((id (*)(id, SEL, CGImageRef, CGSize))_spec_objc_msgSend)(
                nsimg, _spec_sel_registerName("initWithCGImage:size:"), img, sz
            );
        }
        _spec_cg_img_rel(img);
    }
    _spec_cg_dp_rel(dp);
    if (cs) _spec_cg_cs_rel(cs);
    return nsimg;
}

long long spec_pal_window_supports_os_menu_bar(void) {
    return 1;
}

long long spec_pal_window_menu_begin(long long app_title_cstr) {
    _spec_mac_ensure_menu_target();
    if (!_spec_mac_nsapp) return 0;
    if (_spec_mac_main_menu) {
        _spec_m0(_spec_mac_main_menu, "release");
        _spec_mac_main_menu = nil;
    }
    memset(_spec_mac_menu_handles, 0, sizeof(_spec_mac_menu_handles));
    memset(_spec_mac_menu_items, 0, sizeof(_spec_mac_menu_items));
    _spec_mac_menu_handle_count = 0;

    id cls_str = (id)_spec_objc_getClass("NSString");
    id cls_menu = (id)_spec_objc_getClass("NSMenu");
    id cls_mi = (id)_spec_objc_getClass("NSMenuItem");
    if (!cls_str || !cls_menu || !cls_mi) return 0;

    id empty = _spec_m1_ptr(cls_str, "stringWithUTF8String:", "");
    _spec_mac_main_menu = _spec_m1_id(_spec_m0(cls_menu, "alloc"), "initWithTitle:", empty);
    _spec_m1_bool(_spec_mac_main_menu, "setAutoenablesItems:", 0);

    const char* app_t = app_title_cstr ? (const char*)(intptr_t)app_title_cstr : "App";
    if (!*app_t) app_t = "App";
    id ns_app_t = _spec_m1_ptr(cls_str, "stringWithUTF8String:", app_t);
    id app_mi = _spec_m0(cls_mi, "alloc");
    app_mi = ((id (*)(id, SEL, id, SEL, id))_spec_objc_msgSend)(
        app_mi, _spec_sel_registerName("initWithTitle:action:keyEquivalent:"), empty, (SEL)0, empty
    );
    id app_sub = _spec_m1_id(_spec_m0(cls_menu, "alloc"), "initWithTitle:", ns_app_t);
    _spec_m1_bool(app_sub, "setAutoenablesItems:", 0);

    char quit_buf[256];
    snprintf(quit_buf, sizeof(quit_buf), "Quit %s", app_t);
    id ns_quit = _spec_m1_ptr(cls_str, "stringWithUTF8String:", quit_buf);
    id ns_q = _spec_m1_ptr(cls_str, "stringWithUTF8String:", "q");
    id quit_mi = _spec_m0(cls_mi, "alloc");
    quit_mi = ((id (*)(id, SEL, id, SEL, id))_spec_objc_msgSend)(
        quit_mi, _spec_sel_registerName("initWithTitle:action:keyEquivalent:"),
        ns_quit, _spec_sel_registerName("onMenuItem:"), ns_q
    );
    if (_spec_mac_menu_target) _spec_m1_id(quit_mi, "setTarget:", _spec_mac_menu_target);
    _spec_m1_ll(quit_mi, "setTag:", -1);
    _spec_m1_id(app_sub, "addItem:", quit_mi);
    _spec_m0(quit_mi, "release");

    _spec_m1_id(app_mi, "setSubmenu:", app_sub);
    _spec_m0(app_sub, "release");
    _spec_m1_id(_spec_mac_main_menu, "addItem:", app_mi);
    _spec_m0(app_mi, "release");
    return 1;
}

long long spec_pal_window_menu_add_menu(long long title_cstr) {
    if (!_spec_mac_main_menu || _spec_mac_menu_handle_count >= SPEC_MAC_MAX_MENU_HANDLES) return 0;
    id cls_str = (id)_spec_objc_getClass("NSString");
    id cls_menu = (id)_spec_objc_getClass("NSMenu");
    id cls_mi = (id)_spec_objc_getClass("NSMenuItem");
    const char* t = title_cstr ? (const char*)(intptr_t)title_cstr : "";
    id ns_t = _spec_m1_ptr(cls_str, "stringWithUTF8String:", t);
    id empty = _spec_m1_ptr(cls_str, "stringWithUTF8String:", "");

    id top_mi = _spec_m0(cls_mi, "alloc");
    top_mi = ((id (*)(id, SEL, id, SEL, id))_spec_objc_msgSend)(
        top_mi, _spec_sel_registerName("initWithTitle:action:keyEquivalent:"), ns_t, (SEL)0, empty
    );
    id sub = _spec_m1_id(_spec_m0(cls_menu, "alloc"), "initWithTitle:", ns_t);
    _spec_m1_bool(sub, "setAutoenablesItems:", 0);
    _spec_m1_id(top_mi, "setSubmenu:", sub);
    _spec_m1_id(_spec_mac_main_menu, "addItem:", top_mi);
    _spec_m0(top_mi, "release");

    int idx = _spec_mac_menu_handle_count++;
    _spec_mac_menu_handles[idx] = sub;
    _spec_m0(sub, "release");
    return (long long)(idx + 1);
}

long long spec_pal_window_menu_add_item(
    long long parent_menu_handle,
    long long item_uid,
    long long label_cstr,
    long long kind,
    long long checked,
    long long enabled,
    long long icon_pixels_addr,
    long long icon_w,
    long long icon_h,
    long long has_submenu
) {
    if (!_spec_mac_main_menu || parent_menu_handle <= 0 || parent_menu_handle > _spec_mac_menu_handle_count) return 0;
    id parent = _spec_mac_menu_handles[parent_menu_handle - 1];
    if (!parent) return 0;

    id cls_mi = (id)_spec_objc_getClass("NSMenuItem");
    if (kind == 3) {
        id sep = _spec_m0(cls_mi, "separatorItem");
        if (sep) _spec_m1_id(parent, "addItem:", sep);
        return 0;
    }

    id cls_str = (id)_spec_objc_getClass("NSString");
    id cls_menu = (id)_spec_objc_getClass("NSMenu");
    const char* lbl = label_cstr ? (const char*)(intptr_t)label_cstr : "";
    id ns_lbl = _spec_m1_ptr(cls_str, "stringWithUTF8String:", lbl);
    id empty = _spec_m1_ptr(cls_str, "stringWithUTF8String:", "");

    SEL act = has_submenu ? (SEL)0 : _spec_sel_registerName("onMenuItem:");
    id mi = _spec_m0(cls_mi, "alloc");
    mi = ((id (*)(id, SEL, id, SEL, id))_spec_objc_msgSend)(
        mi, _spec_sel_registerName("initWithTitle:action:keyEquivalent:"), ns_lbl, act, empty
    );
    if (!has_submenu && _spec_mac_menu_target) {
        _spec_m1_id(mi, "setTarget:", _spec_mac_menu_target);
    }
    _spec_m1_ll(mi, "setTag:", item_uid);
    _spec_m1_bool(mi, "setEnabled:", enabled ? 1 : 0);
    _spec_m1_ll(mi, "setState:", checked ? 1 : 0);

    if (icon_pixels_addr != 0 && icon_w > 0 && icon_h > 0) {
        id nsimg = _spec_mac_nsimage_from_argb(icon_pixels_addr, icon_w, icon_h, 16.0, 16.0);
        if (nsimg) {
            _spec_m1_id(mi, "setImage:", nsimg);
            _spec_m0(nsimg, "release");
        }
    }

    long long sub_handle = 0;
    if (has_submenu && _spec_mac_menu_handle_count < SPEC_MAC_MAX_MENU_HANDLES) {
        id sub = _spec_m1_id(_spec_m0(cls_menu, "alloc"), "initWithTitle:", ns_lbl);
        _spec_m1_bool(sub, "setAutoenablesItems:", 0);
        _spec_m1_id(mi, "setSubmenu:", sub);
        int idx = _spec_mac_menu_handle_count++;
        _spec_mac_menu_handles[idx] = sub;
        _spec_m0(sub, "release");
        sub_handle = (long long)(idx + 1);
    }

    _spec_m1_id(parent, "addItem:", mi);
    if (item_uid > 0 && item_uid < SPEC_MAC_MAX_MENU_ITEMS) {
        _spec_mac_menu_items[item_uid] = mi;
    }
    _spec_m0(mi, "release");
    return sub_handle;
}

long long spec_pal_window_menu_update_item(long long item_uid, long long label_cstr, long long checked, long long enabled) {
    if (item_uid <= 0 || item_uid >= SPEC_MAC_MAX_MENU_ITEMS) return 0;
    id mi = _spec_mac_menu_items[item_uid];
    if (!mi) return 0;
    if (label_cstr) {
        const char* lbl = (const char*)(intptr_t)label_cstr;
        id ns_lbl = _spec_m1_ptr((id)_spec_objc_getClass("NSString"), "stringWithUTF8String:", lbl);
        _spec_m1_id(mi, "setTitle:", ns_lbl);
    }
    _spec_m1_bool(mi, "setEnabled:", enabled ? 1 : 0);
    _spec_m1_ll(mi, "setState:", checked ? 1 : 0);
    return 1;
}

long long spec_pal_window_menu_commit(void) {
    if (!_spec_mac_nsapp || !_spec_mac_main_menu) return 0;
    _spec_m1_id(_spec_mac_nsapp, "setMainMenu:", _spec_mac_main_menu);
    _spec_m0(_spec_mac_main_menu, "update");
    return 1;
}

long long spec_pal_window_poll_menu_action(void) {
    if (_spec_mac_menu_q_head == _spec_mac_menu_q_tail) return 0;
    long long uid = _spec_mac_menu_queue[_spec_mac_menu_q_head];
    _spec_mac_menu_q_head = (_spec_mac_menu_q_head + 1) % SPEC_MAC_MENU_QUEUE_CAP;
    return uid;
}

#else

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

long long spec_pal_window_scale_milli(long long handle) {
    (void)handle;
    return 1000;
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
