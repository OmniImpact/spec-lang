#if defined(__has_include) && __has_include(<stb/stb_truetype.h>)
#define STB_TRUETYPE_IMPLEMENTATION
#include <stb/stb_truetype.h>
#define SPEC_HAS_STB_TRUETYPE 1
#else
#define SPEC_HAS_STB_TRUETYPE 0
#endif

static __thread char _spec_last_font_err[256] = "";

static inline void _spec_set_font_error(const char* msg) {
    const char* m = msg ? msg : "Font error";
    snprintf(_spec_last_font_err, sizeof(_spec_last_font_err), "%s", m);
}

long long spec_pal_font_last_error(void) {
    return (long long)(intptr_t)_spec_last_font_err;
}

#if SPEC_HAS_STB_TRUETYPE

#if defined(__linux__)
typedef struct {
    unsigned int rows;
    unsigned int width;
    int pitch;
    unsigned char* buffer;
    unsigned short num_grays;
    unsigned char pixel_mode;
    unsigned char palette_mode;
    void* palette;
} SpecFT_Bitmap;

typedef struct {
    short height;
    short width;
    long size;
    long x_ppem;
    long y_ppem;
} SpecFT_Bitmap_Size;

typedef struct {
    long width;
    long height;
    long horiBearingX;
    long horiBearingY;
    long horiAdvance;
    long vertBearingX;
    long vertBearingY;
    long vertAdvance;
} SpecFT_Glyph_Metrics;

typedef struct {
    void* library;
    void* face;
    void* next;
    unsigned int glyph_index;
    struct { void* data; void (*finalizer)(void*); } generic;
    SpecFT_Glyph_Metrics metrics;
    long linearHoriAdvance;
    long linearVertAdvance;
    struct { long x; long y; } advance;
    unsigned int format;
    SpecFT_Bitmap bitmap;
    int bitmap_left;
    int bitmap_top;
} SpecFT_GlyphSlotRec;

typedef struct {
    long num_faces;
    long face_index;
    long face_flags;
    long style_flags;
    long num_glyphs;
    char* family_name;
    char* style_name;
    int num_fixed_sizes;
    SpecFT_Bitmap_Size* available_sizes;
    int num_charmaps;
    void* charmaps;
    struct { void* data; void (*finalizer)(void*); } generic;
    struct { long xMin, yMin, xMax, yMax; } bbox;
    unsigned short units_per_EM;
    short ascender;
    short descender;
    short height;
    short max_advance_width;
    short max_advance_height;
    short underline_position;
    short underline_thickness;
    SpecFT_GlyphSlotRec* glyph;
} SpecFT_FaceRec;

static pthread_mutex_t _spec_ft_mutex = PTHREAD_MUTEX_INITIALIZER;
static void* _spec_ft_so = NULL;
static void* _spec_ft_lib = NULL;
static int _spec_ft_init_attempted = 0;
static int (*pFT_Init_FreeType)(void**) = NULL;
static int (*pFT_New_Memory_Face)(void*, const unsigned char*, long, long, void**) = NULL;
static int (*pFT_Done_Face)(void*) = NULL;
static unsigned int (*pFT_Get_Char_Index)(void*, unsigned long) = NULL;
static int (*pFT_Select_Size)(void*, int) = NULL;
static int (*pFT_Set_Pixel_Sizes)(void*, unsigned int, unsigned int) = NULL;
static int (*pFT_Load_Char)(void*, unsigned long, int) = NULL;

static int _spec_ft_ensure_locked(void) {
    if (_spec_ft_lib) return 1;
    if (_spec_ft_init_attempted) return 0;
    _spec_ft_init_attempted = 1;
    _spec_ft_so = dlopen("libfreetype.so.6", RTLD_LAZY | RTLD_LOCAL);
    if (!_spec_ft_so) return 0;
    pFT_Init_FreeType = (int (*)(void**))dlsym(_spec_ft_so, "FT_Init_FreeType");
    pFT_New_Memory_Face = (int (*)(void*, const unsigned char*, long, long, void**))dlsym(_spec_ft_so, "FT_New_Memory_Face");
    pFT_Done_Face = (int (*)(void*))dlsym(_spec_ft_so, "FT_Done_Face");
    pFT_Get_Char_Index = (unsigned int (*)(void*, unsigned long))dlsym(_spec_ft_so, "FT_Get_Char_Index");
    pFT_Select_Size = (int (*)(void*, int))dlsym(_spec_ft_so, "FT_Select_Size");
    pFT_Set_Pixel_Sizes = (int (*)(void*, unsigned int, unsigned int))dlsym(_spec_ft_so, "FT_Set_Pixel_Sizes");
    pFT_Load_Char = (int (*)(void*, unsigned long, int))dlsym(_spec_ft_so, "FT_Load_Char");
    if (!pFT_Init_FreeType || !pFT_New_Memory_Face || !pFT_Done_Face ||
        !pFT_Get_Char_Index || !pFT_Select_Size || !pFT_Set_Pixel_Sizes || !pFT_Load_Char) {
        dlclose(_spec_ft_so);
        _spec_ft_so = NULL;
        return 0;
    }
    if (pFT_Init_FreeType(&_spec_ft_lib) != 0 || !_spec_ft_lib) {
        _spec_ft_lib = NULL;
        return 0;
    }
    return 1;
}
#endif

typedef struct SpecFont {
    unsigned char* ttf_data;
    size_t ttf_len;
    stbtt_fontinfo info;
    const unsigned char* colr;
    uint32_t colr_len;
    const unsigned char* cpal;
    uint32_t cpal_len;
#if defined(__linux__)
    SpecFT_FaceRec* ft_face;
    int ft_strike_h;
#endif
} SpecFont;

