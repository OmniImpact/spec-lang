/* Font PAL floor: Linux and Windows use pure-Spec `base:sys:font:FontEngine` (`TtfFont` + `GlyphRasterizer` + `FreeTypeEmoji`).
 * Only macOS CoreText and Windows system font-path discovery remain in C. */
static inline void _spec_set_font_error(const char* msg) {
    spec_os_set_error(-1, msg ? msg : "Font error");
}

#if defined(__APPLE__)
#include <math.h>

typedef double SpecCGFloat;
typedef struct { SpecCGFloat x; SpecCGFloat y; } SpecCGPoint;
typedef struct { SpecCGFloat width; SpecCGFloat height; } SpecCGSize;
typedef struct { SpecCGPoint origin; SpecCGSize size; } SpecCGRect;
typedef struct { long location; long length; } SpecCFRange;
typedef uint16_t SpecUniChar;
typedef uint16_t SpecCGGlyph;

typedef void* (*PFN_SpecMac_CGDataProviderCreateWithData)(void*, const void*, size_t, void (*)(void*, const void*, size_t));
typedef void (*PFN_SpecMac_CGDataProviderRelease)(void*);
typedef void* (*PFN_SpecMac_CGFontCreateWithDataProvider)(void*);
typedef void (*PFN_SpecMac_CGFontRelease)(void*);
typedef int (*PFN_SpecMac_CGFontGetUnitsPerEm)(void*);
typedef int (*PFN_SpecMac_CGFontGetAscent)(void*);
typedef int (*PFN_SpecMac_CGFontGetDescent)(void*);
typedef int (*PFN_SpecMac_CGFontGetLeading)(void*);
typedef bool (*PFN_SpecMac_CGFontGetGlyphAdvances)(void*, const SpecCGGlyph*, size_t, int*);
typedef bool (*PFN_SpecMac_CGFontGetGlyphBBoxes)(void*, const SpecCGGlyph*, size_t, SpecCGRect*);
typedef void* (*PFN_SpecMac_CGColorSpaceCreateDeviceRGB)(void);
typedef void (*PFN_SpecMac_CGColorSpaceRelease)(void*);
typedef void* (*PFN_SpecMac_CGBitmapContextCreate)(void*, size_t, size_t, size_t, size_t, void*, uint32_t);
typedef void (*PFN_SpecMac_CGContextRelease)(void*);
typedef void (*PFN_SpecMac_CGContextSetGrayFillColor)(void*, SpecCGFloat, SpecCGFloat);
typedef void (*PFN_SpecMac_CGContextSetShouldAntialias)(void*, bool);
typedef void (*PFN_SpecMac_CGContextSetAllowsAntialiasing)(void*, bool);

typedef void* (*PFN_SpecMac_CTFontCreateWithGraphicsFont)(void*, SpecCGFloat, const void*, void*);
typedef bool (*PFN_SpecMac_CTFontGetGlyphsForCharacters)(void*, const SpecUniChar*, SpecCGGlyph*, long);
typedef void (*PFN_SpecMac_CTFontDrawGlyphs)(void*, const SpecCGGlyph*, const SpecCGPoint*, size_t, void*);
typedef void* (*PFN_SpecMac_CTFontCreateForString)(void*, void*, SpecCFRange);
typedef void* (*PFN_SpecMac_CTFontCopyGraphicsFont)(void*, void*);
typedef uint32_t (*PFN_SpecMac_CTFontGetSymbolicTraits)(void*);
typedef SpecCGRect (*PFN_SpecMac_CTFontGetBoundingRectsForGlyphs)(void*, uint32_t, const SpecCGGlyph*, SpecCGRect*, long);
typedef void* (*PFN_SpecMac_CFStringCreateWithCharacters)(void*, const SpecUniChar*, long);
typedef void (*PFN_SpecMac_CFRelease)(void*);

static void* _spec_mac_cg_lib = NULL;
static void* _spec_mac_ct_lib = NULL;
static void* _spec_mac_cf_lib = NULL;
static bool _spec_mac_font_init_done = false;
static bool _spec_mac_font_init_ok = false;

static PFN_SpecMac_CGDataProviderCreateWithData pCGDataProviderCreateWithData = NULL;
static PFN_SpecMac_CGDataProviderRelease pCGDataProviderRelease = NULL;
static PFN_SpecMac_CGFontCreateWithDataProvider pCGFontCreateWithDataProvider = NULL;
static PFN_SpecMac_CGFontRelease pCGFontRelease = NULL;
static PFN_SpecMac_CGFontGetUnitsPerEm pCGFontGetUnitsPerEm = NULL;
static PFN_SpecMac_CGFontGetAscent pCGFontGetAscent = NULL;
static PFN_SpecMac_CGFontGetDescent pCGFontGetDescent = NULL;
static PFN_SpecMac_CGFontGetLeading pCGFontGetLeading = NULL;
static PFN_SpecMac_CGFontGetGlyphAdvances pCGFontGetGlyphAdvances = NULL;
static PFN_SpecMac_CGFontGetGlyphBBoxes pCGFontGetGlyphBBoxes = NULL;
static PFN_SpecMac_CGColorSpaceCreateDeviceRGB pCGColorSpaceCreateDeviceRGB = NULL;
static PFN_SpecMac_CGColorSpaceRelease pCGColorSpaceRelease = NULL;
static PFN_SpecMac_CGBitmapContextCreate pCGBitmapContextCreate = NULL;
static PFN_SpecMac_CGContextRelease pCGContextRelease = NULL;
static PFN_SpecMac_CGContextSetGrayFillColor pCGContextSetGrayFillColor = NULL;
static PFN_SpecMac_CGContextSetShouldAntialias pCGContextSetShouldAntialias = NULL;
static PFN_SpecMac_CGContextSetAllowsAntialiasing pCGContextSetAllowsAntialiasing = NULL;
static PFN_SpecMac_CTFontCreateWithGraphicsFont pCTFontCreateWithGraphicsFont = NULL;
static PFN_SpecMac_CTFontGetGlyphsForCharacters pCTFontGetGlyphsForCharacters = NULL;
static PFN_SpecMac_CTFontDrawGlyphs pCTFontDrawGlyphs = NULL;
static PFN_SpecMac_CTFontCreateForString pCTFontCreateForString = NULL;
static PFN_SpecMac_CTFontCopyGraphicsFont pCTFontCopyGraphicsFont = NULL;
static PFN_SpecMac_CTFontGetSymbolicTraits pCTFontGetSymbolicTraits = NULL;
static PFN_SpecMac_CTFontGetBoundingRectsForGlyphs pCTFontGetBoundingRectsForGlyphs = NULL;
static PFN_SpecMac_CFStringCreateWithCharacters pCFStringCreateWithCharacters = NULL;
static PFN_SpecMac_CFRelease pCFRelease = NULL;

