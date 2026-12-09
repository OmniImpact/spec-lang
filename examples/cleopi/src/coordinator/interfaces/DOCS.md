# `cleopi:coordinator:interfaces` Symbol Guides

CIMV interface contract hoisted into [CleoDashboard].

<!-- @before cleopi:coordinator:interfaces:ICleoPiCoordinator -->
`ICleoPiCoordinator` decouples [CleoDashboard] from `Parallel`, `ThreadScope`, `PiTelemetry`, and `DomainGrid`, exposing only formatted display strings, `domainRows()`, `progressFraction()`, and `bindOnStateChanged(handler:)`.
<!-- @after cleopi:coordinator:interfaces:ICleoPiCoordinator -->
```spec
Class is CustomView{
	ICleoPiCoordinator is coord;

	Function is printSummary(){
		# Read coord:piEstimateText(), coord:piErrorText(), coord:throughputText()
		# Subscribe via coord:bindOnStateChanged(handler: refresh)
	}
}
```
<!-- @end -->
