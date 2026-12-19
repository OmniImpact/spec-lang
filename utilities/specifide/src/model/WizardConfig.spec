#! Package specifide:model
#! Pure configuration and step-navigation state for the new-project wizard.

## Holds all user-selected options for initializing a new Spec project.
Class is WizardConfig{
	replace [String] is namespace: ['specifide', 'model'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['specifide', 'model', [ProjectTemplate, WizardStep]]
	];

	WizardStep is step: WizardStep:DIRECTORY;
	String is targetDir: '';
	Array of String is existingEntries: Array();

	String is projectName: '';
	String is version: '0.1.0';
	String is description: '';
	String is category: 'Utility';
	Boolean is physicalPixelDimensions: false;

	String is defaultStdlibPath: '';
	Boolean is hasDefaultStdlib: false;
	Boolean is useDefaultStdlib: true;
	String is customStdlibPath: '';

	Boolean is enableStbImage: false;
	Boolean is enableMiniaudio: false;
	Boolean is enableFfmpeg: false;

	String is speclintPath: '';
	String is specunitPath: '';
	String is compilerPath: '';
	Boolean is useSpecSourceRepo: false;
	String is specSourcePath: '';

	ProjectTemplate is template: ProjectTemplate:CIMV_BASE;
	String is errorMessage: '';

	## Resets wizard state for [dirPath] and [defaultName].
	Function is resetForDirectory(
		String is dirPath,
		String is defaultName,
		Array of String is entries,
		String is detectedStdlib,
		String is detectedLint,
		String is detectedUnit,
		String is detectedCompiler
	){
		step: WizardStep:DIRECTORY;
		targetDir: dirPath;
		existingEntries: entries;
		projectName: defaultName;
		version: '0.1.0';
		description: "{{defaultName}} - Spec project";
		category: 'Utility';
		physicalPixelDimensions: false;

		defaultStdlibPath: detectedStdlib;
		hasDefaultStdlib: detectedStdlib:trim() != '';
		useDefaultStdlib: hasDefaultStdlib;
		customStdlibPath: '';

		enableStbImage: false;
		enableMiniaudio: false;
		enableFfmpeg: false;

		speclintPath: detectedLint;
		specunitPath: detectedUnit;
		compilerPath: detectedCompiler;
		useSpecSourceRepo: false;
		specSourcePath: '';
		template: ProjectTemplate:CIMV_BASE;
		errorMessage: '';
	}

	## Returns the active standard library path based on [useDefaultStdlib].
	Function of String is effectiveStdlibPath(){
		if { useDefaultStdlib && hasDefaultStdlib } then {
			return defaultStdlibPath;
		}
		return customStdlibPath:trim();
	}

	## Returns the manifest filename (`<projectName>.json`, avoiding `cli.json`).
	Function of String is manifestFileName(){
		local String is clean: projectName:trim();
		if { clean == '' || clean == 'cli' } then { return 'specbuild.json'; }
		return "{{clean}}.json";
	}

	## Returns the 0-based index of [step].
	Function of Int is stepIndex(){
		local Int is idx: 0;
		match step when [
			WizardStep:DIRECTORY: { idx: 0; },
			WizardStep:PROPERTIES: { idx: 1; },
			WizardStep:CONFIGURATION: { idx: 2; },
			WizardStep:TEMPLATE: { idx: 3; },
			WizardStep:CONFIRMATION: { idx: 4; }
		]
		return idx;
	}

	## Returns the route name corresponding to [step].
	Function of String is stepRoute(){
		local String is route: 'directory';
		match step when [
			WizardStep:DIRECTORY: { route: 'directory'; },
			WizardStep:PROPERTIES: { route: 'properties'; },
			WizardStep:CONFIGURATION: { route: 'configuration'; },
			WizardStep:TEMPLATE: { route: 'template'; },
			WizardStep:CONFIRMATION: { route: 'confirmation'; }
		]
		return route;
	}

	## Validates the current step; sets [errorMessage] and returns `true` if valid.
	Function of Boolean is validateCurrentStep(){
		errorMessage: '';
		if { step == WizardStep:PROPERTIES } then {
			local String is pname: projectName:trim();
			if { pname == '' } then {
				errorMessage: 'Project name is required.';
				return false;
			}
			if { pname == '.' || pname:contains(needle: '..') || pname:contains(needle: '/') || pname:contains(needle: '\\') } then {
				errorMessage: 'Project name cannot contain path separators or relative segments.';
				return false;
			}
			if { pname:contains(needle: "\n") || pname:contains(needle: "\r") } then {
				errorMessage: 'Project name cannot contain newline characters.';
				return false;
			}
			if { version:trim() == '' } then {
				errorMessage: 'Project version is required.';
				return false;
			}
		} else if { step == WizardStep:CONFIGURATION } then {
			if { !useDefaultStdlib && customStdlibPath:trim() == '' } then {
				errorMessage: 'Select a standard library path or use the default standard library.';
				return false;
			}
			if { useSpecSourceRepo && specSourcePath:trim() == '' } then {
				errorMessage: 'Enter a Spec source repository path when Use Spec Source Repository is enabled.';
				return false;
			}
		}
		return true;
	}

	## Advances to the next wizard step if valid; returns `true` if advanced.
	Function of Boolean is advance(){
		if { !validateCurrentStep() } then { return false; }
		local Boolean is moved: false;
		match step when [
			WizardStep:DIRECTORY: { step: WizardStep:PROPERTIES; moved: true; },
			WizardStep:PROPERTIES: { step: WizardStep:CONFIGURATION; moved: true; },
			WizardStep:CONFIGURATION: { step: WizardStep:TEMPLATE; moved: true; },
			WizardStep:TEMPLATE: { step: WizardStep:CONFIRMATION; moved: true; },
			WizardStep:CONFIRMATION: { moved: false; }
		]
		return moved;
	}

	## Moves back one wizard step; returns `false` if already on [DIRECTORY].
	Function of Boolean is goBack(){
		errorMessage: '';
		local Boolean is moved: false;
		match step when [
			WizardStep:DIRECTORY: { moved: false; },
			WizardStep:PROPERTIES: { step: WizardStep:DIRECTORY; moved: true; },
			WizardStep:CONFIGURATION: { step: WizardStep:PROPERTIES; moved: true; },
			WizardStep:TEMPLATE: { step: WizardStep:CONFIGURATION; moved: true; },
			WizardStep:CONFIRMATION: { step: WizardStep:TEMPLATE; moved: true; }
		]
		return moved;
	}
}
