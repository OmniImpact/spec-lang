#! Package base:sys
#! Immutable host runtime status snapshot (uptime and load averages) from [SystemStats].

## Live host uptime and 1/5/15-minute load averages.
Class is HostStatus{
	replace [String] is namespace: ['base', 'sys'];

	## System uptime in whole seconds.
	Int is uptimeSec: 0;
	## 1-minute system load average (formatted, e.g. `'0.42'`).
	String is load1: '';
	## 5-minute system load average (formatted, e.g. `'0.38'`).
	String is load5: '';
	## 15-minute system load average (formatted, e.g. `'0.31'`).
	String is load15: '';
}
