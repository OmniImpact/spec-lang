#! Package specterm:coordinator
#! CIMV Coordinator managing a live [Pty] session, [TerminalBuffer], [AnsiParser],
#! theme/scale/font preferences, and background PTY reader channel.

Class of ITerminalSessionCoordinator is TerminalSessionCoordinator{
	replace [String] is namespace: ['specterm', 'coordinator'];

	merge [[String]] is using: [
		['base', 'sys', Pty],
		['base', 'sys', as Process()],
		['base', 'sys', 'thread', ThreadScope],
		['base', 'struct', Array],
		['base', 'fabric', ThemePreset],
		['base', 'suit', [SuitApp, Theme]],
		['base', 'wardrobe', 'terminal', [AnsiParser, TerminalBuffer, TerminalPalette]],
		['specterm', 'coordinator', 'interfaces', ITerminalSessionCoordinator],
		['specterm', 'util', TermSettingsStore]
	];

	Pty is pty: ();
	TerminalBuffer is buffer: (cols: 80, rows: 24);
	AnsiParser is parser: ();
	TerminalPalette is palette: ();
	TermSettingsStore is settings: ();
	Theme is theme: ();
	Float is uiScale: TermSettingsStore:DEFAULT_SCALE;
	Float is fontPt: TermSettingsStore:DEFAULT_FONT_PT;
	>>String<< is outChannel: ();
	local |Boolean| is stopping: false;
	local |Boolean| is exited: false;

	## Initializes preferences, theme, and terminal palette.
	replace Function is init(){
		settings:loadAll();
		local ThemePreset is preset: settings:currentThemePreset();
		theme:applyPreset(preset: preset);
		palette:dark: preset == ThemePreset:DARK;
		parser:palette:dark: palette:dark;
		uiScale: settings:uiScale;
		theme:sizes:uiScaleFactor: uiScale;
		fontPt: settings:fontPt;
	}

	replace Function of TerminalBuffer is getBuffer(){ return buffer; }
	replace Function of TerminalPalette is getPalette(){ return palette; }
	replace Function of Theme is getTheme(){ return theme; }
	replace Function of Float is getFontPt(){ return fontPt; }
	replace Function of Float is getUiScale(){ return uiScale; }

	## Returns `true` when the dark theme is active.
	replace Function of Boolean is isDarkTheme(){
		return palette:dark;
	}

	## Applies [preset] to the Suit [theme] and terminal [palette] and persists it.
	replace Function is applyThemePreset(ThemePreset is preset){
		theme:applyPreset(preset: preset);
		theme:sizes:uiScaleFactor: uiScale;
		palette:dark: preset == ThemePreset:DARK;
		parser:palette:dark: palette:dark;
		settings:saveThemePreset(preset: preset);
	}

	## Applies and persists UI [scale] (clamped to `[0.5, 2.5]`).
	replace Function is applyUiScale(Float is scale){
		local Float is clamped: if({ scale < TermSettingsStore:MIN_SCALE }, { TermSettingsStore:MIN_SCALE }, {
			if({ scale > TermSettingsStore:MAX_SCALE }, { TermSettingsStore:MAX_SCALE }, { scale })
		});
		uiScale: clamped;
		theme:sizes:uiScaleFactor: clamped;
		settings:saveUiScale(scale: clamped);
	}

	## Applies and persists terminal font size [pt] (clamped to `[8.0, 32.0]`).
	replace Function is applyFontPt(Float is pt){
		local Float is clamped: if({ pt < TermSettingsStore:MIN_FONT_PT }, { TermSettingsStore:MIN_FONT_PT }, {
			if({ pt > TermSettingsStore:MAX_FONT_PT }, { TermSettingsStore:MAX_FONT_PT }, { pt })
		});
		fontPt: clamped;
		settings:saveFontPt(pt: clamped);
	}

	## Adjusts terminal font size by [delta] points.
	replace Function is adjustFontPt(Float is delta){
		applyFontPt(pt: fontPt + delta);
	}

	## Resolves the default interactive shell (`COMSPEC` / `cmd.exe` on Windows, `$SHELL` or `/bin/sh` on POSIX).
	Function of String is defaultShell(){
		local String is sh: Process:getEnv(key: 'SHELL', default: '');
		if { Process:osName() == 'windows' } then {
			if { sh != '' && !sh:startsWith(prefix: '/') } then { return sh; }
			return Process:getEnv(key: 'COMSPEC', default: 'cmd.exe');
		}
		return if({ sh != '' }, { sh }, { '/bin/sh' });
	}

	## Spawns [command] (or default shell when empty) in a PTY and starts the background reader on [scope].
	replace Function of Boolean is start(
		ThreadScope is scope,
		SuitApp is app,
		String is command: '',
		String is cwd: ''
	){
		local String is cmd: if({ command != '' }, { command }, { defaultShell() });
		local Boolean is ok: pty:spawn(command: cmd, args: Array(), cwd: cwd, cols: buffer:cols, rows: buffer:rows);
		if { !ok } then { return false; }

		stopping:set(value: false);
		exited:set(value: false);

		local >>TerminalSessionCoordinator<< is selfQ: ();
		selfQ:push(item: :);
		local >>SuitApp<< is appQ: ();
		appQ:push(item: app);
		local >>String<< is chOut: outChannel;
		scope:spawn(task: local Function(){
			local TerminalSessionCoordinator is wSelf: selfQ:pop(default: TerminalSessionCoordinator());
			local SuitApp is wApp: appQ:pop(default: SuitApp());
			forever {
				if { wSelf:isStopping() } then { return false; }
				local String is chunk: wSelf:pty:readChunk(maxBytes: 32768);
				if { chunk:length() > 0 } then {
					chOut:push(item: chunk);
					wApp:requestUiRedraw();
					Process:sleep(milliseconds: 1);
					return true;
				}
				if { !wSelf:pty:isAlive() } then {
					wSelf:markExited();
					wApp:requestUiRedraw();
					return false;
				}
				Process:sleep(milliseconds: 8);
				return true;
			}
		});
		return true;
	}

	## Lock-free check for whether shutdown was requested.
	Function of Boolean is isStopping(){
		return stopping:get();
	}

	## Marks the PTY child process as exited.
	Function is markExited(){
		exited:set(value: true);
	}

	## Returns `true` once the PTY child process has exited.
	Function of Boolean is isExited(){
		return exited:get();
	}

	## Drains up to 16 queued PTY output chunks into [buffer] on the UI thread per frame. Returns `true` if updated.
	replace Function of Boolean is poll(){
		local Boolean is changed: false;
		local Int is budget: 16;
		local Boolean is hasMore: true;
		while { budget > 0 && hasMore } {
			hasMore: outChannel:tryPop(action: local Function(String is chunk){
				parser:feed(chunk: chunk, buf: buffer);
				changed: true;
			});
			budget--;
		}
		return changed;
	}

	## Sends keyboard input [text] to the PTY and snaps viewport to the live bottom.
	replace Function is sendInput(String is text){
		if { text:length() == 0 } then { return; }
		buffer:scrollOffset: 0;
		pty:write(text: text);
	}

	## Resizes both the [TerminalBuffer] and the underlying [Pty].
	replace Function is resize(Int is cols, Int is rows){
		if { cols <= 1 || rows <= 1 } then { return; }
		if { cols == buffer:cols && rows == buffer:rows } then { return; }
		buffer:resize(newCols: cols, newRows: rows);
		pty:resize(cols: cols, rows: rows);
	}

	## Stops the reader thread and closes the [Pty].
	replace Function is shutdown(){
		stopping:set(value: true);
		pty:close();
	}
}
