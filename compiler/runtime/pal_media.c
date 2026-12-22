/* Opt-in C media bridge registration floor (macOS legacy path;
 * Linux/Windows use pure-Spec `pluginlib/` backends registered in `base:media:MediaRegistry`). */
#if !defined(__linux__) && !defined(_WIN32)
typedef struct {
    const char* name;
    void* codecs_fn;
    void* supports_fn;
    void* decode_image_fn;
    void* free_fn;
    void* stream_open_fn;
    void* stream_seek_fn;
    void* stream_read_audio_fn;
    void* stream_read_video_fn;
    void* stream_close_fn;
} SpecMediaBackend;

static SpecMediaBackend _spec_media_backends[16];
static int _spec_media_backend_count = 0;
static char _spec_media_libs_dir[1024] = {0};

void spec_media_register_backend_v2(
    const char* name,
    void* codecs_fn,
    void* supports_fn,
    void* decode_image_fn,
    void* free_fn,
    void* stream_open_fn,
    void* stream_seek_fn,
    void* stream_read_audio_fn,
    void* stream_read_video_fn,
    void* stream_close_fn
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

void spec_media_register_backend(const char* name, void* codecs_fn) {
    spec_media_register_backend_v2(name, codecs_fn, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL);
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

long long spec_pal_media_backends_ptr(void) {
    return (long long)(intptr_t)_spec_media_backends;
}

long long spec_pal_media_backend_count(void) {
    return (long long)_spec_media_backend_count;
}
#else
long long spec_pal_media_set_libs_dir(long long dir_ptr) {
    (void)dir_ptr;
    return 0;
}

long long spec_pal_media_backends_ptr(void) {
    return 0;
}

long long spec_pal_media_backend_count(void) {
    return 0;
}
#endif
