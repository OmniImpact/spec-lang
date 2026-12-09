#! Package specdbg:util
#! Crash-report formatting, Spec symbol demangling, and relative path helpers for [SpecDbg].

Class is DbgFormat{
	replace [String] is namespace: ['specdbg', 'util'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'sys', [DateTime, File, Path, Process]],
		['base', 'tooling', 'debug', DapFrame]
	];

	held DbgFormat is shared: ();

	## Formats a mangled LLVM/Spec symbol name into readable Spec syntax (e.g. `Slab_allocSlot` -> `Slab:allocSlot()`).
	Function of String is demangleSymbol(String is rawName){
		if { rawName == '' } then { return '<unknown>()'; }
		if { rawName:startsWith(prefix: '__anon_') } then {
			local String is cid: rawName:substring(start: 7, end: rawName:length());
			return "<closure #{{cid}}>()";
		}
		if { rawName:startsWith(prefix: '__') || rawName:startsWith(prefix: 'spec_') || rawName:startsWith(prefix: 'pal_') } then {
			return "{{rawName}}()";
		}
		if { !rawName:contains(needle: '_') } then {
			return "{{rawName}}()";
		}
		local Array of String is parts: rawName:split(delimiter: '_');
		local String is out: '';
		local Boolean is inGenerics: false;
		local Int is i: 0;
		while { i < parts:length() } {
			local String is seg: parts:get(index: i, default: '');
			if { seg == '' } then {
				if { i + 1 < parts:length() } then {
					local String is arg: parts:get(index: i + 1, default: '');
					if { arg != '' } then {
						if { !inGenerics } then {
							out: "{{out}} of {{arg}}";
							inGenerics: true;
						} else {
							out: "{{out}}, {{arg}}";
						}
						i: i + 1;
					}
				}
			} else {
				inGenerics: false;
				if { out == '' } then {
					out: seg;
				} else {
					out: "{{out}}:{{seg}}";
				}
			}
			i: i + 1;
		}
		if { out == '' } then { return "{{rawName}}()"; }
		return "{{out}}()";
	}

	local Function of String is ensureTrailingSlash(String is dir){
		if { dir == '' } then { return ''; }
		local String is norm: Path():normalize(path: dir);
		if { norm:endsWith(suffix: '/') } then { return norm; }
		return "{{norm}}/";
	}

	local Function of Boolean is isFrameworkRoot(String is root){
		return root:endsWith(suffix: '/stdlib') || root:endsWith(suffix: '/compiler') || root:endsWith(suffix: '/tooling');
	}

	local Function of String is projectRootFromFile(String is filePath){
		if { filePath == '' || !filePath:endsWith(suffix: '.spec') } then { return ''; }
		local String is norm: Path():normalize(path: filePath);
		local Int is idx: norm:indexOf(search: '/src/');
		if { idx <= 0 } then { return ''; }
		return norm:substring(start: 0, end: idx);
	}

	## Detects the project source directory from [explicitDir] or the call stack [frames].
	Function of String is detectSourceDir(Array of DapFrame is frames, String is explicitDir: ''){
		if { explicitDir != '' } then {
			return ensureTrailingSlash(dir: explicitDir);
		}
		local String is fallback: '';
		local Int is i: frames:length() - 1;
		while { i >= 0 } {
			local String is root: projectRootFromFile(filePath: frames:get(index: i):file);
			if { root != '' } then {
				if { !isFrameworkRoot(root: root) } then {
					return ensureTrailingSlash(dir: root);
				}
				if { fallback == '' } then { fallback: root; }
			}
			i: i - 1;
		}
		if { fallback != '' } then {
			return ensureTrailingSlash(dir: fallback);
		}
		return ensureTrailingSlash(dir: Process():getEnv(key: 'PWD', default: '.'));
	}

	## Derives the application name from [sourceDir] or [programPath].
	Function of String is detectAppName(String is sourceDir, String is programPath){
		local Path is p: ();
		if { sourceDir != '' } then {
			local String is dirBase: p:basename(path: sourceDir);
			if { dirBase != '' && dirBase != '.' && dirBase != '/' && dirBase != 'stdlib' && dirBase != 'compiler' && dirBase != 'tooling' } then {
				return dirBase;
			}
		}
		return p:basename(path: programPath);
	}

	## Resolves [programPath] to an absolute normalized path.
	Function of String is resolveProgramPath(String is programPath){
		local Path is p: ();
		if { p:isAbsolute(path: programPath) } then {
			return p:normalize(path: programPath);
		}
		return p:join(a: Process():getEnv(key: 'PWD', default: '.'), b: programPath);
	}

	local Function of Array of String is nonEmptySegments(String is path){
		local Array of String is raw: path:split(delimiter: '/');
		local Array of String is out: Array();
		times raw:length() { (Int is i)
			local String is s: raw:get(index: i, default: '');
			if { s != '' } then { out:add(item: s); }
		}
		return out;
	}

	## Computes the relative path from [baseDir] to [targetPath].
	Function of String is relativePath(String is baseDir, String is targetPath){
		if { targetPath == '' } then { return ''; }
		local Path is p: ();
		local String is normBase: p:normalize(path: baseDir);
		local String is normTarget: p:normalize(path: targetPath);
		if { !p:isAbsolute(path: normBase) || !p:isAbsolute(path: normTarget) } then {
			return normTarget;
		}
		local Array of String is bSegs: nonEmptySegments(path: normBase);
		local Array of String is tSegs: nonEmptySegments(path: normTarget);
		local Int is common: 0;
		while { common < bSegs:length() && common < tSegs:length() && bSegs:get(index: common) == tSegs:get(index: common) } {
			common: common + 1;
		}
		local Array of String is rel: Array();
		local Int is ups: bSegs:length() - common;
		times ups {
			rel:add(item: '..');
		}
		local Int is ti: common;
		while { ti < tSegs:length() } {
			rel:add(item: tSegs:get(index: ti));
			ti: ti + 1;
		}
		if { rel:length() == 0 } then { return '.'; }
		return rel:join(separator: '/');
	}

	## Formats `[line:column]` (or `[line]` when column is unavailable, or `''` when line <= 0).
	Function of String is formatLoc(Int is line, Int is column){
		if { line <= 0 } then { return ''; }
		if { column > 0 } then { return "[{{line}}:{{column}}]"; }
		return "[{{line}}]";
	}

	## Formats a relative file and location string for the `From:` header line.
	Function of String is formatFromLocation(DapFrame is frame, String is sourceDir){
		local String is rel: relativePath(baseDir: sourceDir, targetPath: frame:file);
		local String is loc: formatLoc(line: frame:line, column: frame:column);
		if { rel != '' && loc != '' } then { return "{{rel}} {{loc}}"; }
		if { rel != '' } then { return rel; }
		return demangleSymbol(rawName: frame:name);
	}

	local Function of String is repeatSpace(Int is count){
		local Array of String is parts: Array();
		times count {
			parts:add(item: ' ');
		}
		return parts:join(separator: '');
	}

	## Returns the current local wall-clock timestamp formatted as `YYYY-MM-DD HH:MM:SS`.
	Function of String is currentTimestamp(){
		local DateTime is now: DateTime():now();
		return "{{now:formatDate()}} {{now:formatTime()}}";
	}

	## Returns `true` when [frame] originates inside [sourceDir].
	Function of Boolean is isLocalFrame(DapFrame is frame, String is sourceDir){
		if { frame:file == '' || sourceDir == '' } then { return false; }
		local String is rel: relativePath(baseDir: sourceDir, targetPath: frame:file);
		return rel != '' && !rel:startsWith(prefix: '..');
	}

	local Function of String is classOwnerKey(DapFrame is frame){
		local String is sym: demangleSymbol(rawName: frame:name);
		local Int is lastColon: -1;
		times sym:length() { (Int is i)
			if { sym:substring(start: i, end: i + 1) == ':' } then { lastColon: i; }
		}
		if { lastColon > 0 } then { return sym:substring(start: 0, end: lastColon); }
		return sym;
	}

	## Returns `true` when frames [a] and [b] belong to the same Spec class/file.
	Function of Boolean is sameClassGroup(DapFrame is a, DapFrame is b){
		if { a:file != '' && b:file != '' } then {
			return a:file == b:file;
		}
		return classOwnerKey(frame: a) == classOwnerKey(frame: b);
	}

	## Computes per-frame nesting depths for a slice of [frames] from [startIndex] for [count] frames,
	## incrementing while staying in the same class and resetting to 0 when exiting a class.
	Function of Array of Int is computeClassDepths(Array of DapFrame is frames, Int is startIndex, Int is count){
		local Array of Int is depths: Array();
		times count { (Int is i)
			if { i == 0 } then {
				depths:add(item: 0);
			} else {
				local DapFrame is prev: frames:get(index: startIndex + i - 1);
				local DapFrame is cur: frames:get(index: startIndex + i);
				if { sameClassGroup(a: prev, b: cur) } then {
					depths:add(item: depths:get(index: i - 1, default: 0) + 1);
				} else {
					depths:add(item: 0);
				}
			}
		}
		return depths;
	}

	## Formats a single class-nested tree line for frame [displayIndex] at [depth].
	Function of String is formatClassFrameLine(
		Int is displayIndex,
		DapFrame is frame,
		String is sourceDir,
		Int is depth,
		Boolean is hasChild,
		Boolean is hasNextTopGroup
	){
		local String is branch: '';
		if { depth == 0 } then {
			if { hasNextTopGroup } then {
				branch: if({ hasChild }, { '  ╠╦ ' }, { '  ╠ ' });
			} else {
				branch: if({ hasChild }, { '  ╚╦ ' }, { '  ╚ ' });
			}
		} else {
			local String is spine: if({ hasNextTopGroup }, { '  ║' }, { '   ' });
			local String is pad: repeatSpace(count: depth - 1);
			local String is corner: if({ hasChild }, { '╚╦ ' }, { '╚ ' });
			branch: "{{spine}}{{pad}}{{corner}}";
		}
		local String is loc: formatLoc(line: frame:line, column: frame:column);
		local String is idxPart: if({ loc != '' }, { "{{displayIndex}}:{{loc}}" }, { "{{displayIndex}}" });
		local String is sym: demangleSymbol(rawName: frame:name);
		local String is rel: relativePath(baseDir: sourceDir, targetPath: frame:file);
		if { rel != '' } then {
			return "{{branch}}{{idxPart}} `{{sym}}` in `{{rel}}`";
		}
		return "{{branch}}{{idxPart}} `{{sym}}`";
	}

	## Formats the trailing truncation line aligned on the outer stack spine.
	Function of String is formatTruncatedLine(Int is remaining){
		return "  ╚ ... ({{remaining}} more frame(s))";
	}

	## Formats a Spec class/type name (without trailing `()`).
	Function of String is demangleTypeName(String is rawName){
		if { rawName == '' } then { return ''; }
		local String is withParens: demangleSymbol(rawName: rawName);
		if { withParens:endsWith(suffix: '()') } then {
			return withParens:substring(start: 0, end: withParens:length() - 2);
		}
		return withParens;
	}

	## Formats a local variable line nested under frame at [depth].
	Function of String is formatLocalLine(Int is depth, Boolean is hasNextTopGroup, Boolean is hasChild, String is name, String is typeName, String is value){
		local String is spine: if({ hasNextTopGroup }, { '  ║' }, { '   ' });
		local String is pad: repeatSpace(count: depth);
		local String is inner: if({ hasChild }, { '║' }, { ' ' });
		if { typeName != '' } then {
			return "{{spine}}{{pad}}{{inner}} {{name}} : {{typeName}} = {{value}}";
		}
		return "{{spine}}{{pad}}{{inner}} {{name}} = {{value}}";
	}

	local Function of String is padLineNumber(Int is n, Int is width){
		local String is s: "{{n}}";
		local Int is need: width - s:length();
		if { need <= 0 } then { return s; }
		return "{{repeatSpace(count: need)}}{{s}}";
	}

	## Reads a short source snippet around [line] in [filePath] for crash-site context.
	Function of Array of String is formatSourceContext(String is filePath, Int is line, Int is radius: 2){
		local Array of String is out: Array();
		if { filePath == '' || line <= 0 } then { return out; }
		local File is f: ();
		if { !f:fileExists(path: filePath) } then { return out; }
		local String is content: f:fileRead(path: filePath);
		if { content == '' } then { return out; }
		local Array of String is lines: content:split(delimiter: "\n");
		local Int is startLine: line - radius;
		if { startLine < 1 } then { startLine: 1; }
		local Int is endLine: line + 1;
		if { endLine > lines:length() } then { endLine: lines:length(); }
		local Int is numWidth: "{{endLine}}":length();
		local Int is ln: startLine;
		while { ln <= endLine } {
			local String is raw: lines:get(index: ln - 1, default: ''):replaceAll(search: "\t", replacement: '  ');
			local String is marker: if({ ln == line }, { '>' }, { ' ' });
			local String is numStr: padLineNumber(n: ln, width: numWidth);
			out:add(item: "  {{marker}} {{numStr}} | {{raw}}");
			ln: ln + 1;
		}
		return out;
	}
}
