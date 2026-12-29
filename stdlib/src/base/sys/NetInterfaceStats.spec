#! Package base:sys
#! Immutable network interface counter snapshot from [SystemStats].

## Cumulative receive/transmit byte counters and link status for a single network interface.
Class is NetInterfaceStats{
	replace [String] is namespace: ['base', 'sys'];

	## OS network interface name (e.g. `'enp5s0'`, `'wlan0'`, `'eth0'`).
	String is name: '';
	## Cumulative bytes received since boot.
	Int is rxBytes: 0;
	## Cumulative bytes transmitted since boot.
	Int is txBytes: 0;
	## `true` when the interface link operational state is up.
	Boolean is isUp: false;
	## Link speed in Mbps, or `0` if unavailable.
	Int is speedMbps: 0;
	## Cumulative packets received since boot.
	Int is rxPackets: 0;
	## Cumulative packets transmitted since boot.
	Int is txPackets: 0;
	## Cumulative receive errors since boot.
	Int is rxErrors: 0;
	## Cumulative transmit errors since boot.
	Int is txErrors: 0;
	## Cumulative received packets dropped since boot.
	Int is rxDrops: 0;
	## Cumulative transmitted packets dropped since boot.
	Int is txDrops: 0;
	## Hardware MAC address (`''` if unavailable).
	String is mac: '';
	## Primary IPv4 address (`''` if unavailable).
	String is ipv4: '';
	## Primary IPv6 address (`''` if unavailable).
	String is ipv6: '';
}
