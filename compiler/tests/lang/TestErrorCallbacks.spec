#! SpecUnit sweep: verifies that Result error paths return non-empty error
#! descriptions across File, Dir, Socket, and Audio failure paths.

Class of SpecUnitTest is TestErrorCallbacks{

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		['base', 'struct', Array],
		['base', 'struct', List],
		['base', 'core', [Result, SpecError]],
		['base', 'sys', [AudioError, FileError]],
		['base', 'sys', as File()],
		['base', 'sys', as Dir()],
		['base', 'net', NetError],
		['base', 'net', as Socket()],
		['base', 'audio', as Audio()]
	];

	replace [Str] is testGroup: ['lang', 'errors'];
	replace TestScope is testScope: TestScope:BEHAVIOR;

	Function is testFileRemoveResultErr(){
		local String is desc: '';
		local Result[Boolean, FileError] is r: fileRemoveResult(path: '/tmp/spec_nonexistent_remove_target_xyz_987.txt');
		Assert:isTrue(r:isErr());
		match r when [
			Result:Err: local Function(SpecError of FileError is error){
				desc: error:description;
			}
		] default {}
		Assert:isTrue(desc:length() > 0);
	}

	Function is testFileTempInvalidDirResultErr(){
		local String is desc: '';
		local Result[String, FileError] is r: fileTempResult(template: '/non_existent_dir_xyz_987/spec_XXXXXX.txt');
		Assert:isTrue(r:isErr());
		match r when [
			Result:Err: local Function(SpecError of FileError is error){
				desc: error:description;
			}
		] default {}
		Assert:isTrue(desc:length() > 0);
	}

	Function is testDirListResultErr(){
		local String is kindName: '';
		local String is desc: '';
		local Result[Array of String, FileError] is r: dirListResult(path: '/non_existent_dir_xyz_987');
		Assert:isTrue(r:isErr());
		match r when [
			Result:Err: local Function(SpecError of FileError is error){
				kindName: error:kindName;
				desc: error:description;
			}
		] default {}
		Assert:areEqualString('IO_ERROR', kindName);
		Assert:isTrue(desc:length() > 0);
	}

	Function is testSocketResultErr(){
		local String is connDesc: '';
		local Result[Socket, NetError] is cr: connectResult(host: '127.0.0.1', port: 0, timeoutMs: 100);
		Assert:isTrue(cr:isErr());
		match cr when [
			Result:Err: local Function(SpecError of NetError is error){
				connDesc: error:description;
			}
		] default {}
		Assert:isTrue(connDesc:length() > 0);

		local Socket is sock: ();
		local String is sendDesc: '';
		local Result[Int, NetError] is sr: sock:sendStringResult(text: 'hello');
		Assert:isTrue(sr:isErr());
		match sr when [
			Result:Err: local Function(SpecError of NetError is error){
				sendDesc: error:description;
			}
		] default {}
		Assert:isTrue(sendDesc:length() > 0);

		local String is recvDesc: '';
		local Result[String, NetError] is rr: sock:receiveStringResult(maxBytes: 64);
		Assert:isTrue(rr:isErr());
		match rr when [
			Result:Err: local Function(SpecError of NetError is error){
				recvDesc: error:description;
			}
		] default {}
		Assert:isTrue(recvDesc:length() > 0);
	}

	Function is testClosedAudioWriteResultErr(){
		local Audio is audio: ();
		local [Byte] is buf;
		local String is desc: '';
		local Result[Int, AudioError] is wr: audio:write(samples: buf);
		Assert:isTrue(wr:isErr());
		match wr when [
			Result:Err: local Function(SpecError of AudioError is error){
				desc: error:description;
			}
		] default {}
		Assert:isTrue(desc:length() > 0);
	}
}
