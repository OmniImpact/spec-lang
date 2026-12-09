# `theoedit:model` Symbol Guides

Pure domain models for documents and directory listings.

<!-- @before theoedit:model:EditorDocument -->
`EditorDocument` holds the active file path, text buffer, and dirty flag with zero I/O or UI dependencies.
<!-- @after theoedit:model:EditorDocument -->
```spec
local EditorDocument is doc: (filePath: 'notes.txt', text: 'hello', dirty: false);
doc:updateText(nextText: 'hello world');
doc:markSaved(path: 'notes.txt');
```
<!-- @end -->
