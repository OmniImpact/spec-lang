#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <libavcodec/avcodec.h>
#include <libavformat/avformat.h>
#include <libavutil/hwcontext.h>
#include <libavutil/imgutils.h>
#include <libswresample/swresample.h>
#include <libswscale/swscale.h>

#if defined(_WIN32)
#define SPEC_SHIM_EXPORT __declspec(dllexport)
#else
#define SPEC_SHIM_EXPORT __attribute__((visibility("default")))
#endif

static int _is_image_codec(const AVCodec* c) {
    if (!c || !c->name) return 0;
    switch (c->id) {
        case AV_CODEC_ID_PNG:
        case AV_CODEC_ID_MJPEG:
        case AV_CODEC_ID_MJPEGB:
        case AV_CODEC_ID_GIF:
        case AV_CODEC_ID_BMP:
        case AV_CODEC_ID_TIFF:
        case AV_CODEC_ID_WEBP:
        case AV_CODEC_ID_PPM:
        case AV_CODEC_ID_PGM:
        case AV_CODEC_ID_PBM:
        case AV_CODEC_ID_PAM:
        case AV_CODEC_ID_TARGA:
        case AV_CODEC_ID_PSD:
        case AV_CODEC_ID_EXR:
        case AV_CODEC_ID_QOI:
            return 1;
        default:
            return 0;
    }
}

SPEC_SHIM_EXPORT const char* spec_ffmpeg_list_codecs(const char* kind) {
    static char* buf_audio = NULL;
    static char* buf_video = NULL;
    static char* buf_image = NULL;
    if (!kind) return "";

    char** target = NULL;
    int want_audio = 0, want_video = 0, want_image = 0;
    if (strcmp(kind, "audio") == 0) { target = &buf_audio; want_audio = 1; }
    else if (strcmp(kind, "video") == 0) { target = &buf_video; want_video = 1; }
    else if (strcmp(kind, "image") == 0) { target = &buf_image; want_image = 1; }
    else return "";

    if (*target) return *target;

    size_t cap = 4096, len = 0;
    char* out = (char*)malloc(cap);
    if (!out) return "";
    out[0] = '\0';

    void* iter = NULL;
    const AVCodec* codec = NULL;
    while ((codec = av_codec_iterate(&iter)) != NULL) {
        if (!av_codec_is_decoder(codec) || !codec->name) continue;
        int match = 0;
        if (want_audio && codec->type == AVMEDIA_TYPE_AUDIO) match = 1;
        else if (want_image && codec->type == AVMEDIA_TYPE_VIDEO && _is_image_codec(codec)) match = 1;
        else if (want_video && codec->type == AVMEDIA_TYPE_VIDEO && !_is_image_codec(codec)) match = 1;
        if (!match) continue;

        size_t nlen = strlen(codec->name);
        int dup = 0;
        if (len > 0) {
            const char* p = out;
            while (*p) {
                const char* nl = strchr(p, '\n');
                size_t seg = nl ? (size_t)(nl - p) : strlen(p);
                if (seg == nlen && memcmp(p, codec->name, nlen) == 0) { dup = 1; break; }
                p = nl ? nl + 1 : p + seg;
            }
        }
        if (dup) continue;

        if (len + nlen + 2 >= cap) {
            cap *= 2;
            char* nb = (char*)realloc(out, cap);
            if (!nb) break;
            out = nb;
        }
        if (len > 0) out[len++] = '\n';
        memcpy(out + len, codec->name, nlen);
        len += nlen;
        out[len] = '\0';
    }
    *target = out;
    return *target;
}

static int _is_still_image_format(AVFormatContext* fmt, int v_idx, int has_audio) {
    if (!fmt || v_idx < 0) return 0;
    if (has_audio) return 0;
    AVStream* st = fmt->streams[v_idx];
    const char* ifmt = (fmt->iformat && fmt->iformat->name) ? fmt->iformat->name : "";
    if (strstr(ifmt, "image2") || strstr(ifmt, "_pipe")) return 1;
    if ((st->disposition & AV_DISPOSITION_ATTACHED_PIC) != 0) return 1;
    if (fmt->duration <= 0 && st->nb_frames <= 1) return 1;
    return 0;
}

