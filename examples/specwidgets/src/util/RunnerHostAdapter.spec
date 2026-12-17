#! Package specwidgets:util
#! Outbound adapter implementing [IRunnerHost] in-process via [SuitApp:openSecondaryWindow].

## Launches and coordinates the Run-mode controller and transparent widget windows in-process.
Class of IRunnerHost is RunnerHostAdapter{
	replace [String] is namespace: ['specwidgets', 'util'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', [SuitApp, SuitSecondaryWindow]],
		['base', 'suit', 'layout', [Column, Node, Padding, ZStack]],
		['base', 'scrap', MenuContext],
		['base', 'stitch', [Button, Label, Panel, ScrollView]],
		['specwidgets', 'model', WidgetDoc],
		['specwidgets', 'util', [SpecWidgetsConsts, SpecWidgetsStrings, WidgetRenderer]],
		['specwidgets', 'coordinator', [RunnerControllerCoordinator, WidgetRunnerCoordinator]],
		['specwidgets', 'view', [RunnerControllerScrap, WidgetPreviewScrap]],
		['specwidgets', 'coordinator', 'interfaces', IRunnerHost]
	];

	SuitApp is app: ();
	Function is onRunEnded: local Function(){};
	local Boolean is hasApp: false;
	local Boolean is runActiveFlag: false;
	local SuitSecondaryWindow is ctrlWin: ();
	local SuitSecondaryWindow is widgetWin: ();
	local RunnerControllerCoordinator is ctrlCoord: (doc: WidgetDoc());
	local WidgetRunnerCoordinator is widgetCoord: (doc: WidgetDoc());

	## Binds the host [SuitApp] used to open secondary windows.
	Function is bindApp(SuitApp is app){
		:app: app;
		hasApp: true;
	}

	## Opens the controller and borderless transparent widget windows in-process.
	replace Function of Boolean is startRun(WidgetDoc is doc){
		if { !hasApp } then { return false; }
		closeActiveWindows();
		local RunnerHostAdapter is selfRef: :;
		widgetCoord: WidgetRunnerCoordinator(doc: doc);
		ctrlCoord: RunnerControllerCoordinator(
			doc: doc,
			onTextChanged: widgetCoord:setTextOverride,
			onCloseRequested: local Function(){
				selfRef:stopRun();
			}
		);

		local MenuContext is ctrlCtxMenu: ();
		ctrlCtxMenu:registerShared();
		local Node is ctrlRoot: ZStack(
			children: Array([
				Panel(
					child: Padding(
						all: 12.0,
						child: Column(
							gapPt: 10.0,
							flexFlags: Array([false, true, false]),
							children: Array([
								Label(text: SpecWidgetsStrings:CONTROLLER_TITLE, bold: true),
								ScrollView(
									compact: true,
									child: RunnerControllerScrap(coord: ctrlCoord)
								),
								Button(label: SpecWidgetsStrings:BTN_CLOSE_RUN, expand: true, onClick: ctrlCoord:closeRun)
							])
						)
					)
				),
				ctrlCtxMenu
			])
		);
		ctrlWin: app:openSecondaryWindow(
			title: SpecWidgetsStrings:CONTROLLER_TITLE,
			width: SpecWidgetsConsts:CONTROLLER_WIN_WIDTH,
			height: SpecWidgetsConsts:CONTROLLER_WIN_HEIGHT,
			decorated: true,
			transparent: false,
			root: ctrlRoot,
			onCloseRequest: local Function of Boolean(){
				selfRef:stopRun();
				return true;
			}
		);

		local Float is defaultScale: 96.0 / 72.0;
		local Array of Float is pad: WidgetRenderer:shadowMarginsPt(doc: doc);
		local Float is totW: (doc:widthPt as Float) + pad:get(index: 0) + pad:get(index: 2);
		local Float is totH: (doc:heightPt as Float) + pad:get(index: 1) + pad:get(index: 3);
		local Int is winW: (totW * defaultScale + 0.5) as Int;
		local Int is winH: (totH * defaultScale + 0.5) as Int;
		local WidgetPreviewScrap is previewNode: (coord: widgetCoord);
		widgetWin: app:openSecondaryWindow(
			title: SpecWidgetsStrings:WIDGET_RUNNER_TITLE,
			width: winW,
			height: winH,
			decorated: false,
			transparent: true,
			root: previewNode,
			onCloseRequest: local Function of Boolean(){
				selfRef:stopRun();
				return true;
			}
		);
		previewNode:onStartDrag: widgetWin:startMove;
		runActiveFlag: ctrlWin:isOpen() && widgetWin:isOpen();
		return runActiveFlag;
	}

	## Pushes updated [doc] to both active Run windows immediately.
	replace Function is syncDoc(WidgetDoc is doc){
		if { !runActiveFlag } then { return; }
		ctrlCoord:syncDoc(nextDoc: doc);
		widgetCoord:syncDoc(nextDoc: doc);
	}

	local Function is closeActiveWindows(){
		local Boolean is wasActive: runActiveFlag;
		runActiveFlag: false;
		if { wasActive && hasApp } then {
			app:closeSecondaryWindow(sec: ctrlWin);
			app:closeSecondaryWindow(sec: widgetWin);
		}
		ctrlCoord: RunnerControllerCoordinator(doc: WidgetDoc());
		widgetCoord: WidgetRunnerCoordinator(doc: WidgetDoc());
		ctrlWin: SuitSecondaryWindow();
		widgetWin: SuitSecondaryWindow();
		if { wasActive } then {
			onRunEnded();
		}
	}

	## Closes both Run windows without clearing the persistent [onRunEnded] callback.
	replace Function is stopRun(){
		closeActiveWindows();
	}

	## Stops any active Run session and clears callbacks on application teardown.
	Function is destroy(){
		stopRun();
		onRunEnded: local Function(){};
	}

	## Returns `true` while both Run windows remain open.
	replace Function of Boolean is isRunActive(){
		if { !runActiveFlag } then { return false; }
		if { !ctrlWin:isOpen() || !widgetWin:isOpen() } then {
			stopRun();
			return false;
		}
		return true;
	}
}
