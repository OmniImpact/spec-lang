#! Package base:sysabi:windows
#! Template-filled from Windows Win32 console headers by `bin/specbind` (do not hand-edit offsets).

Class is WindowsConsoleLayout{
	replace [String] is namespace: ['base', 'sysabi', 'windows'];

	# --- Enum & macro constants ---
	{{ENUM_CONSTANTS}}

	# --- Struct sizes & field byte offsets ---
	{{STRUCT_LAYOUTS}}

	# --- Dynamic symbol names ---
	{{FUNCTION_SYMBOLS}}
}
