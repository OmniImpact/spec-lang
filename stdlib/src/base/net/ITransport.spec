#! Package base:net
#! Uniform bidirectional byte-stream transport contract implemented by
#! plain TCP [Socket], [TlsClient], and [TlsServerSession].

Interface is ITransport{
	replace [String] is namespace: ['base', 'net'];

	merge [[String]] is using: [
		['base', 'struct', List]
	];

	## Sends raw bytes from [data], returning bytes written or `-1` on error.
	Function of Int is sendBytes(List of Byte is data);

	## Sends UTF-8 [text], returning bytes written or `-1` on error.
	Function of Int is sendText(String is text);

	## Receives up to [maxBytes] of raw data; returns an empty list on EOF or error.
	Function of List of Byte is recvBytes(Int is maxBytes);

	## Returns `true` if data is immediately readable or arrives within [timeoutMs].
	Function of Boolean is pollRead(Int is timeoutMs);

	## Configures the underlying I/O timeout to [timeoutMs] milliseconds.
	Function of Boolean is setReadTimeout(Int is timeoutMs);

	## Returns `true` while the transport connection is open.
	Function of Boolean is isOpen();

	## Closes the transport connection.
	Function is close();
}
