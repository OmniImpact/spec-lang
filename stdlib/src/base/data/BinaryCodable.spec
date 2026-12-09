#! Package base:data
#! Base contract for Spec classes providing custom binary serialization via [BinaryWriter] and [BinaryCodecRegistry].

Interface is BinaryCodable{
	replace [String] is namespace: ['base', 'data'];

	merge [[String]] is using: [
		['base', 'data', BinaryWriter]
	];

	## Writes this object's state into [writer]. Subclasses override this method.
	##
	## @param writer: Target binary writer.
	Function is writeBinary(BinaryWriter is writer);
}
