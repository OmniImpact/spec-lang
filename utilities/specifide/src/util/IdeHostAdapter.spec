#! Package specifide:util
#! Concrete [IIdeHost] adapter delegating exit, redraw, and UI-thread marshaling to [SuitApp].

## [SuitApp] adapter implementing [IIdeHost].
Class of IIdeHost is IdeHostAdapter{
	replace [String] is namespace: ['specifide', 'util'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', SuitApp],
		['base', 'sys', [SpinLock, as Defer()]],
		['specifide', 'coordinator', 'interfaces', IIdeHost]
	];

	local SuitApp is app;
	local SpinLock is lock: ();
	local Array of Function is uiQueue: Array();

	## Initializes [IdeHostAdapter] with [app] and installs the UI-thread action drain hook.
	replace Function is init(SuitApp is app){
		:app: app;
		:app:onBeforeRenderUi: local Function(Int is _w, Int is _h, Float is _scale){
			drainUiQueue();
		};
	}

	local Function is drainUiQueue(){
		local Array of Function is batch: Array();
		lock:lock();
		Defer:push(action: { lock:unlock(); });
		times uiQueue:length() { (Int is i)
			batch:add(item: uiQueue:get(index: i));
		}
		uiQueue:clear();
		times batch:length() { (Int is j)
			local Function is fn: batch:get(index: j);
			fn();
		}
	}

	replace Function is requestExit(){
		app:stop();
	}

	replace Function is requestUiRedraw(){
		app:requestUiRedraw();
	}

	replace Function is postUi(Function() is action){
		lock:lock();
		Defer:push(action: { lock:unlock(); });
		uiQueue:add(item: action);
		app:requestUiRedraw();
	}
}
