#! specunit: suite

Class of SpecUnitTest is TestBinarySerialization{
	merge [[String]] is using: [
		['specunit', [SpecUnitTest, as Assert()]],
		['base', 'core', Result],
		['base', 'core', SpecError],
		['base', 'sys', as Conditional()],
		['base', 'sys', as Mem()],
		['base', 'sys', as File()],
		['base', 'sys', as Introspection()],
		['base', 'struct', Array],
		['base', 'struct', Map],
		['base', 'data', [BinaryError, BinaryCodable, BinaryCodecRegistry, BinaryWriter, BinaryReader]]
	];

	Function is testPrimitivesAndHeaderRoundTrip(){
		local BinaryWriter is w: BinaryWriter();
		w:writeHeader(magic: 'SPCB', version: 3);
		w:writeByte(v: 255);
		w:writeBool(v: true);
		w:writeBool(v: false);
		w:writeI32(v: -123456);
		w:writeI64(v: 9876543210123);
		w:writeUVarint(v: 300);
		w:writeVarint(v: -42);
		w:writeVarint(v: 1000000);
		w:writeFloat(v: -3.14159);
		w:writeString(s: 'hello spec binary');
		w:writeString(s: '');

		local String is blob: w:toString();
		Assert:areEqualInt(w:length(), blob:byteLength());
		w:dispose();

		local BinaryReader is r: BinaryReader:fromString(data: blob);
		local Result of Int to BinaryError is hdr: r:readHeader(expectedMagic: 'SPCB');
		local Int is ver: Conditional:match(on: hdr, when: [
			Result:Ok: local Function of Int(Int is val){ return val; },
			Result:Err: local Function of Int(SpecError of BinaryError is e){ return 0; }
		]);
		Assert:areEqualInt(3, ver);
		Assert:areEqualInt(255, r:readByteOr(default: 0));
		Assert:isTrue(r:readBoolOr(default: false));
		Assert:isFalse(r:readBoolOr(default: true));
		Assert:areEqualInt(-123456, r:readI32Or(default: 0));
		Assert:areEqualInt(9876543210123, r:readI64Or(default: 0));
		Assert:areEqualInt(300, r:readUVarintOr(default: 0));
		Assert:areEqualInt(-42, r:readVarintOr(default: 0));
		Assert:areEqualInt(1000000, r:readVarintOr(default: 0));
		local Float is f: r:readFloatOr(default: 0.0);
		Assert:isTrue(f < -3.1415 && f > -3.1416);
		Assert:areEqualString('hello spec binary', r:readStringOr(default: ''));
		Assert:areEqualString('', r:readStringOr(default: 'x'));
		Assert:isFalse(r:hasMore());
		r:dispose();
	}

	Function is testContainersAndBytesRoundTrip(){
		local BinaryWriter is w: BinaryWriter();
		local Array of Int is nums: Array([10, -20, 300000, 0]);
		local Array of String is strs: Array(['alpha', 'beta', 'gamma']);
		local Map of String to Int is counts: ['a': 1, 'b': -50, 'c': 99999];

		w:writeArray(arr: nums);
		w:writeArray(arr: strs);
		w:writeMap(map: counts);

		local Array of Int is rawBytes: w:toArray();
		w:dispose();

		local BinaryReader is r: BinaryReader:fromBytes(bytes: rawBytes);
		local Array of Any is numsOut: r:readArrayOr();
		Assert:areEqualInt(4, numsOut:length());
		Assert:areEqualInt(10, Mem:objToAddr(obj: numsOut:get(index: 0, default: Mem:scalarToAny(val: 0))));
		Assert:areEqualInt(-20, Mem:objToAddr(obj: numsOut:get(index: 1, default: Mem:scalarToAny(val: 0))));
		Assert:areEqualInt(300000, Mem:objToAddr(obj: numsOut:get(index: 2, default: Mem:scalarToAny(val: 0))));

		local Array of Any is strsOut: r:readArrayOr();
		Assert:areEqualInt(3, strsOut:length());
		Assert:areEqualString('beta', strsOut:get(index: 1, default: '') as String);

		local Map of Any to Any is countsOut: r:readMapOr();
		Assert:areEqualInt(1, Mem:objToAddr(obj: countsOut:get(key: 'a', default: Mem:scalarToAny(val: 0))));
		Assert:areEqualInt(-50, Mem:objToAddr(obj: countsOut:get(key: 'b', default: Mem:scalarToAny(val: 0))));
		Assert:areEqualInt(99999, Mem:objToAddr(obj: countsOut:get(key: 'c', default: Mem:scalarToAny(val: 0))));
		r:dispose();
	}

	Function is testIntrospectedPlainObjectRoundTrip(){
		local PlainModel is leaf: PlainModel();
		leaf:id: 7;
		leaf:score: 9.5;
		leaf:active: false;
		leaf:label: 'nested';
		leaf:tags: Array(['leaf']);

		local Array of PlainModel is kids: Array();
		kids:add(item: leaf);
		local PlainModel is root: PlainModel();
		root:id: 42;
		root:score: 123.25;
		root:active: true;
		root:label: 'root-doc';
		root:tags: Array(['base:data', 'binary']);
		root:children: kids;

		local BinaryWriter is w: BinaryWriter();
		w:writeObject(obj: root);
		local String is encoded: w:toString();
		w:dispose();

		local BinaryReader is r: BinaryReader:fromString(data: encoded);
		local Any is decodedAny: r:readAnyOr();
		Assert:isFalse(r:hasError());
		r:dispose();

		local PlainModel is decoded: decodedAny as PlainModel;
		Assert:areEqualInt(42, decoded:id);
		Assert:isTrue(decoded:score > 123.2 && decoded:score < 123.3);
		Assert:isTrue(decoded:active);
		Assert:areEqualString('root-doc', decoded:label);
		Assert:areEqualInt(2, decoded:tags:length());
		Assert:areEqualString('binary', decoded:tags:get(index: 1, default: ''));
		Assert:areEqualInt(1, decoded:children:length());
		local PlainModel is decodedLeaf: decoded:children:get(index: 0, default: PlainModel());
		Assert:areEqualInt(7, decodedLeaf:id);
		Assert:areEqualString('nested', decodedLeaf:label);
	}

	Function is testBinaryCodableAndRegistryRoundTrip(){
		local String is cname: Introspection:typeIdentity(obj: CustomModel());
		BinaryCodecRegistry:register(
			typeName: cname,
			decoder: local Function of Any(BinaryReader is r){
				local String is k: r:readStringOr(default: '');
				local Int is rev: r:readVarintOr(default: 0);
				return CustomModel(key: k, revision: rev) as Any;
			}
		);

		local CustomModel is orig: CustomModel(key: 'doc-index', revision: 14);
		local BinaryWriter is w: BinaryWriter();
		w:writeAny(value: orig);
		local String is data: w:toString();
		w:dispose();

		local BinaryReader is r: BinaryReader:fromString(data: data);
		local CustomModel is restored: r:readAnyOr() as CustomModel;
		Assert:isFalse(r:hasError());
		r:dispose();

		Assert:areEqualString('doc-index', restored:key);
		Assert:areEqualInt(14, restored:revision);
	}

	Function is testCyclicGraphWithObjectRefs(){
		local PlainModel is a: PlainModel();
		a:id: 1;
		a:label: 'A';
		local PlainModel is b: PlainModel();
		b:id: 2;
		b:label: 'B';
		b:children:add(item: a);
		a:children:add(item: b);

		local BinaryWriter is w: BinaryWriter(useRefs: true);
		w:writeObject(obj: a);
		local String is data: w:toString();
		w:dispose();

		local BinaryReader is r: BinaryReader:fromString(data: data);
		local PlainModel is aOut: r:readAnyOr() as PlainModel;
		Assert:isFalse(r:hasError());
		r:dispose();

		Assert:areEqualString('A', aOut:label);
		local PlainModel is bOut: aOut:children:get(index: 0, default: PlainModel());
		Assert:areEqualString('B', bOut:label);
		local PlainModel is backToA: bOut:children:get(index: 0, default: PlainModel());
		Assert:isTrue(Mem:objToAddr(obj: backToA) == Mem:objToAddr(obj: aOut));
	}

	Function is testErrorsAndFilePersistence(){
		# Error: EOF
		local BinaryReader is rEof: BinaryReader:fromString(data: '');
		local Result of Int to BinaryError is eofRes: rEof:readI32();
		Assert:areEqualInt(1, eofRes:ordinal());
		rEof:dispose();

		# Error: bad header
		local BinaryReader is rHdr: BinaryReader:fromString(data: 'BAD!1234');
		local Result of Int to BinaryError is hdrRes: rHdr:readHeader(expectedMagic: 'SPCB');
		Assert:areEqualInt(1, hdrRes:ordinal());
		rHdr:dispose();

		# Error: type mismatch
		local BinaryWriter is w: BinaryWriter();
		w:writeString(s: 'not-an-array');
		local String is wrongData: w:toString();
		w:dispose();
		local BinaryReader is rMis: BinaryReader:fromString(data: wrongData);
		local Result of Array of Any to BinaryError is misRes: rMis:readArray();
		Assert:areEqualInt(1, misRes:ordinal());
		rMis:dispose();

		# File round-trip with binary payload containing embedded 0x00 bytes
		local BinaryWriter is fw: BinaryWriter();
		fw:writeHeader(magic: 'SPCB', version: 1);
		fw:writeI32(v: 0);
		fw:writeString(s: 'persisted');
		local String is payload: fw:toString();
		fw:dispose();

		local String is tmpPath: '/tmp/spec_binary_test.spcb';
		Assert:isTrue(File:fileWrite(path: tmpPath, content: payload, onSuccess: {}, onError: {}));
		local String is loaded: File:fileRead(path: tmpPath, onSuccess: {}, onError: {});
		local BinaryReader is fr: BinaryReader:fromString(data: loaded);
		Assert:areEqualInt(1, fr:readHeaderOr(expectedMagic: 'SPCB', default: 0));
		Assert:areEqualInt(0, fr:readI32Or(default: -1));
		Assert:areEqualString('persisted', fr:readStringOr(default: ''));
		fr:dispose();
	}

	Function is testBinaryWriterAndReaderDestroy(){
		local BinaryWriter is w: BinaryWriter();
		w:writeHeader(magic: 'SPCB', version: 1);
		w:writeString(s: 'cleanup');
		local String is blob: w:toString();
		w:destroy();
		w:destroy();

		local BinaryReader is r: BinaryReader:fromString(data: blob);
		Assert:areEqualInt(1, r:readHeaderOr(expectedMagic: 'SPCB', default: 0));
		Assert:areEqualString('cleanup', r:readStringOr(default: ''));
		r:destroy();
		r:destroy();
	}
}

Class is PlainModel{
	merge [[String]] is using: [
		['base', 'sys', as Mem()],
		['base', 'struct', Array]
	];

	Int is id: 0;
	Float is score: 0.0;
	Boolean is active: false;
	String is label: '';
	Array of String is tags: Array();
	Array of PlainModel is children: Array();
}

Class of BinaryCodable is CustomModel{
	merge [[String]] is using: [
		['base', 'data', BinaryCodable],
		['base', 'data', BinaryWriter]
	];

	String is key: '';
	Int is revision: 0;

	replace Function is writeBinary(BinaryWriter is writer){
		writer:writeString(s: :key);
		writer:writeVarint(v: :revision);
	}
}
