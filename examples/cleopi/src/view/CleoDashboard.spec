#! Package cleopi:view
#! Pure CIMV Cleo view bound to [ICleoPiCoordinator].

## Renders the Cleo dashboard (domain grid, worker bar, live stats, and progress bar) from [ICleoPiCoordinator].
Class is CleoDashboard{
	replace [String] is namespace: ['cleopi', 'view'];

	merge [[String]] is using: [
		['base', 'cli', 'cleo', [Cleo, CleoSection, CleoSlot, CleoTheme, as CleoColor(), as CleoWidth(), BorderStyle, TitlePlacement]],
		['base', 'struct', Array],
		['base', 'sys', 'thread', ThreadScope],
		['cleopi', 'coordinator', 'interfaces', ICleoPiCoordinator],
		['cleopi', 'model', DomainCell],
		['cleopi', 'util', [CleoPiConstants, DomainGridFormatter]]
	];

	ICleoPiCoordinator is coord;
	local DomainGridFormatter is gridFormatter: ();

	local Cleo is ui: ();
	local CleoSection is domainSec: ();
	local CleoSection is wSec: ();
	local CleoSection is sSec: ();
	local CleoSection is pSec: ();
	local [CleoSlot] is domainSlots: [];
	local CleoSlot is wBarSlot: ();
	local CleoSlot is estSlot: ();
	local CleoSlot is statSlot: ();
	local CleoSlot is pSlot: ();

	## Initializes the Cleo dashboard sections from [coord].
	##
	## @param coord: Coordinator interface supplying telemetry and formatted strings.
	replace Function is init(ICleoPiCoordinator is coord){
		:coord: coord;

		local CleoTheme is th: (
			titleColor: ansi(code: CleoPiConstants:COLOR_TITLE_FG),
			titleBgColor: ansi(code: CleoPiConstants:COLOR_TITLE_BG),
			outerBorder: BorderStyle:THICK,
			dividerBorder: BorderStyle:THICK,
			borderColor: ansi(code: CleoPiConstants:COLOR_BORDER),
			dividerColor: ansi(code: CleoPiConstants:COLOR_DIVIDER)
		);
		ui: Cleo(
			title: ' cleopi ',
			theme: th,
			width: percent(pct: 100),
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
		local Array of Array of DomainCell is rows: coord:domainRows();
		times rows:length() { (Int is r)
			domainSlots:push(item: domainSec:addLine(
				text: gridFormatter:formatRow(cells: rows:get(index: r)),
				color: ansi(code: CleoPiConstants:COLOR_DOMAIN_FG)
			));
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
		pSlot: pSec:addProgress(
			text: coord:progressText(),
			stage1Color: ansi(code: CleoPiConstants:COLOR_PROGRESS_STAGE1),
			stage2Color: ansi(code: CleoPiConstants:COLOR_PROGRESS_STAGE2),
			trackColor: ansi(code: CleoPiConstants:COLOR_PROGRESS_TRACK),
			showTwoStagePercent: false
		);
	}

	## Starts the Cleo live render loop on [scope].
	##
	## @param scope: Structured concurrency [ThreadScope] hosting the render loop.
	Function is start(ThreadScope is scope){
		ui:start(scope: scope);
	}

	## Refreshes all dashboard sections from [coord].
	Function is sync(){
		local Array of Array of DomainCell is rows: coord:domainRows();
		times rows:length() { (Int is r)
			domainSlots:get(index: r):update(text: gridFormatter:formatRow(cells: rows:get(index: r)));
		}

		wBarSlot:update(text: coord:workerBarText(), rightText: coord:workerCountText());
		estSlot:update(text: coord:piEstimateText(), rightText: coord:piErrorText());
		statSlot:update(text: coord:samplesText(), rightText: coord:throughputText());
		pSlot:updateProgress(text: coord:progressText(), stage1: coord:progressFraction(), stage2: 0.0);

		ui:flush();
	}

	## Finalizes the Cleo terminal UI.
	Function is finish(){
		ui:finish();
	}
}
