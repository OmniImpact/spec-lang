#! Package base:sysabi:linux
#! Template-filled from Linux glibc mmap/poll/unistd headers by `bin/specbind` (do not hand-edit offsets).

Class is LinuxWindowLayout{
	replace [String] is namespace: ['base', 'sysabi', 'linux'];

	# --- Enum & macro constants ---
	held Int is PROT_READ: 1;
	held Int is PROT_WRITE: 2;
	held Int is MAP_PRIVATE: 2;
	held Int is MAP_SHARED: 1;
	held Int is POLLIN: 1;
	held Int is EINTR: 4;

	# --- Struct sizes & field byte offsets ---
	held Int is SIZE_POLLFD: 8;
	held Int is OFF_POLLFD_FD: 0;
	held Int is OFF_POLLFD_EVENTS: 4;
	held Int is OFF_POLLFD_REVENTS: 6;

	# --- Dynamic symbol names ---
	held String is SYM_MMAP: 'mmap';
	held String is SYM_MUNMAP: 'munmap';
	held String is SYM_MKSTEMP: 'mkstemp';
	held String is SYM_UNLINK: 'unlink';
	held String is SYM_FTRUNCATE: 'ftruncate';
	held String is SYM_POSIX_FALLOCATE: 'posix_fallocate';
	held String is SYM_CLOSE: 'close';
	held String is SYM_PIPE: 'pipe';
	held String is SYM_READ: 'read';
	held String is SYM_WRITE: 'write';
	held String is SYM_POLL: 'poll';
	held String is SYM_GETENV: 'getenv';
}
