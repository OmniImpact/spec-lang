#! Package pluginlib:ffmpeg
#! Template-filled from FFmpeg headers (`libav*`, `libsw*`) by `bin/specbind` (do not hand-edit offsets).

Class is FfmpegAbi{
	replace [String] is namespace: ['pluginlib', 'ffmpeg'];

	# --- Sentinel constants ---
	held Int is AV_NOPTS_VALUE: -9223372036854775807 - 1;

	# --- Enum & macro constants ---
	held Int is AVMEDIA_TYPE_VIDEO: 0;
	held Int is AVMEDIA_TYPE_AUDIO: 1;
	held Int is AV_PIX_FMT_NONE: -1;
	held Int is AV_PIX_FMT_BGRA: 28;
	held Int is AV_SAMPLE_FMT_S16: 1;
	held Int is SWS_BILINEAR: 2;
	held Int is AVSEEK_FLAG_BACKWARD: 1;
	held Int is AV_DISPOSITION_ATTACHED_PIC: 1024;
	held Int is AV_CODEC_HW_CONFIG_METHOD_HW_DEVICE_CTX: 1;
	held Int is AV_HWDEVICE_TYPE_VULKAN: 11;
	held Int is AV_HWDEVICE_TYPE_VAAPI: 3;
	held Int is AV_HWDEVICE_TYPE_VDPAU: 1;
	held Int is AV_HWDEVICE_TYPE_VIDEOTOOLBOX: 6;
	held Int is AV_HWDEVICE_TYPE_D3D11VA: 7;
	held Int is AV_HWDEVICE_TYPE_DXVA2: 4;
	held Int is AV_CODEC_ID_PNG: 61;
	held Int is AV_CODEC_ID_MJPEG: 7;
	held Int is AV_CODEC_ID_MJPEGB: 8;
	held Int is AV_CODEC_ID_GIF: 97;
	held Int is AV_CODEC_ID_BMP: 78;
	held Int is AV_CODEC_ID_TIFF: 96;
	held Int is AV_CODEC_ID_WEBP: 170;
	held Int is AV_CODEC_ID_PPM: 62;
	held Int is AV_CODEC_ID_PGM: 64;
	held Int is AV_CODEC_ID_PBM: 63;
	held Int is AV_CODEC_ID_PAM: 66;
	held Int is AV_CODEC_ID_TARGA: 93;
	held Int is AV_CODEC_ID_PSD: 215;
	held Int is AV_CODEC_ID_EXR: 177;
	held Int is AV_CODEC_ID_QOI: 256;

	# --- Struct sizes & field byte offsets ---
	held Int is SIZE_AVCHANNELLAYOUT: 24;
	held Int is OFF_AVCODEC_NAME: 0;
	held Int is OFF_AVCODEC_TYPE: 16;
	held Int is OFF_AVCODEC_ID: 20;
	held Int is OFF_AVCODECCONTEXT_SAMPLE_RATE: 344;
	held Int is OFF_AVCODECCONTEXT_CH_LAYOUT: 352;
	held Int is OFF_AVCODECCONTEXT_CH_LAYOUT_NB_CHANNELS: 356;
	held Int is OFF_AVCODECCONTEXT_SAMPLE_FMT: 348;
	held Int is OFF_AVCODECCONTEXT_WIDTH: 112;
	held Int is OFF_AVCODECCONTEXT_HEIGHT: 116;
	held Int is OFF_AVCODECCONTEXT_HW_DEVICE_CTX: 560;
	held Int is OFF_AVCODECHWCONFIG_PIX_FMT: 0;
	held Int is OFF_AVCODECHWCONFIG_METHODS: 4;
	held Int is OFF_AVCODECHWCONFIG_DEVICE_TYPE: 8;
	held Int is OFF_AVFORMATCONTEXT_IFORMAT: 8;
	held Int is OFF_AVFORMATCONTEXT_STREAMS: 48;
	held Int is OFF_AVFORMATCONTEXT_DURATION: 104;
	held Int is OFF_AVFRAME_DATA: 0;
	held Int is OFF_AVFRAME_LINESIZE: 64;
	held Int is OFF_AVFRAME_EXTENDED_DATA: 96;
	held Int is OFF_AVFRAME_WIDTH: 104;
	held Int is OFF_AVFRAME_HEIGHT: 108;
	held Int is OFF_AVFRAME_NB_SAMPLES: 112;
	held Int is OFF_AVFRAME_FORMAT: 116;
	held Int is OFF_AVFRAME_BEST_EFFORT_TIMESTAMP: 304;
	held Int is OFF_AVINPUTFORMAT_NAME: 0;
	held Int is OFF_AVPACKET_STREAM_INDEX: 36;
	held Int is OFF_AVSTREAM_TIME_BASE_NUM: 32;
	held Int is OFF_AVSTREAM_TIME_BASE_DEN: 36;
	held Int is OFF_AVSTREAM_NB_FRAMES: 56;
	held Int is OFF_AVSTREAM_DISPOSITION: 64;
	held Int is OFF_AVSTREAM_CODECPAR: 16;

	# --- Dynamic symbol names ---
	held String is SYM_AV_CODEC_ITERATE: 'av_codec_iterate';
	held String is SYM_AV_CODEC_IS_DECODER: 'av_codec_is_decoder';
	held String is SYM_AVFORMAT_OPEN_INPUT: 'avformat_open_input';
	held String is SYM_AVFORMAT_FIND_STREAM_INFO: 'avformat_find_stream_info';
	held String is SYM_AVFORMAT_CLOSE_INPUT: 'avformat_close_input';
	held String is SYM_AV_FIND_BEST_STREAM: 'av_find_best_stream';
	held String is SYM_AV_READ_FRAME: 'av_read_frame';
	held String is SYM_AV_SEEK_FRAME: 'av_seek_frame';
	held String is SYM_AVCODEC_ALLOC_CONTEXT3: 'avcodec_alloc_context3';
	held String is SYM_AVCODEC_PARAMETERS_TO_CONTEXT: 'avcodec_parameters_to_context';
	held String is SYM_AVCODEC_OPEN2: 'avcodec_open2';
	held String is SYM_AVCODEC_FREE_CONTEXT: 'avcodec_free_context';
	held String is SYM_AVCODEC_SEND_PACKET: 'avcodec_send_packet';
	held String is SYM_AVCODEC_RECEIVE_FRAME: 'avcodec_receive_frame';
	held String is SYM_AVCODEC_FLUSH_BUFFERS: 'avcodec_flush_buffers';
	held String is SYM_AVCODEC_GET_HW_CONFIG: 'avcodec_get_hw_config';
	held String is SYM_AV_PACKET_ALLOC: 'av_packet_alloc';
	held String is SYM_AV_PACKET_FREE: 'av_packet_free';
	held String is SYM_AV_PACKET_UNREF: 'av_packet_unref';
	held String is SYM_AV_PACKET_MOVE_REF: 'av_packet_move_ref';
	held String is SYM_AV_FRAME_ALLOC: 'av_frame_alloc';
	held String is SYM_AV_FRAME_FREE: 'av_frame_free';
	held String is SYM_AV_FRAME_UNREF: 'av_frame_unref';
	held String is SYM_AV_CHANNEL_LAYOUT_DEFAULT: 'av_channel_layout_default';
	held String is SYM_AV_HWDEVICE_CTX_CREATE: 'av_hwdevice_ctx_create';
	held String is SYM_AV_HWFRAME_TRANSFER_DATA: 'av_hwframe_transfer_data';
	held String is SYM_AV_BUFFER_REF: 'av_buffer_ref';
	held String is SYM_AV_BUFFER_UNREF: 'av_buffer_unref';
	held String is SYM_SWR_ALLOC_SET_OPTS2: 'swr_alloc_set_opts2';
	held String is SYM_SWR_INIT: 'swr_init';
	held String is SYM_SWR_CONVERT: 'swr_convert';
	held String is SYM_SWR_FREE: 'swr_free';
	held String is SYM_SWS_GETCONTEXT: 'sws_getContext';
	held String is SYM_SWS_SCALE: 'sws_scale';
	held String is SYM_SWS_FREECONTEXT: 'sws_freeContext';
}
