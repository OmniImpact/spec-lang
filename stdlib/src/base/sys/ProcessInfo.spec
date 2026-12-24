#! Package base:sys
#! Snapshot record describing a running OS process.

## Immutable snapshot entry returned by [Process:listProcesses].
Class is ProcessInfo{
	replace [String] is namespace: ['base', 'sys'];

	Int is pid: 0;
	Int is ppid: 0;
	String is name: '';
	String is user: '';
	String is group: '';
}
