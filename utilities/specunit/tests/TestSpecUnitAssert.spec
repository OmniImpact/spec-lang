#! Unit tests for Assert passing and failing CheckRecord semantics.

Class of SpecUnitTest is TestSpecUnitAssert{

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, SpecUnitState, CheckRecord]],
		['specunit', as Assert()],
		['base', 'core', SpecError],
		['base', 'struct', Array]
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
		Assert:areEqualBoolean(true, true);
		Assert:areEqualFloat(1.0, 1.0000001);
		Assert:areEqualString('spec', 'spec');
		Assert:areNotEqualString('spec', 'other');
		Assert:contains(text: 'hello spec', needle: 'spec');
		Assert:notContains(text: 'hello spec', needle: 'java');
		Assert:areClose(expected: 1.0, actual: 1.005, delta: 0.01);
		Assert:isGreaterInt(actual: 10, threshold: 5);
		Assert:isLessInt(actual: 3, threshold: 5);
		Assert:isAtLeastInt(actual: 5, min: 5);
		Assert:isAtMostInt(actual: 5, max: 5);
		Assert:isTrue(true);
		Assert:isFalse(false);
		local Array of Int is a1: Array([1, 2]);
		local Array of Int is a2: a1;
		local Array of Int is a3: Array([1, 2]);
		Assert:areSame(expected: a1, actual: a2);
		Assert:areNotSame(notExpected: a1, actual: a3);
		Assert:raisesError(action: {
			raiseError(error: SpecError(kind: 'test', description: 'boom'));
		}, expect: 'boom');
	}

	Function is testFailingAssertionsRecordDiagnostics(){
		local CheckRecord is eqInt: :captureCheck(act: {
			Assert:areEqualInt(10, 20);
		});
		Assert:isFalse(eqInt:ok);
		Assert:contains(text: eqInt:msg, needle: 'expected 10, got 20');

		local CheckRecord is neqInt: :captureCheck(act: {
			Assert:areNotEqualInt(7, 7);
		});
		Assert:isFalse(neqInt:ok);
		Assert:contains(text: neqInt:msg, needle: 'anything but 7');

		local CheckRecord is eqBool: :captureCheck(act: {
			Assert:areEqualBoolean(true, false);
		});
		Assert:isFalse(eqBool:ok);
		Assert:contains(text: eqBool:msg, needle: 'areEqualBoolean');

		local CheckRecord is eqFloat: :captureCheck(act: {
			Assert:areEqualFloat(1.0, 2.0);
		});
		Assert:isFalse(eqFloat:ok);
		Assert:contains(text: eqFloat:msg, needle: 'areEqualFloat');

		local CheckRecord is eqStr: :captureCheck(act: {
			Assert:areEqualString('abc', 'xyz');
		});
		Assert:isFalse(eqStr:ok);
		Assert:contains(text: eqStr:msg, needle: "expected 'abc', got 'xyz'");

		local CheckRecord is neqStr: :captureCheck(act: {
			Assert:areNotEqualString('abc', 'abc');
		});
		Assert:isFalse(neqStr:ok);
		Assert:contains(text: neqStr:msg, needle: 'areNotEqualString');

		local CheckRecord is contFail: :captureCheck(act: {
			Assert:contains(text: 'hello', needle: 'world');
		});
		Assert:isFalse(contFail:ok);
		Assert:contains(text: contFail:msg, needle: "to contain 'world'");

		local CheckRecord is ncontFail: :captureCheck(act: {
			Assert:notContains(text: 'hello', needle: 'ell');
		});
		Assert:isFalse(ncontFail:ok);
		Assert:contains(text: ncontFail:msg, needle: "not to contain 'ell'");

		local CheckRecord is closeFail: :captureCheck(act: {
			Assert:areClose(expected: 1.0, actual: 1.5, delta: 0.1);
		});
		Assert:isFalse(closeFail:ok);
		Assert:contains(text: closeFail:msg, needle: 'areClose');

		local CheckRecord is gtFail: :captureCheck(act: {
			Assert:isGreaterInt(actual: 2, threshold: 5);
		});
		Assert:isFalse(gtFail:ok);
		Assert:contains(text: gtFail:msg, needle: '2 > 5');

		local CheckRecord is ltFail: :captureCheck(act: {
			Assert:isLessInt(actual: 5, threshold: 2);
		});
		Assert:isFalse(ltFail:ok);
		Assert:contains(text: ltFail:msg, needle: '5 < 2');

		local CheckRecord is minFail: :captureCheck(act: {
			Assert:isAtLeastInt(actual: 4, min: 5);
		});
		Assert:isFalse(minFail:ok);
		Assert:contains(text: minFail:msg, needle: '4 >= 5');

		local CheckRecord is maxFail: :captureCheck(act: {
			Assert:isAtMostInt(actual: 6, max: 5);
		});
		Assert:isFalse(maxFail:ok);
		Assert:contains(text: maxFail:msg, needle: '6 <= 5');

		local Array of Int is x: Array([1]);
		local Array of Int is y: Array([1]);
		local CheckRecord is sameFail: :captureCheck(act: {
			Assert:areSame(expected: x, actual: y);
		});
		Assert:isFalse(sameFail:ok);
		Assert:contains(text: sameFail:msg, needle: 'areSame');

		local CheckRecord is notSameFail: :captureCheck(act: {
			Assert:areNotSame(notExpected: x, actual: x);
		});
		Assert:isFalse(notSameFail:ok);
		Assert:contains(text: notSameFail:msg, needle: 'areNotSame');

		local CheckRecord is noErrFail: :captureCheck(act: {
			Assert:raisesError(action: {}, expect: 'boom');
		});
		Assert:isFalse(noErrFail:ok);
		Assert:contains(text: noErrFail:msg, needle: 'expected SpecError to be raised');

		local CheckRecord is wrongErrFail: :captureCheck(act: {
			Assert:raisesError(action: {
				raiseError(error: SpecError(kind: 'test', description: 'actual'));
			}, expect: 'expected');
		});
		Assert:isFalse(wrongErrFail:ok);
		Assert:contains(text: wrongErrFail:msg, needle: "containing 'expected'");

		local CheckRecord is explicitFail: :captureCheck(act: {
			Assert:fail(message: 'boom');
		});
		Assert:isFalse(explicitFail:ok);
		Assert:contains(text: explicitFail:msg, needle: 'boom');
	}
}
