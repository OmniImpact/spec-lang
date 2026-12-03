# `base:scrap` Symbol Guides

Detailed examples for `Button`, `TextInput`, `ScrollView`, `Bar`, `Dialog`, and `ProgressBar`.

<!-- @before base:scrap:Button -->
Interactive button widget themed by `Theme:button`, supporting compact sizing, close icons, tooltips, and `onClick` callbacks.
<!-- @after base:scrap:Button -->
```spec
merge [[String]] is using: [
	['base', 'scrap', Button]
];

local Button is btn: Button(
	label: 'Open Project...',
	compact: true,
	padXPt: 10.0,
	padYPt: 4.0,
	onClick: {
		# Handle button click
	}
);
```

<!-- @before base:scrap:TextInput -->
Single-line text input with selection, undo/redo, clear button, `onChange`, and `onSubmit` (Enter key).
<!-- @after base:scrap:TextInput -->
```spec
merge [[String]] is using: [
	['base', 'scrap', TextInput]
];

local TextInput is search: TextInput(
	placeholder: 'Search...',
	clearable: true,
	onSubmit: local Function(String is query){
		# Run search on Enter
	}
);
```

<!-- @before base:scrap:ScrollView:scrollTo -->
Scrolls smoothly (or immediately with `animate: false`) to `(x, y)` inside the scrollable viewport.
<!-- @after base:scrap:ScrollView:scrollTo -->
```spec
merge [[String]] is using: [
	['base', 'scrap', [ScrollView, Label]]
];

local ScrollView is sc: ScrollView(child: Label(text: 'Content', wrap: true));
sc:scrollTo(y: 120, animate: true);
```

<!-- @before base:scrap:ProgressBar -->
Horizontal progress bar supporting determinate `value` (`0.0..1.0`), `indeterminate` animation, and `maxWidthPt` clamping.
<!-- @after base:scrap:ProgressBar -->
```spec
merge [[String]] is using: [
	['base', 'scrap', ProgressBar]
];

local ProgressBar is pb: ProgressBar(
	indeterminate: true,
	minWidthPt: 60.0,
	maxWidthPt: 180.0,
	heightPt: 10.0
);
```
<!-- @end -->

<!-- @before base:scrap:TabContainer:setPages -->
Hosts a `TabBar` and switchable page `Node`s; supports closing, drag-reordering, and dynamic updates via `setPages`.
<!-- @after base:scrap:TabContainer:setPages -->
```spec
local TabContainer is tabs: TabContainer(
	edge: TabEdge:TOP,
	closable: true,
	draggable: true,
	titles: Array(['Overview', 'Details']),
	pages: Array([overviewPage, detailsPage]),
	onCloseTab: local Function(Int is idx){
		# Remove tab at idx and call tabs:setPages(...)
	}
);
```

<!-- @before base:scrap:TextArea -->
Multi-line editable text widget with `UndoHistory`, selection, word navigation, and automatic OS clipboard copy/cut/paste via `SuitClipboard`.
<!-- @after base:scrap:TextArea -->
```spec
local TextArea is notes: TextArea(
	text: 'Initial notes',
	onChange: local Function(String is next){
		# Handle updated notes text
	}
);
```

<!-- @before base:scrap:Dialog -->
Modal overlay dialog with customizable content `Node`, theme support, and `BoolEmitter` open state.
<!-- @after base:scrap:Dialog -->
```spec
local BoolEmitter is dlgOpen: BoolEmitter(initial: false);
local Dialog is dlg: Dialog(
	title: 'Confirm',
	open: dlgOpen,
	theme: theme,
	content: Label(text: 'Proceed with action?'),
	buttons: Array([DialogButton(label: 'OK', primary: true, onClick: { dlgOpen:emit(value: false); })])
);
app:addDialog(dlg: dlg);
```
<!-- @end -->

<!-- @before base:scrap:Label -->
`Label` renders single-line or word-wrapped (`wrap: true`) text styled by [Theme] or [TextStyle]. It supports `bold`, `muted`, `sizeMultiplier`, `maxWidthPt`, and automatic paragraph splitting across `\n`.
<!-- @after base:scrap:Label -->
```spec
local Label is lbl: Label(text: 'Status: Ready', muted: true, wrap: true);
```

