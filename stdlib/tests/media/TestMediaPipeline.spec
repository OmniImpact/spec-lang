#! specunit: suite
#! Unit tests for `base:media` temporal [VideoInterpolationEffect], [DedicatedImageStage],
#! and [MediaEffectCoordinator] cache-window calculation.

Class of SpecUnitTest is TestMediaPipeline{
	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, Assert]],
		['base', 'audio', [AudioEffect, PlaybackSpeedEffect]],
		['base', 'core', SpecError],
		['base', 'fabric', [Color, GaussianBlurEffect, ImageEffect, PixelCanvas]],
		['base', 'media', [
			DedicatedImageStage, EffectExecutionMode, MediaEffectCoordinator,
			VideoEffect, VideoInterpolationEffect
		]],
		['base', 'sys', 'thread', ThreadScope]
	];

	replace [Str] is testGroup: ['stdlib', 'media', 'pipeline'];
	replace TestScope is testScope: TestScope:BEHAVIOR;

	Function is testVideoInterpolationBlendsAdjacentFrames(){
		local VideoInterpolationEffect is interp: ();
		Assert:isFalse(interp:isBypassed());
		Assert:areEqualInt(60, interp:targetFps());
		Assert:areEqualInt(150, interp:requiredCacheMs());
		Assert:isTrue(interp:executionMode() == EffectExecutionMode:INLINE);

		local PixelCanvas is prev: (width: 4, height: 4);
		local PixelCanvas is next: (width: 4, height: 4);
		local PixelCanvas is out: (width: 4, height: 4);
		prev:clear(color: Color(r: 0, g: 0, b: 0, a: 255):toArgb());
		next:clear(color: Color(r: 200, g: 100, b: 50, a: 255):toArgb());

		# Halfway between 0ms and 40ms -> 50% blend.
		interp:applyFrame(
			prevFrame: prev, nextFrame: next,
			prevPtsMs: 0, nextPtsMs: 40,
			targetPtsMs: 20.0, outFrame: out
		);
		local Int is px: out:getPixel(x: 1, y: 1);
		local Int is r: (px >> 16) & 255;
		local Int is g: (px >> 8) & 255;
		local Int is b: px & 255;
		Assert:isTrue(r >= 98 && r <= 102);
		Assert:isTrue(g >= 48 && g <= 52);
		Assert:isTrue(b >= 23 && b <= 27);

		prev:dispose();
		next:dispose();
		out:dispose();
	}

	Function is testDedicatedImageStageRunsOnWorkerThread(){
		local GaussianBlurEffect is blur: ();
		blur:setBlurPercent(pct: 50.0);
		local PixelCanvas is c: (width: 12, height: 12);
		c:clear(color: Color(r: 0, g: 0, b: 0, a: 255):toArgb());
		c:setPixel(x: 6, y: 6, color: Color(r: 240, g: 240, b: 240, a: 255):toArgb());

		ThreadScope:open(
			onError: local Function of Boolean(SpecError is _e){ return false; },
			body: local Function(ThreadScope is _scope){
				local DedicatedImageStage is stage: (effect: blur as ImageEffect);
				stage:start();
				stage:apply(canvas: c);
				stage:stop();
			}
		);

		local Int is center: c:getPixel(x: 6, y: 6);
		local Int is neighbor: c:getPixel(x: 7, y: 6);
		Assert:isTrue((center & 255) < 240);
		Assert:isTrue((neighbor & 255) > 0);
		c:dispose();
	}

	Function is testCoordinatorAggregatesEffectCacheWindow(){
		local PlaybackSpeedEffect is speed: ();
		local VideoInterpolationEffect is interp: ();
		local MediaEffectCoordinator is coord: (speedEffect: speed);
		coord:addAudioEffect(effect: speed as AudioEffect);
		coord:addVideoEffect(effect: interp as VideoEffect);

		# Forward with 60fps interpolation -> 150ms cache.
		Assert:areEqualInt(150, coord:requiredCacheMs());

		# Reverse speed -> 800ms cache dominates.
		speed:setSpeedPercent(pct: -100.0);
		Assert:areEqualInt(800, coord:requiredCacheMs());
		coord:close();
	}
}
