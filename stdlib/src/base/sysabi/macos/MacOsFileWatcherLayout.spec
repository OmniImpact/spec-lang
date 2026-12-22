#! Package base:sysabi:macos
#! Template-filled from macOS Darwin kqueue/stat/dirent headers by `bin/specbind` (do not hand-edit offsets).

Class is MacOsFileWatcherLayout{
	replace [String] is namespace: ['base', 'sysabi', 'macos'];

	# --- Enum & macro constants ---
	held Int is O_EVTONLY: 32768;
	held Int is EVFILT_VNODE: -4;
	held Int is EV_ADD: 1;
	held Int is EV_CLEAR: 32;
	held Int is NOTE_WRITE: 2;
	held Int is NOTE_DELETE: 1;
	held Int is NOTE_RENAME: 32;
	held Int is NOTE_ATTRIB: 8;
	held Int is NOTE_EXTEND: 4;
	held Int is S_IFMT: 61440;
	held Int is S_IFDIR: 16384;

	# --- Struct sizes & field byte offsets ---
	held Int is SIZE_KEVENT: 32;
	held Int is SIZE_TIMESPEC: 16;
	held Int is SIZE_STAT: 144;
	held Int is OFF_DIRENT_D_NAME: 21;
	held Int is OFF_KEVENT_IDENT: 0;
	held Int is OFF_KEVENT_FILTER: 8;
	held Int is OFF_KEVENT_FLAGS: 10;
	held Int is OFF_KEVENT_FFLAGS: 12;
	held Int is OFF_KEVENT_DATA: 16;
	held Int is OFF_KEVENT_UDATA: 24;
	held Int is OFF_STAT_ST_MODE: 4;
	held Int is OFF_TIMESPEC_TV_SEC: 0;
	held Int is OFF_TIMESPEC_TV_NSEC: 8;

	# --- Dynamic symbol names ---
	held String is SYM_KQUEUE: 'kqueue';
	held String is SYM_KEVENT: 'kevent';
	held String is SYM_OPEN: 'open';
	held String is SYM_CLOSE: 'close';
	held String is SYM_LSTAT: 'lstat';
	held String is SYM_OPENDIR: 'opendir';
	held String is SYM_READDIR: 'readdir';
	held String is SYM_CLOSEDIR: 'closedir';
}
