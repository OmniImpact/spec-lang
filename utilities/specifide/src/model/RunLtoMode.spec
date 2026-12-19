#! Package specifide:model
#! Link-time optimization setting for a Run configuration.

## Maps to default (`AUTO`), `--lto` (`ON`), or `--no-lto` (`OFF`).
Enum is RunLtoMode{
	replace [String] is namespace: ['specifide', 'model'];

	AUTO,
	ON,
	OFF
}
