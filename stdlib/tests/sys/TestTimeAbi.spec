#! specunit: suite
#! Runtime tests for `base:sys:Time` backed by `base:sysabi:{linux,macos,windows}` (`TimeAbi`).

Class of SpecUnitTest is TestTimeAbi{
	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, Assert]],
		['base', 'sys', as Time()],
		['base', 'sysabi', 'c', TimeMath]
	];

	replace [Str] is testGroup: ['sys', 'time'];
	replace TestScope is testScope: TestScope:BEHAVIOR;

	Function is testMonotonicAndSleep(){
		local Int is t0: Time:monotonicNs();
		Assert:isTrue(t0 > 0);
		Time:sleepMs(ms: 15);
		local Int is t1: Time:monotonicNs();
		Assert:isTrue(t1 >= t0 + 10000000);
	}

	Function is testWallClockEpoch(){
		local Int is sec: Time:nowSec();
		local Int is ms: Time:nowMs();
		local Int is ns: Time:nowNs();
		Assert:isTrue(sec > 1577836800);
		Assert:isTrue(ms / 1000 >= sec - 1);
		Assert:isTrue(ns / 1000000000 >= sec - 1);
	}

	Function is testLocalOffsetAndCivilDays(){
		Assert:areEqualInt(0, TimeMath:daysFromCivil(y: 1970, m: 1, d: 1));
		Assert:areEqualInt(10957, TimeMath:daysFromCivil(y: 2000, m: 1, d: 1));
		local Int is off: Time:localOffsetSec(epochSec: 1700000000);
		Assert:isTrue(off >= -43200 && off <= 50400);
		Assert:areEqualInt(0, off % 900);
	}
}
