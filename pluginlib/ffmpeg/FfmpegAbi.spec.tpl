#! Package pluginlib:ffmpeg
#! Template-filled from FFmpeg headers (`libav*`, `libsw*`) by `bin/specbind` (do not hand-edit offsets).

Class is FfmpegAbi{
	replace [String] is namespace: ['pluginlib', 'ffmpeg'];

	# --- Sentinel constants ---
	held Int is AV_NOPTS_VALUE: -9223372036854775807 - 1;

	# --- Enum & macro constants ---
	{{ENUM_CONSTANTS}}

	# --- Struct sizes & field byte offsets ---
	{{STRUCT_LAYOUTS}}

	# --- Dynamic symbol names ---
	{{FUNCTION_SYMBOLS}}
}
