#! Package base:sysabi:macos
#! Flat C-ABI extern declarations for macOS Darwin POSIX time functions.

Class is DarwinTime{
	replace [String] is namespace: ['base', 'sysabi', 'macos'];

	held Function of Int32 is clock_gettime(Int32 is clkId, RawPtr is tp);
	held Function of Int32 is nanosleep(RawPtr is req, RawPtr is rem);
	held Function of RawPtr is localtime_r(RawPtr is timep, RawPtr is result);
	held Function of RawPtr is gmtime_r(RawPtr is timep, RawPtr is result);
	held Function of RawPtr is __error();
}
