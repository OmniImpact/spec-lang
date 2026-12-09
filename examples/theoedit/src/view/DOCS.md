# `theoedit:view` Symbol Guides

Pure CIMV `base:theo` frames and panels for TheoEdit.

<!-- @before theoedit:view:EditorFrame -->
`EditorFrame` composes `TopBar`, `EditorBody`, `MessagePanel` (when active), and `BottomActionBar` bound to `IEditorCoordinator`.
<!-- @after theoedit:view:EditorFrame -->
```spec
local EditorFrame is frame: (coord: editorCoord);
```
<!-- @end -->

<!-- @before theoedit:view:FileManagerFrame -->
`FileManagerFrame` renders the Open / Save As directory list, filename input, and Cancel/Open/Save footer bound to `IFileManagerCoordinator`.
<!-- @after theoedit:view:FileManagerFrame -->
```spec
local FileManagerFrame is fmFrame: (coord: fmCoord);
```
<!-- @end -->
