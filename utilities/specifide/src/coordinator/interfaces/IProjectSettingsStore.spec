#! Package specifide:coordinator:interfaces
#! Outbound port for loading and saving per-project `<projectDir>/.specifide/specifide.json`.

## Storage port for per-project Specifide settings and custom run configurations.
Interface is IProjectSettingsStore{
	replace [String] is namespace: ['specifide', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['specifide', 'model', ProjectSettings]
	];

	## Loads [ProjectSettings] for [projectDir], returning defaults if absent or invalid.
	Function of ProjectSettings is load(String is projectDir);

	## Persists [settings] for [projectDir] atomically, returning `true` on success.
	Function of Boolean is save(String is projectDir, ProjectSettings is settings);
}

## In-memory [IProjectSettingsStore] for headless unit tests.
Class of IProjectSettingsStore is InMemoryProjectSettingsStore{
	replace [String] is namespace: ['specifide', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'struct', Map],
		['specifide', 'coordinator', 'interfaces', IProjectSettingsStore]
	];

	Map of ProjectSettings is savedByDir: Map();
	Int is saveCount: 0;

	replace Function of ProjectSettings is load(String is projectDir){
		if { savedByDir:has(key: projectDir) } then {
			return savedByDir:get(key: projectDir, default: ProjectSettings()):clone();
		}
		return ProjectSettings();
	}

	replace Function of Boolean is save(String is projectDir, ProjectSettings is settings){
		savedByDir:set(key: projectDir, value: settings:clone());
		saveCount: saveCount + 1;
		return true;
	}
}
