#! Package base:suit
#! Thread-safe clipboard bridge marshalling OS clipboard reads and writes onto [SuitApp]'s window thread.

Class is SuitClipboardBridge{
	replace [String] is namespace: ['base', 'suit'];

	merge [[String]] is using: [
		['base', 'sys', as Time()],
		['base', 'suit', SuitWindow]
	];

	local >>String<< is writeCh: ();
	local >>Boolean<< is reqCh: ();
	local >>String<< is respCh: ();

	## Queues a clipboard write to be executed on the window thread.
	Function is enqueueWrite(String is text){
		writeCh:push(item: text);
	}

	## Pops the next pending clipboard write if any, otherwise returns [default].
	Function of String is pollWrite(String is default: ''){
		local String is out: default;
		writeCh:tryPop(action: local Function(String is txt){
			out: txt;
		});
		return out;
	}

	## Requests a clipboard read from the window thread and waits until a response arrives or [isRunning] becomes false.
	Function of String is requestRead(Function of Boolean is isRunning){
		reqCh:push(item: true);
		local String is result: '';
		local Boolean is got: false;
		while { !got && isRunning() } {
			got: respCh:tryPop(action: local Function(String is txt){
				result: txt;
			});
			if { !got } then {
				Time:sleepMs(ms: 1);
			}
		}
		return result;
	}

	## Drains pending clipboard writes and services any pending read request on the window thread.
	Function is pumpOnWindowThread(SuitWindow is win){
		while { writeCh:tryPop(action: local Function(String is txt){
			win:setClipboard(text: txt);
		}) } {}
		local Boolean is wantRead: false;
		while { reqCh:tryPop(action: local Function(Boolean is _req){
			wantRead: true;
		}) } {}
		if { wantRead } then {
			respCh:push(item: win:getClipboard());
		}
	}
}
