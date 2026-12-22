#! Package base:sysabi:windows
#! Template-filled from Windows Win32 ReadDirectoryChangesW headers by `bin/specbind` (do not hand-edit offsets).

Class is WindowsFileWatcherLayout{
	replace [String] is namespace: ['base', 'sysabi', 'windows'];

	# --- Enum & macro constants ---
	held Int is GENERIC_READ: 2147483648;
	held Int is FILE_LIST_DIRECTORY: 1;
	held Int is FILE_SHARE_READ: 1;
	held Int is FILE_SHARE_WRITE: 2;
	held Int is FILE_SHARE_DELETE: 4;
	held Int is OPEN_EXISTING: 3;
	held Int is FILE_FLAG_BACKUP_SEMANTICS: 33554432;
	held Int is FILE_FLAG_OVERLAPPED: 1073741824;
	held Int is FILE_NOTIFY_CHANGE_FILE_NAME: 1;
	held Int is FILE_NOTIFY_CHANGE_DIR_NAME: 2;
	held Int is FILE_NOTIFY_CHANGE_LAST_WRITE: 16;
	held Int is FILE_NOTIFY_CHANGE_SIZE: 8;
	held Int is FILE_ACTION_ADDED: 1;
	held Int is FILE_ACTION_REMOVED: 2;
	held Int is FILE_ACTION_MODIFIED: 3;
	held Int is FILE_ACTION_RENAMED_OLD_NAME: 4;
	held Int is FILE_ACTION_RENAMED_NEW_NAME: 5;
	held Int is WAIT_OBJECT_0: 0;
	held Int is WAIT_TIMEOUT: 258;
	held Int is ERROR_IO_PENDING: 997;

	# --- Struct sizes & field byte offsets ---
	held Int is SIZE_OVERLAPPED: 32;
	held Int is SIZE_FILE_NOTIFY_INFORMATION: 16;
	held Int is OFF_FILE_NOTIFY_INFORMATION_NEXTENTRYOFFSET: 0;
	held Int is OFF_FILE_NOTIFY_INFORMATION_ACTION: 4;
	held Int is OFF_FILE_NOTIFY_INFORMATION_FILENAMELENGTH: 8;
	held Int is OFF_FILE_NOTIFY_INFORMATION_FILENAME: 12;
	held Int is OFF_OVERLAPPED_HEVENT: 24;

	# --- Dynamic symbol names ---
	held String is SYM_CREATEFILEW: 'CreateFileW';
	held String is SYM_READDIRECTORYCHANGESW: 'ReadDirectoryChangesW';
	held String is SYM_CREATEEVENTW: 'CreateEventW';
	held String is SYM_RESETEVENT: 'ResetEvent';
	held String is SYM_WAITFORMULTIPLEOBJECTS: 'WaitForMultipleObjects';
	held String is SYM_GETOVERLAPPEDRESULT: 'GetOverlappedResult';
	held String is SYM_CANCELIOEX: 'CancelIoEx';
	held String is SYM_CLOSEHANDLE: 'CloseHandle';
	held String is SYM_GETLASTERROR: 'GetLastError';
}
