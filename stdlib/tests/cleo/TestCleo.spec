#! specunit: suite
#! Unit tests for base:cli:cleo components (themes, slot handles, reactive Emitter
#! bindings, text width, width resolution, borders, throbbers, progress, and image canvas).

Class of SpecUnitTest is TestCleo{

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'cli', 'cleo', [Cleo, CleoSection, CleoSlot, CleoSlotKind, CleoTheme, CleoColor, CleoWidth, CleoText, CleoImage, BorderStyle, BorderGlyphs, ThrobberShape, ThrobberEffect, TitlePlacement]],
		['base', 'cli', 'cleo', as CleoColor()],
		['base', 'cli', 'cleo', as CleoWidth()],
		['base', 'cli', 'cleo', as CleoText()],
		['base', 'cli', 'cleo', as BorderGlyphs()],
		['base', 'signal', [TextEmitter, FloatEmitter, StringListEmitter]],
		['base', 'struct', Array],
		['base', 'sys', as Ansi()],
		['base', 'sys', 'thread', ThreadScope]
	];

	replace [Str] is testGroup: ['stdlib', 'cleo'];
	replace TestScope is testScope: TestScope:STRUCTURE;

	Function is testDisplayWidthIgnoresAnsi(){
		local String is colored: Ansi:color256(code: 42, text: 'hello');
		Assert:areEqualInt(5, CleoText:displayWidth(text: colored));
		Assert:areEqualInt(3, CleoText:displayWidth(text: '✔ ⠸'));
		Assert:areEqualInt(4, CleoText:displayWidth(text: '中文'));
		local String is trunc: CleoText:truncate(text: 'abcdefghij', maxCols: 6);
		Assert:areEqualInt(6, CleoText:displayWidth(text: trunc));
		Assert:isTrue(trunc:contains(needle: '...'));
		local String is padded: CleoText:padRight(text: 'hi', width: 5);
		Assert:areEqualInt(5, CleoText:displayWidth(text: padded));
		Assert:areEqualString('===', CleoText:repeatStr(s: '=', count: 3));
	}

	Function is testWidthResolution(){
		local CleoWidth is pct: CleoWidth:percent(pct: 100);
		Assert:areEqualInt(100, pct:resolve(termWidth: 100));
		local CleoWidth is half: CleoWidth:percent(pct: 50);
		Assert:areEqualInt(50, half:resolve(termWidth: 100));
		local CleoWidth is pxW: CleoWidth:px(pixels: 640, cellPx: 8);
		Assert:areEqualInt(80, pxW:resolve(termWidth: 120));
		local CleoWidth is clampedMin: CleoWidth:cols(count: 5);
		Assert:areEqualInt(20, clampedMin:resolve(termWidth: 80, minCols: 20));
		local CleoWidth is clampedMax: CleoWidth:cols(count: 150);
		Assert:areEqualInt(90, clampedMax:resolve(termWidth: 120, minCols: 20, maxCols: 90));
	}

	Function is testBorderStylesAndThemePresets(){
		local BorderGlyphs is ascii: BorderGlyphs:forStyle(style: BorderStyle:ASCII);
		Assert:areEqualString('+', ascii:topLeft);
		Assert:areEqualString('-', ascii:top);
		Assert:areEqualString('|', ascii:left);

		local BorderGlyphs is dbl: BorderGlyphs:forStyle(style: BorderStyle:DOUBLE);
		Assert:areEqualString('╔', dbl:topLeft);
		Assert:areEqualString('═', dbl:top);

		local BorderGlyphs is none: BorderGlyphs:forStyle(style: BorderStyle:NONE);
		Assert:areEqualString('', none:topLeft);

		local Cleo is noBorderOut: (
			width: CleoWidth:cols(count: 40),
			theme: CleoTheme:plain()
		);
		noBorderOut:section():addLine(text: 'plain line');
		local Array of String is nbLines: noBorderOut:buildFrameLines();
		Assert:areEqualInt(1, nbLines:length());
		Assert:isTrue(nbLines:get(index: 0, default: ''):contains(needle: 'plain line'));
	}

	Function is testSlotHandlesSectionsAndProgress(){
		local CleoTheme is th: (
			titleColor: CleoColor:ansi(code: 255),
			titleBgColor: CleoColor:ansi(code: 236),
			outerBorder: BorderStyle:ROUNDED,
			dividerBorder: BorderStyle:THIN,
			borderColor: CleoColor:ansi(code: 240),
			dividerColor: CleoColor:ansi(code: 237)
		);
		local Cleo is out: (
			title: ' SpecUnit ',
			theme: th,
			width: CleoWidth:cols(count: 60)
		);
		local CleoSection is wSec: out:addSection(
			title: ' Workers ',
			titleColor: CleoColor:ansi(code: 254),
			titleBgColor: CleoColor:ansi(code: 238),
			fgColor: CleoColor:ansi(code: 250)
		);
		local CleoSection is emptySec: out:addSection(
			title: ' Empty ',
			titlePlacement: TitlePlacement:HEADER_ROW
		);
		local CleoSlot is s0: wSec:addShapeThrobber(
			shape: ThrobberShape:DOT,
			effect: ThrobberEffect:BLINK,
			color: CleoColor:ansi(code: 250),
			text: 'test/unit.spec'
		);
		Assert:isTrue(s0:kind == CleoSlotKind:SHAPE_THROBBER);

		local CleoSection is pSec: out:addSection(
			title: ' Suite Progress ',
			titlePlacement: TitlePlacement:INLINE_BORDER
		);
		local CleoSlot is p0: pSec:addProgress(text: 'Running suites...');
		Assert:isTrue(p0:kind == CleoSlotKind:PROGRESS);
		p0:updateProgress(text: '50/100 completed', stage1: 0.5, stage2: 0.75);
		s0:resolve(badge: '✔', text: 'test/unit.spec');

		local Array of String is lines: out:buildFrameLines();
		Assert:isTrue(lines:length() >= 7);
		Assert:isTrue(lines:get(index: 0, default: ''):contains(needle: 'SpecUnit'));

		# Empty section stays hidden until it has an active slot
		local Boolean is sawEmpty: false;
		times lines:length() { (Int is li)
			sawEmpty: sawEmpty || lines:get(index: li, default: ''):contains(needle: 'Empty');
		}
		Assert:isFalse(sawEmpty);

		local CleoSlot is added: emptySec:addLine(text: 'now populated', rightText: 'ok');
		local Array of String is lines2: out:buildFrameLines();
		local Boolean is sawPopulated: false;
		times lines2:length() { (Int is li2)
			sawPopulated: sawPopulated || lines2:get(index: li2, default: ''):contains(needle: 'now populated');
		}
		Assert:isTrue(sawPopulated);

		added:remove();
		local Array of String is lines3: out:buildFrameLines();
		local Boolean is stillThere: false;
		times lines3:length() { (Int is li3)
			stillThere: stillThere || lines3:get(index: li3, default: ''):contains(needle: 'now populated');
		}
		Assert:isFalse(stillThere);
	}

	Function is testReactiveEmitterBindings(){
		local TextEmitter is titleEm: (initial: 'initial');
		local TextEmitter is rightEm: (initial: '0%');
		local FloatEmitter is progEm: (initial: 0.25);
		local StringListEmitter is listEm: (initial: ['row-a', 'row-b']);

		local Cleo is out: (title: ' Reactive ', width: CleoWidth:cols(count: 50));
		local CleoSection is sec: out:addSection(title: ' Live ');
		sec:addBoundLine(text: titleEm, rightText: rightEm);
		sec:addBoundProgress(text: titleEm, stage1: progEm);
		local CleoSection is listSec: out:addSection(title: ' Items ');
		listSec:bindLines(items: listEm);

		local Array of String is f1: out:buildFrameLines();
		local String is joined1: f1:join(separator: "\n");
		Assert:isTrue(joined1:contains(needle: 'initial'));
		Assert:isTrue(joined1:contains(needle: 'row-a'));
		Assert:isTrue(joined1:contains(needle: 'row-b'));

		titleEm:emit(value: 'updated');
		rightEm:emit(value: '100%');
		progEm:emit(value: 1.0);
		listEm:emit(value: ['only-one']);

		local Array of String is f2: out:buildFrameLines();
		local String is joined2: f2:join(separator: "\n");
		Assert:isTrue(joined2:contains(needle: 'updated'));
		Assert:isTrue(joined2:contains(needle: '100%'));
		Assert:isTrue(joined2:contains(needle: 'only-one'));
		Assert:isFalse(joined2:contains(needle: 'row-b'));

		out:finish();
	}

	Function is testScopedOpenSessionAndImage(){
		local CleoImage is img: (pixelWidth: 4, pixelHeight: 4);
		img:setPixel(x: 0, y: 0, r: 255, g: 128, b: 0);
		local Array of String is rows: img:renderLines();
		Assert:areEqualInt(2, rows:length());

		local Boolean is ran: false;
		ThreadScope:open(body: local Function(ThreadScope is scope){
			Cleo:open(
				scope: scope,
				title: ' Scoped ',
				tickIntervalMs: 0,
				body: local Function(Cleo is ui){
					ui:section():addLine(text: 'inside-open');
					ui:section():addImage(image: img);
					ran: true;
				}
			);
		});
		Assert:isTrue(ran);
	}
}
