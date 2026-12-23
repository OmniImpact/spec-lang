#! Package base:sysabi:linux
#! Template-filled from Linux POSIX headers by `bin/specbind` (do not hand-edit offsets).

Class is LinuxProcessLayout{
	replace [String] is namespace: ['base', 'sysabi', 'linux'];

	# --- Enum & macro constants ---
	{{ENUM_CONSTANTS}}

	# --- Struct sizes & field byte offsets ---
	{{STRUCT_LAYOUTS}}

	# --- Dynamic symbol names ---
	held String is SYM_ENVIRON: 'environ';
	{{FUNCTION_SYMBOLS}}
}
