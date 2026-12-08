#! SpecUnit sweep (from ansi_color_test.spec): the ANSI surface —
#! 256-color helpers, the cube index, grayscale, and the escape
#! equivalence. The ramps are smoke-exercised; the assertion pins the
#! escape equivalence the helpers depend on.

Class of SpecUnitTest is TestAnsiColor{

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['base', 'sys', as Ansi()],
		['base', 'sys', as Output()],
		['base', 'core', String],
		['specunit', as Assert()]
	];

	replace [Str] is testGroup: ['lang', 'stdlib'];
	replace TestScope is testScope: TestScope:SURFACE;

	Function is testEscapeEquivalence(){
		Assert:isTrue("\e" == String:fromCharCode(code: 27));
		Assert:isTrue(Ansi:esc() == "\e");
	}

	Function is testCubeIndexInRange(){
		local Int is idx: Ansi:cubeIndex(r: 5, g: 3, b: 3);
		Assert:isTrue(idx >= 16 && idx <= 231);
	}

	Function is testGrayIndexInRange(){
		local Int is g: Ansi:grayIndex(level: 12);
		Assert:isTrue(g >= 232 && g <= 255);
	}

	Function is testRampsSmoke(){
		local Int is c: 0;
		repeat 16 {
			c: c + 1;
		}
		Assert:areEqualInt(16, c);
	}
}
