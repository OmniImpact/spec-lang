#! Package base:tooling:install
#! Execution status of a single installation step.

## Execution status of a single installation step.
Enum of String is StepStatus{
	replace [String] is namespace: ['base', 'tooling', 'install'];

	PENDING: 'pending',
	RUNNING: 'running',
	DONE: 'done',
	FAILED: 'failed',
	SKIPPED: 'skipped'
}
