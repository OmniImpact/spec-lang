#! Package specinit
#! Thin CLI frontend over [base:tooling:init:ProjectScaffolder].

Class is SpecInit{
	replace [String] is namespace: ['specinit'];

	replace [[String]] is using: [
		['base', 'cli', Cli],
		['base', 'cli', 'cleo', [Cleo, CleoColor, CleoSection]],
		['base', 'cli', 'cleo', as CleoColor()],
		['base', 'struct', [Array, Map]],
		['base', 'sys', as Process()],
		['base', 'sys', as Stderr()],
		['base', 'tooling', 'init', [ProjectScaffolder, ScaffoldResult]]
	];

	replace Function is init(Map of String is args){
		local Cli is cli: Cli():parseOrExit();
		local Array of String is pos: cli:positionals();
		local String is targetPath: pos:get(index: 0, default: '');
		local Boolean is isLib: cli:getBool(name: 'lib');
		local Boolean is isGui: cli:getBool(name: 'gui');
		local Boolean is force: cli:getBool(name: 'force');

		if { pos:length() > 1 } then {
			Stderr:line(text: "Error: Unexpected argument '{{pos:get(index: 1, default: '')}}'");
			cli:printHelp();
			Process:exit(status: 2);
		}
		if { targetPath == '' } then {
			Stderr:line(text: 'Error: Missing <project_path> argument.');
			cli:printHelp();
			Process:exit(status: 2);
		}

		local ScaffoldResult is res: ProjectScaffolder():scaffold(targetPath: targetPath, isLib: isLib, isGui: isGui, force: force);
		if { !res:ok } then {
			Stderr:line(text: "Error: {{res:errorMessage}}");
			Process:exit(status: 1);
		}

		local Cleo is ui: Cleo:toolUi(title: ' specinit ');
		local CleoSection is pSec: ui:addToolSection(title: " Project · {{res:projectName}} ");
		pSec:addLine(
			text: "Initialized Spec {{res:modeLabel}} project '{{res:projectName}}' at {{res:targetPath}}",
			color: CleoColor:ansi(code: 252),
			rightText: '✔ CREATED'
		);
		pSec:addLine(
			text: "Next: cd {{res:targetPath}} && specbuild run && specbuild test",
			color: CleoColor:ansi(code: 245)
		);
		ui:render();
	}
}
