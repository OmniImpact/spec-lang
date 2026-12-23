#! Package base:sysabi:linux
#! Template-filled from Linux glibc inotify/poll headers by `bin/specbind` (do not hand-edit offsets).

Class is LinuxFileWatcherLayout{
	replace [String] is namespace: ['base', 'sysabi', 'linux'];

	# --- Enum & macro constants ---
	held Int is IN_NONBLOCK: 2048;
	held Int is IN_CLOEXEC: 524288;
	held Int is IN_CREATE: 256;
	held Int is IN_DELETE: 512;
	held Int is IN_MODIFY: 2;
	held Int is IN_MOVED_FROM: 64;
	held Int is IN_MOVED_TO: 128;
	held Int is IN_CLOSE_WRITE: 8;
	held Int is IN_ATTRIB: 4;
	held Int is IN_DELETE_SELF: 1024;
	held Int is IN_ISDIR: 1073741824;
	held Int is POLLIN: 1;
	held Int is EINTR: 4;

	# --- Struct sizes & field byte offsets ---
	held Int is SIZE_INOTIFY_EVENT: 16;
	held Int is SIZE_POLLFD: 8;
	held Int is OFF_INOTIFY_EVENT_WD: 0;
	held Int is OFF_INOTIFY_EVENT_MASK: 4;
	held Int is OFF_INOTIFY_EVENT_LEN: 12;
	held Int is OFF_INOTIFY_EVENT_NAME: 16;
	held Int is OFF_POLLFD_FD: 0;
	held Int is OFF_POLLFD_EVENTS: 4;
	held Int is OFF_POLLFD_REVENTS: 6;

	# --- Dynamic symbol names ---
	held String is SYM_INOTIFY_INIT1: 'inotify_init1';
	held String is SYM_INOTIFY_ADD_WATCH: 'inotify_add_watch';
	held String is SYM_POLL: 'poll';
	held String is SYM_READ: 'read';
	held String is SYM_CLOSE: 'close';
}
