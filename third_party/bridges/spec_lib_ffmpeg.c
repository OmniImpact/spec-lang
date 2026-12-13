#include <stdio.h>
#include <string.h>

#if defined(_WIN32)
#include <windows.h>
#else
#include <dlfcn.h>
#endif

typedef const char* (*SpecMediaCodecsFn)(const char* kind);
typedef int (*SpecMediaSupportsFn)(const char* path);
typedef int (*SpecMediaDecodeImageFn)(const char* path, unsigned char** out_argb, int* out_w, int* out_h);
typedef void (*SpecMediaFreeFn)(void* ptr);
typedef void* (*SpecMediaStreamOpenFn)(const char* path, int* out_has_audio, int* out_has_video, int* out_sample_rate, int* out_channels, int* out_w, int* out_h, long long* out_duration_ms);
typedef int (*SpecMediaStreamSeekFn)(void* handle, long long pos_ms);
typedef int (*SpecMediaStreamReadAudioFn)(void* handle, unsigned char* out_pcm, int max_bytes, long long* out_pts_ms);
typedef int (*SpecMediaStreamReadVideoFn)(void* handle, unsigned char* out_argb, int dst_w, int dst_h, long long* out_pts_ms);
typedef void (*SpecMediaStreamCloseFn)(void* handle);

extern void spec_media_register_backend_v2(
    const char* name, SpecMediaCodecsFn codecs_fn, SpecMediaSupportsFn supports_fn,
    SpecMediaDecodeImageFn decode_image_fn, SpecMediaFreeFn free_fn,
    SpecMediaStreamOpenFn stream_open_fn, SpecMediaStreamSeekFn stream_seek_fn,
    SpecMediaStreamReadAudioFn stream_read_audio_fn, SpecMediaStreamReadVideoFn stream_read_video_fn,
    SpecMediaStreamCloseFn stream_close_fn
);
extern const char* spec_media_get_libs_dir(void);

static SpecMediaCodecsFn _fn_codecs = NULL;
static SpecMediaSupportsFn _fn_supports = NULL;
static SpecMediaDecodeImageFn _fn_decode_image = NULL;
static SpecMediaFreeFn _fn_free = NULL;
static SpecMediaStreamOpenFn _fn_stream_open = NULL;
static SpecMediaStreamSeekFn _fn_stream_seek = NULL;
static SpecMediaStreamReadAudioFn _fn_stream_read_audio = NULL;
static SpecMediaStreamReadVideoFn _fn_stream_read_video = NULL;
static SpecMediaStreamCloseFn _fn_stream_close = NULL;
static int _shim_tried = 0;

