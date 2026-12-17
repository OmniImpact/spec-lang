#! Package specifide:model
#! Steps of the new-project setup wizard.

## Wizard step enum for initializing a non-project directory.
Enum is WizardStep{
	replace [String] is namespace: ['specifide', 'model'];

	DIRECTORY,
	PROPERTIES,
	CONFIGURATION,
	TEMPLATE,
	CONFIRMATION
}
