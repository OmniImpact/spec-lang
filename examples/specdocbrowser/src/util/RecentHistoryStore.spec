#! Package specdocbrowser:util
#! Persistent MRU store for up to 10 recently opened project directories, backed by [AppConfig].

Class is RecentHistoryStore{
	replace [String] is namespace: ['specdocbrowser', 'util'];

	merge [[String]] is using: [
		['base', 'sys', [as Path(), as Dir()]],
		['base', 'struct', Array],
		['base', 'data', AppConfig]
	];

	held Int is MAX_RECENT: 10;

	Array of String is entries: Array();
	local AppConfig is config: AppConfig(appName: 'specdocbrowser', fileName: 'recent.txt');

	replace Function is init(String is appName: 'specdocbrowser', String is fileName: 'recent.txt'){
		:config: AppConfig(appName: appName, fileName: fileName);
	}

	## Loads saved recent directories from [AppConfig], keeping only existing directories up to [MAX_RECENT].
	Function is load(){
		:entries:clear();
		local String is raw: :config:loadText();
		if({ raw == '' }, { return; });
		local String is lf: String:fromCodePoint(code: 10);
		local String is crlf: String:fromCodePoint(code: 13) . lf;
		local Array of String is lines: raw:sReplaceAll(search: crlf, replacement: lf):sSplit(delimiter: lf);
		local Int is i: 0;
		while({ i < lines:length() && :entries:length() < RecentHistoryStore:MAX_RECENT }, {
			local String is d: lines:get(index: i):trim();
			if({ d != '' && isDir(path: d) }, {
				:entries:add(item: d);
			});
			i: i + 1;
		});
	}

	## Persists [entries] to [AppConfig].
	Function is save(){
		local String is lf: String:fromCodePoint(code: 10);
		local String is out: '';
		local Int is i: 0;
		while({ i < :entries:length() }, {
			if({ out == '' }, { out: :entries:get(index: i); }, { out: out . lf . :entries:get(index: i); });
			i: i + 1;
		});
		:config:saveText(content: out);
	}

	## Prepends [dirPath] (deduplicated, capped at [MAX_RECENT]) if it is an existing directory, and saves.
	##
	## @param dirPath: Directory path to record.
	## @return: `true` if [dirPath] was valid and recorded.
	Function of Boolean is record(String is dirPath){
		local String is norm: normalize(path: dirPath);
		if({ norm == '' || !isDir(path: norm) }, { return false; });
		local Array of String is nextList: Array();
		nextList:add(item: norm);
		local Int is i: 0;
		while({ i < :entries:length() && nextList:length() < RecentHistoryStore:MAX_RECENT }, {
			local String is existing: :entries:get(index: i);
			if({ existing != norm }, {
				nextList:add(item: existing);
			});
			i: i + 1;
		});
		:entries: nextList;
		:save();
		return true;
	}
}
