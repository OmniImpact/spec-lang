#! Package base:tooling:debug
#! Filtered and Spec-formatted variable entry returned from a DAP scope.
##
## Example:
## ```spec
## local DapVariable is v: DapVariable(name: 'answer', typeName: 'Int', value: '42');
## ```

Class is DapVariable{
	replace [String] is namespace: ['base', 'tooling', 'debug'];

	String is name: '';
	String is typeName: '';
	String is value: '';
	Int is variablesReference: 0;
}