static inline uint16_t _spec_sfnt_be16(const unsigned char* p) {
    return (uint16_t)(((uint16_t)p[0] << 8) | (uint16_t)p[1]);
}

static inline uint32_t _spec_sfnt_be32(const unsigned char* p) {
    return ((uint32_t)p[0] << 24) | ((uint32_t)p[1] << 16) | ((uint32_t)p[2] << 8) | (uint32_t)p[3];
}

static const unsigned char* _spec_sfnt_find_table(const unsigned char* base, size_t total_len, int font_off, uint32_t tag, uint32_t* out_len) {
    if (!base || font_off < 0 || (size_t)font_off + 12 > total_len) return NULL;
    const unsigned char* hdr = base + font_off;
    uint16_t nt = _spec_sfnt_be16(hdr + 4);
    if ((size_t)font_off + 12 + (size_t)nt * 16 > total_len) return NULL;
    for (uint16_t i = 0; i < nt; i++) {
        const unsigned char* r = hdr + 12 + i * 16;
        if (_spec_sfnt_be32(r) == tag) {
            uint32_t off = _spec_sfnt_be32(r + 8);
            uint32_t len = _spec_sfnt_be32(r + 12);
            if ((uint64_t)off + (uint64_t)len <= (uint64_t)total_len) {
                if (out_len) *out_len = len;
                return base + off;
            }
            return NULL;
        }
    }
    return NULL;
}

static bool _spec_colr_find_base(const SpecFont* f, uint16_t gid, uint16_t* out_first, uint16_t* out_count) {
    if (!f || !f->colr || !f->cpal || f->colr_len < 14 || f->cpal_len < 14) return false;
    uint16_t n_base = _spec_sfnt_be16(f->colr + 2);
    uint32_t off_base = _spec_sfnt_be32(f->colr + 4);
    uint32_t off_layer = _spec_sfnt_be32(f->colr + 8);
    uint16_t n_layer = _spec_sfnt_be16(f->colr + 12);
    if (n_base == 0 || (uint64_t)off_base + (uint64_t)n_base * 6 > (uint64_t)f->colr_len) return false;
    int lo = 0, hi = (int)n_base - 1;
    while (lo <= hi) {
        int mid = (lo + hi) / 2;
        const unsigned char* rec = f->colr + off_base + mid * 6;
        uint16_t bgid = _spec_sfnt_be16(rec);
        if (gid < bgid) {
            hi = mid - 1;
        } else if (gid > bgid) {
            lo = mid + 1;
        } else {
            uint16_t first = _spec_sfnt_be16(rec + 2);
            uint16_t cnt = _spec_sfnt_be16(rec + 4);
            if (cnt == 0 || (uint32_t)first + (uint32_t)cnt > (uint32_t)n_layer) return false;
            if ((uint64_t)off_layer + ((uint64_t)first + (uint64_t)cnt) * 4 > (uint64_t)f->colr_len) return false;
            *out_first = first;
            *out_count = cnt;
            return true;
        }
    }
    return false;
}

static void _spec_cpal_color(const SpecFont* f, uint16_t pal_idx, uint8_t* r, uint8_t* g, uint8_t* b, uint8_t* a) {
    if (pal_idx == 0xFFFFU || !f->cpal || f->cpal_len < 14) {
        *r = 255; *g = 255; *b = 255; *a = 255;
        return;
    }
    uint16_t n_entries = _spec_sfnt_be16(f->cpal + 2);
    uint16_t n_palettes = _spec_sfnt_be16(f->cpal + 4);
    uint16_t n_colors = _spec_sfnt_be16(f->cpal + 6);
    uint32_t off_colors = _spec_sfnt_be32(f->cpal + 8);
    uint16_t pal0 = (n_palettes > 0) ? _spec_sfnt_be16(f->cpal + 12) : 0;
    uint32_t ci = (uint32_t)pal0 + (uint32_t)pal_idx;
    if (pal_idx >= n_entries || ci >= n_colors || (uint64_t)off_colors + (uint64_t)(ci + 1) * 4 > (uint64_t)f->cpal_len) {
        *r = 255; *g = 255; *b = 255; *a = 255;
        return;
    }
    const unsigned char* p = f->cpal + off_colors + ci * 4;
    *b = p[0];
    *g = p[1];
    *r = p[2];
    *a = p[3];
}

static bool _spec_colr_union_box(const SpecFont* f, uint16_t first_layer, uint16_t num_layers, float s, double shift_x, int* out_ux0, int* out_uy0, int* out_ux1, int* out_uy1) {
    uint32_t off_layer = _spec_sfnt_be32(f->colr + 8);
    int ux0 = 0x7FFFFFFF, uy0 = 0x7FFFFFFF, ux1 = -0x7FFFFFFF, uy1 = -0x7FFFFFFF;
    bool any = false;
    for (uint16_t i = 0; i < num_layers; i++) {
        uint16_t lgid = _spec_sfnt_be16(f->colr + off_layer + (first_layer + i) * 4);
        int lx0 = 0, ly0 = 0, lx1 = 0, ly1 = 0;
        stbtt_GetGlyphBitmapBoxSubpixel(&f->info, (int)lgid, s, s, (float)shift_x, 0.0f, &lx0, &ly0, &lx1, &ly1);
        if (lx1 > lx0 && ly1 > ly0) {
            if (!any) {
                ux0 = lx0; uy0 = ly0; ux1 = lx1; uy1 = ly1;
                any = true;
            } else {
                if (lx0 < ux0) ux0 = lx0;
                if (ly0 < uy0) uy0 = ly0;
                if (lx1 > ux1) ux1 = lx1;
                if (ly1 > uy1) uy1 = ly1;
            }
        }
    }
    if (!any || ux1 <= ux0 || uy1 <= uy0) return false;
    *out_ux0 = ux0; *out_uy0 = uy0; *out_ux1 = ux1; *out_uy1 = uy1;
    return true;
}

