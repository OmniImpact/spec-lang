# `helloworld` Symbol Guides

Minimal Spec CLI application demonstrating package namespaces, `Cli`, and `Output`.

<!-- @before helloworld:HelloWorld -->
`HelloWorld` parses `--name` via `base:cli:Cli` (`cli.json`), delegates formatting to [Greeter], and prints the result with `base:sys:Output`.
<!-- @after helloworld:HelloWorld -->
```bash
bin/specbuild examples/helloworld/helloworld.json
bin/helloworld --name=Spec
```
<!-- @end -->

<!-- @before helloworld:Greeter:greet -->
Formats a greeting string from `greeting` and `name` using Spec string interpolation.
<!-- @after helloworld:Greeter:greet -->
```spec
local Greeter is g: ();
local String is msg: g:greet(greeting: 'Hello', name: 'World');
```
<!-- @end -->
