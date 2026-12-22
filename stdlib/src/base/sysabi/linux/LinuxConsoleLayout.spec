#! Package base:sysabi:linux
#! Template-filled from Linux glibc termios/ioctl/poll headers by `bin/specbind` (do not hand-edit offsets).

Class is LinuxConsoleLayout{
	replace [String] is namespace: ['base', 'sysabi', 'linux'];

	# --- Enum & macro constants ---
	held Int is STDIN_FILENO: 0;
	held Int is STDOUT_FILENO: 1;
	held Int is STDERR_FILENO: 2;
	held Int is TIOCGWINSZ: 21523;
	held Int is TCSAFLUSH: 2;
	held Int is BRKINT: 2;
	held Int is ICRNL: 256;
	held Int is INPCK: 16;
	held Int is ISTRIP: 32;
	held Int is IXON: 1024;
	held Int is OPOST: 1;
	held Int is CS8: 48;
	held Int is ECHO: 8;
	held Int is ICANON: 2;
	held Int is IEXTEN: 32768;
	held Int is ISIG: 1;
	held Int is VMIN: 6;
	held Int is VTIME: 5;
	held Int is POLLIN: 1;

	# --- Struct sizes & field byte offsets ---
	held Int is SIZE_TERMIOS: 60;
	held Int is SIZE_WINSIZE: 8;
	held Int is SIZE_POLLFD: 8;
	held Int is OFF_POLLFD_FD: 0;
	held Int is OFF_POLLFD_EVENTS: 4;
	held Int is OFF_POLLFD_REVENTS: 6;
	held Int is OFF_TERMIOS_C_IFLAG: 0;
	held Int is OFF_TERMIOS_C_OFLAG: 4;
	held Int is OFF_TERMIOS_C_CFLAG: 8;
	held Int is OFF_TERMIOS_C_LFLAG: 12;
	held Int is OFF_TERMIOS_C_CC: 17;
	held Int is OFF_WINSIZE_WS_ROW: 0;
	held Int is OFF_WINSIZE_WS_COL: 2;

	# --- Dynamic symbol names ---
	held String is SYM_READ: 'read';
	held String is SYM_WRITE: 'write';
	held String is SYM_ISATTY: 'isatty';
	held String is SYM_IOCTL: 'ioctl';
	held String is SYM_TCGETATTR: 'tcgetattr';
	held String is SYM_TCSETATTR: 'tcsetattr';
	held String is SYM_POLL: 'poll';
	held String is SYM_GETENV: 'getenv';
}
