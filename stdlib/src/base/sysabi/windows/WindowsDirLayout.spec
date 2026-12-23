#! Package base:sysabi:windows
#! Template-filled from Windows Win32 directory/file headers by `bin/specbind` (do not hand-edit offsets).

Class is WindowsDirLayout{
	replace [String] is namespace: ['base', 'sysabi', 'windows'];

	# --- Enum & macro constants ---
	held Int is INVALID_FILE_ATTRIBUTES: 4294967295;
	held Int is FILE_ATTRIBUTE_DIRECTORY: 16;
	held Int is GetFileExInfoStandard: 0;
	held Int is ERROR_FILE_NOT_FOUND: 2;
	held Int is ERROR_NO_MORE_FILES: 18;

	# --- Struct sizes & field byte offsets ---
	held Int is SIZE_WIN32_FIND_DATAW: 592;
	held Int is SIZE_WIN32_FILE_ATTRIBUTE_DATA: 36;
	held Int is SIZE_FILETIME: 8;
	held Int is OFF_FILETIME_DWLOWDATETIME: 0;
	held Int is OFF_FILETIME_DWHIGHDATETIME: 4;
	held Int is OFF_WIN32_FILE_ATTRIBUTE_DATA_DWFILEATTRIBUTES: 0;
	held Int is OFF_WIN32_FILE_ATTRIBUTE_DATA_FTCREATIONTIME: 4;
	held Int is OFF_WIN32_FILE_ATTRIBUTE_DATA_FTLASTWRITETIME: 20;
	held Int is OFF_WIN32_FILE_ATTRIBUTE_DATA_NFILESIZEHIGH: 28;
	held Int is OFF_WIN32_FILE_ATTRIBUTE_DATA_NFILESIZELOW: 32;
	held Int is OFF_WIN32_FIND_DATAW_DWFILEATTRIBUTES: 0;
	held Int is OFF_WIN32_FIND_DATAW_CFILENAME: 44;

	# --- Dynamic symbol names ---
	held String is SYM_FINDFIRSTFILEW: 'FindFirstFileW';
	held String is SYM_FINDNEXTFILEW: 'FindNextFileW';
	held String is SYM_FINDCLOSE: 'FindClose';
	held String is SYM_GETFILEATTRIBUTESEXW: 'GetFileAttributesExW';
	held String is SYM_GETFILEATTRIBUTESW: 'GetFileAttributesW';
	held String is SYM_CREATEDIRECTORYW: 'CreateDirectoryW';
	held String is SYM_REMOVEDIRECTORYW: 'RemoveDirectoryW';
	held String is SYM_GETMODULEFILENAMEW: 'GetModuleFileNameW';
	held String is SYM_GETLASTERROR: 'GetLastError';
	held String is SYM_FORMATMESSAGEA: 'FormatMessageA';
	held String is SYM_DELETEFILEW: 'DeleteFileW';
	held String is SYM_MOVEFILEEXW: 'MoveFileExW';
	held String is SYM_GETTEMPPATHW: 'GetTempPathW';
	held String is SYM_GETTEMPFILENAMEW: 'GetTempFileNameW';
}
