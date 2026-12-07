#! Package specterm:viewmodel
#! ViewModel managing a live [Pty] session, [TerminalBuffer], [AnsiParser],
#! theme/scale/font preferences, and background PTY reader channel for [TerminalView].

Class is TerminalViewModel{
	replace [String] is namespace: ['specterm', 'viewmodel'];

	merge [[String]] is using: [
		['base', 'sys', [Pty, SpinLock]],
		['base', 'sys', as Process()],
		['base', 'sys', 'thread', [Channel, ReadOnly, ThreadScope]],
		['base', 'struct', Array],
		['base', 'fabric', ThemePreset],
		['base', 'suit', [SuitApp, Theme]],
		['specterm', 'model', [AnsiParser, TerminalBuffer, TerminalPalette]],
		['specterm', 'util', TermSettingsStore]
	];

	Pty is pty: Pty();
	TerminalBuffer is buffer: TerminalBuffer(cols: 80, rows: 24);
	AnsiParser is parser: AnsiParser();
	TerminalPalette is palette: TerminalPalette();
	TermSettingsStore is settings: TermSettingsStore();
	Theme is theme: Theme();
	Float is uiScale: TermSettingsStore:DEFAULT_SCALE;
	Float is fontPt: TermSettingsStore:DEFAULT_FONT_PT;
	Channel of String is outChannel: Channel:bounded(capacity: 256);
	SpinLock is stateLock: SpinLock();
	Boolean is stopping: false;
	Boolean is exited: false;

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

	## Returns `true` when the dark theme is active.
	Function of Boolean is isDarkTheme(){
		return palette:dark;
	}

	## Applies [preset] to the Suit [theme] and terminal [palette] and persists it.
	Function is applyThemePreset(ThemePreset is preset){
		theme:applyPreset(preset: preset);
		theme:sizes:uiScaleFactor: uiScale;
		palette:dark: preset == ThemePreset:DARK;
		parser:palette:dark: palette:dark;
		settings:saveThemePreset(preset: preset);
	}

	## Applies and persists UI [scale] (clamped to `[0.5, 2.5]`).
	Function is applyUiScale(Float is scale){
		local Float is clamped: if({ scale < TermSettingsStore:MIN_SCALE }, { TermSettingsStore:MIN_SCALE }, {
			if({ scale > TermSettingsStore:MAX_SCALE }, { TermSettingsStore:MAX_SCALE }, { scale })
		});
		uiScale: clamped;
		theme:sizes:uiScaleFactor: clamped;
		settings:saveUiScale(scale: clamped);
	}

	## Applies and persists terminal font size [pt] (clamped to `[8.0, 32.0]`).
	Function is applyFontPt(Float is pt){
		local Float is clamped: if({ pt < TermSettingsStore:MIN_FONT_PT }, { TermSettingsStore:MIN_FONT_PT }, {
			if({ pt > TermSettingsStore:MAX_FONT_PT }, { TermSettingsStore:MAX_FONT_PT }, { pt })
		});
		fontPt: clamped;
		settings:saveFontPt(pt: clamped);
	}

	## Adjusts terminal font size by [delta] points.
	Function is adjustFontPt(Float is delta){
		applyFontPt(pt: fontPt + delta);
	}

	## Resolves the default interactive shell from `$SHELL` or `/bin/sh`.
	Function of String is defaultShell(){
		local String is sh: Process:getEnv(key: 'SHELL', default: '');
		return if({ sh != '' }, { sh }, { '/bin/sh' });
	}

	## Spawns [command] (or default shell when empty) in a PTY and starts the background reader on [scope].
	Function of Boolean is start(
		ThreadScope is scope,
		SuitApp is app,
		String is command: '',
		String is cwd: ''
	){
		local String is cmd: if({ command != '' }, { command }, { defaultShell() });
		local Boolean is ok: pty:spawn(command: cmd, args: Array(), cwd: cwd, cols: buffer:cols, rows: buffer:rows);
		if { !ok } then { return false; }

		stateLock:lock();
		stopping: false;
		exited: false;
		stateLock:unlock();

		local ReadOnly of TerminalViewModel is roSelf: ReadOnly(value: :);
		local ReadOnly of SuitApp is roApp: ReadOnly(value: app);
		local Channel of String is chOut: outChannel;
		scope:spawn(task: local Function(){
			forever(worker: {
				if { roSelf:get():isStopping() } then { return false; }
				local String is chunk: roSelf:get():pty:readChunk(maxBytes: 32768);
				if { chunk:length() > 0 } then {
					chOut:send(item: chunk);
					roApp:get():requestUiRedraw();
					Process:sleep(milliseconds: 1);
					return true;
				}
				if { !roSelf:get():pty:isAlive() } then {
					roSelf:get():markExited();
					roApp:get():requestUiRedraw();
					return false;
				}
				Process:sleep(milliseconds: 8);
				return true;
			});
		});
		return true;
	}

	## Thread-safe check for whether shutdown was requested.
	Function of Boolean is isStopping(){
		stateLock:lock();
		local Boolean is s: stopping;
		stateLock:unlock();
		return s;
	}

	## Marks the PTY child process as exited.
	Function is markExited(){
		stateLock:lock();
		exited: true;
		stateLock:unlock();
	}

	## Drains up to 16 queued PTY output chunks into [buffer] on the UI thread per frame. Returns `true` if updated.
	Function of Boolean is poll(){
		local Boolean is changed: false;
		local Int is budget: 16;
		while { budget > 0 } {
			local String is chunk: outChannel:tryReceive(default: '');
			if { chunk == '' } then {
				budget: 0;
			} else {
				parser:feed(chunk: chunk, buf: buffer);
				changed: true;
				budget--;
			}
		}
		return changed;
	}

	## Sends keyboard input [text] to the PTY and snaps viewport to the live bottom.
	Function is sendInput(String is text){
		if { text:length() == 0 } then { return; }
		buffer:scrollOffset: 0;
		pty:write(text: text);
	}

	## Resizes both the [TerminalBuffer] and the underlying [Pty].
	Function is resize(Int is cols, Int is rows){
		if { cols <= 1 || rows <= 1 } then { return; }
		if { cols == buffer:cols && rows == buffer:rows } then { return; }
		buffer:resize(newCols: cols, newRows: rows);
		pty:resize(cols: cols, rows: rows);
	}

	## Stops the reader thread and closes the [Pty].
	Function is shutdown(){
		stateLock:lock();
		stopping: true;
		stateLock:unlock();
		pty:close();
	}
}
