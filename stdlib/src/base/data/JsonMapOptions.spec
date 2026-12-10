#! Package base:data
#! Call-site configuration for reflection-driven [JsonMapper] deserialization,
#! including field-name overrides, required/ignored lists, and non-blocking strict-violation callbacks.

Class is JsonMapOptions{
	replace [String] is namespace: ['base', 'data'];

	merge [[String]] is using: [
		['base', 'struct', Map]
	];

	## Maps Spec field names to their single authoritative JSON key name.
	Map of String is fieldNames: Map();

	## Additional Spec field names required to be present in JSON even if they have a Spec default.
	[String] is required: [];

	## Public Spec field names to exclude from JSON mapping.
	[String] is ignored: [];

	## Enables strict-mode checks (such as unknown JSON keys).
	Boolean is strict: true;

	## When `true`, strict violations (such as unknown keys) fail immediately with [JsonError:UNKNOWN_KEY]
	## instead of only invoking [onStrictViolation].
	Boolean is failOnStrictViolation: false;

	## Callback invoked on non-blocking strict violations: `(String is path, String is key, String is message)`.
	Function is onStrictViolation: local Function(String is _path, String is _key, String is _message){};
}
