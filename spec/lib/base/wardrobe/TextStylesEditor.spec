#! Package base:wardrobe
#! 3-column editor for [ThemeTextStyles]: segmented style selector on the left,
#! a 2-tab (`Style` / [Material]) editor in the middle, and a "Lorem ipsum" swatch on the right.

Class of Node is TextStylesEditor{
	replace [String] is namespace: ['base', 'wardrobe'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', TextEmitter],
		['base', 'fabric', Color],
		['base', 'suit', [ThemeTextStyles, TextStyleSpec]],
		['base', 'suit', 'layout', [Node, Size, Rect, Constraints, Row, Column, Grid, NavRoute, NavStack, Align, Center]],
		['base', 'scrap', [Label, Switch, Slider, ScrollView, ColorSwatchDropdown, SectionV, TabEdge, TabContainer]],
		['base', 'wardrobe', [TextStyleSwatch, MaterialEditor]]
	];

	ThemeTextStyles is textStyles: ThemeTextStyles();
	Boolean is compactColorPicker: false;
	Function is onChange: local Function(){};
	SectionV is styleList: SectionV();
	TextStyleSwatch is swatch: TextStyleSwatch();
	Array of TabContainer is styleTabs: Array();

	local Row is splitRow: Row(gapPt: 10.0);
	local NavStack is editorStack: NavStack();

	## Initializes a new [TextStylesEditor] instance with [textStyles].
	replace Function is init(
		ThemeTextStyles is textStyles: ThemeTextStyles(),
		Boolean is compactColorPicker: false,
		Function is onChange: local Function(){}
	){
		:textStyles: textStyles;
		:compactColorPicker: compactColorPicker;
		:onChange: onChange;
		:styleTabs: Array();

		local Array of TextStyleSpec is specs: textStyles:all();
		:swatch: TextStyleSwatch(spec: specs:get(index: 0));

		local Array of String is names: Array();
		local Array of NavRoute is routes: Array();
		local Int is i: 0;
		while({ i < specs:length() }, {
			local TextStyleSpec is sp: specs:get(index: i);
			names:add(item: sp:name);
			routes:add(item: NavRoute(name: sp:name, builder: local Function of Node(){
				return :buildStyleEditor(sp: sp);
			}));
			i: i + 1;
		});

		:editorStack: NavStack(
			route: TextEmitter(initial: names:get(index: 0, default: 'Display')),
			routes: routes
		);

		:styleList: SectionV(
			segmented: true,
			options: names,
			selectedIndex: 0,
			onSelect: local Function(Int is idx){
				if({ idx >= 0 && idx < specs:length() }, {
					:swatch:spec: specs:get(index: idx);
					:editorStack:replaceRoute(name: names:get(index: idx, default: 'Display'));
					:onChange();
				});
			}
		);

		local Column is leftCol: Column();
		leftCol:addChild(child: :styleList);

		:splitRow: Row(gapPt: 10.0, crossAlign: Align:STRETCH);
		:splitRow:addChildFlex(child: leftCol, expand: false);
		:splitRow:addChildFlex(child: :editorStack, expand: true);
		:splitRow:addChildFlex(child: Center(child: :swatch), expand: false);
		:addChild(child: :splitRow);
	}

	local Function of Node is makeSwitchCtrl(Boolean is checked, Function is onUpdate){
		return Switch(
			checked: checked,
			onChange: local Function(Boolean is next){
				onUpdate(next);
				:onChange();
			}
		);
	}

	local Function of Node is buildStyleEditor(TextStyleSpec is sp){
		local Column is styleCol: Column(gapPt: 8.0);
		styleCol:setPaddingPt(top: 6.0, right: 10.0, bottom: 8.0, left: 6.0);
		styleCol:addChild(child: Label(text: 'Text Style · ' . sp:name, bold: true));

		local Label is pctLbl: Label(text: ((sp:sizePercent as Int) as String) . '%', muted: true);
		local Slider is pctSl: Slider(
			minVal: 50.0,
			maxVal: 300.0,
			value: sp:sizePercent,
			step: 5.0,
			onChange: local Function(Float is v){
				sp:sizePercent: v;
				pctLbl:setText(next: ((v as Int) as String) . '%');
				:onChange();
			}
		);
		local Row is pctCtrl: Row(
			children: Array([pctSl, pctLbl]),
			gapPt: 8.0,
			flexFlags: Array([true, false])
		);

		local ColorSwatchDropdown is colDrop: ColorSwatchDropdown(
			color: sp:color,
			linearPicker: :compactColorPicker,
			compactPicker: :compactColorPicker,
			showAlpha: true,
			onChange: local Function(Color is next){
				sp:color: next;
				:onChange();
			}
		);
		local Label is colorLbl: Label(text: 'Color:', wrap: true, maxWidthPt: 82.0);
		colorLbl:setVisible(next: sp:customFill && !sp:customMaterial);
		colDrop:setVisible(next: sp:customFill && !sp:customMaterial);

		local MaterialEditor is matEd: MaterialEditor(
			material: sp:material,
			textPreview: true,
			showSwatch: false,
			compactColorPicker: :compactColorPicker,
			onChange: local Function(){
				:onChange();
			}
		);

		local TabContainer is tabs: TabContainer(
			titles: Array(['Style', 'Material']),
			pages: Array([
				ScrollView(child: styleCol, showEndCaps: true, showJumpButtons: true),
				matEd
			]),
			edge: TabEdge:TOP,
			onTabChange: local Function(Int is _idx){
				:onChange();
			}
		);
		tabs:setTabEnabled(idx: 1, enabled: sp:customFill && sp:customMaterial);

		local Label is customMatLbl: Label(text: 'Custom Material:', wrap: true, maxWidthPt: 82.0);
		local Switch is customMatSw: Switch(
			checked: sp:customMaterial,
			onChange: local Function(Boolean is next){
				sp:customMaterial: next;
				colorLbl:setVisible(next: sp:customFill && !next);
				colDrop:setVisible(next: sp:customFill && !next);
				tabs:setTabEnabled(idx: 1, enabled: sp:customFill && next);
				:onChange();
			}
		);
		customMatLbl:setVisible(next: sp:customFill);
		customMatSw:setVisible(next: sp:customFill);

		local Switch is customFillSw: Switch(
			checked: sp:customFill,
			onChange: local Function(Boolean is next){
				sp:customFill: next;
				customMatLbl:setVisible(next: next);
				customMatSw:setVisible(next: next);
				colorLbl:setVisible(next: next && !sp:customMaterial);
				colDrop:setVisible(next: next && !sp:customMaterial);
				tabs:setTabEnabled(idx: 1, enabled: next && sp:customMaterial);
				:onChange();
			}
		);

		styleCol:addChild(child: Grid(children: Array([
			Label(text: 'Size % of Base:', wrap: true, maxWidthPt: 82.0),
			pctCtrl,
			Label(text: 'Bold:', wrap: true, maxWidthPt: 82.0),
			:makeSwitchCtrl(checked: sp:bold, onUpdate: local Function(Boolean is next){ sp:bold: next; }),
			Label(text: 'Italic:', wrap: true, maxWidthPt: 82.0),
			:makeSwitchCtrl(checked: sp:italic, onUpdate: local Function(Boolean is next){ sp:italic: next; }),
			Label(text: 'Monospace:', wrap: true, maxWidthPt: 82.0),
			:makeSwitchCtrl(checked: sp:mono, onUpdate: local Function(Boolean is next){ sp:mono: next; }),
			Label(text: 'Custom Fill:', wrap: true, maxWidthPt: 82.0),
			customFillSw,
			customMatLbl,
			customMatSw,
			colorLbl,
			colDrop
		]), columns: 2, colGapPt: 8.0, rowGapPt: 6.0, fitColumns: true));

		:styleTabs:add(item: tabs);
		return tabs;
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		return :splitRow:measure(c: c);
	}

	## Arranges this node and its children inside [bounds].
	replace Function is onArrange(Rect is bounds){
		:splitRow:arrange(bounds: bounds);
	}
}