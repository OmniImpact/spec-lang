#! Package base:sysabi:linux
#! Template-filled from Linux glibc stat/dirent/pwd/grp headers by `bin/specbind` (do not hand-edit offsets).

Class is LinuxDirLayout{
	replace [String] is namespace: ['base', 'sysabi', 'linux'];

	# --- Enum & macro constants ---
	held Int is S_IFMT: 61440;
	held Int is S_IFDIR: 16384;
	held Int is AT_FDCWD: -100;
	held Int is STATX_BASIC_STATS: 2047;
	held Int is STATX_BTIME: 2048;

	# --- Struct sizes & field byte offsets ---
	held Int is SIZE_STAT: 144;
	held Int is SIZE_STATX: 256;
	held Int is SIZE_PASSWD: 48;
	held Int is SIZE_GROUP: 32;
	held Int is OFF_DIRENT_D_NAME: 19;
	held Int is OFF_GROUP_GR_NAME: 0;
	held Int is OFF_PASSWD_PW_NAME: 0;
	held Int is OFF_STAT_ST_MODE: 24;
	held Int is OFF_STAT_ST_UID: 28;
	held Int is OFF_STAT_ST_GID: 32;
	held Int is OFF_STAT_ST_SIZE: 48;
	held Int is OFF_STAT_ST_MTIM_TV_SEC: 88;
	held Int is OFF_STAT_ST_MTIM_TV_NSEC: 96;
	held Int is OFF_STAT_ST_CTIM_TV_SEC: 104;
	held Int is OFF_STAT_ST_CTIM_TV_NSEC: 112;
	held Int is OFF_STATX_STX_MASK: 0;
	held Int is OFF_STATX_STX_UID: 20;
	held Int is OFF_STATX_STX_GID: 24;
	held Int is OFF_STATX_STX_MODE: 28;
	held Int is OFF_STATX_STX_SIZE: 40;
	held Int is OFF_STATX_STX_BTIME_TV_SEC: 80;
	held Int is OFF_STATX_STX_BTIME_TV_NSEC: 88;
	held Int is OFF_STATX_STX_CTIME_TV_SEC: 96;
	held Int is OFF_STATX_STX_CTIME_TV_NSEC: 104;
	held Int is OFF_STATX_STX_MTIME_TV_SEC: 112;
	held Int is OFF_STATX_STX_MTIME_TV_NSEC: 120;

	# --- Dynamic symbol names ---
	held String is SYM_OPENDIR: 'opendir';
	held String is SYM_READDIR: 'readdir';
	held String is SYM_CLOSEDIR: 'closedir';
	held String is SYM_STAT: 'stat';
	held String is SYM_STATX: 'statx';
	held String is SYM_MKDIR: 'mkdir';
	held String is SYM_RMDIR: 'rmdir';
	held String is SYM_GETPWUID_R: 'getpwuid_r';
	held String is SYM_GETGRGID_R: 'getgrgid_r';
	held String is SYM_READLINK: 'readlink';
	held String is SYM_REALPATH: 'realpath';
	held String is SYM_STRERROR: 'strerror';
}
