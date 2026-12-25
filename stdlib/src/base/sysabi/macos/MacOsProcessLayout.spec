#! Package base:sysabi:macos
#! Template-filled from macOS Darwin POSIX headers by `bin/specbind` (do not hand-edit offsets).

Class is MacOsProcessLayout{
	replace [String] is namespace: ['base', 'sysabi', 'macos'];

	# --- Enum & macro constants ---
	held Int is O_RDONLY: 0;
	held Int is O_RDWR: 2;
	held Int is O_NOCTTY: 131072;
	held Int is O_NONBLOCK: 4;
	held Int is F_GETFL: 3;
	held Int is F_SETFL: 4;
	held Int is WNOHANG: 1;
	held Int is EINTR: 4;
	held Int is EAGAIN: 35;
	held Int is EWOULDBLOCK: 35;
	held Int is SIGHUP: 1;
	held Int is SIGINT: 2;
	held Int is SIGKILL: 9;
	held Int is SIGPIPE: 13;
	held Int is SIGTERM: 15;
	held Int is SIGSTOP: 17;
	held Int is SIGCONT: 18;
	held Int is SIGWINCH: 28;
	held Int is TIOCSWINSZ: 2148037735;
	held Int is TIOCSCTTY: 536900705;
	held Int is _SC_PAGESIZE: 29;
	held Int is _SC_CLK_TCK: 3;
	held Int is _SC_NPROCESSORS_ONLN: 58;
	held Int is RUSAGE_SELF: 0;
	held Int is PROC_PIDTASKINFO: 4;

	# --- Struct sizes & field byte offsets ---
	held Int is SIZE_RUSAGE: 144;
	held Int is SIZE_WINSIZE: 8;
	held Int is SIZE_PROC_TASKINFO: 96;
	held Int is SIZE_MACH_TIMEBASE_INFO_DATA_T: 8;
	held Int is SIZE_POSIX_SPAWN_FILE_ACTIONS_T: 8;
	held Int is OFF_MACH_TIMEBASE_INFO_DATA_T_NUMER: 0;
	held Int is OFF_MACH_TIMEBASE_INFO_DATA_T_DENOM: 4;
	held Int is OFF_PROC_TASKINFO_PTI_RESIDENT_SIZE: 8;
	held Int is OFF_PROC_TASKINFO_PTI_TOTAL_USER: 16;
	held Int is OFF_PROC_TASKINFO_PTI_TOTAL_SYSTEM: 24;
	held Int is OFF_PROC_TASKINFO_PTI_THREADNUM: 84;
	held Int is OFF_RUSAGE_RU_UTIME_TV_SEC: 0;
	held Int is OFF_RUSAGE_RU_UTIME_TV_USEC: 8;
	held Int is OFF_RUSAGE_RU_STIME_TV_SEC: 16;
	held Int is OFF_RUSAGE_RU_STIME_TV_USEC: 24;
	held Int is OFF_RUSAGE_RU_MAXRSS: 32;
	held Int is OFF_WINSIZE_WS_ROW: 0;
	held Int is OFF_WINSIZE_WS_COL: 2;

	# --- Dynamic symbol names ---
	held String is SYM_ENVIRON: 'environ';
	held String is SYM_SYSTEM: 'system';
	held String is SYM_GETENV: 'getenv';
	held String is SYM_SETENV: 'setenv';
	held String is SYM_SYSCONF: 'sysconf';
	held String is SYM_OPEN: 'open';
	held String is SYM_READ: 'read';
	held String is SYM_WRITE: 'write';
	held String is SYM_CLOSE: 'close';
	held String is SYM_PIPE: 'pipe';
	held String is SYM_DUP2: 'dup2';
	held String is SYM_CHDIR: 'chdir';
	held String is SYM_FCNTL: 'fcntl';
	held String is SYM_IOCTL: 'ioctl';
	held String is SYM_KILL: 'kill';
	held String is SYM_SIGNAL: 'signal';
	held String is SYM_GETPID: 'getpid';
	held String is SYM_GETRUSAGE: 'getrusage';
	held String is SYM_WAIT4: 'wait4';
	held String is SYM_WAITPID: 'waitpid';
	held String is SYM_FORK: 'fork';
	held String is SYM_SETSID: 'setsid';
	held String is SYM_EXECVP: 'execvp';
	held String is SYM_EXIT: 'exit';
	held String is SYM__EXIT: '_exit';
	held String is SYM_POSIX_OPENPT: 'posix_openpt';
	held String is SYM_GRANTPT: 'grantpt';
	held String is SYM_UNLOCKPT: 'unlockpt';
	held String is SYM_PTSNAME: 'ptsname';
	held String is SYM_POSIX_SPAWNP: 'posix_spawnp';
	held String is SYM_POSIX_SPAWN_FILE_ACTIONS_INIT: 'posix_spawn_file_actions_init';
	held String is SYM_POSIX_SPAWN_FILE_ACTIONS_DESTROY: 'posix_spawn_file_actions_destroy';
	held String is SYM_POSIX_SPAWN_FILE_ACTIONS_ADDCLOSE: 'posix_spawn_file_actions_addclose';
	held String is SYM_POSIX_SPAWN_FILE_ACTIONS_ADDDUP2: 'posix_spawn_file_actions_adddup2';
	held String is SYM_POSIX_SPAWN_FILE_ACTIONS_ADDCHDIR_NP: 'posix_spawn_file_actions_addchdir_np';
	held String is SYM_PROC_PIDINFO: 'proc_pidinfo';
	held String is SYM_MACH_TIMEBASE_INFO: 'mach_timebase_info';
	held String is SYM__NSGETENVIRON: '_NSGetEnviron';
	held String is SYM___ERROR: '__error';
}
