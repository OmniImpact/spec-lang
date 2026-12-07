#! Package base:sys
#! Watcher backend that produced a [FileWatchEvent].

Enum is FileWatchBackend{
	replace [String] is namespace: ['base', 'sys'];

	LINUX,
	OSX,
	WINDOWS,
	FALLBACK
}
