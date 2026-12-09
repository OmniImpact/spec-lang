# HelloWorld (`examples/helloworld`)

Minimal Spec CLI application demonstrating package namespaces, `merge [[String]] is using:`, `base:cli:Cli`, `base:sys:Output`, string interpolation, and `specunit` testing.

## Build & Test

```bash
bin/specbuild examples/helloworld/helloworld.json
bin/specunit -t examples/helloworld/tests
bin/speclint -t examples/helloworld/src -t examples/helloworld/tests
```

## Usage & CLI Options

```bash
helloworld [options]
```

| Flag | Argument | Default | Description |
|---|---|---|---|
| `-n`, `--name` | `name` | `User` | Name to greet |
| `-h`, `--help` | — | — | Show CLI usage and options |

### Examples

```bash
# Default greeting ("Hello User")
bin/helloworld

# Custom name
bin/helloworld --name=Spec
bin/helloworld -n Alice
```
