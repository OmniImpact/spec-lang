#! Package base:sysabi:linux
#! Template-filled from Linux glibc stat/dirent/pwd/grp headers by `bin/specbind` (do not hand-edit offsets).

Class is LinuxDirLayout{
	replace [String] is namespace: ['base', 'sysabi', 'linux'];

	# --- Enum & macro constants ---
	{{ENUM_CONSTANTS}}

	# --- Struct sizes & field byte offsets ---
	{{STRUCT_LAYOUTS}}

	# --- Dynamic symbol names ---
	{{FUNCTION_SYMBOLS}}
}