<!-- @before base:scrap:Panel -->
`Panel` wraps a single child `Node` inside a themed surface background (`Theme:panel`) with configurable `paddingPt` and optional fixed `widthPt` / `heightPt`.
<!-- @after base:scrap:Panel -->
```spec
local Panel is card: Panel(child: Label(text: 'Card content'), paddingPt: 12.0);
```

<!-- @before base:scrap:ScrollView -->
`ScrollView` provides clipped vertical and/or horizontal (`horizontal: true`) scrolling over a child `Node`, with optional end-cap arrows (`showEndCaps`) and jump-to-start/end buttons (`showJumpButtons`).
<!-- @after base:scrap:ScrollView -->
```spec
local ScrollView is sv: ScrollView(child: contentColumn, showEndCaps: true, showJumpButtons: true);
```

<!-- @before base:scrap:Bar -->
`Bar` is a sleek top/bottom status or navigation bar displaying `leftText`, `rightText`, `leftWidgets`, and `rightWidgets` with optional top/bottom borders.
<!-- @after base:scrap:Bar -->
```spec
local Bar is status: Bar(leftText: 'Ready', rightText: 'Ln 1, Col 1', drawTopBorder: true, drawBottomBorder: false);
```

<!-- @before base:scrap:Section -->
`Section` is the shared segmented/grouped container base for [SectionH] and [SectionV], optionally drawing shared-edge segmented borders (`segmented: true`) or a titled frame.
<!-- @after base:scrap:Section -->
```spec
# Prefer SectionH (horizontal) or SectionV (vertical).
```

<!-- @before base:scrap:SectionH -->
`SectionH` arranges child widgets horizontally with optional `segmented: true` shared borders or selectable `options` buttons.
<!-- @after base:scrap:SectionH -->
```spec
local SectionH is row: SectionH(gapPt: 6.0, children: Array([btn1 as Node, btn2 as Node]));
```

<!-- @before base:scrap:SectionV -->
`SectionV` arranges child widgets vertically with optional `segmented: true` shared borders or titled grouping.
<!-- @after base:scrap:SectionV -->
```spec
local SectionV is grp: SectionV(title: 'Options', children: Array([opt1 as Node, opt2 as Node]));
```

<!-- @before base:scrap:Accordion -->
`Accordion` is a collapsible disclosure section with a clickable/focusable header and expandable body `Node`.
<!-- @after base:scrap:Accordion -->
```spec
local Accordion is acc: Accordion(title: 'Advanced Settings', expanded: false, child: settingsCol);
```

<!-- @before base:scrap:Badge -->
`Badge` displays a compact pill/tag label (version number, count, status) styled with theme accents.
<!-- @after base:scrap:Badge -->
```spec
local Badge is b: Badge(text: 'v0.1.0');
```

<!-- @before base:scrap:Icon -->
`Icon` renders a monochrome SVG icon tinted by the active [Theme] (`muted`, `color`, or `tintMaterial`), automatically rasterizing off-thread via `SvgRenderer` and fading in smoothly when ready.
<!-- @after base:scrap:Icon -->
```spec
local Icon is ic: Icon(svg: svgStr, sizePt: 16.0, muted: true);
```

<!-- @before base:scrap:ImageSvg -->
`ImageSvg` renders a point-sized (`widthPt`, `heightPt`) SVG illustration in full color (or optional `tintMaterial`), using background rasterization and fade-in when `SuitApp` is running.
<!-- @after base:scrap:ImageSvg -->
```spec
local ImageSvg is logo: ImageSvg(svg: logoSvg, widthPt: 64.0, heightPt: 64.0);
```

<!-- @before base:scrap:Line -->
`Line` draws a crisp horizontal or vertical divider rule (`Line:HORIZONTAL` or `Line:VERTICAL`) with configurable `thicknessPt` and color.
<!-- @after base:scrap:Line -->
```spec
local Line is sep: Line(orientation: Line:HORIZONTAL, thicknessPt: 1.0);
```

