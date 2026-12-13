typedef const char* (*SpecMediaCodecsFn)(const char* kind);
typedef int (*SpecMediaSupportsFn)(const char* path);
typedef int (*SpecMediaDecodeImageFn)(const char* path, unsigned char** out_argb, int* out_w, int* out_h);
typedef void (*SpecMediaFreeFn)(void* ptr);
typedef void* (*SpecMediaStreamOpenFn)(const char* path, int* out_has_audio, int* out_has_video, int* out_sample_rate, int* out_channels, int* out_w, int* out_h, long long* out_duration_ms);
typedef int (*SpecMediaStreamSeekFn)(void* handle, long long pos_ms);
typedef int (*SpecMediaStreamReadAudioFn)(void* handle, unsigned char* out_pcm, int max_bytes, long long* out_pts_ms);
typedef int (*SpecMediaStreamReadVideoFn)(void* handle, unsigned char* out_argb, int dst_w, int dst_h, long long* out_pts_ms);
typedef void (*SpecMediaStreamCloseFn)(void* handle);

typedef struct {
    const char* name;
    SpecMediaCodecsFn codecs_fn;
    SpecMediaSupportsFn supports_fn;
    SpecMediaDecodeImageFn decode_image_fn;
    SpecMediaFreeFn free_fn;
    SpecMediaStreamOpenFn stream_open_fn;
    SpecMediaStreamSeekFn stream_seek_fn;
    SpecMediaStreamReadAudioFn stream_read_audio_fn;
    SpecMediaStreamReadVideoFn stream_read_video_fn;
    SpecMediaStreamCloseFn stream_close_fn;
} SpecMediaBackend;

static SpecMediaBackend _spec_media_backends[16];
static int _spec_media_backend_count = 0;
static char _spec_media_libs_dir[1024] = {0};

void spec_media_register_backend_v2(
    const char* name,
    SpecMediaCodecsFn codecs_fn,
    SpecMediaSupportsFn supports_fn,
    SpecMediaDecodeImageFn decode_image_fn,
    SpecMediaFreeFn free_fn,
    SpecMediaStreamOpenFn stream_open_fn,
    SpecMediaStreamSeekFn stream_seek_fn,
    SpecMediaStreamReadAudioFn stream_read_audio_fn,
    SpecMediaStreamReadVideoFn stream_read_video_fn,
    SpecMediaStreamCloseFn stream_close_fn
) {
    if (!name || !codecs_fn || _spec_media_backend_count >= 16) return;
    for (int i = 0; i < _spec_media_backend_count; i++) {
        if (strcmp(_spec_media_backends[i].name, name) == 0) return;
    }
    SpecMediaBackend* b = &_spec_media_backends[_spec_media_backend_count++];
    b->name = name;
    b->codecs_fn = codecs_fn;
    b->supports_fn = supports_fn;
    b->decode_image_fn = decode_image_fn;
    b->free_fn = free_fn;
    b->stream_open_fn = stream_open_fn;
    b->stream_seek_fn = stream_seek_fn;
    b->stream_read_audio_fn = stream_read_audio_fn;
    b->stream_read_video_fn = stream_read_video_fn;
    b->stream_close_fn = stream_close_fn;
}

void spec_media_register_backend(const char* name, SpecMediaCodecsFn codecs_fn) {
    spec_media_register_backend_v2(name, codecs_fn, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL);
}

static SpecMediaBackend* _spec_media_find(const char* lib) {
    if (!lib) return NULL;
    for (int i = 0; i < _spec_media_backend_count; i++) {
        if (strcmp(_spec_media_backends[i].name, lib) == 0) return &_spec_media_backends[i];
    }
    return NULL;
}

const char* spec_media_get_libs_dir(void) {
    return _spec_media_libs_dir;
}

long long spec_pal_media_set_libs_dir(long long dir_ptr) {
    if (dir_ptr) {
        snprintf(_spec_media_libs_dir, sizeof(_spec_media_libs_dir), "%s", (const char*)(intptr_t)dir_ptr);
    }
    return 0;
}

long long spec_pal_media_loaded_libs(long long out_buf, long long out_cap) {
    if (!out_buf || out_cap <= 1) return 0;
    char* dst = (char*)(intptr_t)out_buf;
    long long pos = 0;
    for (int i = 0; i < _spec_media_backend_count; i++) {
        const char* nm = _spec_media_backends[i].name;
        size_t len = strlen(nm);
        if (pos + (long long)len + 2 >= out_cap) break;
        if (pos > 0) dst[pos++] = '\n';
        memcpy(dst + pos, nm, len);
        pos += (long long)len;
    }
    dst[pos] = '\0';
    return pos;
}

long long spec_pal_media_codecs(long long lib_ptr, long long kind_ptr, long long out_buf, long long out_cap) {
    if (!lib_ptr || !kind_ptr || !out_buf || out_cap <= 1) return 0;
    SpecMediaBackend* b = _spec_media_find((const char*)(intptr_t)lib_ptr);
    if (!b || !b->codecs_fn) return 0;
    const char* res = b->codecs_fn((const char*)(intptr_t)kind_ptr);
    if (!res) return 0;
    size_t len = strlen(res);
    if ((long long)len >= out_cap) len = (size_t)(out_cap - 1);
    memcpy((char*)(intptr_t)out_buf, res, len);
    ((char*)(intptr_t)out_buf)[len] = '\0';
    return (long long)len;
}

