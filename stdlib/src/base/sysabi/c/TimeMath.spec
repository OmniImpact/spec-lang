#! Package base:sysabi:c
#! Cross-platform civil-calendar and `struct tm` offset helpers shared by OS `TimeAbi` providers.

Class is TimeMath{
	replace [String] is namespace: ['base', 'sysabi', 'c'];

	merge [[String]] is using: [
		['base', 'sys', as Mem()]
	];

	## Howard Hinnant's civil-date-to-days algorithm (days since 1970-01-01).
	held Function of Int is daysFromCivil(Int is y, Int is m, Int is d){
		local Int is yr: y;
		if { m <= 2 } then { yr: yr - 1; }
		local Int is era: if({ yr >= 0 }, { yr }, { yr - 399 }) / 400;
		local Int is yoe: yr - era * 400;
		local Int is mp: m + if({ m > 2 }, { -3 }, { 9 });
		local Int is doy: (153 * mp + 2) / 5 + d - 1;
		local Int is doe: yoe * 365 + yoe / 4 - yoe / 100 + doy;
		return era * 146097 + doe - 719468;
	}

	## Computes `localSec - utcSec` from two `struct tm` buffers whose first 6 fields are
	## `Int32` (`tm_sec`, `tm_min`, `tm_hour`, `tm_mday`, `tm_mon`, `tm_year`).
	held Function of Int is offsetFromTm(RawPtr is localTm, RawPtr is utcTm){
		local Int is lp: localTm as Int;
		local Int is up: utcTm as Int;
		local Int is lDays: TimeMath:daysFromCivil(
			y: Mem:loadS32(ptr: lp, byteOffset: 20) + 1900,
			m: Mem:loadS32(ptr: lp, byteOffset: 16) + 1,
			d: Mem:loadS32(ptr: lp, byteOffset: 12)
		);
		local Int is uDays: TimeMath:daysFromCivil(
			y: Mem:loadS32(ptr: up, byteOffset: 20) + 1900,
			m: Mem:loadS32(ptr: up, byteOffset: 16) + 1,
			d: Mem:loadS32(ptr: up, byteOffset: 12)
		);
		local Int is lSec: lDays * 86400
			+ Mem:loadS32(ptr: lp, byteOffset: 8) * 3600
			+ Mem:loadS32(ptr: lp, byteOffset: 4) * 60
			+ Mem:loadS32(ptr: lp, byteOffset: 0);
		local Int is uSec: uDays * 86400
			+ Mem:loadS32(ptr: up, byteOffset: 8) * 3600
			+ Mem:loadS32(ptr: up, byteOffset: 4) * 60
			+ Mem:loadS32(ptr: up, byteOffset: 0);
		return lSec - uSec;
	}
}
