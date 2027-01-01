#! Package base:plugin:specnative
#! Static `.rodata` `SpecBuf` string header metadata for post-layout patching.

Class is StaticStringSlot{
	replace [String] is namespace: ['base', 'plugin', 'specnative'];

	Int is hdrOff: 0;
	Int is cstrOff: 0;
	Int is byteLen: 0;
}
