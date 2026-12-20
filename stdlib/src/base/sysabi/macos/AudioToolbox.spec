#! Package base:sysabi:macos
#! Flat C-ABI extern declarations and foreign-thread-safe render callback for macOS AudioToolbox.

Class is AudioToolbox{
	replace [String] is namespace: ['base', 'sysabi', 'macos'];

	merge [[String]] is using: [
		['base', 'sys', as Mem()]
	];

	held [String] is linkFrameworks: ['AudioToolbox'];

	held Function of Int32 is AudioQueueNewOutput(
		RawPtr is inFormat,
		RawPtr is inCallbackProc,
		RawPtr is inUserData,
		RawPtr is inCallbackRunLoop,
		RawPtr is inCallbackRunLoopMode,
		UInt32 is inFlags,
		RawPtr is outAQ
	);
	held Function of Int32 is AudioQueueStart(RawPtr is inAQ, RawPtr is inStartTime);
	held Function of Int32 is AudioQueueStop(RawPtr is inAQ, UInt8 is inImmediate);
	held Function of Int32 is AudioQueueDispose(RawPtr is inAQ, UInt8 is inImmediate);
	held Function of Int32 is AudioQueueAllocateBuffer(RawPtr is inAQ, UInt32 is inBufferByteSize, RawPtr is outBuffer);
	held Function of Int32 is AudioQueueEnqueueBuffer(
		RawPtr is inAQ,
		RawPtr is inBuffer,
		UInt32 is inNumPacketDescs,
		RawPtr is inPacketDescs
	);
	held Function of Int32 is AudioQueueFreeBuffer(RawPtr is inAQ, RawPtr is inBuffer);

	## Flat C-ABI callback invoked on CoreAudio's render thread when a queued buffer finishes.
	## [inUserData] points to a native 64-bit atomic in-flight buffer counter.
	held Function is queueOutputCallback(RawPtr is inUserData, RawPtr is inAQ, RawPtr is inBuffer){
		if { (inBuffer as Int) != 0 } then {
			AudioToolbox:AudioQueueFreeBuffer(inAQ: inAQ, inBuffer: inBuffer);
		}
		if { (inUserData as Int) != 0 } then {
			Mem:atomicAddI64(addr: inUserData as Int, delta: -1);
		}
	}
}