long long spec_pal_media_supports_file(long long lib_ptr, long long path_ptr) {
    if (!lib_ptr || !path_ptr) return 0;
    SpecMediaBackend* b = _spec_media_find((const char*)(intptr_t)lib_ptr);
    if (!b || !b->supports_fn) return 0;
    return (long long)b->supports_fn((const char*)(intptr_t)path_ptr);
}

long long spec_pal_media_decode_image(long long lib_ptr, long long path_ptr, long long out_meta_i64_ptr) {
    if (!lib_ptr || !path_ptr || !out_meta_i64_ptr) return 0;
    SpecMediaBackend* b = _spec_media_find((const char*)(intptr_t)lib_ptr);
    if (!b || !b->decode_image_fn) return 0;
    unsigned char* argb = NULL;
    int w = 0, h = 0;
    if (!b->decode_image_fn((const char*)(intptr_t)path_ptr, &argb, &w, &h) || !argb || w <= 0 || h <= 0) {
        return 0;
    }
    long long* meta = (long long*)(intptr_t)out_meta_i64_ptr;
    meta[0] = (long long)(intptr_t)argb;
    meta[1] = (long long)w;
    meta[2] = (long long)h;
    return 1;
}

long long spec_pal_media_free(long long lib_ptr, long long ptr) {
    if (!ptr) return 0;
    SpecMediaBackend* b = _spec_media_find((const char*)(intptr_t)lib_ptr);
    if (b && b->free_fn) b->free_fn((void*)(intptr_t)ptr);
    else free((void*)(intptr_t)ptr);
    return 0;
}

long long spec_pal_media_stream_open(long long lib_ptr, long long path_ptr, long long out_meta_i64_ptr) {
    if (!lib_ptr || !path_ptr || !out_meta_i64_ptr) return 0;
    SpecMediaBackend* b = _spec_media_find((const char*)(intptr_t)lib_ptr);
    if (!b || !b->stream_open_fn) return 0;
    int has_a = 0, has_v = 0, sr = 0, ch = 0, w = 0, h = 0;
    long long dur = 0;
    void* handle = b->stream_open_fn((const char*)(intptr_t)path_ptr, &has_a, &has_v, &sr, &ch, &w, &h, &dur);
    if (!handle) return 0;
    long long* meta = (long long*)(intptr_t)out_meta_i64_ptr;
    meta[0] = (long long)has_a;
    meta[1] = (long long)has_v;
    meta[2] = (long long)sr;
    meta[3] = (long long)ch;
    meta[4] = (long long)w;
    meta[5] = (long long)h;
    meta[6] = dur;
    return (long long)(intptr_t)handle;
}

long long spec_pal_media_stream_seek(long long lib_ptr, long long handle, long long pos_ms) {
    if (!lib_ptr || !handle) return 0;
    SpecMediaBackend* b = _spec_media_find((const char*)(intptr_t)lib_ptr);
    if (!b || !b->stream_seek_fn) return 0;
    return (long long)b->stream_seek_fn((void*)(intptr_t)handle, pos_ms);
}

long long spec_pal_media_stream_read_audio(long long lib_ptr, long long handle, long long out_pcm_ptr, long long max_bytes, long long out_pts_ptr) {
    if (!lib_ptr || !handle || !out_pcm_ptr || max_bytes <= 0) return -1;
    SpecMediaBackend* b = _spec_media_find((const char*)(intptr_t)lib_ptr);
    if (!b || !b->stream_read_audio_fn) return -1;
    long long pts = 0;
    int n = b->stream_read_audio_fn((void*)(intptr_t)handle, (unsigned char*)(intptr_t)out_pcm_ptr, (int)max_bytes, &pts);
    if (out_pts_ptr) *(long long*)(intptr_t)out_pts_ptr = pts;
    return (long long)n;
}

long long spec_pal_media_stream_read_video(long long lib_ptr, long long handle, long long out_argb_ptr, long long dst_w, long long dst_h, long long out_pts_ptr) {
    if (!lib_ptr || !handle || !out_argb_ptr || dst_w <= 0 || dst_h <= 0) return -1;
    SpecMediaBackend* b = _spec_media_find((const char*)(intptr_t)lib_ptr);
    if (!b || !b->stream_read_video_fn) return -1;
    long long pts = 0;
    int ok = b->stream_read_video_fn((void*)(intptr_t)handle, (unsigned char*)(intptr_t)out_argb_ptr, (int)dst_w, (int)dst_h, &pts);
    if (out_pts_ptr) *(long long*)(intptr_t)out_pts_ptr = pts;
    return (long long)ok;
}

long long spec_pal_media_stream_close(long long lib_ptr, long long handle) {
    if (!lib_ptr || !handle) return 0;
    SpecMediaBackend* b = _spec_media_find((const char*)(intptr_t)lib_ptr);
    if (b && b->stream_close_fn) b->stream_close_fn((void*)(intptr_t)handle);
    return 0;
}
