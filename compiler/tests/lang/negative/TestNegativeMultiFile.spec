Class of SpecUnitTest is TestNegativeMultiFile{
	replace [[String]] is using: [
		['base', 'sys', as File()],
		['specunit', [SpecUnitTest, TestScope, Assert]]
	];

	replace [Str] is testGroup: ['lang', 'negative'];
	replace TestScope is testScope: TestScope:DEEP;

	local Function of String is fixturePath(String is rel){
		local String is fromSpecRoot: "tests/lang/negative/fixtures/{{rel}}";
		if { fileExists(path: fromSpecRoot) } then { return fromSpecRoot; }
		return "compiler/tests/lang/negative/fixtures/{{rel}}";
	}

	Function is testInstanceCycle(){
		Assert:compilerRejectsFile(
			filePath: :fixturePath(rel: 'instancecycle/cycroot.spec'),
			expect: 'Instance import cycle: A -> B -> A'
		);
	}

	Function is testUnimportedTypeGate(){
		Assert:compilerRejectsFile(
			filePath: :fixturePath(rel: 'n18gate/n18_unimported_type_negative_test.spec'),
			expect: "'GTarget' is not imported by 'N18UnimportedType'"
		);
	}

	Function is testImportLocalMember(){
		Assert:compilerRejectsFile(
			filePath: :fixturePath(rel: 'n24_import_local_member.spec'),
			expect: "is local to class 'StatefulCounter' and cannot be accessed from 'WallProbe'"
		);
	}

	Function is testInnerNameCollision(){
		Assert:compilerRejectsFile(
			filePath: :fixturePath(rel: 'n25_inner_name_collision.spec'),
			expect: "Type 'Helper' is provided by LibA:Helper and LibB:Helper; qualify the reference"
		);
	}

	Function is testFieldThroughImport(){
		Assert:compilerRejectsFile(
			filePath: :fixturePath(rel: 'n26_field_through_import.spec'),
			expect: "Fields are not reachable through the class-name prefix 'FieldDep'"
		);
	}
}
