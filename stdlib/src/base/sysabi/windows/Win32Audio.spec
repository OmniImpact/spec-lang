#! Package base:sysabi:windows
#! Flat C-ABI extern declarations for Windows WinMM audio output and Win32 synchronization.

Class is Win32Audio{
	replace [String] is namespace: ['base', 'sysabi', 'windows'];

	held [String] is linkLibs: ['winmm'];

	held Function of UInt32 is waveOutOpen(
		RawPtr is phwo,
		UInt32 is uDeviceID,
		RawPtr is pwfx,
		Int is dwCallback,
		Int is dwInstance,
		UInt32 is fdwOpen
	);
	held Function of UInt32 is waveOutPrepareHeader(RawPtr is hwo, RawPtr is pwh, UInt32 is cbwh);
	held Function of UInt32 is waveOutUnprepareHeader(RawPtr is hwo, RawPtr is pwh, UInt32 is cbwh);
	held Function of UInt32 is waveOutWrite(RawPtr is hwo, RawPtr is pwh, UInt32 is cbwh);
	held Function of UInt32 is waveOutReset(RawPtr is hwo);
	held Function of UInt32 is waveOutClose(RawPtr is hwo);

	held Function of RawPtr is CreateEventW(RawPtr is lpEventAttributes, Int32 is bManualReset, Int32 is bInitialState, RawPtr is lpName);
	held Function of Int32 is SetEvent(RawPtr is hEvent);
	held Function of UInt32 is WaitForSingleObject(RawPtr is hHandle, UInt32 is dwMilliseconds);
	held Function of Int32 is CloseHandle(RawPtr is hObject);
}
