#! Package base:tooling:install
#! Pure metadata, MIME, category, version-comparison, and action-selection helpers.

## Stateless utilities shared across platform installers, `specbuild`, and `specinstaller`.
Class is InstallMetaUtil{
	replace [String] is namespace: ['base', 'tooling', 'install'];

	merge [[String]] is using: [
		['base', 'core', [Result, SpecError]],
		['base', 'data', [as Json(), JsonError, JsonMapOptions, JsonMapper]],
		['base', 'struct', [Array, Map]],
		['base', 'sys', [DateTime, Process]],
		['base', 'tooling', 'install', [InstallAction, InstalledAppInfo, InstallManifest, InstallScope, InstallStep, StepStatus]]
	];

	## Deserializes [rawJson] into [target], skipping `null` keys so typed defaults survive `Json:stringify('') == 'null'`.
	held Function of Result[Boolean, JsonError] is deserializeSkippingNulls(String is rawJson, Any is target){
		local Result[Map of Any, JsonError] is parsed: Json:parseMapResult(text: rawJson);
		local Map of Any is rawObj: Map();
		local SpecError of JsonError is parseErr: (kind: JsonError:SYNTAX_ERROR, description: '');
		local Boolean is hasErr: false;
		match parsed when [
			Result:Ok: local Function of Void(Map of Any is m){
				rawObj: m;
			},
			Result:Err: local Function of Void(SpecError of JsonError is e){
				parseErr: e;
				hasErr: true;
			}
		]
		if { hasErr } then { return Result:Err(error: parseErr); }
		local Map of Any is clean: Map();
		local Array of String is keys: rawObj:keys();
		times keys:length() { (Int is i)
			local String is k: keys:get(index: i, default: '');
			if { k != '' } then {
				local Any is v: rawObj:get(key: k, default: Json:nullValue());
				if { !Json:isNull(value: v) } then {
					clean:set(key: k, value: v);
				}
			}
		}
		return JsonMapper():deserializeMapInto(obj: clean, target: target, options: JsonMapOptions(strict: false));
	}

	## Parses [rawMeta] JSON into an [InstallManifest], skipping `null` fields so typed string defaults survive.
	held Function of Result[InstallManifest, JsonError] is parseManifestResult(String is rawMeta){
		local InstallManifest is out: ();
		local SpecError of JsonError is err: (kind: JsonError:SYNTAX_ERROR, description: '');
		local Boolean is ok: false;
		match InstallMetaUtil:deserializeSkippingNulls(rawJson: rawMeta, target: out) when [
			Result:Ok: local Function of Void(Boolean is _v){ ok: true; },
			Result:Err: local Function of Void(SpecError of JsonError is e){ err: e; }
		]
		if { !ok } then { return Result:Err(error: err); }
		return Result:Ok(value: out);
	}

	## Returns the expected [StepStatus:PENDING] steps for [action] on the current OS so progress checklists render upfront.
	held Function of Array of InstallStep is plannedSteps(InstallAction is action){
		if { Process:isMacOs } then {
			if { action == InstallAction:UNINSTALL } then {
				return Array([InstallStep(id: 'remove', label: 'Remove application bundle', status: StepStatus:PENDING)]);
			}
			return Array([
				InstallStep(id: 'prep', label: 'Prepare destination', status: StepStatus:PENDING),
				InstallStep(id: 'bundle', label: 'Copy application bundle', status: StepStatus:PENDING),
				InstallStep(id: 'meta', label: 'Install icon & metadata', status: StepStatus:PENDING),
				InstallStep(id: 'sign', label: 'Sign & register app', status: StepStatus:PENDING)
			]);
		}
		if { Process:isWindows } then {
			if { action == InstallAction:UNINSTALL } then {
				return Array([
					InstallStep(id: 'reg', label: 'Remove registry entries', status: StepStatus:PENDING),
					InstallStep(id: 'shortcut', label: 'Remove Start Menu shortcut', status: StepStatus:PENDING),
					InstallStep(id: 'files', label: 'Remove application files', status: StepStatus:PENDING)
				]);
			}
			if { action == InstallAction:EXTRACT_STANDALONE } then {
				return Array([InstallStep(id: 'extract', label: 'Extract executable', status: StepStatus:PENDING)]);
			}
			return Array([
				InstallStep(id: 'copy', label: 'Copy executable', status: StepStatus:PENDING),
				InstallStep(id: 'shortcut', label: 'Create Start Menu shortcut', status: StepStatus:PENDING),
				InstallStep(id: 'reg', label: 'Register app & file associations', status: StepStatus:PENDING)
			]);
		}
		if { action == InstallAction:UNINSTALL } then {
			return Array([
				InstallStep(id: 'bin', label: 'Remove executable', status: StepStatus:PENDING),
				InstallStep(id: 'meta', label: 'Remove desktop entries & icons', status: StepStatus:PENDING),
				InstallStep(id: 'cache', label: 'Refresh desktop caches', status: StepStatus:PENDING)
			]);
		}
		if { action == InstallAction:EXTRACT_STANDALONE } then {
			return Array([InstallStep(id: 'extract', label: 'Extract executable', status: StepStatus:PENDING)]);
		}
		return Array([
			InstallStep(id: 'bin', label: 'Install executable', status: StepStatus:PENDING),
			InstallStep(id: 'icon', label: 'Install icon', status: StepStatus:PENDING),
			InstallStep(id: 'desktop', label: 'Write desktop entry', status: StepStatus:PENDING),
			InstallStep(id: 'cache', label: 'Refresh desktop caches', status: StepStatus:PENDING)
		]);
	}

	## Normalizes a file extension to lowercase with a leading dot (e.g. `SPEC` -> `.spec`).
	held Function of String is normalizeExt(String is ext){
		local String is e: ext:trim():toLower();
		if { e == '' } then { return ''; }
		if { !e:startsWith(prefix: '.') } then { return ".{{e}}"; }
		return e;
	}

	## Returns the MIME type string associated with file extension [ext].
	held Function of String is mimeTypeForExt(String is ext){
		local String is e: InstallMetaUtil:normalizeExt(ext: ext);
		return match(on: e, when: [
			'.spec':     { 'text/x-spec' },
			'.txt':      { 'text/plain' },
			'.md':       { 'text/markdown' },
			'.markdown': { 'text/markdown' },
			'.json':     { 'application/json' },
			'.c':        { 'text/x-csrc' },
			'.h':        { 'text/x-chdr' },
			'.cpp':      { 'text/x-c++src' },
			'.cc':       { 'text/x-c++src' },
			'.cxx':      { 'text/x-c++src' },
			'.hpp':      { 'text/x-c++hdr' },
			'.hh':       { 'text/x-c++hdr' },
			'.hxx':      { 'text/x-c++hdr' },
			'.py':       { 'text/x-python' },
			'.java':     { 'text/x-java' },
			'.rs':       { 'text/rust' },
			'.rb':       { 'application/x-ruby' },
			'.js':       { 'text/javascript' },
			'.mjs':      { 'text/javascript' },
			'.cjs':      { 'text/javascript' },
			'.jsx':      { 'text/javascript' },
			'.kt':       { 'text/x-kotlin' },
			'.kts':      { 'text/x-kotlin' },
			'.css':      { 'text/css' },
			'.cs':       { 'text/x-csharp' },
			'.php':      { 'application/x-php' },
			'.phtml':    { 'application/x-php' },
			'.sql':      { 'application/sql' },
			'.html':     { 'text/html' },
			'.htm':      { 'text/html' },
			'.xhtml':    { 'text/html' },
			'.xml':      { 'application/xml' },
			'.svg':      { 'image/svg+xml' },
			else:        { if({ e:length() > 1 }, { "text/x-{{e:substring(start: 1, end: e:length())}}" }, { 'text/plain' }) }
		]);
	}

	## Returns `true` when [ext] requires a custom shared-mime-info XML glob on Linux.
	held Function of Boolean is needsCustomMimeDef(String is ext){
		local String is e: InstallMetaUtil:normalizeExt(ext: ext);
		return e == '.spec' || e == '.kt' || e == '.kts';
	}

	## Normalizes a FreeDesktop desktop-entry category name.
	held Function of String is normalizeCategory(String is cat){
		local String is c: cat:trim();
		if { c == '' } then { return 'Utility'; }
		local String is low: c:toLower();
		if { low == 'utility' || low == 'utilities' || low == 'accessories' } then { return 'Utility'; }
		if { low == 'development' || low == 'dev' || low == 'ide' } then { return 'Development'; }
		if { low == 'graphics' } then { return 'Graphics'; }
		if { low == 'office' } then { return 'Office'; }
		if { low == 'network' || low == 'internet' } then { return 'Network'; }
		if { low == 'system' } then { return 'System'; }
		if { low == 'settings' } then { return 'Settings'; }
		if { low == 'game' || low == 'games' } then { return 'Game'; }
		return c;
	}

	## Escapes XML special characters (`&`, `<`, `>`) inside [s].
	held Function of String is escapeXml(String is s){
		return s:replaceAll(search: '&', replacement: '&amp;')
			:replaceAll(search: '<', replacement: '&lt;')
			:replaceAll(search: '>', replacement: '&gt;');
	}

	## Appends [val] to [list] when non-empty and not already present.
	held Function is appendUniqueStr(Array of String is list, String is val){
		if { val == '' } then { return; }
		local Boolean is found: false;
		times list:length() { (Int is i)
			if { list:get(index: i, default: '') == val } then { found: true; }
		}
		if { !found } then { list:add(item: val); }
	}

	## Returns `true` when [list] contains [val].
	held Function of Boolean is arrayContainsStr(Array of String is list, String is val){
		local Boolean is found: false;
		times list:length() { (Int is i)
			if { list:get(index: i, default: '') == val } then { found: true; }
		}
		return found;
	}

	## Returns `true` on OSes where users typically customize installation paths (Linux and Windows).
	held Function of Boolean is supportsCustomInstallDir(){
		return !Process:isMacOs;
	}

	local held Function of Int is parseLeadingInt(String is raw){
		local Int is val: 0;
		local Boolean is started: false;
		local Int is i: 0;
		while { i < raw:length() } {
			local Int is ch: raw:byteAt(index: i, default: 0);
			if { ch >= 48 && ch <= 57 } then {
				started: true;
				val: val * 10 + (ch - 48);
				i: i + 1;
			} else {
				i: raw:length();
			}
		}
		return if({ started }, { val }, { 0 });
	}

	local held Function of String is stripVersionPrefix(String is raw){
		local String is s: raw:trim();
		if { (s:startsWith(prefix: 'v') || s:startsWith(prefix: 'V')) && s:length() > 1 } then {
			return s:substring(start: 1, end: s:length());
		}
		return s;
	}

	## Compares two semver-like version strings (`-1` if `a < b`, `0` if equal, `1` if `a > b`).
	## Ignores leading `v`/`V` and ranks pre-release suffixes (`-alpha`) below release versions.
	held Function of Int is compareVersions(String is a, String is b){
		local String is sa: InstallMetaUtil:stripVersionPrefix(raw: a);
		local String is sb: InstallMetaUtil:stripVersionPrefix(raw: b);
		local Int is plusA: sa:indexOf(search: '+');
		if { plusA >= 0 } then { sa: sa:substring(start: 0, end: plusA); }
		local Int is plusB: sb:indexOf(search: '+');
		if { plusB >= 0 } then { sb: sb:substring(start: 0, end: plusB); }
		local Int is dashA: sa:indexOf(search: '-');
		local Int is dashB: sb:indexOf(search: '-');
		local String is preA: if({ dashA >= 0 }, { sa:substring(start: dashA + 1, end: sa:length()) }, { '' });
		local String is preB: if({ dashB >= 0 }, { sb:substring(start: dashB + 1, end: sb:length()) }, { '' });
		local String is coreA: if({ dashA >= 0 }, { sa:substring(start: 0, end: dashA) }, { sa });
		local String is coreB: if({ dashB >= 0 }, { sb:substring(start: 0, end: dashB) }, { sb });
		local Array of String is pa: coreA:split(delimiter: '.');
		local Array of String is pb: coreB:split(delimiter: '.');
		local Int is maxLen: if({ pa:length() > pb:length() }, { pa:length() }, { pb:length() });
		local Int is idx: 0;
		while { idx < maxLen } {
			local Int is na: InstallMetaUtil:parseLeadingInt(raw: pa:get(index: idx, default: '0'));
			local Int is nb: InstallMetaUtil:parseLeadingInt(raw: pb:get(index: idx, default: '0'));
			if { na < nb } then { return -1; }
			if { na > nb } then { return 1; }
			idx: idx + 1;
		}
		if { preA == '' && preB != '' } then { return 1; }
		if { preA != '' && preB == '' } then { return -1; }
		if { preA < preB } then { return -1; }
		if { preA > preB } then { return 1; }
		return 0;
	}

	## Formats an epoch-second timestamp as `YYYY-MM-DD HH:MM UTC`, or `'Unknown'` when `<= 0`.
	held Function of String is formatBuildDate(Int is epochSec){
		if { epochSec <= 0 } then { return 'Unknown'; }
		local DateTime is dt: DateTime():fromEpochMs(epochMs: epochSec * 1000);
		return dt:formatIso():replaceAll(search: 'T', replacement: ' '):replaceAll(search: 'Z', replacement: ' UTC');
	}

	## Returns a human label comparing installer [pkgTs] against installed [instTs].
	held Function of String is buildDateComparison(Int is instTs, Int is pkgTs){
		if { instTs <= 0 || pkgTs <= 0 } then { return ''; }
		if { pkgTs > instTs } then { return 'Newer build'; }
		if { pkgTs < instTs } then { return 'Older build'; }
		return 'Same build';
	}

	## Returns the appropriate [InstallAction] list for [info] compared against [pkg].
	held Function of Array of InstallAction is availableActions(InstalledAppInfo is info, InstallManifest is pkg){
		if { !info:installed } then { return Array([InstallAction:INSTALL]); }
		if { !info:hasMetadata || info:version == '' || info:version == 'Unknown' } then {
			return Array([InstallAction:REINSTALL, InstallAction:UNINSTALL]);
		}
		local Int is cmp: InstallMetaUtil:compareVersions(a: pkg:version, b: info:version);
		if { cmp > 0 } then { return Array([InstallAction:UPGRADE, InstallAction:UNINSTALL]); }
		if { cmp < 0 } then { return Array([InstallAction:DOWNGRADE, InstallAction:UNINSTALL]); }
		return Array([InstallAction:REINSTALL, InstallAction:UNINSTALL]);
	}

	## Returns the UI display label for [action].
	held Function of String is actionLabel(InstallAction is action){
		return match(on: action, when: [
			InstallAction:INSTALL:            { 'Install' },
			InstallAction:UPGRADE:            { 'Upgrade' },
			InstallAction:DOWNGRADE:          { 'Downgrade' },
			InstallAction:REINSTALL:          { 'Reinstall' },
			InstallAction:UNINSTALL:          { 'Uninstall' },
			InstallAction:EXTRACT_STANDALONE: { 'Extract Standalone' }
		]);
	}

	## Returns the CLI token for [action].
	held Function of String is actionToken(InstallAction is action){
		return match(on: action, when: [
			InstallAction:INSTALL:            { 'install' },
			InstallAction:UPGRADE:            { 'upgrade' },
			InstallAction:DOWNGRADE:          { 'downgrade' },
			InstallAction:REINSTALL:          { 'reinstall' },
			InstallAction:UNINSTALL:          { 'uninstall' },
			InstallAction:EXTRACT_STANDALONE: { 'extract' }
		]);
	}

	## Parses a CLI [token] into an [InstallAction].
	held Function of InstallAction is parseActionToken(String is token){
		return match(on: token:trim():toLower(), when: [
			'upgrade':   { InstallAction:UPGRADE },
			'downgrade': { InstallAction:DOWNGRADE },
			'reinstall': { InstallAction:REINSTALL },
			'uninstall': { InstallAction:UNINSTALL },
			'extract':   { InstallAction:EXTRACT_STANDALONE },
			else:        { InstallAction:INSTALL }
		]);
	}

	## Returns the CLI token for [scope].
	held Function of String is scopeToken(InstallScope is scope){
		return if({ scope == InstallScope:SYSTEM }, { 'system' }, { 'user' });
	}

	## Parses a CLI [token] into an [InstallScope].
	held Function of InstallScope is parseScopeToken(String is token){
		return if({ token:trim():toLower() == 'system' }, { InstallScope:SYSTEM }, { InstallScope:USER });
	}

	## Returns the display label for [scope].
	held Function of String is scopeLabel(InstallScope is scope){
		return if({ scope == InstallScope:SYSTEM }, { 'System' }, { 'User' });
	}

	## Returns the wire token for [status].
	held Function of String is stepStatusToken(StepStatus is status){
		return match(on: status, when: [
			StepStatus:PENDING: { 'pending' },
			StepStatus:RUNNING: { 'running' },
			StepStatus:DONE:    { 'done' },
			StepStatus:FAILED:  { 'failed' },
			StepStatus:SKIPPED: { 'skipped' }
		]);
	}

	## Parses a wire [token] into a [StepStatus].
	held Function of StepStatus is parseStepStatusToken(String is token){
		return match(on: token:trim():toLower(), when: [
			'running': { StepStatus:RUNNING },
			'done':    { StepStatus:DONE },
			'failed':  { StepStatus:FAILED },
			'skipped': { StepStatus:SKIPPED },
			else:      { StepStatus:PENDING }
		]);
	}
}