static bool _spec_mac_font_ensure_init(void) {
    if (_spec_mac_font_init_done) return _spec_mac_font_init_ok;
    _spec_mac_font_init_done = true;
    /* Load AppKit globally first so UIFoundation registers NSFont/CTFont bridging before CoreText initializes. */
    dlopen("/System/Library/Frameworks/AppKit.framework/AppKit", RTLD_LAZY | RTLD_GLOBAL);
    _spec_mac_cg_lib = dlopen("/System/Library/Frameworks/CoreGraphics.framework/CoreGraphics", RTLD_LAZY | RTLD_GLOBAL);
    _spec_mac_ct_lib = dlopen("/System/Library/Frameworks/CoreText.framework/CoreText", RTLD_LAZY | RTLD_GLOBAL);
    _spec_mac_cf_lib = dlopen("/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation", RTLD_LAZY | RTLD_GLOBAL);
    if (!_spec_mac_cg_lib || !_spec_mac_ct_lib || !_spec_mac_cf_lib) {
        _spec_set_font_error("Failed to load macOS CoreGraphics/CoreText/CoreFoundation");
        return false;
    }
    pCGDataProviderCreateWithData = (PFN_SpecMac_CGDataProviderCreateWithData)dlsym(_spec_mac_cg_lib, "CGDataProviderCreateWithData");
    pCGDataProviderRelease = (PFN_SpecMac_CGDataProviderRelease)dlsym(_spec_mac_cg_lib, "CGDataProviderRelease");
    pCGFontCreateWithDataProvider = (PFN_SpecMac_CGFontCreateWithDataProvider)dlsym(_spec_mac_cg_lib, "CGFontCreateWithDataProvider");
    pCGFontRelease = (PFN_SpecMac_CGFontRelease)dlsym(_spec_mac_cg_lib, "CGFontRelease");
    pCGFontGetUnitsPerEm = (PFN_SpecMac_CGFontGetUnitsPerEm)dlsym(_spec_mac_cg_lib, "CGFontGetUnitsPerEm");
    pCGFontGetAscent = (PFN_SpecMac_CGFontGetAscent)dlsym(_spec_mac_cg_lib, "CGFontGetAscent");
    pCGFontGetDescent = (PFN_SpecMac_CGFontGetDescent)dlsym(_spec_mac_cg_lib, "CGFontGetDescent");
    pCGFontGetLeading = (PFN_SpecMac_CGFontGetLeading)dlsym(_spec_mac_cg_lib, "CGFontGetLeading");
    pCGFontGetGlyphAdvances = (PFN_SpecMac_CGFontGetGlyphAdvances)dlsym(_spec_mac_cg_lib, "CGFontGetGlyphAdvances");
    pCGFontGetGlyphBBoxes = (PFN_SpecMac_CGFontGetGlyphBBoxes)dlsym(_spec_mac_cg_lib, "CGFontGetGlyphBBoxes");
    pCGColorSpaceCreateDeviceRGB = (PFN_SpecMac_CGColorSpaceCreateDeviceRGB)dlsym(_spec_mac_cg_lib, "CGColorSpaceCreateDeviceRGB");
    pCGColorSpaceRelease = (PFN_SpecMac_CGColorSpaceRelease)dlsym(_spec_mac_cg_lib, "CGColorSpaceRelease");
    pCGBitmapContextCreate = (PFN_SpecMac_CGBitmapContextCreate)dlsym(_spec_mac_cg_lib, "CGBitmapContextCreate");
    pCGContextRelease = (PFN_SpecMac_CGContextRelease)dlsym(_spec_mac_cg_lib, "CGContextRelease");
    pCGContextSetGrayFillColor = (PFN_SpecMac_CGContextSetGrayFillColor)dlsym(_spec_mac_cg_lib, "CGContextSetGrayFillColor");
    pCGContextSetShouldAntialias = (PFN_SpecMac_CGContextSetShouldAntialias)dlsym(_spec_mac_cg_lib, "CGContextSetShouldAntialias");
    pCGContextSetAllowsAntialiasing = (PFN_SpecMac_CGContextSetAllowsAntialiasing)dlsym(_spec_mac_cg_lib, "CGContextSetAllowsAntialiasing");
    pCTFontCreateWithGraphicsFont = (PFN_SpecMac_CTFontCreateWithGraphicsFont)dlsym(_spec_mac_ct_lib, "CTFontCreateWithGraphicsFont");
    pCTFontGetGlyphsForCharacters = (PFN_SpecMac_CTFontGetGlyphsForCharacters)dlsym(_spec_mac_ct_lib, "CTFontGetGlyphsForCharacters");
    pCTFontDrawGlyphs = (PFN_SpecMac_CTFontDrawGlyphs)dlsym(_spec_mac_ct_lib, "CTFontDrawGlyphs");
    pCTFontCreateForString = (PFN_SpecMac_CTFontCreateForString)dlsym(_spec_mac_ct_lib, "CTFontCreateForString");
    pCTFontCopyGraphicsFont = (PFN_SpecMac_CTFontCopyGraphicsFont)dlsym(_spec_mac_ct_lib, "CTFontCopyGraphicsFont");
    pCTFontGetSymbolicTraits = (PFN_SpecMac_CTFontGetSymbolicTraits)dlsym(_spec_mac_ct_lib, "CTFontGetSymbolicTraits");
    pCTFontGetBoundingRectsForGlyphs = (PFN_SpecMac_CTFontGetBoundingRectsForGlyphs)dlsym(_spec_mac_ct_lib, "CTFontGetBoundingRectsForGlyphs");
    pCFStringCreateWithCharacters = (PFN_SpecMac_CFStringCreateWithCharacters)dlsym(_spec_mac_cf_lib, "CFStringCreateWithCharacters");
    pCFRelease = (PFN_SpecMac_CFRelease)dlsym(_spec_mac_cf_lib, "CFRelease");
    if (!pCGDataProviderCreateWithData || !pCGDataProviderRelease || !pCGFontCreateWithDataProvider ||
        !pCGFontRelease || !pCGFontGetUnitsPerEm || !pCGFontGetAscent || !pCGFontGetDescent ||
        !pCGFontGetLeading || !pCGFontGetGlyphAdvances || !pCGFontGetGlyphBBoxes ||
        !pCGBitmapContextCreate || !pCGContextRelease || !pCGContextSetGrayFillColor ||
        !pCTFontCreateWithGraphicsFont || !pCTFontGetGlyphsForCharacters || !pCTFontDrawGlyphs || !pCFRelease) {
        _spec_set_font_error("Missing CoreGraphics/CoreText symbol");
        return false;
    }
    _spec_mac_font_init_ok = true;
    return true;
}

#define SPEC_MAC_MAX_FALLBACKS 16

typedef struct SpecMacFallbackFace {
    void* cg_font;
    void* ct_font_ref;
    int units_per_em;
    int ascent;
    int descent;
    bool is_color;
} SpecMacFallbackFace;

typedef struct SpecMacFont {
    unsigned char* ttf_data;
    void* cg_font;
    void* ct_font_ref;
    int units_per_em;
    int ascent;
    int descent;
    int leading;
    bool is_color;
    SpecMacFallbackFace fallbacks[SPEC_MAC_MAX_FALLBACKS];
    int fallback_count;
} SpecMacFont;

static SpecMacFont** _spec_mac_fonts = NULL;
static size_t _spec_mac_fonts_cap = 0;

static SpecMacFont* _spec_mac_get_font(long long handle) {
    if (handle <= 0) return NULL;
    size_t idx = (size_t)(handle - 1);
    if (idx >= _spec_mac_fonts_cap) return NULL;
    return _spec_mac_fonts[idx];
}

