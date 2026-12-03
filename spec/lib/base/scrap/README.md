# `base:scrap`

Composable desktop GUI widget library built on `base:suit` and `base:fabric`.

## Key Types

- **Core Controls**: `Button`, `Label`, `Icon`, `ImageSvg`, `Badge`, `Switch`, `Checkbox`, `RadioButton`, `RadioGroup`, `Slider`, `Spinner`, `ProgressBar`.
- **Text & Input**: `TextInput`, `DecoratedTextInput`, `NumberInput`, `TextArea`, `TextCursor`, `TextEditOp`, `TextEditUtil`, `UndoHistory`.
- **Containers & Navigation**: `Panel`, `Bar`, `ScrollView`, `TabBar`, `TabContainer`, `Accordion`, `Dialog`, `DialogButton`, `Tooltip`.
- **Menus & Pickers**: `MenuBar`, `MenuEntry`, `MenuEntryKind`, `MenuContext`, `MenuDropdown`, `SelectDropdown`, `ColorSelector`, `ColorDropdown`, `ColorSwatchDropdown`, `DateSelector`, `DateDropdown`, `TimeSelector`, `TimeDropdown`.
- **Drag/Drop & 3D**: `Draggable`, `DropTarget`, `DragDropState`, `Gripper`, `VulkanViewport`.

## Use Cases

Compose widgets inside `base:suit:layout` containers (`Column`, `Row`, `NavStack`) and `Dialog` windows, keeping sections in small `local Function of Node` builders.
