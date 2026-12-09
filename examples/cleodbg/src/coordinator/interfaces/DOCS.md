# `cleodbg:coordinator:interfaces` Symbol Guides

CIMV interface contracts hoisted into [CleoDbgView].

<!-- @before cleodbg:coordinator:interfaces:ICleoDbgCoordinator -->
`ICleoDbgCoordinator` decouples [CleoDbgView] from `DapClient` and [CleoDbgCoordinator] internals, exposing only pre-formatted snapshot lines, session status, and `runCommand`.
<!-- @after cleodbg:coordinator:interfaces:ICleoDbgCoordinator -->
```spec
Class of MyCustomView{
	ICleoDbgCoordinator is coord;

	Function is show(){
		# Read coord:statusSummary(), coord:backtraceLines(), coord:localLines(), coord:outputLines()
		# Forward user input via coord:runCommand(rawCmd: 'n')
	}
}
```
<!-- @end -->