static long long _spec_mac_alloc_font_slot(SpecMacFont* f) {
    for (size_t i = 0; i < _spec_mac_fonts_cap; i++) {
        if (_spec_mac_fonts[i] == NULL) {
            _spec_mac_fonts[i] = f;
            return (long long)(i + 1);
        }
    }
    size_t new_cap = _spec_mac_fonts_cap == 0 ? 16 : _spec_mac_fonts_cap * 2;
    SpecMacFont** next = (SpecMacFont**)realloc(_spec_mac_fonts, new_cap * sizeof(SpecMacFont*));
    if (!next) return -1;
    for (size_t i = _spec_mac_fonts_cap; i < new_cap; i++) next[i] = NULL;
    size_t idx = _spec_mac_fonts_cap;
    _spec_mac_fonts = next;
    _spec_mac_fonts_cap = new_cap;
    _spec_mac_fonts[idx] = f;
    return (long long)(idx + 1);
}

static long long _spec_mac_cp_to_utf16(long long cp, SpecUniChar out_u[2]) {
    if (cp <= 0xFFFF) {
        out_u[0] = (SpecUniChar)cp;
        return 1;
    }
    uint32_t v = (uint32_t)(cp - 0x10000);
    out_u[0] = (SpecUniChar)(0xD800 + (v >> 10));
    out_u[1] = (SpecUniChar)(0xDC00 + (v & 0x3FF));
    return 2;
}

static bool _spec_mac_ct_is_color(void* ct_ref) {
    if (!ct_ref || !pCTFontGetSymbolicTraits) return false;
    return (pCTFontGetSymbolicTraits(ct_ref) & (1U << 13)) != 0;
}

static bool _spec_mac_resolve_glyph(
    SpecMacFont* f,
    long long cp,
    void** out_cg_font,
    int* out_upem,
    int* out_ascent,
    int* out_descent,
    bool* out_is_color,
    SpecCGGlyph* out_glyph
) {
    if (!f || !f->ct_font_ref || cp < 0 || cp > 0x10FFFF) return false;
    SpecUniChar u[2];
    SpecCGGlyph g[2] = {0, 0};
    long count = _spec_mac_cp_to_utf16(cp, u);
    if (pCTFontGetGlyphsForCharacters(f->ct_font_ref, u, g, count) && g[0] != 0) {
        *out_cg_font = f->cg_font;
        *out_upem = f->units_per_em;
        *out_ascent = f->ascent;
        *out_descent = f->descent;
        if (out_is_color) *out_is_color = f->is_color;
        *out_glyph = g[0];
        return true;
    }
    for (int i = 0; i < f->fallback_count; i++) {
        SpecMacFallbackFace* fb = &f->fallbacks[i];
        g[0] = g[1] = 0;
        if (fb->ct_font_ref && pCTFontGetGlyphsForCharacters(fb->ct_font_ref, u, g, count) && g[0] != 0) {
            *out_cg_font = fb->cg_font;
            *out_upem = fb->units_per_em;
            *out_ascent = fb->ascent;
            *out_descent = fb->descent;
            if (out_is_color) *out_is_color = fb->is_color;
            *out_glyph = g[0];
            return true;
        }
    }
    if (pCTFontCreateForString && pCTFontCopyGraphicsFont && pCFStringCreateWithCharacters) {
        void* cf_str = pCFStringCreateWithCharacters(NULL, u, count);
        if (cf_str) {
            SpecCFRange rng = { 0, count };
            void* fb_ct_raw = pCTFontCreateForString(f->ct_font_ref, cf_str, rng);
            pCFRelease(cf_str);
            if (fb_ct_raw) {
                g[0] = g[1] = 0;
                bool ok = pCTFontGetGlyphsForCharacters(fb_ct_raw, u, g, count) && g[0] != 0;
                bool fb_color = _spec_mac_ct_is_color(fb_ct_raw);
                void* fb_cg = ok ? pCTFontCopyGraphicsFont(fb_ct_raw, NULL) : NULL;
                if (ok && fb_cg) {
                    int fb_upem = pCGFontGetUnitsPerEm(fb_cg);
                    if (fb_upem <= 0) fb_upem = 1000;
                    int fb_asc = pCGFontGetAscent(fb_cg);
                    int fb_desc = pCGFontGetDescent(fb_cg);
                    void* fb_ct = pCTFontCreateWithGraphicsFont(fb_cg, (SpecCGFloat)fb_upem, NULL, NULL);
                    if (fb_ct && !fb_color) fb_color = _spec_mac_ct_is_color(fb_ct);
                    if (fb_ct && f->fallback_count < SPEC_MAC_MAX_FALLBACKS) {
                        SpecMacFallbackFace* slot = &f->fallbacks[f->fallback_count++];
                        slot->cg_font = fb_cg;
                        slot->ct_font_ref = fb_ct;
                        slot->units_per_em = fb_upem;
                        slot->ascent = fb_asc;
                        slot->descent = fb_desc;
                        slot->is_color = fb_color;
                    } else {
                        if (fb_ct) pCFRelease(fb_ct);
                        pCGFontRelease(fb_cg);
                        fb_cg = NULL;
                    }
                    if (fb_cg) {
                        *out_cg_font = fb_cg;
                        *out_upem = fb_upem;
                        *out_ascent = fb_asc;
                        *out_descent = fb_desc;
                        if (out_is_color) *out_is_color = fb_color;
                        *out_glyph = g[0];
                        pCFRelease(fb_ct_raw);
                        return true;
                    }
                }
                pCFRelease(fb_ct_raw);
            }
        }
    }
    return false;
}

static double _spec_mac_face_scale(int ascent, int descent, int upem, long long pixel_height) {
    if (pixel_height <= 0) return 0.0;
    if (upem > 0) return (double)pixel_height / (double)upem;
    int span = ascent - descent;
    return span > 0 ? ((double)pixel_height / (double)span) : 0.0;
}

static double _spec_mac_font_scale_val(SpecMacFont* f, long long pixel_height) {
    if (!f) return 0.0;
    return _spec_mac_face_scale(f->ascent, f->descent, f->units_per_em, pixel_height);
}

long long spec_pal_font_init_memory(long long data_ptr, long long data_len) {
    if (!_spec_mac_font_ensure_init()) return -1;
    if (!data_ptr || data_len <= 0) {
        _spec_set_font_error("Invalid font buffer");
        return -1;
    }
    unsigned char* copy = (unsigned char*)malloc((size_t)data_len);
    if (!copy) {
        _spec_set_font_error("Out of memory");
        return -1;
    }
    memcpy(copy, (const void*)(intptr_t)data_ptr, (size_t)data_len);
    void* provider = pCGDataProviderCreateWithData(NULL, copy, (size_t)data_len, NULL);
    if (!provider) {
        free(copy);
        _spec_set_font_error("CGDataProviderCreateWithData failed");
        return -1;
    }
    void* cg_font = pCGFontCreateWithDataProvider(provider);
    pCGDataProviderRelease(provider);
    if (!cg_font) {
        free(copy);
        _spec_set_font_error("CGFontCreateWithDataProvider failed");
        return -1;
    }
    int upem = pCGFontGetUnitsPerEm(cg_font);
    if (upem <= 0) upem = 1000;
    void* ct_ref = pCTFontCreateWithGraphicsFont(cg_font, (SpecCGFloat)upem, NULL, NULL);
    if (!ct_ref) {
        pCGFontRelease(cg_font);
        free(copy);
        _spec_set_font_error("CTFontCreateWithGraphicsFont failed");
        return -1;
    }
    SpecMacFont* f = (SpecMacFont*)calloc(1, sizeof(SpecMacFont));
    if (!f) {
        pCFRelease(ct_ref);
        pCGFontRelease(cg_font);
        free(copy);
        _spec_set_font_error("Out of memory");
        return -1;
    }
    f->ttf_data = copy;
    f->cg_font = cg_font;
    f->ct_font_ref = ct_ref;
    f->units_per_em = upem;
    f->ascent = pCGFontGetAscent(cg_font);
    f->descent = pCGFontGetDescent(cg_font);
    f->leading = pCGFontGetLeading(cg_font);
    f->is_color = _spec_mac_ct_is_color(ct_ref);
    long long h = _spec_mac_alloc_font_slot(f);
    if (h <= 0) {
        pCFRelease(ct_ref);
        pCGFontRelease(cg_font);
        free(copy);
        free(f);
        _spec_set_font_error("Out of font slots");
        return -1;
    }
    return h;
}

