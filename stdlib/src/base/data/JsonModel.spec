#! Package base:data
#! Optional base [Partial] for model classes that declare deterministic JSON
#! deserialization overrides (`jsonFieldNames`, `jsonRequired`, `jsonIgnored`, `jsonStrict`).
#! Plain Spec classes also work with [JsonMapper] without extending [JsonModel].

Partial is JsonModel{
	replace [String] is namespace: ['base', 'data'];

	merge [[String]] is using: [
		['base', 'struct', Map]
	];

	## Maps Spec field names to their single authoritative JSON key name.
	## When a field appears here, ONLY the overridden JSON key is accepted for that field.
	Function of Map of String is jsonFieldNames(){
		return Map();
	}

	## Additional Spec field names that MUST be present in JSON even when they declare a Spec default.
	Function of [String] is jsonRequired(){
		return [];
	}

	## Public Spec field names to skip during JSON mapping (`local` and `held` fields are always skipped).
	Function of [String] is jsonIgnored(){
		return [];
	}

	## Whether unknown JSON keys trigger strict violation notifications (defaults to `true`).
	Function of Boolean is jsonStrict(){
		return true;
	}
}
