#! specunit: suite
#! Unit tests for Suit cursor abstraction (CursorKind, ICursor, BitmapCursor, SvgCursor, CursorRegistry, hide/show).

Class of SpecUnitTest is TestSuitCursor{
	replace [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		['base', 'fabric', 'svg', SvgAsset],
		['base', 'suit', [
			BitmapCursor, CursorKind, CursorRegistry, ICursor, SuitApp, SuitAppState, SuitCanvas, SvgCursor
		]],
		['stdlib', 'tests', 'suit', AnimTestCursor]
	];

	replace [Str] is testGroup: ['stdlib', 'suit'];
	replace TestScope is testScope: TestScope:SURFACE;

	Function is testCursorKindAndVisibilityState(){
		Assert:areEqualInt(0, CursorKind:DEFAULT:value());
		Assert:areEqualInt(7, CursorKind:CROSSHAIR:value());
		Assert:areEqualInt(11, CursorKind:HIDDEN:value());

		local SuitAppState is st: ();
		Assert:isTrue(st:isCursorVisible());
		st:setCursorVisible(visible: false);
		Assert:isFalse(st:isCursorVisible());
		Assert:isTrue(st:consumeCursorDirty());

		local SuitApp is app: (title: 'CursorTest');
		Assert:isTrue(app:isCursorVisible());
		app:hideCursor();
		Assert:isFalse(app:isCursorVisible());
		app:showCursor();
		Assert:isTrue(app:isCursorVisible());
	}

	Function is testBitmapSvgAndAnimatedCursorRegistry(){
		local SuitCanvas is bmpSrc: (width: 12, height: 12);
		bmpSrc:clear(color: 0xFF112233);
		local BitmapCursor is bmpCur: (canvas: bmpSrc, hotX: 3, hotY: 4);
		Assert:isFalse(bmpCur:isSoftwareCursor());
		Assert:isFalse(bmpCur:isAnimated());

		local SvgAsset is svg: (svgSrc: '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="10" fill="#ff0000"/></svg>');
		local SvgCursor is svgCur: (asset: svg, sizePx: 20, hotX: 10, hotY: 10, softwareCursor: false);
		local AnimTestCursor is animCur: (softwareCursor: true);

		local CursorRegistry is reg: ();
		local Int is idBmp: reg:register(cursor: bmpCur as ICursor);
		local Int is idSvg: reg:register(cursor: svgCur as ICursor);
		local Int is idAnim: reg:register(cursor: animCur as ICursor);
		Assert:isTrue(idBmp >= 100);
		Assert:isTrue(idSvg > idBmp);
		Assert:isTrue(idAnim > idSvg);

		local [Int] is meta: [];
		Assert:isTrue(reg:resolve(id: idBmp, scale: 1.0, nowMs: 100, forceStep: false, outMeta: meta));
		Assert:areEqualInt(0, meta:get(index: 0, default: -1));
		Assert:areEqualInt(3, meta:get(index: 1, default: -1));
		Assert:areEqualInt(4, meta:get(index: 2, default: -1));
		Assert:areEqualInt(1, meta:get(index: 3, default: 0));
		Assert:areEqualInt(12, meta:get(index: 6, default: 0));
		Assert:areEqualInt(12, meta:get(index: 7, default: 0));

		# Second resolve at same scale is cached (dirty == 0)
		Assert:isTrue(reg:resolve(id: idBmp, scale: 1.0, nowMs: 105, forceStep: false, outMeta: meta));
		Assert:areEqualInt(0, meta:get(index: 3, default: 1));

		# SVG cursor scales with HiDPI factor 2.0
		Assert:isTrue(reg:resolve(id: idSvg, scale: 2.0, nowMs: 100, forceStep: false, outMeta: meta));
		Assert:areEqualInt(20, meta:get(index: 1, default: 0));
		Assert:areEqualInt(40, meta:get(index: 6, default: 0));
		Assert:areEqualInt(40, meta:get(index: 7, default: 0));

		# Animated software cursor steps on >= 16ms intervals
		Assert:isTrue(reg:resolve(id: idAnim, scale: 1.0, nowMs: 100, forceStep: false, outMeta: meta));
		Assert:areEqualInt(1, meta:get(index: 0, default: 0));
		Assert:areEqualInt(1, meta:get(index: 3, default: 0));
		Assert:isTrue(reg:resolve(id: idAnim, scale: 1.0, nowMs: 105, forceStep: false, outMeta: meta));
		Assert:areEqualInt(0, meta:get(index: 3, default: 1));
		Assert:isTrue(reg:resolve(id: idAnim, scale: 1.0, nowMs: 120, forceStep: false, outMeta: meta));
		Assert:areEqualInt(1, meta:get(index: 3, default: 0));

		reg:unregister(id: idBmp);
		Assert:isFalse(reg:has(id: idBmp));
	}
}