long long spec_pal_font_close(long long handle) {
    if (handle <= 0) return 0;
    size_t idx = (size_t)(handle - 1);
    if (idx >= _spec_mac_fonts_cap || !_spec_mac_fonts[idx]) return 0;
    SpecMacFont* f = _spec_mac_fonts[idx];
    _spec_mac_fonts[idx] = NULL;
    for (int i = 0; i < f->fallback_count; i++) {
        if (f->fallbacks[i].ct_font_ref && pCFRelease) pCFRelease(f->fallbacks[i].ct_font_ref);
        if (f->fallbacks[i].cg_font && pCGFontRelease) pCGFontRelease(f->fallbacks[i].cg_font);
    }
    if (f->ct_font_ref && pCFRelease) pCFRelease(f->ct_font_ref);
    if (f->cg_font && pCGFontRelease) pCGFontRelease(f->cg_font);
    if (f->ttf_data) free(f->ttf_data);
    free(f);
    return 0;
}

double spec_pal_font_scale(long long handle, long long pixel_height) {
    SpecMacFont* f = _spec_mac_get_font(handle);
    return _spec_mac_font_scale_val(f, pixel_height);
}

long long spec_pal_font_vmetrics(long long handle, long long out_3_i32_ptr) {
    SpecMacFont* f = _spec_mac_get_font(handle);
    if (!f || !out_3_i32_ptr) return 0;
    int32_t* out = (int32_t*)(intptr_t)out_3_i32_ptr;
    out[0] = (int32_t)f->ascent;
    out[1] = (int32_t)f->descent;
    out[2] = (int32_t)f->leading;
    return 1;
}

long long spec_pal_font_hmetrics(long long handle, long long cp, long long out_2_i32_ptr) {
    SpecMacFont* f = _spec_mac_get_font(handle);
    if (!f || !out_2_i32_ptr) return 0;
    void* cg_font = NULL;
    int upem = 0, asc = 0, desc = 0;
    bool is_color = false;
    SpecCGGlyph glyph = 0;
    if (!_spec_mac_resolve_glyph(f, cp, &cg_font, &upem, &asc, &desc, &is_color, &glyph)) {
        int32_t* out = (int32_t*)(intptr_t)out_2_i32_ptr;
        out[0] = f->units_per_em / 2;
        out[1] = 0;
        return 1;
    }
    int adv = 0;
    pCGFontGetGlyphAdvances(cg_font, &glyph, 1, &adv);
    SpecCGRect bbox;
    memset(&bbox, 0, sizeof(bbox));
    pCGFontGetGlyphBBoxes(cg_font, &glyph, 1, &bbox);
    double ratio = 1.0;
    if (cg_font != f->cg_font) {
        double p_span = (double)(f->ascent - f->descent);
        double f_span = (double)(asc - desc);
        if (p_span <= 0.0) p_span = (double)f->units_per_em;
        if (f_span <= 0.0) f_span = (double)upem;
        if (f_span > 0.0) ratio = p_span / f_span;
    }
    int32_t* out = (int32_t*)(intptr_t)out_2_i32_ptr;
    out[0] = (int32_t)floor((double)adv * ratio + 0.5);
    out[1] = (int32_t)floor(bbox.origin.x * ratio);
    return 1;
}

long long spec_pal_font_kern_advance(long long handle, long long cp1, long long cp2) {
    (void)handle; (void)cp1; (void)cp2;
    return 0;
}

static bool _spec_mac_glyph_px_bbox(void* cg_font, int upem, int asc, int desc, bool is_color, SpecCGGlyph glyph, long long pixel_height, double shift_x, int* out_x0, int* out_y0, int* out_x1, int* out_y1, void** out_ct) {
    double s = _spec_mac_face_scale(asc, desc, upem, pixel_height);
    SpecCGRect bbox;
    memset(&bbox, 0, sizeof(bbox));
    void* ct = NULL;
    double scale = s;
    if (is_color && pCTFontGetBoundingRectsForGlyphs) {
        SpecCGFloat pt_size = (SpecCGFloat)(s * (double)upem);
        ct = pCTFontCreateWithGraphicsFont(cg_font, pt_size, NULL, NULL);
        if (ct) {
            pCTFontGetBoundingRectsForGlyphs(ct, 0, &glyph, &bbox, 1);
            scale = 1.0;
        }
    }
    if (bbox.size.width <= 0.0 || bbox.size.height <= 0.0) {
        if (!pCGFontGetGlyphBBoxes(cg_font, &glyph, 1, &bbox) || bbox.size.width <= 0.0 || bbox.size.height <= 0.0) {
            if (ct) pCFRelease(ct);
            return false;
        }
        scale = s;
    }
    *out_x0 = (int)floor(bbox.origin.x * scale + shift_x) - 1;
    *out_y0 = (int)floor(-(bbox.origin.y + bbox.size.height) * scale) - 1;
    *out_x1 = (int)ceil((bbox.origin.x + bbox.size.width) * scale + shift_x) + 1;
    *out_y1 = (int)ceil(-bbox.origin.y * scale) + 1;
    if (out_ct) {
        *out_ct = ct;
    } else if (ct) {
        pCFRelease(ct);
    }
    return true;
}

long long spec_pal_font_glyph_box_subpixel(long long handle, long long cp, long long pixel_height, double shift_x, long long out_4_i32_ptr) {
    SpecMacFont* f = _spec_mac_get_font(handle);
    if (!f || !out_4_i32_ptr || pixel_height <= 0) return 0;
    int32_t* out = (int32_t*)(intptr_t)out_4_i32_ptr;
    void* cg_font = NULL;
    int upem = 0, asc = 0, desc = 0;
    bool is_color = false;
    SpecCGGlyph glyph = 0;
    if (!_spec_mac_resolve_glyph(f, cp, &cg_font, &upem, &asc, &desc, &is_color, &glyph)) {
        out[0] = out[1] = out[2] = out[3] = 0;
        return 1;
    }
    int x0 = 0, y0 = 0, x1 = 0, y1 = 0;
    if (!_spec_mac_glyph_px_bbox(cg_font, upem, asc, desc, is_color, glyph, pixel_height, shift_x, &x0, &y0, &x1, &y1, NULL)) {
        out[0] = out[1] = out[2] = out[3] = 0;
        return is_color ? 2 : 1;
    }
    out[0] = (int32_t)x0;
    out[1] = (int32_t)y0;
    out[2] = (int32_t)x1;
    out[3] = (int32_t)y1;
    return is_color ? 2 : 1;
}