SPEC_SHIM_EXPORT int spec_ffmpeg_supports_file(const char* path) {
    if (!path || !*path) return 0;
    AVFormatContext* fmt = NULL;
    if (avformat_open_input(&fmt, path, NULL, NULL) < 0 || !fmt) return 0;
    if (avformat_find_stream_info(fmt, NULL) < 0) {
        avformat_close_input(&fmt);
        return 0;
    }
    int a_idx = av_find_best_stream(fmt, AVMEDIA_TYPE_AUDIO, -1, -1, NULL, 0);
    int v_idx = av_find_best_stream(fmt, AVMEDIA_TYPE_VIDEO, -1, -1, NULL, 0);
    int mask = 0;
    if (a_idx >= 0) mask |= 2;
    if (v_idx >= 0) {
        if (_is_still_image_format(fmt, v_idx, a_idx >= 0)) mask |= 1;
        else mask |= 4;
    }
    avformat_close_input(&fmt);
    return mask;
}

SPEC_SHIM_EXPORT int spec_ffmpeg_decode_image(const char* path, unsigned char** out_argb, int* out_w, int* out_h) {
    if (!path || !out_argb || !out_w || !out_h) return 0;
    AVFormatContext* fmt = NULL;
    if (avformat_open_input(&fmt, path, NULL, NULL) < 0 || !fmt) return 0;
    if (avformat_find_stream_info(fmt, NULL) < 0) {
        avformat_close_input(&fmt);
        return 0;
    }
    const AVCodec* dec = NULL;
    int v_idx = av_find_best_stream(fmt, AVMEDIA_TYPE_VIDEO, -1, -1, &dec, 0);
    if (v_idx < 0 || !dec) {
        avformat_close_input(&fmt);
        return 0;
    }
    AVCodecContext* ctx = avcodec_alloc_context3(dec);
    if (!ctx || avcodec_parameters_to_context(ctx, fmt->streams[v_idx]->codecpar) < 0 || avcodec_open2(ctx, dec, NULL) < 0) {
        if (ctx) avcodec_free_context(&ctx);
        avformat_close_input(&fmt);
        return 0;
    }

    AVPacket* pkt = av_packet_alloc();
    AVFrame* frm = av_frame_alloc();
    int got = 0;
    while (av_read_frame(fmt, pkt) >= 0) {
        if (pkt->stream_index == v_idx) {
            if (avcodec_send_packet(ctx, pkt) >= 0 && avcodec_receive_frame(ctx, frm) >= 0) {
                got = 1;
                av_packet_unref(pkt);
                break;
            }
        }
        av_packet_unref(pkt);
    }
    if (!got) {
        avcodec_send_packet(ctx, NULL);
        if (avcodec_receive_frame(ctx, frm) >= 0) got = 1;
    }

    int ok = 0;
    if (got && frm->width > 0 && frm->height > 0) {
        int w = frm->width, h = frm->height;
        struct SwsContext* sws = sws_getContext(w, h, (enum AVPixelFormat)frm->format, w, h, AV_PIX_FMT_BGRA, SWS_BILINEAR, NULL, NULL, NULL);
        if (sws) {
            unsigned char* buf = (unsigned char*)malloc((size_t)w * (size_t)h * 4);
            if (buf) {
                uint8_t* dst[4] = { buf, NULL, NULL, NULL };
                int stride[4] = { w * 4, 0, 0, 0 };
                sws_scale(sws, (const uint8_t* const*)frm->data, frm->linesize, 0, h, dst, stride);
                *out_argb = buf;
                *out_w = w;
                *out_h = h;
                ok = 1;
            }
            sws_freeContext(sws);
        }
    }

    av_frame_free(&frm);
    av_packet_free(&pkt);
    avcodec_free_context(&ctx);
    avformat_close_input(&fmt);
    return ok;
}

SPEC_SHIM_EXPORT void spec_ffmpeg_free(void* ptr) {
    if (ptr) free(ptr);
}

typedef struct PktNode {
    AVPacket* pkt;
    struct PktNode* next;
} PktNode;

