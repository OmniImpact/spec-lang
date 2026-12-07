Class of SpecUnitTest is TestNegativeTypeSafety{
	replace [[String]] is using: [
		['specunit', [SpecUnitTest, as Assert()]]
	];

	Function is testNarrowFloatField(){
		Assert:compilerRejects(
			source: '''
Class is NarrowFloatField{
	local Int is samples: 3.7;
}
''',
			expect: "cannot assign 'Float' to 'Int'"
		);
	}

	Function is testArrayElementMismatch(){
		Assert:compilerRejects(
			source: '''
Class is ArrayElementMismatch{
	local Array of Int is flags: Array(['on', 'off']);
}
''',
			expect: "Cannot assign 'List:String' to 'List:Int'"
		);
	}

	Function is testStrictListNotArray(){
		Assert:compilerRejects(
			source: '''
Class is StrictListNotArray{
	local Array of Int is nums: [1, 2, 3];
}
''',
			expect: "cannot assign 'List:Int' to 'Array:Int'"
		);
	}

	Function is testMapValueMismatch(){
		Assert:compilerRejects(
			source: '''
Class is MapValueMismatch{
	local Map of String to Int is ages: ['ana': 'ten'];
}
''',
			expect: "Cannot assign 'Map:String:String' to 'Map:String:Int'"
		);
	}

	Function is testUndefinedIdentifier(){
		Assert:compilerRejects(
			source: '''
Class is UndefinedIdentifier{
	replace Function is init(Map of String to String is args){
		local Int is total: untrackedTotal + 1;
	}
}
''',
			expect: "Undefined identifier 'untrackedTotal'"
		);
	}

	Function is testNonBooleanConditionControl(){
		Assert:compilerRejects(
			source: '''
Class is NonBooleanConditionControl{
	replace [[String]] is using: [
		['base', 'sys', as Conditional()]
	];

	replace Function is init(Map of String to String is args){
		Conditional:if(check: { 1 }, then: {
			local Int is unused: 0;
		});
	}
}
''',
			expect: "Method declared return type 'Boolean', but returned 'Int'"
		);
	}

	Function is testUnassignedFieldRead(){
		Assert:compilerRejects(
			source: '''
Class is UnassignedFieldRead{
	replace [[String]] is using: [
		['base', 'sys', as Output()]
	];

	local String is label;

	replace Function is init(Map of String to String is args){
		Output:line(:label);
	}
}
''',
			expect: 'is read before being initialized'
		);
	}

	Function is testCallArgumentMismatch(){
		Assert:compilerRejects(
			source: '''
Class is CallArgumentMismatch{
	Function of Int is double(Int is n){
		return n * 2;
	}

	replace Function is init(Map of String to String is args){
		local Int is result: :double(n: 'not-a-number');
	}
}
''',
			expect: "Argument 'n' for 'CallArgumentMismatch.double': cannot assign 'String' to 'Int'"
		);
	}

	Function is testIncompleteWhenBranches(){
		Assert:compilerRejects(
			source: '''
Enum is TransportMode{
	CAR,
	BIKE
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
''',
			expect: 'Non-exhaustive match: missing arm(s) TransportMode:BIKE'
		);
	}

	Function is testIncompatibleArrayElements(){
		Assert:compilerRejects(
			source: '''
Class is IncompatibleArrayElements{
	replace Function is init(Map of String to String is args){
		local Int is n: [1, 'mixed']:length();
	}
}
''',
			expect: 'Incompatible array element types'
		);
	}

	Function is testByteAssignmentAndCast_1(){
		Assert:compilerRejects(
			source: '''
Class is ByteAssignmentMismatch{
	replace Function is init(Map of String to String is args){
		local Byte is direct: 5;
	}
}
''',
			expect: "cannot assign 'Int' to 'Byte'"
		);
	}

	Function is testByteAssignmentAndCast_2(){
		Assert:compilerRejects(
			source: '''
Class is ByteStringCastMismatch{
	replace Function is init(Map of String to String is args){
		local Byte is fromString: 'hello' as Byte;
	}
}
''',
			expect: "Cannot cast 'String' to 'Byte'"
		);
	}

	Function is testBitwiseOperands_1(){
		Assert:compilerRejects(
			source: '''
Class is BitwiseOperandMismatch{
	replace Function is init(Map of String to String is args){
		local Int is bad: 'oops' & 1;
	}
}
''',
			expect: "Bitwise operator '&' requires Int operands"
		);
	}

	Function is testBitwiseOperands_2(){
		Assert:compilerRejects(
			source: '''
Class is BitwiseComplementMismatch{
	replace Function is init(Map of String to String is args){
		local Int is badComplement: ~2.5;
	}
}
''',
			expect: "Bitwise complement '~' requires an Int operand"
		);
	}

	Function is testInvalidHexLiteral(){
		Assert:compilerRejects(
			source: '''
Class is InvalidHexLiteral{
	local Int is mask: 0xGG;
}
''',
			expect: 'Invalid digit in base-16 number literal'
		);
	}

	Function is testListGuard_1(){
		Assert:compilerRejects(
			source: '''
Class is BareListGuard{
	replace Function is init(Map of String to String is args){
		local List is bare;
	}
}
''',
			expect: 'Bare List type requires'
		);
	}

	Function is testAnyContractRootOnly(){
		Assert:compilerRejects(
			source: '''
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

Class is StrictNegativeTest{
	replace Function is init(Map of String to String is args){
		local Any is anyRef: StrictDog:init();
		anyRef:fetch();
	}
}
''',
			expect: "Member 'fetch' is not part of the root contract"
		);
	}

	Function is testStringRelationalMixed(){
		Assert:compilerRejects(
			source: '''
Class is N17StringRelationalMixed{
	replace Function is init(Map of String to String is args){
		local String is s: 'm';
		local Int is n: 5;
		local Boolean is b: s >= n;
	}
}
''',
			expect: 'requires two String operands'
		);
	}

	Function is testFunctionTypedParam(){
		Assert:compilerRejects(
			source: '''
Class is N22FunctionTypedParam{
	replace [[String]] is using: [
		['base', 'sys', as Conditional()],
		['base', 'sys', as Output()]
	];

	replace Function is init(Map of String to String is args){
		local Function is voidClosure: { Output:line('side effect'); };
		Conditional:if(check: voidClosure, then: {
			Output:line('branched');
		});
	}
}
''',
			expect: "Argument 'check' for 'Conditional.if': cannot assign 'Function' to 'Function of Boolean'"
		);
	}

	Function is testVoidInValueContext(){
		Assert:compilerRejects(
			source: '''
Class is N23VoidInValueContext{
	replace [[String]] is using: [
		['base', 'sys', as Conditional()]
	];

	replace Function is init(Map of String to String is args){
		local String is a: Conditional:if(check: { true }, then: { 'x' });
	}
}
''',
			expect: "'Conditional.if' declares no return value"
		);
	}

	Function is testFunctionColonSyntaxRejected(){
		Assert:compilerRejects(
			source: '''
Class is N24FunctionColonSyntax{
	replace Function is init(Map of String to String is args){
		local Function:Int is fn: { 42 };
	}
}
''',
			expect: "Function type must use 'Function of <Ret>' or 'Function of <Arg> to <Ret>', not colon syntax."
		);
	}

	Function is testMethodSignatureTypoRejected(){
		Assert:compilerRejects(
			source: '''
Class is MethodSigTypo{
	Function is greet(Strng is name){}
	replace Function is init(){}
}
''',
			expect: "Unknown or unimported type 'Strng'"
		);
	}

	Function is testUngroundedGenericMethodRejected(){
		Assert:compilerRejects(
			source: '''
Class is UngroundedGenericMethod{
	Function of T is identity(T is x){
		return x;
	}
	replace Function is init(){}
}
''',
			expect: 'defined but never grounded by any concrete call'
		);
	}

	Function is testArrayGetDefaultTypeMismatch(){
		Assert:compilerRejects(
			source: '''
Class is ArrayDefaultMismatch{
	replace [[String]] is using: [
		['base', 'struct', Array]
	];
	replace Function is init(){
		local Array of Int is nums: Array([1, 2, 3]);
		local Int is v: nums:get(index: 0, default: 'bad');
	}
}
''',
			expect: "cannot assign 'String' to 'Int'"
		);
	}

	Function is testMapGetDefaultTypeMismatch(){
		Assert:compilerRejects(
			source: '''
Class is MapDefaultMismatch{
	replace [[String]] is using: [
		['base', 'struct', Map]
	];
	replace Function is init(){
		local Map of String to Int is ages: ['a': 1];
		local Int is v: ages:get(key: 'a', default: 'bad');
	}
}
''',
			expect: "cannot assign 'String' to 'Int'"
		);
	}

	Function is testGenericVariantArmMismatch(){
		Assert:compilerRejects(
			source: '''
#! Generic variant payload types are grounded through the subject's
#! instantiation before the comparison — the diagnostic names the
#! concrete type ('Int'), not the parameter ('T').
Enum is Maybe of T {
	Some(T is value),
	None
}
Class is App{
	replace [[String]] is using: [
		['base', 'sys', as Conditional()]
	];
	replace Function is init(Map of String to String is args){
		local Maybe of Int is m: Maybe:Some(value: 42);
		local Int is v: match(on: m, when: [
			Maybe:Some: local Function of Int(String is v){ return 1; },
			Maybe:None: { 0 }
		]);
	}
}
''',
			expect: "Match arm parameter 'v' for 'Maybe:Some' has type 'String', expected 'Int'"
		);
	}

	Function is testUninitializedObjectLocalRejected(){
		Assert:compilerRejects(
			source: '''
Class is UninitLocalApp{
	replace Function is init(Map of String to String is args){
		local String is s;
	}
}
''',
			expect: 'must be initialized (Spec does not have null)'
		);
	}

	Function is testUninitializedLocalFieldRejected(){
		Assert:compilerRejects(
			source: '''
Class is UninitFieldHolder{
	local String is label;
	replace Function is init(){
		local Int is x: 1;
	}
}
Class is UninitFieldApp{
	replace Function is init(Map of String to String is args){
		local UninitFieldHolder is h: UninitFieldHolder:init();
	}
}
''',
			expect: "is not initialized by 'init' (Spec does not have null)"
		);
	}

	Function is testUninitializedHeldFieldRejected(){
		Assert:compilerRejects(
			source: '''
Class is UninitHeldApp{
	held String is cached;
	replace Function is init(Map of String to String is args){
		local Int is x: 1;
	}
}
''',
			expect: 'must be initialized (Spec does not have null)'
		);
	}

	Function is testUninitializedPublicFieldRejected(){
		Assert:compilerRejects(
			source: '''
Class is UninitPubDummy{}
Class is UninitPubHolder{
	UninitPubDummy is item;
}
Class is UninitPubApp{
	replace Function is init(Map of String to String is args){
		local UninitPubHolder is h: UninitPubHolder:init();
	}
}
''',
			expect: "must be initialized or assigned in 'init' (Spec does not have null)"
		);
	}

	Function is testMissingReturnPathRejected(){
		Assert:compilerRejects(
			source: '''
Class is MissingReturnApp{
	replace [[String]] is using: [
		['base', 'sys', as Conditional()]
	];
	Function of String is maybeName(Boolean is flag){
		if({ flag }, {
			return 'ok';
		});
	}
	replace Function is init(Map of String to String is args){
		local String is s: :maybeName(flag: true);
	}
}
''',
			expect: 'not all control-flow paths return a value'
		);
	}

	Function is testMixedSignedUnsignedCompareRejected(){
		Assert:compilerRejects(
			source: '''
Class is MixedSignedUnsignedCompare{
	replace Function is init(Map of String to String is args){
		local Int is a: -1;
		local UInt8 is b: 1 as UInt8;
		local Boolean is c: a < b;
	}
}
''',
			expect: "Operator '<' cannot mix 'Int' and 'UInt8'"
		);
	}

	Function is testMixedUnsignedWidthsRejected(){
		Assert:compilerRejects(
			source: '''
Class is MixedUnsignedWidths{
	replace Function is init(Map of String to String is args){
		local UInt8 is a: 1 as UInt8;
		local UInt32 is b: 1000 as UInt32;
		local UInt8 is c: a + b;
	}
}
''',
			expect: "Operator '+' cannot mix 'UInt8' and 'UInt32'"
		);
	}

	Function is testMixedSignedUnsignedAddRejected(){
		Assert:compilerRejects(
			source: '''
Class is MixedSignedUnsignedAdd{
	replace Function is init(Map of String to String is args){
		local UInt8 is a: 1 as UInt8;
		local UInt8 is b: a + 1;
	}
}
''',
			expect: "Operator '+' cannot mix 'UInt8' and 'Int'"
		);
	}

	Function is testMixedSignedUnsignedBitwiseRejected(){
		Assert:compilerRejects(
			source: '''
Class is MixedSignedUnsignedBitwise{
	replace Function is init(Map of String to String is args){
		local UInt32 is a: 255 as UInt32;
		local UInt32 is b: a & 15;
	}
}
''',
			expect: "Operator '&' cannot mix 'UInt32' and 'Int'"
		);
	}

	Function is testMergeNonMergeableField(){
		Assert:compilerRejects(
			source: '''
Class is MergeNonMergeableBase{
	Int is count: 1;
}
Class of MergeNonMergeableBase is MergeNonMergeableChild{
	merge Int is count: 2;
}
''',
			expect: 'does not extend Mergeable'
		);
	}

	Function is testMergeTypeMismatch(){
		Assert:compilerRejects(
			source: '''
Class is MergeTypeMismatchBase{
	Map of String to Int is scores: ['a': 1];
}
Class of MergeTypeMismatchBase is MergeTypeMismatchChild{
	merge Map of String to String is scores: ['a': 'one'];
}
''',
			expect: 'does not match ancestor type'
		);
	}
}