long long spec_pal_font_glyph_box(long long handle, long long cp, long long pixel_height, long long out_4_i32_ptr) {
    return spec_pal_font_glyph_box_subpixel(handle, cp, pixel_height, 0.0, out_4_i32_ptr);
}

long long spec_pal_font_rasterize_glyph_subpixel(long long handle, long long cp, long long pixel_height, double shift_x, long long dst_ptr, long long gw, long long gh) {
    SpecMacFont* f = _spec_mac_get_font(handle);
    if (!f || !dst_ptr || pixel_height <= 0 || gw <= 0 || gh <= 0) return 0;
    void* cg_font = NULL;
    int upem = 0, asc = 0, desc = 0;
    bool is_color = false;
    SpecCGGlyph glyph = 0;
    if (!_spec_mac_resolve_glyph(f, cp, &cg_font, &upem, &asc, &desc, &is_color, &glyph)) {
        memset((void*)(intptr_t)dst_ptr, 0, (size_t)gw * (size_t)gh);
        return 1;
    }
    bool use_color = is_color && pCGColorSpaceCreateDeviceRGB != NULL;
    memset((void*)(intptr_t)dst_ptr, 0, (size_t)gw * (size_t)gh * (use_color ? 4u : 1u));
    int x0 = 0, y0 = 0, x1 = 0, y1 = 0;
    void* ct = NULL;
    if (!_spec_mac_glyph_px_bbox(cg_font, upem, asc, desc, is_color, glyph, pixel_height, shift_x, &x0, &y0, &x1, &y1, &ct)) {
        return use_color ? 2 : 1;
    }
    if (!ct) {
        double s = _spec_mac_face_scale(asc, desc, upem, pixel_height);
        SpecCGFloat pt_size = (SpecCGFloat)(s * (double)upem);
        ct = pCTFontCreateWithGraphicsFont(cg_font, pt_size, NULL, NULL);
        if (!ct) return 0;
    }
    void* ctx = NULL;
    if (use_color) {
        void* cs = pCGColorSpaceCreateDeviceRGB();
        if (!cs) {
            pCFRelease(ct);
            return 0;
        }
        /* kCGImageAlphaPremultipliedFirst (2) | kCGImageByteOrder32Little (2 << 12) = 0x2002: premultiplied ARGB8888 */
        ctx = pCGBitmapContextCreate((void*)(intptr_t)dst_ptr, (size_t)gw, (size_t)gh, 8, (size_t)gw * 4u, cs, 0x2002U);
        if (pCGColorSpaceRelease) pCGColorSpaceRelease(cs);
    } else {
        ctx = pCGBitmapContextCreate((void*)(intptr_t)dst_ptr, (size_t)gw, (size_t)gh, 8, (size_t)gw, NULL, 7 /* kCGImageAlphaOnly */);
    }
    if (!ctx) {
        pCFRelease(ct);
        return 0;
    }
    if (pCGContextSetShouldAntialias) pCGContextSetShouldAntialias(ctx, true);
    if (pCGContextSetAllowsAntialiasing) pCGContextSetAllowsAntialiasing(ctx, true);
    if (!use_color) {
        pCGContextSetGrayFillColor(ctx, 1.0, 1.0);
    }
    SpecCGPoint pos;
    pos.x = (SpecCGFloat)(-x0) + (SpecCGFloat)shift_x;
    pos.y = (SpecCGFloat)(gh + y0);
    pCTFontDrawGlyphs(ct, &glyph, &pos, 1, ctx);
    pCGContextRelease(ctx);
    pCFRelease(ct);
    return use_color ? 2 : 1;
}

long long spec_pal_font_rasterize_glyph(long long handle, long long cp, long long pixel_height, long long dst_ptr, long long gw, long long gh) {
    return spec_pal_font_rasterize_glyph_subpixel(handle, cp, pixel_height, 0.0, dst_ptr, gw, gh);
}

long long spec_pal_font_has_glyph(long long handle, long long cp) {
    SpecMacFont* f = _spec_mac_get_font(handle);
    if (!f) return 0;
    void* cg_font = NULL;
    int upem = 0, asc = 0, desc = 0;
    bool is_color = false;
    SpecCGGlyph glyph = 0;
    return _spec_mac_resolve_glyph(f, cp, &cg_font, &upem, &asc, &desc, &is_color, &glyph) ? 1 : 0;
}

static long long _spec_mac_pick_font_path(const char* const* candidates, int count, long long out_buf, long long out_cap) {
    if (!out_buf || out_cap <= 1) return 0;
    for (int i = 0; i < count; i++) {
        if (access(candidates[i], R_OK) == 0) {
            size_t len = strlen(candidates[i]);
            if (len > (size_t)(out_cap - 1)) len = (size_t)(out_cap - 1);
            memcpy((char*)(intptr_t)out_buf, candidates[i], len);
            ((char*)(intptr_t)out_buf)[len] = '\0';
            return (long long)len;
        }
    }
    return 0;
}

long long spec_pal_font_find_path(long long mono, long long bold, long long italic, long long out_buf, long long out_cap) {
    if (mono < 0) {
        long long cp = bold;
        if (cp >= 0x1F000 || (cp >= 0x2600 && cp <= 0x27BF)) {
            static const char* emoji_cands[] = {
                "/System/Library/Fonts/Apple Color Emoji.ttc",
                "/System/Library/Fonts/Apple Symbols.ttf",
                "/System/Library/Fonts/Supplemental/Arial Unicode.ttf"
            };
            return _spec_mac_pick_font_path(emoji_cands, 3, out_buf, out_cap);
        }
        static const char* fb_cands[] = {
            "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
            "/System/Library/Fonts/Apple Symbols.ttf",
            "/System/Library/Fonts/Supplemental/Arial.ttf",
            "/System/Library/Fonts/SFNS.ttf"
        };
        return _spec_mac_pick_font_path(fb_cands, 4, out_buf, out_cap);
    }
    if (mono != 0) {
        if (bold != 0 && italic != 0) {
            static const char* cands[] = {
                "/System/Library/Fonts/Supplemental/Courier New Bold Italic.ttf",
                "/System/Library/Fonts/Supplemental/Courier New Bold.ttf",
                "/System/Library/Fonts/SFNSMono.ttf"
            };
            return _spec_mac_pick_font_path(cands, 3, out_buf, out_cap);
        }
        if (bold != 0) {
            static const char* cands[] = {
                "/System/Library/Fonts/Supplemental/Courier New Bold.ttf",
                "/System/Library/Fonts/SFNSMono.ttf",
                "/System/Library/Fonts/Supplemental/Courier New.ttf"
            };
            return _spec_mac_pick_font_path(cands, 3, out_buf, out_cap);
        }
        if (italic != 0) {
            static const char* cands[] = {
                "/System/Library/Fonts/Supplemental/Courier New Italic.ttf",
                "/System/Library/Fonts/SFNSMonoItalic.ttf",
                "/System/Library/Fonts/SFNSMono.ttf"
            };
            return _spec_mac_pick_font_path(cands, 3, out_buf, out_cap);
        }
        static const char* cands[] = {
            "/System/Library/Fonts/SFNSMono.ttf",
            "/System/Library/Fonts/Supplemental/Courier New.ttf",
            "/System/Library/Fonts/Supplemental/Andale Mono.ttf"
        };
        return _spec_mac_pick_font_path(cands, 3, out_buf, out_cap);
    }
    if (bold != 0 && italic != 0) {
        static const char* cands[] = {
            "/System/Library/Fonts/Supplemental/Arial Bold Italic.ttf",
            "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
            "/System/Library/Fonts/Supplemental/Arial.ttf"
        };
        return _spec_mac_pick_font_path(cands, 3, out_buf, out_cap);
    }
    if (bold != 0) {
        static const char* cands[] = {
            "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
            "/System/Library/Fonts/Supplemental/Arial.ttf",
            "/System/Library/Fonts/SFNS.ttf"
        };
        return _spec_mac_pick_font_path(cands, 3, out_buf, out_cap);
    }
    if (italic != 0) {
        static const char* cands[] = {
            "/System/Library/Fonts/Supplemental/Arial Italic.ttf",
            "/System/Library/Fonts/SFNSItalic.ttf",
            "/System/Library/Fonts/Supplemental/Arial.ttf"
        };
        return _spec_mac_pick_font_path(cands, 3, out_buf, out_cap);
    }
    static const char* cands[] = {
        "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/System/Library/Fonts/SFNS.ttf",
        "/System/Library/Fonts/Geneva.ttf"
    };
    return _spec_mac_pick_font_path(cands, 3, out_buf, out_cap);
}

