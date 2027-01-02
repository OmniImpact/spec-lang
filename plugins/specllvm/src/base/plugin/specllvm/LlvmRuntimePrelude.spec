#! Package base:plugin:specllvm
#! Emits the target-agnostic LLVM IR runtime prelude (ARC, claim pool,
#! closures, boxes, Mem intrinsics, LoopControl, string/container constructors,
#! math intrinsics, CLI arguments, and atomic slots).

Class is LlvmRuntimePrelude{
	replace [String] is namespace: ['base', 'plugin', 'specllvm'];

	merge [[String]] is using: [
		['base', 'struct', Array]
	];

	replace Function is init(){
	}

	Function of Str is emitArcAndPool(Boolean is enablePrune: true){
		return Array([
			emitArcAllocAndRetain(),
			emitArcReleaseSlow(enablePrune: enablePrune),
			emitArcReleaseFastAndPool()
		]):join(separator: '');
	}

	local Function of String is emitArcAllocAndRetain(){
		return '''
@_spec_tls_i64 = internal thread_local global [32 x i64] zeroinitializer
@_spec_arc_prune_state = internal global [8 x i64] zeroinitializer, align 8
@g_spec_active_threads = dso_local global i32 0, align 4
@.str.oom = private unnamed_addr constant [14 x i8] c"Out of memory\00"
%struct.SpecHeader = type { i32, i32, ptr }
define internal noalias ptr @spec_rt_alloc(i64 %size, ptr %destroy) alwaysinline {
  %da = ptrtoint ptr %destroy to i64
  %oa = call i64 @Arc_allocObj(ptr null, i64 %size, i64 %da)
  %obj = inttoptr i64 %oa to ptr
  ret ptr %obj
}
define internal noalias ptr @spec_rt_alloc_acyclic(i64 %size, ptr %destroy) alwaysinline {
  %da = ptrtoint ptr %destroy to i64
  %oa = call i64 @Arc_allocObjAcyclic(ptr null, i64 %size, i64 %da)
  %obj = inttoptr i64 %oa to ptr
  ret ptr %obj
}
@.str.uaf_retain = private unnamed_addr constant [36 x i8] c"arc: retain of already-freed object\00"
@.str.uaf_release = private unnamed_addr constant [37 x i8] c"arc: release of already-freed object\00"
define internal ptr @__spec_rt_retain_slow(ptr %obj) noinline {
  %h = getelementptr inbounds %struct.SpecHeader, ptr %obj, i64 -1
  %dfp = getelementptr inbounds i8, ptr %h, i64 8
  %df = load i64, ptr %dfp, align 8
  %is_freed = icmp eq i64 %df, 73083690742142
  br i1 %is_freed, label %uaf, label %atomic_path
uaf:
  call void @spec_panic(ptr @.str.uaf_retain)
  unreachable
atomic_path:
  %hdr2 = load atomic i64, ptr %h monotonic, align 8
  %sf64 = lshr i64 %hdr2, 32
  %sf2 = trunc i64 %sf64 to i32
  %imm2 = and i32 %sf2, 1
  %is_imm2 = icmp ne i32 %imm2, 0
  br i1 %is_imm2, label %done, label %chk_acyc
chk_acyc:
  %acyc2 = and i32 %sf2, 16
  %is_acyc2 = icmp ne i32 %acyc2, 0
  br i1 %is_acyc2, label %acyc_inc, label %cyclic_inc
acyc_inc:
  %unused_a = atomicrmw add ptr %h, i32 1 monotonic, align 4
  br label %done
cyclic_inc:
  %unused = atomicrmw add ptr %h, i32 1 seq_cst, align 4
  %pa_ptr = getelementptr inbounds [8 x i64], ptr @_spec_arc_prune_state, i64 0, i64 7
  %pa = load atomic i64, ptr %pa_ptr monotonic, align 8
  %is_pa = icmp ne i64 %pa, 0
  br i1 %is_pa, label %do_rescue, label %done
do_rescue:
  %st_i = ptrtoint ptr @_spec_arc_prune_state to i64
  %obj_i = ptrtoint ptr %obj to i64
  call void @Arc_recordPruneRescue(ptr null, i64 %st_i, i64 %obj_i)
  br label %done
done:
  ret ptr %obj
}
define internal ptr @spec_rt_retain(ptr %obj) alwaysinline {
  %isnull = icmp eq ptr %obj, null
  br i1 %isnull, label %done, label %chk_uaf
chk_uaf:
  %h = getelementptr inbounds %struct.SpecHeader, ptr %obj, i64 -1
  %dfp = getelementptr inbounds i8, ptr %h, i64 8
  %df = load i64, ptr %dfp, align 8
  %is_freed = icmp eq i64 %df, 73083690742142
  br i1 %is_freed, label %slow, label %chk_imm
chk_imm:
  %hdr = load atomic i64, ptr %h monotonic, align 8
  %sf64 = lshr i64 %hdr, 32
  %sf = trunc i64 %sf64 to i32
  %imm = and i32 %sf, 1
  %is_imm = icmp ne i32 %imm, 0
  br i1 %is_imm, label %done, label %chk_mt
chk_mt:
  %mt = load atomic i32, ptr @g_spec_active_threads acquire, align 4
  %is_mt = icmp sgt i32 %mt, 0
  br i1 %is_mt, label %mt_chk_acyc, label %fast_inc
fast_inc:
  %rc = trunc i64 %hdr to i32
  %rc1 = add i32 %rc, 1
  store i32 %rc1, ptr %h, align 4
  br label %done
mt_chk_acyc:
  %acyc = and i32 %sf, 16
  %is_acyc = icmp ne i32 %acyc, 0
  br i1 %is_acyc, label %mt_acyc_inc, label %mt_cyc_inc
mt_acyc_inc:
  %unused_a = atomicrmw add ptr %h, i32 1 monotonic, align 4
  br label %done
mt_cyc_inc:
  %unused_c = atomicrmw add ptr %h, i32 1 seq_cst, align 4
  %pa_ptr = getelementptr inbounds [8 x i64], ptr @_spec_arc_prune_state, i64 0, i64 7
  %pa = load atomic i64, ptr %pa_ptr monotonic, align 8
  %is_pa = icmp ne i64 %pa, 0
  br i1 %is_pa, label %mt_rescue, label %done
mt_rescue:
  %st_i = ptrtoint ptr @_spec_arc_prune_state to i64
  %obj_i = ptrtoint ptr %obj to i64
  call void @Arc_recordPruneRescue(ptr null, i64 %st_i, i64 %obj_i)
  br label %done
slow:
  %sr = tail call ptr @__spec_rt_retain_slow(ptr %obj)
  ret ptr %sr
done:
  ret ptr %obj
}
define internal void @spec_rt_mark_immortal(ptr %obj) alwaysinline {
  %isnull = icmp eq ptr %obj, null
  br i1 %isnull, label %done, label %mark
mark:
  %h = getelementptr inbounds %struct.SpecHeader, ptr %obj, i64 -1
  %sfp = getelementptr inbounds %struct.SpecHeader, ptr %h, i32 0, i32 1
  %unused = atomicrmw or ptr %sfp, i32 1 monotonic, align 4
  br label %done
done:
  ret void
}
''';
	}

	local Function of String is emitArcReleaseSlow(Boolean is enablePrune: true){
		local String is fastPruneIr: if({ enablePrune }, {
			'''  %skip_pr = and i32 %sf, 28
  %is_skip_pr = icmp ne i32 %skip_pr, 0
  br i1 %is_skip_pr, label %done, label %fast_chk_pr
fast_chk_pr:
  %has_df = icmp ne i64 %df, 0
  %buf_df = ptrtoint ptr @spec_buf_destroy to i64
  %not_buf = icmp ne i64 %df, %buf_df
  %do_pr = and i1 %has_df, %not_buf
  br i1 %do_pr, label %fast_add_pr, label %done
fast_add_pr:
  %oa_pr = ptrtoint ptr %obj to i64
  call void @Arc_addPossibleRoot(ptr null, i64 %oa_pr)
  br label %done'''
		}, {
			'  br label %done'
		});
		local String is atomicPruneIr: if({ enablePrune }, {
			'''atomic_chk_pr:
  %skip_pr2 = and i32 %sf2, 28
  %is_skip_pr2 = icmp ne i32 %skip_pr2, 0
  br i1 %is_skip_pr2, label %done, label %atomic_chk_pr2
atomic_chk_pr2:
  %has_df2 = icmp ne i64 %df, 0
  %buf_df2 = ptrtoint ptr @spec_buf_destroy to i64
  %not_buf2 = icmp ne i64 %df, %buf_df2
  %do_pr2 = and i1 %has_df2, %not_buf2
  br i1 %do_pr2, label %atomic_add_pr, label %done
atomic_add_pr:
  %oa_pr2 = ptrtoint ptr %obj to i64
  call void @Arc_addPossibleRoot(ptr null, i64 %oa_pr2)
  br label %done'''
		}, {
			"atomic_chk_pr:\n  br label %done"
		});
		return Array([
			'''define internal void @__spec_rt_release_slow(ptr %obj) noinline {
  %h = getelementptr inbounds %struct.SpecHeader, ptr %obj, i64 -1
  %dfp = getelementptr inbounds i8, ptr %h, i64 8
  %df = load i64, ptr %dfp, align 8
  %is_freed = icmp eq i64 %df, 73083690742142
  br i1 %is_freed, label %uaf, label %chk_mt_ok
uaf:
  call void @spec_panic(ptr @.str.uaf_release)
  unreachable
chk_mt_ok:
  %mt = load atomic i32, ptr @g_spec_active_threads acquire, align 4
  %is_mt = icmp sgt i32 %mt, 0
  br i1 %is_mt, label %atomic_path, label %fast_path
fast_path:
  %hdr = load i64, ptr %h, align 8
  %sf64 = lshr i64 %hdr, 32
  %sf = trunc i64 %sf64 to i32
  %imm = and i32 %sf, 1
  %is_imm = icmp ne i32 %imm, 0
  br i1 %is_imm, label %done, label %fast_chk
fast_chk:
  %rc = trunc i64 %hdr to i32
  %is_one = icmp eq i32 %rc, 1
  br i1 %is_one, label %fast_destroy, label %fast_chk0
fast_destroy:
  store i32 0, ptr %h, align 4
  %oa1 = ptrtoint ptr %obj to i64
  call void @Arc_destroyObj(ptr null, i64 %oa1)
  br label %done
fast_chk0:
  %is_zero = icmp eq i32 %rc, 0
  br i1 %is_zero, label %reentrant_slow, label %fast_store
fast_store:
  %rc1 = sub i32 %rc, 1
  store i32 %rc1, ptr %h, align 4''',
			fastPruneIr,
			'''atomic_path:
  %hdr2 = load atomic i64, ptr %h monotonic, align 8
  %sf64_2 = lshr i64 %hdr2, 32
  %sf2 = trunc i64 %sf64_2 to i32
  %imm2 = and i32 %sf2, 1
  %is_imm2 = icmp ne i32 %imm2, 0
  br i1 %is_imm2, label %done, label %atomic_chk0
atomic_chk0:
  %rc0 = trunc i64 %hdr2 to i32
  %is0 = icmp eq i32 %rc0, 0
  br i1 %is0, label %reentrant_slow, label %atomic_chk_acyc
atomic_chk_acyc:
  %acyc_a = and i32 %sf2, 16
  %is_acyc_a = icmp ne i32 %acyc_a, 0
  br i1 %is_acyc_a, label %atomic_dec_acyc, label %atomic_dec
atomic_dec_acyc:
  %old_a = atomicrmw sub ptr %h, i32 1 acq_rel, align 4
  %is1_a = icmp eq i32 %old_a, 1
  br i1 %is1_a, label %atomic_destroy, label %done
atomic_dec:
  %old = atomicrmw sub ptr %h, i32 1 seq_cst, align 4
  %is1 = icmp eq i32 %old, 1
  br i1 %is1, label %atomic_destroy, label %atomic_chk_pa
atomic_chk_pa:
  %pa_ptr = getelementptr inbounds [8 x i64], ptr @_spec_arc_prune_state, i64 0, i64 7
  %pa = load atomic i64, ptr %pa_ptr monotonic, align 8
  %is_pa = icmp ne i64 %pa, 0
  br i1 %is_pa, label %atomic_rescue, label %atomic_chk_pr
atomic_rescue:
  %st_i = ptrtoint ptr @_spec_arc_prune_state to i64
  %obj_i = ptrtoint ptr %obj to i64
  call void @Arc_recordPruneRescue(ptr null, i64 %st_i, i64 %obj_i)
  br label %atomic_chk_pr''',
			atomicPruneIr,
			'''atomic_destroy:
  %oa2 = ptrtoint ptr %obj to i64
  call void @Arc_destroyObj(ptr null, i64 %oa2)
  br label %done
reentrant_slow:
  %oa0 = ptrtoint ptr %obj to i64
  call void @Arc_release(ptr null, i64 %oa0)
  br label %done
done:
  ret void
}
'''
		]):join(separator: "\n");
	}

	local Function of String is emitArcReleaseFastAndPool(){
		return '''define internal void @spec_rt_release(ptr %obj) alwaysinline {
  %isnull = icmp eq ptr %obj, null
  br i1 %isnull, label %done, label %chk_uaf
chk_uaf:
  %h = getelementptr inbounds %struct.SpecHeader, ptr %obj, i64 -1
  %dfp = getelementptr inbounds i8, ptr %h, i64 8
  %df = load i64, ptr %dfp, align 8
  %is_freed = icmp eq i64 %df, 73083690742142
  br i1 %is_freed, label %slow, label %chk_imm
chk_imm:
  %hdr = load atomic i64, ptr %h monotonic, align 8
  %sf64 = lshr i64 %hdr, 32
  %sf = trunc i64 %sf64 to i32
  %imm = and i32 %sf, 1
  %is_imm = icmp ne i32 %imm, 0
  br i1 %is_imm, label %done, label %chk_mt
chk_mt:
  %mt = load atomic i32, ptr @g_spec_active_threads acquire, align 4
  %is_mt = icmp sgt i32 %mt, 0
  br i1 %is_mt, label %mt_chk, label %fast_chk
fast_chk:
  %rc = trunc i64 %hdr to i32
  %need_slow = icmp ule i32 %rc, 1
  br i1 %need_slow, label %slow, label %fast_dec
fast_dec:
  %skip_pr = and i32 %sf, 28
  %is_skip_pr = icmp ne i32 %skip_pr, 0
  br i1 %is_skip_pr, label %fast_store, label %slow
fast_store:
  %rc1 = sub i32 %rc, 1
  store i32 %rc1, ptr %h, align 4
  br label %done
mt_chk:
  %mrc = trunc i64 %hdr to i32
  %m_is0 = icmp eq i32 %mrc, 0
  br i1 %m_is0, label %slow, label %mt_chk_acyc
mt_chk_acyc:
  %m_acyc = and i32 %sf, 16
  %m_is_acyc = icmp ne i32 %m_acyc, 0
  br i1 %m_is_acyc, label %mt_dec_acyc, label %slow
mt_dec_acyc:
  %m_old = atomicrmw sub ptr %h, i32 1 acq_rel, align 4
  %m_is1 = icmp eq i32 %m_old, 1
  br i1 %m_is1, label %mt_destroy, label %done
mt_destroy:
  %m_oa = ptrtoint ptr %obj to i64
  call void @Arc_destroyObj(ptr null, i64 %m_oa)
  br label %done
slow:
  tail call void @__spec_rt_release_slow(ptr %obj)
  ret void
done:
  ret void
}
define internal i64 @spec_pool_frame() alwaysinline {
  %t = call i64 @Pool_poolFrame(ptr null)
  ret i64 %t
}
define internal void @spec_pool_release_to(i64 %mark) alwaysinline {
  call void @Pool_poolReleaseTo(ptr null, i64 %mark)
  ret void
}
define internal void @spec_pool_release_to_transfer(i64 %mark, ptr %keep) alwaysinline {
  %ka = ptrtoint ptr %keep to i64
  call void @Pool_releaseToTransferring(ptr null, i64 %mark, i64 %ka)
  ret void
}
define internal void @spec_pool_unclaim_addr(i64 %addr) alwaysinline {
  call void @Pool_unclaimAddr(ptr null, i64 %addr)
  ret void
}
define internal ptr @spec_claim_pool(ptr %obj) alwaysinline {
  %oa = ptrtoint ptr %obj to i64
  %ra = call i64 @Pool_claimPool(ptr null, i64 %oa)
  %res = inttoptr i64 %ra to ptr
  ret ptr %res
}
define void @spec_pool_thread_cleanup() nounwind {
  call void @Cleanup_threadCleanup(ptr null)
  call void @Pool_threadCleanup(ptr null)
  ret void
}''';
	}

	Function of Str is emitClosuresAndBoxes(){
		return '''
%struct.SpecClosure = type { ptr, ptr, ptr, i64 }
@.str.closure_arity = private unnamed_addr constant [50 x i8] c"closure called with fewer arguments than declared\00"
define internal void @spec_rt_check_closure_arity(ptr %c, i64 %passed) alwaysinline {
  %isnull = icmp eq ptr %c, null
  br i1 %isnull, label %ok, label %chk
chk:
  %ap = getelementptr inbounds %struct.SpecClosure, ptr %c, i32 0, i32 3
  %need = load i64, ptr %ap
  %bad = icmp slt i64 %passed, %need
  br i1 %bad, label %fail, label %ok
fail:
  call void @spec_panic(ptr @.str.closure_arity)
  unreachable
ok:
  ret void
}
define void @__spec_closure_destroy(ptr %self) {
  %isnull = icmp eq ptr %self, null
  br i1 %isnull, label %done, label %chk
chk:
  %ep = getelementptr inbounds %struct.SpecClosure, ptr %self, i32 0, i32 1
  %env = load ptr, ptr %ep
  %dp = getelementptr inbounds %struct.SpecClosure, ptr %self, i32 0, i32 2
  %d = load ptr, ptr %dp
  %has_env = icmp ne ptr %env, null
  %has_d = icmp ne ptr %d, null
  %both = and i1 %has_env, %has_d
  br i1 %both, label %call_d, label %done
call_d:
  call void %d(ptr %env)
  store ptr null, ptr %ep
  br label %done
done:
  ret void
}
define void @__spec_closure_visit(ptr %self, ptr %cb) {
  %isnull = icmp eq ptr %self, null
  br i1 %isnull, label %done, label %chk
chk:
  %ep = getelementptr inbounds %struct.SpecClosure, ptr %self, i32 0, i32 1
  %env = load ptr, ptr %ep
  %dp = getelementptr inbounds %struct.SpecClosure, ptr %self, i32 0, i32 2
  %d = load ptr, ptr %dp
  %has_env = icmp ne ptr %env, null
  %has_d = icmp ne ptr %d, null
  %both = and i1 %has_env, %has_d
  br i1 %both, label %call_v, label %done
call_v:
  %da = ptrtoint ptr %d to i64
  %ea = ptrtoint ptr %env to i64
  %cba = ptrtoint ptr %cb to i64
  call void @Arc_visitByDestroy(ptr null, i64 %da, i64 %ea, i64 %cba)
  br label %done
done:
  ret void
}
define internal ptr @spec_rt_closure_new_arity(ptr %fn, ptr %env, ptr %destroy_env, i64 %arity) {
  %c = call ptr @spec_rt_alloc(i64 32, ptr @__spec_closure_destroy)
  %fp = getelementptr inbounds %struct.SpecClosure, ptr %c, i32 0, i32 0
  store ptr %fn, ptr %fp
  %ep = getelementptr inbounds %struct.SpecClosure, ptr %c, i32 0, i32 1
  store ptr %env, ptr %ep
  %dp = getelementptr inbounds %struct.SpecClosure, ptr %c, i32 0, i32 2
  store ptr %destroy_env, ptr %dp
  %ap = getelementptr inbounds %struct.SpecClosure, ptr %c, i32 0, i32 3
  store i64 %arity, ptr %ap
  ret ptr %c
}
define internal ptr @spec_rt_closure_new(ptr %fn, ptr %env, ptr %destroy_env) {
  %c = call ptr @spec_rt_closure_new_arity(ptr %fn, ptr %env, ptr %destroy_env, i64 0)
  ret ptr %c
}
%struct.SpecBox = type { i64, i1 }
define void @__spec_box_destroy(ptr %self) {
  %isnull = icmp eq ptr %self, null
  br i1 %isnull, label %done, label %chk
chk:
  %ap = getelementptr inbounds %struct.SpecBox, ptr %self, i32 0, i32 1
  %is_arc = load i1, ptr %ap
  br i1 %is_arc, label %rel, label %done
rel:
  %vp = getelementptr inbounds %struct.SpecBox, ptr %self, i32 0, i32 0
  %vi = load i64, ptr %vp
  %nz = icmp ne i64 %vi, 0
  br i1 %nz, label %do_rel, label %done
do_rel:
  %vptr = inttoptr i64 %vi to ptr
  call void @spec_rt_release(ptr %vptr)
  store i64 0, ptr %vp
  br label %done
done:
  ret void
}
define void @__spec_box_visit(ptr %self, ptr %cb) {
  %isnull = icmp eq ptr %self, null
  br i1 %isnull, label %done, label %chk
chk:
  %ap = getelementptr inbounds %struct.SpecBox, ptr %self, i32 0, i32 1
  %is_arc = load i1, ptr %ap
  br i1 %is_arc, label %vis, label %done
vis:
  %vp = getelementptr inbounds %struct.SpecBox, ptr %self, i32 0, i32 0
  %vi = load i64, ptr %vp
  %nz = icmp ne i64 %vi, 0
  br i1 %nz, label %do_vis, label %done
do_vis:
  call void %cb(i64 %vi)
  br label %done
done:
  ret void
}
define internal ptr @spec_rt_box_new(i64 %val, i1 %is_arc) {
  %b = call ptr @spec_rt_alloc(i64 16, ptr @__spec_box_destroy)
  %vp = getelementptr inbounds %struct.SpecBox, ptr %b, i32 0, i32 0
  store i64 %val, ptr %vp
  %ap = getelementptr inbounds %struct.SpecBox, ptr %b, i32 0, i32 1
  store i1 %is_arc, ptr %ap
  ret ptr %b
}
define internal ptr @spec_rt_box_get(ptr %b) {
  %isnull = icmp eq ptr %b, null
  br i1 %isnull, label %null_ret, label %ok
null_ret:
  ret ptr null
ok:
  %vp = getelementptr inbounds %struct.SpecBox, ptr %b, i32 0, i32 0
  %vi = load i64, ptr %vp
  %vptr = inttoptr i64 %vi to ptr
  %ap = getelementptr inbounds %struct.SpecBox, ptr %b, i32 0, i32 1
  %is_arc = load i1, ptr %ap
  %nz = icmp ne i64 %vi, 0
  %do_arc = and i1 %is_arc, %nz
  br i1 %do_arc, label %arc, label %done
arc:
  call ptr @spec_rt_retain(ptr %vptr)
  call ptr @spec_claim_pool(ptr %vptr)
  br label %done
done:
  ret ptr %vptr
}
define internal void @spec_rt_box_set(ptr %b, ptr %new_val) {
  %isnull = icmp eq ptr %b, null
  br i1 %isnull, label %done, label %ok
ok:
  %ap = getelementptr inbounds %struct.SpecBox, ptr %b, i32 0, i32 1
  %is_arc = load i1, ptr %ap
  %vp = getelementptr inbounds %struct.SpecBox, ptr %b, i32 0, i32 0
  %new_i = ptrtoint ptr %new_val to i64
  br i1 %is_arc, label %arc, label %store_val
arc:
  %nn = icmp ne ptr %new_val, null
  br i1 %nn, label %do_ret, label %chk_old
do_ret:
  call ptr @spec_rt_retain(ptr %new_val)
  br label %chk_old
chk_old:
  %old_i = load i64, ptr %vp
  %onz = icmp ne i64 %old_i, 0
  br i1 %onz, label %do_rel, label %store_val
do_rel:
  %old_p = inttoptr i64 %old_i to ptr
  call ptr @spec_claim_pool(ptr %old_p)
  br label %store_val
store_val:
  store i64 %new_i, ptr %vp
  br label %done
done:
  ret void
}''';
	}

	Function of Str is emitMemIntrinsics(){
		return "{{emitMemAllocAndLoadStore()}}{{emitMemObjAndString()}}{{emitMemAtomics()}}{{emitMemReflectAndVisit()}}";
	}

	local Function of Str is emitMemAllocAndLoadStore(){
		return '''
@.str.mem_null = private unnamed_addr constant [27 x i8] c"null pointer passed to Mem\00"
define internal void @__spec_mem_check_ptr(i64 %p) alwaysinline {
  %z = icmp eq i64 %p, 0
  br i1 %z, label %fail, label %ok
fail:
  call void @spec_panic(ptr @.str.mem_null)
  unreachable
ok:
  ret void
}
define internal void @__spec_mem_check_ptr_nz(i64 %p, i64 %bytes) alwaysinline {
  %gt = icmp sgt i64 %bytes, 0
  %z = icmp eq i64 %p, 0
  %bad = and i1 %gt, %z
  br i1 %bad, label %fail, label %ok
fail:
  call void @spec_panic(ptr @.str.mem_null)
  unreachable
ok:
  ret void
}
define internal i64 @__spec_mem_alloc(i64 %bytes) alwaysinline {
  %a = call i64 @Heap_allocMem(ptr null, i64 %bytes)
  ret i64 %a
}
define internal i64 @__spec_mem_realloc(i64 %ptr, i64 %bytes) alwaysinline {
  %a = call i64 @Heap_reallocMem(ptr null, i64 %ptr, i64 %bytes)
  ret i64 %a
}
define internal void @__spec_mem_free(i64 %ptr) alwaysinline {
  call void @Heap_freeMem(ptr null, i64 %ptr)
  ret void
}
define internal void @__spec_mem_copy(i64 %dst, i64 %src, i64 %bytes) alwaysinline {
  %gt = icmp sgt i64 %bytes, 0
  br i1 %gt, label %do_cp, label %done
do_cp:
  %d = inttoptr i64 %dst to ptr
  %s = inttoptr i64 %src to ptr
  call ptr @memcpy(ptr %d, ptr %s, i64 %bytes)
  br label %done
done:
  ret void
}
define internal void @__spec_mem_move(i64 %dst, i64 %src, i64 %bytes) alwaysinline {
  %gt = icmp sgt i64 %bytes, 0
  br i1 %gt, label %do_mv, label %done
do_mv:
  %d = inttoptr i64 %dst to ptr
  %s = inttoptr i64 %src to ptr
  call ptr @memmove(ptr %d, ptr %s, i64 %bytes)
  br label %done
done:
  ret void
}
define internal void @__spec_mem_set(i64 %dst, i64 %val, i64 %bytes) alwaysinline {
  %gt = icmp sgt i64 %bytes, 0
  br i1 %gt, label %do_set, label %done
do_set:
  %d = inttoptr i64 %dst to ptr
  %v32 = trunc i64 %val to i32
  call ptr @memset(ptr %d, i32 %v32, i64 %bytes)
  br label %done
done:
  ret void
}
define internal i64 @__spec_mem_cmp(i64 %a, i64 %b, i64 %bytes) alwaysinline {
  %le = icmp sle i64 %bytes, 0
  br i1 %le, label %zero, label %do_cmp
zero:
  ret i64 0
do_cmp:
  %pa = inttoptr i64 %a to ptr
  %pb = inttoptr i64 %b to ptr
  %r32 = call i32 @memcmp(ptr %pa, ptr %pb, i64 %bytes)
  %r64 = sext i32 %r32 to i64
  ret i64 %r64
}
define internal i64 @__spec_mem_cstr_len(i64 %addr) alwaysinline {
  %eq = icmp eq i64 %addr, 0
  br i1 %eq, label %zero, label %do_len
zero:
  ret i64 0
do_len:
  %p = inttoptr i64 %addr to ptr
  %n = call i64 @strlen(ptr %p)
  ret i64 %n
}
define internal i64 @__spec_mem_load_i64(i64 %base, i64 %off) alwaysinline {
  %p0 = inttoptr i64 %base to ptr
  %p = getelementptr i8, ptr %p0, i64 %off
  %v = load i64, ptr %p
  ret i64 %v
}
define internal void @__spec_mem_store_i64(i64 %base, i64 %off, i64 %val) alwaysinline {
  %p0 = inttoptr i64 %base to ptr
  %p = getelementptr i8, ptr %p0, i64 %off
  store i64 %val, ptr %p
  ret void
}
define internal i64 @__spec_mem_tls_get_i64(i64 %slot) alwaysinline {
  %m = and i64 %slot, 31
  %p = getelementptr [32 x i64], ptr @_spec_tls_i64, i64 0, i64 %m
  %v = load i64, ptr %p
  ret i64 %v
}
define internal void @__spec_mem_tls_set_i64(i64 %slot, i64 %val) alwaysinline {
  %m = and i64 %slot, 31
  %p = getelementptr [32 x i64], ptr @_spec_tls_i64, i64 0, i64 %m
  store i64 %val, ptr %p
  ret void
}
define internal i64 @__spec_mem_load_i32(i64 %base, i64 %off) alwaysinline {
  %p0 = inttoptr i64 %base to ptr
  %p = getelementptr i8, ptr %p0, i64 %off
  %v = load i32, ptr %p
  %ext = zext i32 %v to i64
  ret i64 %ext
}
define internal i64 @__spec_mem_load_u32(i64 %base, i64 %off) alwaysinline {
  %p0 = inttoptr i64 %base to ptr
  %p = getelementptr i8, ptr %p0, i64 %off
  %v = load i32, ptr %p
  %ext = zext i32 %v to i64
  ret i64 %ext
}
define internal i64 @__spec_mem_load_s32(i64 %base, i64 %off) alwaysinline {
  %p0 = inttoptr i64 %base to ptr
  %p = getelementptr i8, ptr %p0, i64 %off
  %v = load i32, ptr %p
  %ext = sext i32 %v to i64
  ret i64 %ext
}
define internal void @__spec_mem_store_i32(i64 %base, i64 %off, i64 %val) alwaysinline {
  %p0 = inttoptr i64 %base to ptr
  %p = getelementptr i8, ptr %p0, i64 %off
  %tr = trunc i64 %val to i32
  store i32 %tr, ptr %p
  ret void
}
define internal i64 @__spec_mem_load_byte(i64 %base, i64 %off) alwaysinline {
  %p0 = inttoptr i64 %base to ptr
  %p = getelementptr i8, ptr %p0, i64 %off
  %v = load i8, ptr %p
  %ext = zext i8 %v to i64
  ret i64 %ext
}
define internal void @__spec_mem_store_byte(i64 %base, i64 %off, i64 %val) alwaysinline {
  %p0 = inttoptr i64 %base to ptr
  %p = getelementptr i8, ptr %p0, i64 %off
  %tr = trunc i64 %val to i8
  store i8 %tr, ptr %p
  ret void
}
define internal ptr @__spec_mem_load_ptr(i64 %base, i64 %off) alwaysinline {
  %p0 = inttoptr i64 %base to ptr
  %p = getelementptr i8, ptr %p0, i64 %off
  %v = load ptr, ptr %p
  ret ptr %v
}
define internal ptr @__spec_mem_load_ptr_or(i64 %base, i64 %off, ptr %def) alwaysinline {
  %bz = icmp eq i64 %base, 0
  br i1 %bz, label %use_def, label %do_ld
do_ld:
  %p0 = inttoptr i64 %base to ptr
  %p = getelementptr i8, ptr %p0, i64 %off
  %v = load ptr, ptr %p
  %vz = icmp eq ptr %v, null
  br i1 %vz, label %use_def, label %ok
use_def:
  ret ptr %def
ok:
  ret ptr %v
}
define internal void @__spec_mem_store_ptr(i64 %base, i64 %off, ptr %val) alwaysinline {
  %p0 = inttoptr i64 %base to ptr
  %p = getelementptr i8, ptr %p0, i64 %off
  store ptr %val, ptr %p
  ret void
}
define internal double @__spec_mem_load_f64(i64 %base, i64 %off) alwaysinline {
  %p0 = inttoptr i64 %base to ptr
  %p = getelementptr i8, ptr %p0, i64 %off
  %v = load double, ptr %p
  ret double %v
}
define internal void @__spec_mem_store_f64(i64 %base, i64 %off, double %val) alwaysinline {
  %p0 = inttoptr i64 %base to ptr
  %p = getelementptr i8, ptr %p0, i64 %off
  store double %val, ptr %p
  ret void
}''';
	}

	local Function of Str is emitMemObjAndString(){
		return '''
define internal i64 @__spec_mem_obj_to_addr(ptr %obj) alwaysinline {
  %a = ptrtoint ptr %obj to i64
  ret i64 %a
}
define internal ptr @__spec_mem_addr_to_obj(i64 %addr) alwaysinline {
  %p = inttoptr i64 %addr to ptr
  ret ptr %p
}
define internal ptr @__spec_mem_addr_to_obj_or(i64 %addr, ptr %def) alwaysinline {
  %z = icmp eq i64 %addr, 0
  %p = inttoptr i64 %addr to ptr
  %res = select i1 %z, ptr %def, ptr %p
  ret ptr %res
}
define internal i64 @__spec_mem_retain_addr(i64 %addr) alwaysinline {
  %nz = icmp ne i64 %addr, 0
  br i1 %nz, label %do_ret, label %done
do_ret:
  %p = inttoptr i64 %addr to ptr
  call ptr @spec_rt_retain(ptr %p)
  br label %done
done:
  ret i64 %addr
}
define internal void @__spec_mem_release_addr(i64 %addr) alwaysinline {
  %nz = icmp ne i64 %addr, 0
  br i1 %nz, label %do_rel, label %done
do_rel:
  %p = inttoptr i64 %addr to ptr
  call void @spec_rt_release(ptr %p)
  br label %done
done:
  ret void
}
define internal i64 @__spec_mem_claim_pool_addr(i64 %addr) alwaysinline {
  %nz = icmp ne i64 %addr, 0
  br i1 %nz, label %do_cl, label %done
do_cl:
  %p = inttoptr i64 %addr to ptr
  call ptr @spec_claim_pool(ptr %p)
  br label %done
done:
  ret i64 %addr
}
define internal ptr @__spec_mem_str_from_bytes(i64 %srcAddr, i64 %len) alwaysinline {
  %has_src = icmp ne i64 %srcAddr, 0
  %pos_len = icmp sgt i64 %len, 0
  %non_empty = and i1 %has_src, %pos_len
  br i1 %non_empty, label %alloc_buf, label %empty
empty:
  %emp = getelementptr inbounds i8, ptr @.spec_empty_str_obj, i64 16
  ret ptr %emp
alloc_buf:
  %b = call noalias ptr @spec_rt_alloc(i64 64, ptr @spec_buf_destroy)
  %es_p = getelementptr inbounds i8, ptr %b, i64 24
  store i64 1, ptr %es_p, align 8
  %len_p = getelementptr inbounds i8, ptr %b, i64 8
  store i64 %len, ptr %len_p, align 8
  %src = inttoptr i64 %srcAddr to ptr
  %fits_sbo = icmp ule i64 %len, 23
  br i1 %fits_sbo, label %sbo, label %heap
sbo:
  %ib1 = getelementptr inbounds i8, ptr %b, i64 36
  store ptr %ib1, ptr %b, align 8
  %cap_p1 = getelementptr inbounds i8, ptr %b, i64 16
  store i64 24, ptr %cap_p1, align 8
  call ptr @memcpy(ptr %ib1, ptr %src, i64 %len)
  ret ptr %b
heap:
  %need = add i64 %len, 1
  %hda = call i64 @__spec_mem_alloc(i64 %need)
  %hd = inttoptr i64 %hda to ptr
  store ptr %hd, ptr %b, align 8
  %cap_p2 = getelementptr inbounds i8, ptr %b, i64 16
  store i64 %need, ptr %cap_p2, align 8
  %ck_p2 = getelementptr inbounds i8, ptr %b, i64 40
  store i64 0, ptr %ck_p2, align 8
  call ptr @memcpy(ptr %hd, ptr %src, i64 %len)
  %nul_p = getelementptr inbounds i8, ptr %hd, i64 %len
  store i8 0, ptr %nul_p, align 1
  ret ptr %b
}
define internal ptr @__spec_mem_intern_str(ptr %b) alwaysinline {
  %c = call ptr @spec_buf_to_cstring(ptr %b)
  %s = call ptr @spec_string_intern(ptr %c)
  ret ptr %s
}
define internal i64 @__spec_fmt_i64_into(i64 %dst_addr, i64 %v) alwaysinline {
entry:
  %dst = inttoptr i64 %dst_addr to ptr
  %is_zero = icmp eq i64 %v, 0
  br i1 %is_zero, label %zero, label %nonzero
zero:
  store i8 48, ptr %dst, align 1
  ret i64 1
nonzero:
  %tmp = alloca [24 x i8], align 1
  %is_neg = icmp slt i64 %v, 0
  %neg_v = sub i64 0, %v
  %u0 = select i1 %is_neg, i64 %neg_v, i64 %v
  br label %loop
loop:
  %u = phi i64 [ %u0, %nonzero ], [ %q, %loop ]
  %pos = phi i64 [ 24, %nonzero ], [ %pos1, %loop ]
  %q = udiv i64 %u, 10
  %r = urem i64 %u, 10
  %ch64 = add i64 %r, 48
  %ch = trunc i64 %ch64 to i8
  %pos1 = sub i64 %pos, 1
  %tp = getelementptr inbounds [24 x i8], ptr %tmp, i64 0, i64 %pos1
  store i8 %ch, ptr %tp, align 1
  %more = icmp ne i64 %q, 0
  br i1 %more, label %loop, label %done_digits
done_digits:
  br i1 %is_neg, label %add_sign, label %copy_out
add_sign:
  %pos_s = sub i64 %pos1, 1
  %sp = getelementptr inbounds [24 x i8], ptr %tmp, i64 0, i64 %pos_s
  store i8 45, ptr %sp, align 1
  br label %copy_out
copy_out:
  %start = phi i64 [ %pos1, %done_digits ], [ %pos_s, %add_sign ]
  %len = sub i64 24, %start
  %src = getelementptr inbounds [24 x i8], ptr %tmp, i64 0, i64 %start
  call ptr @memcpy(ptr %dst, ptr %src, i64 %len)
  ret i64 %len
}
define internal ptr @__spec_intern_cached(ptr %lit, ptr %slot) alwaysinline {
  %c = load atomic ptr, ptr %slot acquire, align 8
  %ok = icmp ne ptr %c, null
  br i1 %ok, label %hit, label %miss
hit:
  ret ptr %c
miss:
  %s = call ptr @spec_string_intern(ptr %lit)
  store atomic ptr %s, ptr %slot release, align 8
  ret ptr %s
}
define internal void @__spec_mem_panic(ptr %b) alwaysinline {
  %c = call ptr @spec_buf_to_cstring(ptr %b)
  call void @spec_panic(ptr %c)
  ret void
}
define internal i64 @__spec_mem_float_to_bits(double %v) alwaysinline {
  %b = bitcast double %v to i64
  ret i64 %b
}
define internal double @__spec_mem_bits_to_float(i64 %b) alwaysinline {
  %v = bitcast i64 %b to double
  ret double %v
}''';
	}

	local Function of Str is emitMemAtomics(){
		return '''
define internal i64 @__spec_mem_atomic_load_i32(i64 %addr) alwaysinline {
  %p = inttoptr i64 %addr to ptr
  %v = load atomic i32, ptr %p monotonic, align 4
  %ext = zext i32 %v to i64
  ret i64 %ext
}
define internal void @__spec_mem_atomic_store_i32(i64 %addr, i64 %val) alwaysinline {
  %p = inttoptr i64 %addr to ptr
  %tr = trunc i64 %val to i32
  store atomic i32 %tr, ptr %p release, align 4
  ret void
}
define internal i64 @__spec_mem_atomic_add_i32(i64 %addr, i64 %delta) alwaysinline {
  %p = inttoptr i64 %addr to ptr
  %tr = trunc i64 %delta to i32
  %old = atomicrmw add ptr %p, i32 %tr monotonic, align 4
  %ext = zext i32 %old to i64
  ret i64 %ext
}
define internal i64 @__spec_mem_atomic_sub_i32(i64 %addr, i64 %delta) alwaysinline {
  %p = inttoptr i64 %addr to ptr
  %tr = trunc i64 %delta to i32
  %old = atomicrmw sub ptr %p, i32 %tr acq_rel, align 4
  %ext = zext i32 %old to i64
  ret i64 %ext
}
define internal i64 @__spec_mem_atomic_load_i64(i64 %addr) alwaysinline {
  %p = inttoptr i64 %addr to ptr
  %v = load atomic i64, ptr %p acquire, align 8
  ret i64 %v
}
define internal void @__spec_mem_atomic_store_i64(i64 %addr, i64 %val) alwaysinline {
  %p = inttoptr i64 %addr to ptr
  store atomic i64 %val, ptr %p release, align 8
  ret void
}
define internal i64 @__spec_mem_atomic_add_i64(i64 %addr, i64 %delta) alwaysinline {
  %p = inttoptr i64 %addr to ptr
  %old = atomicrmw add ptr %p, i64 %delta seq_cst, align 8
  ret i64 %old
}
define internal i1 @__spec_mem_atomic_cas_i64(i64 %addr, i64 %exp, i64 %des) alwaysinline {
  %p = inttoptr i64 %addr to ptr
  %res = cmpxchg ptr %p, i64 %exp, i64 %des acq_rel monotonic, align 8
  %ok = extractvalue { i64, i1 } %res, 1
  ret i1 %ok
}
define internal noalias ptr @__spec_atomic_cell_new(i64 %init) alwaysinline {
  %p = call ptr @spec_rt_alloc(i64 8, ptr null)
  store atomic i64 %init, ptr %p release, align 8
  ret ptr %p
}
define internal i64 @__spec_atomic_cell_load(ptr %cell) alwaysinline {
  %v = load atomic i64, ptr %cell acquire, align 8
  ret i64 %v
}
define internal void @__spec_atomic_cell_store(ptr %cell, i64 %val) alwaysinline {
  store atomic i64 %val, ptr %cell release, align 8
  ret void
}
define internal i64 @__spec_atomic_cell_add(ptr %cell, i64 %delta) alwaysinline {
  %old = atomicrmw add ptr %cell, i64 %delta seq_cst, align 8
  ret i64 %old
}
define internal i64 @__spec_atomic_cell_sub(ptr %cell, i64 %delta) alwaysinline {
  %old = atomicrmw sub ptr %cell, i64 %delta seq_cst, align 8
  ret i64 %old
}
define internal i1 @__spec_atomic_cell_cas(ptr %cell, i64 %exp, i64 %des) alwaysinline {
  %res = cmpxchg ptr %cell, i64 %exp, i64 %des seq_cst acquire, align 8
  %ok = extractvalue { i64, i1 } %res, 1
  ret i1 %ok
}''';
	}

	local Function of Str is emitMemReflectAndVisit(){
		return '''
define internal void @__spec_mem_call_destroy(i64 %fnAddr, i64 %objAddr) alwaysinline {
  %fn = inttoptr i64 %fnAddr to ptr
  %obj = inttoptr i64 %objAddr to ptr
  call void %fn(ptr %obj)
  ret void
}
define internal void @__spec_arc_visit_edge(i64 %child) {
  call void @Arc_onVisitEdge(ptr null, i64 %child)
  ret void
}
define internal void @__spec_mem_call_visit(i64 %fnAddr, i64 %objAddr, i64 %cbAddr) alwaysinline {
  %fn = inttoptr i64 %fnAddr to ptr
  %obj = inttoptr i64 %objAddr to ptr
  %cb = inttoptr i64 %cbAddr to ptr
  call void %fn(ptr %obj, ptr %cb)
  ret void
}
define internal void @__spec_mem_call_visit_arc(i64 %fnAddr, i64 %objAddr) alwaysinline {
  %fn = inttoptr i64 %fnAddr to ptr
  %obj = inttoptr i64 %objAddr to ptr
  call void %fn(ptr %obj, ptr @__spec_arc_visit_edge)
  ret void
}
define internal void @__spec_mem_call_visit_cb(i64 %cbAddr, i64 %childAddr) alwaysinline {
  %cb = inttoptr i64 %cbAddr to ptr
  call void %cb(i64 %childAddr)
  ret void
}
define internal ptr @__spec_mem_call_construct(i64 %fnAddr) alwaysinline {
  %fn = inttoptr i64 %fnAddr to ptr
  %obj = call ptr %fn()
  ret ptr %obj
}
define internal i64 @__spec_mem_class_reg_addr() alwaysinline {
  %a = ptrtoint ptr @spec_class_registry to i64
  ret i64 %a
}
define internal i64 @__spec_mem_class_reg_count() alwaysinline {
  %c32 = call i32 @spec_class_registry_count()
  %c64 = zext i32 %c32 to i64
  ret i64 %c64
}
define internal i64 @__spec_mem_held_reg_addr() alwaysinline {
  %a = ptrtoint ptr @spec_held_registry to i64
  ret i64 %a
}
define internal i64 @__spec_mem_visit_reg_addr() alwaysinline {
  %p = call ptr @spec_visit_registry_data()
  %a = ptrtoint ptr %p to i64
  ret i64 %a
}
define internal i64 @__spec_mem_visit_reg_count() alwaysinline {
  %c32 = call i32 @spec_visit_registry_len()
  %c64 = zext i32 %c32 to i64
  ret i64 %c64
}
define internal i64 @__spec_mem_arc_prune_state_addr() alwaysinline {
  %a = ptrtoint ptr @_spec_arc_prune_state to i64
  ret i64 %a
}
define internal ptr @__spec_mem_cstr_to_str(i64 %cstrAddr) alwaysinline {
  %p = inttoptr i64 %cstrAddr to ptr
  %s = call ptr @spec_string_intern(ptr %p)
  ret ptr %s
}''';
	}

	Function of Str is emitTypeAndStringHelpers(){
		return '''
@_spec_intern_state = internal global [2 x i64] zeroinitializer, align 8
define internal ptr @spec_string_intern(ptr %c) nounwind {
  %ca = ptrtoint ptr %c to i64
  %sa = ptrtoint ptr @_spec_intern_state to i64
  %ra = call i64 @Intern_internCstr(ptr null, i64 %ca, i64 %sa)
  %s = inttoptr i64 %ra to ptr
  ret ptr %s
}
declare i64 @spec_rt_random_bytes(i64, i64) nounwind
declare void @spec_rt_wait_word(i64, i64, i64) nounwind
declare void @spec_rt_wake_word(i64) nounwind
declare i64 @spec_rt_slab_alloc() nounwind
declare void @spec_rt_slab_free(i64) nounwind
declare i64 @spec_rt_vm_alloc(i64) nounwind
declare void @spec_rt_vm_free(i64, i64) nounwind
declare i64 @spec_rt_vm_realloc(i64, i64, i64) nounwind
define internal i64 @__spec_mem_slab_alloc() alwaysinline {
  %a = call i64 @spec_rt_slab_alloc()
  %isnull = icmp eq i64 %a, 0
  br i1 %isnull, label %oom, label %ok
oom:
  call void @spec_panic(ptr @.str.oom)
  unreachable
ok:
  ret i64 %a
}
define internal void @__spec_mem_slab_free(i64 %addr) alwaysinline {
  call void @spec_rt_slab_free(i64 %addr)
  ret void
}
define internal i64 @__spec_mem_vm_alloc(i64 %bytes) alwaysinline {
  %a = call i64 @spec_rt_vm_alloc(i64 %bytes)
  %isnull = icmp eq i64 %a, 0
  br i1 %isnull, label %oom, label %ok
oom:
  call void @spec_panic(ptr @.str.oom)
  unreachable
ok:
  ret i64 %a
}
define internal void @__spec_mem_vm_free(i64 %addr, i64 %bytes) alwaysinline {
  call void @spec_rt_vm_free(i64 %addr, i64 %bytes)
  ret void
}
define internal i64 @__spec_mem_vm_realloc(i64 %addr, i64 %oldBytes, i64 %newBytes) alwaysinline {
  %a = call i64 @spec_rt_vm_realloc(i64 %addr, i64 %oldBytes, i64 %newBytes)
  %isnull = icmp eq i64 %a, 0
  br i1 %isnull, label %oom, label %ok
oom:
  call void @spec_panic(ptr @.str.oom)
  unreachable
ok:
  ret i64 %a
}
define internal i1 @__spec_mem_is_multithreaded() alwaysinline {
  %mt = load atomic i32, ptr @g_spec_active_threads acquire, align 4
  %is_mt = icmp sgt i32 %mt, 0
  ret i1 %is_mt
}
define internal ptr @spec_to_string_float(double %v) nounwind {
  %buf = alloca [128 x i8], align 8
  %ba = ptrtoint ptr %buf to i64
  call void @spec_rt_format_float(double %v, i64 %ba)
  %s = call ptr @spec_string_intern(ptr %buf)
  ret ptr %s
}
declare void @spec_panic(ptr) noreturn nounwind
declare void @spec_panic_byte_range(i64) noreturn nounwind
declare void @spec_panic_cast(ptr, ptr) noreturn nounwind
declare i32 @strcmp(ptr nocapture readonly, ptr nocapture readonly) nounwind willreturn memory(read)
declare i64 @strlen(ptr nocapture readonly) nounwind willreturn memory(read)
declare ptr @strstr(ptr nocapture readonly, ptr nocapture readonly) nounwind willreturn memory(read)
declare i32 @snprintf(ptr, i64, ptr, ...) nounwind
declare noalias ptr @malloc(i64) nounwind willreturn allockind("alloc,uninitialized") allocsize(0)
declare noalias ptr @calloc(i64, i64) nounwind willreturn allockind("alloc,zeroed") allocsize(0, 1)
declare ptr @realloc(ptr, i64) nounwind willreturn allockind("realloc") allocsize(1)
declare void @free(ptr) nounwind willreturn allockind("free")
declare ptr @memcpy(ptr noalias returned writeonly, ptr noalias nocapture readonly, i64) nounwind willreturn
declare ptr @memmove(ptr returned, ptr nocapture readonly, i64) nounwind willreturn
declare ptr @memset(ptr returned writeonly, i32, i64) nounwind willreturn
declare i32 @memcmp(ptr nocapture readonly, ptr nocapture readonly, i64) nounwind willreturn memory(read)
%struct.SpecBuf = type { ptr, i64, i64, i64, i32 }
%struct.SpecEmptyStrObj = type { %struct.SpecHeader, %struct.SpecBuf }
@.str.tn_empty = private unnamed_addr constant [1 x i8] zeroinitializer
@.spec_empty_str_obj = private global %struct.SpecEmptyStrObj {
  %struct.SpecHeader { i32 1, i32 1, ptr null },
  %struct.SpecBuf { ptr @.str.tn_empty, i64 0, i64 0, i64 1, i32 0 }
}, align 8
define void @spec_buf_destroy(ptr %self) nounwind {
  %isnull = icmp eq ptr %self, null
  br i1 %isnull, label %done, label %chk
chk:
  %d = load ptr, ptr %self, align 8
  %dnull = icmp eq ptr %d, null
  br i1 %dnull, label %done, label %chk_sbo
chk_sbo:
  %inl = getelementptr inbounds i8, ptr %self, i64 36
  %is_sbo = icmp eq ptr %d, %inl
  br i1 %is_sbo, label %done, label %do_free
do_free:
  %da = ptrtoint ptr %d to i64
  call void @__spec_mem_free(i64 %da)
  store ptr null, ptr %self, align 8
  %ck_p = getelementptr inbounds i8, ptr %self, i64 40
  %ck = load i64, ptr %ck_p, align 8
  %has_ck = icmp sgt i64 %ck, 0
  br i1 %has_ck, label %free_ck, label %done
free_ck:
  call void @__spec_mem_free(i64 %ck)
  store i64 0, ptr %ck_p, align 8
  br label %done
done:
  ret void
}
define internal ptr @spec_buf_to_cstring(ptr %b) alwaysinline {
  %isnull = icmp eq ptr %b, null
  br i1 %isnull, label %empty, label %chk
chk:
  %lp = getelementptr inbounds i8, ptr %b, i64 8
  %len = load i64, ptr %lp, align 8
  %is_zero = icmp eq i64 %len, 0
  br i1 %is_zero, label %empty, label %ok
ok:
  %d = load ptr, ptr %b, align 8
  ret ptr %d
empty:
  ret ptr @.str.tn_empty
}
define internal ptr @spec_string_copy(ptr %b) alwaysinline {
  %isnull = icmp eq ptr %b, null
  br i1 %isnull, label %empty, label %chk
chk:
  %lp = getelementptr inbounds %struct.SpecBuf, ptr %b, i32 0, i32 1
  %len = load i64, ptr %lp
  %dp = getelementptr inbounds %struct.SpecBuf, ptr %b, i32 0, i32 0
  %d = load ptr, ptr %dp
  %da = ptrtoint ptr %d to i64
  %s = call ptr @__spec_mem_str_from_bytes(i64 %da, i64 %len)
  ret ptr %s
empty:
  %e = call ptr @__spec_mem_str_from_bytes(i64 0, i64 0)
  ret ptr %e
}
define internal ptr @spec_string_concat(ptr %a, ptr %b) {
  %a_null = icmp eq ptr %a, null
  br i1 %a_null, label %ret_b, label %chk_b
chk_b:
  %b_null = icmp eq ptr %b, null
  br i1 %b_null, label %ret_a, label %load_lens
load_lens:
  %a_lp = getelementptr inbounds i8, ptr %a, i64 8
  %a_len = load i64, ptr %a_lp, align 8
  %a_empty = icmp sle i64 %a_len, 0
  br i1 %a_empty, label %ret_b, label %chk_b_empty
chk_b_empty:
  %b_lp = getelementptr inbounds i8, ptr %b, i64 8
  %b_len = load i64, ptr %b_lp, align 8
  %b_empty = icmp sle i64 %b_len, 0
  br i1 %b_empty, label %ret_a, label %chk_uniq
ret_a:
  %ac0 = call ptr @spec_string_copy(ptr %a)
  call ptr @spec_claim_pool(ptr %ac0)
  ret ptr %ac0
ret_b:
  %b_is_null = icmp eq ptr %b, null
  br i1 %b_is_null, label %ret_emp, label %ret_b_ok
ret_b_ok:
  %bc0 = call ptr @spec_string_copy(ptr %b)
  call ptr @spec_claim_pool(ptr %bc0)
  ret ptr %bc0
ret_emp:
  %emp = getelementptr inbounds i8, ptr @.spec_empty_str_obj, i64 16
  ret ptr %emp
chk_uniq:
  %h = getelementptr inbounds %struct.SpecHeader, ptr %a, i64 -1
  %sfp = getelementptr inbounds %struct.SpecHeader, ptr %h, i32 0, i32 1
  %sf = load atomic i32, ptr %sfp monotonic, align 4
  %imm = and i32 %sf, 1
  %is_imm = icmp ne i32 %imm, 0
  br i1 %is_imm, label %chk_sbo_concat, label %chk_rc
chk_rc:
  %rcp = getelementptr inbounds %struct.SpecHeader, ptr %h, i32 0, i32 0
  %rc = load atomic i32, ptr %rcp monotonic, align 4
  %is_one = icmp eq i32 %rc, 1
  br i1 %is_one, label %inplace, label %chk_sbo_concat
inplace:
  call void @Buf_bufAppendBuf(ptr null, ptr %a, ptr %b)
  ret ptr %a
chk_sbo_concat:
  %tot = add i64 %a_len, %b_len
  %fits = icmp ule i64 %tot, 23
  br i1 %fits, label %sbo_concat, label %copy_a
sbo_concat:
  %s = call noalias ptr @spec_rt_alloc(i64 64, ptr @spec_buf_destroy)
  %s_es = getelementptr inbounds i8, ptr %s, i64 24
  store i64 1, ptr %s_es, align 8
  %s_lp = getelementptr inbounds i8, ptr %s, i64 8
  store i64 %tot, ptr %s_lp, align 8
  %s_ib = getelementptr inbounds i8, ptr %s, i64 36
  store ptr %s_ib, ptr %s, align 8
  %s_cp = getelementptr inbounds i8, ptr %s, i64 16
  store i64 24, ptr %s_cp, align 8
  %a_d = load ptr, ptr %a, align 8
  %b_d = load ptr, ptr %b, align 8
  call ptr @memcpy(ptr %s_ib, ptr %a_d, i64 %a_len)
  %s_ib2 = getelementptr inbounds i8, ptr %s_ib, i64 %a_len
  call ptr @memcpy(ptr %s_ib2, ptr %b_d, i64 %b_len)
  %s_nul = getelementptr inbounds i8, ptr %s_ib, i64 %tot
  store i8 0, ptr %s_nul, align 1
  call ptr @spec_claim_pool(ptr %s)
  ret ptr %s
copy_a:
  %ac = call ptr @spec_string_copy(ptr %a)
  call void @Buf_bufAppendBuf(ptr null, ptr %ac, ptr %b)
  call ptr @spec_claim_pool(ptr %ac)
  ret ptr %ac
}
define internal i64 @__spec_check_byte(i64 %v) {
  %lt = icmp slt i64 %v, 0
  %gt = icmp sgt i64 %v, 255
  %bad = or i1 %lt, %gt
  br i1 %bad, label %fail, label %ok
fail:
  call void @spec_panic_byte_range(i64 %v)
  br label %ok
ok:
  ret i64 %v
}
@.str.tn_str = private unnamed_addr constant [7 x i8] c"String\00"
@.str.bool_true = private unnamed_addr constant [5 x i8] c"true\00"
@.str.bool_false = private unnamed_addr constant [6 x i8] c"false\00"
define internal ptr @spec_to_string_bool(i1 %v) alwaysinline {
  %c = select i1 %v, ptr @.str.bool_true, ptr @.str.bool_false
  %s = call ptr @spec_string_intern(ptr %c)
  ret ptr %s
}
define internal ptr @spec_type_name(ptr %obj) {
  %addr = ptrtoint ptr %obj to i64
  %bad = icmp ult i64 %addr, 4096
  br i1 %bad, label %empty, label %ok
empty:
  %e = call ptr @spec_string_intern(ptr @.str.tn_empty)
  ret ptr %e
ok:
  %h = getelementptr inbounds %struct.SpecHeader, ptr %obj, i64 -1
  %dp = getelementptr inbounds %struct.SpecHeader, ptr %h, i32 0, i32 2
  %d = load ptr, ptr %dp
  %isstr = icmp eq ptr %d, @spec_buf_destroy
  br i1 %isstr, label %ret_str, label %ret_cls
ret_str:
  %ss = call ptr @spec_string_intern(ptr @.str.tn_str)
  ret ptr %ss
ret_cls:
  %tn = load ptr, ptr %obj
  %sc = call ptr @spec_string_intern(ptr %tn)
  ret ptr %sc
}''';
	}

	Function of Str is emitMathHelpers(){
		return '''
declare double @sqrt(double) nounwind willreturn
declare double @round(double) nounwind willreturn
declare double @ceil(double) nounwind willreturn
declare double @floor(double) nounwind willreturn
declare double @fabs(double) nounwind willreturn
declare double @fmin(double, double) nounwind willreturn
declare double @fmax(double, double) nounwind willreturn
declare double @fma(double, double, double) nounwind willreturn
declare double @sin(double) nounwind willreturn
declare double @cos(double) nounwind willreturn
declare double @tan(double) nounwind willreturn
declare double @atan2(double, double) nounwind willreturn
declare double @log(double) nounwind willreturn
declare double @log2(double) nounwind willreturn
declare double @pow(double, double) nounwind willreturn
declare double @exp(double) nounwind willreturn
declare double @log10(double) nounwind willreturn
declare double @cbrt(double) nounwind willreturn
declare double @asin(double) nounwind willreturn
declare double @acos(double) nounwind willreturn
declare double @atan(double) nounwind willreturn
define internal double @spec_math_log(double %v) alwaysinline nounwind {
  %le = fcmp ole double %v, 0.0
  br i1 %le, label %z, label %ok
z:
  ret double 0.0
ok:
  %r = call double @log(double %v)
  ret double %r
}
define internal double @spec_math_log2(double %v) alwaysinline nounwind {
  %le = fcmp ole double %v, 0.0
  br i1 %le, label %z, label %ok
z:
  ret double 0.0
ok:
  %r = call double @log2(double %v)
  ret double %r
}
define internal double @spec_math_log10(double %v) alwaysinline nounwind {
  %le = fcmp ole double %v, 0.0
  br i1 %le, label %z, label %ok
z:
  ret double 0.0
ok:
  %r = call double @log10(double %v)
  ret double %r
}
define internal i64 @__spec_rng_next() alwaysinline nounwind {
  %x0 = load i64, ptr @_spec_tls_i64, align 8
  %s1 = lshr i64 %x0, 12
  %x1 = xor i64 %x0, %s1
  %s2 = shl i64 %x1, 25
  %x2 = xor i64 %x1, %s2
  %s3 = lshr i64 %x2, 27
  %x3 = xor i64 %x2, %s3
  store i64 %x3, ptr @_spec_tls_i64, align 8
  %res = mul i64 %x3, 2685821657736338717
  ret i64 %res
}
define void @spec_fast_random_seed(i64 %idx) nounwind {
  %m = mul i64 %idx, -4658895280553007687
  %a = add i64 %m, -7723592293110705685
  %s0 = xor i64 %a, -7046029254386353131
  %isz = icmp eq i64 %s0, 0
  %s1 = select i1 %isz, i64 1, i64 %s0
  store i64 %s1, ptr @_spec_tls_i64, align 8
  %r1 = call i64 @__spec_rng_next()
  %r2 = call i64 @__spec_rng_next()
  %r3 = call i64 @__spec_rng_next()
  ret void
}
define internal double @spec_math_random(double %min, double %max) alwaysinline nounwind {
  %seed_buf = alloca i64, align 8
  %st = load i64, ptr @_spec_tls_i64, align 8
  %uninit = icmp eq i64 %st, 0
  br i1 %uninit, label %seed, label %gen
seed:
  store i64 0, ptr %seed_buf, align 8
  %sb_addr = ptrtoint ptr %seed_buf to i64
  %rb_rc = call i64 @spec_rt_random_bytes(i64 %sb_addr, i64 8)
  %rb_val = load i64, ptr %seed_buf, align 8
  %addr = ptrtoint ptr @_spec_tls_i64 to i64
  %sd = xor i64 %addr, %rb_val
  call void @spec_fast_random_seed(i64 %sd)
  br label %gen
gen:
  %rnd = call i64 @__spec_rng_next()
  %top = lshr i64 %rnd, 11
  %flt = uitofp i64 %top to double
  %u = fmul double %flt, 0x3CA0000000000000
  %ge = fcmp oge double %min, %max
  br i1 %ge, label %ret_u, label %scale
ret_u:
  ret double %u
scale:
  %diff = fsub double %max, %min
  %prod = fmul double %u, %diff
  %res = fadd double %min, %prod
  ret double %res
}''';
	}

	Function of Str is emitCliAndAtomics(){
		return '''
@_spec_atomic_levels = internal global [54 x ptr] zeroinitializer, align 8
@_spec_atomic_lock = internal global i32 0, align 4
declare i64 @llvm.ctlz.i64(i64, i1 immarg)
define internal ptr @__spec_atomic_slot_ptr(i64 %slot) {
  %lt0 = icmp slt i64 %slot, 0
  br i1 %lt0, label %ret_null, label %chk_l0
ret_null:
  ret ptr null
chk_l0:
  %in_l0 = icmp slt i64 %slot, 1024
  br i1 %in_l0, label %lvl0, label %lvl_hi
lvl0:
  br label %lookup
lvl_hi:
  %u = add i64 %slot, 1024
  %lz = call i64 @llvm.ctlz.i64(i64 %u, i1 true)
  %msb = sub i64 63, %lz
  %l_hi = sub i64 %msb, 10
  %ge54 = icmp sge i64 %l_hi, 54
  br i1 %ge54, label %ret_null, label %calc_hi
calc_hi:
  %sh = add i64 %l_hi, 10
  %base = shl i64 1, %sh
  %off_hi = sub i64 %u, %base
  br label %lookup
lookup:
  %level = phi i64 [ 0, %lvl0 ], [ %l_hi, %calc_hi ]
  %offset = phi i64 [ %slot, %lvl0 ], [ %off_hi, %calc_hi ]
  %seg_sz = phi i64 [ 1024, %lvl0 ], [ %base, %calc_hi ]
  %lp = getelementptr inbounds [54 x ptr], ptr @_spec_atomic_levels, i64 0, i64 %level
  %seg = load atomic ptr, ptr %lp acquire, align 8
  %has_seg = icmp ne ptr %seg, null
  br i1 %has_seg, label %got_seg, label %spin
spin:
  %old = atomicrmw xchg ptr @_spec_atomic_lock, i32 1 acquire, align 4
  %locked = icmp eq i32 %old, 0
  br i1 %locked, label %crit, label %spin
crit:
  %seg2 = load atomic ptr, ptr %lp monotonic, align 8
  %has_seg2 = icmp ne ptr %seg2, null
  br i1 %has_seg2, label %unlock, label %alloc_seg
alloc_seg:
  %seg_bytes = mul i64 %seg_sz, 8
  %new_seg_a = call i64 @__spec_mem_alloc(i64 %seg_bytes)
  %new_seg = inttoptr i64 %new_seg_a to ptr
  store atomic ptr %new_seg, ptr %lp release, align 8
  br label %unlock
unlock:
  %seg3 = phi ptr [ %seg2, %crit ], [ %new_seg, %alloc_seg ]
  store atomic i32 0, ptr @_spec_atomic_lock release, align 4
  br label %got_seg
got_seg:
  %s = phi ptr [ %seg, %lookup ], [ %seg3, %unlock ]
  %ep = getelementptr inbounds i64, ptr %s, i64 %offset
  ret ptr %ep
}
define internal i64 @spec_atomic_add(i64 %slot, i64 %v) {
  %p = call ptr @__spec_atomic_slot_ptr(i64 %slot)
  %isnull = icmp eq ptr %p, null
  br i1 %isnull, label %zero, label %ok
zero:
  ret i64 0
ok:
  %old = atomicrmw add ptr %p, i64 %v seq_cst, align 8
  %res = add i64 %old, %v
  ret i64 %res
}
define internal i64 @spec_atomic_put(i64 %slot, i64 %v) {
  %p = call ptr @__spec_atomic_slot_ptr(i64 %slot)
  %isnull = icmp eq ptr %p, null
  br i1 %isnull, label %zero, label %ok
zero:
  ret i64 0
ok:
  %old = atomicrmw xchg ptr %p, i64 %v seq_cst, align 8
  ret i64 %old
}
define internal i64 @spec_atomic_get(i64 %slot) {
  %p = call ptr @__spec_atomic_slot_ptr(i64 %slot)
  %isnull = icmp eq ptr %p, null
  br i1 %isnull, label %zero, label %ok
zero:
  ret i64 0
ok:
  %val = load atomic i64, ptr %p seq_cst, align 8
  ret i64 %val
}''';
	}

	Function of Str is emitSimdHelpers(){
		return '''
define internal void @spec_simd_fill4(i64 %dst, double %val) alwaysinline {
  %v0 = insertelement <4 x double> poison, double %val, i32 0
  %vs = shufflevector <4 x double> %v0, <4 x double> poison, <4 x i32> zeroinitializer
  %pd = inttoptr i64 %dst to ptr
  store <4 x double> %vs, ptr %pd, align 8
  ret void
}
define internal void @spec_simd_add4(i64 %dst, i64 %a, i64 %b) alwaysinline {
  %pa = inttoptr i64 %a to ptr
  %va = load <4 x double>, ptr %pa, align 8
  %pb = inttoptr i64 %b to ptr
  %vb = load <4 x double>, ptr %pb, align 8
  %vr = fadd <4 x double> %va, %vb
  %pd = inttoptr i64 %dst to ptr
  store <4 x double> %vr, ptr %pd, align 8
  ret void
}
define internal void @spec_simd_sub4(i64 %dst, i64 %a, i64 %b) alwaysinline {
  %pa = inttoptr i64 %a to ptr
  %va = load <4 x double>, ptr %pa, align 8
  %pb = inttoptr i64 %b to ptr
  %vb = load <4 x double>, ptr %pb, align 8
  %vr = fsub <4 x double> %va, %vb
  %pd = inttoptr i64 %dst to ptr
  store <4 x double> %vr, ptr %pd, align 8
  ret void
}
define internal void @spec_simd_mul4(i64 %dst, i64 %a, i64 %b) alwaysinline {
  %pa = inttoptr i64 %a to ptr
  %va = load <4 x double>, ptr %pa, align 8
  %pb = inttoptr i64 %b to ptr
  %vb = load <4 x double>, ptr %pb, align 8
  %vr = fmul <4 x double> %va, %vb
  %pd = inttoptr i64 %dst to ptr
  store <4 x double> %vr, ptr %pd, align 8
  ret void
}
define internal void @spec_simd_scale4(i64 %dst, i64 %a, double %s) alwaysinline {
  %pa = inttoptr i64 %a to ptr
  %va = load <4 x double>, ptr %pa, align 8
  %v0 = insertelement <4 x double> poison, double %s, i32 0
  %vs = shufflevector <4 x double> %v0, <4 x double> poison, <4 x i32> zeroinitializer
  %vr = fmul <4 x double> %va, %vs
  %pd = inttoptr i64 %dst to ptr
  store <4 x double> %vr, ptr %pd, align 8
  ret void
}
define internal void @spec_simd_fma4(i64 %dst, i64 %a, i64 %b, i64 %c) alwaysinline {
  %pa = inttoptr i64 %a to ptr
  %va = load <4 x double>, ptr %pa, align 8
  %pb = inttoptr i64 %b to ptr
  %vb = load <4 x double>, ptr %pb, align 8
  %pc = inttoptr i64 %c to ptr
  %vc = load <4 x double>, ptr %pc, align 8
  %vm = fmul <4 x double> %va, %vb
  %vr = fadd <4 x double> %vm, %vc
  %pd = inttoptr i64 %dst to ptr
  store <4 x double> %vr, ptr %pd, align 8
  ret void
}
define internal double @spec_simd_dot4(i64 %a, i64 %b) alwaysinline {
  %pa = inttoptr i64 %a to ptr
  %va = load <4 x double>, ptr %pa, align 8
  %pb = inttoptr i64 %b to ptr
  %vb = load <4 x double>, ptr %pb, align 8
  %vm = fmul <4 x double> %va, %vb
  %e0 = extractelement <4 x double> %vm, i32 0
  %e1 = extractelement <4 x double> %vm, i32 1
  %e2 = extractelement <4 x double> %vm, i32 2
  %e3 = extractelement <4 x double> %vm, i32 3
  %s01 = fadd double %e0, %e1
  %s23 = fadd double %e2, %e3
  %sum = fadd double %s01, %s23
  ret double %sum
}
define internal void @spec_simd_clamp4(i64 %dst, i64 %a, double %lo, double %hi) alwaysinline {
  %pa = inttoptr i64 %a to ptr
  %va = load <4 x double>, ptr %pa, align 8
  %l0 = insertelement <4 x double> poison, double %lo, i32 0
  %vlo = shufflevector <4 x double> %l0, <4 x double> poison, <4 x i32> zeroinitializer
  %h0 = insertelement <4 x double> poison, double %hi, i32 0
  %vhi = shufflevector <4 x double> %h0, <4 x double> poison, <4 x i32> zeroinitializer
  %c1 = fcmp olt <4 x double> %va, %vlo
  %r1 = select <4 x i1> %c1, <4 x double> %vlo, <4 x double> %va
  %c2 = fcmp ogt <4 x double> %r1, %vhi
  %r2 = select <4 x i1> %c2, <4 x double> %vhi, <4 x double> %r1
  %pd = inttoptr i64 %dst to ptr
  store <4 x double> %r2, ptr %pd, align 8
  ret void
}
declare <4 x double> @llvm.sqrt.v4f64(<4 x double>)
declare <4 x double> @llvm.fabs.v4f64(<4 x double>)
define internal void @spec_simd_axpy4(i64 %dst, i64 %a, double %s, i64 %c) alwaysinline {
  %pa = inttoptr i64 %a to ptr
  %va = load <4 x double>, ptr %pa, align 8
  %v0 = insertelement <4 x double> poison, double %s, i32 0
  %vs = shufflevector <4 x double> %v0, <4 x double> poison, <4 x i32> zeroinitializer
  %pc = inttoptr i64 %c to ptr
  %vc = load <4 x double>, ptr %pc, align 8
  %vm = fmul <4 x double> %va, %vs
  %vr = fadd <4 x double> %vm, %vc
  %pd = inttoptr i64 %dst to ptr
  store <4 x double> %vr, ptr %pd, align 8
  ret void
}
define internal double @spec_simd_sum4(i64 %a) alwaysinline {
  %pa = inttoptr i64 %a to ptr
  %va = load <4 x double>, ptr %pa, align 8
  %e0 = extractelement <4 x double> %va, i32 0
  %e1 = extractelement <4 x double> %va, i32 1
  %e2 = extractelement <4 x double> %va, i32 2
  %e3 = extractelement <4 x double> %va, i32 3
  %s01 = fadd double %e0, %e1
  %s23 = fadd double %e2, %e3
  %sum = fadd double %s01, %s23
  ret double %sum
}
define internal void @spec_simd_sqrt4(i64 %dst, i64 %a) alwaysinline {
  %pa = inttoptr i64 %a to ptr
  %va = load <4 x double>, ptr %pa, align 8
  %vr = call <4 x double> @llvm.sqrt.v4f64(<4 x double> %va)
  %pd = inttoptr i64 %dst to ptr
  store <4 x double> %vr, ptr %pd, align 8
  ret void
}
define internal void @spec_simd_abs4(i64 %dst, i64 %a) alwaysinline {
  %pa = inttoptr i64 %a to ptr
  %va = load <4 x double>, ptr %pa, align 8
  %vr = call <4 x double> @llvm.fabs.v4f64(<4 x double> %va)
  %pd = inttoptr i64 %dst to ptr
  store <4 x double> %vr, ptr %pd, align 8
  ret void
}
define internal void @spec_simd_min4(i64 %dst, i64 %a, i64 %b) alwaysinline {
  %pa = inttoptr i64 %a to ptr
  %va = load <4 x double>, ptr %pa, align 8
  %pb = inttoptr i64 %b to ptr
  %vb = load <4 x double>, ptr %pb, align 8
  %c = fcmp olt <4 x double> %va, %vb
  %vr = select <4 x i1> %c, <4 x double> %va, <4 x double> %vb
  %pd = inttoptr i64 %dst to ptr
  store <4 x double> %vr, ptr %pd, align 8
  ret void
}
define internal void @spec_simd_max4(i64 %dst, i64 %a, i64 %b) alwaysinline {
  %pa = inttoptr i64 %a to ptr
  %va = load <4 x double>, ptr %pa, align 8
  %pb = inttoptr i64 %b to ptr
  %vb = load <4 x double>, ptr %pb, align 8
  %c = fcmp ogt <4 x double> %va, %vb
  %vr = select <4 x i1> %c, <4 x double> %va, <4 x double> %vb
  %pd = inttoptr i64 %dst to ptr
  store <4 x double> %vr, ptr %pd, align 8
  ret void
}
define internal void @spec_simd_span_f64_fill(i64 %dst, i64 %count, double %val) {
entry:
  %ok = icmp sgt i64 %count, 0
  br i1 %ok, label %loop, label %done
loop:
  %i = phi i64 [ 0, %entry ], [ %ni, %loop ]
  %off = shl i64 %i, 3
  %addr = add i64 %dst, %off
  %p = inttoptr i64 %addr to ptr
  store double %val, ptr %p, align 8
  %ni = add i64 %i, 1
  %cont = icmp slt i64 %ni, %count
  br i1 %cont, label %loop, label %done
done:
  ret void
}
define internal void @spec_simd_span_f64_add(i64 %dst, i64 %a, i64 %b, i64 %count) {
entry:
  %ok = icmp sgt i64 %count, 0
  br i1 %ok, label %loop, label %done
loop:
  %i = phi i64 [ 0, %entry ], [ %ni, %loop ]
  %off = shl i64 %i, 3
  %pa = inttoptr i64 %a to ptr
  %ga = getelementptr i8, ptr %pa, i64 %off
  %va = load double, ptr %ga, align 8
  %pb = inttoptr i64 %b to ptr
  %gb = getelementptr i8, ptr %pb, i64 %off
  %vb = load double, ptr %gb, align 8
  %r = fadd double %va, %vb
  %pd = inttoptr i64 %dst to ptr
  %gd = getelementptr i8, ptr %pd, i64 %off
  store double %r, ptr %gd, align 8
  %ni = add i64 %i, 1
  %cont = icmp slt i64 %ni, %count
  br i1 %cont, label %loop, label %done
done:
  ret void
}
define internal void @spec_simd_span_f64_sub(i64 %dst, i64 %a, i64 %b, i64 %count) {
entry:
  %ok = icmp sgt i64 %count, 0
  br i1 %ok, label %loop, label %done
loop:
  %i = phi i64 [ 0, %entry ], [ %ni, %loop ]
  %off = shl i64 %i, 3
  %pa = inttoptr i64 %a to ptr
  %ga = getelementptr i8, ptr %pa, i64 %off
  %va = load double, ptr %ga, align 8
  %pb = inttoptr i64 %b to ptr
  %gb = getelementptr i8, ptr %pb, i64 %off
  %vb = load double, ptr %gb, align 8
  %r = fsub double %va, %vb
  %pd = inttoptr i64 %dst to ptr
  %gd = getelementptr i8, ptr %pd, i64 %off
  store double %r, ptr %gd, align 8
  %ni = add i64 %i, 1
  %cont = icmp slt i64 %ni, %count
  br i1 %cont, label %loop, label %done
done:
  ret void
}
define internal void @spec_simd_span_f64_mul(i64 %dst, i64 %a, i64 %b, i64 %count) {
entry:
  %ok = icmp sgt i64 %count, 0
  br i1 %ok, label %loop, label %done
loop:
  %i = phi i64 [ 0, %entry ], [ %ni, %loop ]
  %off = shl i64 %i, 3
  %pa = inttoptr i64 %a to ptr
  %ga = getelementptr i8, ptr %pa, i64 %off
  %va = load double, ptr %ga, align 8
  %pb = inttoptr i64 %b to ptr
  %gb = getelementptr i8, ptr %pb, i64 %off
  %vb = load double, ptr %gb, align 8
  %r = fmul double %va, %vb
  %pd = inttoptr i64 %dst to ptr
  %gd = getelementptr i8, ptr %pd, i64 %off
  store double %r, ptr %gd, align 8
  %ni = add i64 %i, 1
  %cont = icmp slt i64 %ni, %count
  br i1 %cont, label %loop, label %done
done:
  ret void
}
define internal void @spec_simd_span_f64_scale(i64 %dst, i64 %a, i64 %count, double %scalar) {
entry:
  %ok = icmp sgt i64 %count, 0
  br i1 %ok, label %loop, label %done
loop:
  %i = phi i64 [ 0, %entry ], [ %ni, %loop ]
  %off = shl i64 %i, 3
  %pa = inttoptr i64 %a to ptr
  %ga = getelementptr i8, ptr %pa, i64 %off
  %va = load double, ptr %ga, align 8
  %r = fmul double %va, %scalar
  %pd = inttoptr i64 %dst to ptr
  %gd = getelementptr i8, ptr %pd, i64 %off
  store double %r, ptr %gd, align 8
  %ni = add i64 %i, 1
  %cont = icmp slt i64 %ni, %count
  br i1 %cont, label %loop, label %done
done:
  ret void
}
define internal void @spec_simd_span_f64_axpy(i64 %dst, i64 %a, i64 %b, i64 %count, double %scalar) {
entry:
  %ok = icmp sgt i64 %count, 0
  br i1 %ok, label %loop, label %done
loop:
  %i = phi i64 [ 0, %entry ], [ %ni, %loop ]
  %off = shl i64 %i, 3
  %pa = inttoptr i64 %a to ptr
  %ga = getelementptr i8, ptr %pa, i64 %off
  %va = load double, ptr %ga, align 8
  %pb = inttoptr i64 %b to ptr
  %gb = getelementptr i8, ptr %pb, i64 %off
  %vb = load double, ptr %gb, align 8
  %m = fmul double %va, %scalar
  %r = fadd double %m, %vb
  %pd = inttoptr i64 %dst to ptr
  %gd = getelementptr i8, ptr %pd, i64 %off
  store double %r, ptr %gd, align 8
  %ni = add i64 %i, 1
  %cont = icmp slt i64 %ni, %count
  br i1 %cont, label %loop, label %done
done:
  ret void
}
define internal void @spec_simd_span_f64_clamp(i64 %dst, i64 %a, i64 %count, double %lo, double %hi) {
entry:
  %ok = icmp sgt i64 %count, 0
  br i1 %ok, label %loop, label %done
loop:
  %i = phi i64 [ 0, %entry ], [ %ni, %loop ]
  %off = shl i64 %i, 3
  %pa = inttoptr i64 %a to ptr
  %ga = getelementptr i8, ptr %pa, i64 %off
  %va = load double, ptr %ga, align 8
  %c1 = fcmp olt double %va, %lo
  %r1 = select i1 %c1, double %lo, double %va
  %c2 = fcmp ogt double %r1, %hi
  %r2 = select i1 %c2, double %hi, double %r1
  %pd = inttoptr i64 %dst to ptr
  %gd = getelementptr i8, ptr %pd, i64 %off
  store double %r2, ptr %gd, align 8
  %ni = add i64 %i, 1
  %cont = icmp slt i64 %ni, %count
  br i1 %cont, label %loop, label %done
done:
  ret void
}
define internal double @spec_simd_span_f64_sum(i64 %a, i64 %count) {
entry:
  %ok = icmp sgt i64 %count, 0
  br i1 %ok, label %loop, label %done
loop:
  %i = phi i64 [ 0, %entry ], [ %ni, %loop ]
  %acc = phi double [ 0.0, %entry ], [ %nacc, %loop ]
  %off = shl i64 %i, 3
  %pa = inttoptr i64 %a to ptr
  %ga = getelementptr i8, ptr %pa, i64 %off
  %va = load double, ptr %ga, align 8
  %nacc = fadd double %acc, %va
  %ni = add i64 %i, 1
  %cont = icmp slt i64 %ni, %count
  br i1 %cont, label %loop, label %done
done:
  %res = phi double [ 0.0, %entry ], [ %nacc, %loop ]
  ret double %res
}
define internal double @spec_simd_span_f64_dot(i64 %a, i64 %b, i64 %count) {
entry:
  %ok = icmp sgt i64 %count, 0
  br i1 %ok, label %loop, label %done
loop:
  %i = phi i64 [ 0, %entry ], [ %ni, %loop ]
  %acc = phi double [ 0.0, %entry ], [ %nacc, %loop ]
  %off = shl i64 %i, 3
  %pa = inttoptr i64 %a to ptr
  %ga = getelementptr i8, ptr %pa, i64 %off
  %va = load double, ptr %ga, align 8
  %pb = inttoptr i64 %b to ptr
  %gb = getelementptr i8, ptr %pb, i64 %off
  %vb = load double, ptr %gb, align 8
  %p = fmul double %va, %vb
  %nacc = fadd double %acc, %p
  %ni = add i64 %i, 1
  %cont = icmp slt i64 %ni, %count
  br i1 %cont, label %loop, label %done
done:
  %res = phi double [ 0.0, %entry ], [ %nacc, %loop ]
  ret double %res
}''';
	}

	Function of Str is emitSimdSpanFillAndConst(){
		return '''
declare <16 x i8> @llvm.uadd.sat.v16i8(<16 x i8>, <16 x i8>)
define internal i32 @_spec_blend_src_over_u32(i32 %dst, i32 %srcA, i32 %srcR, i32 %srcG, i32 %srcB) alwaysinline {
  %invA = sub i32 255, %srcA
  %dstA = lshr i32 %dst, 24
  %dstR0 = lshr i32 %dst, 16
  %dstR = and i32 %dstR0, 255
  %dstG0 = lshr i32 %dst, 8
  %dstG = and i32 %dstG0, 255
  %dstB = and i32 %dst, 255
  %ma = mul i32 %dstA, %invA
  %ma1 = add i32 %ma, 127
  %da = udiv i32 %ma1, 255
  %outA = add i32 %srcA, %da
  %sr = mul i32 %srcR, %srcA
  %dr = mul i32 %dstR, %invA
  %tr = add i32 %sr, %dr
  %tr1 = add i32 %tr, 127
  %outR = udiv i32 %tr1, 255
  %sg = mul i32 %srcG, %srcA
  %dg = mul i32 %dstG, %invA
  %tg = add i32 %sg, %dg
  %tg1 = add i32 %tg, 127
  %outG = udiv i32 %tg1, 255
  %sb = mul i32 %srcB, %srcA
  %db = mul i32 %dstB, %invA
  %tb = add i32 %sb, %db
  %tb1 = add i32 %tb, 127
  %outB = udiv i32 %tb1, 255
  %pA = shl i32 %outA, 24
  %pR = shl i32 %outR, 16
  %pG = shl i32 %outG, 8
  %o1 = or i32 %pA, %pR
  %o2 = or i32 %o1, %pG
  %o3 = or i32 %o2, %outB
  ret i32 %o3
}
define internal void @spec_simd_fill_span_i32(i64 %dst_ptr, i64 %count, i64 %argb) nounwind {
entry:
  %z0 = icmp eq i64 %dst_ptr, 0
  %z1 = icmp sle i64 %count, 0
  %z = or i1 %z0, %z1
  br i1 %z, label %done, label %prep
prep:
  %dst = inttoptr i64 %dst_ptr to ptr
  %val = trunc i64 %argb to i32
  %v0 = insertelement <4 x i32> poison, i32 %val, i32 0
  %vs = shufflevector <4 x i32> %v0, <4 x i32> poison, <4 x i32> zeroinitializer
  br label %vchk
vchk:
  %i = phi i64 [ 0, %prep ], [ %inext, %vbody ]
  %i4 = add i64 %i, 4
  %vok = icmp sle i64 %i4, %count
  br i1 %vok, label %vbody, label %schk
vbody:
  %vp = getelementptr i32, ptr %dst, i64 %i
  store <4 x i32> %vs, ptr %vp, align 4
  %inext = add i64 %i, 4
  br label %vchk
schk:
  %si = phi i64 [ %i, %vchk ], [ %snext, %sbody ]
  %sok = icmp slt i64 %si, %count
  br i1 %sok, label %sbody, label %done
sbody:
  %sp = getelementptr i32, ptr %dst, i64 %si
  store i32 %val, ptr %sp, align 4
  %snext = add i64 %si, 1
  br label %schk
done:
  ret void
}
define internal void @spec_simd_blend_span_const_argb(i64 %dst_ptr, i64 %count, i64 %argb) nounwind {
entry:
  %z0 = icmp eq i64 %dst_ptr, 0
  %z1 = icmp sle i64 %count, 0
  %z = or i1 %z0, %z1
  br i1 %z, label %done, label %chkA
chkA:
  %val = trunc i64 %argb to i32
  %srcA = lshr i32 %val, 24
  %is0 = icmp eq i32 %srcA, 0
  br i1 %is0, label %done, label %chkOpaque
chkOpaque:
  %is255 = icmp uge i32 %srcA, 255
  br i1 %is255, label %opaque, label %prep
opaque:
  tail call void @spec_simd_fill_span_i32(i64 %dst_ptr, i64 %count, i64 %argb)
  ret void
prep:
  %dst = inttoptr i64 %dst_ptr to ptr
  %srcR0 = lshr i32 %val, 16
  %srcR = and i32 %srcR0, 255
  %srcG0 = lshr i32 %val, 8
  %srcG = and i32 %srcG0, 255
  %srcB = and i32 %val, 255
  %invA32 = sub i32 255, %srcA
  %invA16 = trunc i32 %invA32 to i16
  %vi0 = insertelement <16 x i16> poison, i16 %invA16, i32 0
  %vInvA = shufflevector <16 x i16> %vi0, <16 x i16> poison, <16 x i32> zeroinitializer
  %pB = trunc i32 %srcB to i16
  %pG = trunc i32 %srcG to i16
  %pR = trunc i32 %srcR to i16
  %pA = trunc i32 %srcA to i16
  %mB = mul i16 %pB, %pA
  %mG = mul i16 %pG, %pA
  %mR = mul i16 %pR, %pA
  %mA = mul i16 %pA, 255
  %s0 = insertelement <4 x i16> poison, i16 %mB, i32 0
  %s1 = insertelement <4 x i16> %s0, i16 %mG, i32 1
  %s2 = insertelement <4 x i16> %s1, i16 %mR, i32 2
  %s3 = insertelement <4 x i16> %s2, i16 %mA, i32 3
  %vSrc = shufflevector <4 x i16> %s3, <4 x i16> poison,
    <16 x i32> <i32 0, i32 1, i32 2, i32 3, i32 0, i32 1, i32 2, i32 3, i32 0, i32 1, i32 2, i32 3, i32 0, i32 1, i32 2, i32 3>
  %c128_0 = insertelement <16 x i16> poison, i16 128, i32 0
  %c128 = shufflevector <16 x i16> %c128_0, <16 x i16> poison, <16 x i32> zeroinitializer
  %c8_0 = insertelement <16 x i16> poison, i16 8, i32 0
  %c8 = shufflevector <16 x i16> %c8_0, <16 x i16> poison, <16 x i32> zeroinitializer
  br label %vchk
vchk:
  %i = phi i64 [ 0, %prep ], [ %inext, %vbody ]
  %i4 = add i64 %i, 4
  %vok = icmp sle i64 %i4, %count
  br i1 %vok, label %vbody, label %schk
vbody:
  %vp = getelementptr i32, ptr %dst, i64 %i
  %d8 = load <16 x i8>, ptr %vp, align 4
  %d16 = zext <16 x i8> %d8 to <16 x i16>
  %dm = mul <16 x i16> %d16, %vInvA
  %dp = add <16 x i16> %dm, %vSrc
  %dh = add <16 x i16> %dp, %c128
  %dhs = lshr <16 x i16> %dh, %c8
  %ds = add <16 x i16> %dh, %dhs
  %o16 = lshr <16 x i16> %ds, %c8
  %o8 = trunc <16 x i16> %o16 to <16 x i8>
  store <16 x i8> %o8, ptr %vp, align 4
  %inext = add i64 %i, 4
  br label %vchk
schk:
  %si = phi i64 [ %i, %vchk ], [ %snext, %sbody ]
  %sok = icmp slt i64 %si, %count
  br i1 %sok, label %sbody, label %done
sbody:
  %sp = getelementptr i32, ptr %dst, i64 %si
  %dv = load i32, ptr %sp, align 4
  %bv = call i32 @_spec_blend_src_over_u32(i32 %dv, i32 %srcA, i32 %srcR, i32 %srcG, i32 %srcB)
  store i32 %bv, ptr %sp, align 4
  %snext = add i64 %si, 1
  br label %schk
done:
  ret void
}''';
	}

	Function of Str is emitSimdSpanCovAndBlit(){
		return '''
define internal void @spec_simd_blend_span_alpha_cov(i64 %dst_ptr, i64 %cov_ptr, i64 %count, i64 %argb) nounwind {
entry:
  %z0 = icmp eq i64 %dst_ptr, 0
  %z1 = icmp eq i64 %cov_ptr, 0
  %z2 = icmp sle i64 %count, 0
  %za = or i1 %z0, %z1
  %z = or i1 %za, %z2
  br i1 %z, label %done, label %prep
prep:
  %val = trunc i64 %argb to i32
  %baseA = lshr i32 %val, 24
  %is0 = icmp eq i32 %baseA, 0
  br i1 %is0, label %done, label %prep2
prep2:
  %dst = inttoptr i64 %dst_ptr to ptr
  %cov = inttoptr i64 %cov_ptr to ptr
  %srcR0 = lshr i32 %val, 16
  %srcR = and i32 %srcR0, 255
  %srcG0 = lshr i32 %val, 8
  %srcG = and i32 %srcG0, 255
  %srcB = and i32 %val, 255
  %baseAF = uitofp i32 %baseA to double
  %fullBase = icmp uge i32 %baseA, 255
  br label %lchk
lchk:
  %i = phi i64 [ 0, %prep2 ], [ %inext, %lcont ]
  %ok = icmp slt i64 %i, %count
  br i1 %ok, label %lbody, label %done
lbody:
  %cp = getelementptr double, ptr %cov, i64 %i
  %c = load double, ptr %cp, align 8
  %cle0 = fcmp ole double %c, 0.0
  br i1 %cle0, label %lcont, label %chkFull
chkFull:
  %cge1 = fcmp oge double %c, 1.0
  %isFull = and i1 %cge1, %fullBase
  br i1 %isFull, label %storeOpaque, label %blend
storeOpaque:
  %dp0 = getelementptr i32, ptr %dst, i64 %i
  store i32 %val, ptr %dp0, align 4
  br label %lcont
blend:
  %cgt1 = fcmp ogt double %c, 1.0
  %cc = select i1 %cgt1, double 1.0, double %c
  %af0 = fmul double %baseAF, %cc
  %af1 = fadd double %af0, 5.000000e-01
  %a = fptoui double %af1 to i32
  %age255 = icmp uge i32 %a, 255
  br i1 %age255, label %storeOpaque, label %chkNz
chkNz:
  %anz = icmp ugt i32 %a, 0
  br i1 %anz, label %doBlend, label %lcont
doBlend:
  %dp1 = getelementptr i32, ptr %dst, i64 %i
  %dv = load i32, ptr %dp1, align 4
  %bv = call i32 @_spec_blend_src_over_u32(i32 %dv, i32 %a, i32 %srcR, i32 %srcG, i32 %srcB)
  store i32 %bv, ptr %dp1, align 4
  br label %lcont
lcont:
  %inext = add i64 %i, 1
  br label %lchk
done:
  ret void
}
define internal i32 @_spec_blend_premul_over_u32(i32 %dst, i32 %src) alwaysinline {
entry:
  %sa = lshr i32 %src, 24
  %s0 = icmp eq i32 %sa, 0
  br i1 %s0, label %retDst, label %chkFull
retDst:
  ret i32 %dst
chkFull:
  %s255 = icmp uge i32 %sa, 255
  %d0 = icmp eq i32 %dst, 0
  %ov = or i1 %s255, %d0
  br i1 %ov, label %retSrc, label %blend
retSrc:
  ret i32 %src
blend:
  %invA = sub i32 255, %sa
  %dstA = lshr i32 %dst, 24
  %dstR0 = lshr i32 %dst, 16
  %dstR = and i32 %dstR0, 255
  %dstG0 = lshr i32 %dst, 8
  %dstG = and i32 %dstG0, 255
  %dstB = and i32 %dst, 255
  %srcR0 = lshr i32 %src, 16
  %srcR = and i32 %srcR0, 255
  %srcG0 = lshr i32 %src, 8
  %srcG = and i32 %srcG0, 255
  %srcB = and i32 %src, 255
  %ma = mul i32 %dstA, %invA
  %ma1 = add i32 %ma, 127
  %da = udiv i32 %ma1, 255
  %oA0 = add i32 %sa, %da
  %cA = icmp ugt i32 %oA0, 255
  %oA = select i1 %cA, i32 255, i32 %oA0
  %mr = mul i32 %dstR, %invA
  %mr1 = add i32 %mr, 127
  %dr = udiv i32 %mr1, 255
  %oR0 = add i32 %srcR, %dr
  %cR = icmp ugt i32 %oR0, %oA
  %oR = select i1 %cR, i32 %oA, i32 %oR0
  %mg = mul i32 %dstG, %invA
  %mg1 = add i32 %mg, 127
  %dg = udiv i32 %mg1, 255
  %oG0 = add i32 %srcG, %dg
  %cG = icmp ugt i32 %oG0, %oA
  %oG = select i1 %cG, i32 %oA, i32 %oG0
  %mb = mul i32 %dstB, %invA
  %mb1 = add i32 %mb, 127
  %db = udiv i32 %mb1, 255
  %oB0 = add i32 %srcB, %db
  %cB = icmp ugt i32 %oB0, %oA
  %oB = select i1 %cB, i32 %oA, i32 %oB0
  %pA = shl i32 %oA, 24
  %pR = shl i32 %oR, 16
  %pG = shl i32 %oG, 8
  %r1 = or i32 %pA, %pR
  %r2 = or i32 %r1, %pG
  %r3 = or i32 %r2, %oB
  ret i32 %r3
}
define internal void @spec_simd_blit_span_src_over(i64 %dst_ptr, i64 %src_ptr, i64 %count) nounwind {
entry:
  %z0 = icmp eq i64 %dst_ptr, 0
  %z1 = icmp eq i64 %src_ptr, 0
  %z2 = icmp sle i64 %count, 0
  %za = or i1 %z0, %z1
  %z = or i1 %za, %z2
  br i1 %z, label %done, label %prep
prep:
  %dst = inttoptr i64 %dst_ptr to ptr
  %src = inttoptr i64 %src_ptr to ptr
  %am128 = bitcast <4 x i32> <i32 -16777216, i32 -16777216, i32 -16777216, i32 -16777216> to i128
  br label %vchk
vchk:
  %i = phi i64 [ 0, %prep ], [ %inext, %vcont ]
  %i4 = add i64 %i, 4
  %vok = icmp sle i64 %i4, %count
  br i1 %vok, label %vbody, label %schk
vbody:
  %sp = getelementptr i32, ptr %src, i64 %i
  %sv = load <4 x i32>, ptr %sp, align 4
  %sa = and <4 x i32> %sv, <i32 -16777216, i32 -16777216, i32 -16777216, i32 -16777216>
  %sa128 = bitcast <4 x i32> %sa to i128
  %all0 = icmp eq i128 %sa128, 0
  br i1 %all0, label %vcont, label %chkAllOpaque
chkAllOpaque:
  %dp = getelementptr i32, ptr %dst, i64 %i
  %allFull = icmp eq i128 %sa128, %am128
  br i1 %allFull, label %vstore, label %vblend
vstore:
  store <4 x i32> %sv, ptr %dp, align 4
  br label %vcont
vblend:
  %s8 = bitcast <4 x i32> %sv to <16 x i8>
  %d8 = load <16 x i8>, ptr %dp, align 4
  %s16 = zext <16 x i8> %s8 to <16 x i16>
  %d16 = zext <16 x i8> %d8 to <16 x i16>
  %c255_0 = insertelement <16 x i16> poison, i16 255, i32 0
  %c255 = shufflevector <16 x i16> %c255_0, <16 x i16> poison, <16 x i32> zeroinitializer
  %c128_0 = insertelement <16 x i16> poison, i16 128, i32 0
  %c128 = shufflevector <16 x i16> %c128_0, <16 x i16> poison, <16 x i32> zeroinitializer
  %c8_0 = insertelement <16 x i16> poison, i16 8, i32 0
  %c8 = shufflevector <16 x i16> %c8_0, <16 x i16> poison, <16 x i32> zeroinitializer
  %a16 = shufflevector <16 x i16> %s16, <16 x i16> poison,
    <16 x i32> <i32 3, i32 3, i32 3, i32 3, i32 7, i32 7, i32 7, i32 7, i32 11, i32 11, i32 11, i32 11, i32 15, i32 15, i32 15, i32 15>
  %inv16 = sub <16 x i16> %c255, %a16
  %dm = mul <16 x i16> %d16, %inv16
  %dh = add <16 x i16> %dm, %c128
  %dhs = lshr <16 x i16> %dh, %c8
  %ds = add <16 x i16> %dh, %dhs
  %bd16 = lshr <16 x i16> %ds, %c8
  %bd8 = trunc <16 x i16> %bd16 to <16 x i8>
  %out8 = call <16 x i8> @llvm.uadd.sat.v16i8(<16 x i8> %s8, <16 x i8> %bd8)
  store <16 x i8> %out8, ptr %dp, align 4
  br label %vcont
vcont:
  %inext = add i64 %i, 4
  br label %vchk
schk:
  %si = phi i64 [ %i, %vchk ], [ %snext, %sbody ]
  %sok = icmp slt i64 %si, %count
  br i1 %sok, label %sbody, label %done
sbody:
  %sdp = getelementptr i32, ptr %dst, i64 %si
  %ssp = getelementptr i32, ptr %src, i64 %si
  %sdv = load i32, ptr %sdp, align 4
  %ssv = load i32, ptr %ssp, align 4
  %sbv = call i32 @_spec_blend_premul_over_u32(i32 %sdv, i32 %ssv)
  store i32 %sbv, ptr %sdp, align 4
  %snext = add i64 %si, 1
  br label %schk
done:
  ret void
}''';
	}

	Function of Str is emitDynLibHelpers(){
		local Array of String is out: Array();
		out:add(item: "@.str.dynlib_null = private unnamed_addr constant [38 x i8] c\"[DynLib] null function pointer called\\00\"");
		out:add(item: "define internal void @__spec_dynlib_check_fn(ptr %fn) alwaysinline {\n  %isNull = icmp eq ptr %fn, null\n  br i1 %isNull, label %fail, label %ok\nfail:\n  call void @spec_panic(ptr @.str.dynlib_null)\n  unreachable\nok:\n  ret void\n}");
		out:add(item: "define internal void @__spec_dynlib_check_fn_i64(i64 %fnAddr) alwaysinline {\n  %isNull = icmp eq i64 %fnAddr, 0\n  br i1 %isNull, label %fail, label %ok\nfail:\n  call void @spec_panic(ptr @.str.dynlib_null)\n  unreachable\nok:\n  ret void\n}");
		local Int is arity: 0;
		while { arity <= 10 } {
			local Array of String is sigParams: Array();
			local Array of String is callArgs: Array();
			local Int is k: 0;
			while { k < arity } {
				sigParams:add(item: "i64 %a{{k}}");
				callArgs:add(item: "i64 %a{{k}}");
				k++;
			}
			local String is sp: sigParams:join(separator: ', ');
			local String is ca: callArgs:join(separator: ', ');
			local String is fp: if({ arity == 0 }, { 'i64 %fnAddr' }, { "i64 %fnAddr, {{sp}}" });
			out:add(item: "define internal i64 @__spec_dynlib_call_i64_{{arity}}({{fp}}) alwaysinline {\n  %fn = inttoptr i64 %fnAddr to ptr\n  %r = call i64 %fn({{ca}})\n  ret i64 %r\n}");
			out:add(item: "define internal i64 @__spec_dynlib_call_i32_{{arity}}({{fp}}) alwaysinline {\n  %fn = inttoptr i64 %fnAddr to ptr\n  %r = call i32 %fn({{ca}})\n  %e = sext i32 %r to i64\n  ret i64 %e\n}");
			out:add(item: "define internal void @__spec_dynlib_call_void_{{arity}}({{fp}}) alwaysinline {\n  %fn = inttoptr i64 %fnAddr to ptr\n  call void %fn({{ca}})\n  ret void\n}");
			arity++;
		}
		return out:join(separator: "\n");
	}

	Function of Str is emitPortableCoreRuntime(){
		return '''
@_spec_rt_thread_seq = internal global i64 0, align 8
@_spec_visit_entries = internal global ptr null, align 8
@_spec_visit_count = internal global i32 0, align 4
@_spec_visit_cap = internal global i32 0, align 4
@_spec_os_last_errno = internal thread_local global i64 0, align 8
@_spec_os_last_err = internal thread_local global [512 x i8] zeroinitializer, align 1
@.str.rt_fmt_s = private unnamed_addr constant [3 x i8] c"%s\00"
@.str.rt_fmt_g = private unnamed_addr constant [6 x i8] c"%.17g\00"
@.str.rt_any = private unnamed_addr constant [4 x i8] c"Any\00"
@.str.rt_stringable = private unnamed_addr constant [11 x i8] c"Stringable\00"
@.str.rt_dunder = private unnamed_addr constant [3 x i8] c"__\00"

define void @spec_rt_format_float(double %v, i64 %buf_addr) nounwind {
entry:
  %nz = icmp ne i64 %buf_addr, 0
  br i1 %nz, label %fmt, label %done
fmt:
  %buf = inttoptr i64 %buf_addr to ptr
  call i32 (ptr, i64, ptr, ...) @snprintf(ptr %buf, i64 64, ptr @.str.rt_fmt_g, double %v)
  br label %done
done:
  ret void
}

define void @spec_os_set_error(i64 %code, ptr %msg) nounwind {
entry:
  store i64 %code, ptr @_spec_os_last_errno, align 8
  %nn = icmp ne ptr %msg, null
  br i1 %nn, label %copy, label %clear
copy:
  call i32 (ptr, i64, ptr, ...) @snprintf(ptr @_spec_os_last_err, i64 512, ptr @.str.rt_fmt_s, ptr %msg)
  ret void
clear:
  store i8 0, ptr @_spec_os_last_err, align 1
  ret void
}

define i64 @spec_rt_os_last_errno() nounwind {
  %v = load i64, ptr @_spec_os_last_errno, align 8
  ret i64 %v
}

define i64 @spec_rt_os_last_error_cstr() nounwind {
  %p = ptrtoint ptr @_spec_os_last_err to i64
  ret i64 %p
}

define zeroext i1 @spec_rt_is_subclass_of(ptr %actual, ptr %target, ptr %pairs, i64 %pair_count) nounwind readonly {
entry:
  %za = icmp eq ptr %actual, null
  %zt = icmp eq ptr %target, null
  %bad = or i1 %za, %zt
  br i1 %bad, label %ret_false, label %chk_eq
chk_eq:
  %peq = icmp eq ptr %actual, %target
  br i1 %peq, label %ret_true, label %chk_strcmp
chk_strcmp:
  %sc0 = call i32 @strcmp(ptr %actual, ptr %target)
  %eq0 = icmp eq i32 %sc0, 0
  br i1 %eq0, label %ret_true, label %chk_any
chk_any:
  %sca = call i32 @strcmp(ptr %target, ptr @.str.rt_any)
  %eqa = icmp eq i32 %sca, 0
  br i1 %eqa, label %ret_true, label %chk_str
chk_str:
  %scs = call i32 @strcmp(ptr %target, ptr @.str.rt_stringable)
  %eqs = icmp eq i32 %scs, 0
  br i1 %eqs, label %ret_true, label %chk_gen
chk_gen:
  %sep = call ptr @strstr(ptr %actual, ptr @.str.rt_dunder)
  %has_sep = icmp ne ptr %sep, null
  %ai = ptrtoint ptr %actual to i64
  %si = ptrtoint ptr %sep to i64
  %diff = sub i64 %si, %ai
  %gbl = select i1 %has_sep, i64 %diff, i64 0
  %pos_gbl = icmp ugt i64 %gbl, 0
  br i1 %pos_gbl, label %chk_gen_t, label %loop_init
chk_gen_t:
  %tlen = call i64 @strlen(ptr %target)
  %teq = icmp eq i64 %tlen, %gbl
  br i1 %teq, label %chk_gen_mc, label %loop_init
chk_gen_mc:
  %mc = call i32 @memcmp(ptr %actual, ptr %target, i64 %gbl)
  %mce = icmp eq i32 %mc, 0
  br i1 %mce, label %ret_true, label %loop_init
loop_init:
  br label %loop_hdr
loop_hdr:
  %i = phi i64 [ 0, %loop_init ], [ %inext, %loop_next ]
  %ok = icmp slt i64 %i, %pair_count
  br i1 %ok, label %loop_body, label %ret_false
loop_body:
  %idx2 = shl i64 %i, 1
  %ap = getelementptr inbounds ptr, ptr %pairs, i64 %idx2
  %a = load ptr, ptr %ap, align 8
  %aeq_p = icmp eq ptr %a, %actual
  br i1 %aeq_p, label %chk_target, label %chk_a_str
chk_a_str:
  %asc = call i32 @strcmp(ptr %a, ptr %actual)
  %aeq_s = icmp eq i32 %asc, 0
  br i1 %aeq_s, label %chk_target, label %chk_a_gen
chk_a_gen:
  br i1 %pos_gbl, label %chk_a_glen, label %loop_next
chk_a_glen:
  %alen = call i64 @strlen(ptr %a)
  %aleq = icmp eq i64 %alen, %gbl
  br i1 %aleq, label %chk_a_gmc, label %loop_next
chk_a_gmc:
  %amc = call i32 @memcmp(ptr %a, ptr %actual, i64 %gbl)
  %amce = icmp eq i32 %amc, 0
  br i1 %amce, label %chk_target, label %loop_next
chk_target:
  %idx2p1 = or i64 %idx2, 1
  %tp = getelementptr inbounds ptr, ptr %pairs, i64 %idx2p1
  %t = load ptr, ptr %tp, align 8
  %teq_p = icmp eq ptr %t, %target
  br i1 %teq_p, label %ret_true, label %chk_t_str
chk_t_str:
  %tsc = call i32 @strcmp(ptr %t, ptr %target)
  %teq_s = icmp eq i32 %tsc, 0
  br i1 %teq_s, label %ret_true, label %loop_next
loop_next:
  %inext = add i64 %i, 1
  br label %loop_hdr
ret_true:
  ret i1 true
ret_false:
  ret i1 false
}

define void @spec_register_visit_entries(ptr %entries, i32 %count) nounwind {
entry:
  %ze = icmp eq ptr %entries, null
  %zc = icmp sle i32 %count, 0
  %bad = or i1 %ze, %zc
  br i1 %bad, label %done, label %chk_cap
chk_cap:
  %cur = load i32, ptr @_spec_visit_count, align 4
  %cap = load i32, ptr @_spec_visit_cap, align 4
  %need = add i32 %cur, %count
  %grow = icmp sgt i32 %need, %cap
  br i1 %grow, label %grow_init, label %do_copy
grow_init:
  %zcap = icmp eq i32 %cap, 0
  %cap0 = select i1 %zcap, i32 64, i32 %cap
  br label %grow_loop
grow_loop:
  %nc = phi i32 [ %cap0, %grow_init ], [ %nc2, %grow_step ]
  %small = icmp slt i32 %nc, %need
  br i1 %small, label %grow_step, label %do_realloc
grow_step:
  %nc2 = shl i32 %nc, 1
  br label %grow_loop
do_realloc:
  %old = load ptr, ptr @_spec_visit_entries, align 8
  %nc64 = sext i32 %nc to i64
  %bytes = shl i64 %nc64, 4
  %nb = call ptr @realloc(ptr %old, i64 %bytes)
  %fail = icmp eq ptr %nb, null
  br i1 %fail, label %done, label %store_grow
store_grow:
  store ptr %nb, ptr @_spec_visit_entries, align 8
  store i32 %nc, ptr @_spec_visit_cap, align 4
  br label %do_copy
do_copy:
  %base = load ptr, ptr @_spec_visit_entries, align 8
  %cur64 = sext i32 %cur to i64
  %off = shl i64 %cur64, 4
  %dst = getelementptr inbounds i8, ptr %base, i64 %off
  %cnt64 = sext i32 %count to i64
  %cbytes = shl i64 %cnt64, 4
  call ptr @memcpy(ptr %dst, ptr %entries, i64 %cbytes)
  store i32 %need, ptr @_spec_visit_count, align 4
  br label %done
done:
  ret void
}

define ptr @spec_visit_registry_data() nounwind {
  %p = load ptr, ptr @_spec_visit_entries, align 8
  ret ptr %p
}

define i32 @spec_visit_registry_len() nounwind {
  %n = load i32, ptr @_spec_visit_count, align 4
  ret i32 %n
}

define internal void @_spec_thread_enter_hook() nounwind {
  %old = atomicrmw add ptr @g_spec_active_threads, i32 1 release, align 4
  ret void
}

define internal void @_spec_thread_leave_hook() nounwind {
  %old = atomicrmw sub ptr @g_spec_active_threads, i32 1 release, align 4
  ret void
}

define internal i64 @_spec_thread_next_seq_hook() nounwind {
  %old = atomicrmw add ptr @_spec_rt_thread_seq, i64 1 monotonic, align 8
  %next = add i64 %old, 1
  ret i64 %next
}

define void @spec_thread_rt_hooks(i64 %out_addr) nounwind {
entry:
  %z = icmp eq i64 %out_addr, 0
  br i1 %z, label %done, label %fill
fill:
  %out = inttoptr i64 %out_addr to ptr
  %f0 = ptrtoint ptr @spec_fast_random_seed to i64
  %f1 = ptrtoint ptr @Arc_retain to i64
  %f2 = ptrtoint ptr @Arc_release to i64
  %f3 = ptrtoint ptr @spec_pool_thread_cleanup to i64
  %f4 = ptrtoint ptr @_spec_thread_enter_hook to i64
  %f5 = ptrtoint ptr @_spec_thread_leave_hook to i64
  %f6 = ptrtoint ptr @_spec_thread_next_seq_hook to i64
  %p0 = getelementptr inbounds i64, ptr %out, i64 0
  store i64 %f0, ptr %p0, align 8
  %p1 = getelementptr inbounds i64, ptr %out, i64 1
  store i64 %f1, ptr %p1, align 8
  %p2 = getelementptr inbounds i64, ptr %out, i64 2
  store i64 %f2, ptr %p2, align 8
  %p3 = getelementptr inbounds i64, ptr %out, i64 3
  store i64 %f3, ptr %p3, align 8
  %p4 = getelementptr inbounds i64, ptr %out, i64 4
  store i64 %f4, ptr %p4, align 8
  %p5 = getelementptr inbounds i64, ptr %out, i64 5
  store i64 %f5, ptr %p5, align 8
  %p6 = getelementptr inbounds i64, ptr %out, i64 6
  store i64 %f6, ptr %p6, align 8
  br label %done
done:
  ret void
}
''';
	}

	Function of Str is emitAll(Boolean is enablePrune: true, Boolean is includeSimd: true, Boolean is includeDynLib: true){
		local Str is simdIr: if({ includeSimd }, {
			"{{emitSimdHelpers()}}\n{{emitSimdSpanFillAndConst()}}\n{{emitSimdSpanCovAndBlit()}}\n"
		}, { '' });
		local Str is dynIr: if({ includeDynLib }, { "{{emitDynLibHelpers()}}\n" }, { '' });
		return ```
{{emitArcAndPool(enablePrune: enablePrune)}}
{{emitClosuresAndBoxes()}}
{{emitMemIntrinsics()}}
{{emitTypeAndStringHelpers()}}
{{emitPortableCoreRuntime()}}
{{emitMathHelpers()}}
{{simdIr}}{{dynIr}}{{emitCliAndAtomics()}}```;
	}

	## Emits the runtime prelude adapted for multi-shard LLVM compilation.
	## Shard 0 ([isPrimary] == true) owns the shared runtime globals and
	## @spec_rt_retain / @spec_rt_release with hidden linkage plus the exported
	## C-callable entry points; secondary shards declare those globals as external
	## hidden (@_spec_tls_i64 without hidden for ld.bfd TLS compatibility), declare
	## @spec_rt_retain / @spec_rt_release as hidden, and mark the exported helpers
	## available_externally so there are no duplicate symbols.
	Function of Str is emitAllForShard(
		Boolean is isPrimary,
		Boolean is enablePrune: true,
		Boolean is includeSimd: true,
		Boolean is includeDynLib: true
	){
		local Str is text: emitAll(enablePrune: enablePrune, includeSimd: includeSimd, includeDynLib: includeDynLib);
		if { isPrimary } then {
			text: text:replaceAll(search: '@_spec_tls_i64 = internal thread_local global [32 x i64] zeroinitializer', replacement: '@_spec_tls_i64 = hidden thread_local global [32 x i64] zeroinitializer');
			text: text:replaceAll(search: '@_spec_os_last_errno = internal thread_local global i64 0, align 8', replacement: '@_spec_os_last_errno = hidden thread_local global i64 0, align 8');
			text: text:replaceAll(search: '@_spec_os_last_err = internal thread_local global [512 x i8] zeroinitializer, align 1', replacement: '@_spec_os_last_err = hidden thread_local global [512 x i8] zeroinitializer, align 1');
			text: text:replaceAll(search: '@_spec_arc_prune_state = internal global [8 x i64] zeroinitializer, align 8', replacement: '@_spec_arc_prune_state = hidden global [8 x i64] zeroinitializer, align 8');
			text: text:replaceAll(search: '@_spec_rt_thread_seq = internal global i64 0, align 8', replacement: '@_spec_rt_thread_seq = hidden global i64 0, align 8');
			text: text:replaceAll(search: '@_spec_visit_entries = internal global ptr null, align 8', replacement: '@_spec_visit_entries = hidden global ptr null, align 8');
			text: text:replaceAll(search: '@_spec_visit_count = internal global i32 0, align 4', replacement: '@_spec_visit_count = hidden global i32 0, align 4');
			text: text:replaceAll(search: '@_spec_visit_cap = internal global i32 0, align 4', replacement: '@_spec_visit_cap = hidden global i32 0, align 4');
			text: text:replaceAll(search: '@_spec_intern_state = internal global [2 x i64] zeroinitializer, align 8', replacement: '@_spec_intern_state = hidden global [2 x i64] zeroinitializer, align 8');
			text: text:replaceAll(search: '@_spec_atomic_levels = internal global [54 x ptr] zeroinitializer, align 8', replacement: '@_spec_atomic_levels = hidden global [54 x ptr] zeroinitializer, align 8');
			text: text:replaceAll(search: '@_spec_atomic_lock = internal global i32 0, align 4', replacement: '@_spec_atomic_lock = hidden global i32 0, align 4');
			text: text:replaceAll(search: 'define internal ptr @__spec_rt_retain_slow(ptr %obj) noinline {', replacement: 'define hidden ptr @__spec_rt_retain_slow(ptr %obj) noinline {');
			text: text:replaceAll(search: 'define internal void @__spec_rt_release_slow(ptr %obj) noinline {', replacement: 'define hidden void @__spec_rt_release_slow(ptr %obj) noinline {');
			return text;
		}
		text: text:replaceAll(search: '@g_spec_active_threads = dso_local global i32 0, align 4', replacement: '@g_spec_active_threads = external dso_local global i32');
		text: text:replaceAll(search: '@_spec_tls_i64 = internal thread_local global [32 x i64] zeroinitializer', replacement: '@_spec_tls_i64 = external thread_local global [32 x i64]');
		text: text:replaceAll(search: '@_spec_os_last_errno = internal thread_local global i64 0, align 8', replacement: '@_spec_os_last_errno = external thread_local global i64');
		text: text:replaceAll(search: '@_spec_os_last_err = internal thread_local global [512 x i8] zeroinitializer, align 1', replacement: '@_spec_os_last_err = external thread_local global [512 x i8]');
		text: text:replaceAll(search: '@_spec_arc_prune_state = internal global [8 x i64] zeroinitializer, align 8', replacement: '@_spec_arc_prune_state = external hidden global [8 x i64]');
		text: text:replaceAll(search: '@_spec_rt_thread_seq = internal global i64 0, align 8', replacement: '@_spec_rt_thread_seq = external hidden global i64');
		text: text:replaceAll(search: '@_spec_visit_entries = internal global ptr null, align 8', replacement: '@_spec_visit_entries = external hidden global ptr');
		text: text:replaceAll(search: '@_spec_visit_count = internal global i32 0, align 4', replacement: '@_spec_visit_count = external hidden global i32');
		text: text:replaceAll(search: '@_spec_visit_cap = internal global i32 0, align 4', replacement: '@_spec_visit_cap = external hidden global i32');
		text: text:replaceAll(search: '@_spec_intern_state = internal global [2 x i64] zeroinitializer, align 8', replacement: '@_spec_intern_state = external hidden global [2 x i64]');
		text: text:replaceAll(search: '@_spec_atomic_levels = internal global [54 x ptr] zeroinitializer, align 8', replacement: '@_spec_atomic_levels = external hidden global [54 x ptr]');
		text: text:replaceAll(search: '@_spec_atomic_lock = internal global i32 0, align 4', replacement: '@_spec_atomic_lock = external hidden global i32');
		text: text:replaceAll(search: 'define void @spec_pool_thread_cleanup() nounwind {', replacement: 'define available_externally void @spec_pool_thread_cleanup() nounwind {');
		text: text:replaceAll(search: 'define void @spec_buf_destroy(ptr %self) nounwind {', replacement: 'define available_externally void @spec_buf_destroy(ptr %self) nounwind {');
		text: replaceFunctionWithDecl(
			text: text,
			signature: 'define void @spec_fast_random_seed(i64 %idx) nounwind {',
			decl: 'declare void @spec_fast_random_seed(i64) nounwind'
		);
		text: replaceFunctionWithDecl(
			text: text,
			signature: 'define void @spec_rt_format_float(double %v, i64 %buf_addr) nounwind {',
			decl: 'declare void @spec_rt_format_float(double, i64) nounwind'
		);
		text: replaceFunctionWithDecl(
			text: text,
			signature: 'define void @spec_os_set_error(i64 %code, ptr %msg) nounwind {',
			decl: 'declare void @spec_os_set_error(i64, ptr) nounwind'
		);
		text: replaceFunctionWithDecl(
			text: text,
			signature: 'define i64 @spec_rt_os_last_errno() nounwind {',
			decl: 'declare i64 @spec_rt_os_last_errno() nounwind'
		);
		text: replaceFunctionWithDecl(
			text: text,
			signature: 'define i64 @spec_rt_os_last_error_cstr() nounwind {',
			decl: 'declare i64 @spec_rt_os_last_error_cstr() nounwind'
		);
		text: replaceFunctionWithDecl(
			text: text,
			signature: 'define zeroext i1 @spec_rt_is_subclass_of(ptr %actual, ptr %target, ptr %pairs, i64 %pair_count) nounwind readonly {',
			decl: 'declare zeroext i1 @spec_rt_is_subclass_of(ptr, ptr, ptr, i64) nounwind readonly'
		);
		text: replaceFunctionWithDecl(
			text: text,
			signature: 'define void @spec_register_visit_entries(ptr %entries, i32 %count) nounwind {',
			decl: 'declare void @spec_register_visit_entries(ptr, i32) nounwind'
		);
		text: replaceFunctionWithDecl(
			text: text,
			signature: 'define ptr @spec_visit_registry_data() nounwind {',
			decl: 'declare ptr @spec_visit_registry_data() nounwind'
		);
		text: replaceFunctionWithDecl(
			text: text,
			signature: 'define i32 @spec_visit_registry_len() nounwind {',
			decl: 'declare i32 @spec_visit_registry_len() nounwind'
		);
		text: replaceFunctionWithDecl(
			text: text,
			signature: 'define void @spec_thread_rt_hooks(i64 %out_addr) nounwind {',
			decl: 'declare void @spec_thread_rt_hooks(i64) nounwind'
		);
		text: text:replaceAll(search: 'define void @__spec_closure_destroy(ptr %self) {', replacement: 'define available_externally void @__spec_closure_destroy(ptr %self) {');
		text: text:replaceAll(search: 'define void @__spec_closure_visit(ptr %self, ptr %cb) {', replacement: 'define available_externally void @__spec_closure_visit(ptr %self, ptr %cb) {');
		text: text:replaceAll(search: 'define void @__spec_box_destroy(ptr %self) {', replacement: 'define available_externally void @__spec_box_destroy(ptr %self) {');
		text: text:replaceAll(search: 'define void @__spec_box_visit(ptr %self, ptr %cb) {', replacement: 'define available_externally void @__spec_box_visit(ptr %self, ptr %cb) {');
		text: replaceFunctionWithDecl(
			text: text,
			signature: 'define internal ptr @__spec_rt_retain_slow(ptr %obj) noinline {',
			decl: 'declare hidden ptr @__spec_rt_retain_slow(ptr)'
		);
		text: replaceFunctionWithDecl(
			text: text,
			signature: 'define internal void @__spec_rt_release_slow(ptr %obj) noinline {',
			decl: 'declare hidden void @__spec_rt_release_slow(ptr)'
		);
		return text;
	}

	local Function of Str is replaceFunctionWithDecl(Str is text, Str is signature, Str is decl){
		local Int is start: text:indexOf(search: signature, default: -1);
		if { start < 0 } then {
			return text;
		}
		local Int is end: text:indexOfFrom(search: "\n}\n", from: start, default: -1);
		if { end <= start } then {
			return text;
		}
		return "{{text:substring(start: 0, end: start)}}{{decl}}\n{{text:substring(start: end + 3, end: text:length())}}";
	}

	## Single source of truth for runtime symbols defined/declared by this prelude.
	held Function of Array of String is definedSymbols(){
		return Array([
			'spec_rt_alloc', 'spec_rt_alloc_acyclic', 'spec_rt_retain', 'spec_rt_release', 'spec_rt_mark_immortal',
			'spec_pool_frame', 'spec_pool_release_to', 'spec_pool_release_to_transfer', 'spec_claim_pool',
			'spec_rt_closure_new', 'spec_rt_closure_new_arity', 'spec_rt_check_closure_arity',
			'spec_rt_box_new', 'spec_rt_box_get', 'spec_rt_box_set',
			'spec_string_intern', 'spec_to_string_float', 'spec_to_string_bool',
			'spec_panic', 'spec_panic_byte_range', 'spec_panic_cast', 'spec_rt_is_subclass_of',
			'spec_register_visit_entries', 'spec_visit_registry_data', 'spec_visit_registry_len',
			'spec_rt_format_float', 'spec_os_set_error', 'spec_rt_os_last_errno',
			'spec_rt_os_last_error_cstr', 'spec_thread_rt_hooks',
			'spec_buf_destroy', 'spec_buf_to_cstring', 'spec_string_copy', 'spec_string_concat', 'spec_type_name',
			'spec_math_log', 'spec_math_log2', 'spec_math_log10', 'spec_fast_random_seed', 'spec_math_random',
			'spec_atomic_add', 'spec_atomic_put', 'spec_atomic_get',
			'spec_rt_random_bytes', 'spec_rt_wait_word', 'spec_rt_wake_word', 'spec_simd_fill4',
			'spec_simd_add4', 'spec_simd_sub4', 'spec_simd_mul4', 'spec_simd_scale4',
			'spec_simd_fma4', 'spec_simd_dot4', 'spec_simd_clamp4',
			'spec_simd_axpy4', 'spec_simd_sum4', 'spec_simd_sqrt4',
			'spec_simd_abs4', 'spec_simd_min4', 'spec_simd_max4',
			'spec_simd_fill_span_i32', 'spec_simd_blend_span_const_argb',
			'spec_simd_blend_span_alpha_cov', 'spec_simd_blit_span_src_over',
			'spec_simd_span_f64_fill', 'spec_simd_span_f64_add', 'spec_simd_span_f64_sub',
			'spec_simd_span_f64_mul', 'spec_simd_span_f64_scale', 'spec_simd_span_f64_axpy',
			'spec_simd_span_f64_clamp', 'spec_simd_span_f64_sum', 'spec_simd_span_f64_dot'
		]);
	}

	held Function of Array of String is declaredCSymbols(){
		return Array([
			'strcmp', 'strlen', 'strstr', 'snprintf', 'malloc', 'calloc', 'realloc', 'free',
			'memcpy', 'memmove', 'memset', 'memcmp',
			'sqrt', 'round', 'ceil', 'floor', 'fabs', 'fmin', 'fmax', 'fma',
			'sin', 'cos', 'tan', 'atan2', 'log', 'log2', 'pow', 'exp',
			'log10', 'cbrt', 'asin', 'acos', 'atan'
		]);
	}
}
