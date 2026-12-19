#! Package specinit
#! Thin CLI frontend over [base:tooling:init:ProjectScaffolder].

Class is SpecInit{
	replace [String] is namespace: ['specinit'];

	replace [[String]] is using: [
		['base', 'cli', Cli],
		['base', 'cli', 'cleo', [Cleo, CleoColor, CleoSection]],
		['base', 'cli', 'cleo', as CleoColor()],
		['base', 'struct', [Array, Map]],
		['base', 'sys', as Input()],
		['base', 'sys', as Output()],
		['base', 'sys', as Process()],
		['base', 'sys', as Stderr()],
		['base', 'tooling', 'init', [InstallResult, ProjectScaffolder, ScaffoldCheck, ScaffoldResult, ToolchainInstaller]]
	];

	local Function of Boolean is confirmPrompt(String is prompt){
		Output:consOut(text: prompt);
		local Boolean is confirmed: false;
		Input:readLine(onLine: local Function(String is line){
			local String is ans: line:trim():toLower();
			if { ans == 'y' || ans == 'yes' } then { confirmed: true; }
		});
		return confirmed;
	}

	replace Function is init(Map of String is args){
		local Cli is cli: Cli():parseOrExit();
		local Array of String is pos: cli:positionals();
		local String is targetPath: pos:get(index: 0, default: '');
		local Boolean is isLib: cli:getBool(name: 'lib');
		local Boolean is isGui: cli:getBool(name: 'gui');
		local Boolean is isAgentic: cli:getBool(name: 'agentic');
		local Boolean is force: cli:getBool(name: 'force');
		local Boolean is yes: cli:getBool(name: 'yes');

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

		if { targetPath == 'install' } then {
			local String is prefix: cli:getString(name: 'prefix');
			local InstallResult is ires: ToolchainInstaller():install(repoRoot: '.', prefix: prefix, writeConfig: prefix == '');
			if { !ires:ok } then {
				Stderr:line(text: "Error: {{ires:errorMessage}}");
				Process:exit(status: 1);
			}
			local Cleo is ui: Cleo:toolUi(title: ' specinit ');
			local CleoSection is iSec: ui:addToolSection(title: ' Toolchain Install ');
			iSec:addLine(
				text: "Installed {{ires:installedBins}} binary(ies) -> {{ires:binDir}}",
				color: CleoColor:ansi(code: 252),
				rightText: '✔ BIN'
			);
			iSec:addLine(
				text: "Installed stdlib, specunit, compiler -> {{ires:shareDir}}",
				color: CleoColor:ansi(code: 252),
				rightText: '✔ SHARE'
			);
			iSec:addLine(
				text: "Config -> {{ires:configPath}}",
				color: CleoColor:ansi(code: 245),
				rightText: '✔ CONFIG'
			);
			if { !ires:binInPath } then {
				iSec:addLine(
					text: "Add to PATH: export PATH=\"{{ires:binDir}}:\$PATH\"",
					color: CleoColor:ansi(code: 221)
				);
			}
			ui:render();
			return;
		}

		local ProjectScaffolder is scaffolder: ();
		local ScaffoldCheck is chk: scaffolder:checkTarget(targetPath: targetPath, isLib: isLib, isGui: isGui, force: force);
		if { !chk:ok } then {
			Stderr:line(text: "Error: {{chk:errorMessage}}");
			Process:exit(status: 1);
		}
		if { !yes && !force } then {
			if { !chk:dirExists } then {
				if { !confirmPrompt(prompt: "Directory '{{targetPath}}' does not exist. Create it? [y/N]: ") } then {
					Output:line(text: 'Aborted.');
					Process:exit(status: 1);
				}
			} else if { chk:dirNotEmpty } then {
				if { !confirmPrompt(prompt: "Directory '{{targetPath}}' is not empty (non-conflicting files found). Initialize Spec project here? [y/N]: ") } then {
					Output:line(text: 'Aborted.');
					Process:exit(status: 1);
				}
			}
		}

		local ScaffoldResult is res: scaffolder:scaffold(
			targetPath: targetPath, isLib: isLib, isGui: isGui, isAgentic: isAgentic, force: force
		);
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
			text: "Next: cd {{res:targetPath}} && specbuild run && specunit -t tests",
			color: CleoColor:ansi(code: 245)
		);
		ui:render();
	}
}
