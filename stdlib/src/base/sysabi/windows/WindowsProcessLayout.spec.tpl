#! Package base:sysabi:windows
#! Template-filled from Windows SDK/MinGW headers by `bin/specbind` (do not hand-edit offsets).

Class is WindowsProcessLayout{
	replace [String] is namespace: ['base', 'sysabi', 'windows'];

	# --- Enum & macro constants ---
	{{ENUM_CONSTANTS}}

	# --- Struct sizes & field byte offsets ---
	{{STRUCT_LAYOUTS}}

	# --- Dynamic ConPTY symbol names ---
	{{FUNCTION_SYMBOLS}}
}
