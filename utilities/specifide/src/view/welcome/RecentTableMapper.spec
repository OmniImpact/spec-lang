#! Package specifide:view:welcome
#! Stateless view mappers building recent-project table rows, centered remove buttons, and menu entries.

## View-boundary mappers for `specifide` recent projects and menus.
Class is RecentTableMapper{
	replace [String] is namespace: ['specifide', 'view', 'welcome'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', 'layout', [Center, Node]],
		['base', 'scrap', [Button, MenuEntry]],
		['base', 'wardrobe', TableView],
		['specifide', 'coordinator', 'interfaces', IIdeCoordinator],
		['specifide', 'util', IdeConstants]
	];

	## Populates [table] from [paths] with inline centered `×` remove buttons wired to [coord].
	held Function is syncRecentTable(TableView is table, [String] is paths, IIdeCoordinator is coord){
		local Array of Array of String is rows: Array();
		times paths:length() { (Int is i)
			rows:add(item: Array([paths:get(index: i), '']));
		}
		table:cellWidgets: Array();
		table:setSelectedIndex(index: -1);
		table:setRows(next: rows);
		times paths:length() { (Int is i)
			local String is path: paths:get(index: i);
			local Button is removeBtn: (
				label: '×',
				compact: true,
				padXPt: 6.0,
				padYPt: 2.0,
				onClick: local Function(){
					coord:removeRecentProject(dirPath: path);
				}
			);
			removeBtn:tooltip: IdeConstants:REMOVE_RECENT_LABEL;
			table:setCellWidget(
				row: i,
				col: 1,
				widget: Center(child: removeBtn as Node) as Node,
				sortKey: '',
				sortNum: 0,
				hasSortNum: false
			);
		}
		table:markLayoutDirty();
		table:invalidate();
	}

	## Builds `MenuEntry` items for the `File -> Open Recent` submenu from [paths].
	held Function of Array of MenuEntry is buildOpenRecentMenuItems([String] is paths, IIdeCoordinator is coord){
		local Array of MenuEntry is items: Array();
		if { paths:length() == 0 } then {
			items:add(item: MenuEntry(label: '(No Recent Projects)', enabled: false));
			return items;
		}
		times paths:length() { (Int is i)
			local String is path: paths:get(index: i);
			items:add(item: MenuEntry(
				label: path,
				onSelect: local Function(){
					coord:openProjectDir(dirPath: path);
				}
			));
		}
		return items;
	}
}
