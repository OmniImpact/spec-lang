# `theoedit:coordinator` Symbol Guides

CIMV Coordinators managing editor workflow, unsaved-change prompts, and file-manager navigation.

<!-- @before theoedit:coordinator:EditorCoordinator -->
`EditorCoordinator` owns reactive `base:signal` emitters (`title`, `currentPath`, `content`, `status`, `messageText`, `focus`) and coordinates file loading, saving, dirty prompts, and `FileManagerCoordinator` dialogs.
<!-- @after theoedit:coordinator:EditorCoordinator -->
```spec
local EditorCoordinator is coord: (filePath: 'notes.txt');
coord:onTextChanged(nextText: 'updated');
coord:triggerSave();
```
<!-- @end -->

<!-- @before theoedit:coordinator:FileManagerCoordinator -->
`FileManagerCoordinator` drives Open and Save As directory scanning (`DirectoryScanner`), path resolution (`PathTransformer`), and `ListEmitter` / `TextEmitter` state.
<!-- @after theoedit:coordinator:FileManagerCoordinator -->
```spec
local FileManagerCoordinator is fmCoord: (mode: FileDialogMode:OPEN, initialDir: '.');
fmCoord:activateEntry(entry: 'README.md');
```
<!-- @end -->
