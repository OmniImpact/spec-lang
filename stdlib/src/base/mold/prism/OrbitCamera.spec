#! Package base:mold:prism
#! Orbit camera value type generating world-space primary rays matching Vulkan perspective/orbit transforms.

## Orbit camera defined by [yawRad], [pitchRad], [fovRad], orbit [distance], and target [yOffset].
Form is OrbitCamera{
	replace [String] is namespace: ['base', 'mold', 'prism'];

	merge [[String]] is using: [
		['base', 'math', as Math()],
		['base', 'mold', Mat4],
		['base', 'mold', 'prism', Ray3],
		['base', 'mold', 'topo', Vec3]
	];

	Float is yawRad: 0.0;
	Float is pitchRad: 0.25;
	Float is fovRad: 1.04719755;
	Float is distance: 90.0;
	Float is targetX: 0.0;
	Float is yOffset: 15.0;
	Float is targetZ: 0.0;

	## Returns the Vulkan-compatible combined perspective * orbit view [Mat4] for [aspect], [nearZ], [farZ].
	Function of Mat4 is mvpMatrix(Float is aspect, Float is nearZ: 0.5, Float is farZ: 1200.0){
		local Mat4 is proj: Mat4():perspective(fovRad: fovRad, aspect: aspect, nearZ: nearZ, farZ: farZ);
		local Mat4 is view: Mat4():translate(tx: 0.0, ty: 0.0, tz: -distance)
			:mul(other: Mat4():rotateX(rad: pitchRad))
			:mul(other: Mat4():rotateY(rad: yawRad))
			:mul(other: Mat4():translate(tx: -targetX, ty: -yOffset, tz: -targetZ));
		return proj:mul(other: view);
	}

	## Returns the camera's world-space eye position.
	Function of Vec3 is origin(){
		local Float is cosY: Math:cos(value: -yawRad);
		local Float is sinY: Math:sin(value: -yawRad);
		local Float is cosP: Math:cos(value: -pitchRad);
		local Float is sinP: Math:sin(value: -pitchRad);
		local Float is z1: cosP * distance;
		return Vec3(
			x: sinY * z1 + targetX,
			y: -sinP * distance + yOffset,
			z: cosY * z1 + targetZ
		);
	}

	## Builds a world-space unit primary [Ray3] through pixel ([px], [py]) of a [width]x[height] image.
	Function of Ray3 is rayForPixel(Int is px, Int is py, Int is width, Int is height){
		if { width <= 0 || height <= 0 } then { return Ray3(); }
		local Float is aspect: (width as Float) / (height as Float);
		local Float is tanHalf: Math:tan(value: fovRad * 0.5);
		local Float is ndcX: (2.0 * (((px as Float) + 0.5) / (width as Float))) - 1.0;
		local Float is ndcY: 1.0 - (2.0 * (((py as Float) + 0.5) / (height as Float)));
		local Float is rxCam: ndcX * tanHalf * aspect;
		local Float is ryCam: ndcY * tanHalf;
		local Float is rzCam: -1.0;
		local Float is invLen: 1.0 / Math:sqrt(value: rxCam * rxCam + ryCam * ryCam + rzCam * rzCam);
		local Float is cx: rxCam * invLen;
		local Float is cy: ryCam * invLen;
		local Float is cz: rzCam * invLen;

		local Float is cosP: Math:cos(value: -pitchRad);
		local Float is sinP: Math:sin(value: -pitchRad);
		local Float is cosY: Math:cos(value: -yawRad);
		local Float is sinY: Math:sin(value: -yawRad);

		local Float is dy1: cy * cosP - cz * sinP;
		local Float is dz1: cy * sinP + cz * cosP;
		local Vec3 is dir: (
			x: cx * cosY + dz1 * sinY,
			y: dy1,
			z: -cx * sinY + dz1 * cosY
		);
		local Float is z1: cosP * distance;
		local Vec3 is eye: (
			x: sinY * z1 + targetX,
			y: -sinP * distance + yOffset,
			z: cosY * z1 + targetZ
		);
		return Ray3(origin: eye, dir: dir);
	}
}
