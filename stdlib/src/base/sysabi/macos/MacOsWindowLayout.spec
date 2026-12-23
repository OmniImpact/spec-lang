#! Package base:sysabi:macos
#! Template-filled from macOS Darwin ucontext headers by `bin/specbind` (do not hand-edit offsets).

Class is MacOsWindowLayout{
	replace [String] is namespace: ['base', 'sysabi', 'macos'];

	# --- Enum & macro constants ---


	# --- Struct sizes & field byte offsets ---
	held Int is SIZE_UCONTEXT_T: 880;
	held Int is OFF_UCONTEXT_T_UC_LINK: 32;
	held Int is OFF_UCONTEXT_T_UC_STACK_SS_SP: 8;
	held Int is OFF_UCONTEXT_T_UC_STACK_SS_SIZE: 16;

	# --- Dynamic symbol names ---
	held String is SYM_GETCONTEXT: 'getcontext';
	held String is SYM_MAKECONTEXT: 'makecontext';
	held String is SYM_SWAPCONTEXT: 'swapcontext';
}
