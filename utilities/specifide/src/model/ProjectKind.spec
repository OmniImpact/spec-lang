#! Package specifide:model
#! Classification of a candidate project directory.

## Classification of a directory inspected by `specifide`.
Enum is ProjectKind{
	replace [String] is namespace: ['specifide', 'model'];

	NONE,
	SPEC_PROJECT,
	INITIALIZABLE_DIR,
	CONFLICTING_DIR
}
