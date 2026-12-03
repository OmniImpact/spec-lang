# `base:data` Symbol Guides

Detailed usage notes and runnable examples for `Json`, `BinaryWriter`/`BinaryReader`, `AppConfig`, `Csv`, and `Xml`.

<!-- @before base:data:Json:parseObjectText -->
Use `Json:parseObjectText` when decoding a JSON object string into a typed `Map of String to Any` without manual token iteration.
<!-- @after base:data:Json:parseObjectText -->
```spec
merge [[String]] is using: [
	['base', 'data', as Json()],
	['base', 'struct', Map]
];

local Map of String to Any is cfg: Json:parseObjectText(text: '{"theme":"dark","zoom":125}');
local String is theme: cfg:getString(key: 'theme', default: 'light');
local Int is zoom: cfg:getInt(key: 'zoom', default: 100);
```

<!-- @before base:data:Json:parseMapResult -->
Parses JSON text into a `Result of Map of String to Any to JsonError`, returning structured syntax error coordinates on malformed input.
<!-- @after base:data:Json:parseMapResult -->
```spec
merge [[String]] is using: [
	['base', 'core', Result],
	['base', 'data', [Json, JsonError]]
];

match(on: Json():parseMapResult(text: '{"name":"spec"}'), when: [
	Result:Ok: local Function(Map of String to Any is m){
		local String is name: m:getString(key: 'name', default: '');
	},
	Result:Err: local Function(SpecError of JsonError is _e){}
]);
```

<!-- @before base:data:BinaryWriter:writeString -->
`BinaryWriter` writes length-prefixed UTF-8 strings cleanly for binary caches and protocol payloads.
<!-- @after base:data:BinaryWriter:writeString -->
```spec
merge [[String]] is using: [
	['base', 'data', [BinaryWriter, BinaryReader]]
];

local BinaryWriter is w: BinaryWriter(initialCapacity: 256);
w:writeString(s: 'SPDX');
w:writeUVarint(v: 4);
local String is bytes: w:toString();
w:dispose();

local BinaryReader is r: BinaryReader:fromString(data: bytes);
local String is magic: r:readStringOr(default: '');
local Int is ver: r:readUVarintOr(default: 0);
r:dispose();
```

<!-- @before base:data:AppConfig:saveMap -->
Formats `obj` as indented JSON and writes it to the platform-appropriate per-app configuration directory (`Uri:appConfigDir`).
<!-- @after base:data:AppConfig:saveMap -->
```spec
merge [[String]] is using: [
	['base', 'data', AppConfig],
	['base', 'struct', Map]
];

local AppConfig is cfg: AppConfig(appName: 'myapp', fileName: 'settings.json');
cfg:saveMap(obj: ['theme': 'dark', 'fontSize': 14]);
local Map of String to Any is loaded: cfg:loadMap();
```
<!-- @end -->

<!-- @before base:data:BinaryReader:fromBytes -->
Reads typed primitives (`readByte`, `readI32`, `readString`, `readBool`) safely as `Result` values from a `BinaryWriter` buffer or byte array.
<!-- @after base:data:BinaryReader:fromBytes -->
```spec
local BinaryWriter is w: BinaryWriter();
w:writeI32(v: 42);
local BinaryReader is r: BinaryReader:fromBytes(bytes: w:toBytes());
if({ r:hasMore() }, {
	local Result of Int to BinaryError is num: r:readI32();
});
r:dispose();
w:dispose();
```

<!-- @before base:data:Xml:parse -->
Parses an XML document into an `XmlNode` tree wrapped in `Result`, or use `parseOrEmpty` / `parseHtml` and query tags via `firstByTag` / `findByTag`.
<!-- @after base:data:Xml:parse -->
```spec
local Xml is xml: Xml();
local XmlNode is root: xml:parseOrEmpty(input: '<book id="1"><title>Spec</title></book>');
local XmlNode is titleNode: root:firstByTag(tagName: 'title');
local String is titleText: titleNode:textContent();
```

<!-- @before base:data:Csv:parse -->
Parses RFC 4180 CSV text into `Array of Array of String` rows and serializes rows back via `stringify`.
<!-- @after base:data:Csv:parse -->
```spec
local Csv is csv: Csv();
local Array of Array of String is rows: csv:parse(text: 'name,score\nAlice,98');
local String is out: csv:stringify(rows: rows);
```
<!-- @end -->

<!-- @before base:data:Json -->
`Json` parses and serializes JSON values (`parseMapResult`, `parseArrayResult`, `stringify`, typed getters `getString`, `getInt`, `getFloat`, `getBool`). Prefer `parseMapResult` / `parseArrayResult` so malformed input is handled via `Result` rather than silent defaults.
<!-- @after base:data:Json -->
```spec
local String is out: Json():stringify(value: ['ok': true, 'count': 3]);
```

