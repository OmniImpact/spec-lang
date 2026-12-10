#! specunit: suite
#! Unit tests for base:wardrobe:TextDocument (headless line splitting, span edits, selection ranges).

Class of SpecUnitTest is TestTextDocument{
	replace [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		['base', 'struct', Array],
		['base', 'wardrobe', TextDocument]
	];

	replace [Str] is testGroup: ['stdlib', 'wardrobe'];
	replace TestScope is testScope: TestScope:SURFACE;

	Function is testSplitJoinAndExtractRange(){
		local TextDocument is doc: (text: "alpha\r\nbeta\ngamma");
		Assert:areEqualInt(3, doc:lineCount());
		Assert:areEqualString('alpha', doc:lineAt(index: 0));
		Assert:areEqualString('beta', doc:lineAt(index: 1));
		Assert:areEqualString('gamma', doc:lineAt(index: 2));
		Assert:areEqualString("alpha\nbeta\ngamma", doc:toText());

		local Array of Int is ord: doc:orderedRange(anchorLine: 2, anchorCol: 2, curLine: 0, curCol: 3);
		Assert:areEqualInt(0, ord:get(index: 0));
		Assert:areEqualInt(3, ord:get(index: 1));
		Assert:areEqualString("ha\nbeta\nga", doc:extractRange(sl: 0, sc: 3, el: 2, ec: 2));
	}

	Function is testSingleAndMultiLineSpanEdits(){
		local TextDocument is doc: (text: "hello world\nsecond line");
		local Array of Int is r1: doc:applySpanEdit(sl: 0, sc: 6, el: 0, ec: 11, replacement: 'spec');
		Assert:areEqualInt(0, r1:get(index: 0));
		Assert:areEqualInt(10, r1:get(index: 1));
		Assert:areEqualString('hello spec', doc:lineAt(index: 0));

		local Array of Int is r2: doc:applySpanEdit(sl: 0, sc: 5, el: 1, ec: 6, replacement: "!\nnew\n");
		Assert:areEqualInt(2, r2:get(index: 0));
		Assert:areEqualInt(0, r2:get(index: 1));
		Assert:areEqualInt(3, doc:lineCount());
		Assert:areEqualString('hello!', doc:lineAt(index: 0));
		Assert:areEqualString('new', doc:lineAt(index: 1));
		Assert:areEqualString(' line', doc:lineAt(index: 2));
	}
}
