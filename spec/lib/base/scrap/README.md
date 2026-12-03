# `base:scrap`

Standard Suit2 UI widget library: buttons, text inputs, menus, tabs, scroll containers, pickers, dialogs, and overlays.

## Widget Categories

- **Basic Display & Containers**: [Label](Label.spec), [Panel](Panel.spec), [Bar](Bar.spec), [SectionH](SectionH.spec), [SectionV](SectionV.spec), [Accordion](Accordion.spec), [ScrollView](ScrollView.spec), [Line](Line.spec), [Badge](Badge.spec), [Icon](Icon.spec), [ImageSvg](ImageSvg.spec).
- **Buttons & Toggles**: [Button](Button.spec), [Checkbox](Checkbox.spec), [Switch](Switch.spec), [RadioButton](RadioButton.spec), [RadioGroup](RadioGroup.spec), [Slider](Slider.spec).
- **Text Editing**: [TextInput](TextInput.spec), [DecoratedTextInput](DecoratedTextInput.spec), [TextArea](TextArea.spec), [NumberInput](NumberInput.spec), [UndoHistory](UndoHistory.spec), [TextEditUtil](TextEditUtil.spec) (with automatic OS clipboard via `SuitClipboard`).
- **Tabs & Menus**: [TabBar](TabBar.spec), [TabContainer](TabContainer.spec), [MenuBar](MenuBar.spec), [MenuEntry](MenuEntry.spec), [MenuContext](MenuContext.spec).
- **Pickers & Dialogs**: [SelectDropdown](SelectDropdown.spec), [ColorSelector](ColorSelector.spec), [ColorDropdown](ColorDropdown.spec), [DateSelector](DateSelector.spec), [TimeSelector](TimeSelector.spec), [Dialog](Dialog.spec), [DialogButton](DialogButton.spec), [Tooltip](Tooltip.spec).
- **Progress & Drag-and-Drop**: [ProgressBar](ProgressBar.spec), [Spinner](Spinner.spec), [DragDropState](DragDropState.spec), [Draggable](Draggable.spec), [DropTarget](DropTarget.spec), [VulkanViewport](VulkanViewport.spec).

## Examples

### Search Header with Tabbed Content

```spec
merge [[String]] is using: [
	['base', 'suit', 'layout', [Node, Column, Row, Align]],
	['base', 'scrap', [TextInput, Button, TabContainer, TabEdge, Label]]
];

local TextInput is searchBox: TextInput(placeholder: 'Search...', clearable: true);
local TabContainer is tabs: TabContainer(
	edge: TabEdge:TOP,
	closable: true,
	titles: Array(['Home']),
	pages: Array([Label(text: 'Welcome') as Node])
);
```

### Modal Confirmation Dialog

```spec
local BoolEmitter is openDlg: BoolEmitter(initial: false);
local Dialog is dlg: Dialog(
	title: 'Confirm',
	open: openDlg,
	theme: theme,
	content: Label(text: 'Save changes before closing?'),
	buttons: Array([DialogButton(label: 'Save', primary: true, onClick: { openDlg:emit(value: false); })])
);
app:addDialog(dlg: dlg);
```
