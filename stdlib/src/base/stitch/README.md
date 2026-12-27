# `base:stitch`

Declarative reactive widget wrappers over `base:scrap` and `base:suit`, binding `base:signal` emitters (`TextEmitter`, `BoolEmitter`, `IntEmitter`, `FloatEmitter`) directly to UI controls and containers.

## Architecture

- [`SuitView`](SuitView.spec) — Base view mixin re-exporting common Suit layout containers, Scrap controls, and Stitch reactive wrappers.
- [`StitchBind`](StitchBind.spec) — Shared signal subscription helpers connecting emitters to widget state and redraw requests.
- **Reactive Controls:** `Button`, `Clickable`, `Checkbox`, `RadioButton`, `RadioGroup`, `TextInput`, `NumberInput`, `Slider`, `Toggle`, `ProgressBar`, `Spinner`, `Badge`, `Label`, `Icon`, `ImageSvg`, `ColorSelector`, `DateSelector`, `DropdownBase`, `MenuBar`, `MenuContext`, `TabBar`, `ScrollView`, `Accordion`, `Dialog`, `Panel`, `Section`, `SectionH`, `SectionV`, `Bar`, `Draggable`, `DropTarget`, `MouseFollow`, and reactive `Chart` + chart layer wrappers (`GridLayer`, `AnnotationLayer`, `LineLayer`, `StackedLineLayer`, `BarLayer`, `ArcGaugeLayer`).
