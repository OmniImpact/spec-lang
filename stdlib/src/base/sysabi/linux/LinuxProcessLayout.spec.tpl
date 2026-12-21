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
	held String is SYM_POSIX_OPENPT: 'posix_openpt';
	held String is SYM_GRANTPT: 'grantpt';
	held String is SYM_UNLOCKPT: 'unlockpt';
	held String is SYM_PTSNAME: 'ptsname';
	held String is SYM_POSIX_SPAWN_FILE_ACTIONS_ADDCHDIR_NP: 'posix_spawn_file_actions_addchdir_np';
	{{FUNCTION_SYMBOLS}}
}
