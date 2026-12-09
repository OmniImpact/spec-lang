#! Package base:tooling:debug
#! Structured memory slice returned by a DAP `readMemory` request.

Class is DapMemoryBlock{
	replace [String] is namespace: ['base', 'tooling', 'debug'];

	String is address: '';
	String is dataBase64: '';
	Int is unreadableBytes: 0;
}
