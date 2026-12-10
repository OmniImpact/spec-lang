# `base:data`

Structured data parsing, high-speed binary serialization, and cross-platform application configuration persistence.

> Related guides: [Core (`base:core`)](../core/README.md) · [Collections (`base:struct`)](../struct/README.md) · [Filesystem (`base:sys`)](../sys/README.md) · [Symbol Guides (`DOCS.md`)](DOCS.md)

---

## Key Types

### JSON, CSV & XML
- [`Json`](Json.spec) — Recursive-descent JSON parser (`parseObjectText`, `parseArrayText`, `parseMapResult`) and serializer (`stringify`, `format`). Paired with [`JsonNull`](JsonNull.spec), [`JsonBool`](JsonBool.spec), [`JsonNumber`](JsonNumber.spec), and [`JsonError`](JsonError.spec).
- [`JsonMapper`](JsonMapper.spec), [`JsonModel`](JsonModel.spec), & [`JsonMapOptions`](JsonMapOptions.spec) — Deterministic reflection-driven auto-mapper that deserializes JSON objects directly into typed Spec model classes with strict type checking, no-null enforcement, authoritative field-name overrides, required-field validation, and non-blocking strict-violation callbacks.
- [`Csv`](Csv.spec) — RFC-compliant CSV parser and formatter.
- [`Xml`](Xml.spec) — XML parser producing a navigable [`XmlNode`](XmlNode.spec) tree, with typed [`XmlError`](XmlError.spec).

### Binary Serialization
- [`BinaryWriter`](BinaryWriter.spec) & [`BinaryReader`](BinaryReader.spec) — High-speed binary encoder/decoder supporting varints, fixed-width integers, UTF-8 strings, `Array`, `Map`, [`Buf`](../sys/Buf.spec), and object graphs.
- [`BinaryCodable`](BinaryCodable.spec), [`BinaryCodecRegistry`](BinaryCodecRegistry.spec), and [`BinaryError`](BinaryError.spec) — Extensible custom binary codec protocol and error enum.

### Application Configuration
- [`AppConfig`](AppConfig.spec) — Cross-platform per-app config persistence rooted under [`Uri:appConfigDir`](../sys/Uri.spec) (`loadText`, `saveText`, `loadMap`, `saveMap`).

---

## Examples

### Parsing and Formatting JSON

```spec
merge [[String]] is using: [
	['base', 'data', as Json()],
	['base', 'struct', Map]
];

local Map of String to Any is obj: Json:parseObjectText(text: '{"theme":"dark","zoom":100}');
local String is theme: obj:getString(key: 'theme', default: 'light');
local String is out: Json:stringify(value: obj);
```

### Binary Index Persistence

```spec
merge [[String]] is using: [
	['base', 'data', [BinaryWriter, BinaryReader]]
];

local BinaryWriter is w: BinaryWriter(initialCapacity: 256);
w:writeString(s: 'SPDX');
w:writeUVarint(v: 2);
local String is raw: w:toString();
w:dispose();

local BinaryReader is r: BinaryReader:fromString(data: raw);
local String is magic: r:readStringOr(default: '');
local Int is version: r:readUVarintOr(default: 0);
r:dispose();
```
