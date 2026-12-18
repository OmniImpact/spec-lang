#! Package specifide:model
#! Pure domain model for editable `specbuild` manifest properties in the IDE.

## Editable subset of a `specbuild` JSON manifest matching the setup wizard's Project Properties screen.
Class is ProjectProps{
	replace [String] is namespace: ['specifide', 'model'];

	merge [[String]] is using: [
		['specifide', 'model', IdeState]
	];

	String is manifestPath: '';
	String is projectName: '';
	String is version: '0.1.0';
	String is description: '';
	String is category: '';
	Boolean is physicalPixelDimensions: false;
	Boolean is ok: false;
	String is errorMessage: '';

	## Clears all fields when no project is open.
	Function is reset(){
		manifestPath: '';
		projectName: '';
		version: '0.1.0';
		description: '';
		category: '';
		physicalPixelDimensions: false;
		ok: false;
		errorMessage: '';
	}

	## Copies all fields from [other] into this instance.
	Function is copyFrom(ProjectProps is other){
		manifestPath: other:manifestPath;
		projectName: other:projectName;
		version: other:version;
		description: other:description;
		category: other:category;
		physicalPixelDimensions: other:physicalPixelDimensions;
		ok: other:ok;
		errorMessage: other:errorMessage;
	}

	## Validates editable fields; sets [errorMessage] and returns `true` if valid.
	Function of Boolean is validate(){
		errorMessage: '';
		local String is pname: projectName:trim();
		if { pname == '' } then {
			errorMessage: 'Project name is required.';
			return false;
		}
		if { pname == '.' || pname:contains(needle: '..') || pname:contains(needle: '/') || pname:contains(needle: '\\') } then {
			errorMessage: 'Project name cannot contain path separators or relative segments.';
			return false;
		}
		if { version:trim() == '' } then {
			errorMessage: 'Project version is required.';
			return false;
		}
		return true;
	}

	## Returns the trailing manifest filename from [manifestPath].
	Function of String is manifestFileName(){
		return IdeState:dirDisplayName(dirPath: manifestPath);
	}
}
