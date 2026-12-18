#! Package specifide:coordinator:interfaces
#! Outbound port for loading and saving editable `specbuild` manifest properties.

## Outbound port reading and updating the editable subset of a project's `specbuild` manifest.
Interface is IProjectManifestStore{
	replace [String] is namespace: ['specifide', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['specifide', 'model', ProjectProps]
	];

	## Loads editable `specbuild` manifest properties from [dirPath].
	Function of ProjectProps is loadProjectProps(String is dirPath);

	## Writes editable [props] fields back to the project's `specbuild` manifest; returns `''` on success or an error message.
	Function of String is saveProjectProps(ProjectProps is props);
}

## In-memory [IProjectManifestStore] implementation for headless tests.
Class of IProjectManifestStore is InMemoryProjectManifestStore{
	replace [String] is namespace: ['specifide', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'struct', Map],
		['specifide', 'coordinator', 'interfaces', IProjectManifestStore]
	];

	Map of ProjectProps is propsByDir: Map();
	ProjectProps is lastSavedProps: ();
	Boolean is didSaveProps: false;

	## Seeds editable [props] for [dirPath] in headless tests.
	Function is setProjectProps(String is dirPath, ProjectProps is props){
		propsByDir:set(key: dirPath, value: props);
	}

	replace Function of ProjectProps is loadProjectProps(String is dirPath){
		return propsByDir:get(key: dirPath, default: ProjectProps());
	}

	replace Function of String is saveProjectProps(ProjectProps is props){
		if { !props:validate() } then { return props:errorMessage; }
		lastSavedProps: props;
		didSaveProps: true;
		return '';
	}
}