long long spec_pal_font_default_path(long long out_buf, long long out_cap) {
    return spec_pal_font_find_path(0, 0, 0, out_buf, out_cap);
}


#elif defined(_WIN32)
typedef struct {
    char path[MAX_PATH * 2];
    bool is_mono;
    bool is_bold;
    bool is_italic;
    int score;
} SpecWinFontEntry;

static SpecWinFontEntry* _spec_win_font_cache = NULL;
static int _spec_win_font_count = 0;
static bool _spec_win_font_scanned = false;

static uint16_t _spec_be16(const unsigned char* p) {
    return (uint16_t)(((uint16_t)p[0] << 8) | (uint16_t)p[1]);
}

static uint32_t _spec_be32(const unsigned char* p) {
    return ((uint32_t)p[0] << 24) | ((uint32_t)p[1] << 16) | ((uint32_t)p[2] << 8) | (uint32_t)p[3];
}

static bool _spec_win_inspect_ttf(const char* path, bool* out_mono, bool* out_bold, bool* out_italic, int* out_score) {
    FILE* fp = fopen(path, "rb");
    if (!fp) return false;
    unsigned char hdr[12];
    if (fread(hdr, 1, 12, fp) != 12) { fclose(fp); return false; }
    uint32_t ver = _spec_be32(hdr);
    if (ver != 0x00010000U && ver != 0x4F54544FU /* OTTO */) { fclose(fp); return false; }
    uint16_t num_tables = _spec_be16(hdr + 4);
    if (num_tables == 0 || num_tables > 64) { fclose(fp); return false; }

    unsigned char tbls[64 * 16];
    if (fread(tbls, 16, num_tables, fp) != num_tables) { fclose(fp); return false; }

    uint32_t off_os2 = 0, len_os2 = 0;
    uint32_t off_post = 0, len_post = 0;
    uint32_t off_head = 0, len_head = 0;
    bool has_cmap = false;

    for (uint16_t i = 0; i < num_tables; i++) {
        const unsigned char* r = tbls + i * 16;
        uint32_t tag = _spec_be32(r);
        uint32_t off = _spec_be32(r + 8);
        uint32_t len = _spec_be32(r + 12);
        if (tag == 0x4F532F32U /* OS/2 */) { off_os2 = off; len_os2 = len; }
        else if (tag == 0x706F7374U /* post */) { off_post = off; len_post = len; }
        else if (tag == 0x68656164U /* head */) { off_head = off; len_head = len; }
        else if (tag == 0x636D6170U /* cmap */) { has_cmap = true; }
    }
    if (!has_cmap || off_os2 == 0 || len_os2 < 68) { fclose(fp); return false; }

    unsigned char os2[68];
    if (fseek(fp, (long)off_os2, SEEK_SET) != 0 || fread(os2, 1, 68, fp) != 68) { fclose(fp); return false; }

    uint16_t weight = _spec_be16(os2 + 4);
    uint16_t width_cls = _spec_be16(os2 + 6);
    unsigned char panose0 = os2[32];
    unsigned char panose1 = os2[33];
    unsigned char panose3 = os2[35];
    uint32_t ur1 = _spec_be32(os2 + 42);
    uint16_t fs_sel = _spec_be16(os2 + 62);

    if (panose0 == 5 || !(ur1 & 1U)) { fclose(fp); return false; }

    uint32_t fixed_pitch = 0;
    if (off_post != 0 && len_post >= 16) {
        unsigned char post[16];
        if (fseek(fp, (long)off_post, SEEK_SET) == 0 && fread(post, 1, 16, fp) == 16) {
            fixed_pitch = _spec_be32(post + 12);
        }
    }

    uint16_t mac_style = 0;
    if (off_head != 0 && len_head >= 48) {
        unsigned char head[48];
        if (fseek(fp, (long)off_head, SEEK_SET) == 0 && fread(head, 1, 48, fp) == 48) {
            mac_style = _spec_be16(head + 44);
        }
    }
    fclose(fp);

    bool is_mono = (fixed_pitch != 0) || (panose3 == 9);
    bool is_bold = ((fs_sel & 0x20U) != 0) || ((mac_style & 0x01U) != 0) || (weight >= 600);
    bool is_italic = ((fs_sel & 0x01U) != 0) || ((mac_style & 0x02U) != 0);

    int score = 100;
    if (panose0 == 2) score += 50;
    else if (panose0 == 4) score -= 20;
    if (width_cls == 5) score += 30;
    if (weight == (is_bold ? 700 : 400)) score += 20;
    if (!is_mono && panose1 >= 11 && panose1 <= 15) score += 25;
    if (is_mono && fixed_pitch != 0 && panose3 == 9) score += 25;

    *out_mono = is_mono;
    *out_bold = is_bold;
    *out_italic = is_italic;
    *out_score = score;
    return true;
}

static void _spec_win_scan_fonts(void) {
    if (_spec_win_font_scanned) return;
    _spec_win_font_scanned = true;
    char win_dir[MAX_PATH];
    UINT wn = GetWindowsDirectoryA(win_dir, MAX_PATH);
    if (wn == 0 || wn >= MAX_PATH) return;

    char pattern[MAX_PATH * 2];
    snprintf(pattern, sizeof(pattern), "%s\\Fonts\\*.ttf", win_dir);
    WIN32_FIND_DATAA fd;
    HANDLE hFind = FindFirstFileA(pattern, &fd);
    if (hFind == INVALID_HANDLE_VALUE) return;

    int cap = 128;
    _spec_win_font_cache = (SpecWinFontEntry*)malloc((size_t)cap * sizeof(SpecWinFontEntry));
    if (!_spec_win_font_cache) { FindClose(hFind); return; }

    do {
        if (fd.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY) continue;
        char full[MAX_PATH * 2];
        snprintf(full, sizeof(full), "%s\\Fonts\\%s", win_dir, fd.cFileName);
        bool mono = false, bold = false, italic = false;
        int score = 0;
        if (_spec_win_inspect_ttf(full, &mono, &bold, &italic, &score)) {
            if (_spec_win_font_count >= cap) {
                int new_cap = cap * 2;
                SpecWinFontEntry* next = (SpecWinFontEntry*)realloc(_spec_win_font_cache, (size_t)new_cap * sizeof(SpecWinFontEntry));
                if (!next) break;
                _spec_win_font_cache = next;
                cap = new_cap;
            }
            SpecWinFontEntry* e = &_spec_win_font_cache[_spec_win_font_count++];
            snprintf(e->path, sizeof(e->path), "%s", full);
            e->is_mono = mono;
            e->is_bold = bold;
            e->is_italic = italic;
            e->score = score;
        }
    } while (FindNextFileA(hFind, &fd));
    FindClose(hFind);
}

