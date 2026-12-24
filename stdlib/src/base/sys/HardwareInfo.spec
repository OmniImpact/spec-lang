#! Package base:sys
#! Immutable CPU, GPU, and host platform identifiers from [SystemStats].

## Human-readable hardware and host identifiers for the local machine.
Class is HardwareInfo{
	replace [String] is namespace: ['base', 'sys'];

	## CPU model name.
	String is cpuModel: '';
	## Primary GPU model name.
	String is gpuModel: '';
	## Operating system display name.
	String is osName: '';
	## Hostname of the machine.
	String is hostname: '';
	## Kernel release string.
	String is kernel: '';
	## CPU architecture identifier (e.g. `'x86_64'`, `'aarch64'`).
	String is arch: '';
}
