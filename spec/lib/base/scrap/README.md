# `base:scrap`

Composable, theme-driven desktop UI widgets built on `base:suit` and `base:suit:layout`.

> Related guides: [Suit2 Runtime (`base:suit`)](../suit/README.md) · [Layout (`base:suit:layout`)](../suit/layout/README.md) · [Composite Views (`base:wardrobe`)](../wardrobe/README.md) · [Symbol Guides (`DOCS.md`)](DOCS.md)

---

## Key Types

### Text, Display & Actions
- [`Label`](Label.spec) — Single-line or word-wrapped themed text (`TextStyle` or `sizeMultiplier` + `bold` / `muted`).
- [`Button`](Button.spec) — Clickable button with hover/press animations, compact mode, close button, and drag payload support.
- [`Badge`](Badge.spec), [`Icon`](Icon.spec), [`ImageSvg`](ImageSvg.spec), [`Line`](Line.spec), [`Triangle`](Triangle.spec), [`Tooltip`](Tooltip.spec).
- [`ProgressBar`](ProgressBar.spec) — Determinate and `indeterminate` progress indicator.

### Inputs & Selectors
- [`TextInput`](TextInput.spec), [`DecoratedTextInput`](DecoratedTextInput.spec), [`TextArea`](TextArea.spec), [`NumberInput`](NumberInput.spec) — Single-line and multi-line editable text with [`TextCursor`](TextCursor.spec), [`UndoHistory`](UndoHistory.spec), and [`TextEditUtil`](TextEditUtil.spec).
- [`Checkbox`](Checkbox.spec), [`Switch`](Switch.spec), [`RadioButton`](RadioButton.spec), [`RadioGroup`](RadioGroup.spec), [`Slider`](Slider.spec), [`Spinner`](Spinner.spec).
- [`SelectDropdown`](SelectDropdown.spec), [`ColorDropdown`](ColorDropdown.spec), [`ColorSwatchDropdown`](ColorSwatchDropdown.spec), [`DateDropdown`](DateDropdown.spec), [`TimeDropdown`](TimeDropdown.spec).

### Containers, Menus, Dialogs & Scroll
- [`Panel`](Panel.spec), [`Section`](Section.spec), [`SectionH`](SectionH.spec), [`SectionV`](SectionV.spec), [`Accordion`](Accordion.spec), [`Bar`](Bar.spec).
- [`ScrollView`](ScrollView.spec) — Smooth-scrolling viewport with end-caps and jump buttons.
- [`MenuBar`](MenuBar.spec), [`MenuContext`](MenuContext.spec), [`MenuDropdown`](MenuDropdown.spec), [`MenuEntry`](MenuEntry.spec), [`MenuEntryKind`](MenuEntryKind.spec).
- [`Dialog`](Dialog.spec), [`DialogButton`](DialogButton.spec), [`TabBar`](TabBar.spec), [`TabContainer`](TabContainer.spec), [`TabEdge`](TabEdge.spec).
- [`Draggable`](Draggable.spec), [`DropTarget`](DropTarget.spec), [`Gripper`](Gripper.spec), [`VulkanViewport`](VulkanViewport.spec).
