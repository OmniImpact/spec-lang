#! Package specbind
#! Core binding layout extractor: runs a lightweight clang `sizeof`/`offsetof`/constant
#! probe against C headers and fills `.spec.tpl` templates.

Class is SpecBindEngine{
	replace [String] is namespace: ['specbind'];

	merge [[String]] is using: [
		['base', 'core', Result],
		['base', 'data', [JsonError, as Json()]],
		['base', 'struct', [Array, Map, as Sort()]],
		['base', 'sys', [as File(), as Process(), as Uri()]]
	];

	String is errorMessage: '';

	local Function of String is sanitizeIdent(String is raw){
		local String is s: raw:trim();
		if { s:startsWith(prefix: 'struct ') } then {
			s: s:substring(start: 7, end: s:length()):trim();
		}
		if { s:startsWith(prefix: 'union ') } then {
			s: s:substring(start: 6, end: s:length()):trim();
		}
		s: s:sReplaceAll(search: '.', replacement: '_');
		s: s:sReplaceAll(search: '-', replacement: '_');
		s: s:sReplaceAll(search: ' ', replacement: '_');
		return s:toUpper();
	}

	local Function of String is buildProbeSource(Map of Any is cfg, [String] is extraDefines){
		local Array of String is lines: Array();
		local Array is cfgDefs: Json:getArray(obj: cfg, key: 'defines');
		times cfgDefs:length() { (Int is di)
			local String is d: Json:getStringAt(arr: cfgDefs, index: di):trim();
			if { d != '' } then { lines:add(item: "#define {{d}}"); }
		}
		each extraDefines { (String is ed)
			local String is d: ed:trim();
			if { d != '' } then { lines:add(item: "#define {{d}}"); }
		}
		lines:add(item: '#include <stddef.h>');
		lines:add(item: '#include <stdint.h>');
		lines:add(item: '#include <stdio.h>');
		local Array is headers: Json:getArray(obj: cfg, key: 'headers');
		times headers:length() { (Int is hi)
			local String is h: Json:getStringAt(arr: headers, index: hi):trim();
			if { h != '' } then {
				if { h:startsWith(prefix: '<') && h:endsWith(suffix: '>') } then {
					lines:add(item: "#include {{h}}");
				} else {
					lines:add(item: "#include \"{{h}}\"");
				}
			}
		}
		local Array is fns: Json:getArray(obj: cfg, key: 'functions');
		times fns:length() { (Int is fi)
			local String is fn: Json:getStringAt(arr: fns, index: fi):trim();
			if { fn != '' } then {
				lines:add(item: "typedef __typeof__({{fn}}) _specbind_fn_check_{{fi}};");
			}
		}
		lines:add(item: 'int main(int argc, char** argv) {');
		lines:add(item: "\tFILE* out = (argc > 1) ? fopen(argv[1], \"w\") : stdout;");
		lines:add(item: "\tif (!out) return 1;");
		local Array is enums: Json:getArray(obj: cfg, key: 'enums');
		times enums:length() { (Int is ei)
			local String is en: Json:getStringAt(arr: enums, index: ei):trim();
			if { en != '' } then {
				lines:add(item: "\tfprintf(out, \"ENUM:{{en}}=%lld\\n\", (long long)({{en}}));");
			}
		}
		local Array is sizes: Json:getArray(obj: cfg, key: 'sizes');
		times sizes:length() { (Int is si)
			local String is st: Json:getStringAt(arr: sizes, index: si):trim();
			if { st != '' } then {
				local String is id: sanitizeIdent(raw: st);
				lines:add(item: "\tfprintf(out, \"SIZE:SIZE_{{id}}=%zu\\n\", sizeof({{st}}));");
			}
		}
		local Map of Any is structs: Json:getObject(obj: cfg, key: 'structs');
		local Array of String is stKeys: structs:keys();
		Sort:sortStrings(values: stKeys);
		times stKeys:length() { (Int is ski)
			local String is stName: stKeys:get(index: ski);
			local String is stId: sanitizeIdent(raw: stName);
			local Array is fields: Json:getArray(obj: structs, key: stName);
			times fields:length() { (Int is ffi)
				local String is fName: Json:getStringAt(arr: fields, index: ffi):trim();
				if { fName != '' } then {
					local String is fId: sanitizeIdent(raw: fName);
					lines:add(item: "\tfprintf(out, \"OFF:OFF_{{stId}}_{{fId}}=%zu\\n\", offsetof({{stName}}, {{fName}}));");
				}
			}
		}
		lines:add(item: "\tif (out != stdout) fclose(out);");
		lines:add(item: "\treturn 0;");
		lines:add(item: '}');
		return lines:join(separator: "\n") . "\n";
	}

	local Function of String is buildFunctionDecls(Map of Any is cfg){
		local Array is fns: Json:getArray(obj: cfg, key: 'functions');
		local Array of String is lines: Array();
		times fns:length() { (Int is fi)
			local String is fn: Json:getStringAt(arr: fns, index: fi):trim();
			if { fn != '' } then {
				local String is id: sanitizeIdent(raw: fn);
				lines:add(item: "\theld String is SYM_{{id}}: '{{fn}}';");
			}
		}
		return lines:join(separator: "\n");
	}

	local Function of String is buildStubProbeOutput(Map of Any is cfg){
		local Array of String is lines: Array();
		local Array is enums: Json:getArray(obj: cfg, key: 'enums');
		times enums:length() { (Int is ei)
			local String is en: Json:getStringAt(arr: enums, index: ei):trim();
			if { en != '' } then { lines:add(item: "ENUM:{{en}}=0"); }
		}
		local Array is sizes: Json:getArray(obj: cfg, key: 'sizes');
		times sizes:length() { (Int is si)
			local String is st: Json:getStringAt(arr: sizes, index: si):trim();
			if { st != '' } then {
				local String is id: sanitizeIdent(raw: st);
				lines:add(item: "SIZE:SIZE_{{id}}=0");
			}
		}
		local Map of Any is structs: Json:getObject(obj: cfg, key: 'structs');
		local Array of String is stKeys: structs:keys();
		Sort:sortStrings(values: stKeys);
		times stKeys:length() { (Int is ski)
			local String is stName: stKeys:get(index: ski);
			local String is stId: sanitizeIdent(raw: stName);
			local Array is fields: Json:getArray(obj: structs, key: stName);
			times fields:length() { (Int is ffi)
				local String is fName: Json:getStringAt(arr: fields, index: ffi):trim();
				if { fName != '' } then {
					local String is fId: sanitizeIdent(raw: fName);
					lines:add(item: "OFF:OFF_{{stId}}_{{fId}}=0");
				}
			}
		}
		local String is joined: lines:join(separator: "\n");
		return "{{joined}}\n";
	}

	local Function of String is runHeaderProbe(Map of Any is cfg, [String] is includeDirs, [String] is extraDefines){
		local String is probeSrc: buildProbeSource(cfg: cfg, extraDefines: extraDefines);
		local String is tok: "{{Process:getPid()}}_{{Process:clockMs()}}";
		local String is tmpC: "{{Uri:systemTempDir()}}/_specbind_probe_{{tok}}.c";
		local String is tmpBin: "{{Uri:systemTempDir()}}/_specbind_probe_{{tok}}{{Uri:exeSuffix()}}";
		if { !File:fileWrite(path: tmpC, content: probeSrc) } then {
			errorMessage: "Failed to write temporary probe file: {{tmpC}}";
			return '';
		}

		local Array of String is ccArgs: Array(['-O0', '-w']);
		each includeDirs { (String is inc)
			if { inc != '' } then {
				ccArgs:add(item: "-I{{inc}}");
			}
		}
		ccArgs:add(item: tmpC);
		ccArgs:add(item: '-o');
		ccArgs:add(item: tmpBin);

		local Int is ccCode: Process:execute(command: 'clang', args: ccArgs);
		File:fileRemove(path: tmpC);
		if { ccCode != 0 } then {
			File:fileRemove(path: tmpBin);
			errorMessage: "clang failed compiling header probe (exit {{ccCode}}).";
			return '';
		}

		local String is tmpOut: "{{Uri:systemTempDir()}}/_specbind_out_{{tok}}.txt";
		local Int is runCode: Process:execute(command: tmpBin, args: Array([tmpOut]));
		File:fileRemove(path: tmpBin);
		if { runCode != 0 } then {
			File:fileRemove(path: tmpOut);
			errorMessage: "Header probe exited with status {{runCode}}.";
			return '';
		}
		local String is probeOut: File:fileRead(path: tmpOut, default: '');
		File:fileRemove(path: tmpOut);
		if { probeOut == '' } then {
			local Array is enums0: Json:getArray(obj: cfg, key: 'enums');
			local Array is sizes0: Json:getArray(obj: cfg, key: 'sizes');
			local Map of Any is structs0: Json:getObject(obj: cfg, key: 'structs');
			if { enums0:length() > 0 || sizes0:length() > 0 || structs0:keys():length() > 0 } then {
				errorMessage: 'Header probe produced no output.';
			}
		}
		return probeOut;
	}

	## Runs the C header probe for [bindingsPath] with [includeDirs] and [extraDefines]
	## (or emits zeroed stub constants when [stub] is `true`), fills [templatePath],
	## and writes the result to [outputPath].
	Function of Boolean is generate(
		String is bindingsPath,
		String is templatePath,
		String is outputPath,
		[String] is includeDirs,
		[String] is extraDefines: [],
		Boolean is stub: false
	){
		errorMessage: '';
		if { !File:fileExists(path: bindingsPath) } then {
			errorMessage: "Bindings file not found: {{bindingsPath}}";
			return false;
		}
		if { !File:fileExists(path: templatePath) } then {
			errorMessage: "Template file not found: {{templatePath}}";
			return false;
		}
		local String is rawJson: File:fileRead(path: bindingsPath, default: '');
		local Result[Map of Any, JsonError] is parsed: Json:parseMapResult(text: rawJson);
		local Map of Any is cfg: Map();
		local Boolean is okJson: false;
		match parsed when [
			Result:Ok: local Function(Map of Any is m){ cfg: m; okJson: true; },
			Result:Err: local Function(Any is _e){ okJson: false; }
		]
		if { !okJson } then {
			errorMessage: "Failed to parse JSON bindings file: {{bindingsPath}}";
			return false;
		}

		local String is probeOut: if({ stub }, {
			buildStubProbeOutput(cfg: cfg)
		}, {
			runHeaderProbe(cfg: cfg, includeDirs: includeDirs, extraDefines: extraDefines)
		});
		if { errorMessage != '' } then { return false; }

		local Array of String is enumLines: Array();
		local Array of String is layoutLines: Array();
		local Array of String is outLines: probeOut:lines();
		times outLines:length() { (Int is li)
			local String is ln: outLines:get(index: li):trim();
			local Int is eqIdx: ln:indexOf(search: '=');
			if { eqIdx > 0 } then {
				local String is val: ln:substring(start: eqIdx + 1, end: ln:length()):trim();
				if { ln:startsWith(prefix: 'ENUM:') } then {
					local String is nm: ln:substring(start: 5, end: eqIdx):trim();
					enumLines:add(item: "\theld Int is {{nm}}: {{val}};");
				} else {
					if { ln:startsWith(prefix: 'SIZE:') } then {
						local String is nm: ln:substring(start: 5, end: eqIdx):trim();
						layoutLines:add(item: "\theld Int is {{nm}}: {{val}};");
					} else {
						if { ln:startsWith(prefix: 'OFF:') } then {
							local String is nm: ln:substring(start: 4, end: eqIdx):trim();
							layoutLines:add(item: "\theld Int is {{nm}}: {{val}};");
						}
					}
				}
			}
		}

		local String is tpl: File:fileRead(path: templatePath, default: '');
		local String is tabStr: "\t";
		local String is rendered: tpl:sReplaceAll(search: tabStr . '{{ENUM_CONSTANTS}}', replacement: enumLines:join(separator: "\n"));
		rendered: rendered:sReplaceAll(search: '{{ENUM_CONSTANTS}}', replacement: enumLines:join(separator: "\n"));
		rendered: rendered:sReplaceAll(search: tabStr . '{{STRUCT_LAYOUTS}}', replacement: layoutLines:join(separator: "\n"));
		rendered: rendered:sReplaceAll(search: '{{STRUCT_LAYOUTS}}', replacement: layoutLines:join(separator: "\n"));
		local String is fnBlock: buildFunctionDecls(cfg: cfg);
		rendered: rendered:sReplaceAll(search: tabStr . '{{FUNCTION_SYMBOLS}}', replacement: fnBlock);
		rendered: rendered:sReplaceAll(search: '{{FUNCTION_SYMBOLS}}', replacement: fnBlock);

		if { !File:fileWrite(path: outputPath, content: rendered) } then {
			errorMessage: "Failed to write generated Spec file: {{outputPath}}";
			return false;
		}
		return true;
	}
}
