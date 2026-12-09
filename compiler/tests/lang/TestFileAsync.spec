#! SpecUnit sweep (from file_async_test.spec): background-thread file
#! operations — fileWriteAsync completes on the worker thread returning
#! Result[Int, FileError] with the full byte count, and a following
#! fileReadAsync returns Result[String, FileError] with the written content.

Class of SpecUnitTest is TestFileAsync{

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		['base', 'core', Result],
		['base', 'sys', 'threadlegacy', [Task, ThreadScope]],
		['base', 'sys', FileError],
		['base', 'sys', as File()]
	];

	replace [Str] is testGroup: ['lang', 'stdlib'];
	replace TestScope is testScope: TestScope:BEHAVIOR;

	## Background write inside ThreadScope returns Ok with the full byte count.
	Function is testWriteAsyncResult(){
		local String is asyncFile: '/tmp/spec_async_test.txt';
		local String is content: 'Async write data from background worker!';
		local Int is wrote: -1;

		ThreadScope:open(body: local Function(ThreadScope is scope){
			local Task of Result[Int, FileError] is writeTask: fileWriteAsync(
				scope: scope,
				path: asyncFile,
				content: content
			);
			wrote: writeTask:await():unwrapOr(default: -2);
		});

		Assert:areEqualInt(content:length(), wrote);
	}

	## Background read of a background-written file inside ThreadScope delivers
	## Ok with the exact written content.
	Function is testReadAsyncRoundTrip(){
		local String is asyncFile: '/tmp/spec_async_test.txt';
		local String is content: 'Async write data from background worker!';
		local Int is wrote: -1;

		ThreadScope:open(body: local Function(ThreadScope is scope){
			local Task of Result[Int, FileError] is writeTask: fileWriteAsync(
				scope: scope,
				path: asyncFile,
				content: content
			);
			wrote: writeTask:await():unwrapOr(default: -2);
		});
		Assert:areEqualInt(content:length(), wrote);

		local String is readBack: '';
		ThreadScope:open(body: local Function(ThreadScope is scope){
			local Task of Result[String, FileError] is readTask: fileReadAsync(
				scope: scope,
				path: asyncFile
			);
			readBack: readTask:await():unwrapOr(default: '');
		});
		Assert:areEqualString(content, readBack);
	}
}
