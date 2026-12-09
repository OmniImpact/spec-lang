#! Package cleopi:view
#! Pure CIMV Cleo view bound to [ICleoPiCoordinator].

## Renders the Cleo dashboard (domain grid, worker bar, live stats, and progress bar) from [ICleoPiCoordinator].
Class is CleoDashboard{
	replace [String] is namespace: ['cleopi', 'view'];

	merge [[String]] is using: [
		['base', 'cleo', [Cleo, CleoSection, as CleoColor(), as CleoWidth(), BorderStyle, TitlePlacement]],
		['base', 'struct', Array],
		['base', 'sys', 'threadlegacy', ThreadScope],
		['cleopi', 'coordinator', 'interfaces', ICleoPiCoordinator],
		['cleopi', 'util', CleoPiConstants]
	];

	ICleoPiCoordinator is coord;

	local Cleo is ui: ();
	local CleoSection is domainSec: ();
	local CleoSection is wSec: ();
	local CleoSection is sSec: ();
	local CleoSection is pSec: ();
	local [Int] is domainSlots: [];
	local Int is wBarSlot: 0;
	local Int is estSlot: 0;
	local Int is statSlot: 0;
	local Int is pSlot: 0;

	## Initializes the Cleo dashboard sections and binds [sync] to [coord].
	##
	## @param coord: Coordinator interface supplying telemetry and formatted strings.
	replace Function is init(ICleoPiCoordinator is coord){
		:coord: coord;

		ui: Cleo(
			title: ' cleopi ',
			titleColor: ansi(code: CleoPiConstants:COLOR_TITLE_FG),
			titleBgColor: ansi(code: CleoPiConstants:COLOR_TITLE_BG),
			width: percent(pct: 100),
			outerBorder: BorderStyle:THICK,
			dividerBorder: BorderStyle:THICK,
			borderColor: ansi(code: CleoPiConstants:COLOR_BORDER),
			dividerColor: ansi(code: CleoPiConstants:COLOR_DIVIDER),
			tickIntervalMs: 0
		);

		domainSec: ui:addSection(
			title: coord:domainTitle(),
			titleColor: ansi(code: CleoPiConstants:COLOR_SECTION_TITLE_ALT),
			titleBgColor: ansi(code: CleoPiConstants:COLOR_SECTION_BG_ALT),
			titlePlacement: TitlePlacement:INLINE_BORDER,
			fgColor: ansi(code: CleoPiConstants:COLOR_DOMAIN_FG)
		);
		domainSlots: [];
		local Array of String is rows: coord:domainRows();
		times rows:length() { (Int is r)
			domainSlots:push(item: domainSec:addLine(text: rows:get(index: r), color: ansi(code: CleoPiConstants:COLOR_DOMAIN_FG)));
		}

		wSec: ui:addSection(
			title: coord:workersTitle(),
			titleColor: ansi(code: CleoPiConstants:COLOR_SECTION_TITLE_GREEN),
			titleBgColor: ansi(code: CleoPiConstants:COLOR_SECTION_BG_GREEN),
			titlePlacement: TitlePlacement:INLINE_BORDER,
			fgColor: ansi(code: CleoPiConstants:COLOR_WORKERS_FG)
		);
		wBarSlot: wSec:addLine(text: coord:workerBarText(), color: ansi(code: CleoPiConstants:COLOR_WORKERS_FG), rightText: coord:workerCountText());

		sSec: ui:addSection(
			title: ' Live Stats ',
			titleColor: ansi(code: CleoPiConstants:COLOR_SECTION_TITLE_ALT),
			titleBgColor: ansi(code: CleoPiConstants:COLOR_SECTION_BG_ALT),
			titlePlacement: TitlePlacement:INLINE_BORDER,
			fgColor: ansi(code: CleoPiConstants:COLOR_DOMAIN_FG)
		);
		estSlot: sSec:addLine(text: coord:piEstimateText(), color: ansi(code: CleoPiConstants:COLOR_WORKERS_FG), rightText: coord:piErrorText(), bold: true);
		statSlot: sSec:addLine(text: coord:samplesText(), color: ansi(code: CleoPiConstants:COLOR_STATS_FG), rightText: coord:throughputText());

		pSec: ui:addSection(
			title: ' Progress ',
			titleColor: ansi(code: CleoPiConstants:COLOR_SECTION_TITLE_GREEN),
			titleBgColor: ansi(code: CleoPiConstants:COLOR_SECTION_BG_GREEN),
			titlePlacement: TitlePlacement:INLINE_BORDER,
			fgColor: ansi(code: CleoPiConstants:COLOR_DOMAIN_FG)
		);
		pSlot: pSec:addProgressArea(
			text: coord:progressText(),
			stage1Color: ansi(code: CleoPiConstants:COLOR_PROGRESS_STAGE1),
			stage2Color: ansi(code: CleoPiConstants:COLOR_PROGRESS_STAGE2),
			trackColor: ansi(code: CleoPiConstants:COLOR_PROGRESS_TRACK),
			showTwoStagePercent: false
		);

		coord:bindOnStateChanged(handler: sync);
	}

	## Starts the Cleo live render loop on [scope].
	##
	## @param scope: Structured concurrency [ThreadScope] hosting the render loop.
	Function is start(ThreadScope is scope){
		ui:start(scope: scope);
	}

	## Refreshes all dashboard sections from [coord].
	Function is sync(){
		local Array of String is rows: coord:domainRows();
		times rows:length() { (Int is r)
			domainSec:updateText(index: domainSlots:get(index: r), text: rows:get(index: r));
		}

		wSec:updateText(index: wBarSlot, text: coord:workerBarText(), rightText: coord:workerCountText());
		sSec:updateText(index: estSlot, text: coord:piEstimateText(), rightText: coord:piErrorText());
		sSec:updateText(index: statSlot, text: coord:samplesText(), rightText: coord:throughputText());
		pSec:updateProgress(index: pSlot, text: coord:progressText(), stage1: coord:progressFraction(), stage2: 0.0);

		ui:markDirty();
		ui:flush();
	}

	## Finalizes the Cleo terminal UI.
	Function is finish(){
		ui:finish();
	}
}
