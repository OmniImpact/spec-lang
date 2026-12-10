#! specunit: suite
#! Unit tests for base:math, base:text, and base:unicode stdlib packages.

Class of SpecUnitTest is TestMathTextUnicode{
	replace [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		['base', 'math', as Math()],
		['base', 'text', [Patch, TextEdit]],
		['base', 'unicode', Unicode]
	];

	replace [Str] is testGroup: ['stdlib', 'math'];
	replace TestScope is testScope: TestScope:SURFACE;

	Function is testMathBasics(){
		Assert:areEqualInt(5, Math:clamp(val: 12, minVal: 0, maxVal: 5));
		Assert:areEqualInt(0, Math:clamp(val: -3, minVal: 0, maxVal: 5));
		Assert:areEqualInt(7, Math:max(a: 3, b: 7));
		Assert:areEqualInt(3, Math:min(a: 3, b: 7));
		Assert:isTrue(Math:sqrt(value: 9.0) > 2.99 && Math:sqrt(value: 9.0) < 3.01);
	}

	Function is testTextPatchAndEdits(){
		local String is before: "line1\nold\nline3\n";
		local String is after: "line1\nnew\nline3\n";
		local Patch is p: Patch():diff(oldPath: 'demo.spec', newPath: 'demo.spec', original: before, updated: after);
		local String is unified: p:toUnifiedString();
		Assert:isTrue(unified:contains(needle: '-old'));
		Assert:isTrue(unified:contains(needle: '+new'));

		local TextEdit is ed: (startLine: 2, startCol: 0, endLine: 2, endCol: 3, newText: 'new');
		Assert:areEqualInt(2, ed:startLine);
		Assert:areEqualString('new', ed:newText);
	}

	Function is testUnicodeCategories(){
		local Unicode is u: ();
		Assert:isTrue(u:isLetter(cp: 65));
		Assert:isTrue(u:isDigit(cp: 53));
		Assert:isFalse(u:isDigit(cp: 65));
		Assert:areEqualString('abc', u:toLower(s: 'ABC'));
		Assert:areEqualString('ABC', u:toUpper(s: 'abc'));
	}
}
