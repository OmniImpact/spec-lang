# `cleodbg:coordinator` Symbol Guides

Coordinator layer owning the `base:tooling:debug:DapClient` lifecycle, stack/local formatting, and interactive command dispatch.

<!-- @before cleodbg:coordinator:CleoDbgCoordinator:startSession -->
Launches a DAP adapter session for a `--debug` binary, installs `file:line` and symbol breakpoints, and waits for the initial stop or exit event.
<!-- @after cleodbg:coordinator:CleoDbgCoordinator:startSession -->
```spec
local CleoDbgCoordinator is coord: ();
local Boolean is ok: coord:startSession(
	program: '/tmp/app_dbg',
	targetArgs: Array(['--flag']),
	lineBreaks: Array(['src/App.spec:42']),
	fnBreaks: Array(),
	stopAtEntry: false,
	timeoutMs: 8000,
	gdbPath: ''
);
```
<!-- @end -->

<!-- @before cleodbg:coordinator:CleoDbgCoordinator:runCommand -->
Dispatches one interactive debugger command (`c`, `n`, `s`, `o`, `frame <n>` / `f <n>`, `p <expr>`, `q` / `quit`) and refreshes formatted snapshot lines when execution stops.
<!-- @after cleodbg:coordinator:CleoDbgCoordinator:runCommand -->
```spec
coord:runCommand(rawCmd: 'frame 0');
coord:runCommand(rawCmd: 'p total');
coord:runCommand(rawCmd: 'c');
```
<!-- @end -->

<!-- @before cleodbg:coordinator:CleoDbgCoordinator:runInteractive -->
Runs the interactive command loop against boundary callbacks (`onRender`, `onReadLine`, `onOutput`) until the target exits or the user quits.
<!-- @after cleodbg:coordinator:CleoDbgCoordinator:runInteractive -->
```spec
coord:runInteractive(
	onRender: view:renderSnapshot,
	onReadLine: view:promptCommand,
	onOutput: view:renderMessage
);
```
<!-- @end -->
