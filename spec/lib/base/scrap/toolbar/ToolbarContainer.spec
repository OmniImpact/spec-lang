#! Package base:scrap
#! Container owning a `Toolbar` and accepting pushed `ToolbarConfig` + callbacks.

Class of SewNode is ToolbarContainer{
	replace [String] is namespace: ['base', 'scrap', 'toolbar'];

	merge [[String]] is using: [
		['base', 'sew', SewNode],
		['base', 'suit', SuitWindow],
		['base', 'scrap', 'toolbar', Toolbar],
		['base', 'scrap', 'toolbar', ToolbarConfig],
		['base', 'scrap', 'menu', MenuConfig],
		['base', 'scrap', 'menu', MenuItemConfig]
	];

	Toolbar is toolbar: Toolbar();
	Boolean is hasToolbar: false;

	replace Function is init(Toolbar is toolbar: Toolbar(), Boolean is hasToolbar: true){
		:toolbar: toolbar;
		:hasToolbar: hasToolbar;
	}

	replace Function is applyTheme(Theme is theme){
		:activeTheme: theme;
		if({ hasToolbar }, { toolbar:applyTheme(theme: theme); });
	}

	replace Function is bindDirty(Function is cb){
		:dirtyListeners: Array([cb]);
		if({ hasToolbar }, { toolbar:bindDirty(cb: cb); });
	}

	replace Function is setScale(Scale is scale){
		if({ hasToolbar }, { toolbar:setScale(scale: scale); });
	}

	## Attaches a `Toolbar` widget to this container.
	Function is addToolbar(Toolbar is toolbar){
		:toolbar: toolbar;
		hasToolbar: true;
	}

	## Pushes [config] into the toolbar and binds [onQuit] to any `'quit'` menu item.
	Function is pushConfig(ToolbarConfig is config, Function is onQuit: local Function(){}){
		times(count: config:menus:length(), worker: local Function(Int is mi){
			local MenuConfig is m: config:menus:get(index: mi);
			times(count: m:items:length(), worker: local Function(Int is ii){
				local MenuItemConfig is item: m:items:get(index: ii);
				if({ item:id == 'quit' }, {
					item:onClick: onQuit;
				});
			});
		});
		toolbar:setConfig(config: config);
	}

	Function is setUseOsMenuBar(Boolean is enabled){
		if({ hasToolbar }, { toolbar:setUseOsMenuBar(enabled: enabled); });
	}

	Function is syncToOsMenuBar(SuitWindow is win, String is appTitle){
		if({ hasToolbar }, { toolbar:syncToOsMenuBar(win: win, appTitle: appTitle); });
	}

	Function is syncOsMenuStates(SuitWindow is win, String is appTitle: ''){
		if({ hasToolbar }, { toolbar:syncOsMenuStates(win: win, appTitle: appTitle); });
	}

	Function of Boolean is handleOsMenuAction(Int is uid){
		if({ !hasToolbar }, { return false; });
		return toolbar:handleOsMenuAction(uid: uid);
	}

	replace Function of Size is measure(Constraints is c){
		if({ !hasToolbar }, {
			desiredSize: Size(width: c:clampW(w: 0), height: c:clampH(h: 0));
			return desiredSize;
		});
		desiredSize: toolbar:measure(c: c);
		return desiredSize;
	}

	replace Function is arrange(Rect is bounds){
		layoutBounds: bounds;
		if({ hasToolbar }, {
			toolbar:arrange(bounds: bounds);
		});
	}

	replace Function of Boolean is onPointerMove(Int is x, Int is y){
		if({ !hasToolbar }, { return false; });
		return toolbar:onPointerMove(x: x, y: y);
	}

	replace Function of Boolean is blocksPointerAt(Int is x, Int is y){
		if({ pointerTransparent || !hasToolbar }, { return false; });
		return toolbar:blocksPointerAt(x: x, y: y);
	}

	replace Function is clearHover(){
		if({ hasToolbar }, { toolbar:clearHover(); });
	}

	Function of Boolean is onPointerClick(Int is x, Int is y){
		if({ !hasToolbar }, { return false; });
		return toolbar:onPointerClick(x: x, y: y);
	}

	replace Function of Boolean is onOverlayPointerClickMod(Int is x, Int is y, Int is mods: 0){
		if({ !hasToolbar }, { return false; });
		return toolbar:onOverlayPointerClickMod(x: x, y: y, mods: mods);
	}

	replace Function of Boolean is tick(Int is nowMs){
		if({ !hasToolbar }, { return false; });
		return toolbar:tick(nowMs: nowMs);
	}

	replace Function is paint(DrawContext is ctx){
		if({ hasToolbar }, { toolbar:paint(ctx: ctx); });
	}

	replace Function is paintOverlay(DrawContext is ctx){
		if({ hasToolbar }, { toolbar:paintOverlay(ctx: ctx); });
	}

	replace Function of String is tooltipAt(Int is x, Int is y){
		if({ !hasToolbar }, { return ''; });
		return toolbar:tooltipAt(x: x, y: y);
	}
}