static bool _spec_win_cmap_lookup_f4(const unsigned char* sub, uint32_t sub_len, uint32_t cp) {
    if (cp > 0xFFFFU || sub_len < 16) return false;
    uint16_t seg_count_x2 = _spec_be16(sub + 6);
    uint16_t seg_count = seg_count_x2 / 2;
    if (seg_count == 0 || (uint32_t)(16 + seg_count * 8) > sub_len) return false;
    const unsigned char* end_codes = sub + 14;
    const unsigned char* start_codes = end_codes + seg_count_x2 + 2;
    const unsigned char* id_deltas = start_codes + seg_count_x2;
    const unsigned char* id_ranges = id_deltas + seg_count_x2;
    int lo = 0, hi = (int)seg_count - 1;
    while (lo <= hi) {
        int mid = (lo + hi) / 2;
        uint16_t ec = _spec_be16(end_codes + mid * 2);
        if (cp > ec) {
            lo = mid + 1;
        } else {
            uint16_t sc = _spec_be16(start_codes + mid * 2);
            if (cp < sc) {
                hi = mid - 1;
            } else {
                if (ec == 0xFFFFU && sc == 0xFFFFU) return false;
                uint16_t range_off = _spec_be16(id_ranges + mid * 2);
                if (range_off == 0) {
                    int16_t delta = (int16_t)_spec_be16(id_deltas + mid * 2);
                    return (((uint16_t)(cp + (uint32_t)delta)) != 0);
                }
                uint32_t off = (uint32_t)((id_ranges + mid * 2) - sub) + range_off + (cp - sc) * 2U;
                if (off + 2 > sub_len) return false;
                uint16_t gid = _spec_be16(sub + off);
                if (gid == 0) return false;
                int16_t delta = (int16_t)_spec_be16(id_deltas + mid * 2);
                return (((uint16_t)(gid + (uint32_t)delta)) != 0);
            }
        }
    }
    return false;
}

static bool _spec_win_cmap_lookup_f12(const unsigned char* sub, uint32_t sub_len, uint32_t cp) {
    if (sub_len < 16) return false;
    uint32_t n_groups = _spec_be32(sub + 12);
    if ((uint64_t)16 + (uint64_t)n_groups * 12 > (uint64_t)sub_len) return false;
    const unsigned char* groups = sub + 16;
    uint32_t lo = 0, hi = n_groups;
    while (lo < hi) {
        uint32_t mid = lo + (hi - lo) / 2;
        const unsigned char* g = groups + mid * 12;
        uint32_t sc = _spec_be32(g);
        uint32_t ec = _spec_be32(g + 4);
        if (cp < sc) {
            hi = mid;
        } else if (cp > ec) {
            lo = mid + 1;
        } else {
            uint32_t sg = _spec_be32(g + 8);
            return (sg + (cp - sc)) != 0;
        }
    }
    return false;
}

static bool _spec_win_ttf_has_cp(const char* path, uint32_t cp) {
    FILE* fp = fopen(path, "rb");
    if (!fp) return false;
    unsigned char hdr[12];
    if (fread(hdr, 1, 12, fp) != 12) { fclose(fp); return false; }
    uint32_t ver = _spec_be32(hdr);
    if (ver != 0x00010000U && ver != 0x4F54544FU) { fclose(fp); return false; }
    uint16_t num_tables = _spec_be16(hdr + 4);
    if (num_tables == 0 || num_tables > 64) { fclose(fp); return false; }

    unsigned char tbls[64 * 16];
    if (fread(tbls, 16, num_tables, fp) != num_tables) { fclose(fp); return false; }
    uint32_t off_cmap = 0, len_cmap = 0;
    for (uint16_t i = 0; i < num_tables; i++) {
        const unsigned char* r = tbls + i * 16;
        if (_spec_be32(r) == 0x636D6170U /* cmap */) {
            off_cmap = _spec_be32(r + 8);
            len_cmap = _spec_be32(r + 12);
            break;
        }
    }
    if (off_cmap == 0 || len_cmap < 4 || len_cmap > 16U * 1024U * 1024U) { fclose(fp); return false; }

    unsigned char* cmap = (unsigned char*)malloc(len_cmap);
    if (!cmap) { fclose(fp); return false; }
    if (fseek(fp, (long)off_cmap, SEEK_SET) != 0 || fread(cmap, 1, len_cmap, fp) != len_cmap) {
        free(cmap);
        fclose(fp);
        return false;
    }
    fclose(fp);

    uint16_t n_sub = _spec_be16(cmap + 2);
    if ((uint32_t)(4 + n_sub * 8) > len_cmap) { free(cmap); return false; }

    uint32_t off_f12 = 0, off_f4 = 0;
    for (uint16_t i = 0; i < n_sub; i++) {
        const unsigned char* rec = cmap + 4 + i * 8;
        uint16_t pid = _spec_be16(rec);
        uint16_t eid = _spec_be16(rec + 2);
        uint32_t sub_off = _spec_be32(rec + 4);
        if (sub_off + 4 > len_cmap) continue;
        uint16_t fmt = _spec_be16(cmap + sub_off);
        if (fmt == 12 && ((pid == 3 && eid == 10) || (pid == 0 && eid == 4))) {
            off_f12 = sub_off;
        } else if (fmt == 4 && ((pid == 3 && eid == 1) || pid == 0)) {
            if (off_f4 == 0 || (pid == 3 && eid == 1)) off_f4 = sub_off;
        }
    }

    bool found = false;
    if (off_f12 != 0) {
        found = _spec_win_cmap_lookup_f12(cmap + off_f12, len_cmap - off_f12, cp);
    }
    if (!found && off_f4 != 0 && cp <= 0xFFFFU) {
        found = _spec_win_cmap_lookup_f4(cmap + off_f4, len_cmap - off_f4, cp);
    }
    free(cmap);
    return found;
}

static long long _spec_win_copy_path(const char* src, long long out_buf, long long out_cap) {
    size_t len = strlen(src);
    if (len > (size_t)(out_cap - 1)) len = (size_t)(out_cap - 1);
    memcpy((char*)(intptr_t)out_buf, src, len);
    ((char*)(intptr_t)out_buf)[len] = '\0';
    return (long long)len;
}

