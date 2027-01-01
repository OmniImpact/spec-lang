#! Minimal core Spec program — uses only `Any` and plain `base:sys` wrappers
#! over `base:sysinternal` (zero `specobj`, zero `specstruct`, zero `sys:Output`).
#! Usage: ./spechello <name>

Any is SpecHello{
	List of List of String is using: List(
		List('base', 'sys', as SysFloor())
	);

	Function is init(){
		local Int is count: SysFloor:argc();
		SysFloor:branch(check: { return count < 2; }, then: {
			local String is usage: 'Usage: spechello <name>';
			local Int is uObj: SysFloor:objToAddr(obj: usage);
			local Int is uData: SysFloor:loadI64(ptr: uObj, byteOffset: 0);
			local Int is uLen: SysFloor:loadI64(ptr: uObj, byteOffset: 8);
			SysFloor:writeErrorLine(dataAddr: uData, len: uLen);
		});
		SysFloor:branch(check: { return count >= 2; }, then: {
			local Int is argAddr: SysFloor:argv(index: 1);
			local Int is argLen: SysFloor:cstrLen(cstrAddr: argAddr);
			local String is prefix: 'Hello ';
			local Int is pObj: SysFloor:objToAddr(obj: prefix);
			local Int is pData: SysFloor:loadI64(ptr: pObj, byteOffset: 0);
			local Int is pLen: SysFloor:loadI64(ptr: pObj, byteOffset: 8);
			local Int is totalLen: pLen + argLen;
			local Int is buf: SysFloor:alloc(bytes: totalLen);
			SysFloor:copy(dst: buf, src: pData, bytes: pLen);
			SysFloor:copy(dst: buf + pLen, src: argAddr, bytes: argLen);
			SysFloor:writeLine(dataAddr: buf, len: totalLen);
			SysFloor:free(ptr: buf);
		});
	}
}