typedef struct {
    AVFormatContext* fmt;
    int a_idx;
    int v_idx;
    AVCodecContext* a_ctx;
    AVCodecContext* v_ctx;
    SwrContext* swr;
    struct SwsContext* sws;
    int sws_dst_w;
    int sws_dst_h;
    int sws_src_w;
    int sws_src_h;
    enum AVPixelFormat sws_src_fmt;
    enum AVPixelFormat hw_pix_fmt;
    AVBufferRef* hw_device_ctx;
    int sample_rate;
    int channels;
    AVFrame* a_frm;
    AVFrame* v_frm;
    AVFrame* sw_frm;
    AVPacket* tmp_pkt;
    PktNode* a_head;
    PktNode* a_tail;
    PktNode* v_head;
    PktNode* v_tail;
    int eof;
} SpecFfmpegStream;

static void _q_push(PktNode** head, PktNode** tail, AVPacket* src) {
    PktNode* n = (PktNode*)malloc(sizeof(PktNode));
    if (!n) return;
    n->pkt = av_packet_alloc();
    av_packet_move_ref(n->pkt, src);
    n->next = NULL;
    if (*tail) (*tail)->next = n;
    else *head = n;
    *tail = n;
}

static AVPacket* _q_pop(PktNode** head, PktNode** tail) {
    PktNode* n = *head;
    if (!n) return NULL;
    *head = n->next;
    if (!*head) *tail = NULL;
    AVPacket* p = n->pkt;
    free(n);
    return p;
}

static void _q_clear(PktNode** head, PktNode** tail) {
    while (*head) {
        AVPacket* p = _q_pop(head, tail);
        if (p) av_packet_free(&p);
    }
}

static enum AVPixelFormat _get_hw_format(AVCodecContext* ctx, const enum AVPixelFormat* pix_fmts) {
    enum AVPixelFormat wanted = (enum AVPixelFormat)(intptr_t)ctx->opaque;
    const enum AVPixelFormat* p;
    for (p = pix_fmts; *p != AV_PIX_FMT_NONE; p++) {
        if (*p == wanted) return *p;
    }
    return pix_fmts[0];
}

static int _init_hwaccel(
    AVCodecContext* v_ctx, const AVCodec* v_dec,
    enum AVPixelFormat* out_hw_fmt, AVBufferRef** out_hw_dev
) {
    *out_hw_fmt = AV_PIX_FMT_NONE;
    *out_hw_dev = NULL;
    if (!v_ctx || !v_dec) return 0;

#if defined(__APPLE__)
    static const enum AVHWDeviceType candidates[] = {
        AV_HWDEVICE_TYPE_VIDEOTOOLBOX,
        AV_HWDEVICE_TYPE_VULKAN
    };
#elif defined(_WIN32)
    static const enum AVHWDeviceType candidates[] = {
        AV_HWDEVICE_TYPE_D3D11VA,
        AV_HWDEVICE_TYPE_DXVA2,
        AV_HWDEVICE_TYPE_VULKAN
    };
#else
    static const enum AVHWDeviceType candidates[] = {
        AV_HWDEVICE_TYPE_VULKAN,
        AV_HWDEVICE_TYPE_VAAPI,
        AV_HWDEVICE_TYPE_VDPAU
    };
#endif
    int n_cand = (int)(sizeof(candidates) / sizeof(candidates[0]));
    for (int c = 0; c < n_cand; c++) {
        enum AVHWDeviceType hw_type = candidates[c];
        for (int i = 0; ; i++) {
            const AVCodecHWConfig* cfg = avcodec_get_hw_config(v_dec, i);
            if (!cfg) break;
            if ((cfg->methods & AV_CODEC_HW_CONFIG_METHOD_HW_DEVICE_CTX) != 0 && cfg->device_type == hw_type) {
                AVBufferRef* dev = NULL;
                if (av_hwdevice_ctx_create(&dev, hw_type, NULL, NULL, 0) >= 0 && dev) {
                    *out_hw_fmt = cfg->pix_fmt;
                    *out_hw_dev = dev;
                    v_ctx->hw_device_ctx = av_buffer_ref(dev);
                    v_ctx->opaque = (void*)(intptr_t)cfg->pix_fmt;
                    v_ctx->get_format = _get_hw_format;
                    return 1;
                }
            }
        }
    }
    return 0;
}