static long long _spec_win_find_font_for_cp(uint32_t cp, long long out_buf, long long out_cap) {
    char win_dir[MAX_PATH];
    UINT wn = GetWindowsDirectoryA(win_dir, MAX_PATH);
    if (wn == 0 || wn >= MAX_PATH) return 0;

    static const char* const priority_fonts[] = {
        "seguiemj.ttf",
        "seguisym.ttf",
        "segoeui.ttf",
        "seguihis.ttf",
        "arial.ttf",
        "tahoma.ttf",
        "consola.ttf",
        "times.ttf",
        "Nirmala.ttf",
        "malgun.ttf",
        "leelawui.ttf",
        "ebrima.ttf",
        "gadugi.ttf",
        "sylfaen.ttf",
        "mvboli.ttf",
        "javatext.ttf",
        "mmrtext.ttf",
        "taile.ttf",
        "phagspa.ttf"
    };
    int n_prio = (int)(sizeof(priority_fonts) / sizeof(priority_fonts[0]));
    for (int i = 0; i < n_prio; i++) {
        char full[MAX_PATH * 2];
        snprintf(full, sizeof(full), "%s\\Fonts\\%s", win_dir, priority_fonts[i]);
        if (_spec_win_ttf_has_cp(full, cp)) {
            return _spec_win_copy_path(full, out_buf, out_cap);
        }
    }

    char pattern[MAX_PATH * 2];
    snprintf(pattern, sizeof(pattern), "%s\\Fonts\\*.ttf", win_dir);
    WIN32_FIND_DATAA fd;
    HANDLE hFind = FindFirstFileA(pattern, &fd);
    if (hFind == INVALID_HANDLE_VALUE) return 0;
    long long written = 0;
    do {
        if (fd.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY) continue;
        char full[MAX_PATH * 2];
        snprintf(full, sizeof(full), "%s\\Fonts\\%s", win_dir, fd.cFileName);
        if (_spec_win_ttf_has_cp(full, cp)) {
            written = _spec_win_copy_path(full, out_buf, out_cap);
            break;
        }
    } while (FindNextFileA(hFind, &fd));
    FindClose(hFind);
    return written;
}

long long spec_pal_font_find_path(long long mono, long long bold, long long italic, long long out_buf, long long out_cap) {
    if (!out_buf || out_cap <= 1) return 0;
    if (mono < 0) {
        if (bold <= 0) return 0;
        return _spec_win_find_font_for_cp((uint32_t)bold, out_buf, out_cap);
    }
    _spec_win_scan_fonts();
    if (!_spec_win_font_cache || _spec_win_font_count == 0) return 0;
    bool want_mono = mono != 0;
    bool want_bold = bold != 0;
    bool want_italic = italic != 0;
    const SpecWinFontEntry* best = NULL;
    int best_rank = -100000;
    for (int i = 0; i < _spec_win_font_count; i++) {
        const SpecWinFontEntry* e = &_spec_win_font_cache[i];
        if (e->is_mono != want_mono) continue;
        int rank = e->score;
        if (e->is_bold == want_bold) rank += 200;
        if (e->is_italic == want_italic) rank += 200;
        if (rank > best_rank) {
            best_rank = rank;
            best = e;
        }
    }
    if (!best) return 0;
    size_t len = strlen(best->path);
    if (len > (size_t)(out_cap - 1)) len = (size_t)(out_cap - 1);
    memcpy((char*)(intptr_t)out_buf, best->path, len);
    ((char*)(intptr_t)out_buf)[len] = '\0';
    return (long long)len;
}

long long spec_pal_font_default_path(long long out_buf, long long out_cap) {
    return spec_pal_font_find_path(0, 0, 0, out_buf, out_cap);
}

long long spec_pal_font_init_memory(long long data_ptr, long long data_len) { (void)data_ptr; (void)data_len; return 0; }
long long spec_pal_font_close(long long handle) { (void)handle; return 0; }
double spec_pal_font_scale(long long handle, long long pixel_height) { (void)handle; (void)pixel_height; return 0.0; }
long long spec_pal_font_vmetrics(long long handle, long long out_3_i32_ptr) { (void)handle; (void)out_3_i32_ptr; return 0; }
long long spec_pal_font_hmetrics(long long handle, long long cp, long long out_2_i32_ptr) { (void)handle; (void)cp; (void)out_2_i32_ptr; return 0; }
long long spec_pal_font_kern_advance(long long handle, long long cp1, long long cp2) { (void)handle; (void)cp1; (void)cp2; return 0; }
long long spec_pal_font_glyph_box(long long handle, long long cp, long long pixel_height, long long out_4_i32_ptr) { (void)handle; (void)cp; (void)pixel_height; (void)out_4_i32_ptr; return 0; }
long long spec_pal_font_rasterize_glyph(long long handle, long long cp, long long pixel_height, long long dst_ptr, long long gw, long long gh) { (void)handle; (void)cp; (void)pixel_height; (void)dst_ptr; (void)gw; (void)gh; return 0; }
long long spec_pal_font_glyph_box_subpixel(long long handle, long long cp, long long pixel_height, double shift_x, long long out_4_i32_ptr) { (void)handle; (void)cp; (void)pixel_height; (void)shift_x; (void)out_4_i32_ptr; return 0; }
long long spec_pal_font_rasterize_glyph_subpixel(long long handle, long long cp, long long pixel_height, double shift_x, long long dst_ptr, long long gw, long long gh) { (void)handle; (void)cp; (void)pixel_height; (void)shift_x; (void)dst_ptr; (void)gw; (void)gh; return 0; }
long long spec_pal_font_has_glyph(long long handle, long long cp) { (void)handle; (void)cp; return 0; }

#else
long long spec_pal_font_init_memory(long long data_ptr, long long data_len) { (void)data_ptr; (void)data_len; return 0; }
long long spec_pal_font_close(long long handle) { (void)handle; return 0; }
double spec_pal_font_scale(long long handle, long long pixel_height) { (void)handle; (void)pixel_height; return 0.0; }
long long spec_pal_font_vmetrics(long long handle, long long out_3_i32_ptr) { (void)handle; (void)out_3_i32_ptr; return 0; }
long long spec_pal_font_hmetrics(long long handle, long long cp, long long out_2_i32_ptr) { (void)handle; (void)cp; (void)out_2_i32_ptr; return 0; }
long long spec_pal_font_kern_advance(long long handle, long long cp1, long long cp2) { (void)handle; (void)cp1; (void)cp2; return 0; }
long long spec_pal_font_glyph_box(long long handle, long long cp, long long pixel_height, long long out_4_i32_ptr) { (void)handle; (void)cp; (void)pixel_height; (void)out_4_i32_ptr; return 0; }
long long spec_pal_font_rasterize_glyph(long long handle, long long cp, long long pixel_height, long long dst_ptr, long long gw, long long gh) { (void)handle; (void)cp; (void)pixel_height; (void)dst_ptr; (void)gw; (void)gh; return 0; }
long long spec_pal_font_glyph_box_subpixel(long long handle, long long cp, long long pixel_height, double shift_x, long long out_4_i32_ptr) { (void)handle; (void)cp; (void)pixel_height; (void)shift_x; (void)out_4_i32_ptr; return 0; }
long long spec_pal_font_rasterize_glyph_subpixel(long long handle, long long cp, long long pixel_height, double shift_x, long long dst_ptr, long long gw, long long gh) { (void)handle; (void)cp; (void)pixel_height; (void)shift_x; (void)dst_ptr; (void)gw; (void)gh; return 0; }
long long spec_pal_font_has_glyph(long long handle, long long cp) { (void)handle; (void)cp; return 0; }
long long spec_pal_font_default_path(long long out_buf, long long out_cap) { (void)out_buf; (void)out_cap; return 0; }
long long spec_pal_font_find_path(long long mono, long long bold, long long italic, long long out_buf, long long out_cap) { (void)mono; (void)bold; (void)italic; (void)out_buf; (void)out_cap; return 0; }
#endif
