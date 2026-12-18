#! Package specifide:coordinator:interfaces
#! Narrow coordinator interface for editing the active project's `specbuild` manifest properties.

## Feature coordinator interface for the `Project Properties` tool window.
Interface is IProjectPropsCoordinator{
	replace [String] is namespace: ['specifide', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, IntEmitter, TextEmitter]]
	];

	## Active project manifest filename emitter.
	Function of TextEmitter is manifestFile();

	## Active project name emitter.
	Function of TextEmitter is name();

	## Active project version emitter.
	Function of TextEmitter is version();

	## Active project description emitter.
	Function of TextEmitter is description();

	## Active project category emitter.
	Function of TextEmitter is category();

	## Active project scaling index emitter (`0` = Logical Points, `1` = Physical Pixels).
	Function of IntEmitter is scalingIndex();

	## Validation/error status emitter.
	Function of TextEmitter is status();

	## `true` when any editable field differs from the last saved manifest.
	Function of BoolEmitter is dirty();

	## `true` when `Project Name` differs from the last saved manifest.
	Function of BoolEmitter is nameDirty();

	## `true` when `Version` differs from the last saved manifest.
	Function of BoolEmitter is versionDirty();

	## `true` when `Description` differs from the last saved manifest.
	Function of BoolEmitter is descriptionDirty();

	## `true` when `Category` differs from the last saved manifest.
	Function of BoolEmitter is categoryDirty();

	## `true` when `Scaling Type` differs from the last saved manifest.
	Function of BoolEmitter is scalingDirty();

	## Sets editable project name.
	Function is setName(String is value);

	## Sets editable project version.
	Function is setVersion(String is value);

	## Sets editable project description.
	Function is setDescription(String is value);

	## Sets editable project category.
	Function is setCategory(String is value);

	## Sets editable scaling mode (`0` = Logical Points, `1` = Physical Pixels).
	Function is setScalingIndex(Int is idx);

	## Validates and writes edited properties back to the project's manifest.
	Function is save();
}
