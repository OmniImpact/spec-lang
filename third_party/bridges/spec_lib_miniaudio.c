#include <stdlib.h>
#include <string.h>

#define STB_VORBIS_HEADER_ONLY
#include "stb_vorbis.c"

#define MA_NO_DEVICE_IO
#define MINIAUDIO_IMPLEMENTATION
#include "miniaudio.h"

#undef STB_VORBIS_HEADER_ONLY
#include "stb_vorbis.c"

typedef const char* (*SpecMediaCodecsFn)(const char* kind);
typedef int (*SpecMediaSupportsFn)(const char* path);
typedef void* (*SpecMediaStreamOpenFn)(const char* path, int* out_has_audio, int* out_has_video, int* out_sample_rate, int* out_channels, int* out_w, int* out_h, long long* out_duration_ms);
typedef int (*SpecMediaStreamSeekFn)(void* handle, long long pos_ms);
typedef int (*SpecMediaStreamReadAudioFn)(void* handle, unsigned char* out_pcm, int max_bytes, long long* out_pts_ms);
typedef void (*SpecMediaStreamCloseFn)(void* handle);

extern void spec_media_register_backend_v2(
    const char* name, SpecMediaCodecsFn codecs_fn, SpecMediaSupportsFn supports_fn,
    void* decode_image_fn, void* free_fn,
    SpecMediaStreamOpenFn stream_open_fn, SpecMediaStreamSeekFn stream_seek_fn,
    SpecMediaStreamReadAudioFn stream_read_audio_fn, void* stream_read_video_fn,
    SpecMediaStreamCloseFn stream_close_fn
);

typedef struct {
    ma_decoder dec;
    int sample_rate;
    int channels;
    long long cursor_frames;
} SpecMiniAudioStream;

static const char* _spec_miniaudio_codecs(const char* kind) {
    if (!kind) return "";
    if (strcmp(kind, "audio") == 0) {
        return "wav\nmp3\nflac\nogg";
    }
    return "";
}

static int _spec_ma_supports_file(const char* path) {
    if (!path || !*path) return 0;
    ma_decoder dec;
    ma_decoder_config cfg = ma_decoder_config_init(ma_format_s16, 2, 0);
    if (ma_decoder_init_file(path, &cfg, &dec) == MA_SUCCESS) {
        ma_decoder_uninit(&dec);
        return 2;
    }
    return 0;
}

static void* _spec_ma_stream_open(
    const char* path, int* out_has_audio, int* out_has_video,
    int* out_sample_rate, int* out_channels, int* out_w, int* out_h, long long* out_duration_ms
) {
    if (!path) return NULL;
    SpecMiniAudioStream* s = (SpecMiniAudioStream*)calloc(1, sizeof(SpecMiniAudioStream));
    if (!s) return NULL;
    ma_decoder_config cfg = ma_decoder_config_init(ma_format_s16, 2, 0);
    if (ma_decoder_init_file(path, &cfg, &s->dec) != MA_SUCCESS) {
        free(s);
        return NULL;
    }
    s->sample_rate = (int)s->dec.outputSampleRate;
    s->channels = (int)s->dec.outputChannels;
    if (s->sample_rate <= 0) s->sample_rate = 44100;
    if (s->channels <= 0) s->channels = 2;

    ma_uint64 total_frames = 0;
    long long dur_ms = 0;
    if (ma_decoder_get_length_in_pcm_frames(&s->dec, &total_frames) == MA_SUCCESS && total_frames > 0) {
        dur_ms = (long long)((total_frames * 1000ULL) / (ma_uint64)s->sample_rate);
    }

    if (out_has_audio) *out_has_audio = 1;
    if (out_has_video) *out_has_video = 0;
    if (out_sample_rate) *out_sample_rate = s->sample_rate;
    if (out_channels) *out_channels = s->channels;
    if (out_w) *out_w = 0;
    if (out_h) *out_h = 0;
    if (out_duration_ms) *out_duration_ms = dur_ms;
    return s;
}

static int _spec_ma_stream_seek(void* handle, long long pos_ms) {
    SpecMiniAudioStream* s = (SpecMiniAudioStream*)handle;
    if (!s) return 0;
    if (pos_ms < 0) pos_ms = 0;
    ma_uint64 target = ((ma_uint64)pos_ms * (ma_uint64)s->sample_rate) / 1000ULL;
    if (ma_decoder_seek_to_pcm_frame(&s->dec, target) == MA_SUCCESS) {
        s->cursor_frames = (long long)target;
        return 1;
    }
    return 0;
}

static int _spec_ma_stream_read_audio(void* handle, unsigned char* out_pcm, int max_bytes, long long* out_pts_ms) {
    SpecMiniAudioStream* s = (SpecMiniAudioStream*)handle;
    if (!s || !out_pcm || max_bytes <= 0) return -1;
    int bpf = s->channels * 2;
    if (bpf <= 0) bpf = 4;
    ma_uint64 frames_req = (ma_uint64)(max_bytes / bpf);
    if (frames_req == 0) return 0;
    ma_uint64 frames_read = 0;
    ma_result res = ma_decoder_read_pcm_frames(&s->dec, out_pcm, frames_req, &frames_read);
    if (out_pts_ms) {
        *out_pts_ms = (s->cursor_frames * 1000LL) / (long long)s->sample_rate;
    }
    s->cursor_frames += (long long)frames_read;
    if (frames_read == 0 && res == MA_AT_END) return 0;
    return (int)(frames_read * (ma_uint64)bpf);
}

static void _spec_ma_stream_close(void* handle) {
    SpecMiniAudioStream* s = (SpecMiniAudioStream*)handle;
    if (!s) return;
    ma_decoder_uninit(&s->dec);
    free(s);
}

__attribute__((constructor, used))
static void _spec_miniaudio_init(void) {
    spec_media_register_backend_v2(
        "miniaudio", _spec_miniaudio_codecs, _spec_ma_supports_file,
        NULL, NULL,
        _spec_ma_stream_open, _spec_ma_stream_seek, _spec_ma_stream_read_audio, NULL, _spec_ma_stream_close
    );
}
