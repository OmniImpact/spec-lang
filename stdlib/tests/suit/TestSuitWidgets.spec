#! specunit: suite

Class of SpecUnitTest is TestSuitWidgets{
	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'sys', as DateTime()],
		['base', 'sys', as Mem()],
		['base', 'struct', Array],
		['base', 'signal', [BoolEmitter, FloatEmitter]],
		['base', 'suit', [
			AccessibleRole, IVisible, ILayoutable, IThemeable, IAnimatable, IInteractive, IAccessible,
			SuitCanvas, InputEvent, KeyCode, KeyMod
		]],
		['base', 'fabric', [AnimKind, Color, ThemePreset, DrawContext, StrokeStyle]],
		['base', 'suit', [FocusNav, Theme]],
		['base', 'suit', 'layout', [Size, Rect, Constraints, Scale, Row, Column, Padding]],
		['base', 'scrap', [Button, Label, Dialog, Panel, Section, Accordion, Switch, Slider, SelectDropdown, TabBar, Checkbox, RadioButton, RadioGroup, ProgressBar, Spinner, Badge, TextCursor, TextInput, DecoratedTextInput, NumberInput, TextArea, Tooltip]]
	];

	replace [Str] is testGroup: ['stdlib', 'suit', 'widgets'];
	replace TestScope is testScope: TestScope:SURFACE;

	Function is testBasicWidgets(){
		local Int is clicks: 0;
		local Button is btn: (label: 'Apply', onClick: local Function(){ clicks: clicks + 1; });
		local Size is bsz: btn:measure(c: Constraints(minW: 0, maxW: 300, minH: 0, maxH: 100));
		Assert:isTrue(bsz:width > 20 && bsz:height > 10);
		btn:arrange(bounds: Rect(x: 10, y: 10, width: bsz:width, height: bsz:height));

		btn:onEvent(ev: InputEvent:PointerButton(button: 1, pressed: true, x: 15, y: 15));
		btn:onEvent(ev: InputEvent:PointerButton(button: 1, pressed: false, x: 15, y: 15));
		Assert:areEqualInt(1, clicks);

		local Boolean is swVal: false;
		local Switch is sw: (checked: false, onChange: local Function(Boolean is next){ swVal: next; });
		sw:measure(c: Constraints(minW: 0, maxW: 100, minH: 0, maxH: 100));
		sw:arrange(bounds: Rect(x: 0, y: 0, width: 40, height: 20));
		sw:onEvent(ev: InputEvent:PointerButton(button: 1, pressed: false, x: 10, y: 10));
		Assert:isTrue(swVal);
		Assert:isTrue(sw:checked);

		local Slider is sl: (minVal: 0.0, maxVal: 100.0, value: 25.0, step: 5.0);
		sl:setValue(next: 150.0);
		Assert:isTrue(sl:value == 100.0);
		sl:setValue(next: 32.0);
		Assert:isTrue(sl:value == 30.0);
	}

	Function is testWave2InputsAndFeedback(){
		local Boolean is cbVal: false;
		local Checkbox is cb: (label: 'Agree', checked: false, onChange: local Function(Boolean is next){ cbVal: next; });
		cb:arrange(bounds: Rect(x: 0, y: 0, width: 120, height: 24));
		cb:onEvent(ev: InputEvent:PointerButton(button: 1, pressed: false, x: 10, y: 12));
		Assert:isTrue(cbVal);
		Assert:isTrue(cb:checked);

		local Int is rgIdx: -1;
		local RadioGroup is rg: (options: Array(['A', 'B', 'C']), selectedIndex: 0, onSelect: local Function(Int is idx){ rgIdx: idx; });
		local Size is rgsz: rg:measure(c: Constraints(minW: 0, maxW: 200, minH: 0, maxH: 200));
		rg:arrange(bounds: Rect(x: 0, y: 0, width: rgsz:width, height: rgsz:height));
		local RadioButton is rb2: rg:buttons:get(index: 2);
		rg:onEvent(ev: InputEvent:PointerButton(button: 1, pressed: false, x: rb2:bounds:x + 5, y: rb2:bounds:y + 5));
		Assert:areEqualInt(2, rgIdx);
		Assert:isTrue(rb2:selected);
		Assert:isFalse(rg:buttons:get(index: 0):selected);

		local TextInput is ti: (text: 'hi', placeholder: 'type', clearable: true);
		ti:arrange(bounds: Rect(x: 0, y: 0, width: 180, height: 28));
		ti:onEvent(ev: InputEvent:PointerButton(button: 1, pressed: true, x: 20, y: 14));
		ti:onEvent(ev: InputEvent:PointerButton(button: 1, pressed: false, x: 20, y: 14));
		Assert:isTrue(ti:focused);
		ti:onEvent(ev: InputEvent:TextChar(codepoint: 33, mods: 0));
		Assert:areEqualString('hi!', ti:text);
		ti:onEvent(ev: InputEvent:Key(key: KeyCode:BACKSPACE, pressed: true, mods: 0));
		Assert:areEqualString('hi', ti:text);
		# Selection, Ctrl+A/C/V, Undo/Redo, Caret blink
		ti:onEvent(ev: InputEvent:Key(key: 97, pressed: true, mods: KeyMod:CTRL));
		Assert:isTrue(ti:hasSelection());
		ti:onEvent(ev: InputEvent:Key(key: 99, pressed: true, mods: KeyMod:CTRL));
		ti:onEvent(ev: InputEvent:Key(key: KeyCode:END, pressed: true, mods: 0));
		ti:onEvent(ev: InputEvent:Key(key: 118, pressed: true, mods: KeyMod:CTRL));
		Assert:areEqualString('hihi', ti:text);
		Assert:isTrue(ti:undo());
		Assert:areEqualString('hi', ti:text);
		Assert:isTrue(ti:redo());
		Assert:areEqualString('hihi', ti:text);
		ti:stepAnimations(nowMs: 100);
		ti:stepAnimations(nowMs: 700);
		Assert:isFalse(ti:caretVisible);

		local Int is decClicks: 0;
		local DecoratedTextInput is dti: (text: 'abc', onRightClick: local Function(){ decClicks: decClicks + 1; });
		dti:arrange(bounds: Rect(x: 0, y: 0, width: 160, height: 28));
		dti:onEvent(ev: InputEvent:PointerButton(button: 1, pressed: false, x: 150, y: 14));
		Assert:areEqualInt(1, decClicks);

		local NumberInput is ni: (value: 10.0, minVal: 0.0, maxVal: 20.0, step: 2.0);
		ni:arrange(bounds: Rect(x: 0, y: 0, width: 130, height: 28));
		ni:onEvent(ev: InputEvent:PointerButton(button: 1, pressed: false, x: ni:bounds:x + ni:bounds:width - 5, y: 14));
		Assert:isTrue(ni:value == 12.0);
		ni:onEvent(ev: InputEvent:PointerButton(button: 1, pressed: false, x: ni:bounds:x + 5, y: 14));
		Assert:isTrue(ni:value == 10.0);
		# Direct text entry into NumberInput
		ni:onEvent(ev: InputEvent:PointerButton(button: 1, pressed: false, x: ni:bounds:x + 65, y: 14));
		ni:onEvent(ev: InputEvent:Key(key: 97, pressed: true, mods: KeyMod:CTRL));
		ni:onEvent(ev: InputEvent:TextChar(codepoint: 49, mods: 0));
		ni:onEvent(ev: InputEvent:TextChar(codepoint: 56, mods: 0));
		ni:onEvent(ev: InputEvent:Key(key: KeyCode:ENTER, pressed: true, mods: 0));
		Assert:isTrue(ni:value == 18.0);

		local TextArea is ta: (text: 'A');
		ta:arrange(bounds: Rect(x: 0, y: 0, width: 200, height: 80));
		ta:onEvent(ev: InputEvent:PointerButton(button: 1, pressed: true, x: 10, y: 10));
		ta:onEvent(ev: InputEvent:PointerButton(button: 1, pressed: false, x: 10, y: 10));
		ta:onEvent(ev: InputEvent:Key(key: KeyCode:ENTER, pressed: true, mods: 0));
		ta:onEvent(ev: InputEvent:TextChar(codepoint: 66, mods: 0));
		Assert:areEqualString("A\nB", ta:text);
		# Shift+Left highlights selection in TextArea
		ta:onEvent(ev: InputEvent:Key(key: KeyCode:LEFT, pressed: true, mods: KeyMod:SHIFT));
		Assert:isTrue(ta:hasSelection());
		Assert:areEqualInt(2, ta:selStart());
		Assert:areEqualInt(3, ta:selEnd());
		ta:onEvent(ev: InputEvent:Key(key: KeyCode:RIGHT, pressed: true, mods: KeyMod:SHIFT));
		Assert:isFalse(ta:hasSelection());
		Assert:isTrue(ta:undo());
		Assert:areEqualString('A' . '':fromCharCode(code: 10), ta:text);

		local ProgressBar is pb: (value: 0.25, showPercent: true);
		pb:arrange(bounds: Rect(x: 0, y: 0, width: 160, height: 16));
		pb:setValue(next: 0.75);
		Assert:isTrue(pb:anim:offsetX:active);

		local Spinner is sp: (active: true, indeterminate: true);
		sp:arrange(bounds: Rect(x: 0, y: 0, width: 26, height: 26));
		Assert:isTrue(sp:stepAnimations(nowMs: 150));

		local Boolean is closedBadge: false;
		local Badge is bdg: (text: '42', closable: true, onClose: local Function(){ closedBadge: true; });
		local Size is bsz: bdg:measure(c: Constraints(minW: 0, maxW: 100, minH: 0, maxH: 50));
		Assert:isTrue(bsz:width > 10 && bsz:height > 10);
		bdg:arrange(bounds: Rect(x: 0, y: 0, width: bsz:width, height: bsz:height));
		bdg:onEvent(ev: InputEvent:PointerButton(button: 1, pressed: false, x: bsz:width - 4, y: bsz:height / 2));
		Assert:isTrue(closedBadge);

		local Button is tipTarget: (label: 'Tip');
		tipTarget:tooltip: 'Hello Tip';
		local Tooltip is tip: ();
		local Column is host: (children: Array([tipTarget, tip]));
		tip:setTarget(root: host);
		host:measure(c: Constraints(minW: 0, maxW: 200, minH: 0, maxH: 100));
		host:arrange(bounds: Rect(x: 0, y: 0, width: 200, height: 100));
		host:onEvent(ev: InputEvent:PointerMotion(x: tipTarget:bounds:x + 5, y: tipTarget:bounds:y + 5));
		Assert:areEqualString('Hello Tip', tip:activeText);

		local SuitCanvas is canvas: (width: 240, height: 140);
		local DrawContext is ctx: (canvas: canvas);
		cb:paint(ctx: ctx);
		rg:paint(ctx: ctx);
		ti:paint(ctx: ctx);
		ni:paint(ctx: ctx);
		ta:paint(ctx: ctx);
		pb:paint(ctx: ctx);
		sp:paint(ctx: ctx);
		bdg:paint(ctx: ctx);
		tip:paintOverlay(ctx: ctx);
		canvas:dispose();
	}

	Function is testTextCursorAndThemeTints(){
		local Theme is lightT: Theme:forPreset(preset: ThemePreset:LIGHT);
		local Theme is darkT: Theme:forPreset(preset: ThemePreset:DARK);
		Assert:isTrue(lightT:cursor:isWidthSet());
		Assert:isTrue(lightT:cursor:isColorSet());
		Assert:isTrue(lightT:tints:alert:baseColorA():red() > darkT:tints:alert:baseColorA():red());
		Assert:isTrue(lightT:tints:positive:baseColorA():green() > darkT:tints:positive:baseColorA():green());

		local TextCursor is cur: ();
		Assert:isFalse(cur:stepBlink(nowMs: 100, active: true));
		Assert:isTrue(cur:visibleBlink);
		cur:stepBlink(nowMs: 700, active: true);
		Assert:isFalse(cur:visibleBlink);
		cur:clearFocus();
		Assert:isFalse(cur:visibleBlink);

		# Single-line to multi-line focus transfer clears single-line cursor
		local TextInput is ti: (text: 'one');
		local TextArea is ta: (text: 'two');
		local Column is form: (gapPt: 4.0, children: Array([ti, ta]));
		form:measure(c: Constraints(minW: 0, maxW: 300, minH: 0, maxH: 300));
		form:arrange(bounds: Rect(x: 0, y: 0, width: 300, height: 300));

		FocusNav:shared:syncClick(root: form, x: ti:bounds:x + 10, y: ti:bounds:y + 10);
		Assert:isTrue(ti:focused);
		Assert:isFalse(ta:focused);

		FocusNav:shared:syncClick(root: form, x: ta:bounds:x + 10, y: ta:bounds:y + 10);
		Assert:isFalse(ti:focused);
		Assert:isFalse(ti:caret:visibleBlink);
		Assert:isTrue(ta:focused);
		Assert:isTrue(ta:caret:visibleBlink);

		local Badge is alertBadge: (text: '99+', tint: 'alert');
		alertBadge:measure(c: Constraints(minW: 0, maxW: 120, minH: 0, maxH: 40));
		alertBadge:arrange(bounds: Rect(x: 0, y: 0, width: 40, height: 22));
		local SuitCanvas is canvas: (width: 60, height: 40);
		local DrawContext is ctx: (canvas: canvas);
		alertBadge:paint(ctx: ctx);

		# Verify TextCursor respects StrokeStyle:DOUBLE and optional secondaryColor
		local Theme is curTheme: ();
		curTheme:cursor:style: StrokeStyle:DOUBLE;
		curTheme:cursor:hasStyle: true;
		curTheme:cursor:lineColor: Color(r: 255, g: 0, b: 0);
		curTheme:cursor:hasColor: true;
		curTheme:cursor:secondaryColor: Color(r: 0, g: 0, b: 255);
		curTheme:cursor:hasSecondaryColor: true;
		Assert:areEqualInt(3, cur:widthPx(theme: curTheme, scaleFactor: 1.0));
		canvas:clear(color: 0);
		cur:resetBlink();
		cur:paintAt(ctx: ctx, x: 10, y: 5, h: 12, theme: curTheme, scaleFactor: 1.0);
		local Int is pAddr: canvas:pixelsAddr();
		Assert:areEqualInt(Color(r: 255, g: 0, b: 0):toArgb(), Mem:loadI32(ptr: pAddr, byteOffset: (10 * 60 + 10) * 4));
		Assert:areEqualInt(0, Mem:loadI32(ptr: pAddr, byteOffset: (10 * 60 + 11) * 4));
		Assert:areEqualInt(Color(r: 0, g: 0, b: 255):toArgb(), Mem:loadI32(ptr: pAddr, byteOffset: (10 * 60 + 12) * 4));
		canvas:dispose();
	}

	Function is testFocusNavPriorityAndKeyboardWidgets(){
		local Button is b1: (label: 'First');
		local Slider is sl: (minVal: 0.0, maxVal: 100.0, value: 50.0, step: 10.0);
		local SelectDropdown is dd: (options: Array(['One', 'Two']));
		local TabBar is tb: (tabs: Array(['A', 'B', 'C']), selectedIndex: 0);
		b1:focusPriority: -1;
		tb:focusPriority: 10;
		local Column is root: (gapPt: 4.0, children: Array([b1, sl, dd, tb]));
		root:measure(c: Constraints(minW: 0, maxW: 300, minH: 0, maxH: 300));
		root:arrange(bounds: Rect(x: 0, y: 0, width: 300, height: 300));

		# Priority order: tb (10) -> sl (0) -> dd (0) -> b1 (-1)
		Assert:isTrue(FocusNav:shared:stepTab(root: root, reverse: false));
		Assert:isTrue(tb:isFocused());
		Assert:isTrue(tb:onEvent(ev: InputEvent:Key(key: KeyCode:RIGHT, pressed: true, mods: 0)));
		Assert:areEqualInt(1, tb:selectedIndex);

		Assert:isTrue(FocusNav:shared:stepTab(root: root, reverse: false));
		Assert:isTrue(sl:isFocused());
		Assert:isFalse(tb:isFocused());
		Assert:isTrue(sl:onEvent(ev: InputEvent:Key(key: KeyCode:RIGHT, pressed: true, mods: 0)));
		Assert:isTrue(sl:value > 59.9 && sl:value < 60.1);

		Assert:isTrue(FocusNav:shared:stepTab(root: root, reverse: false));
		Assert:isTrue(dd:isFocused());
		Assert:isTrue(dd:onEvent(ev: InputEvent:Key(key: KeyCode:SPACE, pressed: true, mods: 0)));
		Assert:isTrue(dd:isOpen);
		dd:close();

		Assert:isTrue(FocusNav:shared:stepTab(root: root, reverse: false));
		Assert:isTrue(b1:isFocused());

		# Reverse wrap back to dd
		Assert:isTrue(FocusNav:shared:stepTab(root: root, reverse: true));
		Assert:isTrue(dd:isFocused());

		# Click sync clears focus on empty background
		Assert:isTrue(FocusNav:shared:syncClick(root: root, x: 295, y: 295));
		Assert:isFalse(dd:isFocused());
	}

	Function is testWidgetCapabilityInterfaces(){
		local Button is btn: (label: 'Save');
		local Label is lbl: (text: 'Status');
		local Checkbox is cb: (label: 'Auto-save');
		local TextInput is inp: (placeholder: 'Search...');

		# IVisible
		local IVisible is visBtn: btn;
		Assert:isTrue(visBtn:isVisible());
		visBtn:setVisible(next: false);
		Assert:isFalse(visBtn:isVisible());
		visBtn:setVisible(next: true);
		Assert:isTrue(visBtn:isVisible());

		# ILayoutable
		local ILayoutable is layBtn: btn;
		local Size is sz: layBtn:measure(c: Constraints(minW: 0, maxW: 300, minH: 0, maxH: 100));
		Assert:isTrue(sz:width > 0 && sz:height > 0);
		layBtn:arrange(bounds: Rect(x: 4, y: 8, width: sz:width, height: sz:height));
		Assert:areEqualInt(4, layBtn:getBounds():x);
		Assert:areEqualInt(sz:width, layBtn:getDesiredSize():width);

		# IThemeable (on both Node widgets and non-Node Dialog)
		local IThemeable is thBtn: btn;
		local Theme is dark: Theme:forPreset(preset: ThemePreset:DARK);
		thBtn:applyTheme(theme: dark);
		thBtn:setScale(scale: Scale(factor: 1.5));
		local Dialog is dlg: (title: 'Confirm');
		local IThemeable is thDlg: dlg;
		thDlg:applyTheme(theme: dark);
		thDlg:setScale(scale: Scale(factor: 1.5));
		Assert:isTrue(dlg:scale:factor == 1.5);
		dlg:dispose();

		# IAnimatable
		local IAnimatable is animBtn: btn;
		animBtn:animateChannel(kind: AnimKind:OPACITY, target: 0.5, durationMs: 100);
		Assert:isTrue(animBtn:stepAnimations(nowMs: 10) || !animBtn:stepAnimations(nowMs: 100000));

		# IInteractive (including enabled & pointerTransparent)
		local IInteractive is intBtn: btn;
		Assert:isTrue(intBtn:hitTest(x: 8, y: 12));
		Assert:isFalse(intBtn:hitTest(x: 500, y: 500));
		Assert:isTrue(intBtn:isEnabled());
		intBtn:setEnabled(next: false);
		Assert:isFalse(intBtn:isEnabled());
		intBtn:setEnabled(next: true);
		Assert:isFalse(intBtn:isPointerTransparent());
		intBtn:setPointerTransparent(next: true);
		Assert:isTrue(intBtn:isPointerTransparent());
		intBtn:setPointerTransparent(next: false);

		# IAccessible (semantic roles, labels, tooltip, focusPriority)
		local IAccessible is accBtn: btn;
		local IAccessible is accLbl: lbl;
		local IAccessible is accCb: cb;
		local IAccessible is accInp: inp;
		Assert:isTrue(accBtn:accessibleRole() == AccessibleRole:BUTTON);
		Assert:areEqualString('Save', accBtn:accessibleLabel());
		accBtn:setTooltip(text: 'Save file');
		Assert:areEqualString('Save file', accBtn:getTooltip());
		accBtn:setFocusPriority(priority: 5);
		Assert:areEqualInt(5, accBtn:getFocusPriority());
		Assert:isTrue(accLbl:accessibleRole() == AccessibleRole:LABEL);
		Assert:areEqualString('Status', accLbl:accessibleLabel());
		Assert:isTrue(accCb:accessibleRole() == AccessibleRole:CHECKBOX);
		Assert:areEqualString('Auto-save', accCb:accessibleLabel());
		Assert:isTrue(accInp:accessibleRole() == AccessibleRole:TEXT_INPUT);
		Assert:areEqualString('Search...', accInp:accessibleLabel());
	}

	Function is testContainerDisablePropagationRolesAndReactiveInit(){
		local BoolEmitter is visEm: (initial: true);
		local BoolEmitter is enEm: (initial: true);
		local FloatEmitter is marEm: (initial: 6.0);
		local Int is clicks: 0;
		local Button is childBtn: (label: 'Go', onClick: local Function(){ clicks: clicks + 1; });
		local Row is row: (children: Array([childBtn]), visible: visEm, enabled: enEm, marginPt: marEm);
		local Panel is pnl: (child: row);
		local Section is sec: (title: 'General');
		local Accordion is acc: (title: 'Advanced');
		local Padding is pad: (child: Label(text: 'Hi'), all: 4.0, visible: visEm);

		# Container roles and title labels
		Assert:isTrue(pnl:accessibleRole() == AccessibleRole:CONTAINER);
		Assert:isTrue(row:accessibleRole() == AccessibleRole:CONTAINER);
		Assert:isTrue(pad:accessibleRole() == AccessibleRole:CONTAINER);
		Assert:isTrue(sec:accessibleRole() == AccessibleRole:CONTAINER);
		Assert:areEqualString('General', sec:accessibleLabel());
		Assert:isTrue(acc:accessibleRole() == AccessibleRole:CONTAINER);
		Assert:areEqualString('Advanced', acc:accessibleLabel());

		# Reactive margin and visibility on layout containers
		local Size is sz1: row:measure(c: Constraints(minW: 0, maxW: 300, minH: 0, maxH: 100));
		row:arrange(bounds: Rect(x: 0, y: 0, width: sz1:width, height: sz1:height));
		Assert:areEqualInt(6, row:getBounds():x);
		marEm:emit(value: 12.0);
		local Size is sz2: row:measure(c: Constraints(minW: 0, maxW: 300, minH: 0, maxH: 100));
		row:arrange(bounds: Rect(x: 0, y: 0, width: sz2:width, height: sz2:height));
		Assert:areEqualInt(12, row:getBounds():x);

		# Subtree disable propagation: clears child focus, blocks Tab and clicks
		childBtn:setFocused(next: true);
		Assert:isTrue(childBtn:isFocused());
		enEm:emit(value: false);
		Assert:isFalse(row:isEnabled());
		Assert:isFalse(childBtn:isFocused());
		Assert:isFalse(FocusNav:shared:stepTab(root: pnl, reverse: false));
		Assert:isFalse(pnl:onEvent(ev: InputEvent:PointerButton(
			button: 1, pressed: true, x: childBtn:bounds:x + 4, y: childBtn:bounds:y + 4
		)));
		Assert:areEqualInt(0, clicks);

		# Re-enabling restores focusability
		enEm:emit(value: true);
		Assert:isTrue(FocusNav:shared:stepTab(root: pnl, reverse: false));
		Assert:isTrue(childBtn:isFocused());

		# Reactive visibility hides container and cleans up on dispose
		visEm:emit(value: false);
		Assert:isFalse(row:isVisible());
		Assert:isFalse(pad:isVisible());
		pnl:dispose();
		pad:dispose();
	}

}

