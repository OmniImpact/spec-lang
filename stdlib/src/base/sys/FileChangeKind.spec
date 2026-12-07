#! Package base:sys
#! Normalized filesystem change kind emitted by [FileWatcher].

Enum is FileChangeKind{
	replace [String] is namespace: ['base', 'sys'];

	CREATED,
	MODIFIED,
	DELETED,
	RENAMED
}
