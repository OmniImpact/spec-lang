#! Package testform
#! SpecUnit tests for Phase 5 inline value `Form`s (copy-by-value, Option 2 lvalue mutation,
#! structural equality, and SpecObjPlugin/checker contract enforcement).

Class of SpecUnitTest is TestForm{
	replace [String] is namespace: ['testform'];

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]]
	];

	replace [Str] is testGroup: ['lang', 'form'];
	replace TestScope is testScope: TestScope:SURFACE;

	Function is testCopyByValueAndLvalueMutation(){
		local FormPt is a: (x: 3.0, y: 4.0);
		local FormPt is b: a;
		b:x: 99.0;
		Assert:areClose(3.0, a:x, 0.0001);
		Assert:areClose(4.0, a:y, 0.0001);
		Assert:areClose(99.0, b:x, 0.0001);
		Assert:areClose(25.0, a:lengthSq(), 0.0001);
	}

	Function is testStructuralEqualityAndNestedForms(){
		local FormPt is p1: (x: 1.0, y: 2.0);
		local FormPt is p2: (x: 1.0, y: 2.0);
		local FormPt is p3: (x: 1.0, y: 3.0);
		Assert:isTrue(p1 == p2);
		Assert:isFalse(p1 != p2);
		Assert:isTrue(p1 != p3);
		Assert:isFalse(p1 == p3);

		local FormSeg is s1: (start: p1, end: p3);
		local FormSeg is s2: (start: p2, end: p3);
		Assert:isTrue(s1 == s2);
		s2:start:x: 50.0;
		s2:end:y: 77.0;
		Assert:isTrue(s1 != s2);
		Assert:areClose(1.0, p1:x, 0.0001);
		Assert:areClose(1.0, p2:x, 0.0001);
		Assert:areClose(3.0, p3:y, 0.0001);
		Assert:areClose(3.0, s1:end:y, 0.0001);
	}

	held Function of Float is mutateParamCopy(FormPt is p){
		p:x: 123.0;
		return p:x;
	}

	Function is testFormParamPassedByValue(){
		local FormPt is orig: (x: 7.0, y: 8.0);
		local Float is res: TestForm:mutateParamCopy(p: orig);
		Assert:areClose(123.0, res, 0.0001);
		Assert:areClose(7.0, orig:x, 0.0001);
	}

	Function is testClassFieldFormInPlaceWrite(){
		local FormHolder is h: (pos: FormPt(x: 2.0, y: 5.0));
		h:pos:x: 12.0;
		Assert:areClose(12.0, h:pos:x, 0.0001);
		Assert:areClose(5.0, h:pos:y, 0.0001);
	}

	Function is testFormCannotInherit(){
		local String is src: '''
Class is Base{
	Int is v: 0;
}
Form of Base is BadForm{
	Int is x: 0;
}
Class is App{
	replace Function is init(){}
}
''';
		Assert:compilerRejects(source: src, expect: "cannot extend 'Base'");
	}

	Function is testFormWithStringAndImmutableFields(){
		local String is s1: 'hel' . 'lo';
		local String is s2: 'he' . 'llo';
		local FormSpan is a: (file: s1, line: 42);
		local FormSpan is b: (file: s2, line: 42);
		local FormSpan is c: a;
		Assert:isTrue(a == b);
		Assert:isFalse(a != b);
		c:line: 99;
		Assert:areEqualInt(42, a:line);
		Assert:areEqualInt(99, c:line);
		Assert:isTrue(a != c);
	}

	Function is testFormRejectsMutableClassField(){
		local String is src: '''
Class is MutBox{
	Int is v: 0;
	Function is inc(){ v: v + 1; }
}
Form is BadForm{
	MutBox is box: ();
}
Class is App{
	replace Function is init(){}
}
''';
		Assert:compilerRejects(source: src, expect: "mutable or unsupported type 'MutBox'");
	}

	Function is testFormRejectsCycle(){
		local String is src: '''
Form is A{
	B is b;
}
Form is B{
	A is a;
}
Class is App{
	replace Function is init(){}
}
''';
		Assert:compilerRejects(source: src, expect: 'recursive value cycle');
	}

	Function is testFormMethodIsReadOnly(){
		local String is src: '''
Form is Pt{
	Float is x: 0.0;
	Function is bad(){
		x: 1.0;
	}
}
Class is App{
	replace Function is init(){}
}
''';
		Assert:compilerRejects(source: src, expect: 'Form methods are read-only');
	}

	Function is testFormRejectsTempFieldWrite(){
		local String is src: '''
Form is Pt{
	Float is x: 0.0;
}
Class is App{
	held Function of Pt is make(){ return Pt(x: 1.0); }
	replace Function is init(){
		App:make():x: 2.0;
	}
}
''';
		Assert:compilerRejects(source: src, expect: "Cannot mutate field 'x' on temporary Form value 'Pt'");
	}

	Function is testFormRejectsChainedTempWrite(){
		local String is src: '''
Form is Pt{
	Float is x: 0.0;
}
Form is Seg{
	Pt is start: ();
}
Class is App{
	replace Function is init(){
		Seg(start: Pt(x: 1.0)):start:x: 2.0;
	}
}
''';
		Assert:compilerRejects(source: src, expect: "Cannot mutate field 'x' on temporary Form value 'Pt'");
	}

	Function is testFormRejectsReadOnlyCycle(){
		local String is src: '''
Form is BadNode{
	<<BadNode>> is next;
}
Class is App{
	replace Function is init(){}
}
''';
		Assert:compilerRejects(source: src, expect: "recursive value cycle");
	}

	Function is testFormRejectsIncrementInMethod(){
		local String is src: '''
Form is Counter{
	Int is n: 0;
	Function is bump(){
		n++;
	}
}
Class is App{
	replace Function is init(){}
}
''';
		Assert:compilerRejects(source: src, expect: "Form methods are read-only");
	}
}

Form is FormPt{
	replace [String] is namespace: ['testform'];

	Float is x: 0.0;
	Float is y: 0.0;

	Function of Float is lengthSq(){
		return x * x + y * y;
	}
}

Form is FormSeg{
	replace [String] is namespace: ['testform'];

	FormPt is start: ();
	FormPt is end: ();
}

Class is FormHolder{
	replace [String] is namespace: ['testform'];

	FormPt is pos: ();
}

Form is FormSpan{
	replace [String] is namespace: ['testform'];

	String is file: '';
	Int is line: 0;
}
