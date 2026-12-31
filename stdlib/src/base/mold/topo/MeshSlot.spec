#! Package base:mold:topo
#! Paired vertex and index [NativeBuffer] slot for indexed GPU triangle meshes.

## Owns a paired vertex and index [NativeBuffer] plus active [indexCount] with ARC cleanup.
Class is MeshSlot{
	replace [String] is namespace: ['base', 'mold', 'topo'];

	merge [[String]] is using: [
		['base', 'sys', NativeBuffer]
	];

	NativeBuffer is verts: ();
	NativeBuffer is indices: ();
	Int is indexCount: 0;

	## Ensures capacity for [vertBytes] and [idxBytes], resetting [indexCount] on failure.
	Function of Boolean is ensure(Int is vertBytes, Int is idxBytes){
		if { !verts:ensure(bytes: vertBytes) || !indices:ensure(bytes: idxBytes) } then {
			indexCount: 0;
			return false;
		}
		return true;
	}

	## Clears active counts while retaining allocated capacity for reuse.
	Function is clear(){
		verts:reset();
		indices:reset();
		indexCount: 0;
	}

	## Releases both native buffers immediately.
	Function is dispose(){
		verts:free();
		indices:free();
		indexCount: 0;
	}

	## ARC failsafe: releases both native buffers.
	Function is destroy(){
		dispose();
	}
}
