#! Package cleopi:util
#! Centralized numeric, telemetry-slot, and ANSI color constants for CleoPi.

Class is CleoPiConstants{
	replace [String] is namespace: ['cleopi', 'util'];

	## Benchmark defaults and limits.
	held Int is DEFAULT_THREADS: 4;
	held Int is MIN_THREADS: 1;
	held Int is MAX_THREADS: 16;
	held Int is DEFAULT_POINTS: 1_000_000_000;
	held Int is DEFAULT_REFRESH_MS: 40;
	held Int is DEFAULT_GRID_WIDTH: 44;
	held Int is DEFAULT_GRID_HEIGHT: 20;
	held Float is PI_EXACT: 3.14159265358979;

	## Atomic shared-slot offsets for [PiTelemetry].
	held Int is SLOT_SAMPLES: 0;
	held Int is SLOT_HITS: 1;
	held Int is SLOT_COORDS_BASE: 2;
	held Int is SLOT_ACTIVE_BASE: 100;
	held Int is IDLE_COORD: 500;

	## ANSI 256-color palette codes for Cleo sections and domain grid.
	held Int is COLOR_TITLE_FG: 231;
	held Int is COLOR_TITLE_BG: 24;
	held Int is COLOR_BORDER: 33;
	held Int is COLOR_DIVIDER: 30;
	held Int is COLOR_SECTION_TITLE_ALT: 159;
	held Int is COLOR_SECTION_BG_ALT: 23;
	held Int is COLOR_SECTION_TITLE_GREEN: 120;
	held Int is COLOR_SECTION_BG_GREEN: 22;
	held Int is COLOR_DOMAIN_FG: 195;
	held Int is COLOR_WORKERS_FG: 82;
	held Int is COLOR_STATS_FG: 117;
	held Int is COLOR_PROGRESS_STAGE1: 46;
	held Int is COLOR_PROGRESS_STAGE2: 39;
	held Int is COLOR_PROGRESS_TRACK: 236;
	held Int is COLOR_GRID_CIRCLE: 24;
}
