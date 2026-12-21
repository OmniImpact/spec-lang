#! Package pluginlib:miniaudio
#! Template-filled from `miniaudio.h` by `bin/specbind` (do not hand-edit offsets).

Class is MiniaudioAbi{
	replace [String] is namespace: ['pluginlib', 'miniaudio'];

	# --- Enum & macro constants ---
	held Int is MA_SUCCESS: 0;
	held Int is MA_AT_END: -17;
	held Int is ma_format_s16: 2;

	# --- Struct sizes & field byte offsets ---
	held Int is SIZE_MA_DECODER: 552;
	held Int is SIZE_MA_DECODER_CONFIG: 144;
	held Int is OFF_MA_DECODER_OUTPUTSAMPLERATE: 144;
	held Int is OFF_MA_DECODER_OUTPUTCHANNELS: 140;
	held Int is OFF_MA_DECODER_CONFIG_FORMAT: 0;
	held Int is OFF_MA_DECODER_CONFIG_CHANNELS: 4;
	held Int is OFF_MA_DECODER_CONFIG_SAMPLERATE: 8;
	held Int is OFF_MA_DECODER_CONFIG_RESAMPLING_LINEAR_LPFORDER: 72;

	# --- Dynamic symbol names ---
	held String is SYM_MA_DECODER_INIT_FILE: 'ma_decoder_init_file';
	held String is SYM_MA_DECODER_UNINIT: 'ma_decoder_uninit';
	held String is SYM_MA_DECODER_GET_LENGTH_IN_PCM_FRAMES: 'ma_decoder_get_length_in_pcm_frames';
	held String is SYM_MA_DECODER_SEEK_TO_PCM_FRAME: 'ma_decoder_seek_to_pcm_frame';
	held String is SYM_MA_DECODER_READ_PCM_FRAMES: 'ma_decoder_read_pcm_frames';
}
