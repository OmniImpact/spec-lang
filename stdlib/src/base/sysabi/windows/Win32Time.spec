#! Package base:sysabi:windows
#! Flat C-ABI extern declarations for Windows Win32 and UCRT time functions.

Class is Win32Time{
	replace [String] is namespace: ['base', 'sysabi', 'windows'];

	held Function of Int32 is QueryPerformanceFrequency(RawPtr is lpFrequency);
	held Function of Int32 is QueryPerformanceCounter(RawPtr is lpPerformanceCount);
	held Function is GetSystemTimeAsFileTime(RawPtr is lpSystemTimeAsFileTime);
	held Function is Sleep(UInt32 is dwMilliseconds);
	held Function of Int32 is _localtime64_s(RawPtr is tmDest, RawPtr is sourceTime);
	held Function of Int32 is _gmtime64_s(RawPtr is tmDest, RawPtr is sourceTime);
}
