#! specunit: suite
#! Unit tests for base:data:ToolchainConfig manifest, env, and config resolution.

Class of SpecUnitTest is TestToolchainConfig{
	replace [String] is namespace: ['stdlib', 'tests', 'data'];

	replace [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		['base', 'data', ToolchainConfig],
		['base', 'struct', Array],
		['base', 'sys', [as Dir(), as File()]]
	];

	replace [Str] is testGroup: ['stdlib', 'data'];
	replace TestScope is testScope: TestScope:SURFACE;

	Function is testRepoChecksAndManifestResolution(){
		Assert:isTrue(ToolchainConfig:isStdlibDir(dir: 'stdlib/src'));
		Assert:isFalse(ToolchainConfig:isStdlibDir(dir: 'examples/specmedia/src'));
		Assert:isTrue(ToolchainConfig:isSpecUnitDir(dir: 'utilities/specunit/src'));
		Assert:isTrue(ToolchainConfig:isCompilerDir(dir: 'compiler/src'));

		Assert:isTrue(ToolchainConfig:hasStdlibDir(sourceDirs: Array(['src', 'stdlib/src'])));
		Assert:isFalse(ToolchainConfig:hasStdlibDir(sourceDirs: Array(['src'])));

		local String is mPath: ToolchainConfig:findManifestInDir(projectDir: 'examples/specmedia');
		Assert:isTrue(mPath:endsWith(suffix: 'specmedia.json'));

		local Array of String is dirs: ToolchainConfig:manifestSourceDirs(projectDir: 'examples/specmedia');
		Assert:isTrue(dirs:length() >= 2);
		Assert:isTrue(ToolchainConfig:hasStdlibDir(sourceDirs: dirs));
		Assert:isTrue(ToolchainConfig:isStdlibDir(dir: ToolchainConfig:resolveStdlibDir(projectDir: 'examples/specmedia')));
	}

	Function is testManifestWithoutStdlib(){
		local String is tmpDir: '/tmp/spec_toolchain_test';
		Dir:makeDirAll(path: tmpDir);
		File:fileWrite(path: "{{tmpDir}}/specbuild.json", content: "{\n  \"name\": \"demo\",\n  \"source\": \"src/Main.spec\",\n  \"sourceDirs\": [\"src\"]\n}\n");
		local Array of String is dirs: ToolchainConfig:manifestSourceDirs(projectDir: tmpDir);
		Assert:areEqualInt(1, dirs:length());
		Assert:isFalse(ToolchainConfig:hasStdlibDir(sourceDirs: dirs));
		File:fileRemove(path: "{{tmpDir}}/specbuild.json");
		Dir:removeDir(path: tmpDir);
	}
}
