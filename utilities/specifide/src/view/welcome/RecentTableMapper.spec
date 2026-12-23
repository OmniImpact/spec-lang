#! Package specifide:view:welcome
#! Stateless view mappers building `File -> Open Recent` menu entries.

## View-boundary mappers for `specifide` recent project menus.
Class is RecentTableMapper{
	replace [String] is namespace: ['specifide', 'view', 'welcome'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'scrap', MenuEntry],
		['specifide', 'coordinator', 'interfaces', IIdeCoordinator]
	];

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
