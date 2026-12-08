#! specunit: suite

Class of SpecUnitTest is TestSuitFontFallback{
	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'sys', as Mem()],
		['base', 'sys', Font]
	];

	replace [Str] is testGroup: ['stdlib', 'suit', 'font'];
	replace TestScope is testScope: TestScope:BEHAVIOR;

	Function is testEmojiFallbackRendersNonTofuPixels(){
		local Font is f: ();
		Assert:isTrue(f:loadDefault());
		Assert:isTrue(f:isLoaded());

		local String is emojiOnly: '📜';
		local String is withText: '📜 Code Style';
		local Int is wEmoji: f:measureWidth(text: emojiOnly, pixelHeight: 20);
		local Int is wText: f:measureWidth(text: ' Code Style', pixelHeight: 20);
		local Int is wFull: f:measureWidth(text: withText, pixelHeight: 20);
		if { wEmoji < 20 } then { Assert:areEqualInt(20, wEmoji); }
		if { wFull < wEmoji + wText - 1 } then { Assert:areEqualInt(wEmoji + wText, wFull); }

		local Int is bufW: 64;
		local Int is bufH: 64;
		local Int is pixels: Mem:alloc(bytes: bufW * bufH * 4);
		Assert:isTrue(pixels != 0);

		local Int is i: 0;
		while { i < bufW * bufH } {
			Mem:storeI32(ptr: pixels, byteOffset: i * 4, val: -16777216);
			i: i + 1;
		}

		local Boolean is ok: f:drawText(
			pixelsAddr: pixels,
			bufW: bufW,
			bufH: bufH,
			x: 4,
			y: 4,
			text: emojiOnly,
			pixelHeight: 24,
			argbColor: -1
		);
		Assert:isTrue(ok);

		local Int is nonBlack: 0;
		local Int is colored: 0;
		i: 0;
		while { i < bufW * bufH } {
			local Int is p: Mem:loadI32(ptr: pixels, byteOffset: i * 4);
			local Int is r: (p >> 16) & 255;
			local Int is g: (p >> 8) & 255;
			local Int is b: p & 255;
			if { r > 0 || g > 0 || b > 0 } then {
				nonBlack: nonBlack + 1;
			}
			if { r != g || g != b } then {
				colored: colored + 1;
			}
			i: i + 1;
		}

		Mem:free(ptr: pixels);

		local Int is tintPixels: Mem:alloc(bytes: bufW * bufH * 4);
		Assert:isTrue(tintPixels != 0);
		i: 0;
		while { i < bufW * bufH } {
			Mem:storeI32(ptr: tintPixels, byteOffset: i * 4, val: -16777216);
			i: i + 1;
		}

		local Boolean is okTint: f:drawText(
			pixelsAddr: tintPixels,
			bufW: bufW,
			bufH: bufH,
			x: 4,
			y: 4,
			text: '⚙️',
			pixelHeight: 24,
			argbColor: -65536,
			tintColorEmoji: true
		);
		Assert:isTrue(okTint);

		local Int is redOnly: 0;
		local Int is nonRedChannel: 0;
		i: 0;
		while { i < bufW * bufH } {
			local Int is tp: Mem:loadI32(ptr: tintPixels, byteOffset: i * 4);
			local Int is tr: (tp >> 16) & 255;
			local Int is tg: (tp >> 8) & 255;
			local Int is tb: tp & 255;
			if { tr > 10 && tg == 0 && tb == 0 } then {
				redOnly: redOnly + 1;
			}
			if { tg > 0 || tb > 0 } then {
				nonRedChannel: nonRedChannel + 1;
			}
			i: i + 1;
		}
		Mem:free(ptr: tintPixels);

		local Int is drawAdv: f:lastDrawAdvancePx;
		f:close();
		Assert:isTrue(drawAdv > 0);
		Assert:isTrue(nonBlack > 10);
		Assert:isTrue(colored > 10);
		Assert:isTrue(redOnly > 10);
		Assert:areEqualInt(0, nonRedChannel);
	}
}
