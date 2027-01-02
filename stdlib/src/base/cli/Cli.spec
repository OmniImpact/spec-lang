#! Package base:cli
#! JSON-driven CLI parser and `--help` generator backed by `base:sys:Bundle`.

Class is Cli{
	replace [String] is namespace: ['base', 'cli'];

	merge [[String]] is using: [
		['base', 'cli', CliOption],
		['base', 'data', Json],
		['base', 'struct', [Array, Map]],
		['base', 'sys', [Bundle, as File(), as Output(), as Process()]]
	];

	String is appName: '';
	String is appVersion: '';
	String is appDescription: '';
	String is appBackend: '';
	String is usageLine: '';
	[CliOption] is options: [];
	Map of String is values: Map();
	Array of String is posArgs: Array();
	Boolean is helpRequested: false;
	Boolean is versionRequested: false;
	String is errorMessage: '';
	Boolean is quiet: false;
	Boolean is stopAtFirstPositional: false;

	## Initializes a new [Cli] instance with [quiet], [jsonText], [bundlePath].
	replace Function is init(Boolean is quiet: false, String is jsonText: '', String is bundlePath: 'cli.json'){
		:quiet: quiet;
		if { jsonText != '' } then {
			loadSchema(jsonText: jsonText);
			return;
		}
		if { bundlePath != '' } then {
			local Bundle is b: (autoLoad: true);
			if { b:isBundled() } then {
				if { b:has(path: bundlePath) } then {
					local String is txt: b:readText(path: bundlePath, default: '');
					if { txt != '' } then {
						loadSchema(jsonText: txt);
					}
				}
				if { appBackend == '' && b:has(path: '.specbuild/config.json') } then {
					local String is cfgTxt: b:readText(path: '.specbuild/config.json', default: '');
					if { cfgTxt != '' } then {
						local Json is jb: ();
						local Map of Any is cfgObj: jb:parseObjectText(text: cfgTxt);
						appBackend: jb:getString(obj: cfgObj, key: 'backend');
					}
				}
				if { options:length() > 0 } then { return; }
			}
		}
		ensureDefaultHelp();
	}

	local Function is ensureDefaultHelp(){
		local Boolean is hasHelp: false;
		local Int is i: 0;
		while { i < options:length() } {
			local CliOption is opt: options:get(index: i);
			if { opt:longName == 'help' || opt:shortName == 'h' } then {
				hasHelp: true;
			}
			i: i + 1;
		}
		if { !hasHelp } then {
			options:push(item: CliOption(
				shortName: 'h',
				longName: 'help',
				optType: 'bool',
				description: 'Show this help message'
			));
		}
	}

	## Loads option definitions from a JSON schema string.
	Function is loadSchema(String is jsonText){
		options: [];
		if { jsonText:trim() == '' } then {
			ensureDefaultHelp();
			return;
		}
		local Json is j: ();
		local Map of Any is root: j:parseObjectText(text: jsonText);
		appName: j:getString(obj: root, key: 'name');
		appVersion: j:getString(obj: root, key: 'version');
		appDescription: j:getString(obj: root, key: 'description');
		appBackend: j:getString(obj: root, key: 'backend');
		usageLine: j:getString(obj: root, key: 'usage');
		stopAtFirstPositional: j:getBool(obj: root, key: 'stopAtFirstPositional', default: false);

		local Array of Any is optsArr: j:getArray(obj: root, key: 'options');
		local Int is i: 0;
		while { i < optsArr:length() } {
			local Map of Any is o: j:getObjectAt(arr: optsArr, index: i);
			local CliOption is opt: (
				shortName: j:getString(obj: o, key: 'short'),
				longName: j:getString(obj: o, key: 'long'),
				optType: j:getString(obj: o, key: 'type', default: 'string'),
				defaultVal: j:getString(obj: o, key: 'default'),
				argLabel: j:getString(obj: o, key: 'arg'),
				description: j:getString(obj: o, key: 'description'),
				required: j:getBool(obj: o, key: 'required', default: false)
			);
			if { opt:canonicalKey() != '' } then {
				options:push(item: opt);
			}
			i: i + 1;
		}
		ensureDefaultHelp();
	}

	local Function of CliOption is findByLong(String is name){
		local Int is i: 0;
		while { i < options:length() } {
			local CliOption is opt: options:get(index: i);
			if { opt:longName == name } then { return opt; }
			i: i + 1;
		}
		return CliOption();
	}

	local Function of CliOption is findByShort(String is name){
		local Int is i: 0;
		while { i < options:length() } {
			local CliOption is opt: options:get(index: i);
			if { opt:shortName == name } then { return opt; }
			i: i + 1;
		}
		return CliOption();
	}

	local Function is storeOptionValue(CliOption is opt, String is val){
		local String is k: opt:canonicalKey();
		if { k == '' } then { return; }
		if { opt:optType == 'list' && values:has(key: k) } then {
			local String is prev: values:getString(key: k);
			if { prev != '' } then {
				values:set(key: k, value: prev . "\n" . val);
			} else {
				values:set(key: k, value: val);
			}
		} else {
			values:set(key: k, value: val);
		}
		if { k == 'help' && val == 'true' } then {
			helpRequested: true;
		}
		if { k == 'version' && val == 'true' } then {
			versionRequested: true;
		}
	}

	## Parses raw CLI arguments (`Process:rawArgs()`).
	## Returns `false` if `--help`/`--version` was handled or validation failed.
	Function of Boolean is parse(Array of String is rawArgs){
		values: Map();
		posArgs: Array();
		helpRequested: false;
		versionRequested: false;
		errorMessage: '';

		local Int is di: 0;
		while { di < options:length() } {
			local CliOption is opt: options:get(index: di);
			if { opt:defaultVal != '' } then {
				values:set(key: opt:canonicalKey(), value: opt:defaultVal);
			}
			di: di + 1;
		}

		local Boolean is onlyPositional: false;
		local Int is i: 0;
		local Int is n: rawArgs:length();
		while { i < n } {
			local String is tok: rawArgs:get(index: i, default: '');
			if { onlyPositional } then {
				posArgs:add(item: tok);
				i: i + 1;
			} else {
				if { tok == '--' } then {
					onlyPositional: true;
					i: i + 1;
				} else {
					if { tok:startsWith(prefix: '--') && tok:length() > 2 } then {
						local String is body: tok:substring(start: 2, end: tok:length());
						local Int is eq: body:indexOf(search: '=', default: -1);
						if { eq > 0 } then {
							local String is name: body:substring(start: 0, end: eq);
							local String is val: body:substring(start: eq + 1, end: body:length());
							local CliOption is opt: findByLong(name: name);
							if { opt:canonicalKey() != '' } then {
								storeOptionValue(opt: opt, val: val);
							} else {
								values:set(key: name, value: val);
							}
						} else {
							local CliOption is opt: findByLong(name: body);
							if { opt:canonicalKey() != '' } then {
								if { opt:optType == 'bool' } then {
									storeOptionValue(opt: opt, val: 'true');
								} else {
									if { i + 1 < n } then {
										i: i + 1;
										storeOptionValue(opt: opt, val: rawArgs:get(index: i, default: ''));
									} else {
										errorMessage: 'missing value for --' . body;
									}
								}
							} else {
								if { i + 1 < n && !rawArgs:get(index: i + 1, default: ''):startsWith(prefix: '-') } then {
									i: i + 1;
									values:set(key: body, value: rawArgs:get(index: i, default: ''));
								} else {
									values:set(key: body, value: 'true');
								}
							}
						}
						i: i + 1;
					} else {
						if { tok:startsWith(prefix: '-') && tok:length() > 1 } then {
							i: parseShortOption(rawArgs: rawArgs, idx: i, n: n, tok: tok);
						} else {
							posArgs:add(item: tok);
							if { stopAtFirstPositional } then {
								onlyPositional: true;
							}
							i: i + 1;
						}
					}
				}
			}
		}

		return finalizeParse();
	}

	local Function of Int is parseShortOption(Array of String is rawArgs, Int is idx, Int is n, String is tok){
		local Int is i: idx;
		local String is body: tok:substring(start: 1, end: tok:length());
		local Int is eq: body:indexOf(search: '=', default: -1);
		if { eq > 0 } then {
			local String is sname: body:substring(start: 0, end: eq);
			local String is val: body:substring(start: eq + 1, end: body:length());
			local CliOption is opt: findByShort(name: sname);
			if { opt:canonicalKey() != '' } then {
				storeOptionValue(opt: opt, val: val);
			} else {
				values:set(key: sname, value: val);
			}
			return i + 1;
		}
		local CliOption is opt: findByShort(name: body);
		if { opt:canonicalKey() != '' } then {
			if { opt:optType == 'bool' } then {
				storeOptionValue(opt: opt, val: 'true');
				return i + 1;
			}
			if { i + 1 < n } then {
				i: i + 1;
				storeOptionValue(opt: opt, val: rawArgs:get(index: i, default: ''));
			} else {
				errorMessage: 'missing value for -' . body;
			}
			return i + 1;
		}
		if { i + 1 < n && !rawArgs:get(index: i + 1, default: ''):startsWith(prefix: '-') } then {
			i: i + 1;
			values:set(key: body, value: rawArgs:get(index: i, default: ''));
		} else {
			values:set(key: body, value: 'true');
		}
		return i + 1;
	}

	## Parses an already-built `Map of String to String` (such as `init(args:)`
	## or programmatic `Driver:init(args:)` calls), normalizing aliases and defaults.
	Function of Boolean is parseMap(Map of String is args){
		values: Map();
		posArgs: Array();
		helpRequested: false;
		versionRequested: false;
		errorMessage: '';

		local Int is di: 0;
		while { di < options:length() } {
			local CliOption is opt: options:get(index: di);
			if { opt:defaultVal != '' } then {
				values:set(key: opt:canonicalKey(), value: opt:defaultVal);
			}
			di: di + 1;
		}

		local Array of String is ks: args:keys();
		local Int is ki: 0;
		while { ki < ks:length() } {
			local String is k: ks:get(index: ki, default: '');
			local String is val: args:getString(key: k);
			if { k != '' } then {
				local CliOption is opt: findByLong(name: k);
				if { opt:canonicalKey() == '' } then {
					opt: findByShort(name: k);
				}
				if { opt:canonicalKey() != '' } then {
					if { opt:optType == 'bool' && val == '' } then {
						val: 'true';
					}
					storeOptionValue(opt: opt, val: val);
				} else {
					values:set(key: k, value: val);
				}
			}
			ki: ki + 1;
		}

		return finalizeParse();
	}

	## Parses [rawArgs] and exits the process on `--help`/`--version` (`0`) or errors ([failStatus]).
	Function is parseOrExitArgs(Array of String is rawArgs, Int is failStatus: 1){
		if { !parse(rawArgs: rawArgs) } then {
			if { helpRequested || versionRequested } then {
				exit(status: 0);
			}
			exit(status: failStatus);
		}
	}

	## Parses `Process:rawArgs()` and exits on `--help`/`--version` (`0`) or errors ([failStatus]).
	Function of Cli is parseOrExit(Int is failStatus: 1){
		parseOrExitArgs(rawArgs: rawArgs(), failStatus: failStatus);
		return :;
	}

	## Parses [args] (or `Process:rawArgs()` if [args] is empty) and exits on `--help`/errors.
	Function is parseOrExitMap(Map of String is args, Int is failStatus: 1){
		local Boolean is ok: if({ args:keys():length() > 0 }, {
			parseMap(args: args)
		}, {
			parse(rawArgs: rawArgs())
		});
		if { !ok } then {
			if { helpRequested || versionRequested } then {
				exit(status: 0);
			}
			exit(status: failStatus);
		}
	}

	local Function of Boolean is finalizeParse(){
		if { helpRequested } then {
			if { !quiet } then {
				printHelp();
			}
			return false;
		}

		if { versionRequested } then {
			if { !quiet } then {
				local String is vLine: if({ appName != '' }, { appName . ' ' }, { '' }) . appVersion;
				if { appBackend != '' } then { vLine: "{{vLine:trim()}} [{{appBackend}}]"; }
				line(text: vLine:trim());
			}
			return false;
		}

		if { errorMessage != '' } then {
			if { !quiet } then {
				local String is prefix: if({ appName != '' }, { appName . ': ' }, { '' });
				line(text: prefix . errorMessage);
			}
			return false;
		}

		local Int is ri: 0;
		while { ri < options:length() } {
			local CliOption is opt: options:get(index: ri);
			local String is k: opt:canonicalKey();
			if { opt:required && (!values:has(key: k) || values:getString(key: k) == '') } then {
				local String is flagLabel: if({ opt:shortName != '' }, { "-{{opt:shortName}}" }, { "--{{opt:longName}}" });
				if { opt:shortName != '' && opt:longName != '' } then {
					flagLabel: "-{{opt:shortName}} (or --{{opt:longName}})";
				}
				errorMessage: "missing required option {{flagLabel}}";
				if { !quiet } then {
					local String is prefix: if({ appName != '' }, { "{{appName}}: " }, { '' });
					line(text: "{{prefix}}{{errorMessage}}");
				}
				return false;
			}
			ri: ri + 1;
		}

		return true;
	}

	## Formats the aligned `--help` text from the JSON schema.
	Function of String is formatHelp(){
		local String is out: '';
		if { appName != '' } then {
			out: appName;
			if { appVersion != '' } then { out: "{{out}} {{appVersion}}"; }
			if { appBackend != '' } then { out: "{{out}} [{{appBackend}}]"; }
			if { appDescription != '' } then { out: "{{out}} - {{appDescription}}"; }
			out: "{{out}}\n";
		} else {
			if { appDescription != '' } then {
				out: "{{appDescription}}\n";
			}
			if { appBackend != '' } then {
				out: "{{out}}Backend: {{appBackend}}\n";
			}
		}

		if { usageLine != '' } then {
			out: "{{out}}Usage: {{usageLine}}\n";
		} else {
			if { appName != '' } then {
				out: "{{out}}Usage: {{appName}} [options]\n";
			}
		}

		if { options:length() > 0 } then {
			out: "{{out}}\nOptions:\n";
			local Array of String is leftCols: Array();
			local Int is maxLeft: 0;
			local Int is i: 0;
			while { i < options:length() } {
				local CliOption is opt: options:get(index: i);
				local String is left: '  ';
				if { opt:shortName != '' && opt:longName != '' } then {
					left: "{{left}}-{{opt:shortName}}, --{{opt:longName}}";
				} else {
					if { opt:shortName != '' } then {
						left: "{{left}}-{{opt:shortName}}";
					} else {
						left: "{{left}}    --{{opt:longName}}";
					}
				}
				if { opt:optType != 'bool' } then {
					local String is argLbl: if({ opt:argLabel != '' }, { opt:argLabel }, { 'value' });
					left: "{{left}} <{{argLbl}}>";
				}
				if { left:length() > maxLeft } then { maxLeft: left:length(); }
				leftCols:add(item: left);
				i: i + 1;
			}

			local Int is padTarget: maxLeft + 2;
			local Array of String is optLines: Array();
			i: 0;
			while { i < options:length() } {
				local CliOption is opt: options:get(index: i);
				local String is left: leftCols:get(index: i, default: '');
				local Array of String is padParts: Array();
				local Int is p: left:length();
				while { p < padTarget } {
					padParts:add(item: ' ');
					p: p + 1;
				}
				local String is desc: opt:description;
				if { opt:required } then {
					desc: desc . ' [required]';
				}
				if { opt:defaultVal != '' } then {
					desc: "{{desc}} (default: {{opt:defaultVal}})";
				}
				optLines:add(item: "{{left}}{{padParts:join(separator: '')}}{{desc}}");
				i: i + 1;
			}
			if { optLines:length() > 0 } then {
				local String is joinedOpts: optLines:join(separator: "\n");
				out: "{{out}}{{joinedOpts}}\n";
			}
		}
		return out;
	}

	## Executes print help.
	Function is printHelp(){
		line(text: formatHelp());
	}

	## Returns `true` when has ([name]).
	Function of Boolean is has(String is name){
		return values:has(key: name);
	}

	## Returns string for [name], [default].
	Function of String is getString(String is name, String is default: ''){
		return values:getString(key: name, default: default);
	}

	## Returns int for [name], [default].
	Function of Int is getInt(String is name, Int is default: 0){
		if { !values:has(key: name) } then { return default; }
		return values:getString(key: name):parseInt(default: default);
	}

	## Returns bool for [name].
	Function of Boolean is getBool(String is name){
		if { !values:has(key: name) } then { return false; }
		local String is v: values:getString(key: name):toLower();
		return v == 'true' || v == '1' || v == 'yes';
	}

	## Returns list for [name].
	Function of Array of String is getList(String is name){
		local Array of String is out: Array();
		if { !values:has(key: name) } then { return out; }
		local String is raw: values:getString(key: name);
		if { raw == '' } then { return out; }
		local Array of String is parts: raw:split(delimiter: "\n");
		local Int is i: 0;
		while { i < parts:length() } {
			local String is item: parts:get(index: i, default: '');
			if { item != '' } then {
				out:add(item: item);
			}
			i: i + 1;
		}
		return out;
	}

	## Computes/returns positionals (`Array of String`).
	Function of Array of String is positionals(){
		return posArgs;
	}

	## Computes/returns all values (`Map of String to String`).
	Function of Map of String is allValues(){
		return values;
	}
}
