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
		['base', 'compiler', 'ast', [AstBinaryCodec, ProgramNode, ClassInfo]],
		['base', 'compiler', 'loader', Loader],
		['base', 'compiler', 'plugin', PluginRegistry],
		['base', 'plugin', 'specobj', SpecObjPlugin],
		['base', 'plugin', 'specstruct', SpecStructPlugin],
		['base', 'struct', [Array, Map]],
		['base', 'sys', as Dir()],
		['base', 'sys', as File()],
		['base', 'sys', as Process()]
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
		cli:set(key: 'plugin', value: 'specobj,specstruct');
		cli:set(key: 'quiet', value: 'true');
		Driver(args: cli);

		local String is llSrc: fileRead(path: 'compiler/tests/compiler/driver/.driver_app_tmp.ll', default: '');
		Assert:isTrue(llSrc:contains(needle: '@main('));
		Assert:isTrue(llSrc:contains(needle: 'LoudGreeter_toString'));
		Assert:isTrue(llSrc:contains(needle: '@.vtable.LoudGreeter'));

		fileRemove(path: 'compiler/tests/compiler/driver/.driver_app_tmp.ll');
		fileRemove(path: 'compiler/tests/compiler/driver/.driver_app_tmp.spec');
	}

	Function is testCheckOnlyValidAndInvalid(){
		local String is tmpDir: 'compiler/tests/compiler/driver/.tmp_check_only';
		Dir:makeDirAll(path: tmpDir);
		local String is validPath: "{{tmpDir}}/ValidCheck.spec";
		local String is invalidPath: "{{tmpDir}}/InvalidCheck.spec";
		local String is outBin: "{{tmpDir}}/should_not_exist";
		local String is validSrc: "Class is ValidCheck{
	Function of Int is add(Int is a, Int is b){
		return a + b;
	}
}";
		local String is invalidSrc: "Class is InvalidCheck{
	Function of Int is bad(){
		local Int is x: 'not_an_int';
		return x;
	}
}";
		fileWrite(path: validPath, content: validSrc);
		fileWrite(path: invalidPath, content: invalidSrc);
		fileRemove(path: outBin);

		local Int is okRc: Process:execute(
			command: 'bin/spec',
			args: Array(['--plugin', 'specobj', '--plugin', 'specstruct', '--check-only', '--quiet', '-i', validPath, '-o', outBin])
		);
		Assert:areEqualInt(0, okRc);
		Assert:isFalse(fileExists(path: outBin));

		local Int is badRc: Process:execute(
			command: 'bin/spec',
			args: Array(['--plugin', 'specobj', '--plugin', 'specstruct', '--check-only', '--quiet', '-i', invalidPath, '-o', outBin])
		);
		Assert:areEqualInt(1, badRc);
		Assert:isFalse(fileExists(path: outBin));

		fileRemove(path: validPath);
		fileRemove(path: invalidPath);
		fileRemove(path: outBin);
		Process:execute(command: 'rmdir', args: Array([tmpDir]));
	}

	Function is testCheckBatchReusesStdlibAndCustomLibDir(){
		local String is tmpDir: 'compiler/tests/compiler/driver/.tmp_check_batch';
		local String is libRoot: "{{tmpDir}}/mylib";
		local String is libPkgDir: "{{libRoot}}/customlib";
		Dir:makeDirAll(path: libPkgDir);
		local String is libPath: "{{libPkgDir}}/CustomMath.spec";
		local String is b1Path: "{{tmpDir}}/BatchOne.spec";
		local String is b2Path: "{{tmpDir}}/BatchTwo.spec";
		local String is b3Path: "{{tmpDir}}/BatchBad.spec";
		local String is listPath: "{{tmpDir}}/batch_list.txt";
		local String is outLog: "{{tmpDir}}/batch_out.log";

		fileWrite(path: libPath, content: "Class is CustomMath{
	replace [String] is namespace: ['customlib'];
	Function of Int is triple(Int is n){
		return n * 3;
	}
}");
		fileWrite(path: b1Path, content: "Class is BatchOne{
	replace [[String]] is using: [
		['customlib', CustomMath],
		['base', 'sys', as Output()]
	];
	Function of Int is run(){
		return CustomMath():triple(n: 7);
	}
}");
		fileWrite(path: b2Path, content: "Class is BatchTwo{
	replace [[String]] is using: [
		['customlib', CustomMath],
		['base', 'sys', as Output()]
	];
	Function of Int is run(){
		return CustomMath():triple(n: 9);
	}
}");
		fileWrite(path: b3Path, content: "Class is BatchBad{
	replace [[String]] is using: [
		['customlib', CustomMath]
	];
	Function of Int is run(){
		return CustomMath():triple(n: 'oops');
	}
}");
		fileWrite(path: listPath, content: "{{b1Path}}\n{{b2Path}}\n{{b3Path}}\n");

		local Int is mixRc: Process:execute(
			command: 'sh',
			args: Array(['-c', "bin/spec --plugin specobj --plugin specstruct --check-batch {{listPath}} --lib-dir {{libRoot}} --no-cache > {{outLog}} 2>&1"])
		);
		local String is logText: fileRead(path: outLog, default: '');
		Assert:areEqualInt(1, mixRc);
		Assert:isTrue(logText:contains(needle: "=== BATCH_ITEM {{b1Path}} ==="));
		Assert:isTrue(logText:contains(needle: "=== BATCH_RESULT {{b1Path}} 0 ==="));
		Assert:isTrue(logText:contains(needle: "=== BATCH_ITEM {{b2Path}} ==="));
		Assert:isTrue(logText:contains(needle: "=== BATCH_RESULT {{b2Path}} 0 ==="));
		Assert:isTrue(logText:contains(needle: "=== BATCH_ITEM {{b3Path}} ==="));
		Assert:isTrue(logText:contains(needle: "=== BATCH_RESULT {{b3Path}} 1 ==="));
		Assert:isTrue(logText:contains(needle: 'AST cache hit ('));

		local Int is passRc: Process:execute(
			command: 'bin/spec',
			args: Array(['--plugin', 'specobj', '--plugin', 'specstruct', '--check-batch', "{{b1Path}},{{b2Path}}", '--lib-dir', libRoot, '--no-cache', '--quiet'])
		);
		Assert:areEqualInt(0, passRc);

		# Verify Loader's in-memory cache decodes both stdlib and custom --lib-dir with zero disk read on hit.
		local PluginRegistry is plugins: ();
		plugins:register(plugin: SpecObjPlugin());
		plugins:register(plugin: SpecStructPlugin());
		local Loader is loader: ();
		loader:setPlugins(plugins: plugins);
		loader:addSourceDir(dir: 'stdlib/src');
		loader:addSourceDir(dir: libRoot);
		loader:setLibDirs(dirs: [libRoot]);
		local ProgramNode is prog1: loader:loadProgram(rootPath: b1Path);
		Assert:areEqualInt(0, loader:getParseErrors():length());
		local AstBinaryCodec is codec: ();
		local Map of [ClassInfo] is byFile: Map();
		each prog1:classes { (ClassInfo is cls)
			if { cls:sourceFile != '' && !cls:isAnonymous && loader:isLibraryPath(filePath: cls:sourceFile) } then {
				if { !byFile:has(key: cls:sourceFile) } then { byFile:set(key: cls:sourceFile, value: []); }
				byFile:get(key: cls:sourceFile, default: []):push(item: cls);
			}
		}
		each byFile:keys() { (String is fp)
			local String is nk: loader:normPathKey(rawPath: fp);
			loader:memLibAstCache:set(
				key: nk,
				value: codec:encodeClasses(classes: byFile:get(key: fp, default: []), includeMethodBodies: false)
			);
		}
		Assert:isTrue(loader:memLibAstCache:has(key: loader:normPathKey(rawPath: libPath)));
		fileRemove(path: libPath);
		loader:resetForNextProgram(nextRootPath: b2Path);
		local ProgramNode is prog2: loader:loadProgram(rootPath: b2Path);
		Assert:areEqualInt(0, loader:getParseErrors():length());
		Assert:isTrue(loader:astCacheHits > 1);
		Assert:isTrue(prog2:classes:length() > 0);
		loader:cleanup();

		fileRemove(path: b1Path);
		fileRemove(path: b2Path);
		fileRemove(path: b3Path);
		fileRemove(path: listPath);
		fileRemove(path: outLog);
		Process:execute(command: 'rmdir', args: Array([libPkgDir]));
		Process:execute(command: 'rmdir', args: Array([libRoot]));
		Process:execute(command: 'rmdir', args: Array([tmpDir]));
	}
}
