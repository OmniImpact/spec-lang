#! Package base:sys
#! Operating system enum returned by [Process:os()].

Enum is TargetOs{
	replace [String] is namespace: ['base', 'sys'];
	LINUX,
	MACOS,
	WINDOWS,
	UNKNOWN
}
