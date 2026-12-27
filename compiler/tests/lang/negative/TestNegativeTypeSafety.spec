Class of SpecUnitTest is TestNegativeTypeSafety{
	replace [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'struct', Array]
	];

	replace [Str] is testGroup: ['lang', 'negative'];
	replace TestScope is testScope: TestScope:BEHAVIOR;

	Function is testSyntaxAndParseErrors(){
		Assert:compilerRejects(
			source: '''
Class is InvalidHexLiteral{
	local Int is mask: 0xGG;
}
''',
			expect: 'Invalid digit in base-16 number literal'
		);

		Assert:compilerRejects(
			source: '''
Class is N24FunctionColonSyntax{
	replace Function is init(Map of String is args){
		local Function:Int is fn: { 42 };
	}
}
''',
			expect: "Function type must use 'Function of <Ret>' or 'Function[<Arg>, <Ret>]', not colon syntax."
		);

		Assert:compilerRejects(
			source: '''
Class is RemovedEmptyMapLit{
	replace Function is init(){
		local Map of Int is m: [:];
	}
}
''',
			expect: "Empty map literal '[:]' has been removed; use 'Table()' or 'Map()' instead."
		);

		Assert:compilerRejects(
			source: '''
Enum of Int is ZeroFieldColor{
	RED: 1,
	BLUE: 2
}
Class is NoSynthesizedBackingField{
	Function of Int is bad(){
		return ZeroFieldColor:RED:_backing;
	}
}
''',
			expect: "Member '_backing' does not exist on 'ZeroFieldColor'"
		);
	}

	Function is testFieldAndCollectionTypeMismatches(){
		Assert:compilerRejectsAll(
			source: '''
Class is NarrowFloatField{
	local Int is samples: 3.7;
}
Class is ArrayElementMismatch{
	local Array of Int is flags: Array(['on', 'off']);
}
Class is StrictListNotArray{
	local Array of Int is nums: [1, 2, 3];
}
Class is MapValueMismatch{
	local [String: Int] is ages: ['ana': 'ten'];
}
Class is IncompatibleArrayElements{
	replace Function is init(Map of String is args){
		local Int is n: [1, 'mixed']:length();
	}
}
Class is BareListGuard{
	replace Function is init(Map of String is args){
		local List is bare;
	}
}
Class is ArrayDefaultMismatch{
	replace [[String]] is using: [
		['base', 'struct', Array]
	];
	replace Function is init(){
		local Array of Int is nums: Array([1, 2, 3]);
		local Int is v: nums:get(index: 0, default: 'bad');
	}
}
Class is MapDefaultMismatch{
	replace [[String]] is using: [
		['base', 'struct', Map]
	];
	replace Function is init(){
		local Map of Int is ages: (table: ['a': 1]);
		local Int is v: ages:get(key: 'a', default: 'bad');
	}
}
''',
			expects: Array([
				"cannot assign 'Float' to 'Int'",
				"Cannot assign 'List of String' to 'List of Int'",
				"cannot assign 'List of Int' to 'Array of Int'",
				"Cannot assign 'Table[String, String]' to 'Table[String, Int]'",
				'Incompatible array element types',
				'Bare List type requires',
				"Argument 'default' in 'Array:get' expects 'Int', got 'String'",
				"Argument 'default' in 'Map:get' expects 'Int', got 'String'"
			])
		);
	}

	Function is testByteBitwiseAndNumericOperators(){
		Assert:compilerRejectsAll(
			source: '''
Class is NumericOperatorErrors{
	replace Function is init(Map of String is args){
		local Byte is direct: 5;
		local Byte is fromString: 'hello' as Byte;
		local Int is badBit: 'oops' & 1;
		local Int is badComplement: ~2.5;

		local String is s: 'm';
		local Int is n: 5;
		local Boolean is relBad: s >= n;

		local Int is si: -1;
		local UInt8 is u8: 1 as UInt8;
		local Boolean is cmpBad: si < u8;

		local UInt32 is u32: 1000 as UInt32;
		local UInt8 is widBad: u8 + u32;

		local UInt8 is addBad: u8 + 1;

		local UInt32 is mask: 255 as UInt32;
		local UInt32 is bitMix: mask & 15;
	}
}
''',
			expects: Array([
				"cannot assign 'Int' to 'Byte'",
				"Cannot cast 'String' to 'Byte'",
				"Bitwise operator '&' requires Int operands",
				"Bitwise complement '~' requires an Int operand",
				'requires two Comparable operands',
				"Operator '<' cannot mix 'Int' and 'UInt8'",
				"Operator '+' cannot mix 'UInt8' and 'UInt32'",
				"Operator '+' cannot mix 'UInt8' and 'Int'",
				"Operator '&' cannot mix 'UInt32' and 'Int'"
			])
		);
	}

	Function is testCallsControlFlowAndMatchErrors(){
		Assert:compilerRejectsAll(
			source: '''
Enum is TransportMode{
	CAR,
	BIKE
}
Enum is Maybe of T {
	Some(T is value),
	None
}
Class is StrictAnimal{
	Function of String is speak(){
		return '...';
	}
}
Class of StrictAnimal is StrictDog{
	Function of String is fetch(){
		return 'ball';
	}
}
Class is UndefinedIdentifier{
	replace Function is init(Map of String is args){
		local Int is total: untrackedTotal + 1;
	}
}
Class is NonBooleanConditionControl{
	replace [[String]] is using: [
		['base', 'sys', as Conditional()]
	];

	replace Function is init(Map of String is args){
		Conditional:if(check: { 1 }, then: {
			local Int is unused: 0;
		});
	}
}
Class is CallArgumentMismatch{
	Function of Int is double(Int is n){
		return n * 2;
	}

	replace Function is init(Map of String is args){
		local Int is result: :double(n: 'not-a-number');
	}
}
Class is IncompleteWhenBranches{
	replace [[String]] is using: [
		['base', 'sys', as Conditional()]
	];

	Function of String is describe(TransportMode is mode){
		return Conditional:match(on: mode, when: [
			TransportMode:CAR: { 'drives' }
		]);
	}
}
Class is StrictNegativeTest{
	replace Function is init(Map of String is args){
		local Any is anyRef: StrictDog:init();
		anyRef:fetch();
	}
}
Class is N22FunctionTypedParam{
	replace [[String]] is using: [
		['base', 'sys', as Conditional()],
		['base', 'sys', as Output()]
	];

	replace Function is init(Map of String is args){
		local Function is voidClosure: { Output:line('side effect'); };
		Conditional:if(check: voidClosure, then: {
			Output:line('branched');
		});
	}
}
Class is N23VoidInValueContext{
	replace [[String]] is using: [
		['base', 'sys', as Conditional()]
	];

	replace Function is init(Map of String is args){
		local String is a: Conditional:if(check: { true }, then: { 'x' });
	}
}
Class is GenericVariantArmMismatchApp{
	replace [[String]] is using: [
		['base', 'sys', as Conditional()]
	];
	replace Function is init(Map of String is args){
		local Maybe of Int is m: Maybe:Some(value: 42);
		local Int is v: match(on: m, when: [
			Maybe:Some: local Function of Int(String is v){ return 1; },
			Maybe:None: { 0 }
		]);
	}
}
Class is MissingReturnApp{
	replace [[String]] is using: [
		['base', 'sys', as Conditional()]
	];
	Function of String is maybeName(Boolean is flag){
		if({ flag }, {
			return 'ok';
		});
	}
	replace Function is init(Map of String is args){
		local String is s: :maybeName(flag: true);
	}
}
''',
			expects: Array([
				"Undefined identifier 'untrackedTotal'",
				"Method declared return type 'Boolean', but returned 'Int'",
				"Argument 'n' in 'CallArgumentMismatch:double' expects 'Int', got 'String'",
				'Non-exhaustive match: missing arm(s) TransportMode:BIKE',
				"Member 'fetch' is not on 'Any'",
				"Argument 'check' in 'Conditional:if' expects 'Function of Boolean', got 'Function'",
				"'Conditional.if' declares no return value",
				"Match arm parameter 'v' for 'Maybe:Some' has type 'String', expected 'Int'",
				'not all control-flow paths return a value'
			])
		);
	}

	Function is testUninitializedVariablesAndFields(){
		Assert:compilerRejectsAll(
			source: '''
Class is UnassignedFieldRead{
	replace [[String]] is using: [
		['base', 'sys', as Output()]
	];

	local String is label;

	replace Function is init(Map of String is args){
		Output:line(:label);
	}
}
Class is UninitLocalApp{
	replace Function is init(Map of String is args){
		local String is uninitLocalStr;
	}
}
Class is UninitFieldHolder{
	local String is label;
	replace Function is init(){
		local Int is x: 1;
	}
}
Class is UninitHeldApp{
	held String is cached;
	replace Function is init(Map of String is args){
		local Int is x: 1;
	}
}
Class is UninitPubDummy{}
Class is UninitPubHolder{
	UninitPubDummy is item;
}
Class is UninitContainerApp{
	replace Function is init(Map of String is args){
		local UninitFieldHolder is h1: UninitFieldHolder:init();
		local UninitPubHolder is h2: UninitPubHolder:init();
	}
}
''',
			expects: Array([
				'is read before being initialized',
				"'uninitLocalStr' of type 'String' must be initialized (Spec does not have null)",
				"is not initialized by 'init' (Spec does not have null)",
				"Held field 'cached' of type 'String' in class 'UninitHeldApp' must be initialized (Spec does not have null)",
				"must be initialized or assigned in 'init' (Spec does not have null)"
			])
		);
	}

	Function is testDeclarationsGenericsAndMergeErrors(){
		Assert:compilerRejectsAll(
			source: '''
Class is MethodSigTypo{
	Function is greet(Strng is name){}
	replace Function is init(){}
}
Class is UngroundedGenericMethod{
	Function of T is identity(T is x){
		return x;
	}
	replace Function is init(){}
}
Class is MergeNonMergeableBase{
	Int is count: 1;
}
Class of MergeNonMergeableBase is MergeNonMergeableChild{
	merge Int is count: 2;
}
Class is MergeTypeMismatchBase{
	Map of Int is scores: Map(table: ['a': 1]);
}
Class of MergeTypeMismatchBase is MergeTypeMismatchChild{
	merge Map of String is scores: Map(table: ['a': 'one']);
}
''',
			expects: Array([
				"Unknown or unimported type 'Strng'",
				'defined but never grounded by any concrete call',
				'does not extend Mergeable',
				'does not match ancestor type'
			])
		);
	}
}
