#! Package base:sysabi:windows
#! Template-filled from Windows Winsock2 headers by `bin/specbind` (do not hand-edit offsets).

Class is WindowsSocketLayout{
	replace [String] is namespace: ['base', 'sysabi', 'windows'];

	# --- Enum & macro constants ---
	{{ENUM_CONSTANTS}}

	# --- Struct sizes & field byte offsets ---
	{{STRUCT_LAYOUTS}}

	# --- Dynamic symbol names ---
	{{FUNCTION_SYMBOLS}}
}
