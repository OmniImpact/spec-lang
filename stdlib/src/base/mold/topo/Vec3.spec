#! Package base:mold:topo
#! Immutable 3D vector value type shared by Vulkan scene packing and ray tracing.

## 3D floating-point vector with standard linear algebra operations.
Form is Vec3{
	replace [String] is namespace: ['base', 'mold', 'topo'];

	merge [[String]] is using: [
		['base', 'math', as Math()]
	];

	Float is x: 0.0;
	Float is y: 0.0;
	Float is z: 0.0;

	## Returns `this + [other]`.
	Function of Vec3 is add(Vec3 is other){
		return Vec3(x: x + other:x, y: y + other:y, z: z + other:z);
	}

	## Returns `this - [other]`.
	Function of Vec3 is sub(Vec3 is other){
		return Vec3(x: x - other:x, y: y - other:y, z: z - other:z);
	}

	## Returns `this * [s]`.
	Function of Vec3 is scale(Float is s){
		return Vec3(x: x * s, y: y * s, z: z * s);
	}

	## Returns the dot product `this · [other]`.
	Function of Float is dot(Vec3 is other){
		return x * other:x + y * other:y + z * other:z;
	}

	## Returns the cross product `this × [other]`.
	Function of Vec3 is cross(Vec3 is other){
		return Vec3(
			x: y * other:z - z * other:y,
			y: z * other:x - x * other:z,
			z: x * other:y - y * other:x
		);
	}

	## Returns the squared Euclidean length of this vector.
	Function of Float is lengthSq(){
		return x * x + y * y + z * z;
	}

	## Returns the Euclidean length of this vector.
	Function of Float is length(){
		return Math:sqrt(value: x * x + y * y + z * z);
	}

	## Returns a unit-length vector in the same direction, or `(0, 0, 0)` when near zero.
	Function of Vec3 is normalize(){
		local Float is lenSq: x * x + y * y + z * z;
		if { lenSq <= 0.00000001 } then { return Vec3(); }
		local Float is inv: 1.0 / Math:sqrt(value: lenSq);
		return Vec3(x: x * inv, y: y * inv, z: z * inv);
	}

	## Linearly interpolates between `this` and [other] by [t].
	Function of Vec3 is lerp(Vec3 is other, Float is t){
		return Vec3(
			x: Math:lerp(a: x, b: other:x, t: t),
			y: Math:lerp(a: y, b: other:y, t: t),
			z: Math:lerp(a: z, b: other:z, t: t)
		);
	}
}
