#! Package base:core
#! Primitive 8-bit unsigned byte contract (`Byte`), lowered directly to native `i8` IR
#! by the compiler's `ByteCallLowerer`.

Interface is Byte{
	replace [String] is namespace: ['base', 'core'];

	## Converts this byte to an unsigned 8-bit integer (`UInt8`).
	Function of UInt8 is toUInt8();

	## Zero-extends this byte to a 64-bit signed `Int`.
	Function of Int is toInt();

	## Formats this byte as a two-character lowercase hexadecimal string.
	Function of String is toHex();

	## Returns the upper 4 bits shifted down (`0..15`).
	Function of Byte is highNibble();

	## Returns the lower 4 bits (`0..15`).
	Function of Byte is lowNibble();

	## Returns `true` if bit [index] (`0..7`) is set.
	Function of Boolean is bit(Int is index);

	## Returns a copy of this byte with bit [index] (`0..7`) set to `1`.
	Function of Byte is setBit(Int is index);

	## Returns a copy of this byte with bit [index] (`0..7`) cleared to `0`.
	Function of Byte is clearBit(Int is index);

	## Returns a copy of this byte with bit [index] (`0..7`) flipped.
	Function of Byte is toggleBit(Int is index);

	## Rotates the 8 bits left by [bits] positions.
	Function of Byte is rotateLeft(Int is bits);

	## Rotates the 8 bits right by [bits] positions.
	Function of Byte is rotateRight(Int is bits);

	## Returns `true` if this byte is an ASCII value (`0..127`).
	Function of Boolean is isAscii();

	## Returns `true` if this byte is an ASCII decimal digit (`'0'..'9'`).
	Function of Boolean is isDigit();

	## Returns `true` if this byte is an ASCII letter (`'A'..'Z'` or `'a'..'z'`).
	Function of Boolean is isAlpha();

	## Returns `true` if this byte is an ASCII letter or decimal digit.
	Function of Boolean is isAlphaNum();

	## Returns `true` if this byte is an ASCII hexadecimal digit (`0-9`, `a-f`, `A-F`).
	Function of Boolean is isHexDigit();

	## Returns `true` if this byte is ASCII whitespace (`' '`, `'\t'`, `'\n'`, `'\r'`).
	Function of Boolean is isWhitespace();

	## Returns `true` if this byte is a printable ASCII character (`32..126`).
	Function of Boolean is isPrintable();

	## Converts an ASCII lowercase letter to uppercase; leaves other bytes unchanged.
	Function of Byte is toUpper();

	## Converts an ASCII uppercase letter to lowercase; leaves other bytes unchanged.
	Function of Byte is toLower();

	## Returns `true` if this byte is a standard Base64 alphabet character.
	Function of Boolean is isBase64();

	## Decodes a Base64 alphabet byte to `0..63`, or `-1` if invalid.
	Function of Int is base64Value();

	## Encodes a 6-bit value (`0..63`) to its standard Base64 alphabet byte.
	Function of Byte is toBase64Char();
}
