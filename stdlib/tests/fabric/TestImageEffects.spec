#! specunit: suite
#! Unit tests for composable `base:fabric` image effects (`ImageEffectStack`,
#! `BrightnessEffect`, `ContrastEffect`).

Class of SpecUnitTest is TestImageEffects{
	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, Assert]],
		['base', 'fabric', [BrightnessEffect, Color, ContrastEffect, GaussianBlurEffect, ImageEffect, ImageEffectStack, PixelCanvas]]
	];

	replace [Str] is testGroup: ['stdlib', 'fabric', 'effects'];
	replace TestScope is testScope: TestScope:BEHAVIOR;

	Function is testStackBypassAndBrightnessContrast(){
		local ImageEffectStack is stack: ();
		local BrightnessEffect is bright: ();
		local ContrastEffect is contrast: ();
		stack:add(effect: bright as ImageEffect);
		stack:add(effect: contrast as ImageEffect);
		Assert:isTrue(stack:isAllBypassed());

		local PixelCanvas is src: (width: 2, height: 1);
		local PixelCanvas is dst: (width: 2, height: 1);
		src:setPixel(x: 0, y: 0, color: Color(r: 100, g: 120, b: 140, a: 255):toArgb());
		src:setPixel(x: 1, y: 0, color: Color(r: 200, g: 50, b: 10, a: 200):toArgb());

		# Brightness 100% pushes RGB to 255 while preserving alpha.
		bright:setBrightnessPercent(pct: 100.0);
		Assert:isFalse(stack:isAllBypassed());
		stack:applyCopy(src: src, dst: dst);
		local Int is p1: dst:getPixel(x: 1, y: 0);
		Assert:areEqualInt(200, (p1 >> 24) & 255);
		Assert:areEqualInt(255, (p1 >> 16) & 255);
		Assert:areEqualInt(255, (p1 >> 8) & 255);
		Assert:areEqualInt(255, p1 & 255);

		# Contrast 0% flattens RGB to mid-gray (128) while preserving alpha.
		bright:setBrightnessPercent(pct: 50.0);
		contrast:setContrastPercent(pct: 0.0);
		stack:applyCopy(src: src, dst: dst);
		local Int is p0: dst:getPixel(x: 0, y: 0);
		Assert:areEqualInt(255, (p0 >> 24) & 255);
		Assert:areEqualInt(128, (p0 >> 16) & 255);
		Assert:areEqualInt(128, (p0 >> 8) & 255);
		Assert:areEqualInt(128, p0 & 255);

		src:dispose();
		dst:dispose();
	}

	Function is testGaussianBlurOptInAndSmoothing(){
		local GaussianBlurEffect is blur: ();
		Assert:isTrue(blur:isBypassed());
		Assert:isTrue(blur:preferDedicatedThread());

		blur:setBlurPercent(pct: 50.0);
		Assert:isFalse(blur:isBypassed());
		Assert:isTrue(blur:radius() > 0);

		local PixelCanvas is c: (width: 16, height: 16);
		c:clear(color: Color(r: 0, g: 0, b: 0, a: 255):toArgb());
		c:setPixel(x: 8, y: 8, color: Color(r: 255, g: 255, b: 255, a: 255):toArgb());
		blur:apply(canvas: c);

		# Center pixel diffuses into neighbors while preserving full alpha.
		local Int is center: c:getPixel(x: 8, y: 8);
		local Int is neighbor: c:getPixel(x: 9, y: 8);
		Assert:areEqualInt(255, (center >> 24) & 255);
		Assert:isTrue((center & 255) < 255);
		Assert:isTrue((neighbor & 255) > 0);
		c:dispose();
	}
}
