#! Package specdraw:coordinator:interfaces
#! Outbound port interface for reading and writing [DrawDoc] files.

## File persistence port for drawing documents.
Interface is IDrawFileStore{
	replace [String] is namespace: ['specdraw', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['specdraw', 'model', DrawDoc]
	];

	## Returns `true` if a readable drawing file exists at [path].
	Function of Boolean is exists(String is path);

	## Reads and decodes a [DrawDoc] from [path].
	Function of DrawDoc is readDoc(String is path);

	## Encodes and writes [doc] to [path], returning `true` on success.
	Function of Boolean is writeDoc(String is path, DrawDoc is doc);
}
