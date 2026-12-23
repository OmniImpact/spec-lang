#! Package pluginlib:miniaudio
#! Template-filled from `miniaudio.h` by `bin/specbind` (do not hand-edit offsets).

Class is MiniaudioAbi{
	replace [String] is namespace: ['pluginlib', 'miniaudio'];

	# --- Enum & macro constants ---
	{{ENUM_CONSTANTS}}

	# --- Struct sizes & field byte offsets ---
	{{STRUCT_LAYOUTS}}

	# --- Dynamic symbol names ---
	{{FUNCTION_SYMBOLS}}
}
