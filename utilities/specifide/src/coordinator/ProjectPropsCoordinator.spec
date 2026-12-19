#! Package specifide:coordinator
#! Feature coordinator managing active vs saved `specbuild` manifest properties and dirty tracking.

## Implements [IProjectPropsCoordinator] over [IProjectManifestStore].
Class of IProjectPropsCoordinator is ProjectPropsCoordinator{
	replace [String] is namespace: ['specifide', 'coordinator'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, IntEmitter, TextEmitter]],
		['specifide', 'model', ProjectProps],
		['specifide', 'coordinator', 'interfaces', [IIdeHost, IProjectManifestStore, IProjectPropsCoordinator, InMemoryProjectManifestStore, NoOpIdeHost]]
	];

	local ProjectProps is activeProps: ();
	local ProjectProps is savedProps: ();
	local IProjectManifestStore is manifestStore: InMemoryProjectManifestStore();
	local IIdeHost is host: NoOpIdeHost();
	local Function(String) is onNameSaved: local Function(String is _name){};

	local TextEmitter is manifestFileEm: (initial: '');
	local TextEmitter is nameEm: (initial: '');
	local TextEmitter is versionEm: (initial: '0.1.0');
	local TextEmitter is descEm: (initial: '');
	local TextEmitter is categoryEm: (initial: '');
	local IntEmitter is scalingEm: (initial: 0);
	local TextEmitter is statusEm: (initial: '');
	local BoolEmitter is dirtyEm: (initial: false);
	local BoolEmitter is nameDirtyEm: (initial: false);
	local BoolEmitter is versionDirtyEm: (initial: false);
	local BoolEmitter is descDirtyEm: (initial: false);
	local BoolEmitter is categoryDirtyEm: (initial: false);
	local BoolEmitter is scalingDirtyEm: (initial: false);

	## Initializes [ProjectPropsCoordinator] with [manifestStore], [host], and optional [onNameSaved].
	replace Function is init(
		IProjectManifestStore is manifestStore: InMemoryProjectManifestStore(),
		IIdeHost is host: NoOpIdeHost(),
		Function(String) is onNameSaved: local Function(String is _name){}
	){
		:manifestStore: manifestStore;
		:host: host;
		:onNameSaved: onNameSaved;
	}

	## Replaces outbound host and parent-shell callback references during teardown.
	Function is destroy(){
		host: NoOpIdeHost();
		onNameSaved: local Function(String is _name){};
	}

	## Loads editable manifest properties for [dirPath].
	Function is loadForProject(String is dirPath){
		activeProps: manifestStore:loadProjectProps(dirPath: dirPath);
		savedProps:copyFrom(other: activeProps);
		syncEmitters();
	}

	## Reloads manifest properties from disk when there are no unsaved local edits.
	Function is reloadIfClean(String is dirPath){
		if { dirPath == '' || dirtyEm:current() } then { return; }
		loadForProject(dirPath: dirPath);
	}

	## Clears loaded manifest properties when no project is open.
	Function is clear(){
		activeProps:reset();
		savedProps:reset();
		syncEmitters();
	}

	replace Function of TextEmitter is manifestFile(){ return manifestFileEm; }
	replace Function of TextEmitter is name(){ return nameEm; }
	replace Function of TextEmitter is version(){ return versionEm; }
	replace Function of TextEmitter is description(){ return descEm; }
	replace Function of TextEmitter is category(){ return categoryEm; }
	replace Function of IntEmitter is scalingIndex(){ return scalingEm; }
	replace Function of TextEmitter is status(){ return statusEm; }
	replace Function of BoolEmitter is dirty(){ return dirtyEm; }
	replace Function of BoolEmitter is nameDirty(){ return nameDirtyEm; }
	replace Function of BoolEmitter is versionDirty(){ return versionDirtyEm; }
	replace Function of BoolEmitter is descriptionDirty(){ return descDirtyEm; }
	replace Function of BoolEmitter is categoryDirty(){ return categoryDirtyEm; }
	replace Function of BoolEmitter is scalingDirty(){ return scalingDirtyEm; }

	replace Function is setName(String is value){ activeProps:projectName: value; syncDirty(); }
	replace Function is setVersion(String is value){ activeProps:version: value; syncDirty(); }
	replace Function is setDescription(String is value){ activeProps:description: value; syncDirty(); }
	replace Function is setCategory(String is value){ activeProps:category: value; syncDirty(); }

	replace Function is setScalingIndex(Int is idx){
		local Boolean is phys: idx == 1;
		if { phys == activeProps:physicalPixelDimensions && idx == scalingEm:current() } then { return; }
		activeProps:physicalPixelDimensions: phys;
		scalingEm:emit(value: idx);
		syncDirty();
	}

	replace Function is save(){
		local String is err: manifestStore:saveProjectProps(props: activeProps);
		if { err != '' } then {
			statusEm:emit(value: err);
			host:requestUiRedraw();
			return;
		}
		activeProps:projectName: activeProps:projectName:trim();
		activeProps:version: activeProps:version:trim();
		activeProps:description: activeProps:description:trim();
		activeProps:category: activeProps:category:trim();
		savedProps:copyFrom(other: activeProps);
		if { activeProps:projectName != '' } then {
			onNameSaved(activeProps:projectName);
		}
		statusEm:emit(value: '');
		syncEmitters();
		host:requestUiRedraw();
	}

	local Function is syncDirty(){
		local Boolean is dName: activeProps:projectName != savedProps:projectName;
		local Boolean is dVer: activeProps:version != savedProps:version;
		local Boolean is dDesc: activeProps:description != savedProps:description;
		local Boolean is dCat: activeProps:category != savedProps:category;
		local Boolean is dScale: activeProps:physicalPixelDimensions != savedProps:physicalPixelDimensions;
		nameDirtyEm:emit(value: dName);
		versionDirtyEm:emit(value: dVer);
		descDirtyEm:emit(value: dDesc);
		categoryDirtyEm:emit(value: dCat);
		scalingDirtyEm:emit(value: dScale);
		dirtyEm:emit(value: dName || dVer || dDesc || dCat || dScale);
	}

	local Function is syncEmitters(){
		manifestFileEm:emit(value: activeProps:manifestFileName());
		nameEm:emit(value: activeProps:projectName);
		versionEm:emit(value: activeProps:version);
		descEm:emit(value: activeProps:description);
		categoryEm:emit(value: activeProps:category);
		scalingEm:emit(value: if({ activeProps:physicalPixelDimensions }, { 1 }, { 0 }));
		statusEm:emit(value: activeProps:errorMessage);
		syncDirty();
	}
}
