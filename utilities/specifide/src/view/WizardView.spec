#! Package specifide:view
#! Pure 5-step project setup wizard [SuitView] for initializing non-project directories.

## Pure CIMV [SuitView] rendering the 5-step Spec project creation wizard.
Class of SuitView is WizardView{
	replace [String] is namespace: ['specifide', 'view'];

	merge [[String]] is using: [
		['base', 'signal', SignalBag],
		['base', 'struct', Array],
		['base', 'suit', 'layout', [Align, Center, Column, NavRoute, NavStack, Node, Row]],
		['base', 'stitch', [Button, Checkbox, Label, Panel, RadioButton, RadioGroup, ScrollView, SuitView, TabContainer, TextInput]],
		['base', 'wardrobe', [TableView, TreeView]],
		['specifide', 'coordinator', 'interfaces', IIdeCoordinator]
	];

	IIdeCoordinator is coord;
	local SignalBag is bag: ();

	## Initializes [WizardView] with hoisted [coord].
	replace Function is init(IIdeCoordinator is coord){
		:coord: coord;
	}

	replace Function is onDestroy(){
		bag:clear();
	}

	local Function of Node is labeledBrowseField(String is title, String is hint, TextInput is input, Function is onBrowse){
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

	local Function of Node is labeledField(String is title, String is hint, TextInput is input){
		return Column(
			gapPt: 4.0,
			crossAlign: Align:STRETCH,
			children: Array([
				Label(text: title, bold: true),
				input as Node,
				Label(text: hint, muted: true, wrap: true)
			])
		) as Node;
	}

	local Function of Node is buildDirectoryStep(){
		local TreeView is dirTree: (
			roots: coord:wizardDirTreeNodes(),
			heightPt: 250.0
		);
		bag:track(
			slot: 'wizDirTree',
			emitter: coord:wizardTargetDir(),
			collector: coord:wizardTargetDir():collect(onEmit: local Function(String is _dir){
				dirTree:setRoots(roots: coord:wizardDirTreeNodes());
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
							text: coord:wizardTargetDir(),
							placeholder: 'Select or enter an empty/non-conflicting directory...',
							onChange: coord:setWizardTargetDir
						) as Node,
						Button(label: 'Browse...', onClick: coord:browseWizardDir) as Node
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
			children: Array([
				labeledField(
					title: 'Project Name',
					hint: 'Package and binary name written into the project JSON manifest ("name").',
					input: TextInput(text: coord:wizardProjectName(), onChange: coord:setWizardProjectName)
				),
				labeledField(
					title: 'Version',
					hint: 'Semantic version string for the project ("version", e.g. 0.1.0).',
					input: TextInput(text: coord:wizardVersion(), onChange: coord:setWizardVersion)
				),
				labeledField(
					title: 'Description',
					hint: 'Short summary stored in the manifest ("description").',
					input: TextInput(text: coord:wizardDescription(), onChange: coord:setWizardDescription)
				),
				labeledField(
					title: 'Category',
					hint: 'Application or library category ("category", e.g. Utility, Development, AudioVideo).',
					input: TextInput(text: coord:wizardCategory(), onChange: coord:setWizardCategory)
				),
				Label(text: 'Scaling Type', bold: true),
				RadioGroup(
					options: Array([
						'Logical Points (DPI-scaled layout coordinates, default)',
						'Physical Pixels (physicalPixelDimensions: true, 1:1 device pixels)'
					]),
					selectedIndex: coord:wizardScalingIndex(),
					gapPt: 6.0,
					onSelect: coord:setWizardScalingIndex
				) as Node,
				Label(
					text: 'Controls whether Suit layout coordinates use DPI-scaled logical points or raw physical pixels.',
					muted: true,
					wrap: true
				)
			])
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
						label: coord:wizardDefaultStdlibLabel(),
						selected: coord:wizardUseDefaultStdlib(),
						enabled: coord:wizardHasDefaultStdlib(),
						onSelect: local Function(){ coord:setWizardUseDefaultStdlib(useDefault: true); }
					) as Node,
					RadioButton(
						label: 'Select Standard Library',
						selected: coord:wizardUseCustomStdlib(),
						onSelect: local Function(){ coord:setWizardUseDefaultStdlib(useDefault: false); }
					) as Node,
					Row(
						gapPt: 8.0,
						flexFlags: Array([true, false]),
						children: Array([
							TextInput(
								text: coord:wizardCustomStdlibPath(),
								placeholder: 'Path to custom stdlib/src directory...',
								enabled: coord:wizardUseCustomStdlib(),
								onChange: coord:setWizardCustomStdlibPath
							) as Node,
							Button(
								label: 'Browse...',
								enabled: coord:wizardUseCustomStdlib(),
								onClick: coord:browseCustomStdlib
							) as Node
						])
					) as Node,
					Label(text: 'Multimedia Dependencies', bold: true),
					Checkbox(
						label: 'stb_image (image decoding)',
						checked: coord:wizardStbImage(),
						onChange: coord:setWizardStbImage
					) as Node,
					Checkbox(
						label: 'miniaudio (audio playback & capture)',
						checked: coord:wizardMiniaudio(),
						onChange: coord:setWizardMiniaudio
					) as Node,
					Checkbox(
						label: 'ffmpeg (video & codec decoding)',
						checked: coord:wizardFfmpeg(),
						onChange: coord:setWizardFfmpeg
					) as Node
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
						hint: 'Preferred linter executable path ("linter").',
						input: TextInput(text: coord:wizardSpeclintPath(), onChange: coord:setWizardSpeclintPath),
						onBrowse: coord:browseSpeclint
					),
					labeledBrowseField(
						title: 'specunit Binary Path',
						hint: 'Preferred unit test runner executable path ("specunit").',
						input: TextInput(text: coord:wizardSpecunitPath(), onChange: coord:setWizardSpecunitPath),
						onBrowse: coord:browseSpecunit
					),
					labeledBrowseField(
						title: 'specbuild Binary Path',
						hint: 'Preferred compiler/build driver executable path ("compiler").',
						input: TextInput(text: coord:wizardSpecbuildPath(), onChange: coord:setWizardSpecbuildPath),
						onBrowse: coord:browseSpecbuild
					),
					Checkbox(
						label: 'Use Spec Source Repository',
						checked: coord:wizardUseSpecSource(),
						onChange: coord:setWizardUseSpecSource
					) as Node,
					Row(
						gapPt: 8.0,
						flexFlags: Array([true, false]),
						children: Array([
							TextInput(
								text: coord:wizardSpecSourcePath(),
								placeholder: 'Path to local spec-lang source repository...',
								enabled: coord:wizardUseSpecSource(),
								onChange: coord:setWizardSpecSourcePath
							) as Node,
							Button(
								label: 'Browse...',
								enabled: coord:wizardUseSpecSource(),
								onClick: coord:browseSpecSource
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
			rows: coord:wizardTemplateRows(),
			selectedIndex: 1,
			onSelect: coord:setWizardTemplateIndex
		);
		bag:track(
			slot: 'wizTmplIdx',
			emitter: coord:wizardTemplateIndex(),
			collector: coord:wizardTemplateIndex():collect(onEmit: local Function(Int is idx){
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
					child: Label(text: coord:wizardTemplateDesc(), muted: true, wrap: true)
				) as Node
			])
		) as Node;
	}

	local Function of Node is buildConfirmationStep(){
		local TreeView is confirmTree: (
			roots: coord:wizardConfirmTreeNodes(),
			heightPt: 210.0
		);
		bag:track(
			slot: 'wizConfirmTree',
			emitter: coord:wizardStepRoute(),
			collector: coord:wizardStepRoute():collect(onEmit: local Function(String is route){
				if { route == 'confirmation' } then {
					confirmTree:setRoots(roots: coord:wizardConfirmTreeNodes());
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
					child: Label(text: coord:wizardSummaryText(), muted: true, wrap: true)
				) as Node
			])
		) as Node;
	}

	replace Function of Node is onCreate(){
		local Node is stepsStack: NavStack(
			route: coord:wizardStepRoute(),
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
					Label(text: coord:wizardStepTitle(), sizeMultiplier: 1.25, bold: true),
					stepsStack,
					Label(text: coord:wizardError(), muted: true, wrap: true),
					Row(
						gapPt: 8.0,
						flexFlags: Array([false, true, false, false]),
						children: Array([
							Button(label: 'Cancel', onClick: coord:wizardCancel) as Node,
							Label(text: '') as Node,
							Button(label: 'Back', onClick: coord:wizardBack) as Node,
							Button(label: coord:wizardNextLabel(), selected: true, onClick: coord:wizardContinue) as Node
						])
					) as Node
				])
			) as Node
		) as Node;

		return Center(child: card) as Node;
	}
}
