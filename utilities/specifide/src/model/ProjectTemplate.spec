#! Package specifide:model
#! Starter project templates offered by the `specifide` project setup wizard.

## Starter project template variants for new Spec projects.
Enum is ProjectTemplate{
	replace [String] is namespace: ['specifide', 'model'];

	EMPTY,
	CIMV_BASE,
	CLEO_TUI,
	THEO_TUI,
	SUIT_GUI,
	SPEC_LIBRARY,
	SYSTEM_SERVICE,
	HEADLESS_UTILITY,
	SERVICE_WITH_TUI,
	SERVICE_WITH_GUI,
	UTILITY_WITH_TUI,
	UTILITY_WITH_GUI
}
