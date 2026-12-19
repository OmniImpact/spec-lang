#! Package specifide:view:wizard
#! Pure 5-step project setup wizard [SuitView] reusing [ManifestPropsForm].

## Pure CIMV [SuitView] rendering the 5-step Spec project creation wizard.
Class of SuitView is WizardView{
	replace [String] is namespace: ['specifide', 'view', 'wizard'];

	merge [[String]] is using: [
		['base', 'signal', SignalBag],
		['base', 'struct', Array],
		['base', 'suit', 'layout', [Align, Center, Column, NavRoute, NavStack, Node, Row]],
		['base', 'stitch', [Button, Checkbox, Label, Panel, RadioButton, ScrollView, SuitView, TabContainer, TextInput]],
		['base', 'wardrobe', [TableView, TreeView]],
		['specifide', 'coordinator', 'interfaces', IWizardCoordinator],
		['specifide', 'view', 'shared', ManifestPropsForm]
	];

	IWizardCoordinator is wiz;
	local SignalBag is bag: ();

	## Initializes [WizardView] with hoisted [wiz].
	replace Function is init(IWizardCoordinator is wiz){
		:wiz: wiz;
	}

	replace Function is onDestroy(){
		bag:clear();
	}

	local Function of Node is labeledBrowseField(String is title, String is hint, TextInput is input, Function() is onBrowse){
		return Column(
			gapPt: 4.0,
			crossAlign: Align:STRETCH,
			children: Array([
				Label(text: title, bold: true),
				Row(
					gapPt: 8.0,
					flexFlags: Array([true, false]),
					children: Array([
						input as Node,
						Button(label: 'Browse...', onClick: onBrowse) as Node
					])
				) as Node,
				Label(text: hint, muted: true, wrap: true)
			])
		) as Node;
	}

	local Function of Node is buildDirectoryStep(){
		local TreeView is dirTree: (
			roots: wiz:dirTreeNodes(),
			heightPt: 250.0
		);
		bag:track(
			slot: 'wizDirTree',
			emitter: wiz:targetDir(),
			collector: wiz:targetDir():collect(onEmit: local Function(String is _dir){
				dirTree:setRoots(roots: wiz:dirTreeNodes());
			})
		);
		return Column(
			gapPt: 10.0,
			crossAlign: Align:STRETCH,
			flexFlags: Array([false, false, true]),
			children: Array([
				Label(text: 'Create a new Spec project in this directory:', bold: true),
				Row(
					gapPt: 8.0,
					flexFlags: Array([true, false]),
					children: Array([
						TextInput(
							text: wiz:targetDir(),
							placeholder: 'Select or enter an empty/non-conflicting directory...',
							onChange: wiz:setTargetDir
						) as Node,
						Button(label: 'Browse...', onClick: wiz:browseDir) as Node
					])
				) as Node,
				dirTree as Node
			])
		) as Node;
	}

	local Function of Node is buildPropertiesStep(){
		local Node is form: Column(
			gapPt: 10.0,
			crossAlign: Align:STRETCH,
			children: ManifestPropsForm:buildFields(
				name: wiz:projectName(),
				onName: wiz:setProjectName,
				version: wiz:version(),
				onVersion: wiz:setVersion,
				description: wiz:description(),
				onDescription: wiz:setDescription,
				category: wiz:category(),
				onCategory: wiz:setCategory,
				scalingIndex: wiz:scalingIndex(),
				onScaling: wiz:setScalingIndex
			)
		) as Node;
		return ScrollView(child: form) as Node;
	}

	local Function of Node is buildConfigurationStep(){
		local Node is generalTab: ScrollView(
			child: Column(
				gapPt: 10.0,
				crossAlign: Align:STRETCH,
				children: Array([
					Label(text: 'Standard Library', bold: true),
					RadioButton(
						label: wiz:defaultStdlibLabel(),
						selected: wiz:useDefaultStdlib(),
						enabled: wiz:hasDefaultStdlib(),
						onSelect: local Function(){ wiz:setUseDefaultStdlib(useDefault: true); }
					) as Node,
					RadioButton(
						label: 'Select Standard Library',
						selected: wiz:useCustomStdlib(),
						onSelect: local Function(){ wiz:setUseDefaultStdlib(useDefault: false); }
					) as Node,
					Row(
						gapPt: 8.0,
						flexFlags: Array([true, false]),
						children: Array([
							TextInput(
								text: wiz:customStdlibPath(),
								placeholder: 'Path to custom stdlib/src directory...',
								enabled: wiz:useCustomStdlib(),
								onChange: wiz:setCustomStdlibPath
							) as Node,
							Button(
								label: 'Browse...',
								enabled: wiz:useCustomStdlib(),
								onClick: wiz:browseCustomStdlib
							) as Node
						])
					) as Node,
					Label(text: 'Multimedia Dependencies', bold: true),
					Checkbox(label: 'stb_image (image decoding)', checked: wiz:stbImage(), onChange: wiz:setStbImage) as Node,
					Checkbox(label: 'miniaudio (audio playback & capture)', checked: wiz:miniaudio(), onChange: wiz:setMiniaudio) as Node,
					Checkbox(label: 'ffmpeg (video & codec decoding)', checked: wiz:ffmpeg(), onChange: wiz:setFfmpeg) as Node
				])
			) as Node
		) as Node;

		local Node is advancedTab: ScrollView(
			child: Column(
				gapPt: 10.0,
				crossAlign: Align:STRETCH,
				children: Array([
					labeledBrowseField(
						title: 'speclint Binary Path',
						hint: 'Optional path to the linter executable ("linter"); leave blank to auto-detect.',
						input: TextInput(text: wiz:speclintPath(), onChange: wiz:setSpeclintPath),
						onBrowse: wiz:browseSpeclint
					),
					labeledBrowseField(
						title: 'specunit Binary Path',
						hint: 'Optional path to the unit test runner executable ("specunit"); leave blank to auto-detect.',
						input: TextInput(text: wiz:specunitPath(), onChange: wiz:setSpecunitPath),
						onBrowse: wiz:browseSpecunit
					),
					labeledBrowseField(
						title: 'spec Compiler Binary Path',
						hint: 'Optional path to the spec compiler executable ("compiler"); leave blank to auto-detect.',
						input: TextInput(text: wiz:compilerPath(), onChange: wiz:setCompilerPath),
						onBrowse: wiz:browseCompiler
					),
					Checkbox(
						label: 'Use Spec Source Repository',
						checked: wiz:useSpecSource(),
						onChange: wiz:setUseSpecSource
					) as Node,
					Row(
						gapPt: 8.0,
						flexFlags: Array([true, false]),
						children: Array([
							TextInput(
								text: wiz:specSourcePath(),
								placeholder: 'Path to local spec-lang source repository...',
								enabled: wiz:useSpecSource(),
								onChange: wiz:setSpecSourcePath
							) as Node,
							Button(
								label: 'Browse...',
								enabled: wiz:useSpecSource(),
								onClick: wiz:browseSpecSource
							) as Node
						])
					) as Node,
					Label(
						text: 'Adds "specSourcePath" to the project manifest so Specified can manage, build, and contribute to the Spec repository.',
						muted: true,
						wrap: true
					)
				])
			) as Node
		) as Node;

		return TabContainer(
			titles: Array(['General', 'Advanced']),
			pages: Array([generalTab, advancedTab]),
			useBackgroundSurface: true
		) as Node;
	}

	local Function of Node is buildTemplateStep(){
		local TableView is tmplTable: (
			columns: Array(['Starter Template']),
			colWidthsPt: Array([500.0]),
			flexCol: 0,
			sortable: false,
			expand: true,
			rowHeightPt: 26.0,
			rows: wiz:templateRows(),
			selectedIndex: 1,
			onSelect: wiz:setTemplateIndex
		);
		bag:track(
			slot: 'wizTmplIdx',
			emitter: wiz:templateIndex(),
			collector: wiz:templateIndex():collect(onEmit: local Function(Int is idx){
				tmplTable:setSelectedIndex(index: idx);
				tmplTable:invalidate();
			})
		);
		return Column(
			gapPt: 10.0,
			crossAlign: Align:STRETCH,
			flexFlags: Array([true, false]),
			children: Array([
				tmplTable as Node,
				Panel(
					paddingPt: 10.0,
					child: Label(text: wiz:templateDesc(), muted: true, wrap: true)
				) as Node
			])
		) as Node;
	}

	local Function of Node is buildConfirmationStep(){
		local TreeView is confirmTree: (
			roots: wiz:confirmTreeNodes(),
			heightPt: 210.0
		);
		bag:track(
			slot: 'wizConfirmTree',
			emitter: wiz:stepRoute(),
			collector: wiz:stepRoute():collect(onEmit: local Function(String is route){
				if { route == 'confirmation' } then {
					confirmTree:setRoots(roots: wiz:confirmTreeNodes());
				}
			})
		);
		return Column(
			gapPt: 10.0,
			crossAlign: Align:STRETCH,
			flexFlags: Array([false, true, false]),
			children: Array([
				Label(text: 'Files to be added or created:', bold: true),
				confirmTree as Node,
				Panel(
					paddingPt: 10.0,
					child: Label(text: wiz:summaryText(), muted: true, wrap: true)
				) as Node
			])
		) as Node;
	}

	replace Function of Node is onCreate(){
		local Node is stepsStack: NavStack(
			route: wiz:stepRoute(),
			routes: Array([
				NavRoute(name: 'directory', child: buildDirectoryStep()),
				NavRoute(name: 'properties', child: buildPropertiesStep()),
				NavRoute(name: 'configuration', child: buildConfigurationStep()),
				NavRoute(name: 'template', child: buildTemplateStep()),
				NavRoute(name: 'confirmation', child: buildConfirmationStep())
			])
		) as Node;

		local Node is card: Panel(
			paddingPt: 24.0,
			widthPt: 680.0,
			heightPt: 520.0,
			child: Column(
				gapPt: 12.0,
				crossAlign: Align:STRETCH,
				flexFlags: Array([false, true, false, false]),
				children: Array([
					Label(text: wiz:stepTitle(), sizeMultiplier: 1.25, bold: true),
					stepsStack,
					Label(text: wiz:error(), muted: true, wrap: true),
					Row(
						gapPt: 8.0,
						flexFlags: Array([false, true, false, false]),
						children: Array([
							Button(label: 'Cancel', onClick: wiz:cancel) as Node,
							Label(text: '') as Node,
							Button(label: 'Back', onClick: wiz:back) as Node,
							Button(label: wiz:nextLabel(), selected: true, onClick: wiz:next) as Node
						])
					) as Node
				])
			) as Node
		) as Node;

		return Center(child: card) as Node;
	}
}
