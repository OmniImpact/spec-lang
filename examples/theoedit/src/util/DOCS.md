# `theoedit:util` Symbol Guides

Stateless helpers, storage/scanner adapters, focus/mode enums, and `held` UI strings.

<!-- @before theoedit:util:PathTransformer -->
`PathTransformer` formats document window titles (`[untitled]`, `name *`) and resolves parent, child, and target file paths.
<!-- @after theoedit:util:PathTransformer -->
```spec
local PathTransformer is paths: ();
local String is title: paths:formatDocumentTitle(filePath: 'app.spec', dirty: true); # "app.spec *"
```
<!-- @end -->
