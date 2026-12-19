#! Package specifide:util
#! Binary index cache serializer/deserializer for [DocIndexer] (`.specifide-docs.idx`).

## Persists parsed [DocFileRecord] metadata keyed by `modifiedNs` and `size` for fast Docs startup.
Class is DocIndexCache{
	replace [String] is namespace: ['specifide', 'util'];

	merge [[String]] is using: [
		['base', 'data', [BinaryReader, BinaryWriter]],
		['base', 'struct', [Array, Map]],
		['base', 'sys', as File()],
		['specifide', 'model', [DocFileRecord, DocItemKind, DocSymbolEntry]]
	];

	held Int is INDEX_VERSION: 1;
	held String is INDEX_MAGIC: 'SFIX';
	held String is INDEX_FILENAME: '.specifide-docs.idx';

	local Function of Int is kindToInt(DocItemKind is k){
		return match(on: k, when: [
			DocItemKind:GUIDE: { 0 },
			DocItemKind:PACKAGE: { 1 },
			DocItemKind:CLASS: { 2 },
			DocItemKind:METHOD: { 3 },
			else: { 2 }
		]);
	}

	local Function of DocItemKind is intToKind(Int is v){
		if { v == 0 } then { return DocItemKind:GUIDE; }
		if { v == 1 } then { return DocItemKind:PACKAGE; }
		if { v == 3 } then { return DocItemKind:METHOD; }
		return DocItemKind:CLASS;
	}

	## Saves [records] to [path] in binary form.
	Function is save(String is path, Array of DocFileRecord is records){
		if { path == '' } then { return; }
		local BinaryWriter is w: (initialCapacity: 4096);
		w:writeString(s: DocIndexCache:INDEX_MAGIC);
		w:writeUVarint(v: DocIndexCache:INDEX_VERSION);
		w:writeUVarint(v: records:length());
		times records:length() { (Int is i)
			local DocFileRecord is r: records:get(index: i);
			w:writeString(s: r:path);
			w:writeString(s: r:relPath);
			w:writeString(s: r:title);
			w:writeString(s: r:packageName);
			w:writeString(s: r:headerDoc);
			w:writeUVarint(v: if({ r:isMarkdown }, { 1 }, { 0 }));
			w:writeI64(v: r:modifiedNs);
			w:writeI64(v: r:size);
			w:writeString(s: r:searchLower);
			w:writeUVarint(v: r:symbols:length());
			times r:symbols:length() { (Int is si)
				local DocSymbolEntry is sym: r:symbols:get(index: si);
				w:writeUVarint(v: kindToInt(k: sym:kind));
				w:writeString(s: sym:name);
				w:writeString(s: sym:signature);
				w:writeString(s: sym:doc);
				w:writeUVarint(v: sym:line);
			}
		}
		local String is payload: w:toString();
		w:dispose();
		File:fileWriteResult(path: path, content: payload):isOk();
	}

	## Loads cached [DocFileRecord] entries from [path] into [outByPath]. Returns `true` if valid.
	Function of Boolean is load(String is path, Map of DocFileRecord is outByPath){
		if { path == '' || !File:fileExists(path: path) } then { return false; }
		local String is raw: File:fileReadResult(path: path):unwrapOr(default: '');
		if { raw == '' } then { return false; }
		local BinaryReader is r: BinaryReader:fromString(data: raw);
		local String is magic: r:readStringOr(default: '');
		local Int is ver: r:readUVarintOr(default: 0);
		if { magic != DocIndexCache:INDEX_MAGIC || ver != DocIndexCache:INDEX_VERSION } then {
			r:dispose();
			return false;
		}
		local Int is count: r:readUVarintOr(default: 0);
		times count { (Int is _i)
			local String is fPath: r:readStringOr(default: '');
			local DocFileRecord is rec: (
				path: fPath,
				relPath: r:readStringOr(default: ''),
				title: r:readStringOr(default: ''),
				packageName: r:readStringOr(default: ''),
				headerDoc: r:readStringOr(default: ''),
				isMarkdown: r:readUVarintOr(default: 0) != 0,
				modifiedNs: r:readI64Or(default: 0),
				size: r:readI64Or(default: 0),
				searchLower: r:readStringOr(default: '')
			);
			local Int is symCount: r:readUVarintOr(default: 0);
			times symCount { (Int is _si)
				rec:symbols:add(item: DocSymbolEntry(
					kind: intToKind(v: r:readUVarintOr(default: 2)),
					name: r:readStringOr(default: ''),
					signature: r:readStringOr(default: ''),
					doc: r:readStringOr(default: ''),
					line: r:readUVarintOr(default: 0),
					filePath: fPath
				));
			}
			if { fPath != '' } then {
				outByPath:set(key: fPath, value: rec);
			}
		}
		r:dispose();
		return true;
	}
}
