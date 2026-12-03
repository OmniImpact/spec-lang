# `base:data`

Structured data parsing, serialization, and application configuration.

## Key Types

- `Json` (+ `JsonNull`, `JsonBool`, `JsonNumber`, `JsonError`) — recursive-descent JSON parser (`parseObjectText`, `parseArrayText`) and serializer (`stringify`, `format`).
- `Csv` — CSV parser and formatter.
- `Xml` (+ `XmlNode`, `XmlError`) — XML parser and node tree.
- `BinaryWriter`, `BinaryReader`, `BinaryCodable`, `BinaryCodecRegistry`, `BinaryError` — binary serialization.
- `AppConfig` — cross-platform application config persistence.

## Example & Use Cases

```spec
merge [[String]] is using: [
	['base', 'data', as Json()],
	['base', 'struct', Map]
];

local Map of String to Any is obj: Json:parseObjectText(text: '{"theme":"dark","zoom":100}');
local String is theme: obj:getString(key: 'theme', default: 'light');
local String is out: Json:stringify(value: obj);
```
