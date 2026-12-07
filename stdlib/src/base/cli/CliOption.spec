#! Package base:cli
#! Metadata for a single CLI option parsed from a bundled JSON schema.

Class is CliOption{
	replace [String] is namespace: ['base', 'cli'];

	String is shortName: '';
	String is longName: '';
	String is optType: 'string';
	String is defaultVal: '';
	String is argLabel: '';
	String is description: '';
	Boolean is required: false;

	## Computes/returns canonical key (`String`).
	Function of String is canonicalKey(){
		if { longName != '' } then { return longName; }
		return shortName;
	}
}
