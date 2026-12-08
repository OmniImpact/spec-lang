#! SpecUnit sweep (from file_management_test.spec): the synchronous file
#! Result surface — fileWriteResult/fileReadResult round-trip, and
#! Err results for missing-file reads and unwritable directories.

Class of SpecUnitTest is TestFileManagement{

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		['base', 'core', Result],
		['base', 'sys', FileError],
		['base', 'sys', as File()]
	];

	replace [Str] is testGroup: ['lang', 'stdlib'];
	replace TestScope is testScope: TestScope:BEHAVIOR;

	## Write with Result, then read with Result: both return Ok, the write
	## reports the full byte count, and the read delivers the written content.
	Function is testWriteReadResult(){
		local String is testFile: '/tmp/spec_file_test.txt';
		local String is testContent: 'Hello from Spec File Management with Result!';

		local Result[Int, FileError] is wr: fileWriteResult(path: testFile, content: testContent);
		Assert:isTrue(wr:isOk());
		Assert:areEqualInt(testContent:length(), wr:unwrapOr(default: -1));

		local Result[String, FileError] is rr: fileReadResult(path: testFile);
		Assert:isTrue(rr:isOk());
		Assert:areEqualString(testContent, rr:unwrapOr(default: ''));
	}

	## Reading a non-existent file must return Err.
	Function is testReadNonExistentReturnsErr(){
		local String is nonExistent: '/tmp/non_existent_spec_file_xyz123.txt';
		local Result[String, FileError] is rr: fileReadResult(path: nonExistent);
		Assert:isTrue(rr:isErr());
		Assert:areEqualString('fallback', rr:unwrapOr(default: 'fallback'));
	}

	## Writing into a non-existent directory must return Err.
	Function is testWriteInvalidPathReturnsErr(){
		local String is invalidPath: '/non_existent_directory_xyz/file.txt';
		local Result[Int, FileError] is wr: fileWriteResult(path: invalidPath, content: 'data');
		Assert:isTrue(wr:isErr());
	}
}
