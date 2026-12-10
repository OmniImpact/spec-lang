#! N-Body solar-system gravitational simulation — Spec implementation.
#!
#! Exercises mutable class fields, nested loops over object arrays, and
#! floating-point arithmetic / Math:sqrt.
#!
#! Usage: nb_spec [steps]
#! Output: e0=<v> e1=<v> steps=<N> ms=<ms> rate=<steps/sec>

Class is Body{
	Float is x: 0.0;
	Float is y: 0.0;
	Float is z: 0.0;
	Float is vx: 0.0;
	Float is vy: 0.0;
	Float is vz: 0.0;
	Float is mass: 0.0;

	replace Function is init(Float is x, Float is y, Float is z, Float is vx, Float is vy, Float is vz, Float is mass){
		:x: x; :y: y; :z: z;
		:vx: vx; :vy: vy; :vz: vz;
		:mass: mass;
	}
}

Class is NBody{

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'math', as Math()],
		['base', 'sys', as Output()],
		['base', 'sys', as Process()]
	];

	replace Function is init(Map of String is args){
		local Array of String is argv: rawArgs();
		local Int is steps: 10000000;
		if { argv:length() > 0 } then {
			steps: argv:get(index: 0, default: '10000000'):parseInt(base: 10, default: 10000000);
		}
		if { steps < 1 } then { steps: 1; }

		local Float is pi: 3.141592653589793;
		local Float is solarMass: 4.0 * pi * pi;
		local Float is daysPerYear: 365.24;

		local [Body] is bodies: [
			Body(x: 0.0, y: 0.0, z: 0.0, vx: 0.0, vy: 0.0, vz: 0.0, mass: solarMass),
			Body(x: 4.84143144246472090, y: -1.16032004402742839, z: -0.103622044471123109,
				vx: 0.00166007664274403694 * daysPerYear, vy: 0.00769901118419740425 * daysPerYear, vz: -0.0000690460016972063023 * daysPerYear,
				mass: 0.000954791938424326609 * solarMass),
			Body(x: 8.34336671824457987, y: 4.12479856412430479, z: -0.403523417114321381,
				vx: -0.00276742510726862411 * daysPerYear, vy: 0.00499852801234917238 * daysPerYear, vz: 0.0000230417297573763929 * daysPerYear,
				mass: 0.000285885980666130812 * solarMass),
			Body(x: 12.8943695621391310, y: -15.1111514016986312, z: -0.223307578892655734,
				vx: 0.00296460137564761618 * daysPerYear, vy: 0.00237847173959480950 * daysPerYear, vz: -0.0000296589568540237556 * daysPerYear,
				mass: 0.0000436624404335156298 * solarMass),
			Body(x: 15.3796971148509165, y: -25.9193146099879641, z: 0.179258772950371181,
				vx: 0.00268067772490389322 * daysPerYear, vy: 0.00162824170038242295 * daysPerYear, vz: -0.0000951592254519715870 * daysPerYear,
				mass: 0.0000515138902046611451 * solarMass)
		];

		local Float is px: 0.0; local Float is py: 0.0; local Float is pz: 0.0;
		local Int is k: 0;
		while { k < 5 } {
			local Body is bk: bodies:get(index: k);
			px: px + (bk:vx * bk:mass);
			py: py + (bk:vy * bk:mass);
			pz: pz + (bk:vz * bk:mass);
			k++;
		}
		local Body is sun: bodies:get(index: 0);
		sun:vx: (0.0 - px) / solarMass;
		sun:vy: (0.0 - py) / solarMass;
		sun:vz: (0.0 - pz) / solarMass;

		local Float is e0: :energy(bodies: bodies);
		local Int is t0: clockMs();
		local Int is s: 0;
		while { s < steps } {
			:advance(bodies: bodies, dt: 0.01);
			s++;
		}
		local Int is ms: clockMs() - t0;
		if { ms < 1 } then { ms: 1; }
		local Float is e1: :energy(bodies: bodies);
		local Float is rate: (steps as Float) / ((ms as Float) / 1000.0);
		line("e0={{e0}} e1={{e1}} steps={{steps}} ms={{ms}} rate={{rate}}");
	}

	Function is advance([Body] is bodies, Float is dt){
		local Int is i: 0;
		while { i < 5 } {
			local Body is bi: bodies:get(index: i);
			local Int is j: i + 1;
			while { j < 5 } {
				local Body is bj: bodies:get(index: j);
				local Float is dx: bi:x - bj:x;
				local Float is dy: bi:y - bj:y;
				local Float is dz: bi:z - bj:z;
				local Float is d2: (dx * dx) + (dy * dy) + (dz * dz);
				local Float is dist: Math:sqrt(value: d2);
				local Float is mag: dt / (d2 * dist);
				bi:vx: bi:vx - (dx * bj:mass * mag);
				bi:vy: bi:vy - (dy * bj:mass * mag);
				bi:vz: bi:vz - (dz * bj:mass * mag);
				bj:vx: bj:vx + (dx * bi:mass * mag);
				bj:vy: bj:vy + (dy * bi:mass * mag);
				bj:vz: bj:vz + (dz * bi:mass * mag);
				j++;
			}
			i++;
		}
		i: 0;
		while { i < 5 } {
			local Body is b: bodies:get(index: i);
			b:x: b:x + (dt * b:vx);
			b:y: b:y + (dt * b:vy);
			b:z: b:z + (dt * b:vz);
			i++;
		}
	}

	Function of Float is energy([Body] is bodies){
		local Float is e: 0.0;
		local Int is i: 0;
		while { i < 5 } {
			local Body is bi: bodies:get(index: i);
			e: e + (0.5 * bi:mass * ((bi:vx * bi:vx) + (bi:vy * bi:vy) + (bi:vz * bi:vz)));
			local Int is j: i + 1;
			while { j < 5 } {
				local Body is bj: bodies:get(index: j);
				local Float is dx: bi:x - bj:x;
				local Float is dy: bi:y - bj:y;
				local Float is dz: bi:z - bj:z;
				local Float is dist: Math:sqrt(value: (dx * dx) + (dy * dy) + (dz * dz));
				e: e - ((bi:mass * bj:mass) / dist);
				j++;
			}
			i++;
		}
		return e;
	}
}
