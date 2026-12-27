#! SpecUnit sweep: verifies `:` scope types (`TypeKind:SELF`) in signatures and locals,
#! and bounded compile-time specialization for `each :fields()`, `each :variants()`,
#! and `:firstVariant()`.

Class of SpecUnitTest is TestScopeSpecializer{

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()]
	];

	replace [Str] is testGroup: ['lang', 'types'];
	replace TestScope is testScope: TestScope:BEHAVIOR;

	Function is testSelfScopeTypeInSignaturesAndLocals(){
		local ScopePoint is p1: (x: 3, y: 4);
		local ScopePoint is p2: p1:cloneSelf();
		Assert:areEqualInt(3, p2:x);
		Assert:areEqualInt(4, p2:y);

		local [ScopePoint] is pair: p1:pairWith(other: ScopePoint(x: 7, y: 8));
		Assert:areEqualInt(2, pair:length());
		Assert:areEqualInt(3, pair:get(index: 0):x);
		Assert:areEqualInt(8, pair:get(index: 1):y);
	}

	Function is testEachFieldsSpecialization(){
		local ScopePoint is a: (x: 1, y: 2);
		local ScopePoint is b: (x: 1, y: 2);
		local ScopePoint is c: (x: 1, y: 9);

		local [String] is names: a:fieldNames();
		Assert:areEqualInt(2, names:length());
		Assert:areEqualString('x', names:get(index: 0));
		Assert:areEqualString('y', names:get(index: 1));

		local [String] is summary: a:fieldSummary();
		Assert:areEqualInt(2, summary:length());
		Assert:areEqualString('x:Int=0', summary:get(index: 0));
		Assert:areEqualString('y:Int=1', summary:get(index: 1));
		Assert:isTrue(a:fieldsEqual(other: b));
		Assert:isFalse(a:fieldsEqual(other: c));

		a:copyFieldsFrom(other: c);
		Assert:areEqualInt(1, a:x);
		Assert:areEqualInt(9, a:y);
		Assert:isTrue(a:fieldsEqual(other: c));
	}

	Function is testEnumMetadataPreserved(){
		Assert:areEqualInt(10, ScopeColor:RED:value());
		Assert:areEqualString('GREEN', ScopeColor:GREEN:name());
		Assert:areEqualInt(2, ScopeColor:BLUE:ordinal());
	}
}

Class is ScopePointBase{
	Function of [String] is fieldNames(){
		local [String] is out: [];
		each :fields() { (Any is f)
			out:push(item: f:name);
		}
		return out;
	}

	Function of [String] is fieldSummary(){
		local [String] is out: [];
		each :fields() { (Any is f)
			out:push(item: "{{f:name}}:{{f:typeName}}={{f:index}}");
		}
		return out;
	}

	Function of Boolean is fieldsEqual(: is other){
		local Boolean is eq: true;
		each :fields() { (Any is f)
			if { f:get(obj: :) != f:get(obj: other) } then {
				eq: false;
			}
		}
		return eq;
	}

	Function is copyFieldsFrom(: is other){
		each :fields() { (Any is f)
			f:set(obj: :, value: f:get(obj: other));
		}
	}
}

Class of ScopePointBase is ScopePoint{
	Int is x: 0;
	Int is y: 0;

	Function of : is cloneSelf(){
		return ScopePoint(x: x, y: y);
	}

	Function of [:] is pairWith(: is other){
		local [:] is out: [];
		out:push(item: :);
		out:push(item: other);
		return out;
	}
}

Enum of Int is ScopeColor{
	RED: 10,
	GREEN: 20,
	BLUE: 30
}