<!-- @before base:scrap:Triangle -->
`Triangle` draws a filled directional triangle primitive (`UP`, `DOWN`, `LEFT`, `RIGHT`) used in chevrons, sort indicators, and spin buttons.
<!-- @after base:scrap:Triangle -->
```spec
local Triangle is arrow: Triangle();
```

<!-- @before base:scrap:Checkbox -->
`Checkbox` renders a toggleable check control with label and `onChange(Boolean is checked)` callback.
<!-- @after base:scrap:Checkbox -->
```spec
local Checkbox is cb: Checkbox(label: 'Word Wrap', checked: true, onChange: local Function(Boolean is next){});
```

<!-- @before base:scrap:Switch -->
`Switch` renders a sliding boolean toggle switch with smooth thumb animation and `onChange(Boolean is next)` callback.
<!-- @after base:scrap:Switch -->
```spec
local Switch is sw: Switch(checked: false, onChange: local Function(Boolean is next){});
```

<!-- @before base:scrap:RadioButton -->
`RadioButton` represents a single mutually-exclusive option button, typically managed inside a [RadioGroup].
<!-- @after base:scrap:RadioButton -->
```spec
local RadioButton is rb: RadioButton(label: 'Option A', selected: true);
```

<!-- @before base:scrap:RadioGroup -->
`RadioGroup` manages a mutually-exclusive list of string options (`options`, `selectedIndex`, `onChange`).
<!-- @after base:scrap:RadioGroup -->
```spec
local RadioGroup is rg: RadioGroup(options: Array(['Light', 'Dark']), selectedIndex: 0, onChange: local Function(Int is idx){});
```

<!-- @before base:scrap:Slider -->
`Slider` lets users scrub a continuous or stepped (`step`) numeric `Float` value between `minVal` and `maxVal`.
<!-- @after base:scrap:Slider -->
```spec
local Slider is sl: Slider(minVal: 0.0, maxVal: 100.0, value: 50.0, step: 5.0);
```

<!-- @before base:scrap:Spinner -->
`Spinner` renders an animated indeterminate loading indicator for busy states.
<!-- @after base:scrap:Spinner -->
```spec
local Spinner is sp: Spinner();
```

<!-- @before base:scrap:Tooltip -->
`Tooltip` is an overlay node added near the root of a view tree (`tipOverlay:setTarget(root: root)`) that automatically displays hover `tooltip` strings for any child widget.
<!-- @after base:scrap:Tooltip -->
```spec
local Tooltip is tips: Tooltip();
tips:setTarget(root: rootCol);
```

<!-- @before base:scrap:DecoratedTextInput -->
`DecoratedTextInput` wraps [TextInput] with optional leading/trailing prefix/suffix widgets or icons.
<!-- @after base:scrap:DecoratedTextInput -->
```spec
local DecoratedTextInput is dti: DecoratedTextInput(placeholder: 'Filter...');
```

<!-- @before base:scrap:NumberInput -->
`NumberInput` is a specialized numeric input field with validation, step increment/decrement buttons, and automatic clipboard support.
<!-- @after base:scrap:NumberInput -->
```spec
local NumberInput is ni: NumberInput(value: 14.0, minVal: 8.0, maxVal: 72.0);
```

<!-- @before base:scrap:TextCursor -->
`TextCursor` renders the blinking caret styled by `Theme:cursor` (`LineStyle`) inside text editing widgets.
<!-- @after base:scrap:TextCursor -->
```spec
local TextCursor is cur: TextCursor();
```

<!-- @before base:scrap:TextEditUtil -->
`TextEditUtil` provides shared word-boundary navigation (`wordLeftPos`, `wordRightPos`, `wordStartAt`, `wordEndAt`) and toolkit-backed clipboard helpers (`writeClipboard`, `readClipboard`) for all text widgets.
<!-- @after base:scrap:TextEditUtil -->
```spec
local Int is nextPos: TextEditUtil:shared:wordRightPos(text: 'hello world', pos: 0);
```

<!-- @before base:scrap:UndoHistory -->
`UndoHistory` manages bounded undo/redo stacks of [TextEditOp] snapshots with coalesced typing edits for [TextInput], [TextArea], and `TextView`.
<!-- @after base:scrap:UndoHistory -->
```spec
local UndoHistory is hist: UndoHistory();
```

