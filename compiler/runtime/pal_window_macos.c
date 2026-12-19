#if defined(__APPLE__) && defined(__MACH__)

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


#endif
