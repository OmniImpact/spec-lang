#include <stdint.h>
#include <string.h>

#define STB_IMAGE_IMPLEMENTATION
#define STBI_NO_SIMD
#include "stb_image.h"

#define STB_IMAGE_WRITE_IMPLEMENTATION
#include "stb_image_write.h"

typedef const char* (*SpecMediaCodecsFn)(const char* kind);
typedef int (*SpecMediaSupportsFn)(const char* path);
typedef int (*SpecMediaDecodeImageFn)(const char* path, unsigned char** out_argb, int* out_w, int* out_h);
typedef void (*SpecMediaFreeFn)(void* ptr);

extern void spec_media_register_backend_v2(
    const char* name, SpecMediaCodecsFn codecs_fn, SpecMediaSupportsFn supports_fn,
    SpecMediaDecodeImageFn decode_image_fn, SpecMediaFreeFn free_fn,
    void* stream_open_fn, void* stream_seek_fn, void* stream_read_audio_fn,
    void* stream_read_video_fn, void* stream_close_fn
);

static const char* _spec_stb_image_codecs(const char* kind) {
    if (!kind) return "";
    if (strcmp(kind, "image") == 0) {
        return "jpeg\npng\ngif\nbmp\ntga\npsd\nhdr\npic\npnm";
    }
    return "";
}

static int _spec_stb_supports_file(const char* path) {
    if (!path || !*path) return 0;
    int w = 0, h = 0, comp = 0;
    return stbi_info(path, &w, &h, &comp) ? 1 : 0;
}

static int _spec_stb_decode_image(const char* path, unsigned char** out_argb, int* out_w, int* out_h) {
    if (!path || !out_argb || !out_w || !out_h) return 0;
    int w = 0, h = 0, comp = 0;
    unsigned char* rgba = stbi_load(path, &w, &h, &comp, 4);
    if (!rgba || w <= 0 || h <= 0) {
        if (rgba) stbi_image_free(rgba);
        return 0;
    }
    size_t count = (size_t)w * (size_t)h;
    uint32_t* px = (uint32_t*)rgba;
    for (size_t i = 0; i < count; i++) {
        size_t o = i * 4;
        uint32_t r = rgba[o + 0];
        uint32_t g = rgba[o + 1];
        uint32_t b = rgba[o + 2];
        uint32_t a = rgba[o + 3];
        px[i] = (a << 24) | (r << 16) | (g << 8) | b;
    }
    *out_argb = rgba;
    *out_w = w;
    *out_h = h;
    return 1;
}

static void _spec_stb_free(void* ptr) {
    if (ptr) stbi_image_free(ptr);
}

__attribute__((constructor, used))
static void _spec_stb_image_init(void) {
    spec_media_register_backend_v2(
        "stb_image", _spec_stb_image_codecs, _spec_stb_supports_file,
        _spec_stb_decode_image, _spec_stb_free,
        NULL, NULL, NULL, NULL, NULL
    );
}
