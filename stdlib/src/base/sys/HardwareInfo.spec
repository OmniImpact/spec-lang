#! Package base:sys
#! Immutable CPU and GPU model identifiers from [SystemStats].

## Human-readable hardware model names for the active CPU and primary GPU.
Class is HardwareInfo{
	replace [String] is namespace: ['base', 'sys'];

	String is cpuModel: '';
	String is gpuModel: '';
	String is osName: '';
}
