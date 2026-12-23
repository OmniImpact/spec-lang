#! Package base:sysabi:macos
#! Template-filled from macOS Darwin kqueue/stat/dirent headers by `bin/specbind` (do not hand-edit offsets).

Class is MacOsFileWatcherLayout{
	replace [String] is namespace: ['base', 'sysabi', 'macos'];

	# --- Enum & macro constants ---
	{{ENUM_CONSTANTS}}

	# --- Struct sizes & field byte offsets ---
	{{STRUCT_LAYOUTS}}

	# --- Dynamic symbol names ---
	{{FUNCTION_SYMBOLS}}
}
