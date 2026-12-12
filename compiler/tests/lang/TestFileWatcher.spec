#! specunit: suite

Class of SpecUnitTest is TestFileWatcher{
	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'sys', as Dir()],
		['base', 'sys', as File()],
		['base', 'sys', as Process()],
		['base', 'sys', as Time()],
		['base', 'sys', as Uri()],
		['base', 'sys', 'thread', [ThreadScope, Task]],
		['base', 'sys', [FileInfo, FileWatchBackend, FileChangeKind, FileWatchEvent, FileWatcher]],
		['base', 'struct', Array]
	];

	replace [Str] is testGroup: ['lang', 'stdlib'];
	replace TestScope is testScope: TestScope:STRESS;

	local Function of String is freshWatchDir(String is suffix){
		local String is root: Uri:systemTempDir() . '/spec_fw_' . suffix;
		if { !Dir:isDir(path: root) } then {
			Dir:makeDirAll(path: root);
		}
		return root;
	}

	Function is testFileInfoMetadata(){
		local String is dir: :freshWatchDir(suffix: 'meta');
		local String is p: dir . '/sample.txt';
		Assert:isTrue(File:fileWriteResult(path: p, content: 'hello metadata!'):isOk());

		local FileInfo is info: Dir:fileInfo(path: p);
		Assert:isTrue(info:exists);
		Assert:isFalse(info:isDir);
		Assert:areEqualInt(15, info:size);
		Assert:isTrue(info:modifiedNs > 0);
		Assert:isTrue(info:createdNs > 0);
		Assert:isTrue(info:ownerUid >= 0);
		Assert:isTrue(info:ownerName:length() > 0);
		Assert:isTrue(info:groupName:length() > 0);

		local FileInfo is dirInfo: Dir:fileInfo(path: dir);
		Assert:isTrue(dirInfo:exists);
		Assert:isTrue(dirInfo:isDir);

		local FileInfo is missing: Dir:fileInfo(path: dir . '/does_not_exist.txt');
		Assert:isFalse(missing:exists);

		File:fileRemove(path: p);
		Dir:removeDir(path: dir);
	}

	Function is testNativeWatcherCoalescingAndEvents(){
		local String is root: :freshWatchDir(suffix: 'native');
		local String is sub: root . '/sub';
		Dir:makeDirAll(path: sub);
		local String is target: sub . '/doc.spec';
		if { File:fileExists(path: target) } then { File:fileRemove(path: target); }

		local FileWatcher is watcher: (rootPath: root, debounceMs: 40);
		local Array of FileWatchEvent is events: Array();
		watcher:subscribe(handler: local Function(FileWatchEvent is ev){
			events:add(item: ev);
		});

		Assert:isTrue(watcher:start());
		Assert:isTrue(watcher:isRunning());
		local String is os: osName();
		local FileWatchBackend is expectedBackend: if(
			{ os == 'windows' },
			{ FileWatchBackend:WINDOWS },
			{ if({ os == 'macos' }, { FileWatchBackend:OSX }, { FileWatchBackend:LINUX }) }
		);
		Assert:isTrue(watcher:activeBackend == expectedBackend);

		# Burst: create + immediate append should coalesce into a single CREATED event
		File:fileWriteResult(path: target, content: 'v1'):isOk();
		watcher:pollOnce(timeoutMs: 25);
		File:fileAppendResult(path: target, content: '+v2'):isOk();
		watcher:pollOnce(timeoutMs: 10);
		Time:sleepMs(ms: 55);
		watcher:pollOnce(timeoutMs: 10);

		Assert:areEqualInt(1, events:length());
		local FileWatchEvent is ev0: events:get(index: 0, default: FileWatchEvent());
		Assert:areEqualString(target, ev0:path);
		Assert:isTrue(ev0:kind == FileChangeKind:CREATED);
		Assert:isTrue(ev0:backend == expectedBackend);
		Assert:isTrue(ev0:info:exists);
		Assert:areEqualInt(5, ev0:info:size);
		Assert:isTrue(ev0:timestampNs > 0);

		# Modify existing file
		events:clear();
		File:fileWriteResult(path: target, content: 'updated-content'):isOk();
		watcher:pollOnce(timeoutMs: 25);
		Time:sleepMs(ms: 55);
		watcher:pollOnce(timeoutMs: 10);

		Assert:areEqualInt(1, events:length());
		local FileWatchEvent is ev1: events:get(index: 0, default: FileWatchEvent());
		Assert:isTrue(ev1:kind == FileChangeKind:MODIFIED);
		Assert:areEqualInt(15, ev1:info:size);

		# Delete file
		events:clear();
		File:fileRemove(path: target);
		watcher:pollOnce(timeoutMs: 25);
		Time:sleepMs(ms: 55);
		watcher:pollOnce(timeoutMs: 10);

		Assert:areEqualInt(1, events:length());
		local FileWatchEvent is ev2: events:get(index: 0, default: FileWatchEvent());
		Assert:isTrue(ev2:kind == FileChangeKind:DELETED);
		Assert:isFalse(ev2:info:exists);

		watcher:stop();
		Assert:isFalse(watcher:isRunning());
		Dir:removeDir(path: sub);
		Dir:removeDir(path: root);
	}

	Function is testFallbackWatcherAndAsyncScope(){
		local String is root: :freshWatchDir(suffix: 'fallback');
		local String is target: root . '/manual.md';
		if { File:fileExists(path: target) } then { File:fileRemove(path: target); }

		local FileWatcher is fb: (
			rootPath: root,
			debounceMs: 20,
			fallbackPollMs: 10,
			forceFallback: true
		);
		local Array of FileWatchEvent is fbEvents: Array();
		fb:subscribe(handler: local Function(FileWatchEvent is ev){
			fbEvents:add(item: ev);
		});
		Assert:isTrue(fb:start());
		Assert:isTrue(fb:activeBackend == FileWatchBackend:FALLBACK);

		File:fileWriteResult(path: target, content: '# Manual'):isOk();
		Time:sleepMs(ms: 20);
		fb:pollOnce(timeoutMs: 0);
		Time:sleepMs(ms: 30);
		fb:pollOnce(timeoutMs: 0);

		Assert:isTrue(fbEvents:length() >= 1);
		local FileWatchEvent is fev: fbEvents:get(index: 0, default: FileWatchEvent());
		Assert:areEqualString(target, fev:path);
		Assert:isTrue(fev:kind == FileChangeKind:CREATED);
		Assert:isTrue(fev:backend == FileWatchBackend:FALLBACK);
		Assert:areEqualInt(8, fev:info:size);
		fb:stop();

		# Async ThreadScope test
		local String is asyncTarget: root . '/async.spec';
		if { File:fileExists(path: asyncTarget) } then { File:fileRemove(path: asyncTarget); }
		local FileWatcher is aw: (rootPath: root, debounceMs: 20);
		local Array of FileWatchEvent is asyncEvents: Array();
		aw:subscribe(handler: local Function(FileWatchEvent is ev){
			asyncEvents:add(item: ev);
		});

		ThreadScope:open(body: local Function(ThreadScope is scope){
			local Task of Void is t: aw:startAsync(scope: scope);
			Time:sleepMs(ms: 30);
			File:fileWriteResult(path: asyncTarget, content: 'async'):isOk();
			Time:sleepMs(ms: 100);
			aw:stop();
			t:await();
		});

		Assert:isTrue(asyncEvents:length() >= 1);
		File:fileRemove(path: target);
		File:fileRemove(path: asyncTarget);
		Dir:removeDir(path: root);
	}
}