SPEC_SHIM_EXPORT void* spec_ffmpeg_stream_open(
    const char* path, int* out_has_audio, int* out_has_video,
    int* out_sample_rate, int* out_channels, int* out_w, int* out_h, long long* out_duration_ms
) {
    if (!path) return NULL;
    SpecFfmpegStream* s = (SpecFfmpegStream*)calloc(1, sizeof(SpecFfmpegStream));
    if (!s) return NULL;
    s->a_idx = -1;
    s->v_idx = -1;

    if (avformat_open_input(&s->fmt, path, NULL, NULL) < 0 || !s->fmt) {
        free(s);
        return NULL;
    }
    if (avformat_find_stream_info(s->fmt, NULL) < 0) {
        avformat_close_input(&s->fmt);
        free(s);
        return NULL;
    }

    const AVCodec* a_dec = NULL;
    const AVCodec* v_dec = NULL;
    s->a_idx = av_find_best_stream(s->fmt, AVMEDIA_TYPE_AUDIO, -1, -1, &a_dec, 0);
    s->v_idx = av_find_best_stream(s->fmt, AVMEDIA_TYPE_VIDEO, -1, -1, &v_dec, 0);
    if (s->a_idx < 0 && s->v_idx < 0) {
        avformat_close_input(&s->fmt);
        free(s);
        return NULL;
    }

    if (s->a_idx >= 0 && a_dec) {
        s->a_ctx = avcodec_alloc_context3(a_dec);
        if (s->a_ctx && avcodec_parameters_to_context(s->a_ctx, s->fmt->streams[s->a_idx]->codecpar) >= 0 && avcodec_open2(s->a_ctx, a_dec, NULL) >= 0) {
            s->sample_rate = s->a_ctx->sample_rate > 0 ? s->a_ctx->sample_rate : 44100;
            s->channels = s->a_ctx->ch_layout.nb_channels > 0 ? s->a_ctx->ch_layout.nb_channels : 2;
            AVChannelLayout out_ch;
            av_channel_layout_default(&out_ch, s->channels);
            swr_alloc_set_opts2(&s->swr, &out_ch, AV_SAMPLE_FMT_S16, s->sample_rate, &s->a_ctx->ch_layout, s->a_ctx->sample_fmt, s->a_ctx->sample_rate, 0, NULL);
            if (s->swr) swr_init(s->swr);
        } else {
            if (s->a_ctx) avcodec_free_context(&s->a_ctx);
            s->a_idx = -1;
        }
    } else {
        s->a_idx = -1;
    }

    int vw = 0, vh = 0;
    s->hw_pix_fmt = AV_PIX_FMT_NONE;
    s->sws_src_fmt = AV_PIX_FMT_NONE;
    if (s->v_idx >= 0 && v_dec) {
        s->v_ctx = avcodec_alloc_context3(v_dec);
        int opened = 0;
        if (s->v_ctx && avcodec_parameters_to_context(s->v_ctx, s->fmt->streams[s->v_idx]->codecpar) >= 0) {
            _init_hwaccel(s->v_ctx, v_dec, &s->hw_pix_fmt, &s->hw_device_ctx);
            if (avcodec_open2(s->v_ctx, v_dec, NULL) >= 0) {
                opened = 1;
            } else if (s->hw_device_ctx) {
                avcodec_free_context(&s->v_ctx);
                av_buffer_unref(&s->hw_device_ctx);
                s->hw_pix_fmt = AV_PIX_FMT_NONE;
                s->v_ctx = avcodec_alloc_context3(v_dec);
                if (s->v_ctx && avcodec_parameters_to_context(s->v_ctx, s->fmt->streams[s->v_idx]->codecpar) >= 0 && avcodec_open2(s->v_ctx, v_dec, NULL) >= 0) {
                    opened = 1;
                }
            }
        }
        if (opened) {
            vw = s->v_ctx->width;
            vh = s->v_ctx->height;
        } else {
            if (s->v_ctx) avcodec_free_context(&s->v_ctx);
            if (s->hw_device_ctx) av_buffer_unref(&s->hw_device_ctx);
            s->hw_pix_fmt = AV_PIX_FMT_NONE;
            s->v_idx = -1;
        }
    } else {
        s->v_idx = -1;
    }

    if (s->a_idx < 0 && s->v_idx < 0) {
        avformat_close_input(&s->fmt);
        free(s);
        return NULL;
    }

    s->a_frm = av_frame_alloc();
    s->v_frm = av_frame_alloc();
    s->sw_frm = av_frame_alloc();
    s->tmp_pkt = av_packet_alloc();

    long long dur_ms = (s->fmt->duration > 0) ? (s->fmt->duration / 1000LL) : 0;
    if (out_has_audio) *out_has_audio = (s->a_idx >= 0) ? 1 : 0;
    if (out_has_video) *out_has_video = (s->v_idx >= 0) ? (1 | ((s->hw_device_ctx != NULL && s->hw_pix_fmt != AV_PIX_FMT_NONE) ? 2 : 0)) : 0;
    if (out_sample_rate) *out_sample_rate = s->sample_rate;
    if (out_channels) *out_channels = s->channels;
    if (out_w) *out_w = vw;
    if (out_h) *out_h = vh;
    if (out_duration_ms) *out_duration_ms = dur_ms;
    return s;
}

