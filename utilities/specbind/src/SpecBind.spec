#! Package specbind
#! CLI entry point for `specbind` — fills `.spec.tpl` layout templates from C headers.

Class is SpecBind{
	replace [String] is namespace: ['specbind'];

	merge [[String]] is using: [
		['base', 'cli', Cli],
		['base', 'struct', [Array, Map]],
		['base', 'sys', [as Output(), as Process(), as Stderr()]],
		['specbind', SpecBindEngine]
	];

	local Function is appendSplitValues(String is raw, [String] is out){
		if { raw == '' } then { return; }
		local Array of String is lines: raw:split(delimiter: "\n");
		times lines:length() { (Int is i)
			local String is item: lines:get(index: i):trim();
			if { item != '' } then {
				out:push(item: item);
			}
		}
	}

	replace Function is init(Map of String is args){
		local Cli is cli: ();
		local String is schema: '''
{
	"name": "specbind",
	"version": "0.1.0",
	"description": "Template-filling C header layout and symbol extractor for Spec",
	"usage": "specbind -b <bindings.json> -t <Template.spec.tpl> -o <Output.spec> [-I <include_dir>]",
	"options": [
		{ "short": "b", "long": "bindings", "valueName": "<file>", "description": "Path to bindings.json manifest", "required": true },
		{ "short": "t", "long": "template", "valueName": "<file>", "description": "Path to .spec.tpl template file", "required": true },
		{ "short": "o", "long": "output", "valueName": "<file>", "description": "Path to output .spec file", "required": true },
		{ "short": "I", "long": "include", "valueName": "<dir>", "description": "C header include directory (repeatable)", "repeatable": true },
		{ "short": "D", "long": "define", "valueName": "<macro>", "description": "Extra C preprocessor define (repeatable)", "repeatable": true },
		{ "long": "stub", "type": "flag", "description": "Emit zeroed stub constants without probing C headers (for skipped optional libs)" }
	]
}
''';
		cli:loadSchema(jsonText: schema);
		cli:parseOrExitMap(args: args, failStatus: 2);

		local String is bPath: cli:getString(name: 'bindings');
		local String is tPath: cli:getString(name: 'template');
		local String is oPath: cli:getString(name: 'output');
		local Boolean is stubMode: cli:getBool(name: 'stub');
		local [String] is incs: [];
		appendSplitValues(raw: cli:getString(name: 'include'), out: incs);
		local [String] is defs: [];
		appendSplitValues(raw: cli:getString(name: 'define'), out: defs);

		local SpecBindEngine is eng: ();
		if { !eng:generate(bindingsPath: bPath, templatePath: tPath, outputPath: oPath, includeDirs: incs, extraDefines: defs, stub: stubMode) } then {
			Stderr:line("specbind: {{eng:errorMessage}}");
			Process:exit(status: 1);
		}
		Output:line("specbind: generated {{oPath}}");
	}
}
