#! Package specdocbrowser:index
#! Builds sidebar [TreeNode] hierarchies from indexed packages, guides, and `.spec` symbols.

Class is DocTreeBuilder{
	replace [String] is namespace: ['specdocbrowser', 'index'];

	merge [[String]] is using: [
		['base', 'sys', as Path()],
		['base', 'struct', [Array, Map]],
		['base', 'wardrobe', TreeNode],
		['specdocbrowser', 'model', [DocSymbol, DocFileEntry, DocPackage, SearchHitKind]],
		['specdocbrowser', 'util', BrowserIcons]
	];

	local Function of String is relativeToRoot(String is rootDir, String is fullPath){
		if({ rootDir == '' }, { return fullPath; });
		local String is prefix: rootDir . '/';
		if({ fullPath:sStartsWith(prefix: prefix) }, {
			return fullPath:sliceRunes(start: prefix:runeCount(), end: fullPath:runeCount());
		});
		return fullPath;
	}

	local Function of String is mdNodeLabel(Map of String to DocFileEntry is filesByPath, String is filePath, String is fallback){
		if({ filesByPath:has(key: filePath) }, {
			local DocFileEntry is fe: filesByPath:get(key: filePath, default: DocFileEntry());
			if({ fe:title != '' }, { return fe:title; });
		});
		return fallback;
	}

	local Function of Boolean is matchesQuery(String is haystack, String is lowQuery){
		if({ lowQuery == '' }, { return true; });
		return haystack:toLower():sContains(needle: lowQuery);
	}

	## Builds the filtered project [TreeNode] hierarchy for the sidebar.
	Function of Array of TreeNode is build(
		String is rootDir,
		Array of String is linkedGuides,
		Array of String is packageOrder,
		Map of String to DocPackage is packagesByName,
		Map of String to DocFileEntry is filesByPath,
		String is filterQuery: ''
	){
		local String is lowQ: filterQuery:trim():toLower();
		local Boolean is filtering: lowQ != '';
		local Array of TreeNode is roots: Array();

		local BrowserIcons is icons: BrowserIcons:shared;
		local String is docSvg: icons:iconForKind(kind: SearchHitKind:DOC);
		local String is pkgSvg: icons:iconForKind(kind: SearchHitKind:PACKAGE);
		local String is clsSvg: icons:iconForKind(kind: SearchHitKind:CLASS);

		if({ linkedGuides:length() > 0 }, {
			local Array of TreeNode is guideChildren: Array();
			local Int is gi: 0;
			while({ gi < linkedGuides:length() }, {
				local String is gp: linkedGuides:get(index: gi);
				local String is relName: relativeToRoot(rootDir: rootDir, fullPath: gp);
				local String is lbl: mdNodeLabel(filesByPath: filesByPath, filePath: gp, fallback: relName);
				if({ !filtering || matchesQuery(haystack: lbl, lowQuery: lowQ) || matchesQuery(haystack: relName, lowQuery: lowQ) }, {
					guideChildren:add(item: TreeNode(
						id: 'md:' . gp,
						label: lbl,
						iconSvg: docSvg
					));
				});
				gi: gi + 1;
			});
			if({ guideChildren:length() > 0 }, {
				roots:add(item: TreeNode(
					id: 'group:guides',
					label: 'Linked Guides (' . (guideChildren:length() as String) . ')',
					expandable: true,
					expanded: true,
					loaded: true,
					children: guideChildren
				));
			});
		});

		local Array of TreeNode is pkgNodes: Array();
		local Int is pi: 0;
		while({ pi < packageOrder:length() }, {
			local String is pkgName: packageOrder:get(index: pi);
			local DocPackage is pkg: packagesByName:get(key: pkgName, default: DocPackage());
			local Boolean is pkgMatch: filtering && matchesQuery(haystack: pkgName, lowQuery: lowQ);
			local Array of TreeNode is children: Array();

			if({ pkg:readmePath != '' }, {
				local String is rLbl: mdNodeLabel(filesByPath: filesByPath, filePath: pkg:readmePath, fallback: 'README.md');
				if({ !filtering || pkgMatch || matchesQuery(haystack: rLbl, lowQuery: lowQ) }, {
					children:add(item: TreeNode(
						id: 'md:' . pkg:readmePath,
						label: rLbl,
						iconSvg: docSvg
					));
				});
			});
			if({ pkg:docsPath != '' }, {
				local String is dLbl: mdNodeLabel(filesByPath: filesByPath, filePath: pkg:docsPath, fallback: 'DOCS.md');
				if({ !filtering || pkgMatch || matchesQuery(haystack: dLbl, lowQuery: lowQ) }, {
					children:add(item: TreeNode(
						id: 'md:' . pkg:docsPath,
						label: dLbl,
						iconSvg: docSvg
					));
				});
			});
			local Int is si: 0;
			while({ si < pkg:specFiles:length() }, {
				local String is sp: pkg:specFiles:get(index: si);
				local String is clsLabel: stem(path: sp);
				local DocFileEntry is fe: filesByPath:get(key: sp, default: DocFileEntry());
				local Boolean is fileMatch: !filtering || pkgMatch || matchesQuery(haystack: clsLabel, lowQuery: lowQ) || matchesQuery(haystack: fe:summary, lowQuery: lowQ);

				local Array of TreeNode is symChildren: Array();
				if({ filtering }, {
					local Int is symI: 0;
					while({ symI < fe:symbols:length() }, {
						local DocSymbol is sym: fe:symbols:get(index: symI);
						if({ matchesQuery(haystack: sym:name, lowQuery: lowQ) || matchesQuery(haystack: sym:qualifiedName, lowQuery: lowQ) || matchesQuery(haystack: sym:docComment, lowQuery: lowQ) }, {
							local SearchHitKind is sk: if({ sym:kind == 'class' }, { SearchHitKind:CLASS }, {
								if({ sym:kind == 'method' }, { SearchHitKind:METHOD }, { SearchHitKind:FIELD })
							});
							symChildren:add(item: TreeNode(
								id: 'spec:' . sp,
								label: sym:name,
								iconSvg: icons:iconForKind(kind: sk)
							));
						});
						symI: symI + 1;
					});
				});

				if({ fileMatch || symChildren:length() > 0 }, {
					children:add(item: TreeNode(
						id: 'spec:' . sp,
						label: clsLabel,
						iconSvg: clsSvg,
						expandable: symChildren:length() > 0,
						expanded: symChildren:length() > 0,
						loaded: true,
						children: symChildren
					));
				});
				si: si + 1;
			});

			if({ !filtering || pkgMatch || children:length() > 0 }, {
				pkgNodes:add(item: TreeNode(
					id: 'pkg:' . pkgName,
					label: pkgName,
					iconSvg: pkgSvg,
					expandable: children:length() > 0,
					expanded: filtering && children:length() > 0,
					loaded: true,
					children: children
				));
			});
			pi: pi + 1;
		});

		if({ pkgNodes:length() > 0 }, {
			roots:add(item: TreeNode(
				id: 'group:packages',
				label: 'Packages (' . (pkgNodes:length() as String) . ')',
				expandable: true,
				expanded: true,
				loaded: true,
				children: pkgNodes
			));
		});

		return roots;
	}
}
