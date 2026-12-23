#! Package base:sysabi:macos
#! Template-filled from macOS Darwin POSIX headers by `bin/specbind` (do not hand-edit offsets).

Class is MacOsProcessLayout{
	replace [String] is namespace: ['base', 'sysabi', 'macos'];

	# --- Enum & macro constants ---
	{{ENUM_CONSTANTS}}

	# --- Struct sizes & field byte offsets ---
	{{STRUCT_LAYOUTS}}

	# --- Dynamic symbol names ---
	held String is SYM_ENVIRON: 'environ';
	{{FUNCTION_SYMBOLS}}
}
