#! Package base:data
#! Registry mapping Spec type names to [BinaryReader] decoder closures for custom [BinaryCodable] types.

Class is BinaryCodecRegistry{
	replace [String] is namespace: ['base', 'data'];

	merge [[String]] is using: [
		['base', 'struct', Map]
	];

	held Map of String to Function is decoders: [:];

	## Registers a [decoder] closure (`Function of Any(BinaryReader is r)`) for [typeName].
	##
	## @param typeName: Runtime type name (e.g. `Introspection:typeIdentity` or short class name).
	## @param decoder: Decoder closure receiving a [BinaryReader] and returning the reconstructed instance.
	held Function is register(String is typeName, Function is decoder){
		local Map of String to Function is map: BinaryCodecRegistry:decoders;
		map:set(key: typeName, value: decoder);
	}

	## Whether a custom decoder is registered for [typeName].
	##
	## @param typeName: Runtime type name to look up.
	## @return: True if a decoder is registered.
	held Function of Boolean is has(String is typeName){
		local Map of String to Function is map: BinaryCodecRegistry:decoders;
		return map:has(key: typeName);
	}

	## Returns the registered decoder closure for [typeName].
	##
	## @param typeName: Runtime type name to look up.
	## @return: The decoder closure.
	held Function of Function is get(String is typeName){
		local Map of String to Function is map: BinaryCodecRegistry:decoders;
		return map:get(key: typeName, default: local Function of Any(Any is r){ return 0; });
	}
}
