#! Package specdocbrowser:index
#! Binary index cache serializer and deserializer for [DocIndex] (`.specdoc.idx`).

Class is DocIndexCache{
	replace [String] is namespace: ['specdocbrowser', 'index'];

	merge [[String]] is using: [
		['base', 'sys', as File()],
		['base', 'struct', [Array, Map]],
		['base', 'data', [BinaryWriter, BinaryReader]],
		['specdocbrowser', 'model', [DocSymbol, DocFileEntry]]
	];

	held Int is INDEX_VERSION: 4;
	held String is INDEX_MAGIC: 'SPDX';
	held String is INDEX_FILENAME: '.specdoc.idx';

	local Function is writeStringArray(BinaryWriter is w, Array of String is arr){
		w:writeUVarint(v: arr:length());
		local Int is i: 0;
		while({ i < arr:length() }, {
			w:writeString(s: arr:get(index: i));
			i: i + 1;
		});
	}

	local Function of Array of String is readStringArray(BinaryReader is r){
		local Int is count: r:readUVarintOr(default: 0);
		local Array of String is out: Array();
		local Int is i: 0;
		while({ i < count }, {
			out:add(item: r:readStringOr(default: ''));
			i: i + 1;
		});
		return out;
	}

	local Function is writeStringMap(BinaryWriter is w, Map of String to String is m){
		local Array of String is keys: m:keys();
		w:writeUVarint(v: keys:length());
		local Int is i: 0;
		while({ i < keys:length() }, {
			local String is k: keys:get(index: i);
			w:writeString(s: k);
			w:writeString(s: m:getString(key: k, default: ''));
			i: i + 1;
		});
	}

	local Function of Map of String to String is readStringMap(BinaryReader is r){
		local Int is count: r:readUVarintOr(default: 0);
		local Map of String to String is out: [:];
		local Int is i: 0;
		while({ i < count }, {
			local String is k: r:readStringOr(default: '');
			local String is v: r:readStringOr(default: '');
			if({ k != '' }, { out:set(key: k, value: v); });
			i: i + 1;
		});
		return out;
	}

	## Persists [filesByPath] into the binary cache file at [path].
	Function is save(String is path, Map of String to DocFileEntry is filesByPath){
		if({ path == '' }, { return; });

		local BinaryWriter is w: BinaryWriter(initialCapacity: 4096);
		w:writeString(s: DocIndexCache:INDEX_MAGIC);
		w:writeUVarint(v: DocIndexCache:INDEX_VERSION);
		local Array of String is keys: filesByPath:keys();
		w:writeUVarint(v: keys:length());

		local Int is i: 0;
		while({ i < keys:length() }, {
			local DocFileEntry is fe: filesByPath:get(key: keys:get(index: i), default: DocFileEntry());
			w:writeString(s: fe:path);
			w:writeString(s: fe:kind);
			w:writeI64(v: fe:modifiedNs);
			w:writeI64(v: fe:size);
			w:writeString(s: fe:packageName);
			w:writeString(s: fe:title);
			w:writeString(s: fe:summary);
			w:writeString(s: fe:searchTextLower);
			writeStringArray(w: w, arr: fe:headings);

			w:writeUVarint(v: fe:symbols:length());
			local Int is si: 0;
			while({ si < fe:symbols:length() }, {
				local DocSymbol is sym: fe:symbols:get(index: si);
				w:writeString(s: sym:kind);
				w:writeString(s: sym:name);
				w:writeString(s: sym:qualifiedName);
				w:writeString(s: sym:signature);
				w:writeString(s: sym:docComment);
				w:writeUVarint(v: sym:lineNumber);
				writeStringArray(w: w, arr: sym:paramNames);
				si: si + 1;
			});

			writeStringMap(w: w, m: fe:beforeAnchors);
			writeStringMap(w: w, m: fe:afterAnchors);
			writeStringArray(w: w, arr: fe:links);
			i: i + 1;
		});

		local String is payload: w:toString();
		w:dispose();
		fileWrite(path: path, content: payload, onSuccess: {}, onError: {});
	}

	## Loads cached entries from [path] into [filesByPath]; returns `true` if a valid cache was read.
	Function of Boolean is load(String is path, Map of String to DocFileEntry is filesByPath){
		if({ path == '' || !fileExists(path: path) }, { return false; });

		local String is raw: fileRead(path: path, default: '', onSuccess: {}, onError: {});
		if({ raw == '' }, { return false; });

		local BinaryReader is r: BinaryReader:fromString(data: raw);
		local String is magic: r:readStringOr(default: '');
		local Int is ver: r:readUVarintOr(default: 0);
		if({ magic != DocIndexCache:INDEX_MAGIC || ver != DocIndexCache:INDEX_VERSION }, {
			r:dispose();
			return false;
		});

		local Int is fileCount: r:readUVarintOr(default: 0);
		local Int is i: 0;
		while({ i < fileCount }, {
			local String is fPath: r:readStringOr(default: '');
			local String is fKind: r:readStringOr(default: 'spec');
			local Int is fMod: r:readI64Or(default: 0);
			local Int is fSize: r:readI64Or(default: 0);
			local String is fPkg: r:readStringOr(default: '');
			local String is fTitle: r:readStringOr(default: '');
			local String is fSummary: r:readStringOr(default: '');
			local String is fSearchLower: r:readStringOr(default: '');
			local Array of String is fHeadings: readStringArray(r: r);

			local Int is symCount: r:readUVarintOr(default: 0);
			local Array of DocSymbol is syms: Array();
			local Int is si: 0;
			while({ si < symCount }, {
				syms:add(item: DocSymbol(
					kind: r:readStringOr(default: 'method'),
					name: r:readStringOr(default: ''),
					qualifiedName: r:readStringOr(default: ''),
					signature: r:readStringOr(default: ''),
					docComment: r:readStringOr(default: ''),
					lineNumber: r:readUVarintOr(default: 0),
					paramNames: readStringArray(r: r)
				));
				si: si + 1;
			});

			local Map of String to String is bef: readStringMap(r: r);
			local Map of String to String is aft: readStringMap(r: r);
			local Array of String is lnk: readStringArray(r: r);

			if({ fPath != '' }, {
				filesByPath:set(key: fPath, value: DocFileEntry(
					path: fPath,
					kind: fKind,
					modifiedNs: fMod,
					size: fSize,
					packageName: fPkg,
					title: fTitle,
					summary: fSummary,
					searchTextLower: fSearchLower,
					headings: fHeadings,
					symbols: syms,
					beforeAnchors: bef,
					afterAnchors: aft,
					links: lnk
				));
			});
			i: i + 1;
		});

		r:dispose();
		return true;
	}
}
