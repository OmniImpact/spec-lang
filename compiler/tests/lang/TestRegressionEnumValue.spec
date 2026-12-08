#! Package examples:regression
#! SpecUnit sweep (from regression_enum_value_test.spec): tracks compiler
#! regressions for explicitly backed Enum values.

## Regression: Enum of Int must honor explicit variant values.
##
## Compiler issue being guarded:
## DeclarationGenerator emitted sequential ordinal indices for every non-
## string-backed enum (`HttpStatus_OK = 0, HttpStatus_NOT_FOUND = 1, ...`)
## even when the parser recorded an explicit initializer (`OK: 200`).
## For Enum of Int, value() returns the raw C enum constant, so
## HttpStatus:OK:value() yielded 0 instead of the declared 200. Only the
## string-backed path honored initializers before the fix.
##
## Status: PASSING (regression resolved; guarded by this file).

Class of SpecUnitTest is TestRegressionEnumValue{

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'sys', as Output()]
	];

	replace List of Str is testGroup: ['lang', 'types'];
	replace TestScope is testScope: TestScope:DEEP;

	## The regression: explicit Int backing values must survive codegen.
	Function is testBackedIntEnumValues(){
		local Int is okCode: HttpStatus:OK:value();
		Assert:areEqualInt(200, okCode);

		local Int is nfCode: HttpStatus:NOT_FOUND:value();
		Assert:areEqualInt(404, nfCode);
	}

	## Controls: variant name reflection, declaration-order ordinal
	## independent of the backing value, and unbacked enum ordinal.
	Function is testNameAndOrdinalControls(){
		local String is okName: HttpStatus:OK:name();
		Assert:areEqualString('OK', okName);

		local Int is nfOrdinal: HttpStatus:NOT_FOUND:ordinal();
		Assert:areEqualInt(1, nfOrdinal);

		local Int is highOrdinal: Priority:HIGH:ordinal();
		Assert:areEqualInt(1, highOrdinal);
	}

	## Control: string-backed enums already honor initializers.
	Function is testStringBackedEnumValue(){
		local LogLevel is lvl: LogLevel:INFO;
		local String is lvlValue: lvl:value();
		Assert:areEqualString('INF', lvlValue);
	}

	Function of Priority is pickPriority(Boolean is high){
		if { high } then { return Priority:HIGH; }
		return Priority:LOW;
	}

	## Regression: plain unit enum variants are singletons so `==`/`!=`
	## compare true by identity and `Enum:VARIANT:ordinal()` type-checks.
	Function is testUnitEnumEqualityAndDirectOrdinal(){
		Assert:isTrue(Priority:LOW == Priority:LOW);
		Assert:isTrue(Priority:HIGH == Priority:HIGH);
		Assert:isFalse(Priority:LOW == Priority:HIGH);
		Assert:isTrue(Priority:LOW != Priority:HIGH);
		Assert:areEqualInt(0, Priority:LOW:ordinal());
		Assert:areEqualInt(1, Priority:HIGH:ordinal());
		Assert:isTrue(:pickPriority(high: true) == Priority:HIGH);
		Assert:isTrue(:pickPriority(high: false) == Priority:LOW);
		local [Priority] is list: [Priority:LOW, Priority:HIGH];
		Assert:isTrue(list:get(index: 0) == Priority:LOW);
		Assert:isTrue(list:get(index: 1) == Priority:HIGH);
	}
}

Enum of Int is HttpStatus {
	OK: 200,
	NOT_FOUND: 404
}

Enum of String is LogLevel {
	DEBUG: 'DBG',
	INFO: 'INF'
}

Enum is Priority {
	LOW,
	HIGH
}
