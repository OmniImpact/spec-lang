# HelloWorld

Minimal Spec CLI application demonstrating package namespaces, `merge [[String]] is using:`, `base:cli:Cli`, `base:sys:Output`, and `specunit` testing.

## Build, Run & Test

```bash
bin/specbuild examples/helloworld/helloworld.json
bin/helloworld --name=Spec
bin/specunit --spec=bin/spec --tests=examples/helloworld/tests
```
