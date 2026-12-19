#if defined(_WIN32)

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


#endif
