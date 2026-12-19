#! Package specifide:model
#! Supported `specbuild` command kinds for a Run configuration.

## Maps to the subcommand invoked by [RunCommandBuilder].
Enum is RunCommandKind{
	replace [String] is namespace: ['specifide', 'model'];

	RUN,
	BUILD,
	TEST,
	LINT,
	CLEAN
}
