# `theoedit:coordinator:interfaces` Symbol Guides

CIMV interface contracts hoisted into [EditorFrame] and [FileManagerFrame].

<!-- @before theoedit:coordinator:interfaces:IEditorCoordinator -->
`IEditorCoordinator` exposes reactive `TextEmitter` / `EnumEmitter` streams and workflow intent methods (`triggerSave`, `triggerSaveAs`, `triggerOpen`, `triggerQuit`, `triggerPrompt*`) so `EditorFrame` remains a pure boundary.
<!-- @after theoedit:coordinator:interfaces:IEditorCoordinator -->
```spec
# Inside EditorFrame:ui()
BottomActionBar(onSave: coord:triggerSave, onOpen: coord:triggerOpen, onQuit: coord:triggerQuit)
```
<!-- @end -->

<!-- @before theoedit:coordinator:interfaces:IFileManagerCoordinator -->
`IFileManagerCoordinator` decouples `FileManagerFrame` from `DirectoryScanner` and `PathTransformer`, exposing `entries()`, `fileName()`, `headerTitle()`, and list/input intent methods.
<!-- @after theoedit:coordinator:interfaces:IFileManagerCoordinator -->
```spec
# Inside FileManagerFrame:ui()
ListView:fromEmitter(items: coord:entries(), onActivate: coord:activateEntry, onSelectChange: coord:selectEntry)
```
<!-- @end -->