<!-- @before base:scrap:TabBar -->
`TabBar` renders a horizontal or vertical strip of selectable, optionally `closable` and `draggable` tabs (`tabs`, `selectedIndex`, `onSelect`, `onCloseTab`, `onReorder`).
<!-- @after base:scrap:TabBar -->
```spec
local TabBar is tb: TabBar(tabs: Array(['Tab 1', 'Tab 2']), selectedIndex: 0, closable: true);
```

<!-- @before base:scrap:TabContainer -->
`TabContainer` pairs a [TabBar] on any `TabEdge` (`TOP`, `BOTTOM`, `LEFT`, `RIGHT`) with matching page `Node`s; use `setPages(...)` to update tabs and pages declaratively.
<!-- @after base:scrap:TabContainer -->
```spec
local TabContainer is tc: TabContainer(edge: TabEdge:TOP, titles: Array(['Main']), pages: Array([mainPage]));
```

<!-- @before base:scrap:MenuBar -->
`MenuBar` renders a top-level horizontal application menu bar (`File`, `View`, `Help`, etc.) composed from [MenuEntry] trees with keyboard shortcut badges (`Ctrl+O`, `Alt+F`).
<!-- @after base:scrap:MenuBar -->
```spec
local MenuBar is mb: MenuBar(menus: Array([MenuEntry(label: 'File', children: Array([MenuEntry(label: 'Exit', onSelect: {})]))]));
```

<!-- @before base:scrap:MenuEntry -->
`MenuEntry` models one item or submenu in a [MenuBar] or [MenuContext] (`label`, `kind`, `checked`, `enabled`, `shortcut`, `children`, `onSelect`).
<!-- @after base:scrap:MenuEntry -->
```spec
local MenuEntry is item: MenuEntry(label: 'Open...', shortcut: 'Ctrl+O', onSelect: {});
```

<!-- @before base:scrap:MenuDropdown -->
`MenuDropdown` renders the floating popup list of [MenuEntry] items opened from a [MenuBar] or [MenuContext].
<!-- @after base:scrap:MenuDropdown -->
```spec
# Opened automatically by MenuBar and MenuContext.
```

<!-- @before base:scrap:MenuContext -->
`MenuContext` is an overlay node (`ctxMenu:registerShared()`) that displays right-click context menus anywhere inside the window bounds.
<!-- @after base:scrap:MenuContext -->
```spec
local MenuContext is ctxMenu: MenuContext();
ctxMenu:registerShared();
```

<!-- @before base:scrap:DropdownBase -->
`DropdownBase` provides the shared popup trigger, keyboard navigation, and overlay positioning logic for [SelectDropdown], [ColorDropdown], [DateDropdown], and [TimeDropdown].
<!-- @after base:scrap:DropdownBase -->
```spec
# Use SelectDropdown, ColorDropdown, DateDropdown, or TimeDropdown directly.
```

<!-- @before base:scrap:SelectDropdown -->
`SelectDropdown` presents a single-choice dropdown list of string `options` with `selectedIndex` and `onSelect`.
<!-- @after base:scrap:SelectDropdown -->
```spec
local SelectDropdown is dd: SelectDropdown(options: Array(['Light', 'Dark']), selectedIndex: 0);
```

<!-- @before base:scrap:ColorSelector -->
`ColorSelector` provides an interactive HSV/RGB/Alpha color picker panel for selecting `Color` values.
<!-- @after base:scrap:ColorSelector -->
```spec
local ColorSelector is cs: ColorSelector();
```

<!-- @before base:scrap:ColorDropdown -->
`ColorDropdown` wraps [ColorSelector] in a compact trigger button + popup overlay.
<!-- @after base:scrap:ColorDropdown -->
```spec
local ColorDropdown is cd: ColorDropdown();
```

<!-- @before base:scrap:ColorSwatchHistory -->
`ColorSwatchHistory` tracks recently picked `Color` swatches for quick reuse in color pickers.
<!-- @after base:scrap:ColorSwatchHistory -->
```spec
local ColorSwatchHistory is hist: ColorSwatchHistory();
```

