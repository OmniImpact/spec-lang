#! Package base:sysabi:macos
#! Template-filled from macOS Darwin stat/dirent/pwd/grp/dyld headers by `bin/specbind` (do not hand-edit offsets).

Class is MacOsDirLayout{
	replace [String] is namespace: ['base', 'sysabi', 'macos'];

	# --- Enum & macro constants ---
	held Int is S_IFMT: 61440;
	held Int is S_IFDIR: 16384;

	# --- Struct sizes & field byte offsets ---
	held Int is SIZE_STAT: 144;
	held Int is SIZE_PASSWD: 72;
	held Int is SIZE_GROUP: 32;
	held Int is OFF_DIRENT_D_NAME: 21;
	held Int is OFF_GROUP_GR_NAME: 0;
	held Int is OFF_PASSWD_PW_NAME: 0;
	held Int is OFF_STAT_ST_MODE: 4;
	held Int is OFF_STAT_ST_UID: 16;
	held Int is OFF_STAT_ST_GID: 20;
	held Int is OFF_STAT_ST_SIZE: 96;
	held Int is OFF_STAT_ST_MTIMESPEC_TV_SEC: 48;
	held Int is OFF_STAT_ST_MTIMESPEC_TV_NSEC: 56;
	held Int is OFF_STAT_ST_BIRTHTIMESPEC_TV_SEC: 80;
	held Int is OFF_STAT_ST_BIRTHTIMESPEC_TV_NSEC: 88;

	# --- Dynamic symbol names ---
	held String is SYM_OPENDIR: 'opendir';
	held String is SYM_READDIR: 'readdir';
	held String is SYM_CLOSEDIR: 'closedir';
	held String is SYM_STAT: 'stat';
	held String is SYM_MKDIR: 'mkdir';
	held String is SYM_RMDIR: 'rmdir';
	held String is SYM_GETPWUID_R: 'getpwuid_r';
	held String is SYM_GETGRGID_R: 'getgrgid_r';
	held String is SYM__NSGETEXECUTABLEPATH: '_NSGetExecutablePath';
	held String is SYM_REALPATH: 'realpath';
	held String is SYM_STRERROR: 'strerror';
}