Class of SpecUnitTest is TestSuitWidgetsOverlays{
	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'sys', as DateTime()],
		['base', 'sys', as Mem()],
		['base', 'struct', Array],
		['base', 'suit', [SuitCanvas, InputEvent, KeyCode]],
		['base', 'signal', TextEmitter],
		['base', 'fabric', [Color, ThemePreset, DrawContext]],
		['base', 'suit', Theme],
		['base', 'suit', 'layout', [Node, Size, Rect, Constraints, Column, Row, Padding, Center, Grid, FlowH, FlowV, ZStack, NavRoute, NavStack, GridFlexPanel, GridFlexH, GridFlexV]],
		['base', 'scrap', [Accordion, Panel, Label, Button, ScrollView, SelectDropdown, ColorDropdown, Dialog, DialogButton, MenuDropdown, MenuBar, MenuContext, MenuEntry, MenuEntryKind, Bar, TabEdge, TabBar, TabContainer, TabToolbar, TabToolbarContainer, TabToolbarGroup, Section, SectionH, SectionV, Tooltip]],
		['base', 'wardrobe', MaterialEditor]
	];

	replace [Str] is testGroup: ['stdlib', 'suit', 'widgets'];
	replace TestScope is testScope: TestScope:STRUCTURE;

	Function is testScrollViewEndCapsAndJumpOverrides(){
		local Array of Node is contentItems: Array();
		local Int is i: 0;
		while { i < 20 } {
			contentItems:add(item: Label(text: "Row {{i}}"));
			i: i + 1;
		}
		local Column is content: (children: contentItems);
		local ScrollView is sv: (child: content, smoothScroll: false, showEndCaps: true, showJumpButtons: true, stepPx: 30);
		sv:measure(c: Constraints(minW: 0, maxW: 200, minH: 0, maxH: 120));
		sv:arrange(bounds: Rect(x: 0, y: 0, width: 200, height: 120));
		Assert:areEqualInt(0, sv:scrollY);

		sv:scrollToEnd();
		Assert:isTrue(sv:scrollY > 0);
		sv:scrollToStart();
		Assert:areEqualInt(0, sv:scrollY);

		local Int is customCalls: 0;
		sv:setEndAction(action: local Function(){ customCalls: customCalls + 1; });
		# Click bottom jump-to-end button (above bottom end-cap)
		sv:onEvent(ev: InputEvent:PointerButton(button: 1, pressed: true, x: 193, y: 120 - 14 - 7));
		Assert:areEqualInt(1, customCalls);

		# Nested ScrollView captures scroll until edge, then propagates to parent
		local Array of Node is innerItems: Array();
		local Int is ii: 0;
		while { ii < 15 } {
			innerItems:add(item: Label(text: "Inner {{ii}}"));
			ii: ii + 1;
		}
		local Column is innerCol: (children: innerItems);
		local ScrollView is innerSv: (child: innerCol, smoothScroll: false, stepPx: 30);
		local Array of Node is outerItems: Array([Panel(child: innerSv, heightPt: 80.0)]);
		local Int is oi: 0;
		while { oi < 20 } {
			outerItems:add(item: Label(text: "Outer {{oi}}"));
			oi: oi + 1;
		}
		local Column is outerCol: (children: outerItems);
		local ScrollView is outerSv: (child: outerCol, smoothScroll: false, stepPx: 30);
		outerSv:measure(c: Constraints(minW: 0, maxW: 220, minH: 0, maxH: 140));
		outerSv:arrange(bounds: Rect(x: 0, y: 0, width: 220, height: 140));
		outerSv:onEvent(ev: InputEvent:PointerMotion(x: 50, y: 30));
		# Scroll down: inner captures first while outer stays at 0
		innerSv:stickyNowMsOverride: 1000;
		Assert:isTrue(outerSv:onEvent(ev: InputEvent:PointerAxis(axis: 0, delta: 1, precise: false)));
		Assert:isTrue(innerSv:scrollY > 0);
		Assert:areEqualInt(0, outerSv:scrollY);
		# Jump inner to bottom edge, advance past 750ms sticky delay, then scroll down: propagates to outer
		innerSv:scrollToEnd();
		innerSv:stickyNowMsOverride: 1800;
		Assert:isTrue(outerSv:onEvent(ev: InputEvent:PointerAxis(axis: 0, delta: 1, precise: false)));
		Assert:isTrue(outerSv:scrollY > 0);
	}

	Function is testUnifiedDropdowns(){
		local Int is picked: -1;
		local SelectDropdown is dd: (
			options: Array(['Light', 'Dark', 'Marble']),
			selectedIndex: 0,
			onSelect: local Function(Int is idx){ picked: idx; }
		);
		dd:measure(c: Constraints(minW: 0, maxW: 300, minH: 0, maxH: 100));
		dd:arrange(bounds: Rect(x: 10, y: 10, width: 140, height: 28));
		Assert:isFalse(dd:isOpen);

		# Open via click
		dd:onEvent(ev: InputEvent:PointerButton(button: 1, pressed: false, x: 20, y: 20));
		Assert:isTrue(dd:isOpen);

		# Escape closes
		dd:onOverlayEvent(ev: InputEvent:Key(key: KeyCode:ESC, pressed: true, mods: 0));
		Assert:isFalse(dd:isOpen);

		# Open again and select index 2 ('Marble')
		dd:open();
		# Motion inside popup and scroll while open are consumed by overlay
		Assert:isTrue(dd:onOverlayEvent(ev: InputEvent:PointerMotion(x: dd:popupBounds:x + 10, y: dd:popupBounds:y + 10)));
		Assert:isTrue(dd:onOverlayEvent(ev: InputEvent:PointerAxis(axis: 0, delta: 1, precise: false)));
		dd:onOverlayEvent(ev: InputEvent:PointerButton(button: 1, pressed: false, x: 30, y: dd:popupBounds:y + 2 + 16 * 2 + 4));
		Assert:areEqualInt(2, picked);
		Assert:isFalse(dd:isOpen);

		# Outside press closes dropdown and suppresses the subsequent release
		dd:open();
		Assert:isTrue(dd:onOverlayEvent(ev: InputEvent:PointerButton(button: 1, pressed: true, x: 350, y: 350)));
		Assert:isFalse(dd:isOpen);
		Assert:isTrue(dd:onOverlayEvent(ev: InputEvent:PointerButton(button: 1, pressed: false, x: 350, y: 350)));
		Assert:isFalse(dd:onOverlayEvent(ev: InputEvent:PointerButton(button: 1, pressed: false, x: 350, y: 350)));

		local ColorDropdown is cd: (color: Color(r: 10, g: 20, b: 30));
		cd:arrange(bounds: Rect(x: 10, y: 50, width: 120, height: 28));
		cd:open();
		Assert:isTrue(cd:isOpen);
		local MenuDropdown is md: (title: 'File', items: Array(['Open', 'Save']));
		md:arrange(bounds: Rect(x: 10, y: 90, width: 80, height: 28));
		md:open();
		Assert:isTrue(md:isOpen);
	}

	Function is testTabBarAndTabContainerEdges(){
		local Int is switched: -1;
		local TabContainer is tc: (
			titles: Array(['Layout', 'Fills', 'Effects']),
			pages: Array([Label(text: 'Page 0'), Label(text: 'Page 1'), Label(text: 'Page 2')]),
			edge: TabEdge:TOP,
			onTabChange: local Function(Int is idx){ switched: idx; }
		);
		local Size is sz: tc:measure(c: Constraints(minW: 0, maxW: 400, minH: 0, maxH: 300));
		Assert:isTrue(sz:width > 0 && sz:height > 0);
		tc:arrange(bounds: Rect(x: 0, y: 0, width: 400, height: 300));

		tc:selectTab(idx: 1);
		Assert:areEqualInt(1, switched);
		Assert:areEqualInt(1, tc:tabBar:selectedIndex);

		# Smoke-paint all 4 edges (TOP, BOTTOM, LEFT, RIGHT)
		local SuitCanvas is canvas: (width: 400, height: 300);
		local DrawContext is ctx: (canvas: canvas);
		canvas:clear(color: Color(r: 255, g: 255, b: 255, a: 255):toArgb());
		tc:setEdge(edge: TabEdge:TOP);
		tc:measure(c: Constraints(minW: 400, maxW: 400, minH: 300, maxH: 300));
		tc:arrange(bounds: Rect(x: 0, y: 0, width: 400, height: 300));
		tc:paint(ctx: ctx);
		local Rect is selR: tc:tabBar:selectedTabRect();
		local Int is pPtr: canvas:pixelsAddr();
		if { pPtr != 0 && selR:width > 4 } then {
			local Int is c0: Mem:loadI32(ptr: pPtr, byteOffset: (selR:y * 400 + selR:x) * 4);
			local Int is c1: Mem:loadI32(ptr: pPtr, byteOffset: (selR:y * 400 + (selR:x + selR:width - 1)) * 4);
			local Int is cIn: Mem:loadI32(ptr: pPtr, byteOffset: ((selR:y + 4) * 400 + (selR:x + 4)) * 4);
			Assert:areEqualInt(0, if({ ((c0 >> 16) & 255) < 160 }, { c0 - cIn }, { 0 }));
			Assert:areEqualInt(0, if({ ((c1 >> 16) & 255) < 160 }, { c1 }, { 0 }));
		}
		tc:setEdge(edge: TabEdge:BOTTOM);
		tc:arrange(bounds: Rect(x: 0, y: 0, width: 400, height: 300));
		tc:paint(ctx: ctx);
		tc:setEdge(edge: TabEdge:LEFT);
		tc:arrange(bounds: Rect(x: 0, y: 0, width: 400, height: 300));
		tc:paint(ctx: ctx);
		tc:setEdge(edge: TabEdge:RIGHT);
		tc:arrange(bounds: Rect(x: 0, y: 0, width: 400, height: 300));
		tc:paint(ctx: ctx);
		canvas:dispose();
	}

	Function is testTabToolbarContainersAndLayout(){
		local TabBar is normalBar: (tabs: Array(['Toolbox']));
		local TabBar is compactBar: (tabs: Array(['Toolbox']), compact: true);
		local Size is normalSz: normalBar:measure(c: Constraints(minW: 0, maxW: 300, minH: 0, maxH: 100));
		local Size is compactSz: compactBar:measure(c: Constraints(minW: 0, maxW: 300, minH: 0, maxH: 100));
		Assert:isTrue(compactSz:height < normalSz:height);

		local String is savedJson: '';
		local TabToolbarGroup is grp: (
			onLayoutChange: local Function(String is layoutJson){
				savedJson: layoutJson;
			}
		);
		local TabToolbarContainer is c1: (containerId: 'left_top');
		local TabToolbarContainer is c2: (containerId: 'left_bottom');
		grp:registerContainer(container: c1);
		grp:registerContainer(container: c2);
		grp:registerToolbar(toolbar: TabToolbar(id: 'toolbox', title: 'Toolbox', content: Label(text: 'T'), defaultContainerId: 'left_top'));
		grp:registerToolbar(toolbar: TabToolbar(id: 'layers', title: 'Layers', content: Label(text: 'L'), defaultContainerId: 'left_top'));
		grp:registerToolbar(toolbar: TabToolbar(id: 'palette', title: 'Palette', content: Label(text: 'P'), defaultContainerId: 'left_bottom'));
		grp:resetToDefaults();

		Assert:areEqualInt(2, c1:toolbarCount());
		Assert:areEqualInt(1, c2:toolbarCount());
		Assert:isTrue(c1:visibleSignal:current());
		Assert:isTrue(c2:visibleSignal:current());

		grp:moveToolbar(toolbarId: 'palette', targetContainerId: 'left_top', targetIndex: 1);
		Assert:areEqualInt(3, c1:toolbarCount());
		Assert:areEqualInt(0, c2:toolbarCount());
		Assert:areEqualString('palette', c1:toolbarAt(index: 1):id);
		Assert:areEqualString('palette', c1:selectedToolbarId());
		Assert:isFalse(c2:visibleSignal:current());
		Assert:isTrue(savedJson != '');

		local Size is emptySz: c2:measure(c: Constraints(minW: 0, maxW: 240, minH: 0, maxH: 200));
		Assert:areEqualInt(0, emptySz:height);

		c2:setDragSlotActive(active: true);
		Assert:isTrue(c2:visibleSignal:current());
		local Size is dropSz: c2:measure(c: Constraints(minW: 0, maxW: 240, minH: 0, maxH: 200));
		Assert:isTrue(dropSz:height > 0);
		c2:setDragSlotActive(active: false);
		Assert:isFalse(c2:visibleSignal:current());

		# Verify layout restore on a fresh group
		local TabToolbarGroup is grp2: ();
		local TabToolbarContainer is r1: (containerId: 'left_top');
		local TabToolbarContainer is r2: (containerId: 'left_bottom');
		grp2:registerContainer(container: r1);
		grp2:registerContainer(container: r2);
		grp2:registerToolbar(toolbar: TabToolbar(id: 'toolbox', title: 'Toolbox', content: Label(text: 'T'), defaultContainerId: 'left_top'));
		grp2:registerToolbar(toolbar: TabToolbar(id: 'layers', title: 'Layers', content: Label(text: 'L'), defaultContainerId: 'left_top'));
		grp2:registerToolbar(toolbar: TabToolbar(id: 'palette', title: 'Palette', content: Label(text: 'P'), defaultContainerId: 'left_bottom'));
		grp2:applyLayoutJson(jsonStr: savedJson);

		Assert:areEqualInt(3, r1:toolbarCount());
		Assert:areEqualInt(0, r2:toolbarCount());
		Assert:areEqualString('toolbox', r1:toolbarAt(index: 0):id);
		Assert:areEqualString('palette', r1:toolbarAt(index: 1):id);
		Assert:areEqualString('layers', r1:toolbarAt(index: 2):id);
		Assert:areEqualString('palette', r1:selectedToolbarId());

		# Smoke-paint populated and drag-slot states
		local SuitCanvas is canvas: (width: 240, height: 200);
		local DrawContext is ctx: (canvas: canvas);
		r1:measure(c: Constraints(minW: 240, maxW: 240, minH: 200, maxH: 200));
		r1:arrange(bounds: Rect(x: 0, y: 0, width: 240, height: 200));
		r1:paint(ctx: ctx);
		r2:setDragSlotActive(active: true);
		r2:measure(c: Constraints(minW: 240, maxW: 240, minH: 0, maxH: 200));
		r2:arrange(bounds: Rect(x: 0, y: 0, width: 240, height: 32));
		r2:paint(ctx: ctx);
		canvas:dispose();
	}

	Function is testSegmentedSectionSharedEdges(){
		local Int is picked: -1;
		local SectionV is sv: (
			segmented: true,
			options: Array(['One', 'Two', 'Three']),
			selectedIndex: 0,
			onSelect: local Function(Int is idx){ picked: idx; }
		);
		Assert:areEqualInt(3, sv:segmentItems:length());
		Assert:isTrue(sv:segmentItems:get(index: 0):flatCorners);
		Assert:isFalse(sv:segmentItems:get(index: 0):drawBottom);
		Assert:isFalse(sv:segmentItems:get(index: 0):dividerTop);
		Assert:isTrue(sv:segmentItems:get(index: 1):dividerTop);
		Assert:isFalse(sv:segmentItems:get(index: 1):drawBottom);
		Assert:isTrue(sv:segmentItems:get(index: 2):drawBottom);

		local SectionH is sh: (
			segmented: true,
			options: Array(['A', 'B']),
			selectedIndex: 1
		);
		Assert:isFalse(sh:segmentItems:get(index: 0):drawRight);
		Assert:isFalse(sh:segmentItems:get(index: 0):dividerLeft);
		Assert:isTrue(sh:segmentItems:get(index: 1):dividerLeft);
		Assert:isTrue(sh:segmentItems:get(index: 1):drawRight);
		Assert:isTrue(sh:segmentItems:get(index: 1):selected);

		local Size is ssz: sv:measure(c: Constraints(minW: 0, maxW: 200, minH: 0, maxH: 300));
		sv:arrange(bounds: Rect(x: 0, y: 0, width: 200, height: ssz:height));
		local Button is b1: sv:segmentItems:get(index: 1);
		sv:onEvent(ev: InputEvent:PointerButton(button: 1, pressed: true, x: b1:bounds:x + 5, y: b1:bounds:y + 5));
		sv:onEvent(ev: InputEvent:PointerButton(button: 1, pressed: false, x: b1:bounds:x + 5, y: b1:bounds:y + 5));
		Assert:areEqualInt(1, picked);
		Assert:isTrue(b1:selected);
		Assert:isFalse(sv:segmentItems:get(index: 0):selected);
	}

	Function is testTabBarOverflowScrollAndMenu(){
		local Int is picked: -1;
		local TabBar is bar: (
			tabs: Array(['Background', 'Foreground', 'Surface', 'Panel', 'Groove', 'Button', 'Layer', 'Numbers', 'Effects']),
			selectedIndex: 0,
			onSelect: local Function(Int is idx){ picked: idx; }
		);
		bar:attachedToSurface: true;
		local Size is msz: bar:measure(c: Constraints(minW: 0, maxW: 260, minH: 0, maxH: 100));
		bar:arrange(bounds: Rect(x: 0, y: 0, width: 260, height: msz:height));

		Assert:isTrue(bar:overflowing);
		Assert:areEqualInt(0, bar:leftBtnRect:x);
		Assert:areEqualInt(bar:rightBtnRect:x, bar:menuBtnRect:x + bar:menuBtnRect:width);
		Assert:areEqualInt(260, bar:rightBtnRect:x + bar:rightBtnRect:width);
		Assert:isTrue(bar:stripRect:x == bar:leftBtnRect:x + bar:leftBtnRect:width);
		Assert:isTrue(bar:stripRect:x + bar:stripRect:width == bar:menuBtnRect:x);

		# Scroll right via right scroll button
		bar:onEvent(ev: InputEvent:PointerButton(button: 1, pressed: false, x: bar:rightBtnRect:x + 4, y: bar:rightBtnRect:y + 4));
		Assert:isTrue(bar:scrollOffset > 0);

		# Scroll left via left scroll button
		local Int is prevScroll: bar:scrollOffset;
		bar:onEvent(ev: InputEvent:PointerButton(button: 1, pressed: false, x: bar:leftBtnRect:x + 4, y: bar:leftBtnRect:y + 4));
		Assert:isTrue(bar:scrollOffset < prevScroll);

		# Open off-screen tabs menu via down-arrow button (second from right end)
		bar:onEvent(ev: InputEvent:PointerButton(button: 1, pressed: false, x: bar:menuBtnRect:x + 4, y: bar:menuBtnRect:y + 4));
		Assert:isTrue(bar:menuOpen);

		# Select the first off-screen tab in the popup menu
		bar:onOverlayEvent(ev: InputEvent:PointerButton(button: 1, pressed: false, x: bar:menuPopupRect:x + 10, y: bar:menuPopupRect:y + 10));
		Assert:isFalse(bar:menuOpen);
		Assert:isTrue(picked > 0);
		Assert:areEqualInt(picked, bar:selectedIndex);

		# Smoke paint with and without overflow menu
		local SuitCanvas is canvas: (width: 260, height: 120);
		local DrawContext is ctx: (canvas: canvas);
		bar:paint(ctx: ctx);
		bar:paintOverlay(ctx: ctx);
		canvas:dispose();
	}

	Function is testMenuBarWithSubmenus(){
		local String is picked: '';
		local MenuBar is mb: (useOsMenuBar: false, menus: Array([
			MenuEntry(label: 'View', children: Array([
				MenuEntry(label: 'Theme', children: Array([
					MenuEntry(label: 'Light', checked: true, onSelect: local Function(){ picked: 'Light'; }),
					MenuEntry(label: 'Dark', onSelect: local Function(){ picked: 'Dark'; })
				]))
			])),
			MenuEntry(label: 'Help', children: Array([
				MenuEntry(label: 'About', onSelect: local Function(){ picked: 'About'; })
			]))
		]));
		local Size is msz: mb:measure(c: Constraints(minW: 0, maxW: 600, minH: 0, maxH: 50));
		mb:arrange(bounds: Rect(x: 0, y: 0, width: 600, height: msz:height));

		# Open View menu
		mb:onEvent(ev: InputEvent:PointerButton(button: 1, pressed: false, x: 14, y: 10));
		Assert:areEqualInt(0, mb:openIndex);
		mb:onOverlayEvent(ev: InputEvent:PointerMotion(x: mb:popup1Rect:x + 12, y: mb:popup1Rect:y + 10));
		Assert:areEqualInt(0, mb:openSubIndex);
		Assert:isTrue(mb:popup2Rect:width > 0);
		Assert:areEqualInt(mb:popup1Rect:y, mb:popup2Rect:y);

		# Click Dark in submenu (index 1)
		mb:onOverlayEvent(ev: InputEvent:PointerButton(button: 1, pressed: false, x: mb:popup2Rect:x + 12, y: mb:popup2Rect:y + (mb:popup2Rect:height / 2) + 4));
		Assert:areEqualString('Dark', picked);
		Assert:areEqualInt(-1, mb:openIndex);

		local SuitCanvas is canvas: (width: 400, height: 200);
		local DrawContext is ctx: (canvas: canvas);
		mb:paint(ctx: ctx);
		mb:paintOverlay(ctx: ctx);

		# Test compact MenuBar with TOGGLE, RADIO, SEPARATOR, overflow, and trailing widget
		local Int is trailClicks: 0;
		local Boolean is _togHit: false;
		local MenuBar is ovMb: (
			menus: Array([
				MenuEntry(label: 'File', children: Array([
					MenuEntry(label: 'Toggle', kind: MenuEntryKind:TOGGLE, checked: true, onSelect: local Function(){ _togHit: true; }),
					MenuEntry(kind: MenuEntryKind:SEPARATOR),
					MenuEntry(label: 'Radio', kind: MenuEntryKind:RADIO, checked: true)
				])),
				MenuEntry(label: 'Edit', children: Array([MenuEntry(label: 'Undo')])),
				MenuEntry(label: 'View', children: Array([MenuEntry(label: 'Zoom')])),
				MenuEntry(label: 'Tools', children: Array([MenuEntry(label: 'Build')])),
				MenuEntry(label: 'Window', children: Array([MenuEntry(label: 'Close')]))
			]),
			trailing: Array([Button(label: 'Go', compact: true, onClick: local Function(){ trailClicks: trailClicks + 1; })])
		);
		ovMb:measure(c: Constraints(minW: 0, maxW: 120, minH: 0, maxH: 50));
		ovMb:arrange(bounds: Rect(x: 0, y: 0, width: 120, height: 26));
		Assert:isTrue(ovMb:overflowBtnRect:width > 0);
		# Click overflow button
		ovMb:onEvent(ev: InputEvent:PointerButton(button: 1, pressed: false, x: ovMb:overflowBtnRect:x + 4, y: 12));
		Assert:isTrue(ovMb:overflowOpen);
		ovMb:paint(ctx: ctx);
		ovMb:paintOverlay(ctx: ctx);
		# Click trailing Go button
		ovMb:onEvent(ev: InputEvent:PointerButton(button: 1, pressed: true, x: 108, y: 12));
		ovMb:onEvent(ev: InputEvent:PointerButton(button: 1, pressed: false, x: 108, y: 12));
		Assert:areEqualInt(1, trailClicks);

		# Standalone Bar with embedded widget
		local Int is barClicks: 0;
		local Bar is bar: (
			leftWidgets: Array([Button(label: 'Run', compact: true, onClick: local Function(){ barClicks: barClicks + 1; })]),
			centerText: 'Center',
			rightText: 'Right'
		);
		local Size is barsz: bar:measure(c: Constraints(minW: 0, maxW: 300, minH: 0, maxH: 50));
		bar:arrange(bounds: Rect(x: 0, y: 0, width: 300, height: barsz:height));
		bar:onEvent(ev: InputEvent:PointerButton(button: 1, pressed: true, x: 14, y: barsz:height / 2));
		bar:onEvent(ev: InputEvent:PointerButton(button: 1, pressed: false, x: 14, y: barsz:height / 2));
		Assert:areEqualInt(1, barClicks);
		bar:paint(ctx: ctx);
		canvas:dispose();
	}

	Function is testThemeBuilderAndScrollViewLayout(){
		local Theme is theme: ();
		local MaterialEditor is med: (material: theme:background, anchorChoices: Array([theme:background, theme:panel]));
		local TabContainer is tc: (titles: Array(['Background', 'Panel']), pages: Array([med, Label(text: 'P')]));
		local Column is page: (gapPt: 10.0);
		page:setPaddingPt(all: 12.0);
		page:addChildFlex(child: Label(text: 'Top'), expand: false);
		page:addChildFlex(child: tc, expand: true);
		page:applyTheme(theme: theme);
		page:measure(c: Constraints(minW: 900, maxW: 900, minH: 600, maxH: 600));
		page:arrange(bounds: Rect(x: 0, y: 0, width: 900, height: 600));

		Assert:isTrue(tc:bounds:height > 400);
		Assert:isTrue(med:bounds:height > 350);
		Assert:isTrue(med:bounds:width > 700);
		Assert:isTrue(med:fieldList:bounds:width > 40 && med:fieldList:bounds:height > 60);
		Assert:isTrue(med:swatch:bounds:width > 100 && med:swatch:bounds:height > 80);

		# Verify ScrollView with tall Column reports needsScrollbar via contentH > bounds:height
		local Array of Node is tallItems: Array();
		local Int is i: 0;
		while { i < 30 } {
			tallItems:add(item: Button(label: "Item {{i}}"));
			i: i + 1;
		}
		local Column is tall: (gapPt: 10.0, children: tallItems);
		local ScrollView is sv: (child: tall, showEndCaps: true, showJumpButtons: true);
		sv:applyTheme(theme: theme);
		sv:measure(c: Constraints(minW: 900, maxW: 900, minH: 600, maxH: 600));
		sv:arrange(bounds: Rect(x: 0, y: 0, width: 900, height: 600));
		Assert:isTrue(sv:contentH > sv:bounds:height);

		# Test route switching via NavStack inside Column + GridFlexH (matching SuitShowcase)
		local Column is intro: (children: Array([Label(text: 'Intro')]));
		local TextEmitter is re: (initial: 'intro');
		local NavStack is ns: (
			route: re,
			routes: Array([
				NavRoute(name: 'intro', child: intro),
				NavRoute(name: 'theme', child: page),
				NavRoute(name: 'surface', child: sv)
			])
		);
		local GridFlexH is split: (
			panels: Array([
				GridFlexPanel(child: Label(text: 'Side'), sizePt: 165.0, minSizePt: 100.0, maxSizePt: 360.0, flex: false),
				GridFlexPanel(child: ns, minSizePt: 200.0, flex: true)
			]),
			spacingPt: 4.0
		);
		local Column is r: ();
		r:addChildFlex(child: Label(text: 'Top'), expand: false);
		r:addChildFlex(child: split, expand: true);
		r:addChildFlex(child: Label(text: 'Bot'), expand: false);
		r:applyTheme(theme: theme);

		# Frame 1: intro
		r:measure(c: Constraints(minW: 1080, maxW: 1080, minH: 700, maxH: 700));
		r:arrange(bounds: Rect(x: 0, y: 0, width: 1080, height: 700));

		# Frame 2: switch to surface
		ns:replaceRoute(name: 'surface');
		r:measure(c: Constraints(minW: 1080, maxW: 1080, minH: 700, maxH: 700));
		r:arrange(bounds: Rect(x: 0, y: 0, width: 1080, height: 700));
		Assert:isTrue(sv:contentH > sv:bounds:height);
		Assert:isTrue(sv:bounds:height > 600);
	}

	local Function of ScrollView is buildShowcaseSurfacePage(){
		local Array of Node is svItems: Array();
		local Int is svi: 0;
		while { svi < 12 } {
			svItems:add(item: Label(text: "Row {{svi + 1}}"));
			svi: svi + 1;
		}
		local Column is svInner: (gapPt: 4.0, children: svItems);
		local Column is surfaceCol: (
			gapPt: 12.0,
			children: Array([
				Label(text: 'Surface & Container', sizeMultiplier: 1.25, bold: true),
				Panel(
					child: Padding(
						child: Row(children: Array([Label(text: 'A'), Button(label: 'B')]), gapPt: 8.0, flexFlags: Array([true, false])),
						all: 8.0
					),
					heightPt: 54.0
				),
				Panel(child: Center(child: Button(label: 'Centered')), heightPt: 64.0),
				SectionH(segmented: true, options: Array(['Alpha', 'Beta', 'Gamma', 'Delta']), selectedIndex: 0),
				Row(children: Array([
					Section(title: 'Titled Section', children: Array([Label(text: 'Item A'), Label(text: 'Item B', muted: true)]), gapPt: 4.0),
					SectionV(segmented: true, options: Array(['Top', 'Middle', 'Bottom']), selectedIndex: 1)
				]), gapPt: 12.0),
				Panel(child: Grid(children: Array([
					Button(label: 'Cell 1'), Button(label: 'Cell 2'), Button(label: 'Cell 3'),
					Button(label: 'Cell 4'), Button(label: 'Cell 5'), Button(label: 'Cell 6')
				]), columns: 3, colGapPt: 6.0, rowGapPt: 6.0)),
				Panel(child: FlowH(children: Array([
					Button(label: 'Tag One'), Button(label: 'Tag Two'), Button(label: 'Tag Three'),
					Button(label: 'Tag Four'), Button(label: 'Tag Five'), Button(label: 'Tag Six')
				]), mainGapPt: 6.0, crossGapPt: 6.0)),
				Panel(child: FlowV(children: Array([
					Button(label: 'V1'), Button(label: 'V2'), Button(label: 'V3'),
					Button(label: 'V4'), Button(label: 'V5'), Button(label: 'V6')
				]), mainGapPt: 6.0, crossGapPt: 8.0), heightPt: 90.0),
				Panel(child: GridFlexH(panels: Array([
					GridFlexPanel(child: Center(child: Label(text: 'Left')), sizePt: 140.0, minSizePt: 70.0, flex: false),
					GridFlexPanel(child: Center(child: Label(text: 'Right')), flex: true)
				])), heightPt: 68.0),
				Panel(child: GridFlexV(panels: Array([
					GridFlexPanel(child: Center(child: Label(text: 'Top')), sizePt: 44.0, minSizePt: 26.0, flex: false),
					GridFlexPanel(child: Center(child: Label(text: 'Bottom')), flex: true)
				])), heightPt: 100.0),
				ZStack(children: Array([Panel(heightPt: 60.0), Center(child: Button(label: 'Layered'))])),
				Panel(child: ScrollView(child: svInner), heightPt: 110.0),
				Panel(child: TabContainer(titles: Array(['Overview', 'Details', 'Extra']), pages: Array([Label(text: '1'), Label(text: '2'), Label(text: '3')])), heightPt: 120.0),
				Panel(child: NavStack(route: TextEmitter(initial: 'one'), routes: Array([NavRoute(name: 'one', child: Label(text: 'R1'))])), heightPt: 46.0)
			])
		);
		surfaceCol:setPaddingPt(all: 12.0);
		return ScrollView(child: surfaceCol, showEndCaps: true, showJumpButtons: true);
	}

	Function is testShowcaseSurfaceAndThemeLayout(){
		local Theme is theme: Theme:forPreset(preset: ThemePreset:LIGHT);
		local MaterialEditor is med: (material: theme:background, anchorChoices: Array([theme:background, theme:panel]));
		local TabContainer is tbTabs: (
			titles: Array(['Background', 'Panel', 'Surface', 'Button', 'Groove', 'Layer', 'Foreground', 'Text Styles', 'Numbers', 'Effects']),
			pages: Array([
				med, Label(text: 'P'), Label(text: 'S'), Label(text: 'B'), Label(text: 'G'),
				Label(text: 'L'), Label(text: 'F'), Label(text: 'T'), Label(text: 'N'), Label(text: 'E')
			])
		);
		local Column is themePage: (gapPt: 10.0);
		themePage:setPaddingPt(all: 12.0);
		themePage:addChildFlex(child: Panel(heightPt: 90.0), expand: false);
		themePage:addChildFlex(child: tbTabs, expand: true);

		local ScrollView is surfacePage: buildShowcaseSurfacePage();

		local Column is intro: (children: Array([Label(text: 'Intro')]));
		local NavStack is ns: (route: TextEmitter(initial: 'intro'), routes: Array([
			NavRoute(name: 'intro', child: intro),
			NavRoute(name: 'theme', child: themePage),
			NavRoute(name: 'surface', child: surfacePage)
		]));
		local GridFlexH is split: (panels: Array([
			GridFlexPanel(child: Label(text: 'Side'), sizePt: 165.0, minSizePt: 100.0, maxSizePt: 360.0, flex: false),
			GridFlexPanel(child: ns, minSizePt: 200.0, flex: true)
		]), spacingPt: 4.0);
		local Column is r: ();
		r:addChildFlex(child: Label(text: 'Top'), expand: false);
		r:addChildFlex(child: split, expand: true);
		r:addChildFlex(child: Label(text: 'Bot'), expand: false);
		r:applyTheme(theme: theme);

		r:measure(c: Constraints(minW: 1080, maxW: 1080, minH: 700, maxH: 700));
		r:arrange(bounds: Rect(x: 0, y: 0, width: 1080, height: 700));

		ns:replaceRoute(name: 'theme');
		r:measure(c: Constraints(minW: 1080, maxW: 1080, minH: 700, maxH: 700));
		r:arrange(bounds: Rect(x: 0, y: 0, width: 1080, height: 700));

		local SuitCanvas is canvas: (width: 1080, height: 700);
		local DrawContext is ctx: (canvas: canvas);
		r:paint(ctx: ctx);
		Assert:isFalse(ctx:hasClip);
		Assert:areEqualInt(0, ctx:clipStackHas:length());

		# Check MaterialEditor's internal children
		local Node is splitRow: med:children:get(index: 0);
		local Node is edStack: splitRow:children:get(index: 1);
		local Node is bgScroll: edStack:children:get(index: 0);
		local Node is bgCol: bgScroll:children:get(index: 0);
		local Node is propsCol: bgCol:children:get(index: 2);
		Assert:isTrue(splitRow:bounds:width > 700 && splitRow:bounds:height > 300);
		Assert:isTrue(edStack:bounds:width > 300 && edStack:bounds:height > 300);
		Assert:isTrue(bgScroll:bounds:width > 300 && bgScroll:bounds:height > 300);
		Assert:isTrue(bgCol:bounds:width > 250 && bgCol:bounds:height > 100);
		Assert:isTrue(propsCol:bounds:width > 200 && propsCol:bounds:height > 50);
		# Check every row inside propsCol and bgCol has non-zero width & height, AND their children
		local Int is pi: 0;
		while { pi < propsCol:children:length() } {
			local Node is pr: propsCol:children:get(index: pi);
			Assert:areEqualInt(100 + pi, if({ pr:bounds:width > 100 && pr:bounds:height > 6 }, { 100 + pi }, { pr:bounds:height * 1000 + pr:bounds:width }));
			local Int is ci: 0;
			while { ci < pr:children:length() } {
				local Node is ch: pr:children:get(index: ci);
				Assert:areEqualInt(
					150 + pi * 10 + ci,
					if({ ch:bounds:width > 4 && ch:bounds:height > 4 }, { 150 + pi * 10 + ci }, { ch:bounds:height * 1000 + ch:bounds:width })
				);
				ci: ci + 1;
			}
			pi: pi + 1;
		}
		local Int is bi: 0;
		while { bi < bgCol:children:length() } {
			local Node is br: bgCol:children:get(index: bi);
			Assert:areEqualInt(200 + bi, if({ br:bounds:width > 100 && br:bounds:height > 6 }, { 200 + bi }, { br:bounds:height * 1000 + br:bounds:width }));
			bi: bi + 1;
		}

		ns:replaceRoute(name: 'surface');
		r:measure(c: Constraints(minW: 1080, maxW: 1080, minH: 700, maxH: 700));
		r:arrange(bounds: Rect(x: 0, y: 0, width: 1080, height: 700));
		Assert:areEqualInt(301, if({ surfacePage:bounds:height > 600 }, { 301 }, { surfacePage:bounds:height }));
		Assert:areEqualInt(302, if({ surfacePage:contentH > surfacePage:bounds:height }, { 302 }, { surfacePage:contentH }));
		Assert:areEqualInt(303, if({ surfacePage:bounds:x == ns:bounds:x && surfacePage:bounds:width == ns:bounds:width }, { 303 }, { surfacePage:bounds:width }));
		Assert:areEqualInt(
			304,
			if({ surfacePage:bounds:x + surfacePage:bounds:width <= r:bounds:width }, { 304 }, { surfacePage:bounds:x + surfacePage:bounds:width })
		);
		r:paint(ctx: ctx);
		Assert:isFalse(ctx:hasClip);
		Assert:areEqualInt(0, ctx:clipStackHas:length());
		canvas:dispose();
	}

	Function is testOverlayAnimations(){
		local SuitCanvas is canvas: (width: 320, height: 240);
		local DrawContext is ctx: (canvas: canvas);

		# 1. DropdownBase open/close animation
		local SelectDropdown is sd: (options: Array(['One', 'Two', 'Three']));
		sd:measure(c: Constraints(minW: 0, maxW: 300, minH: 0, maxH: 200));
		sd:arrange(bounds: Rect(x: 10, y: 10, width: 140, height: 28));
		sd:open();
		Assert:isTrue(sd:isOpen);
		Assert:isTrue(sd:stepAnimations(nowMs: 0));
		Assert:isTrue(sd:anim:opacity:current < 0.01);
		Assert:isTrue(sd:stepAnimations(nowMs: 60));
		Assert:isTrue(sd:anim:opacity:current > 0.1 && sd:anim:opacity:current < 1.0);
		sd:paintOverlay(ctx: ctx);
		sd:stepAnimations(nowMs: 140);
		Assert:isFalse(sd:stepAnimations(nowMs: 141));
		Assert:isTrue(sd:anim:opacity:current > 0.99);
		sd:close();
		Assert:isFalse(sd:isOpen);
		Assert:isTrue(sd:stepAnimations(nowMs: 141));
		Assert:isTrue(sd:stepAnimations(nowMs: 190));
		Assert:isTrue(sd:anim:opacity:current > 0.0 && sd:anim:opacity:current < 1.0);
		sd:paintOverlay(ctx: ctx);
		sd:stepAnimations(nowMs: 260);
		Assert:isFalse(sd:stepAnimations(nowMs: 261));
		Assert:isTrue(sd:anim:opacity:current < 0.01);
		sd:paintOverlay(ctx: ctx);

		# 1b. Upward-opening DropdownBase inverts offsetY animation direction
		local SelectDropdown is upSd: (options: Array(['One', 'Two', 'Three']));
		upSd:viewportW: 320;
		upSd:viewportH: 240;
		upSd:measure(c: Constraints(minW: 0, maxW: 300, minH: 0, maxH: 200));
		upSd:arrange(bounds: Rect(x: 10, y: 200, width: 140, height: 28));
		upSd:open();
		Assert:isTrue(upSd:popupBounds:y < upSd:bounds:y);
		Assert:isTrue(upSd:stepAnimations(nowMs: 0));
		Assert:isTrue(upSd:anim:offsetY:current > 3.9);
		Assert:isTrue(upSd:stepAnimations(nowMs: 60));
		Assert:isTrue(upSd:anim:offsetY:current > 0.0 && upSd:anim:offsetY:current < 4.0);
		upSd:stepAnimations(nowMs: 140);
		upSd:close();
		Assert:isTrue(upSd:stepAnimations(nowMs: 140));
		Assert:isTrue(upSd:stepAnimations(nowMs: 190));
		Assert:isTrue(upSd:anim:offsetY:current > 0.0);
		canvas:dispose();
	}

	Function is testMenuAndTooltipOverlayAnimations(){
		local SuitCanvas is canvas: (width: 320, height: 240);
		local DrawContext is ctx: (canvas: canvas);

		# 2. MenuBar open/close animation
		local MenuBar is mb: (useOsMenuBar: false, menus: Array([
			MenuEntry(label: 'File', children: Array([
				MenuEntry(label: 'Sub', children: Array([MenuEntry(label: 'Leaf')]))
			]))
		]));
		local Size is msz: mb:measure(c: Constraints(minW: 0, maxW: 320, minH: 0, maxH: 30));
		mb:arrange(bounds: Rect(x: 0, y: 0, width: 320, height: msz:height));
		Assert:isTrue(mb:onEvent(ev: InputEvent:PointerButton(button: 1, pressed: false, x: 14, y: 10)));
		Assert:areEqualInt(0, mb:openIndex);
		Assert:isTrue(mb:stepAnimations(nowMs: 0));
		Assert:isTrue(mb:stepAnimations(nowMs: 60));
		Assert:isTrue(mb:anim:opacity:current > 0.1 && mb:anim:opacity:current < 1.0);
		mb:paintOverlay(ctx: ctx);
		mb:stepAnimations(nowMs: 140);
		Assert:isFalse(mb:stepAnimations(nowMs: 141));
		Assert:isTrue(mb:anim:opacity:current > 0.99);

		# 2b. MenuBar inside Column via root:onOverlayEvent / root:onEvent / root:paintOverlay
		local Column is colHost: ();
		local MenuBar is colMb: (menus: Array([
			MenuEntry(label: 'File', children: Array([MenuEntry(label: 'New'), MenuEntry(label: 'Open')])),
			MenuEntry(label: 'Edit', children: Array([MenuEntry(label: 'Undo')]))
		]), useOsMenuBar: false, drawChrome: true);
		local Panel is bodyPanel: (child: Label(text: 'Body'));
		colHost:addChildFlex(child: colMb, expand: false);
		colHost:addChildFlex(child: bodyPanel, expand: true);
		colHost:applyTheme(theme: Theme:forPreset(preset: ThemePreset:LIGHT));
		colHost:measure(c: Constraints(minW: 600, maxW: 600, minH: 400, maxH: 400));
		colHost:arrange(bounds: Rect(x: 0, y: 0, width: 600, height: 400));
		Assert:isTrue(colMb:bounds:height > 0);
		Assert:areEqualInt(2, colMb:topRects:length());
		local SuitCanvas is colCanvas: (width: 600, height: 400);
		local DrawContext is colCtx: (canvas: colCanvas);
		colMb:viewportW: 600;
		colMb:viewportH: 400;
		Assert:isFalse(colHost:onOverlayEvent(ev: InputEvent:PointerButton(button: 1, pressed: true, x: 14, y: 10)));
		Assert:isFalse(colHost:onEvent(ev: InputEvent:PointerButton(button: 1, pressed: true, x: 14, y: 10)));
		Assert:isFalse(colHost:onOverlayEvent(ev: InputEvent:PointerButton(button: 1, pressed: false, x: 14, y: 10)));
		Assert:isTrue(colHost:onEvent(ev: InputEvent:PointerButton(button: 1, pressed: false, x: 14, y: 10)));
		Assert:areEqualInt(0, colMb:openIndex);
		Assert:isTrue(colHost:stepAnimations(nowMs: 1000));
		Assert:isTrue(colHost:stepAnimations(nowMs: 1200));
		colHost:paint(ctx: colCtx);
		colHost:paintOverlay(ctx: colCtx);
		Assert:isTrue(colMb:popup1Rect:width > 0 && colMb:popup1Rect:height > 0);
		Assert:isTrue(Mem:loadI32(ptr: colCanvas:pixelsAddr(), byteOffset: ((colMb:popup1Rect:y + 10) * 600 + (colMb:popup1Rect:x + 10)) * 4) != 0);

		# 2c. MenuContext open, animate, paintOverlay, and click activation
		local String is ctxPicked: '';
		local MenuContext is ctxMenu: ();
		colHost:addChildFlex(child: ctxMenu, expand: false);
		colHost:applyTheme(theme: Theme:forPreset(preset: ThemePreset:LIGHT));
		ctxMenu:open(x: 40, y: 40, items: Array([
			MenuEntry(label: 'Copy', onSelect: local Function(){ ctxPicked: 'Copy'; }),
			MenuEntry(label: 'Paste')
		]));
		Assert:isTrue(ctxMenu:isOpen);
		Assert:isTrue(colHost:stepAnimations(nowMs: 1300));
		Assert:isTrue(colHost:stepAnimations(nowMs: 1500));
		colHost:paintOverlay(ctx: colCtx);
		Assert:isTrue(ctxMenu:popupRect:width > 0 && ctxMenu:popupRect:height > 0);
		Assert:isTrue(Mem:loadI32(ptr: colCanvas:pixelsAddr(), byteOffset: ((ctxMenu:popupRect:y + 10) * 600 + (ctxMenu:popupRect:x + 10)) * 4) != 0);
		Assert:isTrue(colHost:onOverlayEvent(ev: InputEvent:PointerButton(button: 1, pressed: false, x: ctxMenu:popupRect:x + 10, y: ctxMenu:popupRect:y + 8)));
		Assert:areEqualString('Copy', ctxPicked);
		Assert:isFalse(ctxMenu:isOpen);
		mb:close();
		Assert:areEqualInt(-1, mb:openIndex);
		Assert:isTrue(mb:stepAnimations(nowMs: 141));
		Assert:isTrue(mb:stepAnimations(nowMs: 190));
		mb:paintOverlay(ctx: ctx);
		mb:stepAnimations(nowMs: 260);
		Assert:isFalse(mb:stepAnimations(nowMs: 261));
		Assert:isTrue(mb:anim:opacity:current < 0.01);

		# 3. Tooltip fade-in and fade-out animation
		local Button is tipTarget: (label: 'Hover');
		tipTarget:tooltip: 'Helpful tip';
		local Tooltip is tip: ();
		local Column is tipHost: (children: Array([tipTarget, tip]));
		tip:setTarget(root: tipHost);
		tipHost:measure(c: Constraints(minW: 0, maxW: 200, minH: 0, maxH: 100));
		tipHost:arrange(bounds: Rect(x: 0, y: 0, width: 200, height: 100));
		tipHost:onEvent(ev: InputEvent:PointerMotion(x: tipTarget:bounds:x + 5, y: tipTarget:bounds:y + 5));
		Assert:areEqualString('Helpful tip', tip:activeText);
		Assert:isTrue(tip:stepAnimations(nowMs: 0));
		Assert:isTrue(tip:stepAnimations(nowMs: 55));
		Assert:isTrue(tip:anim:opacity:current > 0.1 && tip:anim:opacity:current < 1.0);
		tip:paintOverlay(ctx: ctx);
		tip:stepAnimations(nowMs: 130);
		Assert:isFalse(tip:stepAnimations(nowMs: 131));
		Assert:isTrue(tip:anim:opacity:current > 0.99);
		tipHost:onEvent(ev: InputEvent:PointerMotion(x: 190, y: 90));
		Assert:areEqualString('', tip:activeText);
		Assert:isTrue(tip:stepAnimations(nowMs: 131));
		Assert:isTrue(tip:stepAnimations(nowMs: 180));
		tip:paintOverlay(ctx: ctx);
		tip:stepAnimations(nowMs: 250);
		Assert:isFalse(tip:stepAnimations(nowMs: 251));
		Assert:isTrue(tip:anim:opacity:current < 0.01);

		canvas:dispose();
	}

	Function is testScrollViewSmoothScrollAndSmartJump(){
		local Array of Node is items: Array();
		local Int is i: 0;
		while { i < 40 } {
			items:add(item: Label(text: "Item {{i}}"));
			i: i + 1;
		}
		local Column is content: (children: items);
		local ScrollView is sv: (child: content, stepPx: 30);
		Assert:isTrue(sv:smoothScroll);
		sv:measure(c: Constraints(minW: 0, maxW: 200, minH: 0, maxH: 100));
		sv:arrange(bounds: Rect(x: 0, y: 0, width: 200, height: 100));
		Assert:areEqualInt(0, sv:scrollY);

		# 1. Wheel event uses half increment (30 / 2 = 15) and smooth scrolls
		sv:onEvent(ev: InputEvent:PointerMotion(x: 50, y: 50));
		Assert:isTrue(sv:onEvent(ev: InputEvent:PointerAxis(axis: 0, delta: 1, precise: false)));
		Assert:areEqualInt(0, sv:scrollY);
		Assert:isTrue(sv:stepAnimations(nowMs: 0));
		Assert:isTrue(sv:stepAnimations(nowMs: 70));
		Assert:isTrue(sv:scrollY > 0 && sv:scrollY < 15);
		sv:stepAnimations(nowMs: 150);
		sv:stepAnimations(nowMs: 230);
		sv:stepAnimations(nowMs: 310);
		sv:stepAnimations(nowMs: 390);
		Assert:isFalse(sv:stepAnimations(nowMs: 400));
		Assert:areEqualInt(15, sv:scrollY);

		# 2. Smart jump when target is > 1 page (100px) away
		sv:scrollToEnd();
		local Int is maxY: sv:contentH - 100;
		Assert:areEqualInt(maxY - 100, sv:scrollY);
		Assert:isTrue(sv:stepAnimations(nowMs: 401));
		Assert:isTrue(sv:stepAnimations(nowMs: 470));
		Assert:isTrue(sv:scrollY > maxY - 100 && sv:scrollY < maxY);
		sv:stepAnimations(nowMs: 600);
		Assert:isFalse(sv:stepAnimations(nowMs: 601));
		Assert:areEqualInt(maxY, sv:scrollY);

		# 3. Smart jump back to start
		sv:scrollToStart();
		Assert:areEqualInt(100, sv:scrollY);
		sv:stepAnimations(nowMs: 601);
		sv:stepAnimations(nowMs: 800);
		Assert:areEqualInt(0, sv:scrollY);
	}

	Function is testScrollViewHorizontalAndStickyNesting(){
		# 1. Horizontal scroll events reach nested horizontal ScrollView
		local Label is wideLbl: (text: 'A very wide single line label for nested horizontal scroll verification');
		local ScrollView is innerH: (child: wideLbl, horizontal: true, smoothScroll: false, stepPx: 20);
		local Array of Node is outerItems: Array([Panel(child: innerH, heightPt: 60.0)]);
		local Int is oi: 0;
		while { oi < 25 } {
			outerItems:add(item: Label(text: "Outer Row {{oi}}"));
			oi: oi + 1;
		}
		local Column is outerCol: (children: outerItems);
		local ScrollView is outerV: (child: outerCol, smoothScroll: false, stepPx: 30);
		outerV:measure(c: Constraints(minW: 0, maxW: 160, minH: 0, maxH: 140));
		outerV:arrange(bounds: Rect(x: 0, y: 0, width: 160, height: 140));
		outerV:onEvent(ev: InputEvent:PointerMotion(x: 40, y: 20));
		Assert:isTrue(outerV:onEvent(ev: InputEvent:PointerAxis(axis: 1, delta: 1, precise: false)));
		Assert:areEqualInt(10, innerH:scrollX);
		Assert:areEqualInt(0, outerV:scrollY);

		# 2. Sticky hold (750ms default) before bubbling to outer ScrollView
		local Array of Node is innerItems: Array();
		local Int is ii: 0;
		while { ii < 8 } {
			innerItems:add(item: Label(text: "Inner {{ii}}"));
			ii: ii + 1;
		}
		local Column is innerCol: (children: innerItems);
		local ScrollView is innerV: (child: innerCol, smoothScroll: false, stepPx: 30);
		local Array of Node is hostItems: Array([Panel(child: innerV, heightPt: 60.0)]);
		local Int is hi: 0;
		while { hi < 25 } {
			hostItems:add(item: Label(text: "Host {{hi}}"));
			hi: hi + 1;
		}
		local Column is hostCol: (children: hostItems);
		local ScrollView is hostV: (child: hostCol, smoothScroll: false, stepPx: 30);
		hostV:measure(c: Constraints(minW: 0, maxW: 200, minH: 0, maxH: 140));
		hostV:arrange(bounds: Rect(x: 0, y: 0, width: 200, height: 140));
		hostV:onEvent(ev: InputEvent:PointerMotion(x: 40, y: 20));

		innerV:stickyNowMsOverride: 1000;
		innerV:scrollToEnd();
		# Scroll up 1 step then back down to hit the end at t=1000
		Assert:isTrue(hostV:onEvent(ev: InputEvent:PointerAxis(axis: 0, delta: -1, precise: false)));
		Assert:isTrue(hostV:onEvent(ev: InputEvent:PointerAxis(axis: 0, delta: 1, precise: false)));
		Assert:areEqualInt(0, hostV:scrollY);

		# Within 750ms: innerV stays sticky and absorbs scroll
		innerV:stickyNowMsOverride: 1500;
		Assert:isTrue(hostV:onEvent(ev: InputEvent:PointerAxis(axis: 0, delta: 1, precise: false)));
		Assert:areEqualInt(0, hostV:scrollY);

		# Past 750ms: bubbles through to hostV
		innerV:stickyNowMsOverride: 1760;
		Assert:isTrue(hostV:onEvent(ev: InputEvent:PointerAxis(axis: 0, delta: 1, precise: false)));
		Assert:isTrue(hostV:scrollY > 0);

		# 3. 2D ScrollView (both horizontal and vertical) handles both axes independently
		local Array of Node is grid2dItems: Array();
		local Int is r2: 0;
		while { r2 < 20 } {
			grid2dItems:add(item: Label(text: "2D Scrollable Row {{r2}} with very wide horizontal content that overflows"));
			r2: r2 + 1;
		}
		local Column is grid2d: (gapPt: 4.0, children: grid2dItems);
		local ScrollView is sv2d: (child: grid2d, horizontal: true, smoothScroll: false, stepPx: 20);
		sv2d:measure(c: Constraints(minW: 0, maxW: 160, minH: 0, maxH: 100));
		sv2d:arrange(bounds: Rect(x: 0, y: 0, width: 160, height: 100));
		sv2d:onEvent(ev: InputEvent:PointerMotion(x: 40, y: 40));
		Assert:isTrue(sv2d:onEvent(ev: InputEvent:PointerAxis(axis: 0, delta: 1, precise: false)));
		Assert:areEqualInt(10, sv2d:scrollY);
		Assert:areEqualInt(0, sv2d:scrollX);
		Assert:isTrue(sv2d:onEvent(ev: InputEvent:PointerAxis(axis: 1, delta: 1, precise: false)));
		Assert:areEqualInt(10, sv2d:scrollX);
		Assert:areEqualInt(10, sv2d:scrollY);
	}

	Function is testAccordionExpandCollapse(){
		local Int is toggles: 0;
		local Accordion is acc: (
			title: 'Advanced',
			expanded: false,
			child: Label(text: 'Hidden detail'),
			onToggle: local Function(Boolean is _exp){ toggles: toggles + 1; }
		);
		local Size is collapsedSz: acc:measure(c: Constraints(minW: 0, maxW: 300, minH: 0, maxH: 300));
		acc:arrange(bounds: Rect(x: 0, y: 0, width: 200, height: collapsedSz:height));
		Assert:isFalse(acc:expanded);

		# Click header to expand
		Assert:isTrue(acc:onEvent(ev: InputEvent:PointerButton(button: 1, pressed: false, x: 20, y: 8)));
		Assert:isTrue(acc:expanded);
		Assert:areEqualInt(1, toggles);
		local Size is expandedSz: acc:measure(c: Constraints(minW: 0, maxW: 300, minH: 0, maxH: 300));
		Assert:isTrue(expandedSz:height > collapsedSz:height);
		acc:arrange(bounds: Rect(x: 0, y: 0, width: 200, height: expandedSz:height));

		local SuitCanvas is canvas: (width: 220, height: 140);
		local DrawContext is ctx: (canvas: canvas);
		acc:paint(ctx: ctx);
		canvas:dispose();
	}

	Function is testMenuBarShortcutsAndToggleRadio(){
		local Int is undoCount: 0;
		local MenuEntry is openEnt: (label: 'Open', shortcut: 'Ctrl+O');
		local MenuEntry is undoEnt: (label: 'Undo', shortcut: 'Ctrl+Z', onSelect: local Function(){ undoCount: undoCount + 1; });
		local MenuEntry is togEnt: (label: 'Grid', kind: MenuEntryKind:TOGGLE, checked: false, shortcut: 'Ctrl+G');
		local MenuEntry is rad1: (label: 'Light', kind: MenuEntryKind:RADIO, checked: true);
		local MenuEntry is rad2: (label: 'Dark', kind: MenuEntryKind:RADIO, checked: false, shortcut: 'Ctrl+D');

		# Shortcut badge formatting: in-label letter vs missing letter
		Assert:areEqualInt(0, openEnt:shortcutKeyMatchIndex());
		Assert:areEqualString('Ctrl', openEnt:shortcutBadgeText());
		Assert:areEqualInt(-1, undoEnt:shortcutKeyMatchIndex());
		Assert:areEqualString('Ctrl+Z', undoEnt:shortcutBadgeText());

		local MenuBar is mb: (
			useOsMenuBar: false,
			menus: Array([
				MenuEntry(label: 'File', shortcut: 'Alt+F', children: Array([openEnt, undoEnt, togEnt, rad1, rad2]))
			])
		);
		Assert:isFalse(mb:showTopShortcutBadges);
		local Size is msz: mb:measure(c: Constraints(minW: 0, maxW: 500, minH: 0, maxH: 100));
		mb:setShowTopShortcutBadges(next: true);
		Assert:isTrue(mb:showTopShortcutBadges);
		mb:setShowTopShortcutBadges(next: false);
		mb:arrange(bounds: Rect(x: 0, y: 0, width: 500, height: msz:height));

		local SuitCanvas is canvas: (width: 500, height: 220);
		local DrawContext is ctx: (canvas: canvas);
		mb:paint(ctx: ctx);

		# Global shortcuts activate leaf entries & toggle/radio state
		Assert:isTrue(mb:handleShortcut(key: 90, mods: 2));
		Assert:areEqualInt(1, undoCount);
		Assert:isTrue(mb:handleShortcut(key: 71, mods: 2));
		Assert:isTrue(togEnt:checked);
		Assert:isTrue(mb:handleShortcut(key: 68, mods: 2));
		Assert:isFalse(rad1:checked);
		Assert:isTrue(rad2:checked);

		# Alt+F opens the File menu
		Assert:isTrue(mb:handleShortcut(key: 70, mods: 4));
		Assert:areEqualInt(0, mb:openIndex);
		mb:paintOverlay(ctx: ctx);
		mb:close();
		canvas:dispose();
	}

	Function is testDialogCompose(){
		local Dialog is dlg: Dialog:compose(
			title: 'Confirm',
			message: Label(text: 'Proceed?'),
			buttons: Array([
				DialogButton(title: 'Cancel'),
				DialogButton(title: 'OK', primary: true)
			])
		);
		Assert:areEqualString('Confirm', dlg:title);
		Assert:isTrue(dlg:hasContent);
		Assert:isFalse(dlg:poll());
		dlg:dispose();
	}

}

