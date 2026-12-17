#! Package specterm:coordinator
#! CIMV Coordinator managing a terminal session via [IPtyPort], [TerminalBuffer],
#! [AnsiParser], theme/scale/font preferences, and PTY output channel.

Class of ITerminalSessionCoordinator is TerminalSessionCoordinator{
	replace [String] is namespace: ['specterm', 'coordinator'];

	merge [[String]] is using: [
		['base', 'sys', as Process()],
		['base', 'fabric', ThemePreset],
		['base', 'wardrobe', 'terminal', [AnsiParser, TerminalBuffer, TerminalPalette]],
		['specterm', 'model', TermSettings],
		['specterm', 'coordinator', 'interfaces', [IPtyPort, ITermHost, ITerminalSessionCoordinator, NoOpPtyPort, NoOpTermHost]],
		['specterm', 'util', TermSettingsStore]
	];

	IPtyPort is ptyPort: NoOpPtyPort();
	ITermHost is host: NoOpTermHost();
	TerminalBuffer is buffer: (cols: 80, rows: 24);
	AnsiParser is parser: ();
	TerminalPalette is palette: ();
	TermSettingsStore is settings: ();
	Float is uiScale: TermSettings:DEFAULT_SCALE;
	Float is fontPt: TermSettings:DEFAULT_FONT_PT;
	>>String<< is outChannel: ();

	## Initializes preferences and terminal palette with optional [ptyPort] and [host].
	replace Function is init(IPtyPort is ptyPort: NoOpPtyPort(), ITermHost is host: NoOpTermHost()){
		:ptyPort: ptyPort;
		:host: host;
		settings:loadAll();
		local ThemePreset is preset: settings:currentThemePreset();
		palette:dark: preset == ThemePreset:DARK;
		parser:palette:dark: palette:dark;
		uiScale: settings:uiScale;
		fontPt: settings:fontPt;
	}

	replace Function of TerminalBuffer is getBuffer(){ return buffer; }
	replace Function of TerminalPalette is getPalette(){ return palette; }
	replace Function of Float is getFontPt(){ return fontPt; }
	replace Function of Float is getUiScale(){ return uiScale; }

	## Returns `true` when the dark theme is active.
	replace Function of Boolean is isDarkTheme(){
		return palette:dark;
	}

	## Applies [preset] to the terminal [palette] and persists it.
	replace Function is applyThemePreset(ThemePreset is preset){
		palette:dark: preset == ThemePreset:DARK;
		parser:palette:dark: palette:dark;
		settings:saveThemePreset(preset: preset);
	}

	## Applies and persists UI [scale] (clamped to `[0.5, 2.5]`).
	replace Function is applyUiScale(Float is scale){
		local Float is clamped: TermSettings:clampScale(scale: scale);
		uiScale: clamped;
		settings:saveUiScale(scale: clamped);
	}

	## Applies and persists terminal font size [pt] (clamped to `[8.0, 32.0]`).
	replace Function is applyFontPt(Float is pt){
		local Float is clamped: TermSettings:clampFontPt(pt: pt);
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

	## Spawns [command] (or default shell when empty) in a PTY and starts the background reader.
	replace Function of Boolean is start(
		String is command: '',
		String is cwd: ''
	){
		local String is cmd: if({ command != '' }, { command }, { defaultShell() });
		local Boolean is ok: ptyPort:spawn(command: cmd, cwd: cwd, cols: buffer:cols, rows: buffer:rows);
		if { !ok } then { return false; }
		ptyPort:startReader(outChannel: outChannel, host: host);
		return true;
	}

	## Lock-free check for whether shutdown was requested.
	Function of Boolean is isStopping(){
		return ptyPort:isStopping();
	}

	## Returns `true` once the PTY child process has exited.
	Function of Boolean is isExited(){
		return ptyPort:isExited();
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

	replace Function of Boolean is shouldSnapToBottom(Boolean is atBottom, Boolean is scrollLocked){
		return (!scrollLocked && atBottom) || buffer:inAltScreen;
	}

	## Sends keyboard input [text] to the PTY and snaps viewport to the live bottom.
	replace Function is sendInput(String is text){
		if { text:length() == 0 } then { return; }
		buffer:scrollOffset: 0;
		ptyPort:write(text: text);
	}

	## Resizes both the [TerminalBuffer] and the underlying PTY.
	replace Function is resize(Int is cols, Int is rows){
		if { cols <= 1 || rows <= 1 } then { return; }
		if { cols == buffer:cols && rows == buffer:rows } then { return; }
		buffer:resize(newCols: cols, newRows: rows);
		ptyPort:resize(cols: cols, rows: rows);
	}

	## Stops the reader thread and closes the PTY.
	replace Function is shutdown(){
		ptyPort:close();
	}
}
