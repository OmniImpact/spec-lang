#! Unit tests for Assert passing and failing CheckRecord semantics.

Class of SpecUnitTest is TestSpecUnitAssert{

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, SpecUnitState, CheckRecord]],
		['specunit', as Assert()]
	];

	replace [Str] is testGroup: ['utilities', 'specunit', 'assert'];
	replace TestScope is testScope: TestScope:STRUCTURE;

	local Function of CheckRecord is captureCheck(Function is act){
		local Int is before: SpecUnitState:checks:length();
		act();
		local CheckRecord is rec: SpecUnitState:checks:get(index: before);
		while { SpecUnitState:checks:length() > before } {
			SpecUnitState:checks:removeAt(index: SpecUnitState:checks:length() - 1, default: rec);
		}
		return rec;
	}

	Function is testPassingAssertions(){
		Assert:areEqualInt(42, 42);
		Assert:areNotEqualInt(1, 2);
		Assert:areEqualString('spec', 'spec');
		Assert:areClose(expected: 1.0, actual: 1.005, delta: 0.01);
		Assert:isTrue(true);
		Assert:isFalse(false);
	}

	Function is testFailingAssertionsRecordDiagnostics(){
		local CheckRecord is eqInt: :captureCheck(act: {
			Assert:areEqualInt(10, 20);
		});
		Assert:isFalse(eqInt:ok);
		Assert:isTrue(eqInt:msg:contains(needle: 'expected 10, got 20'));

		local CheckRecord is neqInt: :captureCheck(act: {
			Assert:areNotEqualInt(7, 7);
		});
		Assert:isFalse(neqInt:ok);
		Assert:isTrue(neqInt:msg:contains(needle: 'anything but 7'));

		local CheckRecord is eqStr: :captureCheck(act: {
			Assert:areEqualString('abc', 'xyz');
		});
		Assert:isFalse(eqStr:ok);
		Assert:isTrue(eqStr:msg:contains(needle: "expected 'abc', got 'xyz'"));

		local CheckRecord is closeFail: :captureCheck(act: {
			Assert:areClose(expected: 1.0, actual: 1.5, delta: 0.1);
		});
		Assert:isFalse(closeFail:ok);
		Assert:isTrue(closeFail:msg:contains(needle: 'areClose'));

		local CheckRecord is explicitFail: :captureCheck(act: {
			Assert:fail(message: 'boom');
		});
		Assert:isFalse(explicitFail:ok);
		Assert:areEqualString('boom', explicitFail:msg);
	}
}