static void _ensure_shim_loaded(void) {
    if (_shim_tried) return;
    _shim_tried = 1;
    const char* dir = spec_media_get_libs_dir();
    if (!dir || !*dir) return;

    char path[1280];
#if defined(_WIN32)
    snprintf(path, sizeof(path), "%s\\spec_ffmpeg_shim.dll", dir);
    SetDllDirectoryA(dir);
    HMODULE h = LoadLibraryA(path);
    if (h) {
        _fn_codecs = (SpecMediaCodecsFn)GetProcAddress(h, "spec_ffmpeg_list_codecs");
        _fn_supports = (SpecMediaSupportsFn)GetProcAddress(h, "spec_ffmpeg_supports_file");
        _fn_decode_image = (SpecMediaDecodeImageFn)GetProcAddress(h, "spec_ffmpeg_decode_image");
        _fn_free = (SpecMediaFreeFn)GetProcAddress(h, "spec_ffmpeg_free");
        _fn_stream_open = (SpecMediaStreamOpenFn)GetProcAddress(h, "spec_ffmpeg_stream_open");
        _fn_stream_seek = (SpecMediaStreamSeekFn)GetProcAddress(h, "spec_ffmpeg_stream_seek");
        _fn_stream_read_audio = (SpecMediaStreamReadAudioFn)GetProcAddress(h, "spec_ffmpeg_stream_read_audio");
        _fn_stream_read_video = (SpecMediaStreamReadVideoFn)GetProcAddress(h, "spec_ffmpeg_stream_read_video");
        _fn_stream_close = (SpecMediaStreamCloseFn)GetProcAddress(h, "spec_ffmpeg_stream_close");
    }
#elif defined(__APPLE__)
    static const char* const deps[] = {
        "libavutil.dylib", "libswresample.dylib", "libswscale.dylib", "libavcodec.dylib", "libavformat.dylib"
    };
    for (int i = 0; i < 5; i++) {
        snprintf(path, sizeof(path), "%s/%s", dir, deps[i]);
        dlopen(path, RTLD_NOW | RTLD_GLOBAL);
    }
    snprintf(path, sizeof(path), "%s/libspec_ffmpeg_shim.dylib", dir);
    void* h = dlopen(path, RTLD_NOW | RTLD_LOCAL);
    if (h) {
        _fn_codecs = (SpecMediaCodecsFn)dlsym(h, "spec_ffmpeg_list_codecs");
        _fn_supports = (SpecMediaSupportsFn)dlsym(h, "spec_ffmpeg_supports_file");
        _fn_decode_image = (SpecMediaDecodeImageFn)dlsym(h, "spec_ffmpeg_decode_image");
        _fn_free = (SpecMediaFreeFn)dlsym(h, "spec_ffmpeg_free");
        _fn_stream_open = (SpecMediaStreamOpenFn)dlsym(h, "spec_ffmpeg_stream_open");
        _fn_stream_seek = (SpecMediaStreamSeekFn)dlsym(h, "spec_ffmpeg_stream_seek");
        _fn_stream_read_audio = (SpecMediaStreamReadAudioFn)dlsym(h, "spec_ffmpeg_stream_read_audio");
        _fn_stream_read_video = (SpecMediaStreamReadVideoFn)dlsym(h, "spec_ffmpeg_stream_read_video");
        _fn_stream_close = (SpecMediaStreamCloseFn)dlsym(h, "spec_ffmpeg_stream_close");
    }
#else
    static const char* const deps[] = {
        "libavutil.so", "libswresample.so", "libswscale.so", "libavcodec.so", "libavformat.so"
    };
    for (int i = 0; i < 5; i++) {
        snprintf(path, sizeof(path), "%s/%s", dir, deps[i]);
        dlopen(path, RTLD_NOW | RTLD_GLOBAL);
    }
    snprintf(path, sizeof(path), "%s/libspec_ffmpeg_shim.so", dir);
    void* h = dlopen(path, RTLD_NOW | RTLD_LOCAL);
    if (h) {
        _fn_codecs = (SpecMediaCodecsFn)dlsym(h, "spec_ffmpeg_list_codecs");
        _fn_supports = (SpecMediaSupportsFn)dlsym(h, "spec_ffmpeg_supports_file");
        _fn_decode_image = (SpecMediaDecodeImageFn)dlsym(h, "spec_ffmpeg_decode_image");
        _fn_free = (SpecMediaFreeFn)dlsym(h, "spec_ffmpeg_free");
        _fn_stream_open = (SpecMediaStreamOpenFn)dlsym(h, "spec_ffmpeg_stream_open");
        _fn_stream_seek = (SpecMediaStreamSeekFn)dlsym(h, "spec_ffmpeg_stream_seek");
        _fn_stream_read_audio = (SpecMediaStreamReadAudioFn)dlsym(h, "spec_ffmpeg_stream_read_audio");
        _fn_stream_read_video = (SpecMediaStreamReadVideoFn)dlsym(h, "spec_ffmpeg_stream_read_video");
        _fn_stream_close = (SpecMediaStreamCloseFn)dlsym(h, "spec_ffmpeg_stream_close");
    }
#endif
}

static const char* _spec_ffmpeg_codecs(const char* kind) {
    _ensure_shim_loaded();
    return _fn_codecs ? _fn_codecs(kind) : "";
}

static int _spec_ffmpeg_supports(const char* path) {
    _ensure_shim_loaded();
    return _fn_supports ? _fn_supports(path) : 0;
}

static int _spec_ffmpeg_decode_image(const char* path, unsigned char** out_argb, int* out_w, int* out_h) {
    _ensure_shim_loaded();
    return _fn_decode_image ? _fn_decode_image(path, out_argb, out_w, out_h) : 0;
}

static void _spec_ffmpeg_free(void* ptr) {
    if (_fn_free) _fn_free(ptr);
}

static void* _spec_ffmpeg_stream_open(
    const char* path, int* out_has_a, int* out_has_v, int* out_sr, int* out_ch, int* out_w, int* out_h, long long* out_dur
) {
    _ensure_shim_loaded();
    return _fn_stream_open ? _fn_stream_open(path, out_has_a, out_has_v, out_sr, out_ch, out_w, out_h, out_dur) : NULL;
}

static int _spec_ffmpeg_stream_seek(void* h, long long pos_ms) {
    return _fn_stream_seek ? _fn_stream_seek(h, pos_ms) : 0;
}

static int _spec_ffmpeg_stream_read_audio(void* h, unsigned char* out_pcm, int max_bytes, long long* out_pts) {
    return _fn_stream_read_audio ? _fn_stream_read_audio(h, out_pcm, max_bytes, out_pts) : -1;
}

static int _spec_ffmpeg_stream_read_video(void* h, unsigned char* out_argb, int w, int h_px, long long* out_pts) {
    return _fn_stream_read_video ? _fn_stream_read_video(h, out_argb, w, h_px, out_pts) : -1;
}

static void _spec_ffmpeg_stream_close(void* h) {
    if (_fn_stream_close) _fn_stream_close(h);
}

__attribute__((constructor, used))
static void _spec_ffmpeg_init(void) {
    spec_media_register_backend_v2(
        "ffmpeg", _spec_ffmpeg_codecs, _spec_ffmpeg_supports,
        _spec_ffmpeg_decode_image, _spec_ffmpeg_free,
        _spec_ffmpeg_stream_open, _spec_ffmpeg_stream_seek,
        _spec_ffmpeg_stream_read_audio, _spec_ffmpeg_stream_read_video, _spec_ffmpeg_stream_close
    );
}
