#! Package specwidgets:coordinator:interfaces
#! Outbound port for reading and writing widget `.json` files.

## Port interface for persisting [WidgetDoc] JSON files.
Interface is IWidgetFileStore{
	replace [String] is namespace: ['specwidgets', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['specwidgets', 'model', WidgetDoc]
	];

	## Reads and decodes a [WidgetDoc] from [path].
	Function of WidgetDoc is readDoc(String is path);

	## Encodes and writes [doc] to [path], returning `true` on success.
	Function of Boolean is writeDoc(String is path, WidgetDoc is doc);
}
