#! Package specifide:view:tools
#! Dockable `Project Properties` [SuitView] reusing [ManifestPropsForm] with dirty indicators.

## Pure CIMV [SuitView] editing the open project's `specbuild` manifest properties.
Class of SuitView is ProjectPropsView{
	replace [String] is namespace: ['specifide', 'view', 'tools'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', 'layout', [Align, Column, Node, Row]],
		['base', 'stitch', [Button, Label, Panel, ScrollView, SuitView]],
		['specifide', 'coordinator', 'interfaces', IProjectPropsCoordinator],
		['specifide', 'view', 'shared', ManifestPropsForm]
	];

	IProjectPropsCoordinator is propsCoord;

	## Initializes [ProjectPropsView] with hoisted [propsCoord].
	replace Function is init(IProjectPropsCoordinator is propsCoord){
		:propsCoord: propsCoord;
	}

	replace Function of Node is onCreate(){
		local Array of Node is items: Array([
			Label(text: propsCoord:manifestFile(), muted: true) as Node
		]);
		local Array of Node is fields: ManifestPropsForm:buildFields(
			name: propsCoord:name(),
			onName: propsCoord:setName,
			version: propsCoord:version(),
			onVersion: propsCoord:setVersion,
			description: propsCoord:description(),
			onDescription: propsCoord:setDescription,
			category: propsCoord:category(),
			onCategory: propsCoord:setCategory,
			scalingIndex: propsCoord:scalingIndex(),
			onScaling: propsCoord:setScalingIndex,
			showDirty: true,
			nameDirty: propsCoord:nameDirty(),
			versionDirty: propsCoord:versionDirty(),
			descriptionDirty: propsCoord:descriptionDirty(),
			categoryDirty: propsCoord:categoryDirty(),
			scalingDirty: propsCoord:scalingDirty()
		);
		times fields:length() { (Int is i)
			items:add(item: fields:get(index: i));
		}
		items:add(item: Row(
			gapPt: 8.0,
			flexFlags: Array([false, true]),
			children: Array([
				Button(label: 'Save', enabled: propsCoord:dirty(), onClick: propsCoord:save) as Node,
				Label(text: propsCoord:status(), muted: true, wrap: true)
			])
		) as Node);

		local Node is form: Column(
			gapPt: 10.0,
			crossAlign: Align:STRETCH,
			children: items
		) as Node;
		return ScrollView(child: Panel(paddingPt: 10.0, child: form) as Node) as Node;
	}
}