static SpecFont** _spec_fonts = NULL;
static size_t _spec_fonts_cap = 0;

static long long _spec_alloc_font_slot(SpecFont* f) {
    for (size_t i = 0; i < _spec_fonts_cap; i++) {
        if (!_spec_fonts[i]) {
            _spec_fonts[i] = f;
            return (long long)(i + 1);
        }
    }
    size_t new_cap = _spec_fonts_cap == 0 ? 8 : _spec_fonts_cap * 2;
    SpecFont** next = (SpecFont**)realloc(_spec_fonts, new_cap * sizeof(SpecFont*));
    if (!next) return -1;
    for (size_t i = _spec_fonts_cap; i < new_cap; i++) next[i] = NULL;
    _spec_fonts = next;
    size_t idx = _spec_fonts_cap;
    _spec_fonts_cap = new_cap;
    _spec_fonts[idx] = f;
    return (long long)(idx + 1);
}

static SpecFont* _spec_get_font(long long handle) {
    if (handle <= 0) return NULL;
    size_t idx = (size_t)(handle - 1);
    if (idx >= _spec_fonts_cap) return NULL;
    return _spec_fonts[idx];
}

long long spec_pal_font_init_memory(long long data_ptr, long long data_len) {
    if (!data_ptr || data_len <= 0) {
        _spec_set_font_error("Empty font buffer");
        return -1;
    }
    unsigned char* copy = (unsigned char*)malloc((size_t)data_len);
    if (!copy) {
        _spec_set_font_error("Out of memory");
        return -1;
    }
    memcpy(copy, (const void*)(intptr_t)data_ptr, (size_t)data_len);

    SpecFont* f = (SpecFont*)calloc(1, sizeof(SpecFont));
    if (!f) {
        free(copy);
        _spec_set_font_error("Out of memory");
        return -1;
    }
    f->ttf_data = copy;
    f->ttf_len = (size_t)data_len;
    int offset = stbtt_GetFontOffsetForIndex(copy, 0);
    int stb_ok = (offset >= 0) ? stbtt_InitFont(&f->info, copy, offset) : 0;
    if (stb_ok) {
        f->colr = _spec_sfnt_find_table(copy, f->ttf_len, offset, 0x434F4C52U /* COLR */, &f->colr_len);
        f->cpal = _spec_sfnt_find_table(copy, f->ttf_len, offset, 0x4350414CU /* CPAL */, &f->cpal_len);
    }
#if defined(__linux__)
    int has_outlines = stb_ok && (f->info.loca != 0 || f->info.cff.size != 0);
    if (!has_outlines) {
        pthread_mutex_lock(&_spec_ft_mutex);
        if (_spec_ft_ensure_locked()) {
            SpecFT_FaceRec* face = NULL;
            if (pFT_New_Memory_Face(_spec_ft_lib, copy, (long)data_len, 0, (void**)&face) == 0 && face) {
                int strike_h = 0;
                if (face->num_fixed_sizes > 0 && face->available_sizes) {
                    int best_idx = 0;
                    int best_diff = 1000000;
                    for (int si = 0; si < face->num_fixed_sizes; si++) {
                        int sh = face->available_sizes[si].height;
                        int diff = sh >= 64 ? (sh - 64) : (64 - sh);
                        if (diff < best_diff) {
                            best_diff = diff;
                            best_idx = si;
                        }
                    }
                    pFT_Select_Size(face, best_idx);
                    strike_h = face->available_sizes[best_idx].height;
                } else {
                    pFT_Set_Pixel_Sizes(face, 0, 64);
                    strike_h = 64;
                }
                if (strike_h <= 0) strike_h = 128;
                f->ft_face = face;
                f->ft_strike_h = strike_h;
                stb_ok = 1;
            }
        }
        pthread_mutex_unlock(&_spec_ft_mutex);
    }
#endif
    if (!stb_ok) {
        free(copy);
        free(f);
        _spec_set_font_error("stbtt_InitFont failed");
        return -1;
    }
    long long h = _spec_alloc_font_slot(f);
    if (h <= 0) {
#if defined(__linux__)
        if (f->ft_face) {
            pthread_mutex_lock(&_spec_ft_mutex);
            pFT_Done_Face(f->ft_face);
            pthread_mutex_unlock(&_spec_ft_mutex);
        }
#endif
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
    if (idx >= _spec_fonts_cap || !_spec_fonts[idx]) return 0;
    SpecFont* f = _spec_fonts[idx];
    _spec_fonts[idx] = NULL;
#if defined(__linux__)
    if (f->ft_face) {
        pthread_mutex_lock(&_spec_ft_mutex);
        pFT_Done_Face(f->ft_face);
        pthread_mutex_unlock(&_spec_ft_mutex);
        f->ft_face = NULL;
    }
#endif
    if (f->ttf_data) free(f->ttf_data);
    free(f);
    return 0;
}

double spec_pal_font_scale(long long handle, long long pixel_height) {
    SpecFont* f = _spec_get_font(handle);
    if (!f || pixel_height <= 0) return 0.0;
#if defined(__linux__)
    if (f->ft_face) return (double)pixel_height / 1000.0;
#endif
    return (double)stbtt_ScaleForMappingEmToPixels(&f->info, (float)pixel_height);
}

long long spec_pal_font_vmetrics(long long handle, long long out_3_i32_ptr) {
    SpecFont* f = _spec_get_font(handle);
    if (!f || !out_3_i32_ptr) return 0;
    int32_t* out = (int32_t*)(intptr_t)out_3_i32_ptr;
#if defined(__linux__)
    if (f->ft_face) {
        out[0] = 850;
        out[1] = -150;
        out[2] = 0;
        return 1;
    }
#endif
    int a = 0, d = 0, g = 0;
    stbtt_GetFontVMetrics(&f->info, &a, &d, &g);
    out[0] = (int32_t)a;
    out[1] = (int32_t)d;
    out[2] = (int32_t)g;
    return 1;
}

long long spec_pal_font_hmetrics(long long handle, long long cp, long long out_2_i32_ptr) {
    SpecFont* f = _spec_get_font(handle);
    if (!f || !out_2_i32_ptr) return 0;
    int32_t* out = (int32_t*)(intptr_t)out_2_i32_ptr;
#if defined(__linux__)
    if (f->ft_face) {
        pthread_mutex_lock(&_spec_ft_mutex);
        int adv = 0;
        if (pFT_Load_Char(f->ft_face, (unsigned long)cp, 4 | (1 << 20)) == 0 && f->ft_face->glyph) {
            int sh = f->ft_strike_h > 0 ? f->ft_strike_h : 128;
            long adv_px = f->ft_face->glyph->advance.x >> 6;
            long bmp_w = (long)f->ft_face->glyph->bitmap.width;
            long bmp_h = (long)f->ft_face->glyph->bitmap.rows;
            if (bmp_h > 0 && bmp_w > 0) {
                long scaled_w_1000 = (bmp_w * 1000 + bmp_h / 2) / bmp_h;
                long adv_1000 = (adv_px * 1000 + sh / 2) / sh;
                adv = (int)(adv_1000 > scaled_w_1000 ? adv_1000 : scaled_w_1000) + 60;
            } else if (adv_px > 0) {
                adv = (int)((adv_px * 1000 + sh / 2) / sh);
            }
        }
        pthread_mutex_unlock(&_spec_ft_mutex);
        out[0] = (int32_t)adv;
        out[1] = 0;
        return 1;
    }
#endif
    int adv = 0, lsb = 0;
    stbtt_GetCodepointHMetrics(&f->info, (int)cp, &adv, &lsb);
    out[0] = (int32_t)adv;
    out[1] = (int32_t)lsb;
    return 1;
}

long long spec_pal_font_kern_advance(long long handle, long long cp1, long long cp2) {
    SpecFont* f = _spec_get_font(handle);
    if (!f) return 0;
#if defined(__linux__)
    if (f->ft_face) return 0;
#endif
    return (long long)stbtt_GetCodepointKernAdvance(&f->info, (int)cp1, (int)cp2);
}

long long spec_pal_font_glyph_box_subpixel(long long handle, long long cp, long long pixel_height, double shift_x, long long out_4_i32_ptr) {
    SpecFont* f = _spec_get_font(handle);
    if (!f || !out_4_i32_ptr || pixel_height <= 0) return 0;
    int32_t* out = (int32_t*)(intptr_t)out_4_i32_ptr;
#if defined(__linux__)
    if (f->ft_face) {
        pthread_mutex_lock(&_spec_ft_mutex);
        int ret = 1;
        if (pFT_Load_Char(f->ft_face, (unsigned long)cp, 4 | (1 << 20)) == 0 && f->ft_face->glyph) {
            SpecFT_Bitmap* bmp = &f->ft_face->glyph->bitmap;
            if (bmp->width > 0 && bmp->rows > 0) {
                int gh = (int)pixel_height;
                if (gh < 1) gh = 1;
                int gw = (int)((double)bmp->width * (double)gh / (double)bmp->rows + 0.5);
                if (gw < 1) gw = 1;
                int x0 = 0;
                int y0 = -(int)((double)gh * 0.82 + 0.5);
                out[0] = (int32_t)x0;
                out[1] = (int32_t)y0;
                out[2] = (int32_t)(x0 + gw);
                out[3] = (int32_t)(y0 + gh);
                if (bmp->pixel_mode == 7) ret = 2;
            } else {
                out[0] = out[1] = out[2] = out[3] = 0;
            }
        } else {
            out[0] = out[1] = out[2] = out[3] = 0;
        }
        pthread_mutex_unlock(&_spec_ft_mutex);
        return ret;
    }
#endif
    float s = stbtt_ScaleForMappingEmToPixels(&f->info, (float)pixel_height);
    if (f->colr && f->cpal) {
        int base_gid = stbtt_FindGlyphIndex(&f->info, (int)cp);
        uint16_t first_layer = 0, num_layers = 0;
        if (base_gid > 0 && _spec_colr_find_base(f, (uint16_t)base_gid, &first_layer, &num_layers)) {
            int ux0 = 0, uy0 = 0, ux1 = 0, uy1 = 0;
            if (_spec_colr_union_box(f, first_layer, num_layers, s, shift_x, &ux0, &uy0, &ux1, &uy1)) {
                out[0] = (int32_t)ux0;
                out[1] = (int32_t)uy0;
                out[2] = (int32_t)ux1;
                out[3] = (int32_t)uy1;
                return 2;
            }
        }
    }
    int x0 = 0, y0 = 0, x1 = 0, y1 = 0;
    stbtt_GetCodepointBitmapBoxSubpixel(&f->info, (int)cp, s, s, (float)shift_x, 0.0f, &x0, &y0, &x1, &y1);
    out[0] = (int32_t)x0;
    out[1] = (int32_t)y0;
    out[2] = (int32_t)x1;
    out[3] = (int32_t)y1;
    return 1;
}

long long spec_pal_font_rasterize_glyph_subpixel(long long handle, long long cp, long long pixel_height, double shift_x, long long dst_ptr, long long gw, long long gh) {
    SpecFont* f = _spec_get_font(handle);
    if (!f || !dst_ptr || pixel_height <= 0 || gw <= 0 || gh <= 0) return 0;
#if defined(__linux__)
    if (f->ft_face) {
        pthread_mutex_lock(&_spec_ft_mutex);
        long long ret = 0;
        if (pFT_Load_Char(f->ft_face, (unsigned long)cp, 4 | (1 << 20)) == 0 && f->ft_face->glyph) {
            SpecFT_Bitmap* bmp = &f->ft_face->glyph->bitmap;
            int sw = (int)bmp->width;
            int sh = (int)bmp->rows;
            int dw = (int)gw;
            int dh = (int)gh;
            if (sw > 0 && sh > 0 && bmp->buffer) {
                int pitch = bmp->pitch;
                if (bmp->pixel_mode == 7) {
                    uint32_t* dst = (uint32_t*)(intptr_t)dst_ptr;
                    for (int dy = 0; dy < dh; dy++) {
                        int sy0 = (dy * sh) / dh;
                        int sy1 = ((dy + 1) * sh) / dh;
                        if (sy1 <= sy0) sy1 = sy0 + 1;
                        if (sy1 > sh) sy1 = sh;
                        for (int dx = 0; dx < dw; dx++) {
                            int sx0 = (dx * sw) / dw;
                            int sx1 = ((dx + 1) * sw) / dw;
                            if (sx1 <= sx0) sx1 = sx0 + 1;
                            if (sx1 > sw) sx1 = sw;
                            uint32_t sumB = 0, sumG = 0, sumR = 0, sumA = 0, cnt = 0;
                            for (int sy = sy0; sy < sy1; sy++) {
                                const unsigned char* row = bmp->buffer + sy * pitch;
                                for (int sx = sx0; sx < sx1; sx++) {
                                    const unsigned char* p = row + sx * 4;
                                    sumB += p[0];
                                    sumG += p[1];
                                    sumR += p[2];
                                    sumA += p[3];
                                    cnt++;
                                }
                            }
                            uint32_t b = cnt ? (sumB / cnt) : 0;
                            uint32_t g = cnt ? (sumG / cnt) : 0;
                            uint32_t r = cnt ? (sumR / cnt) : 0;
                            uint32_t a = cnt ? (sumA / cnt) : 0;
                            dst[dy * dw + dx] = (a << 24) | (r << 16) | (g << 8) | b;
                        }
                    }
                    ret = 2;
                } else if (bmp->pixel_mode == 2) {
                    unsigned char* dst = (unsigned char*)(intptr_t)dst_ptr;
                    for (int dy = 0; dy < dh; dy++) {
                        int sy0 = (dy * sh) / dh;
                        int sy1 = ((dy + 1) * sh) / dh;
                        if (sy1 <= sy0) sy1 = sy0 + 1;
                        if (sy1 > sh) sy1 = sh;
                        for (int dx = 0; dx < dw; dx++) {
                            int sx0 = (dx * sw) / dw;
                            int sx1 = ((dx + 1) * sw) / dw;
                            if (sx1 <= sx0) sx1 = sx0 + 1;
                            if (sx1 > sw) sx1 = sw;
                            uint32_t sum = 0, cnt = 0;
                            for (int sy = sy0; sy < sy1; sy++) {
                                const unsigned char* row = bmp->buffer + sy * pitch;
                                for (int sx = sx0; sx < sx1; sx++) {
                                    sum += row[sx];
                                    cnt++;
                                }
                            }
                            dst[dy * dw + dx] = (unsigned char)(cnt ? (sum / cnt) : 0);
                        }
                    }
                    ret = 1;
                }
            }
        }
        pthread_mutex_unlock(&_spec_ft_mutex);
        return ret;
    }
#endif
    float s = stbtt_ScaleForMappingEmToPixels(&f->info, (float)pixel_height);
    if (f->colr && f->cpal) {
        int base_gid = stbtt_FindGlyphIndex(&f->info, (int)cp);
        uint16_t first_layer = 0, num_layers = 0;
        if (base_gid > 0 && _spec_colr_find_base(f, (uint16_t)base_gid, &first_layer, &num_layers)) {
            int ux0 = 0, uy0 = 0, ux1 = 0, uy1 = 0;
            if (_spec_colr_union_box(f, first_layer, num_layers, s, shift_x, &ux0, &uy0, &ux1, &uy1)) {
                uint32_t off_layer = _spec_sfnt_be32(f->colr + 8);
                uint32_t* dst = (uint32_t*)(intptr_t)dst_ptr;
                size_t total_px = (size_t)gw * (size_t)gh;
                memset(dst, 0, total_px * 4);
                unsigned char* lbuf = (unsigned char*)malloc(total_px);
                if (lbuf) {
                    for (uint16_t i = 0; i < num_layers; i++) {
                        const unsigned char* lrec = f->colr + off_layer + (first_layer + i) * 4;
                        uint16_t lgid = _spec_sfnt_be16(lrec);
                        uint16_t pidx = _spec_sfnt_be16(lrec + 2);
                        uint8_t cr = 255, cg = 255, cb = 255, ca = 255;
                        _spec_cpal_color(f, pidx, &cr, &cg, &cb, &ca);
                        if (ca == 0) continue;
                        int lx0 = 0, ly0 = 0, lx1 = 0, ly1 = 0;
                        stbtt_GetGlyphBitmapBoxSubpixel(&f->info, (int)lgid, s, s, (float)shift_x, 0.0f, &lx0, &ly0, &lx1, &ly1);
                        int lw = lx1 - lx0, lh = ly1 - ly0;
                        if (lw <= 0 || lh <= 0 || (size_t)lw * (size_t)lh > total_px) continue;
                        memset(lbuf, 0, (size_t)lw * (size_t)lh);
                        stbtt_MakeGlyphBitmapSubpixel(&f->info, lbuf, lw, lh, lw, s, s, (float)shift_x, 0.0f, (int)lgid);
                        int ox = lx0 - ux0;
                        int oy = ly0 - uy0;
                        for (int y = 0; y < lh; y++) {
                            int dy = oy + y;
                            if (dy < 0 || dy >= (int)gh) continue;
                            for (int x = 0; x < lw; x++) {
                                int dx = ox + x;
                                if (dx < 0 || dx >= (int)gw) continue;
                                uint32_t cov = lbuf[y * lw + x];
                                if (cov == 0) continue;
                                uint32_t sa = ((uint32_t)ca * cov + 127) / 255;
                                uint32_t sr = ((uint32_t)cr * sa + 127) / 255;
                                uint32_t sg = ((uint32_t)cg * sa + 127) / 255;
                                uint32_t sb = ((uint32_t)cb * sa + 127) / 255;
                                uint32_t bg = dst[dy * (int)gw + dx];
                                uint32_t ba = (bg >> 24) & 255;
                                uint32_t br = (bg >> 16) & 255;
                                uint32_t bgc = (bg >> 8) & 255;
                                uint32_t bb = bg & 255;
                                uint32_t inv = 255 - sa;
                                uint32_t oa = sa + (ba * inv + 127) / 255;
                                uint32_t or_ = sr + (br * inv + 127) / 255;
                                uint32_t og = sg + (bgc * inv + 127) / 255;
                                uint32_t ob = sb + (bb * inv + 127) / 255;
                                if (oa > 255) oa = 255;
                                if (or_ > 255) or_ = 255;
                                if (og > 255) og = 255;
                                if (ob > 255) ob = 255;
                                dst[dy * (int)gw + dx] = (oa << 24) | (or_ << 16) | (og << 8) | ob;
                            }
                        }
                    }
                    free(lbuf);
                }
                return 2;
            }
        }
    }
    stbtt_MakeCodepointBitmapSubpixel(&f->info, (unsigned char*)(intptr_t)dst_ptr, (int)gw, (int)gh, (int)gw, s, s, (float)shift_x, 0.0f, (int)cp);
    return 1;
}

long long spec_pal_font_glyph_box(long long handle, long long cp, long long pixel_height, long long out_4_i32_ptr) {
    return spec_pal_font_glyph_box_subpixel(handle, cp, pixel_height, 0.0, out_4_i32_ptr);
}

long long spec_pal_font_rasterize_glyph(long long handle, long long cp, long long pixel_height, long long dst_ptr, long long gw, long long gh) {
    return spec_pal_font_rasterize_glyph_subpixel(handle, cp, pixel_height, 0.0, dst_ptr, gw, gh);
}

long long spec_pal_font_has_glyph(long long handle, long long cp) {
    SpecFont* f = _spec_get_font(handle);
    if (!f) return 0;
#if defined(__linux__)
    if (f->ft_face) {
        pthread_mutex_lock(&_spec_ft_mutex);
        unsigned int gi = pFT_Get_Char_Index(f->ft_face, (unsigned long)cp);
        pthread_mutex_unlock(&_spec_ft_mutex);
        return gi != 0 ? 1 : 0;
    }
#endif
    return stbtt_FindGlyphIndex(&f->info, (int)cp) != 0 ? 1 : 0;
}

#if defined(__linux__)
long long spec_pal_font_default_path(long long out_buf, long long out_cap) {
    if (!out_buf || out_cap <= 1) return 0;
    void* fc = dlopen("libfontconfig.so.1", RTLD_LAZY | RTLD_LOCAL);
    if (!fc) return 0;
    typedef int (*PFN_FcInit)(void);
    typedef void* (*PFN_FcNameParse)(const unsigned char*);
    typedef int (*PFN_FcConfigSubstitute)(void*, void*, int);
    typedef void (*PFN_FcDefaultSubstitute)(void*);
    typedef void* (*PFN_FcFontMatch)(void*, void*, int*);
    typedef int (*PFN_FcPatternGetString)(const void*, const char*, int, unsigned char**);
    typedef void (*PFN_FcPatternDestroy)(void*);

    PFN_FcInit pFcInit = (PFN_FcInit)dlsym(fc, "FcInit");
    PFN_FcNameParse pFcNameParse = (PFN_FcNameParse)dlsym(fc, "FcNameParse");
    PFN_FcConfigSubstitute pFcConfigSubstitute = (PFN_FcConfigSubstitute)dlsym(fc, "FcConfigSubstitute");
    PFN_FcDefaultSubstitute pFcDefaultSubstitute = (PFN_FcDefaultSubstitute)dlsym(fc, "FcDefaultSubstitute");
    PFN_FcFontMatch pFcFontMatch = (PFN_FcFontMatch)dlsym(fc, "FcFontMatch");
    PFN_FcPatternGetString pFcPatternGetString = (PFN_FcPatternGetString)dlsym(fc, "FcPatternGetString");
    PFN_FcPatternDestroy pFcPatternDestroy = (PFN_FcPatternDestroy)dlsym(fc, "FcPatternDestroy");
    if (!pFcInit || !pFcNameParse || !pFcConfigSubstitute || !pFcDefaultSubstitute ||
        !pFcFontMatch || !pFcPatternGetString || !pFcPatternDestroy) {
        dlclose(fc);
        return 0;
    }

    pFcInit();
    void* pat = pFcNameParse((const unsigned char*)"sans");
    if (!pat) { dlclose(fc); return 0; }
    pFcConfigSubstitute(NULL, pat, 0);
    pFcDefaultSubstitute(pat);
    int res = 0;
    void* match = pFcFontMatch(NULL, pat, &res);
    pFcPatternDestroy(pat);
    if (!match) { dlclose(fc); return 0; }

    unsigned char* file = NULL;
    long long written = 0;
    if (pFcPatternGetString(match, "file", 0, &file) == 0 && file) {
        size_t len = strlen((const char*)file);
        if (len > (size_t)(out_cap - 1)) len = (size_t)(out_cap - 1);
        memcpy((char*)(intptr_t)out_buf, file, len);
        ((char*)(intptr_t)out_buf)[len] = '\0';
        written = (long long)len;
    }
    pFcPatternDestroy(match);
    dlclose(fc);
    return written;
}

static pthread_mutex_t _spec_fc_mutex = PTHREAD_MUTEX_INITIALIZER;
static void* _spec_fc_so = NULL;
static int _spec_fc_init_attempted = 0;
static int (*pFcInit)(void) = NULL;
static void* (*pFcPatternCreate)(void) = NULL;
static void* (*pFcCharSetCreate)(void) = NULL;
static int (*pFcCharSetAddChar)(void*, uint32_t) = NULL;
static void (*pFcCharSetDestroy)(void*) = NULL;
static int (*pFcPatternAddCharSet)(void*, const char*, void*) = NULL;
static int (*pFcPatternGetCharSet)(const void*, const char*, int, void**) = NULL;
static int (*pFcCharSetHasChar)(const void*, uint32_t) = NULL;
static int (*pFcConfigSubstitute)(void*, void*, int) = NULL;
static void (*pFcDefaultSubstitute)(void*) = NULL;
static void* (*pFcFontMatch)(void*, void*, int*) = NULL;
static int (*pFcPatternGetString)(const void*, const char*, int, unsigned char**) = NULL;
static void (*pFcPatternDestroy)(void*) = NULL;

static int _spec_fc_ensure_locked(void) {
    if (_spec_fc_so) return 1;
    if (_spec_fc_init_attempted) return 0;
    _spec_fc_init_attempted = 1;
    _spec_fc_so = dlopen("libfontconfig.so.1", RTLD_LAZY | RTLD_LOCAL);
    if (!_spec_fc_so) return 0;
    pFcInit = (int (*)(void))dlsym(_spec_fc_so, "FcInit");
    pFcPatternCreate = (void* (*)(void))dlsym(_spec_fc_so, "FcPatternCreate");
    pFcCharSetCreate = (void* (*)(void))dlsym(_spec_fc_so, "FcCharSetCreate");
    pFcCharSetAddChar = (int (*)(void*, uint32_t))dlsym(_spec_fc_so, "FcCharSetAddChar");
    pFcCharSetDestroy = (void (*)(void*))dlsym(_spec_fc_so, "FcCharSetDestroy");
    pFcPatternAddCharSet = (int (*)(void*, const char*, void*))dlsym(_spec_fc_so, "FcPatternAddCharSet");
    pFcPatternGetCharSet = (int (*)(const void*, const char*, int, void**))dlsym(_spec_fc_so, "FcPatternGetCharSet");
    pFcCharSetHasChar = (int (*)(const void*, uint32_t))dlsym(_spec_fc_so, "FcCharSetHasChar");
    pFcConfigSubstitute = (int (*)(void*, void*, int))dlsym(_spec_fc_so, "FcConfigSubstitute");
    pFcDefaultSubstitute = (void (*)(void*))dlsym(_spec_fc_so, "FcDefaultSubstitute");
    pFcFontMatch = (void* (*)(void*, void*, int*))dlsym(_spec_fc_so, "FcFontMatch");
    pFcPatternGetString = (int (*)(const void*, const char*, int, unsigned char**))dlsym(_spec_fc_so, "FcPatternGetString");
    pFcPatternDestroy = (void (*)(void*))dlsym(_spec_fc_so, "FcPatternDestroy");
    if (!pFcInit || !pFcPatternCreate || !pFcCharSetCreate || !pFcCharSetAddChar ||
        !pFcCharSetDestroy || !pFcPatternAddCharSet || !pFcPatternGetCharSet ||
        !pFcCharSetHasChar || !pFcConfigSubstitute || !pFcDefaultSubstitute ||
        !pFcFontMatch || !pFcPatternGetString || !pFcPatternDestroy) {
        dlclose(_spec_fc_so);
        _spec_fc_so = NULL;
        return 0;
    }
    pFcInit();
    return 1;
}

long long spec_pal_font_find_path(long long mono, long long bold, long long italic, long long out_buf, long long out_cap) {
    (void)italic;
    if (mono >= 0 || !out_buf || out_cap <= 1 || bold <= 0) return 0;
    uint32_t cp = (uint32_t)bold;
    long long written = 0;
    pthread_mutex_lock(&_spec_fc_mutex);
    if (_spec_fc_ensure_locked()) {
        void* cs = pFcCharSetCreate();
        void* pat = pFcPatternCreate();
        if (cs && pat) {
            pFcCharSetAddChar(cs, cp);
            pFcPatternAddCharSet(pat, "charset", cs);
            pFcConfigSubstitute(NULL, pat, 0);
            pFcDefaultSubstitute(pat);
            int res = 0;
            void* match = pFcFontMatch(NULL, pat, &res);
            if (match) {
                void* match_cs = NULL;
                unsigned char* file = NULL;
                if (pFcPatternGetCharSet(match, "charset", 0, &match_cs) == 0 && match_cs &&
                    pFcCharSetHasChar(match_cs, cp) &&
                    pFcPatternGetString(match, "file", 0, &file) == 0 && file) {
                    size_t len = strlen((const char*)file);
                    if (len > (size_t)(out_cap - 1)) len = (size_t)(out_cap - 1);
                    memcpy((char*)(intptr_t)out_buf, file, len);
                    ((char*)(intptr_t)out_buf)[len] = '\0';
                    written = (long long)len;
                }
                pFcPatternDestroy(match);
            }
        }
        if (pat) pFcPatternDestroy(pat);
        if (cs) pFcCharSetDestroy(cs);
    }
    pthread_mutex_unlock(&_spec_fc_mutex);
    return written;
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
#elif defined(__APPLE__)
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
#else
static pthread_mutex_t _spec_fc_mutex = PTHREAD_MUTEX_INITIALIZER;
static void* _spec_fc_so = NULL;
static int _spec_fc_init_attempted = 0;
static int (*pFcInit)(void) = NULL;
static void* (*pFcPatternCreate)(void) = NULL;
static void* (*pFcCharSetCreate)(void) = NULL;
static int (*pFcCharSetAddChar)(void*, uint32_t) = NULL;
static void (*pFcCharSetDestroy)(void*) = NULL;
static int (*pFcPatternAddCharSet)(void*, const char*, void*) = NULL;
static int (*pFcPatternGetCharSet)(const void*, const char*, int, void**) = NULL;
static int (*pFcCharSetHasChar)(const void*, uint32_t) = NULL;
static int (*pFcConfigSubstitute)(void*, void*, int) = NULL;
static void (*pFcDefaultSubstitute)(void*) = NULL;
static void* (*pFcFontMatch)(void*, void*, int*) = NULL;
static int (*pFcPatternGetString)(const void*, const char*, int, unsigned char**) = NULL;
static void (*pFcPatternDestroy)(void*) = NULL;

static int _spec_fc_ensure_locked(void) {
    if (_spec_fc_so) return 1;
    if (_spec_fc_init_attempted) return 0;
    _spec_fc_init_attempted = 1;
    _spec_fc_so = dlopen("libfontconfig.so.1", RTLD_LAZY | RTLD_LOCAL);
    if (!_spec_fc_so) return 0;
    pFcInit = (int (*)(void))dlsym(_spec_fc_so, "FcInit");
    pFcPatternCreate = (void* (*)(void))dlsym(_spec_fc_so, "FcPatternCreate");
    pFcCharSetCreate = (void* (*)(void))dlsym(_spec_fc_so, "FcCharSetCreate");
    pFcCharSetAddChar = (int (*)(void*, uint32_t))dlsym(_spec_fc_so, "FcCharSetAddChar");
    pFcCharSetDestroy = (void (*)(void*))dlsym(_spec_fc_so, "FcCharSetDestroy");
    pFcPatternAddCharSet = (int (*)(void*, const char*, void*))dlsym(_spec_fc_so, "FcPatternAddCharSet");
    pFcPatternGetCharSet = (int (*)(const void*, const char*, int, void**))dlsym(_spec_fc_so, "FcPatternGetCharSet");
    pFcCharSetHasChar = (int (*)(const void*, uint32_t))dlsym(_spec_fc_so, "FcCharSetHasChar");
    pFcConfigSubstitute = (int (*)(void*, void*, int))dlsym(_spec_fc_so, "FcConfigSubstitute");
    pFcDefaultSubstitute = (void (*)(void*))dlsym(_spec_fc_so, "FcDefaultSubstitute");
    pFcFontMatch = (void* (*)(void*, void*, int*))dlsym(_spec_fc_so, "FcFontMatch");
    pFcPatternGetString = (int (*)(const void*, const char*, int, unsigned char**))dlsym(_spec_fc_so, "FcPatternGetString");
    pFcPatternDestroy = (void (*)(void*))dlsym(_spec_fc_so, "FcPatternDestroy");
    if (!pFcInit || !pFcPatternCreate || !pFcCharSetCreate || !pFcCharSetAddChar ||
        !pFcCharSetDestroy || !pFcPatternAddCharSet || !pFcPatternGetCharSet ||
        !pFcCharSetHasChar || !pFcConfigSubstitute || !pFcDefaultSubstitute ||
        !pFcFontMatch || !pFcPatternGetString || !pFcPatternDestroy) {
        dlclose(_spec_fc_so);
        _spec_fc_so = NULL;
        return 0;
    }
    pFcInit();
    return 1;
}

long long spec_pal_font_find_path(long long mono, long long bold, long long italic, long long out_buf, long long out_cap) {
    (void)italic;
    if (mono >= 0 || !out_buf || out_cap <= 1 || bold <= 0) return 0;
    uint32_t cp = (uint32_t)bold;
    long long written = 0;
    pthread_mutex_lock(&_spec_fc_mutex);
    if (_spec_fc_ensure_locked()) {
        void* cs = pFcCharSetCreate();
        void* pat = pFcPatternCreate();
        if (cs && pat) {
            pFcCharSetAddChar(cs, cp);
            pFcPatternAddCharSet(pat, "charset", cs);
            pFcConfigSubstitute(NULL, pat, 0);
            pFcDefaultSubstitute(pat);
            int res = 0;
            void* match = pFcFontMatch(NULL, pat, &res);
            if (match) {
                void* match_cs = NULL;
                unsigned char* file = NULL;
                if (pFcPatternGetCharSet(match, "charset", 0, &match_cs) == 0 && match_cs &&
                    pFcCharSetHasChar(match_cs, cp) &&
                    pFcPatternGetString(match, "file", 0, &file) == 0 && file) {
                    size_t len = strlen((const char*)file);
                    if (len > (size_t)(out_cap - 1)) len = (size_t)(out_cap - 1);
                    memcpy((char*)(intptr_t)out_buf, file, len);
                    ((char*)(intptr_t)out_buf)[len] = '\0';
                    written = (long long)len;
                }
                pFcPatternDestroy(match);
            }
        }
        if (pat) pFcPatternDestroy(pat);
        if (cs) pFcCharSetDestroy(cs);
    }
    pthread_mutex_unlock(&_spec_fc_mutex);
    return written;
}
long long spec_pal_font_default_path(long long out_buf, long long out_cap) {
    (void)out_buf; (void)out_cap;
    return 0;
}
#endif

#else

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

#else

long long spec_pal_font_init_memory(long long data_ptr, long long data_len) {
    (void)data_ptr; (void)data_len;
    _spec_set_font_error("stb_truetype.h not available at compile time");
    return -1;
}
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

#endif
