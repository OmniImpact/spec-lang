#! Package base:sysabi:windows
#! Template-filled from Windows Win32 console headers by `bin/specbind` (do not hand-edit offsets).

Class is WindowsConsoleLayout{
	replace [String] is namespace: ['base', 'sysabi', 'windows'];

	# --- Enum & macro constants ---
	held Int is STD_INPUT_HANDLE: 4294967286;
	held Int is STD_OUTPUT_HANDLE: 4294967285;
	held Int is STD_ERROR_HANDLE: 4294967284;
	held Int is ENABLE_ECHO_INPUT: 4;
	held Int is ENABLE_LINE_INPUT: 2;
	held Int is ENABLE_PROCESSED_INPUT: 1;
	held Int is ENABLE_VIRTUAL_TERMINAL_PROCESSING: 4;
	held Int is FILE_TYPE_CHAR: 2;
	held Int is WAIT_OBJECT_0: 0;
	held Int is INFINITE: 4294967295;

	# --- Struct sizes & field byte offsets ---
	held Int is SIZE_CONSOLE_SCREEN_BUFFER_INFO: 22;
	held Int is SIZE_SMALL_RECT: 8;
	held Int is SIZE_COORD: 4;
	held Int is OFF_CONSOLE_SCREEN_BUFFER_INFO_SRWINDOW: 10;
	held Int is OFF_SMALL_RECT_LEFT: 0;
	held Int is OFF_SMALL_RECT_TOP: 2;
	held Int is OFF_SMALL_RECT_RIGHT: 4;
	held Int is OFF_SMALL_RECT_BOTTOM: 6;

	# --- Dynamic symbol names ---
	held String is SYM_GETSTDHANDLE: 'GetStdHandle';
	held String is SYM_GETCONSOLEMODE: 'GetConsoleMode';
	held String is SYM_SETCONSOLEMODE: 'SetConsoleMode';
	held String is SYM_GETCONSOLESCREENBUFFERINFO: 'GetConsoleScreenBufferInfo';
	held String is SYM_GETFILETYPE: 'GetFileType';
	held String is SYM_ATTACHCONSOLE: 'AttachConsole';
	held String is SYM_READFILE: 'ReadFile';
	held String is SYM_WRITEFILE: 'WriteFile';
	held String is SYM_WAITFORSINGLEOBJECT: 'WaitForSingleObject';
	held String is SYM_GETNUMBEROFCONSOLEINPUTEVENTS: 'GetNumberOfConsoleInputEvents';
	held String is SYM_PEEKCONSOLEINPUTW: 'PeekConsoleInputW';
	held String is SYM_READCONSOLEINPUTW: 'ReadConsoleInputW';
}