SPEC_SHIM_EXPORT int spec_ffmpeg_stream_seek(void* handle, long long pos_ms) {
    SpecFfmpegStream* s = (SpecFfmpegStream*)handle;
    if (!s || !s->fmt) return 0;
    if (pos_ms < 0) pos_ms = 0;
    int64_t ts = (int64_t)pos_ms * 1000LL;
    if (av_seek_frame(s->fmt, -1, ts, AVSEEK_FLAG_BACKWARD) < 0) return 0;
    _q_clear(&s->a_head, &s->a_tail);
    _q_clear(&s->v_head, &s->v_tail);
    if (s->a_ctx) avcodec_flush_buffers(s->a_ctx);
    if (s->v_ctx) avcodec_flush_buffers(s->v_ctx);
    s->eof = 0;
    return 1;
}

static long long _frame_pts_ms(AVStream* st, AVFrame* frm) {
    int64_t pts = frm->best_effort_timestamp;
    if (pts == AV_NOPTS_VALUE) return 0;
    return (long long)(av_q2d(st->time_base) * (double)pts * 1000.0);
}

SPEC_SHIM_EXPORT int spec_ffmpeg_stream_read_audio(void* handle, unsigned char* out_pcm, int max_bytes, long long* out_pts_ms) {
    SpecFfmpegStream* s = (SpecFfmpegStream*)handle;
    if (!s || !s->a_ctx || !s->swr || !out_pcm || max_bytes <= 0) return -1;

    while (1) {
        if (avcodec_receive_frame(s->a_ctx, s->a_frm) >= 0) {
            int max_out_samples = max_bytes / (s->channels * 2);
            uint8_t* out_arr[1] = { out_pcm };
            int converted = swr_convert(s->swr, out_arr, max_out_samples, (const uint8_t**)s->a_frm->extended_data, s->a_frm->nb_samples);
            if (out_pts_ms) *out_pts_ms = _frame_pts_ms(s->fmt->streams[s->a_idx], s->a_frm);
            av_frame_unref(s->a_frm);
            if (converted > 0) return converted * s->channels * 2;
            continue;
        }
        AVPacket* qp = _q_pop(&s->a_head, &s->a_tail);
        if (qp) {
            avcodec_send_packet(s->a_ctx, qp);
            av_packet_free(&qp);
            continue;
        }
        if (s->eof) return 0;
        if (av_read_frame(s->fmt, s->tmp_pkt) < 0) {
            s->eof = 1;
            avcodec_send_packet(s->a_ctx, NULL);
            continue;
        }
        if (s->tmp_pkt->stream_index == s->a_idx) {
            avcodec_send_packet(s->a_ctx, s->tmp_pkt);
            av_packet_unref(s->tmp_pkt);
        } else if (s->tmp_pkt->stream_index == s->v_idx) {
            _q_push(&s->v_head, &s->v_tail, s->tmp_pkt);
        } else {
            av_packet_unref(s->tmp_pkt);
        }
    }
}

