#! Package base:sysabi:interfaces
#! Cross-platform OS time ABI contract implemented by per-OS `base:sysabi:{linux,macos,windows}` providers.

Interface is TimeAbi{
	replace [String] is namespace: ['base', 'sysabi', 'interfaces'];

	## Returns a monotonic high-resolution timestamp in nanoseconds.
	Function of Int is monotonicNs();

	## Returns the current Unix epoch wall-clock timestamp in nanoseconds.
	Function of Int is epochNs();

	## Suspends the current thread for [ns] nanoseconds.
	Function is sleepNs(Int is ns);

	## Returns the local timezone offset from UTC in seconds at [epochSec].
	Function of Int is localOffsetSec(Int is epochSec);
}
