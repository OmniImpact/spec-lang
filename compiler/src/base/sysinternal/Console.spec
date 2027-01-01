#! Package base:sysinternal
#! Minimal lock-free, allocation-free stderr floor declaration used by `Arc` diagnostics.

Class is Console{
	replace [String] is namespace: ['base', 'sysinternal'];

	## Writes [len] bytes at [data_addr] followed by a newline directly to stdout.
	## Bound to `spec_rt_line`.
	Function is rt_line(Int is data_addr, Int is len);

	## Writes [len] bytes at [data_addr] followed by a newline directly to stderr.
	## Bound to `spec_rt_error_line`.
	Function is rt_error_line(Int is data_addr, Int is len);
}
