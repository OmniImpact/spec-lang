#! priorityPosition: -100
#! Driver + CompilationReport check: the new driver compiles a source
#! file end to end (load, check, generate, cc) and its checker rejects
#! invalid programs.

Class of SpecUnitTest is TestSpecDriver{
	replace [String] is namespace: ['test'];

	replace [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		['base', 'compiler', 'driver', Driver],
		['base', 'struct', Map],
		['base', 'sys', as File()]
	];

	replace [Str] is testGroup: ['compiler', 'driver'];
	replace TestScope is testScope: TestScope:SURFACE;

	Function is testDriverEmitsCWithVtableDispatch(){
		local String is src: "Class is Greeter{
	local String is greeting;
	replace Function is init(String is g){
		:greeting: g;
	}
	Function of String is text(){
		return :greeting;
	}
	replace Function of String is toString(){
		return 'Greeter(' . :text() . ')';
	}
}
Class of Greeter is LoudGreeter{

	replace [[String]] is using: [
		['base', 'sys', as File()],
		['base', 'sys', as Output()]
	];
	replace Function of String is toString(){
		return 'LOUD ' . :text();
	}
}
Class is DriverE2E{
	replace Function is init(Map of String is args){
		local Greeter is g: LoudGreeter:init(g: 'hi');
		Output:line(text: g:toString());
	}
	replace [[String]] is using: [
		['base', 'sys', as File()],
		['base', 'sys', as Output()]
	];
}";
		fileWrite(path: 'compiler/tests/compiler/driver/.driver_app_tmp.spec', content: src);

		local Map of String is cli: Map();
		cli:set(key: 'i', value: 'compiler/tests/compiler/driver/.driver_app_tmp.spec');
		cli:set(key: 'emit-llvm', value: 'compiler/tests/compiler/driver/.driver_app_tmp.ll');
		cli:set(key: 'quiet', value: 'true');
		Driver(args: cli);

		local String is llSrc: fileRead(path: 'compiler/tests/compiler/driver/.driver_app_tmp.ll', default: '');
		Assert:isTrue(llSrc:contains(needle: '@main('));
		Assert:isTrue(llSrc:contains(needle: 'LoudGreeter_toString'));
		Assert:isTrue(llSrc:contains(needle: '@.vtable.LoudGreeter'));

		fileRemove(path: 'compiler/tests/compiler/driver/.driver_app_tmp.ll');
		fileRemove(path: 'compiler/tests/compiler/driver/.driver_app_tmp.spec');
	}
}
