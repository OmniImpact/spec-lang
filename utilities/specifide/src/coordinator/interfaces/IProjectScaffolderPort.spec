#! Package specifide:coordinator:interfaces
#! Outbound port for toolchain detection, directory listing, file planning, and project creation.

## Outbound port abstracting filesystem & `specinit` operations for the project setup wizard.
Interface is IProjectScaffolderPort{
	replace [String] is namespace: ['specifide', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['specifide', 'model', WizardConfig]
	];

	## Populates [cfg] with detected toolchain paths and existing directory entries for [dirPath].
	Function is prepareWizardConfig(WizardConfig is cfg, String is dirPath);

	## Returns relative file paths that will be created or added for [cfg].
	Function of Array of String is plannedRelativePaths(WizardConfig is cfg);

	## Initializes and writes the project configured by [cfg]; returns `''` on success or an error message.
	Function of String is createProject(WizardConfig is cfg);
}

## In-memory [IProjectScaffolderPort] implementation for headless tests.
Class of IProjectScaffolderPort is InMemoryProjectScaffolderPort{
	replace [String] is namespace: ['specifide', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['specifide', 'model', [IdeState, PlannedFile]],
		['specifide', 'coordinator', 'interfaces', IProjectScaffolderPort],
		['specifide', 'util', ProjectTemplateGenerator]
	];

	String is detectedStdlib: '/usr/local/share/spec/stdlib/src';
	Array of String is mockEntries: Array(['README.md']);
	Boolean is createdOk: false;
	String is lastCreatedDir: '';
	String is failMessage: '';

	replace Function is prepareWizardConfig(WizardConfig is cfg, String is dirPath){
		cfg:resetForDirectory(
			dirPath: dirPath,
			defaultName: IdeState:dirDisplayName(dirPath: dirPath),
			entries: mockEntries,
			detectedStdlib: detectedStdlib,
			detectedLint: 'speclint',
			detectedUnit: 'specunit',
			detectedBuild: 'specbuild'
		);
	}

	replace Function of Array of String is plannedRelativePaths(WizardConfig is cfg){
		local Array of String is out: Array(['.gitignore', 'AGENTS.md', 'KNOWLEDGE-SPEC.md']);
		local Array of PlannedFile is gen: ProjectTemplateGenerator:generateFiles(cfg: cfg);
		times gen:length() { (Int is i)
			out:add(item: gen:get(index: i):relPath);
		}
		return out;
	}

	replace Function of String is createProject(WizardConfig is cfg){
		if { failMessage != '' } then { return failMessage; }
		createdOk: true;
		lastCreatedDir: cfg:targetDir;
		return '';
	}
}
