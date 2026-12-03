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