Class of SpecUnitTest is TestSuitWidgetsBehavior{
	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'sys', DateTime],
		['base', 'sys', as DateTime()],
		['base', 'sys', as Mem()],
		['base', 'struct', Array],
		['base', 'suit', [SuitCanvas, InputEvent]],
		['base', 'signal', [TextEmitter, BoolEmitter]],
		['base', 'fabric', [Color, SolidFill, ThemePreset, DrawContext, StrokeStyle, AnimKind, AnimEasing, FillMode]],
		['base', 'suit', [FocusNav, Theme, Material, MaterialBackground, PatternFill, ThemeSizes]],
		['base', 'suit', 'layout', [Node, Size, Rect, Constraints, Column]],
		['base', 'scrap', [Panel, Label, Button, Switch, ScrollView, SelectDropdown, ColorSelector, ColorSwatchHistory, ColorSwatchDropdown, DateSelector, LinearDateSelector, TimeSelector, DateDropdown, TimeDropdown, Bar, TabContainer, SectionH, DragDropState, Draggable, DropTarget, Gripper, MouseFollow, Icon, ImageSvg, Triangle, Line]],
		['base', 'wardrobe', [MaterialEditor, TextStylesEditor, Toast, ToastKind, Popover, ListView, TableView, TreeNode, TreeView, FileTreeView, CodeEditorView]]
	];

	replace [Str] is testGroup: ['stdlib', 'suit', 'widgets'];
	replace TestScope is testScope: TestScope:BEHAVIOR;

	Function is testMaterialEditorFieldNavigation(){
		local Material is mat: (name: 'TestMat');
		local Material is anc: (name: 'AnchorMat');
		local Int is changes: 0;
		local MaterialEditor is ed: (
			material: mat,
			anchorChoices: Array([anc]),
			onChange: local Function(){ changes: changes + 1; }
		);
		local Size is sz: ed:measure(c: Constraints(minW: 0, maxW: 500, minH: 0, maxH: 300));
		Assert:isTrue(sz:width > 0 && sz:height > 0);
		ed:arrange(bounds: Rect(x: 0, y: 0, width: 500, height: 300));

		Assert:areEqualInt(4, ed:fieldList:segmentItems:length());
		local Button is edgeBtn: ed:fieldList:segmentItems:get(index: 1);
		ed:onEvent(ev: InputEvent:PointerButton(button: 1, pressed: true, x: edgeBtn:bounds:x + 5, y: edgeBtn:bounds:y + 5));
		ed:onEvent(ev: InputEvent:PointerButton(button: 1, pressed: false, x: edgeBtn:bounds:x + 5, y: edgeBtn:bounds:y + 5));
		Assert:areEqualInt(1, changes);
		Assert:isTrue(edgeBtn:selected);

		local SuitCanvas is canvas: (width: 500, height: 300);
		local DrawContext is ctx: (canvas: canvas);
		ed:paint(ctx: ctx);
		ed:paintOverlay(ctx: ctx);
		canvas:dispose();
	}

	Function is testThemeTextStylesAndSwatchEditor(){
		local Theme is t: ();
		local ThemeSizes is sz: t:sizes;
		sz:baseTextPt: 10.0;
		Assert:areEqualInt(9, t:textStyles:all():length());
		Assert:isTrue(t:textStyles:display:resolvedPt(baseTextPt: sz:baseTextPt) == 20.0);
		Assert:isTrue(t:textStyles:body:resolvedPt(baseTextPt: sz:baseTextPt) == 10.0);
		Assert:isTrue(t:textStyles:caption:resolvedPt(baseTextPt: sz:baseTextPt) == 8.5);
		Assert:isTrue(t:textStyles:code:mono);

		local Int is changes: 0;
		local TextStylesEditor is te: (
			textStyles: t:textStyles,
			onChange: local Function(){ changes: changes + 1; }
		);
		te:measure(c: Constraints(minW: 0, maxW: 540, minH: 0, maxH: 300));
		te:arrange(bounds: Rect(x: 0, y: 0, width: 540, height: 300));
		Assert:areEqualInt(9, te:styleList:segmentItems:length());

		# Default text style anchors to foreground color
		Assert:isFalse(t:textStyles:display:customFill);
		Assert:areEqualInt(t:foreground:resolvedBackground():fill:baseColorA():toArgb(), t:textStyles:display:resolvedArgb(foreground: t:foreground));

		# Two-tab layout: Material tab (idx 1) is disabled until both customFill and customMaterial are enabled
		local TabContainer is tabs0: te:styleTabs:get(index: 0);
		Assert:areEqualInt(te:bounds:y, te:styleList:bounds:y);
		Assert:areEqualInt(te:bounds:y, tabs0:bounds:y);
		Assert:isTrue(te:swatch:bounds:y > te:bounds:y);

		Assert:isFalse(tabs0:isTabEnabled(idx: 1));
		tabs0:selectTab(idx: 1);
		Assert:areEqualInt(0, tabs0:selectedIndex);
		t:textStyles:display:customFill: true;
		t:textStyles:display:customMaterial: true;
		t:textStyles:display:material:edge:style: StrokeStyle:SINGLE;
		t:textStyles:display:material:edge:thicknessPt: 2.0;
		t:textStyles:display:material:edge:color: Color(r: 255, g: 80, b: 80, a: 255);
		tabs0:setTabEnabled(idx: 1, enabled: true);
		Assert:isTrue(tabs0:isTabEnabled(idx: 1));
		tabs0:selectTab(idx: 1);
		Assert:areEqualInt(1, tabs0:selectedIndex);

		# Verify toggling visibility on a previously hidden node updates desiredSize & bounds on next measure/arrange
		tabs0:selectTab(idx: 0);
		local Node is hiddenRow: tabs0:pages:get(index: 0):children:get(index: 0):children:get(index: 1):children:get(index: 11);
		Assert:isFalse(hiddenRow:visible);
		Assert:areEqualInt(0, hiddenRow:bounds:height);
		hiddenRow:setVisible(next: true);
		te:measure(c: Constraints(minW: 0, maxW: 540, minH: 0, maxH: 300));
		te:arrange(bounds: Rect(x: 0, y: 0, width: 540, height: 300));
		Assert:isTrue(hiddenRow:bounds:height > 0);
		Assert:isTrue(hiddenRow:bounds:width > 0);

		local Button is h1Btn: te:styleList:segmentItems:get(index: 1);
		te:onEvent(ev: InputEvent:PointerButton(button: 1, pressed: true, x: h1Btn:bounds:x + 5, y: h1Btn:bounds:y + 5));
		te:onEvent(ev: InputEvent:PointerButton(button: 1, pressed: false, x: h1Btn:bounds:x + 5, y: h1Btn:bounds:y + 5));
		Assert:isTrue(changes > 0);
		Assert:isTrue(te:swatch:spec:name == 'H1');

		local SuitCanvas is canvas: (width: 540, height: 300);
		local DrawContext is ctx: (canvas: canvas);
		te:paint(ctx: ctx);
		canvas:dispose();
	}

	Function is testNodeAndWidgetAnimations(){
		local Button is btn: (label: 'Animate');
		btn:arrange(bounds: Rect(x: 0, y: 0, width: 100, height: 30));
		btn:onEvent(ev: InputEvent:PointerMotion(x: 20, y: 15));
		Assert:isTrue(btn:anim:hoverT:active);
		Assert:isTrue(btn:stepAnimations(nowMs: 0));
		Assert:isTrue(btn:stepAnimations(nowMs: 55));
		Assert:isTrue(btn:anim:hoverT:current > 0.0 && btn:anim:hoverT:current < 1.0);
		btn:stepAnimations(nowMs: 200);
		Assert:isFalse(btn:stepAnimations(nowMs: 201));
		Assert:isTrue(btn:anim:hoverT:current == 1.0);

		local Switch is sw: (checked: false);
		sw:arrange(bounds: Rect(x: 0, y: 0, width: 40, height: 20));
		sw:onEvent(ev: InputEvent:PointerButton(button: 1, pressed: false, x: 10, y: 10));
		Assert:isTrue(sw:anim:offsetX:active);
		sw:stepAnimations(nowMs: 0);
		sw:stepAnimations(nowMs: 200);
		Assert:isTrue(sw:anim:offsetX:current == 1.0);

		btn:animateChannel(kind: AnimKind:OPACITY, target: 0.5, durationMs: 100, easing: AnimEasing:LINEAR);
		btn:stepAnimations(nowMs: 0);
		btn:stepAnimations(nowMs: 50);
		Assert:isTrue(btn:anim:opacity:current > 0.7 && btn:anim:opacity:current < 0.8);
	}

	Function is testInteractionPrimitivesIconsAndDraggableReorder(){
		# 1. Gripper dimensions (derived from baseTextPt = 10.0 -> dot 2, step 3 -> 5x8)
		Assert:areEqualInt(5, Gripper:shared:gridWidthPx(cols: 2));
		Assert:areEqualInt(8, Gripper:shared:gridHeightPx(rows: 3));

		# 2. MouseFollow tracks coordinates inside bounds
		local Int is fx: -1;
		local Int is fy: -1;
		local MouseFollow is mf: (
			child: Panel(child: Label(text: 'Track'), heightPt: 40.0),
			badgeText: 'Ptr',
			showCrosshair: true,
			onFollow: local Function(Int is x, Int is y){
				fx: x;
				fy: y;
			}
		);
		mf:measure(c: Constraints(minW: 0, maxW: 200, minH: 0, maxH: 100));
		mf:arrange(bounds: Rect(x: 10, y: 10, width: 120, height: 40));
		mf:onEvent(ev: InputEvent:PointerMotion(x: 35, y: 25));
		Assert:isTrue(mf:inside);
		Assert:areEqualInt(25, fx);
		Assert:areEqualInt(15, fy);

		# 3. Draggable + DropTarget via DragDropState
		local String is dropped: '';
		local Draggable is dragItem: (
			child: Label(text: 'Drag me'),
			payload: 'item-1',
			dragLabel: 'Item 1'
		);
		local DropTarget is dropZone: (
			child: Panel(child: Label(text: 'Drop here'), heightPt: 40.0),
			onDrop: local Function(String is payload){ dropped: payload; }
		);
		local Column is dndCol: (children: Array([dragItem, dropZone]), gapPt: 8.0);
		dndCol:measure(c: Constraints(minW: 0, maxW: 300, minH: 0, maxH: 200));
		dndCol:arrange(bounds: Rect(x: 0, y: 0, width: 200, height: 120));

		dndCol:onEvent(ev: InputEvent:PointerButton(button: 1, pressed: true, x: dragItem:bounds:x + 4, y: dragItem:bounds:y + 4));
		Assert:isTrue(dragItem:dragging);
		dndCol:onOverlayEvent(ev: InputEvent:PointerMotion(x: dragItem:bounds:x + 20, y: dragItem:bounds:y + 4));
		Assert:isTrue(DragDropState:shared:active);
		dndCol:onOverlayEvent(ev: InputEvent:PointerMotion(x: dropZone:bounds:x + 15, y: dropZone:bounds:y + 15));
		Assert:isTrue(dropZone:dragHover);
		dndCol:onOverlayEvent(ev: InputEvent:PointerButton(button: 1, pressed: false, x: dropZone:bounds:x + 15, y: dropZone:bounds:y + 15));
		Assert:areEqualString('item-1', dropped);
		Assert:isFalse(DragDropState:shared:active);

		# 4. Icon & ImageSvg with Material tinting
		local Theme is t: Theme:forPreset(preset: ThemePreset:LIGHT);
		local String is svg: "<svg viewBox=\"0 0 16 16\"><rect x=\"2\" y=\"2\" width=\"12\" height=\"12\" fill=\"#ffffff\"/></svg>";
		local Icon is ic: (svg: svg, sizePt: 16.0, tintMaterial: t:accent);
		local ImageSvg is im: (svg: svg, widthPt: 16.0, heightPt: 16.0, tintMaterial: t:foreground);
		ic:applyTheme(theme: t);
		im:applyTheme(theme: t);
		ic:measure(c: Constraints(minW: 0, maxW: 100, minH: 0, maxH: 100));
		im:measure(c: Constraints(minW: 0, maxW: 100, minH: 0, maxH: 100));
		ic:arrange(bounds: Rect(x: 0, y: 0, width: 16, height: 16));
		im:arrange(bounds: Rect(x: 20, y: 0, width: 16, height: 16));

		local SuitCanvas is canvas: (width: 240, height: 160);
		local DrawContext is ctx: (canvas: canvas);
		mf:paint(ctx: ctx);
		dndCol:paint(ctx: ctx);
		ic:paint(ctx: ctx);
		im:paint(ctx: ctx);

		# Verify luminance-preserving tinting (white -> full tint, mid-gray -> ~half tint)
		local SuitCanvas is tintCanvas: (width: 24, height: 16);
		tintCanvas:clear(color: 0);
		local DrawContext is tintCtx: (canvas: tintCanvas);
		local String is twoToneSvg: "<svg viewBox=\"0 0 24 16\"><rect x=\"0\" y=\"0\" width=\"12\" height=\"16\" fill=\"#ffffff\"/><rect x=\"12\" y=\"0\" width=\"12\" height=\"16\" fill=\"#808080\"/></svg>";
		local Icon is twoTone: (svg: twoToneSvg, sizePt: 16.0, color: Color(r: 200, g: 100, b: 50):toArgb());
		twoTone:arrange(bounds: Rect(x: 0, y: 0, width: 24, height: 16));
		twoTone:paint(ctx: tintCtx);
		local Int is tPtr: tintCanvas:pixelsAddr();
		local Int is whitePx: Mem:loadI32(ptr: tPtr, byteOffset: (8 * 24 + 6) * 4);
		local Int is grayPx: Mem:loadI32(ptr: tPtr, byteOffset: (8 * 24 + 18) * 4);
		Assert:areEqualInt(200, (whitePx >> 16) & 255);
		Assert:isTrue(((grayPx >> 16) & 255) >= 95 && ((grayPx >> 16) & 255) <= 105);

		# Verify gradient Material tinting on Icon (left red-ish vs right blue-ish)
		tintCanvas:clear(color: 0);
		local Material is gradMat: (
			name: 'testGrad',
			background: MaterialBackground:fromFill(
				fillDef: PatternFill(mode: FillMode:LINEAR, colorA: Color(r: 240, g: 20, b: 20), colorB: Color(r: 20, g: 20, b: 240))
			)
		);
		local Icon is gradIcon: (svg: "<svg viewBox=\"0 0 24 16\"><rect x=\"0\" y=\"0\" width=\"24\" height=\"16\" fill=\"#ffffff\"/></svg>", sizePt: 24.0, tintMaterial: gradMat);
		gradIcon:arrange(bounds: Rect(x: 0, y: 0, width: 24, height: 16));
		gradIcon:paint(ctx: tintCtx);
		local Int is leftPx: Mem:loadI32(ptr: tPtr, byteOffset: (8 * 24 + 2) * 4);
		local Int is rightPx: Mem:loadI32(ptr: tPtr, byteOffset: (8 * 24 + 21) * 4);
		Assert:isTrue(((leftPx >> 16) & 255) > (leftPx & 255));
		Assert:isTrue((rightPx & 255) > ((rightPx >> 16) & 255));
		tintCanvas:dispose();
		canvas:dispose();
	}

	Function is testDraggableReorderAndScrollPrimitives(){
		local SuitCanvas is canvas: (width: 240, height: 160);
		local DrawContext is ctx: (canvas: canvas);

		# 5. Draggable TabContainer & Segmented SectionH reordering
		local Int is tabFrom: -1;
		local Int is tabTo: -1;
		local TabContainer is tc: (
			titles: Array(['One', 'Two', 'Three']),
			pages: Array([Label(text: 'P1'), Label(text: 'P2'), Label(text: 'P3')]),
			draggable: true,
			onReorder: local Function(Int is f, Int is toIdx){
				tabFrom: f;
				tabTo: toIdx;
			}
		);
		tc:measure(c: Constraints(minW: 0, maxW: 400, minH: 0, maxH: 200));
		tc:arrange(bounds: Rect(x: 0, y: 0, width: 400, height: 200));
		tc:tabBar:moveTab(fromIdx: 0, toIdx: 2);
		Assert:areEqualInt(0, tabFrom);
		Assert:areEqualInt(2, tabTo);
		Assert:areEqualString('Two', tc:tabBar:tabs:get(index: 0));
		Assert:areEqualString('One', tc:tabBar:tabs:get(index: 2));
		Assert:areEqualInt(2, tc:selectedIndex);

		local Int is segFrom: -1;
		local Int is segTo: -1;
		local SectionH is seg: (
			segmented: true,
			draggable: true,
			options: Array(['A', 'B', 'C']),
			selectedIndex: 0,
			onReorder: local Function(Int is f, Int is toIdx){
				segFrom: f;
				segTo: toIdx;
			}
		);
		seg:measure(c: Constraints(minW: 0, maxW: 300, minH: 0, maxH: 60));
		seg:arrange(bounds: Rect(x: 0, y: 0, width: 300, height: 30));
		local Button is seg0: seg:segmentItems:get(index: 0);
		local Button is seg2: seg:segmentItems:get(index: 2);
		seg:onEvent(ev: InputEvent:PointerButton(button: 1, pressed: true, x: seg0:bounds:x + 6, y: seg0:bounds:y + 6));
		seg:onOverlayEvent(ev: InputEvent:PointerMotion(x: seg2:bounds:x + seg2:bounds:width - 6, y: seg2:bounds:y + 6));
		Assert:isTrue(DragDropState:shared:active);
		Assert:isFalse(seg0:pressed);
		seg:onOverlayEvent(ev: InputEvent:PointerButton(button: 1, pressed: false, x: seg2:bounds:x + seg2:bounds:width - 6, y: seg2:bounds:y + 6));
		Assert:isFalse(DragDropState:shared:active);
		Assert:areEqualInt(0, segFrom);
		Assert:areEqualInt(2, segTo);
		Assert:areEqualString('B', seg:segmentItems:get(index: 0):label);
		Assert:areEqualString('A', seg:segmentItems:get(index: 2):label);
		Assert:areEqualInt(2, seg:selectedIndex);
		Assert:isTrue(seg:segmentItems:get(index: 2):selected);

		# 6. ScrollView horizontal scroll
		local Label is wideLbl: (text: 'A very wide single line label for horizontal scroll verification');
		wideLbl:setPaddingPt(right: 10.0);
		local ScrollView is hsv: (child: wideLbl, horizontal: true, smoothScroll: false, showEndCaps: true, showJumpButtons: true);
		hsv:measure(c: Constraints(minW: 0, maxW: 120, minH: 0, maxH: 80));
		hsv:arrange(bounds: Rect(x: 0, y: 0, width: 120, height: 80));
		Assert:isTrue(hsv:contentW > 120);
		hsv:onEvent(ev: InputEvent:PointerMotion(x: 20, y: 20));
		hsv:onEvent(ev: InputEvent:PointerAxis(axis: 1, delta: 1, precise: false));
		Assert:isTrue(hsv:scrollX > 0);
		hsv:paint(ctx: ctx);

		# 7. Triangle & Line primitives + ScrollView point-based default step
		local Triangle is tri: (direction: Triangle:DOWN, sizePt: 6.0);
		local Line is ln: (orientation: Line:HORIZONTAL, lengthPt: 20.0, thicknessPt: 1.0);
		tri:measure(c: Constraints(minW: 0, maxW: 50, minH: 0, maxH: 50));
		ln:measure(c: Constraints(minW: 0, maxW: 50, minH: 0, maxH: 50));
		tri:arrange(bounds: Rect(x: 0, y: 0, width: 7, height: 7));
		ln:arrange(bounds: Rect(x: 0, y: 10, width: 20, height: 1));
		tri:paint(ctx: ctx);
		ln:paint(ctx: ctx);
		Assert:isTrue(hsv:effStepPx() > 0);
		canvas:dispose();
	}

	Function is testColorPickers(){
		local Int is changes: 0;
		local Int is commits: 0;
		local ColorSelector is ring: (
			color: Color(r: 100, g: 180, b: 255, a: 220),
			hasCurrent: true,
			showAlpha: true,
			onChange: local Function(Color is _c){ changes: changes + 1; },
			onCommit: local Function(Color is _c){ commits: commits + 1; }
		);
		local Size is rsz: ring:measure(c: Constraints(minW: 0, maxW: 300, minH: 0, maxH: 300));
		Assert:isTrue(rsz:width >= 170 && rsz:height >= 170);
		ring:arrange(bounds: Rect(x: 0, y: 0, width: rsz:width, height: rsz:height));

		local ColorSelector is lin: (
			color: Color(r: 200, g: 80, b: 60, a: 200),
			hasCurrent: true,
			linear: true,
			showAlpha: true,
			onChange: local Function(Color is _c){ changes: changes + 1; },
			onCommit: local Function(Color is _c){ commits: commits + 1; }
		);
		local Size is lsz: lin:measure(c: Constraints(minW: 0, maxW: 300, minH: 0, maxH: 300));
		Assert:isTrue(lsz:width >= 150 && lsz:height >= 70);
		lin:arrange(bounds: Rect(x: 0, y: 260, width: lsz:width, height: lsz:height));

		local SuitCanvas is canvas: (width: 400, height: 500);
		local DrawContext is ctx: (canvas: canvas);
		ring:paint(ctx: ctx);
		lin:paint(ctx: ctx);

		# Drag Hue bar (row 0) on linear selector
		Assert:isTrue(lin:onEvent(ev: InputEvent:PointerButton(button: 1, pressed: true, x: 40, y: 266)));
		Assert:isTrue(lin:onEvent(ev: InputEvent:PointerMotion(x: 120, y: 266)));
		Assert:isTrue(lin:onEvent(ev: InputEvent:PointerButton(button: 1, pressed: false, x: 120, y: 266)));
		Assert:isTrue(changes >= 2);
		Assert:areEqualInt(1, commits);

		# ColorSwatchHistory deduplication + click
		local Int is histClicks: 0;
		local ColorSwatchHistory is hist: (
			colors: Array([Color(r: 255, g: 0, b: 0), Color(r: 0, g: 255, b: 0)]),
			maxColors: 3,
			showEmptySlots: true,
			onSelect: local Function(Color is _c){ histClicks: histClicks + 1; }
		);
		hist:addColor(c: Color(r: 0, g: 255, b: 0));
		Assert:areEqualInt(2, hist:colors:length());
		Assert:areEqualInt(Color(r: 0, g: 255, b: 0):toArgb(), hist:colors:get(index: 0):toArgb());
		local Size is hsz: hist:measure(c: Constraints(minW: 0, maxW: 200, minH: 0, maxH: 100));
		hist:arrange(bounds: Rect(x: 0, y: 0, width: hsz:width, height: hsz:height));
		hist:paint(ctx: ctx);
		Assert:isTrue(hist:onEvent(ev: InputEvent:PointerButton(button: 1, pressed: false, x: 5, y: 5)));
		Assert:areEqualInt(1, histClicks);

		# ColorSwatchDropdown open + overlay paint + close
		local ColorSwatchDropdown is csd: (
			color: Color(r: 80, g: 140, b: 220, a: 255),
			showAlpha: true
		);
		local Size is dsz: csd:measure(c: Constraints(minW: 0, maxW: 200, minH: 0, maxH: 60));
		csd:arrange(bounds: Rect(x: 10, y: 10, width: dsz:width, height: dsz:height));
		csd:paint(ctx: ctx);
		csd:viewportW: 400;
		csd:viewportH: 500;
		csd:open();
		Assert:isTrue(csd:isOpen);
		csd:paintOverlay(ctx: ctx);
		Assert:isTrue(csd:popupBounds:width > 100 && csd:popupBounds:height > 100);
		Assert:isTrue(csd:popupBounds:x >= 0 && csd:popupBounds:x + csd:popupBounds:width <= 400);
		Assert:isTrue(csd:popupBounds:y >= 0 && csd:popupBounds:y + csd:popupBounds:height <= 500);
		# Near bottom-right corner: popup must stay fully inside viewport (covering caller if needed) without shadow margin
		csd:arrange(bounds: Rect(x: 320, y: 460, width: dsz:width, height: dsz:height));
		csd:updatePopupBounds();
		Assert:isTrue(csd:popupBounds:x >= 0 && csd:popupBounds:x + csd:popupBounds:width <= 400);
		Assert:isTrue(csd:popupBounds:y >= 0 && csd:popupBounds:y + csd:popupBounds:height <= 500);
		# Flush-left trigger (e.g. FileTreeView location dropdown at x=0) must remain aligned at x=0
		local SelectDropdown is flushDd: (options: Array(['Workspace', 'Home']));
		local Size is fsz: flushDd:measure(c: Constraints(minW: 160, maxW: 160, minH: 0, maxH: 40));
		flushDd:arrange(bounds: Rect(x: 0, y: 0, width: 160, height: fsz:height));
		flushDd:viewportW: 400;
		flushDd:viewportH: 500;
		flushDd:updatePopupBounds();
		Assert:areEqualInt(0, flushDd:popupBounds:x);
		csd:close();
		Assert:isFalse(csd:isOpen);
		canvas:dispose();
	}

	Function is testDateAndTimeWidgets(){
		local SuitCanvas is canvas: (width: 480, height: 480);
		local DrawContext is ctx: (canvas: canvas);

		# DateSelector measure, paint, month nav, and day click
		local Int is dateChanges: 0;
		local DateTime is initDt: DateTime:of(year: 2026, month: 3, day: 15):withTime(hour: 14, minute: 30, second: 5);
		local DateSelector is dsel: (
			value: initDt,
			onChange: local Function(DateTime is _next){ dateChanges: dateChanges + 1; }
		);
		local Size is dsz: dsel:measure(c: Constraints(minW: 0, maxW: 400, minH: 0, maxH: 400));
		Assert:isTrue(dsz:width > 120 && dsz:height > 120);
		dsel:arrange(bounds: Rect(x: 0, y: 0, width: dsz:width, height: dsz:height));
		dsel:paint(ctx: ctx);
		# Click prev month button (top-left inside padding)
		Assert:isTrue(dsel:onEvent(ev: InputEvent:PointerButton(button: 1, pressed: false, x: 12, y: 12)));
		Assert:areEqualInt(2, dsel:viewMonth);
		# Click a day cell in the middle of the calendar grid
		Assert:isTrue(dsel:onEvent(ev: InputEvent:PointerButton(button: 1, pressed: false, x: dsz:width / 2, y: dsz:height / 2)));
		Assert:areEqualInt(1, dateChanges);
		Assert:areEqualInt(2, dsel:value:getMonth());

		# TimeSelector 12h & 24h measure, paint, and increment hour
		local Int is timeChanges: 0;
		local TimeSelector is tsel: (
			value: initDt,
			use24Hour: false,
			showSeconds: true,
			onChange: local Function(DateTime is _next){ timeChanges: timeChanges + 1; }
		);
		local Size is tsz: tsel:measure(c: Constraints(minW: 0, maxW: 300, minH: 0, maxH: 300));
		Assert:isTrue(tsz:width > 80 && tsz:height > 60);
		tsel:arrange(bounds: Rect(x: 0, y: 0, width: tsz:width, height: tsz:height));
		tsel:paint(ctx: ctx);
		# Click hour '+' button (top-left column)
		Assert:isTrue(tsel:onEvent(ev: InputEvent:PointerButton(button: 1, pressed: false, x: 15, y: 15)));
		Assert:areEqualInt(1, timeChanges);
		Assert:areEqualInt(15, tsel:value:getHour());

		# DateDropdown open, overlay paint, and close
		local DateDropdown is ddrop: (value: initDt);
		local Size is ddsz: ddrop:measure(c: Constraints(minW: 0, maxW: 300, minH: 0, maxH: 60));
		ddrop:arrange(bounds: Rect(x: 10, y: 10, width: ddsz:width, height: ddsz:height));
		ddrop:paint(ctx: ctx);
		ddrop:viewportW: 480;
		ddrop:viewportH: 480;
		ddrop:open();
		Assert:isTrue(ddrop:isOpen);
		ddrop:paintOverlay(ctx: ctx);
		Assert:isTrue(ddrop:popupBounds:width > 120 && ddrop:popupBounds:height > 120);
		ddrop:close();
		Assert:isFalse(ddrop:isOpen);

		# TimeDropdown formattedText, open, overlay paint, and close
		local TimeDropdown is tdrop: (value: initDt, use24Hour: true, showSeconds: false);
		Assert:isTrue(tdrop:formattedText() == '14:30');
		local Size is tdsz: tdrop:measure(c: Constraints(minW: 0, maxW: 300, minH: 0, maxH: 60));
		tdrop:arrange(bounds: Rect(x: 10, y: 60, width: tdsz:width, height: tdsz:height));
		tdrop:paint(ctx: ctx);
		tdrop:viewportW: 480;
		tdrop:viewportH: 480;
		tdrop:open();
		Assert:isTrue(tdrop:isOpen);
		tdrop:paintOverlay(ctx: ctx);
		Assert:isTrue(tdrop:popupBounds:width > 50 && tdrop:popupBounds:height > 60);
		tdrop:close();
		Assert:isFalse(tdrop:isOpen);

		# LinearDateSelector + limits + highlights + DateSelector month/year modes
		local DateTime is minLim: DateTime:of(year: 2026, month: 3, day: 10);
		local DateTime is maxLim: DateTime:of(year: 2026, month: 3, day: 20);
		local LinearDateSelector is lds: (
			value: DateTime:of(year: 2026, month: 3, day: 1),
			minDate: minLim,
			maxDate: maxLim,
			highlightedDates: Array([DateTime:of(year: 2026, month: 3, day: 10)]),
			highlightFill: SolidFill(colorA: Color(r: 255, g: 200, b: 0, a: 120))
		);
		Assert:areEqualInt(10, lds:value:getDay());
		local Size is ldsz: lds:measure(c: Constraints(minW: 0, maxW: 300, minH: 0, maxH: 300));
		lds:arrange(bounds: Rect(x: 0, y: 0, width: ldsz:width, height: ldsz:height));
		lds:paint(ctx: ctx);
		# Click day '+' button -> 11
		Assert:isTrue(lds:onEvent(ev: InputEvent:PointerButton(button: 1, pressed: false, x: ldsz:width - 10, y: 8)));
		Assert:areEqualInt(11, lds:value:getDay());

		# DateDropdown(linear: true)
		local DateDropdown is lddrop: (value: initDt, linear: true);
		local Size is lddsz: lddrop:measure(c: Constraints(minW: 0, maxW: 300, minH: 0, maxH: 60));
		lddrop:arrange(bounds: Rect(x: 10, y: 10, width: lddsz:width, height: lddsz:height));
		lddrop:open();
		Assert:isTrue(lddrop:isOpen);
		lddrop:paintOverlay(ctx: ctx);
		lddrop:close();

		# TimeSelector limits clamping
		local TimeSelector is limTs: (
			value: DateTime:of(year: 2026, month: 3, day: 15, hour: 8, minute: 0, second: 0),
			minTime: DateTime:of(year: 2000, month: 1, day: 1, hour: 9, minute: 0, second: 0),
			maxTime: DateTime:of(year: 2000, month: 1, day: 1, hour: 17, minute: 0, second: 0)
		);
		Assert:areEqualInt(9, limTs:value:getHour());
		canvas:dispose();
	}

	Function is testWardrobeOverlayAndCollectionWidgets(){
		local SuitCanvas is canvas: (width: 480, height: 480);
		local DrawContext is ctx: (canvas: canvas);

		# Wardrobe Toast, Popover, ListView, and TableView
		local Int is toastDismisses: 0;
		local Toast is tst: (
			title: 'Notice',
			message: 'Hello',
			kind: ToastKind:SUCCESS,
			onDismiss: local Function(){ toastDismisses: toastDismisses + 1; }
		);
		local Size is tstSz: tst:measure(c: Constraints(minW: 0, maxW: 360, minH: 0, maxH: 120));
		Assert:isTrue(tstSz:width >= 200 && tstSz:height > 24);
		tst:arrange(bounds: Rect(x: 0, y: 0, width: tstSz:width, height: tstSz:height));
		tst:paint(ctx: ctx);
		tst:dismiss();
		Assert:areEqualInt(1, toastDismisses);
		Assert:isFalse(tst:visible);

		local Popover is pop: (
			anchor: Button(label: 'Open'),
			content: Label(text: 'Popover body'),
			scrollable: false
		);
		local Size is popSz: pop:measure(c: Constraints(minW: 0, maxW: 200, minH: 0, maxH: 60));
		pop:arrange(bounds: Rect(x: 10, y: 10, width: popSz:width, height: popSz:height));
		pop:paint(ctx: ctx);
		pop:viewportW: 480;
		pop:viewportH: 480;
		pop:setOpen(next: true);
		Assert:isTrue(pop:isOpen);
		pop:paintOverlay(ctx: ctx);
		Assert:isTrue(pop:popupBounds:width > 40 && pop:popupBounds:height > 16);
		pop:setOpen(next: false);
		Assert:isFalse(pop:isOpen);

		local Int is listSel: -1;
		local ListView is lv: (
			items: Array(['One', 'Two', 'Three']),
			selectedIndex: 0,
			reorderable: true,
			onSelect: local Function(Int is idx){ listSel: idx; }
		);
		local Size is lvSz: lv:measure(c: Constraints(minW: 0, maxW: 300, minH: 0, maxH: 200));
		lv:arrange(bounds: Rect(x: 0, y: 0, width: lvSz:width, height: lvSz:height));
		lv:paint(ctx: ctx);
		Assert:isTrue(lv:onEvent(ev: InputEvent:PointerButton(button: 1, pressed: false, x: 20, y: 24)));
		Assert:isTrue(listSel >= 0);

		# Popover minWidthPt / minHeightPt clamping during resize
		local Popover is minPop: (
			anchor: Button(label: 'Min'),
			content: Label(text: 'Body'),
			scrollable: false,
			resizable: true,
			minWidthPt: 260.0,
			minHeightPt: 200.0
		);
		local Size is mpSz: minPop:measure(c: Constraints(minW: 0, maxW: 200, minH: 0, maxH: 60));
		minPop:arrange(bounds: Rect(x: 10, y: 10, width: mpSz:width, height: mpSz:height));
		minPop:paint(ctx: ctx);
		minPop:viewportW: 600;
		minPop:viewportH: 600;
		minPop:setOpen(next: true);
		minPop:customWidthPx: 80;
		minPop:customHeightPx: 60;
		minPop:paintOverlay(ctx: ctx);
		Assert:isTrue(minPop:popupBounds:width >= 260);
		Assert:isTrue(minPop:popupBounds:height >= 200);
		minPop:setOpen(next: false);

		# Toast with custom action buttons and no close 'X'
		local Int is actClicks: 0;
		local Toast is actTst: (
			title: 'Confirm',
			message: 'Save?',
			showCloseButton: false,
			actions: Array([Button(label: 'Save', onClick: local Function(){ actClicks: actClicks + 1; })])
		);
		local Size is actSz: actTst:measure(c: Constraints(minW: 0, maxW: 400, minH: 0, maxH: 100));
		actTst:arrange(bounds: Rect(x: 0, y: 0, width: actSz:width, height: actSz:height));
		actTst:paint(ctx: ctx);
		Assert:isFalse(actTst:closeBtn:visible);
		canvas:dispose();
	}

	Function is testWardrobeCollectionWidgets(){
		local SuitCanvas is canvas: (width: 480, height: 480);
		local DrawContext is ctx: (canvas: canvas);

		local Int is _tblSel: -1;
		local TableView is tbl: (
			columns: Array(['Name', 'Role']),
			colWidthsPt: Array([100.0, 100.0]),
			rows: Array([Array(['Beta', 'B']), Array(['Alpha', 'A'])]),
			onSelect: local Function(Int is idx){ _tblSel: idx; }
		);
		local Switch is sw0: (checked: false);
		local Switch is sw1: (checked: true);
		tbl:setCellWidget(row: 0, col: 1, widget: sw0, sortNum: 0, hasSortNum: true);
		tbl:setCellWidget(row: 1, col: 1, widget: sw1, sortNum: 1, hasSortNum: true);
		local Size is tblSz: tbl:measure(c: Constraints(minW: 0, maxW: 400, minH: 0, maxH: 240));
		tbl:arrange(bounds: Rect(x: 0, y: 0, width: tblSz:width, height: tblSz:height));
		tbl:paint(ctx: ctx);
		Assert:areEqualInt(3, tbl:cursorAt(x: 101, y: 10));
		tbl:sortByColumn(col: 0, ascending: true);
		Assert:isTrue(tbl:rows:get(index: 0):get(index: 0) == 'Alpha');
		tbl:sortByColumn(col: 1, ascending: false);
		Assert:isTrue(tbl:rows:get(index: 0):get(index: 0) == 'Alpha');
		# Updating sort metadata for sw0 (currently Beta at row 1) should re-sort when sorted by col 1
		tbl:setCellSortNumForWidget(widget: sw0, col: 1, num: 2);
		Assert:isTrue(tbl:rows:get(index: 0):get(index: 0) == 'Beta');

		# TableView reorderable drag-to-reorder
		local Int is reFrom: -1;
		local Int is reTo: -1;
		local TableView is rTbl: (
			columns: Array(['', 'Item']),
			colWidthsPt: Array([24.0, 120.0]),
			rows: Array([Array(['', 'First']), Array(['', 'Second'])]),
			sortable: false,
			autoSort: false,
			reorderable: true,
			rowHeightPt: 24.0,
			heightPt: 120.0,
			onReorder: local Function(Int is fromIdx, Int is toIdx){
				reFrom: fromIdx;
				reTo: toIdx;
			}
		);
		local Size is rTblSz: rTbl:measure(c: Constraints(minW: 0, maxW: 300, minH: 0, maxH: 200));
		rTbl:arrange(bounds: Rect(x: 0, y: 0, width: rTblSz:width, height: rTblSz:height));
		rTbl:paint(ctx: ctx);
		local Int is bodyTop: rTbl:bodyNode:bounds:y;
		Assert:isTrue(rTbl:onEvent(ev: InputEvent:PointerButton(button: 1, pressed: true, x: 10, y: bodyTop + 10)));
		Assert:isTrue(rTbl:onEvent(ev: InputEvent:PointerMotion(x: 10, y: bodyTop + 34)));
		rTbl:paint(ctx: ctx);
		Assert:isTrue(rTbl:onEvent(ev: InputEvent:PointerButton(button: 1, pressed: false, x: 10, y: bodyTop + 34)));
		Assert:areEqualInt(0, reFrom);
		Assert:areEqualInt(1, reTo);

		# Wardrobe TreeView & FileTreeView
		local TreeNode is rootN: (
			id: 'root',
			label: 'Root',
			expanded: true,
			loaded: true,
			children: Array([
				TreeNode(id: 'c1', label: 'Child 1'),
				TreeNode(id: 'c2', label: 'Child 2')
			])
		);
		local TreeView is trv: (roots: Array([rootN]));
		local Size is trvSz: trv:measure(c: Constraints(minW: 0, maxW: 320, minH: 0, maxH: 240));
		trv:arrange(bounds: Rect(x: 0, y: 0, width: trvSz:width, height: trvSz:height));
		trv:paint(ctx: ctx);
		trv:selectById(id: 'c1');
		Assert:isTrue(trv:selectedId == 'c1');

		local FileTreeView is ftv: (rootDir: 'stdlib/src/base/wardrobe');
		local Size is ftvSz: ftv:measure(c: Constraints(minW: 0, maxW: 320, minH: 0, maxH: 260));
		ftv:arrange(bounds: Rect(x: 0, y: 0, width: ftvSz:width, height: ftvSz:height));
		ftv:paint(ctx: ctx);
		Assert:isTrue(ftv:treeView:roots:length() > 0);
		ftv:setDirtyPaths(paths: Array(['stdlib/src/base/wardrobe/TreeView.spec']));
		ftv:refreshOpenNodes();
		canvas:dispose();
	}

	Function is testWardrobeCodeEditorWidgets(){
		local SuitCanvas is canvas: (width: 480, height: 480);
		local DrawContext is ctx: (canvas: canvas);

		# Wardrobe CodeEditorView: syntax highlighting, wrap, line numbers, edit + undo/redo
		local CodeEditorView is cev: (
			text: TextEmitter(initial: "Class is Foo{\n\tInt is x: 1;\n}"),
			language: TextEmitter(initial: 'spec'),
			wrap: BoolEmitter(initial: true),
			lineNumbers: BoolEmitter(initial: true),
			monospace: BoolEmitter(initial: true)
		);
		Assert:isTrue(cev:activeHighlighter:languageId() == 'spec');
		local Size is cevSz: cev:measure(c: Constraints(minW: 200, maxW: 360, minH: 0, maxH: 400));
		Assert:isTrue(cevSz:width >= 200 && cevSz:height > 20);
		cev:arrange(bounds: Rect(x: 0, y: 0, width: cevSz:width, height: cevSz:height));
		cev:paint(ctx: ctx);
		cev:setFocused(next: true);
		Assert:isTrue(cev:onEvent(ev: InputEvent:TextChar(codepoint: 65, mods: 0)));
		Assert:isTrue(cev:canUndo());
		Assert:isTrue(cev:undo());
		Assert:isTrue(cev:redo());

		# CodeEditorView word wrap inside ScrollView with dynamic wrap toggle
		local BoolEmitter is wrapEm: (initial: true);
		local CodeEditorView is wrapEd: (
			text: TextEmitter(initial: 'alpha beta gamma delta epsilon zeta eta theta iota kappa lambda mu nu xi omicron pi rho sigma tau upsilon'),
			language: TextEmitter(initial: 'plain'),
			wrap: wrapEm,
			lineNumbers: BoolEmitter(initial: true),
			monospace: BoolEmitter(initial: true)
		);
		local ScrollView is wrapSv: (child: wrapEd, horizontal: !wrapEm:current(), compact: true);
		wrapEm:collect(onEmit: local Function(){
			wrapSv:setHorizontal(next: !wrapEm:current());
		});
		wrapSv:measure(c: Constraints(minW: 240, maxW: 240, minH: 180, maxH: 180));
		wrapSv:arrange(bounds: Rect(x: 0, y: 0, width: 240, height: 180));
		Assert:isTrue(wrapEd:dispLines:length() > 1);
		wrapEm:emit(value: false);
		wrapSv:measure(c: Constraints(minW: 240, maxW: 240, minH: 180, maxH: 180));
		wrapSv:arrange(bounds: Rect(x: 0, y: 0, width: 240, height: 180));
		Assert:areEqualInt(1, wrapEd:dispLines:length());
		wrapEm:emit(value: true);
		wrapSv:measure(c: Constraints(minW: 240, maxW: 240, minH: 180, maxH: 180));
		wrapSv:arrange(bounds: Rect(x: 0, y: 0, width: 240, height: 180));
		Assert:isTrue(wrapEd:dispLines:length() > 1);

		# Bar + compact SelectDropdown below ScrollView(CodeEditorView) must not leak clicks into clipped editor bounds
		local CodeEditorView is ovEd: (
			text: TextEmitter(initial: "line01\nline02\nline03\nline04\nline05\nline06\nline07\nline08\nline09\nline10\nline11\nline12\nline13\nline14\nline15\nline16\nline17\nline18\nline19\nline20"),
			language: TextEmitter(initial: 'plain'),
			wrap: BoolEmitter(initial: false),
			lineNumbers: BoolEmitter(initial: true),
			monospace: BoolEmitter(initial: true)
		);
		local ScrollView is ovSv: (child: ovEd, horizontal: true, compact: true);
		local SelectDropdown is ovDd: (
			compact: true,
			options: Array(['Auto (Plain)', 'Plain Text', 'Spec']),
			selectedIndex: 0
		);
		local Bar is ovBar: (leftText: 'Ln 1, Col 1', rightWidgets: Array([ovDd]));
		local Column is ovRoot: (
			gapPt: 0.0,
			flexFlags: Array([true, false]),
			children: Array([ovSv, ovBar])
		);
		ovRoot:applyTheme(theme: Theme:forPreset(preset: ThemePreset:LIGHT));
		ovRoot:measure(c: Constraints(minW: 400, maxW: 400, minH: 200, maxH: 200));
		ovRoot:arrange(bounds: Rect(x: 0, y: 0, width: 400, height: 200));
		ovDd:viewportW: 400;
		ovDd:viewportH: 200;
		ovEd:setFocused(next: true);
		# Editor child bounds extend past ScrollView bottom into ovBar; clicking ovBar/ovDd must NOT hit ovEd
		Assert:isTrue(ovEd:bounds:height > ovSv:bounds:height);
		FocusNav:shared:syncClick(root: ovRoot, x: ovDd:bounds:x + 10, y: ovDd:bounds:y + 6);
		Assert:isFalse(ovEd:isFocused());
		Assert:isTrue(ovDd:isFocused());
		ovRoot:onOverlayEvent(ev: InputEvent:PointerButton(button: 1, pressed: true, x: ovDd:bounds:x + 10, y: ovDd:bounds:y + 6));
		ovRoot:onEvent(ev: InputEvent:PointerButton(button: 1, pressed: true, x: ovDd:bounds:x + 10, y: ovDd:bounds:y + 6));
		ovRoot:onOverlayEvent(ev: InputEvent:PointerButton(button: 1, pressed: false, x: ovDd:bounds:x + 10, y: ovDd:bounds:y + 6));
		ovRoot:onEvent(ev: InputEvent:PointerButton(button: 1, pressed: false, x: ovDd:bounds:x + 10, y: ovDd:bounds:y + 6));
		Assert:isTrue(ovDd:isOpen);
		# Move cursor inside popup and off popup over editor, then click item 1
		Assert:isTrue(ovRoot:onOverlayEvent(ev: InputEvent:PointerMotion(x: 50, y: 50)));
		Assert:isTrue(ovRoot:onOverlayEvent(ev: InputEvent:PointerButton(button: 1, pressed: true, x: ovDd:popupBounds:x + 10, y: ovDd:popupBounds:y + 24)));
		Assert:isTrue(ovRoot:onOverlayEvent(ev: InputEvent:PointerButton(button: 1, pressed: false, x: ovDd:popupBounds:x + 10, y: ovDd:popupBounds:y + 24)));
		Assert:isFalse(ovDd:isOpen);
		Assert:areEqualInt(1, ovDd:selectedIndex);
		Assert:areEqualInt(0, ovEd:cursorLine);
		Assert:areEqualInt(0, ovEd:cursorCol);
		Assert:isFalse(ovEd:hasSelection);

		canvas:dispose();
	}

}