SPEC_SHIM_EXPORT int spec_ffmpeg_stream_read_video(void* handle, unsigned char* out_argb, int dst_w, int dst_h, long long* out_pts_ms) {
    SpecFfmpegStream* s = (SpecFfmpegStream*)handle;
    if (!s || !s->v_ctx || !out_argb || dst_w <= 0 || dst_h <= 0) return -1;

    while (1) {
        if (avcodec_receive_frame(s->v_ctx, s->v_frm) >= 0) {
            AVFrame* src_frm = s->v_frm;
            if (s->hw_pix_fmt != AV_PIX_FMT_NONE && s->v_frm->format == s->hw_pix_fmt && s->sw_frm) {
                av_frame_unref(s->sw_frm);
                if (av_hwframe_transfer_data(s->sw_frm, s->v_frm, 0) >= 0) {
                    src_frm = s->sw_frm;
                }
            }
            if (src_frm->width > 0 && src_frm->height > 0 && src_frm->format >= 0) {
                if (!s->sws || s->sws_dst_w != dst_w || s->sws_dst_h != dst_h ||
                    s->sws_src_w != src_frm->width || s->sws_src_h != src_frm->height ||
                    s->sws_src_fmt != (enum AVPixelFormat)src_frm->format) {
                    if (s->sws) sws_freeContext(s->sws);
                    s->sws = sws_getContext(
                        src_frm->width, src_frm->height, (enum AVPixelFormat)src_frm->format,
                        dst_w, dst_h, AV_PIX_FMT_BGRA, SWS_BILINEAR, NULL, NULL, NULL
                    );
                    s->sws_dst_w = dst_w;
                    s->sws_dst_h = dst_h;
                    s->sws_src_w = src_frm->width;
                    s->sws_src_h = src_frm->height;
                    s->sws_src_fmt = (enum AVPixelFormat)src_frm->format;
                }
                if (s->sws) {
                    uint8_t* dst[4] = { out_argb, NULL, NULL, NULL };
                    int stride[4] = { dst_w * 4, 0, 0, 0 };
                    sws_scale(s->sws, (const uint8_t* const*)src_frm->data, src_frm->linesize, 0, src_frm->height, dst, stride);
                }
            }
            if (out_pts_ms) *out_pts_ms = _frame_pts_ms(s->fmt->streams[s->v_idx], s->v_frm);
            if (src_frm == s->sw_frm) av_frame_unref(s->sw_frm);
            av_frame_unref(s->v_frm);
            return 1;
        }
        AVPacket* qp = _q_pop(&s->v_head, &s->v_tail);
        if (qp) {
            avcodec_send_packet(s->v_ctx, qp);
            av_packet_free(&qp);
            continue;
        }
        if (s->eof) return 0;
        if (av_read_frame(s->fmt, s->tmp_pkt) < 0) {
            s->eof = 1;
            avcodec_send_packet(s->v_ctx, NULL);
            continue;
        }
        if (s->tmp_pkt->stream_index == s->v_idx) {
            avcodec_send_packet(s->v_ctx, s->tmp_pkt);
            av_packet_unref(s->tmp_pkt);
        } else if (s->tmp_pkt->stream_index == s->a_idx) {
            _q_push(&s->a_head, &s->a_tail, s->tmp_pkt);
        } else {
            av_packet_unref(s->tmp_pkt);
        }
    }
}

SPEC_SHIM_EXPORT void spec_ffmpeg_stream_close(void* handle) {
    SpecFfmpegStream* s = (SpecFfmpegStream*)handle;
    if (!s) return;
    _q_clear(&s->a_head, &s->a_tail);
    _q_clear(&s->v_head, &s->v_tail);
    if (s->sws) sws_freeContext(s->sws);
    if (s->swr) swr_free(&s->swr);
    if (s->a_frm) av_frame_free(&s->a_frm);
    if (s->v_frm) av_frame_free(&s->v_frm);
    if (s->sw_frm) av_frame_free(&s->sw_frm);
    if (s->tmp_pkt) av_packet_free(&s->tmp_pkt);
    if (s->a_ctx) avcodec_free_context(&s->a_ctx);
    if (s->v_ctx) avcodec_free_context(&s->v_ctx);
    if (s->hw_device_ctx) av_buffer_unref(&s->hw_device_ctx);
    if (s->fmt) avformat_close_input(&s->fmt);
    free(s);
}
