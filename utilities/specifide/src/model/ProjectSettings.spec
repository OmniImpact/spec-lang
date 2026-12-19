#! Package specifide:model
#! Per-project IDE save state persisted in `<projectDir>/.specifide/specifide.json`.

## Extensible per-project Specifide configuration (run configs, breakpoints, watches, and active selections).
Class is ProjectSettings{
	replace [String] is namespace: ['specifide', 'model'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['specifide', 'model', RunConfig]
	];

	Int is schemaVersion: 1;
	String is activeRunConfigId: 'debug';
	String is activeEntryPath: '';
	Array of RunConfig is customRunConfigs: Array();
	Array of String is breakpoints: Array();
	Array of String is watches: Array();

	## Resets all fields to defaults for a newly opened project.
	Function is reset(){
		schemaVersion: 1;
		activeRunConfigId: 'debug';
		activeEntryPath: '';
		customRunConfigs: Array();
		breakpoints: Array();
		watches: Array();
	}

	## Returns a deep copy of this settings object.
	Function of ProjectSettings is clone(){
		local Array of RunConfig is copyCfgs: Array();
		times customRunConfigs:length() { (Int is i)
			copyCfgs:add(item: customRunConfigs:get(index: i):clone());
		}
		local Array of String is copyBps: Array();
		times breakpoints:length() { (Int is i)
			copyBps:add(item: breakpoints:get(index: i));
		}
		local Array of String is copyWatches: Array();
		times watches:length() { (Int is i)
			copyWatches:add(item: watches:get(index: i));
		}
		return ProjectSettings(
			schemaVersion: schemaVersion,
			activeRunConfigId: activeRunConfigId,
			activeEntryPath: activeEntryPath,
			customRunConfigs: copyCfgs,
			breakpoints: copyBps,
			watches: copyWatches
		);
	}
}