<!-- @before base:data:JsonNumber -->
`JsonNumber` preserves the raw text representation of a parsed JSON number alongside `toInt(default:)`, `toFloat(default:)`, and `isFloating()` so precision is not lost before you convert.
<!-- @after base:data:JsonNumber -->
```spec
local JsonNumber is jn: JsonNumber(rawText: '42', isFloating: false);
local Int is n: jn:toInt(default: 0);
```

<!-- @before base:data:JsonBool -->
`JsonBool` wraps a JSON boolean literal (`true` / `false`) for AST construction and `Json:stringify`.
<!-- @after base:data:JsonBool -->
```spec
local JsonBool is jb: JsonBool(value: true);
local Boolean is b: jb:value();
```

<!-- @before base:data:JsonNull -->
`JsonNull` represents the JSON `null` singleton value (`Json():nullValue()`) when building maps or arrays for serialization.
<!-- @after base:data:JsonNull -->
```spec
local JsonNull is jnull: Json():nullValue();
```

<!-- @before base:data:BinaryWriter -->
`BinaryWriter` serializes Spec primitives (`writeByte`, `writeBool`, `writeI32`, `writeI64`, `writeUVarint`, `writeVarint`, `writeFloat`, `writeString`) and tagged values into a compact binary stream for caches and protocols. Always pair with `dispose()` when done.
<!-- @after base:data:BinaryWriter -->
```spec
local BinaryWriter is bw: BinaryWriter();
bw:writeString(s: 'SPDX');
bw:writeI32(v: 4);
bw:dispose();
```

<!-- @before base:data:BinaryReader -->
`BinaryReader` decodes binary streams produced by [BinaryWriter] (`fromString`, `fromBuf`, `fromBytes`) returning `Result of T to BinaryError` so truncated or corrupt inputs never crash.
<!-- @after base:data:BinaryReader -->
```spec
local BinaryReader is br: BinaryReader:fromBytes(bytes: byteArr);
local Int is rem: br:remaining();
br:dispose();
```

<!-- @before base:data:BinaryCodable -->
`BinaryCodable` is the serialization interface (`writeBinary(writer:)`) allowing custom classes to encode themselves into a [BinaryWriter].
<!-- @after base:data:BinaryCodable -->
```spec
# Implement BinaryCodable:writeBinary(BinaryWriter is writer) on serializable models.
```

<!-- @before base:data:BinaryCodecRegistry -->
`BinaryCodecRegistry` registers named binary decoders (`register(typeName:, decoder:)`) so [BinaryReader] can reconstruct custom [BinaryCodable] classes by type tag.
<!-- @after base:data:BinaryCodecRegistry -->
```spec
local Boolean is hasCodec: BinaryCodecRegistry:has(typeName: 'MyType');
```

<!-- @before base:data:Xml -->
`Xml` parses XML and tolerant HTML documents (`parse`, `parseOrEmpty`, `parseHtml`) into [XmlNode] trees. Use `parse` for strict `Result` error reporting, or `parseOrEmpty` for SVG/config fragments.
<!-- @after base:data:Xml -->
```spec
local XmlNode is svg: Xml():parseOrEmpty(input: '<svg viewBox="0 0 16 16"></svg>');
```

<!-- @before base:data:XmlNode -->
`XmlNode` represents an XML element or text node, supporting attribute inspection (`attr`, `hasAttr`), tree queries (`firstByTag`, `findByTag`), text extraction (`textContent`, `visibleText`), and serialization (`toXmlString`).
<!-- @after base:data:XmlNode -->
```spec
local XmlNode is el: XmlNode:element(tag: 'item');
el:addChild(node: XmlNode:textNode(text: 'hello'));
local String is xmlStr: el:toXmlString();
```

<!-- @before base:data:Csv -->
`Csv` parses and serializes comma-separated (or custom-delimiter) tabular text (`parse`, `stringify`), handling quoted fields and escaped quotes cleanly.
<!-- @after base:data:Csv -->
```spec
local Array of Array of String is rows: Csv():parse(text: 'a,b\n1,2');
```

<!-- @before base:data:AppConfig -->
`AppConfig` persists per-application JSON configuration files under `Uri():appConfigDir(appName:)` (`loadMap`, `saveMap`, `loadText`, `saveText`), automatically creating directories and supporting legacy fallback paths.
<!-- @after base:data:AppConfig -->
```spec
local AppConfig is cfg: AppConfig(appName: 'myapp', fileName: 'settings.json');
local Map of String to Any is data: cfg:loadMap();
cfg:saveMap(obj: ['theme': 'dark']);
```
<!-- @end -->
