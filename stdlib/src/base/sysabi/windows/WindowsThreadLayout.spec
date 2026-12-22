#! Package base:sysabi:windows
#! Template-filled from Windows Win32 threading headers by `bin/specbind` (do not hand-edit offsets).

Class is WindowsThreadLayout{
	replace [String] is namespace: ['base', 'sysabi', 'windows'];

	# --- Enum & macro constants ---
	held Int is INFINITE: 4294967295;
	held Int is WAIT_OBJECT_0: 0;
	held Int is THREAD_PRIORITY_BELOW_NORMAL: -1;
	held Int is THREAD_PRIORITY_NORMAL: 0;
	held Int is THREAD_PRIORITY_ABOVE_NORMAL: 1;

	# --- Struct sizes & field byte offsets ---
	held Int is SIZE_CRITICAL_SECTION: 40;
	held Int is SIZE_CONDITION_VARIABLE: 8;
	held Int is SIZE_HANDLE: 8;

	# --- Dynamic symbol names ---
	held String is SYM_GETCURRENTTHREADID: 'GetCurrentThreadId';
	held String is SYM_GETCURRENTTHREAD: 'GetCurrentThread';
	held String is SYM_SETTHREADPRIORITY: 'SetThreadPriority';
	held String is SYM_SWITCHTOTHREAD: 'SwitchToThread';
	held String is SYM_INITIALIZECRITICALSECTION: 'InitializeCriticalSection';
	held String is SYM_DELETECRITICALSECTION: 'DeleteCriticalSection';
	held String is SYM_ENTERCRITICALSECTION: 'EnterCriticalSection';
	held String is SYM_LEAVECRITICALSECTION: 'LeaveCriticalSection';
	held String is SYM_INITIALIZECONDITIONVARIABLE: 'InitializeConditionVariable';
	held String is SYM_SLEEPCONDITIONVARIABLECS: 'SleepConditionVariableCS';
	held String is SYM_WAKECONDITIONVARIABLE: 'WakeConditionVariable';
	held String is SYM_WAKEALLCONDITIONVARIABLE: 'WakeAllConditionVariable';
	held String is SYM_CREATETHREAD: 'CreateThread';
	held String is SYM_WAITFORSINGLEOBJECT: 'WaitForSingleObject';
	held String is SYM_CLOSEHANDLE: 'CloseHandle';
	held String is SYM_GETENVIRONMENTVARIABLEA: 'GetEnvironmentVariableA';
}
