#! specunit: suite

Class of SpecUnitTest is TestStitchWidgets{
	replace [String] is namespace: ['test', 'suit'];

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, as Assert()]],
		['base', 'struct', Array],
		['base', 'fabric', [StrokeStyle, TextStyle]],
		['base', 'suit', 'layout', Axis],
		['base', 'scrap', TabEdge],
		['base', 'signal', [BoolEmitter, EnumEmitter, TextEmitter, IntEmitter, FloatEmitter]],
		['base', 'stitch', [
			Accordion, Badge, Bar, Button, Checkbox,
			ColorDropdown, ColorSelector, ColorSwatchDropdown, ColorSwatchHistory,
			DateDropdown, DateSelector, DecoratedTextInput, Draggable, DropTarget,
			DropdownBase, Icon, ImageSvg, Label, Line, LinearDateSelector,
			MenuBar, MenuContext, MenuDropdown, MouseFollow, NumberInput,
			Panel, ProgressBar, RadioButton, RadioGroup, ScrollView,
			Section, SectionH, SectionV, SelectDropdown, Slider, Spinner,
			SuitView, Switch, TabBar, TabContainer, TextArea, TextCursor,
			TextInput, TimeDropdown, TimeSelector, Tooltip, Triangle,
			VulkanViewport
		]]
	];

	Function is testCheckboxAutoBindsBoolEmitter(){
		local BoolEmitter is be: BoolEmitter(initial: false);
		local Checkbox is cb: Checkbox(checked: be, label: 'Enable');
		Assert:isFalse(cb:checked);

		be:emit(value: true);
		Assert:isTrue(cb:checked);
	}

	Function is testFloatEmitterWidgets(){
		local FloatEmitter is fe: FloatEmitter(initial: 0.25);
		local ProgressBar is pb: ProgressBar(value: fe);
		local Slider is sl: Slider(value: fe);
		local NumberInput is ni: NumberInput(value: fe);
		local Spinner is sp: Spinner(progress: fe);

		Assert:isTrue(pb:value > 0.2 && pb:value < 0.3);
		Assert:isTrue(sl:value > 0.2 && sl:value < 0.3);
		Assert:isTrue(ni:value > 0.2 && ni:value < 0.3);
		Assert:isTrue(sp:progress > 0.2 && sp:progress < 0.3);

		fe:emit(value: 0.75);
		Assert:isTrue(pb:value > 0.7 && pb:value < 0.8);
		Assert:isTrue(sl:value > 0.7 && sl:value < 0.8);
		Assert:isTrue(ni:value > 0.7 && ni:value < 0.8);
		Assert:isTrue(sp:progress > 0.7 && sp:progress < 0.8);
	}

	Function is testTextEmitterWidgets(){
		local TextEmitter is te: TextEmitter(initial: 'init');
		local Badge is b: Badge(text: te);
		local Bar is bar: Bar(leftText: te);
		local TextInput is ti: TextInput(text: te);
		local TextArea is ta: TextArea(text: te);
		local Icon is ic: Icon(svg: te);

		Assert:areEqualString(b:text, 'init');
		Assert:areEqualString(bar:leftText, 'init');
		Assert:areEqualString(ti:text, 'init');
		Assert:areEqualString(ta:text, 'init');
		Assert:areEqualString(ic:svg, 'init');

		te:emit(value: 'updated');
		Assert:areEqualString(b:text, 'updated');
		Assert:areEqualString(bar:leftText, 'updated');
		Assert:areEqualString(ti:text, 'updated');
		Assert:areEqualString(ta:text, 'updated');
		Assert:areEqualString(ic:svg, 'updated');
	}

	Function is testIntEmitterWidgets(){
		local IntEmitter is ie: IntEmitter(initial: 0);
		local Array of String is opts: Array();
		opts:add(item: 'One');
		opts:add(item: 'Two');

		local SelectDropdown is sd: SelectDropdown(options: opts, selectedIndex: ie);
		local RadioGroup is rg: RadioGroup(options: opts, selectedIndex: ie);
		local TabBar is tb: TabBar(tabs: opts, selectedIndex: ie);

		Assert:areEqualInt(sd:selectedIndex, 0);
		Assert:areEqualInt(rg:selectedIndex, 0);
		Assert:areEqualInt(tb:selectedIndex, 0);

		ie:emit(value: 1);
		Assert:areEqualInt(sd:selectedIndex, 1);
		Assert:areEqualInt(rg:selectedIndex, 1);
		Assert:areEqualInt(tb:selectedIndex, 1);
	}

	Function is testBoolEmitterWidgets(){
		local BoolEmitter is be: BoolEmitter(initial: false);
		local Switch is sw: Switch(checked: be);
		local RadioButton is rb: RadioButton(selected: be);
		local Line is ln: Line(visible: be);
		local Triangle is tr: Triangle(visible: be);
		local Panel is pn: Panel(visible: be);

		Assert:isFalse(sw:checked);
		Assert:isFalse(rb:selected);
		Assert:isFalse(ln:visible);
		Assert:isFalse(tr:visible);
		Assert:isFalse(pn:visible);

		be:emit(value: true);
		Assert:isTrue(sw:checked);
		Assert:isTrue(rb:selected);
		Assert:isTrue(ln:visible);
		Assert:isTrue(tr:visible);
		Assert:isTrue(pn:visible);
	}

	Function is testMultiEmitterUnionProps(){
		local TextEmitter is lblEm: TextEmitter(initial: 'Run');
		local BoolEmitter is enEm: BoolEmitter(initial: true);
		local BoolEmitter is visEm: BoolEmitter(initial: true);
		local TextEmitter is tipEm: TextEmitter(initial: 'Start');
		local Button is btn: Button(label: lblEm, enabled: enEm, visible: visEm, tooltip: tipEm);

		Assert:areEqualString(btn:label, 'Run');
		Assert:isTrue(btn:enabled);
		Assert:isTrue(btn:visible);
		Assert:areEqualString(btn:tooltip, 'Start');

		lblEm:emit(value: 'Stop');
		enEm:emit(value: false);
		visEm:emit(value: false);
		tipEm:emit(value: 'Halt');

		Assert:areEqualString(btn:label, 'Stop');
		Assert:isFalse(btn:enabled);
		Assert:isFalse(btn:visible);
		Assert:areEqualString(btn:tooltip, 'Halt');

		local FloatEmitter is valEm: FloatEmitter(initial: 0.25);
		local TextEmitter is barLblEm: TextEmitter(initial: 'Loading');
		local BoolEmitter is indEm: BoolEmitter(initial: false);
		local ProgressBar is pb: ProgressBar(value: valEm, label: barLblEm, indeterminate: indEm, showLabel: true);

		Assert:isTrue(pb:value > 0.2 && pb:value < 0.3);
		Assert:areEqualString(pb:label, 'Loading');
		Assert:isFalse(pb:indeterminate);

		valEm:emit(value: 0.8);
		barLblEm:emit(value: 'Almost done');
		indEm:emit(value: true);

		Assert:isTrue(pb:value > 0.75 && pb:value < 0.85);
		Assert:areEqualString(pb:label, 'Almost done');
		Assert:isTrue(pb:indeterminate);

		local TextEmitter is leftEm: TextEmitter(initial: 'L1');
		local TextEmitter is rightEm: TextEmitter(initial: 'R1');
		local Bar is bar: Bar(leftText: leftEm, rightText: rightEm);
		Assert:areEqualString(bar:leftText, 'L1');
		Assert:areEqualString(bar:rightText, 'R1');
		leftEm:emit(value: 'L2');
		rightEm:emit(value: 'R2');
		Assert:areEqualString(bar:leftText, 'L2');
		Assert:areEqualString(bar:rightText, 'R2');
	}

	Function is testEnumEmitterWidgets(){
		local EnumEmitter of TextStyle is styleEm: EnumEmitter(initial: TextStyle:BODY);
		local Label is lbl: Label(text: 'Hello', style: styleEm, useTextStyle: true);
		Assert:isTrue(lbl:style == TextStyle:BODY);
		styleEm:emit(value: TextStyle:H1);
		Assert:isTrue(lbl:style == TextStyle:H1);

		local EnumEmitter of StrokeStyle is strokeEm: EnumEmitter(initial: StrokeStyle:SINGLE);
		local Line is ln: Line(style: strokeEm);
		Assert:isTrue(ln:style == StrokeStyle:SINGLE);
		strokeEm:emit(value: StrokeStyle:DOTTED);
		Assert:isTrue(ln:style == StrokeStyle:DOTTED);

		local EnumEmitter of Axis is axisEm: EnumEmitter(initial: Axis:HORIZONTAL);
		local TabBar is tb: TabBar(axis: axisEm);
		Assert:isTrue(tb:axis == Axis:HORIZONTAL);
		axisEm:emit(value: Axis:VERTICAL);
		Assert:isTrue(tb:axis == Axis:VERTICAL);

		local EnumEmitter of TabEdge is edgeEm: EnumEmitter(initial: TabEdge:TOP);
		local TabContainer is tc: TabContainer(edge: edgeEm);
		Assert:isTrue(tc:edge == TabEdge:TOP);
		edgeEm:emit(value: TabEdge:BOTTOM);
		Assert:isTrue(tc:edge == TabEdge:BOTTOM);
	}
}