<!-- @before base:scrap:ColorSwatchDropdown -->
`ColorSwatchDropdown` pairs a swatch preview trigger with a popup palette + [ColorSwatchHistory].
<!-- @after base:scrap:ColorSwatchDropdown -->
```spec
local ColorSwatchDropdown is csd: ColorSwatchDropdown();
```

<!-- @before base:scrap:DateSelector -->
`DateSelector` renders an interactive calendar month/year grid backed by `DateTime`.
<!-- @after base:scrap:DateSelector -->
```spec
local DateSelector is ds: DateSelector();
```

<!-- @before base:scrap:DateDropdown -->
`DateDropdown` wraps [DateSelector] in a dropdown trigger + popup calendar.
<!-- @after base:scrap:DateDropdown -->
```spec
local DateDropdown is dd: DateDropdown();
```

<!-- @before base:scrap:LinearDateSelector -->
`LinearDateSelector` provides a compact horizontal/linear date stepper control.
<!-- @after base:scrap:LinearDateSelector -->
```spec
local LinearDateSelector is lds: LinearDateSelector();
```

<!-- @before base:scrap:TimeSelector -->
`TimeSelector` provides hour/minute/second selection controls for time-of-day input.
<!-- @after base:scrap:TimeSelector -->
```spec
local TimeSelector is ts: TimeSelector();
```

<!-- @before base:scrap:TimeDropdown -->
`TimeDropdown` wraps [TimeSelector] in a compact dropdown trigger + popup.
<!-- @after base:scrap:TimeDropdown -->
```spec
local TimeDropdown is td: TimeDropdown();
```

<!-- @before base:scrap:DialogButton -->
`DialogButton` configures one action button (`label`, `primary`, `onClick`) in a [Dialog] footer.
<!-- @after base:scrap:DialogButton -->
```spec
local DialogButton is ok: DialogButton(label: 'OK', primary: true, onClick: {});
```

<!-- @before base:scrap:DragDropState -->
`DragDropState` coordinates active drag payload, pointer coordinates, and hover target state between [Draggable] and [DropTarget] widgets.
<!-- @after base:scrap:DragDropState -->
```spec
local DragDropState is dnd: DragDropState();
```

<!-- @before base:scrap:Draggable -->
`Draggable` wraps a child `Node` to initiate a pointer drag using [DragDropState] and an optional [Gripper].
<!-- @after base:scrap:Draggable -->
```spec
local Draggable is drag: Draggable(state: dnd, child: Label(text: 'Drag me'));
```

<!-- @before base:scrap:DropTarget -->
`DropTarget` wraps a drop-zone `Node`, highlighting when a [Draggable] hovers and firing `onDrop` on release.
<!-- @after base:scrap:DropTarget -->
```spec
local DropTarget is dz: DropTarget(state: dnd, child: Panel(child: Label(text: 'Drop here')));
```

<!-- @before base:scrap:Gripper -->
`Gripper` draws a 6-dot drag handle indicator for reorderable cards, splitters, and [Draggable] items.
<!-- @after base:scrap:Gripper -->
```spec
local Gripper is g: Gripper();
```

<!-- @before base:scrap:MouseFollow -->
`MouseFollow` tracks pointer coordinates inside its bounds and draws an optional crosshair or follower badge.
<!-- @after base:scrap:MouseFollow -->
```spec
local MouseFollow is mf: MouseFollow(child: contentNode);
```

<!-- @before base:scrap:ParsedEvent -->
`ParsedEvent` normalizes raw `InputEvent` keyboard/pointer codes into convenient widget-level queries (`isCtrlC`, `isEnter`, etc.).
<!-- @after base:scrap:ParsedEvent -->
```spec
# Used internally by text and input widgets during onEvent.
```

<!-- @before base:scrap:VulkanViewport -->
`VulkanViewport` embeds an offscreen Vulkan 3D render target inside a Suit `Node` with optional interactive camera/scene rendering.
<!-- @after base:scrap:VulkanViewport -->
```spec
local VulkanViewport is vp: VulkanViewport();
```
<!-- @end -->
