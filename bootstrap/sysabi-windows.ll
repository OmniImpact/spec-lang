; Spec LLVM IR (sysabi OS shard)
@_spec_tls_i64 = external thread_local global [32 x i64]
@_spec_arc_prune_state = external hidden global [8 x i64]
@g_spec_active_threads = external dso_local global i32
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
declare hidden ptr @spec_rt_retain(ptr)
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
declare hidden void @spec_rt_release(ptr)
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
define available_externally void @spec_pool_thread_cleanup() nounwind {
  call void @Cleanup_threadCleanup(ptr null)
  call void @Pool_threadCleanup(ptr null)
  ret void
}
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
define available_externally void @__spec_closure_destroy(ptr %self) {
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
define available_externally void @__spec_closure_visit(ptr %self, ptr %cb) {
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
define available_externally void @__spec_box_destroy(ptr %self) {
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
define available_externally void @__spec_box_visit(ptr %self, ptr %cb) {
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
}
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
}define internal i64 @__spec_mem_obj_to_addr(ptr %obj) alwaysinline {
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
}define internal i64 @__spec_mem_atomic_load_i32(i64 %addr) alwaysinline {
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
}define internal void @__spec_mem_call_destroy(i64 %fnAddr, i64 %objAddr) alwaysinline {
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
declare void @spec_register_visit_entries(ptr, i32)
declare ptr @spec_visit_registry_data()
declare i32 @spec_visit_registry_len()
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
}
@_spec_intern_state = external hidden global [2 x i64]
define internal ptr @spec_string_intern(ptr %c) nounwind {
  %ca = ptrtoint ptr %c to i64
  %sa = ptrtoint ptr @_spec_intern_state to i64
  %ra = call i64 @Intern_internCstr(ptr null, i64 %ca, i64 %sa)
  %s = inttoptr i64 %ra to ptr
  ret ptr %s
}
declare void @spec_pal_format_float(double, i64) nounwind
declare i64 @spec_pal_random_bytes(i64, i64) nounwind
declare i64 @spec_pal_slab_alloc() nounwind
declare void @spec_pal_slab_free(i64) nounwind
declare i64 @spec_pal_vm_alloc(i64) nounwind
declare void @spec_pal_vm_free(i64, i64) nounwind
declare i64 @spec_pal_vm_realloc(i64, i64, i64) nounwind
define internal i64 @__spec_mem_slab_alloc() alwaysinline {
  %a = call i64 @spec_pal_slab_alloc()
  %isnull = icmp eq i64 %a, 0
  br i1 %isnull, label %oom, label %ok
oom:
  call void @spec_panic(ptr @.str.oom)
  unreachable
ok:
  ret i64 %a
}
define internal void @__spec_mem_slab_free(i64 %addr) alwaysinline {
  call void @spec_pal_slab_free(i64 %addr)
  ret void
}
define internal i64 @__spec_mem_vm_alloc(i64 %bytes) alwaysinline {
  %a = call i64 @spec_pal_vm_alloc(i64 %bytes)
  %isnull = icmp eq i64 %a, 0
  br i1 %isnull, label %oom, label %ok
oom:
  call void @spec_panic(ptr @.str.oom)
  unreachable
ok:
  ret i64 %a
}
define internal void @__spec_mem_vm_free(i64 %addr, i64 %bytes) alwaysinline {
  call void @spec_pal_vm_free(i64 %addr, i64 %bytes)
  ret void
}
define internal i64 @__spec_mem_vm_realloc(i64 %addr, i64 %oldBytes, i64 %newBytes) alwaysinline {
  %a = call i64 @spec_pal_vm_realloc(i64 %addr, i64 %oldBytes, i64 %newBytes)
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
  call void @spec_pal_format_float(double %v, i64 %ba)
  %s = call ptr @spec_string_intern(ptr %buf)
  ret ptr %s
}
declare void @spec_panic(ptr) noreturn nounwind
declare void @spec_panic_byte_range(i64) noreturn nounwind
declare void @spec_panic_cast(ptr, ptr) noreturn nounwind
declare i1 @spec_rt_is_subclass_of(ptr, ptr, ptr, i64) nounwind readonly
declare i32 @strcmp(ptr nocapture readonly, ptr nocapture readonly) nounwind willreturn memory(read)
declare i64 @strlen(ptr nocapture readonly) nounwind willreturn memory(read)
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
@.spec_empty_str_obj = private global %struct.SpecEmptyStrObj { %struct.SpecHeader { i32 1, i32 1, ptr null }, %struct.SpecBuf { ptr @.str.tn_empty, i64 0, i64 0, i64 1, i32 0 } }, align 8
define available_externally void @spec_buf_destroy(ptr %self) nounwind {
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
  ret ptr %a
ret_b:
  %b_is_null = icmp eq ptr %b, null
  br i1 %b_is_null, label %ret_emp, label %ret_b_ok
ret_b_ok:
  ret ptr %b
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
}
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
declare void @spec_fast_random_seed(i64) nounwind
declare i64 @spec_time_monotonic_ns()
define internal double @spec_math_random(double %min, double %max) alwaysinline nounwind {
  %st = load i64, ptr @_spec_tls_i64, align 8
  %uninit = icmp eq i64 %st, 0
  br i1 %uninit, label %seed, label %gen
seed:
  %addr = ptrtoint ptr @_spec_tls_i64 to i64
  %ns = call i64 @spec_time_monotonic_ns()
  %sd = xor i64 %addr, %ns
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
}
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
}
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
}
define internal i64 @__spec_dynlib_call_i64_0(i64 %fnAddr) alwaysinline {
  %fn = inttoptr i64 %fnAddr to ptr
  %r = call i64 %fn()
  ret i64 %r
}
define internal i64 @__spec_dynlib_call_i32_0(i64 %fnAddr) alwaysinline {
  %fn = inttoptr i64 %fnAddr to ptr
  %r = call i32 %fn()
  %e = sext i32 %r to i64
  ret i64 %e
}
define internal void @__spec_dynlib_call_void_0(i64 %fnAddr) alwaysinline {
  %fn = inttoptr i64 %fnAddr to ptr
  call void %fn()
  ret void
}
define internal i64 @__spec_dynlib_call_i64_1(i64 %fnAddr, i64 %a0) alwaysinline {
  %fn = inttoptr i64 %fnAddr to ptr
  %r = call i64 %fn(i64 %a0)
  ret i64 %r
}
define internal i64 @__spec_dynlib_call_i32_1(i64 %fnAddr, i64 %a0) alwaysinline {
  %fn = inttoptr i64 %fnAddr to ptr
  %r = call i32 %fn(i64 %a0)
  %e = sext i32 %r to i64
  ret i64 %e
}
define internal void @__spec_dynlib_call_void_1(i64 %fnAddr, i64 %a0) alwaysinline {
  %fn = inttoptr i64 %fnAddr to ptr
  call void %fn(i64 %a0)
  ret void
}
define internal i64 @__spec_dynlib_call_i64_2(i64 %fnAddr, i64 %a0, i64 %a1) alwaysinline {
  %fn = inttoptr i64 %fnAddr to ptr
  %r = call i64 %fn(i64 %a0, i64 %a1)
  ret i64 %r
}
define internal i64 @__spec_dynlib_call_i32_2(i64 %fnAddr, i64 %a0, i64 %a1) alwaysinline {
  %fn = inttoptr i64 %fnAddr to ptr
  %r = call i32 %fn(i64 %a0, i64 %a1)
  %e = sext i32 %r to i64
  ret i64 %e
}
define internal void @__spec_dynlib_call_void_2(i64 %fnAddr, i64 %a0, i64 %a1) alwaysinline {
  %fn = inttoptr i64 %fnAddr to ptr
  call void %fn(i64 %a0, i64 %a1)
  ret void
}
define internal i64 @__spec_dynlib_call_i64_3(i64 %fnAddr, i64 %a0, i64 %a1, i64 %a2) alwaysinline {
  %fn = inttoptr i64 %fnAddr to ptr
  %r = call i64 %fn(i64 %a0, i64 %a1, i64 %a2)
  ret i64 %r
}
define internal i64 @__spec_dynlib_call_i32_3(i64 %fnAddr, i64 %a0, i64 %a1, i64 %a2) alwaysinline {
  %fn = inttoptr i64 %fnAddr to ptr
  %r = call i32 %fn(i64 %a0, i64 %a1, i64 %a2)
  %e = sext i32 %r to i64
  ret i64 %e
}
define internal void @__spec_dynlib_call_void_3(i64 %fnAddr, i64 %a0, i64 %a1, i64 %a2) alwaysinline {
  %fn = inttoptr i64 %fnAddr to ptr
  call void %fn(i64 %a0, i64 %a1, i64 %a2)
  ret void
}
define internal i64 @__spec_dynlib_call_i64_4(i64 %fnAddr, i64 %a0, i64 %a1, i64 %a2, i64 %a3) alwaysinline {
  %fn = inttoptr i64 %fnAddr to ptr
  %r = call i64 %fn(i64 %a0, i64 %a1, i64 %a2, i64 %a3)
  ret i64 %r
}
define internal i64 @__spec_dynlib_call_i32_4(i64 %fnAddr, i64 %a0, i64 %a1, i64 %a2, i64 %a3) alwaysinline {
  %fn = inttoptr i64 %fnAddr to ptr
  %r = call i32 %fn(i64 %a0, i64 %a1, i64 %a2, i64 %a3)
  %e = sext i32 %r to i64
  ret i64 %e
}
define internal void @__spec_dynlib_call_void_4(i64 %fnAddr, i64 %a0, i64 %a1, i64 %a2, i64 %a3) alwaysinline {
  %fn = inttoptr i64 %fnAddr to ptr
  call void %fn(i64 %a0, i64 %a1, i64 %a2, i64 %a3)
  ret void
}
define internal i64 @__spec_dynlib_call_i64_5(i64 %fnAddr, i64 %a0, i64 %a1, i64 %a2, i64 %a3, i64 %a4) alwaysinline {
  %fn = inttoptr i64 %fnAddr to ptr
  %r = call i64 %fn(i64 %a0, i64 %a1, i64 %a2, i64 %a3, i64 %a4)
  ret i64 %r
}
define internal i64 @__spec_dynlib_call_i32_5(i64 %fnAddr, i64 %a0, i64 %a1, i64 %a2, i64 %a3, i64 %a4) alwaysinline {
  %fn = inttoptr i64 %fnAddr to ptr
  %r = call i32 %fn(i64 %a0, i64 %a1, i64 %a2, i64 %a3, i64 %a4)
  %e = sext i32 %r to i64
  ret i64 %e
}
define internal void @__spec_dynlib_call_void_5(i64 %fnAddr, i64 %a0, i64 %a1, i64 %a2, i64 %a3, i64 %a4) alwaysinline {
  %fn = inttoptr i64 %fnAddr to ptr
  call void %fn(i64 %a0, i64 %a1, i64 %a2, i64 %a3, i64 %a4)
  ret void
}
define internal i64 @__spec_dynlib_call_i64_6(i64 %fnAddr, i64 %a0, i64 %a1, i64 %a2, i64 %a3, i64 %a4, i64 %a5) alwaysinline {
  %fn = inttoptr i64 %fnAddr to ptr
  %r = call i64 %fn(i64 %a0, i64 %a1, i64 %a2, i64 %a3, i64 %a4, i64 %a5)
  ret i64 %r
}
define internal i64 @__spec_dynlib_call_i32_6(i64 %fnAddr, i64 %a0, i64 %a1, i64 %a2, i64 %a3, i64 %a4, i64 %a5) alwaysinline {
  %fn = inttoptr i64 %fnAddr to ptr
  %r = call i32 %fn(i64 %a0, i64 %a1, i64 %a2, i64 %a3, i64 %a4, i64 %a5)
  %e = sext i32 %r to i64
  ret i64 %e
}
define internal void @__spec_dynlib_call_void_6(i64 %fnAddr, i64 %a0, i64 %a1, i64 %a2, i64 %a3, i64 %a4, i64 %a5) alwaysinline {
  %fn = inttoptr i64 %fnAddr to ptr
  call void %fn(i64 %a0, i64 %a1, i64 %a2, i64 %a3, i64 %a4, i64 %a5)
  ret void
}
define internal i64 @__spec_dynlib_call_i64_7(i64 %fnAddr, i64 %a0, i64 %a1, i64 %a2, i64 %a3, i64 %a4, i64 %a5, i64 %a6) alwaysinline {
  %fn = inttoptr i64 %fnAddr to ptr
  %r = call i64 %fn(i64 %a0, i64 %a1, i64 %a2, i64 %a3, i64 %a4, i64 %a5, i64 %a6)
  ret i64 %r
}
define internal i64 @__spec_dynlib_call_i32_7(i64 %fnAddr, i64 %a0, i64 %a1, i64 %a2, i64 %a3, i64 %a4, i64 %a5, i64 %a6) alwaysinline {
  %fn = inttoptr i64 %fnAddr to ptr
  %r = call i32 %fn(i64 %a0, i64 %a1, i64 %a2, i64 %a3, i64 %a4, i64 %a5, i64 %a6)
  %e = sext i32 %r to i64
  ret i64 %e
}
define internal void @__spec_dynlib_call_void_7(i64 %fnAddr, i64 %a0, i64 %a1, i64 %a2, i64 %a3, i64 %a4, i64 %a5, i64 %a6) alwaysinline {
  %fn = inttoptr i64 %fnAddr to ptr
  call void %fn(i64 %a0, i64 %a1, i64 %a2, i64 %a3, i64 %a4, i64 %a5, i64 %a6)
  ret void
}
define internal i64 @__spec_dynlib_call_i64_8(i64 %fnAddr, i64 %a0, i64 %a1, i64 %a2, i64 %a3, i64 %a4, i64 %a5, i64 %a6, i64 %a7) alwaysinline {
  %fn = inttoptr i64 %fnAddr to ptr
  %r = call i64 %fn(i64 %a0, i64 %a1, i64 %a2, i64 %a3, i64 %a4, i64 %a5, i64 %a6, i64 %a7)
  ret i64 %r
}
define internal i64 @__spec_dynlib_call_i32_8(i64 %fnAddr, i64 %a0, i64 %a1, i64 %a2, i64 %a3, i64 %a4, i64 %a5, i64 %a6, i64 %a7) alwaysinline {
  %fn = inttoptr i64 %fnAddr to ptr
  %r = call i32 %fn(i64 %a0, i64 %a1, i64 %a2, i64 %a3, i64 %a4, i64 %a5, i64 %a6, i64 %a7)
  %e = sext i32 %r to i64
  ret i64 %e
}
define internal void @__spec_dynlib_call_void_8(i64 %fnAddr, i64 %a0, i64 %a1, i64 %a2, i64 %a3, i64 %a4, i64 %a5, i64 %a6, i64 %a7) alwaysinline {
  %fn = inttoptr i64 %fnAddr to ptr
  call void %fn(i64 %a0, i64 %a1, i64 %a2, i64 %a3, i64 %a4, i64 %a5, i64 %a6, i64 %a7)
  ret void
}
define internal i64 @__spec_dynlib_call_i64_9(i64 %fnAddr, i64 %a0, i64 %a1, i64 %a2, i64 %a3, i64 %a4, i64 %a5, i64 %a6, i64 %a7, i64 %a8) alwaysinline {
  %fn = inttoptr i64 %fnAddr to ptr
  %r = call i64 %fn(i64 %a0, i64 %a1, i64 %a2, i64 %a3, i64 %a4, i64 %a5, i64 %a6, i64 %a7, i64 %a8)
  ret i64 %r
}
define internal i64 @__spec_dynlib_call_i32_9(i64 %fnAddr, i64 %a0, i64 %a1, i64 %a2, i64 %a3, i64 %a4, i64 %a5, i64 %a6, i64 %a7, i64 %a8) alwaysinline {
  %fn = inttoptr i64 %fnAddr to ptr
  %r = call i32 %fn(i64 %a0, i64 %a1, i64 %a2, i64 %a3, i64 %a4, i64 %a5, i64 %a6, i64 %a7, i64 %a8)
  %e = sext i32 %r to i64
  ret i64 %e
}
define internal void @__spec_dynlib_call_void_9(i64 %fnAddr, i64 %a0, i64 %a1, i64 %a2, i64 %a3, i64 %a4, i64 %a5, i64 %a6, i64 %a7, i64 %a8) alwaysinline {
  %fn = inttoptr i64 %fnAddr to ptr
  call void %fn(i64 %a0, i64 %a1, i64 %a2, i64 %a3, i64 %a4, i64 %a5, i64 %a6, i64 %a7, i64 %a8)
  ret void
}
define internal i64 @__spec_dynlib_call_i64_10(i64 %fnAddr, i64 %a0, i64 %a1, i64 %a2, i64 %a3, i64 %a4, i64 %a5, i64 %a6, i64 %a7, i64 %a8, i64 %a9) alwaysinline {
  %fn = inttoptr i64 %fnAddr to ptr
  %r = call i64 %fn(i64 %a0, i64 %a1, i64 %a2, i64 %a3, i64 %a4, i64 %a5, i64 %a6, i64 %a7, i64 %a8, i64 %a9)
  ret i64 %r
}
define internal i64 @__spec_dynlib_call_i32_10(i64 %fnAddr, i64 %a0, i64 %a1, i64 %a2, i64 %a3, i64 %a4, i64 %a5, i64 %a6, i64 %a7, i64 %a8, i64 %a9) alwaysinline {
  %fn = inttoptr i64 %fnAddr to ptr
  %r = call i32 %fn(i64 %a0, i64 %a1, i64 %a2, i64 %a3, i64 %a4, i64 %a5, i64 %a6, i64 %a7, i64 %a8, i64 %a9)
  %e = sext i32 %r to i64
  ret i64 %e
}
define internal void @__spec_dynlib_call_void_10(i64 %fnAddr, i64 %a0, i64 %a1, i64 %a2, i64 %a3, i64 %a4, i64 %a5, i64 %a6, i64 %a7, i64 %a8, i64 %a9) alwaysinline {
  %fn = inttoptr i64 %fnAddr to ptr
  call void %fn(i64 %a0, i64 %a1, i64 %a2, i64 %a3, i64 %a4, i64 %a5, i64 %a6, i64 %a7, i64 %a8, i64 %a9)
  ret void
}
@_spec_atomic_levels = external hidden global [54 x ptr]
@_spec_atomic_lock = external hidden global i32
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
}
declare i64 @spec_pal_getenv(i64)
declare void @spec_pal_error_line(i64, i64)
declare i64 @spec_pal_dir_open_cstr(i64)
declare i64 @spec_pal_last_error_cstr()
declare i64 @spec_pal_dir_next(i64)
declare void @spec_pal_dir_close(i64)
declare i64 @spec_pal_exe_dir(i64, i64)
declare i64 @spec_pal_exe_path(i64, i64)
declare i64 @spec_pal_file_size_cstr(i64)
declare i1 @spec_pal_dir_mkdir(i64)
declare i64 @spec_mutex_create()
declare i64 @spec_cond_create()
declare void @spec_mutex_lock(i64)
declare void @spec_cond_signal(i64)
declare void @spec_mutex_unlock(i64)
declare void @spec_cond_wait(i64, i64)
declare void @spec_cond_broadcast(i64)
declare void @spec_cond_destroy(i64)
declare void @spec_mutex_destroy(i64)
declare i64 @spec_thread_current_id()
declare void @spec_thread_set_priority(i64)
declare void @spec_thread_yield()
declare i64 @spec_clock_ms()
declare i64 @spec_mem_peak_kb()
declare i1 @spec_pal_file_exists(i64)
declare i64 @spec_process_get_pid()
declare i64 @spec_pal_os_name()
declare i64 @spec_pal_process_execute_cstr(i64, i64, i64)
declare void @spec_pal_pipe_close(i64)
declare i64 @spec_pal_pipe_spawn(i64, i64, i64, i64)
declare i64 @spec_pal_pipe_is_alive(i64)
declare i64 @spec_pal_pipe_read_err(i64, i64, i64)
declare i64 @spec_pal_pipe_read(i64, i64, i64)
declare void @spec_process_sleep(i64)
declare i64 @spec_pal_pipe_exit_code(i64)
declare i64 @spec_term_is_tty()
declare void @spec_pal_print(i64, i64)
declare i64 @spec_thread_count()
declare void @spec_process_exit(i64)
declare void @spec_pal_print_line(i64, i64)
declare i64 @spec_pal_file_read(i64, i64)
declare void @spec_pal_file_free(i64)
declare i64 @spec_pal_file_write(i64, i64, i64, i64)
declare i1 @spec_pal_file_remove(i64)
declare i1 @spec_pal_file_rename(i64, i64)
declare i64 @spec_thread_spawn(ptr)
declare void @spec_thread_join(i64)
declare i64 @spec_mem_current_kb()
declare i64 @spec_pal_pid_threads(i64)
declare i64 @spec_cpu_time_us()
declare void @spec_time_sleep_ns(i64)
declare i64 @spec_term_width()
declare i64 @spec_pal_poll_byte(i64)
declare void @spec_drain_async_tasks()

%struct.Loadable = type { ptr, ptr }
%struct.Stringable = type { ptr, ptr }
%struct.Mergeable = type { ptr, ptr }
%struct.Class = type { ptr, ptr }
%struct.SpecError = type { ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr }
%struct.StackFrame = type { ptr, ptr, ptr, ptr, ptr }
%struct.SourceLocation = type { ptr, ptr, ptr, i64, i64, i64 }
%struct.Reflection = type { ptr, ptr }
%struct.Array = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.List = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.Mem = type { ptr, ptr }
%struct.Pool = type { ptr, ptr }
%struct.Arc = type { ptr, ptr }
%struct.Slab = type { ptr, ptr }
%struct.Heap = type { ptr, ptr }
%struct.Conditional = type { ptr, ptr }
%struct.Loops = type { ptr, ptr }
%struct.Loop = type { ptr, ptr }
%struct.LoopControl = type { ptr, ptr, i1, ptr }
%struct.Introspection = type { ptr, ptr, ptr }
%struct.Map = type { ptr, ptr, i64, i64, i64, i64, i64, i64, i1, ptr, ptr }
%struct.Partial = type { ptr, ptr, ptr }
%struct.Interface = type { ptr, ptr }
%struct.Enum = type { ptr, ptr, ptr }
%struct.Str = type { ptr, ptr, ptr, ptr }
%struct.Buf = type { ptr, ptr, ptr, ptr }
%struct.String = type { ptr, ptr, ptr, ptr, ptr }
%struct.Unicode = type { ptr, ptr, ptr, i64, ptr, i64, ptr, i64, ptr, i64, ptr }
%struct.Lazy = type { ptr, ptr, ptr }
%struct.Dir = type { ptr, ptr, ptr, ptr }
%struct.Result = type { ptr, ptr, ptr, i64, ptr }
%struct.Result_Ok = type { ptr, ptr, ptr, i64, ptr, ptr }
%struct.Result_Err = type { ptr, ptr, ptr, i64, ptr, ptr }
%struct.Control = type { ptr, ptr, ptr }
%struct.FileError = type { ptr, ptr, ptr, i64 }
%struct.FileInfo = type { ptr, ptr, ptr, i1, i1, i64, i64, i64, i64, i64, i64, ptr, ptr, ptr }
%struct.CliArgs = type { ptr, ptr, ptr, ptr }
%struct.Intern = type { ptr, ptr, ptr }
%struct.Cleanup = type { ptr, ptr, ptr }
%struct.SyncQueue = type { ptr, ptr, i64, i64, ptr, ptr, i64, i1, ptr }
%struct.Thread = type { ptr, ptr, ptr }
%struct.Locked = type { ptr, ptr, i64, i64, ptr, ptr }
%struct.Defer = type { ptr, ptr, ptr }
%struct.Driver = type { ptr, ptr, ptr, i64, ptr, i64, i1, i1, i64, i64, i64, ptr, ptr, ptr, ptr, ptr, ptr, ptr, i64, i64, i1, i1, i1, ptr, ptr, ptr, ptr, ptr, ptr, ptr }
%struct.Cli = type { ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, i1, i1, ptr, i1, ptr, ptr }
%struct.CliOption = type { ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, i1, ptr }
%struct.Json = type { ptr, ptr, ptr, ptr, i64, i64 }
%struct.JsonError = type { ptr, ptr, ptr, i64 }
%struct.JsonNull = type { ptr, ptr, ptr }
%struct.JsonBool = type { ptr, ptr, i1, ptr }
%struct.JsonNumber = type { ptr, ptr, ptr, i1, ptr }
%struct.LintOverride = type { ptr, ptr, ptr, ptr, ptr }
%struct.LintRuleId = type { ptr, ptr, ptr, i64 }
%struct.LintTarget = type { ptr, ptr, ptr, i64, ptr }
%struct.LintTarget_All = type { ptr, ptr, ptr, i64, ptr }
%struct.LintTarget_Member = type { ptr, ptr, ptr, i64, ptr, ptr }
%struct.LintTarget_Local = type { ptr, ptr, ptr, i64, ptr, ptr }
%struct.LintTarget_Line = type { ptr, ptr, ptr, i64, ptr, i64 }
%struct.SpecLintOverrides = type { ptr, ptr, ptr, ptr }
%struct.Bundle = type { ptr, ptr, ptr, ptr, ptr, i1, ptr, ptr }
%struct.File = type { ptr, ptr, ptr, ptr }
%struct.ThreadScope = type { ptr, ptr, ptr, ptr, ptr, ptr, i64, i1, ptr, ptr, ptr }
%struct.Mutex = type { ptr, ptr, i64, ptr, ptr }
%struct.Task = type { ptr, ptr, ptr, ptr, ptr, ptr }
%struct.TaskCore = type { ptr, ptr, i64, ptr, i64, i64, i1, i64, i1, i1, ptr, ptr, ptr }
%struct.TaskWorker = type { ptr, ptr }
%struct.ServiceWorker = type { ptr, ptr }
%struct.ThreadControl = type { ptr, ptr, ptr, ptr, ptr }
%struct.Process = type { ptr, ptr, ptr, ptr }
%struct.ServiceHandle = type { ptr, ptr, ptr, ptr, ptr }
%struct.ThreadPriority = type { ptr, ptr, ptr, i64 }
%struct.ThreadScopeRegistry = type { ptr, ptr, i64, ptr, ptr, ptr, ptr }
%struct.Output = type { ptr, ptr, ptr, ptr }
%struct.ProcessPipe = type { ptr, ptr, i64, i64, i64, ptr, ptr }
%struct.Error = type { ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr }
%struct.ErrorCode = type { ptr, ptr, ptr, ptr }
%struct.DiagnosticRenderer = type { ptr, ptr, i1, ptr, ptr }
%struct.Ansi = type { ptr, ptr, ptr }
%struct.AstBinaryCodec = type { ptr, ptr, ptr, i64, i1, ptr }
%struct.ClassInfo = type { ptr, ptr, ptr, ptr, ptr, ptr, i64, ptr, ptr, i1, ptr, ptr, ptr, i1, i1, i1, i1, i1, ptr, ptr, ptr, ptr }
%struct.Member = type { ptr, ptr, ptr, i64, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, i1, i1, i64, ptr, i1, ptr, ptr }
%struct.Keyword = type { ptr, ptr, ptr, ptr }
%struct.Token = type { ptr, ptr, ptr, ptr, i64, i64, ptr, ptr, ptr }
%struct.Operator = type { ptr, ptr, ptr, ptr }
%struct.TokenKind = type { ptr, ptr, ptr, ptr }
%struct.Type = type { ptr, ptr, ptr, ptr, ptr, i1, ptr, ptr }
%struct.Primitive = type { ptr, ptr, ptr, ptr }
%struct.TypeKind = type { ptr, ptr, ptr, i64 }
%struct.MemberKind = type { ptr, ptr, ptr, ptr }
%struct.Parameter = type { ptr, ptr, ptr, ptr, ptr, i1, i1, ptr }
%struct.Expression = type { ptr, ptr, ptr, i64, ptr, i64, i64, i64, ptr, ptr, i1, i1, ptr, i64, ptr, ptr, ptr, i64, i1, i1, i64, i1, ptr, ptr }
%struct.Expression_StringLit = type { ptr, ptr, ptr, i64, ptr, i64, i64, i64, ptr, ptr, i1, i1, ptr, i64, ptr, ptr, ptr, i64, i1, i1, i64, i1, ptr, ptr, ptr }
%struct.Expression_NumberLit = type { ptr, ptr, ptr, i64, ptr, i64, i64, i64, ptr, ptr, i1, i1, ptr, i64, ptr, ptr, ptr, i64, i1, i1, i64, i1, ptr, ptr, i64, ptr }
%struct.Expression_FloatLit = type { ptr, ptr, ptr, i64, ptr, i64, i64, i64, ptr, ptr, i1, i1, ptr, i64, ptr, ptr, ptr, i64, i1, i1, i64, i1, ptr, ptr, ptr }
%struct.Expression_BoolLit = type { ptr, ptr, ptr, i64, ptr, i64, i64, i64, ptr, ptr, i1, i1, ptr, i64, ptr, ptr, ptr, i64, i1, i1, i64, i1, ptr, ptr, i1 }
%struct.Expression_Ident = type { ptr, ptr, ptr, i64, ptr, i64, i64, i64, ptr, ptr, i1, i1, ptr, i64, ptr, ptr, ptr, i64, i1, i1, i64, i1, ptr, ptr, ptr }
%struct.Expression_Path = type { ptr, ptr, ptr, i64, ptr, i64, i64, i64, ptr, ptr, i1, i1, ptr, i64, ptr, ptr, ptr, i64, i1, i1, i64, i1, ptr, ptr, ptr }
%struct.Expression_ArrayLit = type { ptr, ptr, ptr, i64, ptr, i64, i64, i64, ptr, ptr, i1, i1, ptr, i64, ptr, ptr, ptr, i64, i1, i1, i64, i1, ptr, ptr, ptr }
%struct.Expression_MapLit = type { ptr, ptr, ptr, i64, ptr, i64, i64, i64, ptr, ptr, i1, i1, ptr, i64, ptr, ptr, ptr, i64, i1, i1, i64, i1, ptr, ptr, ptr, ptr }
%struct.Expression_Cast = type { ptr, ptr, ptr, i64, ptr, i64, i64, i64, ptr, ptr, i1, i1, ptr, i64, ptr, ptr, ptr, i64, i1, i1, i64, i1, ptr, ptr, ptr, ptr, ptr }
%struct.Expression_FieldAccess = type { ptr, ptr, ptr, i64, ptr, i64, i64, i64, ptr, ptr, i1, i1, ptr, i64, ptr, ptr, ptr, i64, i1, i1, i64, i1, ptr, ptr, ptr, ptr }
%struct.Expression_Index = type { ptr, ptr, ptr, i64, ptr, i64, i64, i64, ptr, ptr, i1, i1, ptr, i64, ptr, ptr, ptr, i64, i1, i1, i64, i1, ptr, ptr, ptr, ptr }
%struct.Expression_Call = type { ptr, ptr, ptr, i64, ptr, i64, i64, i64, ptr, ptr, i1, i1, ptr, i64, ptr, ptr, ptr, i64, i1, i1, i64, i1, ptr, ptr, ptr }
%struct.Expression_Binary = type { ptr, ptr, ptr, i64, ptr, i64, i64, i64, ptr, ptr, i1, i1, ptr, i64, ptr, ptr, ptr, i64, i1, i1, i64, i1, ptr, ptr, ptr, ptr, ptr }
%struct.Expression_Unary = type { ptr, ptr, ptr, i64, ptr, i64, i64, i64, ptr, ptr, i1, i1, ptr, i64, ptr, ptr, ptr, i64, i1, i1, i64, i1, ptr, ptr, ptr, ptr }
%struct.Expression_AnonFn = type { ptr, ptr, ptr, i64, ptr, i64, i64, i64, ptr, ptr, i1, i1, ptr, i64, ptr, ptr, ptr, i64, i1, i1, i64, i1, ptr, ptr, ptr, ptr, ptr }
%struct.Expression_AnonClass = type { ptr, ptr, ptr, i64, ptr, i64, i64, i64, ptr, ptr, i1, i1, ptr, i64, ptr, ptr, ptr, i64, i1, i1, i64, i1, ptr, ptr, ptr, ptr }
%struct.Expression_UsingAs = type { ptr, ptr, ptr, i64, ptr, i64, i64, i64, ptr, ptr, i1, i1, ptr, i64, ptr, ptr, ptr, i64, i1, i1, i64, i1, ptr, ptr, ptr, ptr }
%struct.Expression_Unknown = type { ptr, ptr, ptr, i64, ptr, i64, i64, i64, ptr, ptr, i1, i1, ptr, i64, ptr, ptr, ptr, i64, i1, i1, i64, i1, ptr, ptr }
%struct.SemType = type { ptr, ptr, ptr, i64, ptr }
%struct.SemType_Empty = type { ptr, ptr, ptr, i64, ptr }
%struct.SemType_Prim = type { ptr, ptr, ptr, i64, ptr, ptr }
%struct.SemType_StrView = type { ptr, ptr, ptr, i64, ptr }
%struct.SemType_ArrayOf = type { ptr, ptr, ptr, i64, ptr, ptr }
%struct.SemType_ListOf = type { ptr, ptr, ptr, i64, ptr, ptr }
%struct.SemType_MapOf = type { ptr, ptr, ptr, i64, ptr, ptr, ptr }
%struct.SemType_FnOf = type { ptr, ptr, ptr, i64, ptr, ptr, ptr, i1 }
%struct.SemType_Named = type { ptr, ptr, ptr, i64, ptr, ptr, ptr }
%struct.SemType_UnionOf = type { ptr, ptr, ptr, i64, ptr, ptr }
%struct.SemType_ReadOnlyOf = type { ptr, ptr, ptr, i64, ptr, ptr }
%struct.SemType_QueueOf = type { ptr, ptr, ptr, i64, ptr, ptr }
%struct.SemType_AtomicOf = type { ptr, ptr, ptr, i64, ptr, ptr }
%struct.SemType_LockedOf = type { ptr, ptr, ptr, i64, ptr, ptr }
%struct.NamedArg = type { ptr, ptr, ptr, ptr, ptr }
%struct.Statement = type { ptr, ptr, ptr, i64, ptr, i64, i64 }
%struct.Statement_VarDecl = type { ptr, ptr, ptr, i64, ptr, i64, i64, ptr, ptr, ptr, ptr, i1 }
%struct.Statement_Assign = type { ptr, ptr, ptr, i64, ptr, i64, i64, ptr, ptr }
%struct.Statement_Return = type { ptr, ptr, ptr, i64, ptr, i64, i64, ptr, i1 }
%struct.Statement_ClassDecl = type { ptr, ptr, ptr, i64, ptr, i64, i64, ptr }
%struct.Statement_Expr = type { ptr, ptr, ptr, i64, ptr, i64, i64, ptr }
%struct.Statement_Forward = type { ptr, ptr, ptr, i64, ptr, i64, i64, ptr }
%struct.CallData = type { ptr, ptr, ptr, ptr, ptr, ptr, i1, i1, i1, i1, i1, i64, ptr }
%struct.BinaryWriter = type { ptr, ptr, i64, i64, i64, i1, ptr, i64, ptr, ptr }
%struct.BinaryCodable = type { ptr, ptr }
%struct.BinaryReader = type { ptr, ptr, ptr, i64, i64, i64, i64, ptr, i1, ptr, ptr, ptr }
%struct.BinaryError = type { ptr, ptr, ptr, i64 }
%struct.BinaryCodecRegistry = type { ptr, ptr, ptr }
%struct.LoopCallback = type { ptr, ptr }
%struct.ProgramNode = type { ptr, ptr, ptr, ptr }
%struct.TypeChecker = type { ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, i64, ptr, ptr, i64, i64, i64, i1, i1, i1, i64, i1, i1, i1, ptr, i1, i64, i1, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, i1, i1, ptr, i1, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr }
%struct.ClassBindings = type { ptr, ptr, ptr }
%struct.ContractMethod = type { ptr, ptr, ptr, ptr }
%struct.WellKnown = type { ptr, ptr, ptr }
%struct.ErrorText = type { ptr, ptr, ptr }
%struct.TypeError = type { ptr, ptr, ptr, i64, i64, i64, ptr, ptr, ptr, ptr, ptr, ptr, ptr }
%struct.CheckerScopeState = type { ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, i1, i1, i1, ptr, i1, i1, i1, i64, i1, i1, ptr, ptr, ptr, ptr, i1, i1, i1, i1, ptr, ptr }
%struct.SemTypes = type { ptr, ptr, ptr }
%struct.TypeAssignability = type { ptr, ptr, ptr, ptr, ptr }
%struct.MatchChecker = type { ptr, ptr, ptr, ptr, ptr, ptr }
%struct.OverloadResolver = type { ptr, ptr, ptr, ptr, ptr, ptr }
%struct.AccessAndVisibilityChecker = type { ptr, ptr, ptr, ptr, ptr, ptr }
%struct.ExprTypeInferrer = type { ptr, ptr, ptr, ptr, ptr, ptr }
%struct.ThreadingChecker = type { ptr, ptr, ptr, ptr, ptr, ptr }
%struct.CallTypeInferrer = type { ptr, ptr, ptr, i1, ptr, ptr, ptr }
%struct.StmtAndFlowChecker = type { ptr, ptr, ptr, ptr, ptr, ptr }
%struct.MetadataField = type { ptr, ptr, ptr, ptr }
%struct.InheritanceChecker = type { ptr, ptr, ptr, ptr, ptr, ptr }
%struct.SysAbiChecker = type { ptr, ptr, ptr, ptr, ptr }
%struct.PluginRegistry = type { ptr, ptr, ptr, ptr, ptr, ptr }
%struct.ICompilerPlugin = type { ptr, ptr }
%struct.PluginCheckContext = type { ptr, ptr, ptr, ptr, ptr, ptr }
%struct.Loader = type { ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, i64, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, i1, ptr, ptr, ptr, ptr, ptr, ptr }
%struct.Uri = type { ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr }
%struct.PackageCacheKey = type { ptr, ptr, ptr, ptr, ptr, ptr, ptr }
%struct.IrModule = type { ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, i1, ptr }
%struct.IrType = type { ptr, ptr, ptr, i64 }
%struct.IrStruct = type { ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, i1, ptr, i64, ptr, i64, ptr }
%struct.IrFunction = type { ptr, ptr, ptr, ptr, ptr, ptr, ptr, i1, i1, i1, ptr, i1, ptr, i64, ptr }
%struct.IrParam = type { ptr, ptr, ptr, ptr, ptr }
%struct.IrBlock = type { ptr, ptr, ptr, ptr, ptr, ptr, ptr }
%struct.IrInst = type { ptr, ptr, ptr, i64, ptr }
%struct.IrInst_ConstInt = type { ptr, ptr, ptr, i64, ptr, ptr, i64 }
%struct.IrInst_ConstIntTy = type { ptr, ptr, ptr, i64, ptr, ptr, i64, ptr }
%struct.IrInst_ConstFloat = type { ptr, ptr, ptr, i64, ptr, ptr, ptr }
%struct.IrInst_ConstFloat32 = type { ptr, ptr, ptr, i64, ptr, ptr, ptr }
%struct.IrInst_ConstBool = type { ptr, ptr, ptr, i64, ptr, ptr, i1 }
%struct.IrInst_ConstString = type { ptr, ptr, ptr, i64, ptr, ptr, i64 }
%struct.IrInst_Alloca = type { ptr, ptr, ptr, i64, ptr, ptr, ptr }
%struct.IrInst_Load = type { ptr, ptr, ptr, i64, ptr, ptr, ptr, ptr }
%struct.IrInst_Store = type { ptr, ptr, ptr, i64, ptr, ptr, ptr, ptr }
%struct.IrInst_BinOp = type { ptr, ptr, ptr, i64, ptr, ptr, ptr, ptr, ptr, ptr }
%struct.IrInst_UnaryOp = type { ptr, ptr, ptr, i64, ptr, ptr, ptr, ptr, ptr }
%struct.IrInst_Cmp = type { ptr, ptr, ptr, i64, ptr, ptr, ptr, ptr, ptr, ptr }
%struct.IrInst_IrCall = type { ptr, ptr, ptr, i64, ptr, ptr, i1, ptr, ptr, ptr, ptr }
%struct.IrInst_IrCallVariadic = type { ptr, ptr, ptr, i64, ptr, ptr, i1, ptr, ptr, ptr, ptr, ptr }
%struct.IrInst_IndirectCall = type { ptr, ptr, ptr, i64, ptr, ptr, i1, ptr, ptr, ptr, ptr }
%struct.IrInst_GlobalAddr = type { ptr, ptr, ptr, i64, ptr, ptr, ptr }
%struct.IrInst_AllocObj = type { ptr, ptr, ptr, i64, ptr, ptr, ptr, ptr }
%struct.IrInst_FieldPtr = type { ptr, ptr, ptr, i64, ptr, ptr, ptr, ptr, i64 }
%struct.IrInst_PtrElem = type { ptr, ptr, ptr, i64, ptr, ptr, ptr, i64 }
%struct.IrInst_IrCast = type { ptr, ptr, ptr, i64, ptr, ptr, ptr, ptr, ptr }
%struct.IrInst_IrCastU = type { ptr, ptr, ptr, i64, ptr, ptr, ptr, ptr, ptr }
%struct.IrInst_Retain = type { ptr, ptr, ptr, i64, ptr, ptr }
%struct.IrInst_Release = type { ptr, ptr, ptr, i64, ptr, ptr }
%struct.IrInst_Ret = type { ptr, ptr, ptr, i64, ptr, i1, ptr, ptr }
%struct.IrInst_Br = type { ptr, ptr, ptr, i64, ptr, ptr }
%struct.IrInst_CondBr = type { ptr, ptr, ptr, i64, ptr, ptr, ptr, ptr }
%struct.IrDebugVar = type { ptr, ptr, ptr, ptr, ptr, ptr, i64, i64, i1, ptr }
%struct.Sha256 = type { ptr, ptr, ptr, ptr }
%struct.Lexer = type { ptr, ptr, ptr, ptr, i64, i64, i64, i64, ptr, ptr, ptr, ptr, ptr }
%struct.Chars = type { ptr, ptr, ptr }
%struct.Parser = type { ptr, ptr, ptr, i64, i64, ptr, ptr, ptr, ptr, ptr, i64, i1, i1, ptr, ptr, i64, i64, i64, ptr, ptr, ptr, ptr, ptr }
%struct.Punctuation = type { ptr, ptr, ptr, ptr }
%struct.ExprParser = type { ptr, ptr, ptr, ptr, ptr, i1, ptr }
%struct.PrecedenceLevel = type { ptr, ptr, ptr, ptr }
%struct.InfixSignature = type { ptr, ptr, ptr, i64, i64, ptr, ptr, ptr }
%struct.TemplateStringExpander = type { ptr, ptr, ptr, i64, i64, i1, ptr }
%struct.TemplateEscapes = type { ptr, ptr, ptr }
%struct.InfixRegistry = type { ptr, ptr, ptr, ptr, i1, ptr, ptr }
%struct.ToolchainConfig = type { ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr }
%struct.AppConfig = type { ptr, ptr, ptr, ptr, ptr, ptr, ptr }
%struct.Path = type { ptr, ptr, ptr }
%struct.InstanceImportSynthesizer = type { ptr, ptr, ptr, ptr, ptr }
%struct.Pass2BodyParser = type { ptr, ptr, ptr, ptr }
%struct.SpecObjPlugin = type { ptr, ptr, ptr }
%struct.EnumDesugar = type { ptr, ptr, ptr }
%struct.CompilationReport = type { ptr, ptr, i1, i1, ptr, i1, i64, ptr, i64, i64, ptr, ptr, ptr, i64, i64, i1, i1, i1, ptr, ptr, ptr, ptr, ptr }
%struct.DateTime = type { ptr, ptr, i64, i64, i64, i64, i64, i64, i64, i64, i64, i64, i64, ptr, ptr }
%struct.Time = type { ptr, ptr, ptr, ptr, ptr }
%struct.Parallel = type { ptr, ptr, ptr, ptr, ptr, ptr }
%struct.TimeAbi = type { ptr, ptr }
%struct.LinuxTimeAbi = type { ptr, ptr, ptr, ptr }
%struct.LibCTime = type { ptr, ptr, ptr }
%struct.TimeMath = type { ptr, ptr, ptr, ptr }
%struct.MacOsTimeAbi = type { ptr, ptr, ptr, ptr }
%struct.DarwinTime = type { ptr, ptr, ptr }
%struct.WindowsTimeAbi = type { ptr, ptr, ptr, ptr }
%struct.Win32Time = type { ptr, ptr, ptr }
%struct.Input = type { ptr, ptr, ptr, ptr }
%struct.InputHandler = type { ptr, ptr }
%struct.SpinLock = type { ptr, ptr, i64, ptr, ptr, ptr, ptr }
%struct.Stderr = type { ptr, ptr, ptr, ptr }
%struct.OsLinkFlags = type { ptr, ptr, ptr, ptr, i1 }
%struct.OsDispatch = type { ptr, ptr, ptr, ptr }
%struct.RuntimePrelude = type { ptr, ptr, ptr, ptr, ptr, ptr }
%struct.LibCacheSlice = type { ptr, ptr, ptr, ptr, ptr, ptr, ptr, i64, i64, i64, i64, i64, i64, i64, i64, i64, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr }
%struct.IrBinaryCodec = type { ptr, ptr, ptr, i64, ptr, i64, i64, ptr }
%struct.OptimizerPipeline = type { ptr, ptr, ptr, ptr, ptr }
%struct.PluginOrder = type { ptr, ptr, ptr }
%struct.SpecOptimizer = type { ptr, ptr, ptr }
%struct.ConstantFoldPass = type { ptr, ptr, ptr, i1 }
%struct.RuntimeSymbols = type { ptr, ptr, ptr }
%struct.ConstFieldPass = type { ptr, ptr, ptr }
%struct.ConstVal = type { ptr, ptr, ptr, i64, ptr }
%struct.ConstVal_CInt = type { ptr, ptr, ptr, i64, ptr, i64 }
%struct.ConstVal_CBool = type { ptr, ptr, ptr, i64, ptr, i1 }
%struct.ConstVal_CFloat = type { ptr, ptr, ptr, i64, ptr, ptr }
%struct.ConstVal_CFloat32 = type { ptr, ptr, ptr, i64, ptr, ptr }
%struct.ConstVal_CStr = type { ptr, ptr, ptr, i64, ptr, i64 }
%struct.ConstVal_CNull = type { ptr, ptr, ptr, i64, ptr }
%struct.ConstVal_Poison = type { ptr, ptr, ptr, i64, ptr }
%struct.ClosureSpecPass = type { ptr, ptr, ptr }
%struct.ArcPeepholePass = type { ptr, ptr, ptr }
%struct.ArcBorrowPass = type { ptr, ptr, ptr, i64, ptr, ptr }
%struct.VtableFamily = type { ptr, ptr, ptr, ptr, ptr, ptr, i1, ptr, ptr }
%struct.PoolElisionPass = type { ptr, ptr, ptr, i64, ptr, ptr }
%struct.IrInlinePass = type { ptr, ptr, ptr, i64 }
%struct.WrapperUnwrapPass = type { ptr, ptr, ptr }
%struct.ConcatFusionPass = type { ptr, ptr, ptr }
%struct.AllocaPromoPass = type { ptr, ptr, ptr, i1 }
%struct.InlineHintPass = type { ptr, ptr, ptr }
%struct.DevirtPass = type { ptr, ptr, ptr }
%struct.IrBuilder = type { ptr, ptr, ptr, i64, i64, i64, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, i64, i64, ptr, ptr, i1, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, i1, ptr, ptr, ptr, i1, i1, ptr, ptr, ptr, ptr, ptr, i1, ptr, ptr, ptr, ptr, ptr, ptr, i1, ptr, ptr, ptr, ptr, i1, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, i64, i1, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, i1, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr }
%struct.CallLowerer = type { ptr, ptr, ptr }
%struct.CallLowererRegistry = type { ptr, ptr, ptr }
%struct.ControlFlowCallLowerer = type { ptr, ptr, ptr, ptr }
%struct.IrStmtLowerer = type { ptr, ptr, ptr, ptr, ptr }
%struct.PathFieldTarget = type { ptr, ptr, ptr, ptr, i64, ptr }
%struct.LoopCallLowererHelper = type { ptr, ptr, ptr, ptr, ptr }
%struct.InlineScopeSnapshot = type { ptr, ptr, i1, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr }
%struct.SysinternalCallLowerer = type { ptr, ptr, ptr }
%struct.MemCallLowerer = type { ptr, ptr, ptr }
%struct.DynLibCallLowerer = type { ptr, ptr, ptr }
%struct.IntrospectionCallLowerer = type { ptr, ptr, ptr }
%struct.MathCallLowerer = type { ptr, ptr, ptr }
%struct.SimdCallLowerer = type { ptr, ptr, ptr }
%struct.MatchCallLowerer = type { ptr, ptr, ptr, ptr }
%struct.ArrayCallLowerer = type { ptr, ptr, ptr, ptr }
%struct.ByteCallLowerer = type { ptr, ptr, ptr }
%struct.MapCallLowerer = type { ptr, ptr, ptr }
%struct.GenericSpecializer = type { ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr }
%struct.GenericAstTransformer = type { ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr }
%struct.IrFnState = type { ptr, ptr, ptr, ptr, i1, i64, i64, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, i1, ptr, ptr, ptr, i1, i1, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr }
%struct.IrReachabilityAnalyzer = type { ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr }
%struct.IrClassHelperBuilder = type { ptr, ptr, ptr, ptr, ptr }
%struct.IrHeldAndLazyBuilder = type { ptr, ptr, ptr, ptr, ptr }
%struct.Sort = type { ptr, ptr, ptr }
%struct.IrStaticAnalysis = type { ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, i64, ptr, ptr }
%struct.UnwindCallEdge = type { ptr, ptr, ptr, i64, ptr }
%struct.UnwindCallEdge_Direct = type { ptr, ptr, ptr, i64, ptr, ptr }
%struct.UnwindCallEdge_Dynamic = type { ptr, ptr, ptr, i64, ptr, ptr }
%struct.UnwindCallEdge_Closure = type { ptr, ptr, ptr, i64, ptr, ptr }
%struct.UnwindCallEdge_Seed = type { ptr, ptr, ptr, i64, ptr }
%struct.IrExprLowerer = type { ptr, ptr, ptr, ptr, ptr }
%struct.IrClosureAndCallLowerer = type { ptr, ptr, ptr, ptr, ptr, ptr, ptr }
%struct.LlvmRuntimePrelude = type { ptr, ptr, ptr }
%struct.LlvmEmitter = type { ptr, ptr, i1, ptr, ptr, ptr }
%struct.LlvmStructLayout = type { ptr, ptr, ptr, ptr, ptr, ptr }
%struct.LlvmInstEmitter = type { ptr, ptr, i1, ptr, ptr, ptr, ptr, ptr, ptr, i64, i64, i64, i64, ptr }
%struct.Map__String__Any = type { ptr, ptr, i64, i64, i64, i64, i64, i64, i1, ptr, ptr }
%struct.Array__String = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.SpecError__String = type { ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr }
%struct.Array__Boolean = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.Map__Any__Any = type { ptr, ptr, i64, i64, i64, i64, i64, i64, i1, ptr, ptr }
%struct.Array__Array__String = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.Array__Any = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.Array__Int = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.List__Byte = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.Map__Int__Int = type { ptr, ptr, i64, i64, i64, i64, i64, i64, i1, ptr, ptr }
%struct.Map__Int__String = type { ptr, ptr, i64, i64, i64, i64, i64, i64, i1, ptr, ptr }
%struct.Map__String__Int = type { ptr, ptr, i64, i64, i64, i64, i64, i64, i1, ptr, ptr }
%struct.Result__Array__String__FileError = type { ptr, ptr, ptr, i64, ptr }
%struct.Result__Array__String__FileError_Ok = type { ptr, ptr, ptr, i64, ptr, ptr }
%struct.Result__Array__String__FileError_Err = type { ptr, ptr, ptr, i64, ptr, ptr }
%struct.base_core_Result__Array__String__FileError_Err = type { ptr, ptr, ptr, i64, ptr, ptr }
%struct.base_core_Result__Array__String__FileError_Ok = type { ptr, ptr, ptr, i64, ptr, ptr }
%struct.SpecError__FileError = type { ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr }
%struct.List__FileError = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.Map__String__String = type { ptr, ptr, i64, i64, i64, i64, i64, i64, i1, ptr, ptr }
%struct.List__String = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.List__LibCacheSlice = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.Map__String__Boolean = type { ptr, ptr, i64, i64, i64, i64, i64, i64, i1, ptr, ptr }
%struct.Map__String__IrModule = type { ptr, ptr, i64, i64, i64, i64, i64, i64, i1, ptr, ptr }
%struct.List__ClassInfo = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.List__Member = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.List__Parameter = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.List__TypeError = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.List__IrFunction = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.List__IrStruct = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.List__Error = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.Task__Int = type { ptr, ptr, ptr, i64, ptr, ptr }
%struct.List__Task__Int = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.Result__String__FileError = type { ptr, ptr, ptr, i64, ptr }
%struct.Result__String__FileError_Ok = type { ptr, ptr, ptr, i64, ptr, ptr }
%struct.Result__String__FileError_Err = type { ptr, ptr, ptr, i64, ptr, ptr }
%struct.base_core_Result__String__FileError_Err = type { ptr, ptr, ptr, i64, ptr, ptr }
%struct.base_core_Result__String__FileError_Ok = type { ptr, ptr, ptr, i64, ptr, ptr }
%struct.Map__String__List__ClassInfo = type { ptr, ptr, i64, i64, i64, i64, i64, i64, i1, ptr, ptr }
%struct.List__CliOption = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.List__LintOverride = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.List__LintTarget_Member = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.SpecError__JsonError = type { ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr }
%struct.Result__Array__JsonError = type { ptr, ptr, ptr, i64, ptr }
%struct.Result__Array__JsonError_Ok = type { ptr, ptr, ptr, i64, ptr, ptr }
%struct.Result__Array__JsonError_Err = type { ptr, ptr, ptr, i64, ptr, ptr }
%struct.base_core_Result__Array__JsonError_Err = type { ptr, ptr, ptr, i64, ptr, ptr }
%struct.base_core_Result__Array__JsonError_Ok = type { ptr, ptr, ptr, i64, ptr, ptr }
%struct.Result__Map__String__Any__JsonError = type { ptr, ptr, ptr, i64, ptr }
%struct.Result__Map__String__Any__JsonError_Ok = type { ptr, ptr, ptr, i64, ptr, ptr }
%struct.Result__Map__String__Any__JsonError_Err = type { ptr, ptr, ptr, i64, ptr, ptr }
%struct.base_core_Result__Map__String__Any__JsonError_Err = type { ptr, ptr, ptr, i64, ptr, ptr }
%struct.base_core_Result__Map__String__Any__JsonError_Ok = type { ptr, ptr, ptr, i64, ptr, ptr }
%struct.List__JsonError = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.List__LintTarget = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.List__LintRuleId = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.Task__Result__String__FileError = type { ptr, ptr, ptr, ptr, ptr, ptr }
%struct.Result__Int__FileError = type { ptr, ptr, ptr, i64, ptr }
%struct.Result__Int__FileError_Ok = type { ptr, ptr, ptr, i64, ptr, i64 }
%struct.Result__Int__FileError_Err = type { ptr, ptr, ptr, i64, ptr, ptr }
%struct.base_core_Result__Int__FileError_Err = type { ptr, ptr, ptr, i64, ptr, ptr }
%struct.base_core_Result__Int__FileError_Ok = type { ptr, ptr, ptr, i64, ptr, i64 }
%struct.Task__Result__Int__FileError = type { ptr, ptr, ptr, ptr, ptr, ptr }
%struct.Result__Boolean__FileError = type { ptr, ptr, ptr, i64, ptr }
%struct.Result__Boolean__FileError_Ok = type { ptr, ptr, ptr, i64, ptr, i1 }
%struct.Result__Boolean__FileError_Err = type { ptr, ptr, ptr, i64, ptr, ptr }
%struct.base_core_Result__Boolean__FileError_Err = type { ptr, ptr, ptr, i64, ptr, ptr }
%struct.base_core_Result__Boolean__FileError_Ok = type { ptr, ptr, ptr, i64, ptr, i1 }
%struct.Array__Task = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.Array__ThreadControl = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.Array__SpecError = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.List__ThreadPriority = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.Array__StackFrame = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.List__ErrorCode = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.List__Primitive = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.List__TypeKind = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.List__MemberKind = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.List__Type = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.List__SemType = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.List__NamedArg = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.List__Expression = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.List__Statement = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.List__Token = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.List__Keyword = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.List__Operator = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.List__TokenKind = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.Map__String__SemType = type { ptr, ptr, i64, i64, i64, i64, i64, i64, i1, ptr, ptr }
%struct.SpecError__BinaryError = type { ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr }
%struct.Result__Int__BinaryError = type { ptr, ptr, ptr, i64, ptr }
%struct.Result__Int__BinaryError_Ok = type { ptr, ptr, ptr, i64, ptr, i64 }
%struct.Result__Int__BinaryError_Err = type { ptr, ptr, ptr, i64, ptr, ptr }
%struct.base_core_Result__Int__BinaryError_Err = type { ptr, ptr, ptr, i64, ptr, ptr }
%struct.base_core_Result__Int__BinaryError_Ok = type { ptr, ptr, ptr, i64, ptr, i64 }
%struct.Result__Boolean__BinaryError = type { ptr, ptr, ptr, i64, ptr }
%struct.Result__Boolean__BinaryError_Ok = type { ptr, ptr, ptr, i64, ptr, i1 }
%struct.Result__Boolean__BinaryError_Err = type { ptr, ptr, ptr, i64, ptr, ptr }
%struct.base_core_Result__Boolean__BinaryError_Err = type { ptr, ptr, ptr, i64, ptr, ptr }
%struct.base_core_Result__Boolean__BinaryError_Ok = type { ptr, ptr, ptr, i64, ptr, i1 }
%struct.Result__Float__BinaryError = type { ptr, ptr, ptr, i64, ptr }
%struct.Result__Float__BinaryError_Ok = type { ptr, ptr, ptr, i64, ptr, double }
%struct.Result__Float__BinaryError_Err = type { ptr, ptr, ptr, i64, ptr, ptr }
%struct.base_core_Result__Float__BinaryError_Err = type { ptr, ptr, ptr, i64, ptr, ptr }
%struct.base_core_Result__Float__BinaryError_Ok = type { ptr, ptr, ptr, i64, ptr, double }
%struct.Result__String__BinaryError = type { ptr, ptr, ptr, i64, ptr }
%struct.Result__String__BinaryError_Ok = type { ptr, ptr, ptr, i64, ptr, ptr }
%struct.Result__String__BinaryError_Err = type { ptr, ptr, ptr, i64, ptr, ptr }
%struct.base_core_Result__String__BinaryError_Err = type { ptr, ptr, ptr, i64, ptr, ptr }
%struct.base_core_Result__String__BinaryError_Ok = type { ptr, ptr, ptr, i64, ptr, ptr }
%struct.Result__Array__Any__BinaryError = type { ptr, ptr, ptr, i64, ptr }
%struct.Result__Array__Any__BinaryError_Ok = type { ptr, ptr, ptr, i64, ptr, ptr }
%struct.Result__Array__Any__BinaryError_Err = type { ptr, ptr, ptr, i64, ptr, ptr }
%struct.base_core_Result__Array__Any__BinaryError_Err = type { ptr, ptr, ptr, i64, ptr, ptr }
%struct.base_core_Result__Array__Any__BinaryError_Ok = type { ptr, ptr, ptr, i64, ptr, ptr }
%struct.Result__Map__Any__Any__BinaryError = type { ptr, ptr, ptr, i64, ptr }
%struct.Result__Map__Any__Any__BinaryError_Ok = type { ptr, ptr, ptr, i64, ptr, ptr }
%struct.Result__Map__Any__Any__BinaryError_Err = type { ptr, ptr, ptr, i64, ptr, ptr }
%struct.base_core_Result__Map__Any__Any__BinaryError_Err = type { ptr, ptr, ptr, i64, ptr, ptr }
%struct.base_core_Result__Map__Any__Any__BinaryError_Ok = type { ptr, ptr, ptr, i64, ptr, ptr }
%struct.Result__Any__BinaryError = type { ptr, ptr, ptr, i64, ptr }
%struct.Result__Any__BinaryError_Ok = type { ptr, ptr, ptr, i64, ptr, ptr, i1 }
%struct.Result__Any__BinaryError_Err = type { ptr, ptr, ptr, i64, ptr, ptr }
%struct.base_core_Result__Any__BinaryError_Err = type { ptr, ptr, ptr, i64, ptr, ptr }
%struct.base_core_Result__Any__BinaryError_Ok = type { ptr, ptr, ptr, i64, ptr, ptr, i1 }
%struct.List__BinaryError = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.Map__String__Function = type { ptr, ptr, i64, i64, i64, i64, i64, i64, i1, ptr, ptr }
%struct.Map__String__Array__String = type { ptr, ptr, i64, i64, i64, i64, i64, i64, i1, ptr, ptr }
%struct.Map__String__ClassInfo = type { ptr, ptr, i64, i64, i64, i64, i64, i64, i1, ptr, ptr }
%struct.Array__ClassInfo = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.Map__String__Array__ClassInfo = type { ptr, ptr, i64, i64, i64, i64, i64, i64, i1, ptr, ptr }
%struct.Map__Int__List__TypeError = type { ptr, ptr, i64, i64, i64, i64, i64, i64, i1, ptr, ptr }
%struct.List__Int = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.List__List__Int = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.Task__TypeChecker = type { ptr, ptr, ptr, ptr, ptr, ptr }
%struct.List__Task__TypeChecker = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.List__ContractMethod = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.List__MetadataField = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.List__ICompilerPlugin = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.List__IrType = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.Map__String__IrStruct = type { ptr, ptr, i64, i64, i64, i64, i64, i64, i1, ptr, ptr }
%struct.List__Boolean = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.List__IrParam = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.List__IrBlock = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.List__IrDebugVar = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.List__IrInst = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.Array__UInt32 = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.List__UInt32 = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.List__InfixSignature = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.List__Punctuation = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.List__PrecedenceLevel = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.Map__String__List__InfixSignature = type { ptr, ptr, i64, i64, i64, i64, i64, i64, i1, ptr, ptr }
%struct.Map__String__List__String = type { ptr, ptr, i64, i64, i64, i64, i64, i64, i1, ptr, ptr }
%struct.Map__Int__List__String = type { ptr, ptr, i64, i64, i64, i64, i64, i64, i1, ptr, ptr }
%struct.Task__Pass2BodyParser = type { ptr, ptr, ptr, ptr, ptr, ptr }
%struct.List__Task__Pass2BodyParser = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.Task__Any = type { ptr, ptr, ptr, ptr, ptr, ptr, i1 }
%struct.Array__Task__Int = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.List__Str = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.List__SpecOptimizer = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.Map__String__ConstVal = type { ptr, ptr, i64, i64, i64, i64, i64, i64, i1, ptr, ptr }
%struct.Map__String__IrFunction = type { ptr, ptr, i64, i64, i64, i64, i64, i64, i1, ptr, ptr }
%struct.Task__List__String = type { ptr, ptr, ptr, ptr, ptr, ptr }
%struct.List__Task__List__String = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.Map__String__Map__String__String = type { ptr, ptr, i64, i64, i64, i64, i64, i64, i1, ptr, ptr }
%struct.Array__IrStruct = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.Map__String__Array__IrStruct = type { ptr, ptr, i64, i64, i64, i64, i64, i64, i1, ptr, ptr }
%struct.Map__String__IrType = type { ptr, ptr, i64, i64, i64, i64, i64, i64, i1, ptr, ptr }
%struct.Map__String__List__IrType = type { ptr, ptr, i64, i64, i64, i64, i64, i64, i1, ptr, ptr }
%struct.Map__String__List__Int = type { ptr, ptr, i64, i64, i64, i64, i64, i64, i1, ptr, ptr }
%struct.Map__Int__Boolean = type { ptr, ptr, i64, i64, i64, i64, i64, i64, i1, ptr, ptr }
%struct.Map__String__Expression = type { ptr, ptr, i64, i64, i64, i64, i64, i64, i1, ptr, ptr }
%struct.List__CallLowerer = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.Map__String__List__Type = type { ptr, ptr, i64, i64, i64, i64, i64, i64, i1, ptr, ptr }
%struct.Map__String__List__Parameter = type { ptr, ptr, i64, i64, i64, i64, i64, i64, i1, ptr, ptr }
%struct.Map__String__Type = type { ptr, ptr, i64, i64, i64, i64, i64, i64, i1, ptr, ptr }
%struct.List__List__Type = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.Map__String__Member = type { ptr, ptr, i64, i64, i64, i64, i64, i64, i1, ptr, ptr }
%struct.Array__Float = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.List__UnwindCallEdge = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.Task__String = type { ptr, ptr, ptr, ptr, ptr, ptr }
%struct.List__Task__String = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.Map__String__IrDebugVar = type { ptr, ptr, i64, i64, i64, i64, i64, i64, i1, ptr, ptr }
%struct.Array__SpecError__String = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.Array__SpecError__FileError = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.Array__SpecError__JsonError = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.Array__SpecError__BinaryError = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.List__Any = type { ptr, ptr, i64, i64, i64, i64, i1, ptr }
%struct.__env_1 = type { ptr, ptr, ptr, ptr }
%struct.__env_6 = type { ptr, ptr, ptr, ptr }
%struct.__env_7 = type { ptr, ptr, ptr }
%struct.__env_8 = type { ptr, ptr, ptr }
%struct.__env_9 = type { ptr, ptr, ptr }
%struct.__env_10 = type { ptr, ptr, ptr, ptr, ptr, ptr, ptr }
%struct.__env_11 = type { ptr, ptr, ptr }
%struct.__env_12 = type { ptr, ptr, ptr }
%struct.__env_13 = type { ptr, ptr, ptr, ptr }
%struct.__env_14 = type { ptr, ptr, ptr }
%struct.__env_15 = type { ptr, ptr, ptr, ptr }
%struct.__env_16 = type { ptr, ptr, ptr, ptr, ptr }
%struct.__env_17 = type { ptr, ptr, ptr, ptr, ptr, ptr }
%struct.__env_18 = type { ptr, ptr, ptr, ptr, ptr, ptr }
%struct.__env_19 = type { ptr, ptr, ptr, ptr }
%struct.__env_20 = type { ptr, ptr, ptr }
%struct.__env_21 = type { ptr, ptr, ptr }
%struct.__env_22 = type { ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr }
%struct.__env_24 = type { ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr }
%struct.__env_26 = type { ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr }
%struct.__env_28 = type { ptr, ptr, ptr }
%struct.__env_29 = type { ptr, ptr, ptr, ptr, ptr }
%struct.__env_31 = type { ptr, ptr, ptr, ptr }
%struct.__env_32 = type { ptr, ptr, ptr }
%struct.__env_33 = type { ptr, ptr, ptr, ptr, ptr, ptr }
%struct.__env_34 = type { ptr, ptr, ptr, ptr, ptr }
%struct.__env_35 = type { ptr, ptr, ptr }
%struct.__env_36 = type { ptr, ptr, ptr, ptr, ptr, ptr }
%struct.__env_37 = type { ptr, ptr, ptr, ptr, ptr }
%struct.__env_38 = type { ptr, ptr, ptr, ptr, ptr }
%struct.__env_39 = type { ptr, ptr, ptr, ptr, ptr }
%struct.__env_40 = type { ptr, ptr, ptr, ptr, ptr }
%struct.__env_41 = type { ptr, ptr, ptr, ptr, ptr }
%struct.__env_42 = type { ptr, ptr, ptr }
%struct.__env_43 = type { ptr, ptr, ptr, ptr, ptr, ptr }
%struct.__env_44 = type { ptr, ptr, ptr }
%struct.__env_45 = type { ptr, ptr, ptr }
%struct.__env_46 = type { ptr, ptr, ptr }
%struct.__env_47 = type { ptr, ptr, ptr, ptr }
%struct.__env_48 = type { ptr, ptr, ptr, ptr }
%struct.__env_49 = type { ptr, ptr, ptr, ptr }
%struct.__env_50 = type { ptr, ptr, ptr }
%struct.__env_51 = type { ptr, ptr, ptr, ptr }
%struct.__env_52 = type { ptr, ptr, ptr, ptr }
%struct.__env_53 = type { ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr }
%struct.__env_54 = type { ptr, ptr, ptr, ptr, ptr, ptr }
%struct.__env_55 = type { ptr, ptr, ptr }
%struct.__env_56 = type { ptr, ptr, ptr }
%struct.__env_57 = type { ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr }
%struct.__env_58 = type { ptr, ptr, ptr, ptr, ptr }
%struct.__env_59 = type { ptr, ptr, ptr, ptr }
%struct.__env_60 = type { ptr, ptr, ptr }
%struct.__env_61 = type { ptr, ptr, ptr, ptr }
%struct.__env_62 = type { ptr, ptr, ptr, ptr, ptr }
%struct.__env_63 = type { ptr, ptr, ptr, ptr, ptr }
%struct.__env_64 = type { ptr, ptr, ptr, ptr, ptr }
%struct.__env_65 = type { ptr, ptr, ptr, ptr, ptr }
%struct.__env_66 = type { ptr, ptr, ptr, ptr, ptr }
%struct.__env_67 = type { ptr, ptr, ptr, ptr, ptr }
%struct.__env_68 = type { ptr, ptr, ptr, ptr, ptr }
%struct.__env_69 = type { ptr, ptr, ptr, ptr, ptr, ptr }
%struct.__env_70 = type { ptr, ptr, ptr, ptr }
%struct.__env_71 = type { ptr, ptr, ptr, ptr, ptr, ptr }
%struct.__env_72 = type { ptr, ptr, ptr, ptr, ptr }
%struct.__env_73 = type { ptr, ptr, ptr }
%struct.__env_74 = type { ptr, ptr, ptr }
%struct.__env_75 = type { ptr, ptr, ptr, ptr }
%struct.__env_76 = type { ptr, ptr, ptr }
%struct.__env_77 = type { ptr, ptr, ptr, ptr, ptr }
%struct.__env_78 = type { ptr, ptr, ptr, ptr }
%struct.__env_79 = type { ptr, ptr, ptr, ptr, ptr }
%struct.__env_80 = type { ptr, ptr, ptr, ptr, ptr }
%struct.__env_81 = type { ptr, ptr, ptr, ptr }
%struct.__env_82 = type { ptr, ptr, ptr, ptr, ptr, ptr }
%struct.__env_83 = type { ptr, ptr, ptr, ptr, ptr }
%struct.__env_84 = type { ptr, ptr, ptr, ptr }
%struct.__env_85 = type { ptr, ptr, ptr, ptr, ptr, ptr }
%struct.__env_86 = type { ptr, ptr, ptr, ptr }
%struct.__env_87 = type { ptr, ptr, ptr, ptr }
%struct.__env_88 = type { ptr, ptr, ptr, ptr, ptr }
%struct.__env_89 = type { ptr, ptr, ptr }
%struct.__env_90 = type { ptr, ptr, ptr }
%struct.__env_91 = type { ptr, ptr, ptr, ptr, ptr, ptr }
%struct.__env_92 = type { ptr, ptr, ptr, ptr, ptr }
%struct.__env_93 = type { ptr, ptr, ptr, ptr }
%struct.__env_94 = type { ptr, ptr, ptr, ptr, ptr, ptr, ptr }
%struct.__env_95 = type { ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr }
%struct.__env_96 = type { ptr, ptr, ptr, ptr, ptr, ptr, ptr }
%struct.__env_97 = type { ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr }
%struct.__env_98 = type { ptr, ptr, ptr, ptr, ptr, ptr, ptr }
%struct.__env_99 = type { ptr, ptr, ptr, ptr, ptr, ptr, ptr }
%struct.__env_100 = type { ptr, ptr, ptr, ptr, ptr, ptr, ptr }
%struct.__env_101 = type { ptr, ptr, ptr, ptr, ptr, ptr, ptr }
%struct.__env_102 = type { ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr }
%struct.__env_103 = type { ptr, ptr, ptr, ptr, ptr, ptr }
%struct.__env_104 = type { ptr, ptr, ptr, ptr, ptr }
%struct.__env_105 = type { ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr }
%struct.__env_106 = type { ptr, ptr, ptr, ptr, ptr, ptr }
%struct.__env_107 = type { ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr }
%struct.__env_108 = type { ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr }
%struct.__env_109 = type { ptr, ptr, ptr, ptr, ptr, ptr, ptr }
%struct.__env_110 = type { ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr }
%struct.__env_111 = type { ptr, ptr, ptr, ptr, ptr, ptr }
%struct.__env_112 = type { ptr, ptr, ptr, ptr, ptr, ptr, ptr }
%struct.__env_113 = type { ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr }
%struct.__env_114 = type { ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr }
%struct.__env_115 = type { ptr, ptr, ptr, ptr }
%struct.__env_116 = type { ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr, ptr }
%struct.__env_117 = type { ptr, ptr, ptr, ptr, ptr, ptr }
%struct.__env_118 = type { ptr, ptr, ptr }
%struct.__env_121 = type { ptr, ptr, ptr }
%struct.__env_122 = type { ptr, ptr, ptr }
%struct.__env_123 = type { ptr, ptr, ptr }
%struct.__env_124 = type { ptr, ptr, ptr }
%struct.__env_127 = type { ptr, ptr, ptr }
%struct.__env_128 = type { ptr, ptr, ptr }
%struct.__env_129 = type { ptr, ptr, ptr }
%struct.__env_130 = type { ptr, ptr, ptr }
%struct.__env_133 = type { ptr, ptr, ptr }
%struct.__env_136 = type { ptr, ptr, ptr }
%struct.__env_137 = type { ptr, ptr, ptr }
%struct.__env_138 = type { ptr, ptr, ptr }
%struct.__env_139 = type { ptr, ptr, ptr }
%struct.__env_140 = type { ptr, ptr, ptr }
%struct.__env_141 = type { ptr, ptr, ptr }
%struct.__env_142 = type { ptr, ptr, ptr }
%struct.__env_143 = type { ptr, ptr, ptr }
%struct.__env_144 = type { ptr, ptr, ptr }
%struct.__env_145 = type { ptr, ptr, ptr }
%struct.__env_146 = type { ptr, ptr, ptr }
%struct.__env_147 = type { ptr, ptr, ptr }
%struct.__env_148 = type { ptr, ptr, ptr }
%struct.__env_149 = type { ptr, ptr, ptr }
%struct.__env_150 = type { ptr, ptr, ptr }
%struct.__env_151 = type { ptr, ptr, ptr }
%struct.__env_152 = type { ptr, ptr, ptr }
%struct.__env_153 = type { ptr, ptr, ptr }
%struct.__env_154 = type { ptr, ptr, ptr }
%struct.__env_155 = type { ptr, ptr, ptr }
%struct.__env_156 = type { ptr, ptr, ptr }
%struct.__env_157 = type { ptr, ptr, ptr }
@spec_class_registry = external dso_local constant i8
@spec_held_registry = external dso_local constant i8
@__spec_rtti_pairs = external dso_local constant i8
declare i32 @spec_class_registry_count()

declare i64 @Pool_poolFrame(ptr %self)
declare void @Pool_poolReleaseTo(ptr %self, i64 %p_mark)
declare void @Pool_releaseToTransferring(ptr %self, i64 %p_mark, i64 %p_keepAddr)
declare void @Pool_unclaimAddr(ptr %self, i64 %p_objAddr)
declare i64 @Pool_claimPool(ptr %self, i64 %p_objAddr)
declare void @Pool_threadCleanup(ptr %self)
declare i64 @Arc_allocObj(ptr %self, i64 %p_size, i64 %p_destroyFn)
declare i64 @Arc_allocObjAcyclic(ptr %self, i64 %p_size, i64 %p_destroyFn)
declare void @Arc_visitByDestroy(ptr %self, i64 %p_destroyFn, i64 %p_envAddr, i64 %p_cbAddr)
declare void @Arc_onVisitEdge(ptr %self, i64 %p_childAddr)
declare i64 @Heap_allocMem(ptr %self, i64 %p_bytes)
declare void @Heap_freeMem(ptr %self, i64 %p_ptr)
declare i64 @Heap_reallocMem(ptr %self, i64 %p_ptr, i64 %p_bytes)
declare void @Buf_bufAppendBuf(ptr %self, ptr %p_dst, ptr %p_src)
declare i64 @Intern_internCstr(ptr %self, i64 %p_cstrAddr, i64 %p_stateAddr)
declare void @Cleanup_threadCleanup(ptr %self)
define i64 @LinuxTimeAbi_epochNs(ptr %self) alwaysinline {
entry:
  %t3 = add i64 0, 16
  %t4 = call i64 @__spec_mem_alloc(i64 %t3)
  %t6 = add i32 0, 0
  %var_out_7 = alloca i64
  %t8 = add i64 0, 0
  store i64 %t8, ptr %var_out_7
  %t10 = sext i32 %t6 to i64
  %t11 = add i64 0, 0
  %t12 = icmp eq i64 %t10, %t11
  br i1 %t12, label %if_then_1, label %if_end_3
if_then_1:
  %t14 = add i64 0, 0
  call void @__spec_mem_check_ptr(i64 %t4)
  %t15 = call i64 @__spec_mem_load_i64(i64 %t4, i64 %t14)
  %t16 = add i64 0, 1000000000
  %t17 = mul i64 %t15, %t16
  %t19 = add i64 0, 8
  call void @__spec_mem_check_ptr(i64 %t4)
  %t20 = call i64 @__spec_mem_load_i64(i64 %t4, i64 %t19)
  %t21 = add i64 %t17, %t20
  store i64 %t21, ptr %var_out_7
  br label %if_end_3
if_end_3:
  call void @__spec_mem_free(i64 %t4)
  %t23 = load i64, ptr %var_out_7
  ret i64 %t23
}

define i64 @LinuxTimeAbi_localOffsetSec(ptr %self, i64 %p_epochSec) {
entry:
  %__inl_8316_var_yr_1 = alloca i64
  %__inl_8316_slot_d = alloca i64
  %__inl_8316_slot_m = alloca i64
  %__inl_8316_var_era_9 = alloca i64
  %__inl_8316_if_res_10 = alloca i64
  %__inl_8316_var_yoe_21 = alloca i64
  %__inl_8316_if_res_29 = alloca i64
  %__inl_8316_res = alloca i64
  %__inl_8315_var_yr_1 = alloca i64
  %__inl_8315_slot_d = alloca i64
  %__inl_8315_slot_m = alloca i64
  %__inl_8315_var_era_9 = alloca i64
  %__inl_8315_if_res_10 = alloca i64
  %__inl_8315_var_yoe_21 = alloca i64
  %__inl_8315_if_res_29 = alloca i64
  %__inl_8315_res = alloca i64
  %__inl_8314_var_lDays_7 = alloca i64
  %__inl_8314_var_up_4 = alloca i64
  %__inl_8314_var_lp_1 = alloca i64
  %__inl_8314_res = alloca i64
  %t3 = add i64 0, 8
  %t4 = call i64 @__spec_mem_alloc(i64 %t3)
  %t6 = add i64 0, 64
  %t7 = call i64 @__spec_mem_alloc(i64 %t6)
  %t9 = add i64 0, 64
  %t10 = call i64 @__spec_mem_alloc(i64 %t9)
  %t12 = add i64 0, 0
  call void @__spec_mem_check_ptr(i64 %t4)
  call void @__spec_mem_store_i64(i64 %t4, i64 %t12, i64 %p_epochSec)
  %var_off_18 = alloca i64
  %t19 = add i64 0, 0
  store i64 %t19, ptr %var_off_18
  %t20 = alloca i1
  %t22 = ptrtoint ptr null to i64
  %t23 = add i64 0, 0
  %t24 = icmp ne i64 %t22, %t23
  store i1 %t24, ptr %t20
  br i1 %t24, label %sc_rhs_1, label %sc_end_2
sc_rhs_1:
  %t26 = ptrtoint ptr null to i64
  %t27 = add i64 0, 0
  %t28 = icmp ne i64 %t26, %t27
  store i1 %t28, ptr %t20
  br label %sc_end_2
sc_end_2:
  %t29 = load i1, ptr %t20
  br i1 %t29, label %if_then_3, label %if_end_5
if_then_3:
  %t31 = inttoptr i64 %t7 to ptr
  %t33 = inttoptr i64 %t10 to ptr
  br label %__inl_8314_entry
__inl_8314_entry:
  %__inl_8314_t3 = ptrtoint ptr %t31 to i64
  store i64 %__inl_8314_t3, ptr %__inl_8314_var_lp_1
  %__inl_8314_t6 = ptrtoint ptr %t33 to i64
  store i64 %__inl_8314_t6, ptr %__inl_8314_var_up_4
  %__inl_8314_t8 = load i64, ptr %__inl_8314_var_lp_1
  %__inl_8314_t9 = add i64 0, 20
  call void @__spec_mem_check_ptr(i64 %__inl_8314_t8)
  %__inl_8314_t10 = call i64 @__spec_mem_load_s32(i64 %__inl_8314_t8, i64 %__inl_8314_t9)
  %__inl_8314_t11 = add i64 0, 1900
  %__inl_8314_t12 = add i64 %__inl_8314_t10, %__inl_8314_t11
  %__inl_8314_t13 = load i64, ptr %__inl_8314_var_lp_1
  %__inl_8314_t14 = add i64 0, 16
  call void @__spec_mem_check_ptr(i64 %__inl_8314_t13)
  %__inl_8314_t15 = call i64 @__spec_mem_load_s32(i64 %__inl_8314_t13, i64 %__inl_8314_t14)
  %__inl_8314_t16 = add i64 0, 1
  %__inl_8314_t17 = add i64 %__inl_8314_t15, %__inl_8314_t16
  %__inl_8314_t18 = load i64, ptr %__inl_8314_var_lp_1
  %__inl_8314_t19 = add i64 0, 12
  call void @__spec_mem_check_ptr(i64 %__inl_8314_t18)
  %__inl_8314_t20 = call i64 @__spec_mem_load_s32(i64 %__inl_8314_t18, i64 %__inl_8314_t19)
  br label %__inl_8315_entry
__inl_8315_entry:
  store i64 %__inl_8314_t17, ptr %__inl_8315_slot_m
  store i64 %__inl_8314_t20, ptr %__inl_8315_slot_d
  store i64 %__inl_8314_t12, ptr %__inl_8315_var_yr_1
  %__inl_8315_t3 = load i64, ptr %__inl_8315_slot_m
  %__inl_8315_t4 = add i64 0, 2
  %__inl_8315_t5 = icmp sle i64 %__inl_8315_t3, %__inl_8315_t4
  br i1 %__inl_8315_t5, label %__inl_8315_if_then_1, label %__inl_8315_if_end_3
__inl_8315_if_then_1:
  %__inl_8315_t6 = load i64, ptr %__inl_8315_var_yr_1
  %__inl_8315_t7 = add i64 0, 1
  %__inl_8315_t8 = sub i64 %__inl_8315_t6, %__inl_8315_t7
  store i64 %__inl_8315_t8, ptr %__inl_8315_var_yr_1
  br label %__inl_8315_if_end_3
__inl_8315_if_end_3:
  %__inl_8315_t11 = load i64, ptr %__inl_8315_var_yr_1
  %__inl_8315_t12 = add i64 0, 0
  %__inl_8315_t13 = icmp sge i64 %__inl_8315_t11, %__inl_8315_t12
  br i1 %__inl_8315_t13, label %__inl_8315_if_then_4, label %__inl_8315_if_else_5
__inl_8315_if_then_4:
  %__inl_8315_t14 = load i64, ptr %__inl_8315_var_yr_1
  store i64 %__inl_8315_t14, ptr %__inl_8315_if_res_10
  br label %__inl_8315_if_end_6
__inl_8315_if_else_5:
  %__inl_8315_t15 = load i64, ptr %__inl_8315_var_yr_1
  %__inl_8315_t16 = add i64 0, 399
  %__inl_8315_t17 = sub i64 %__inl_8315_t15, %__inl_8315_t16
  store i64 %__inl_8315_t17, ptr %__inl_8315_if_res_10
  br label %__inl_8315_if_end_6
__inl_8315_if_end_6:
  %__inl_8315_t18 = load i64, ptr %__inl_8315_if_res_10
  %__inl_8315_t19 = add i64 0, 400
  %__inl_8315_t20 = sdiv i64 %__inl_8315_t18, %__inl_8315_t19
  store i64 %__inl_8315_t20, ptr %__inl_8315_var_era_9
  %__inl_8315_t22 = load i64, ptr %__inl_8315_var_yr_1
  %__inl_8315_t23 = load i64, ptr %__inl_8315_var_era_9
  %__inl_8315_t24 = add i64 0, 400
  %__inl_8315_t25 = mul i64 %__inl_8315_t23, %__inl_8315_t24
  %__inl_8315_t26 = sub i64 %__inl_8315_t22, %__inl_8315_t25
  store i64 %__inl_8315_t26, ptr %__inl_8315_var_yoe_21
  %__inl_8315_t28 = load i64, ptr %__inl_8315_slot_m
  %__inl_8315_t30 = load i64, ptr %__inl_8315_slot_m
  %__inl_8315_t31 = add i64 0, 2
  %__inl_8315_t32 = icmp sgt i64 %__inl_8315_t30, %__inl_8315_t31
  br i1 %__inl_8315_t32, label %__inl_8315_if_then_7, label %__inl_8315_if_else_8
__inl_8315_if_then_7:
  %__inl_8315_t33 = add i64 0, 3
  %__inl_8315_t34 = sub i64 0, %__inl_8315_t33
  store i64 %__inl_8315_t34, ptr %__inl_8315_if_res_29
  br label %__inl_8315_if_end_9
__inl_8315_if_else_8:
  %__inl_8315_t35 = add i64 0, 9
  store i64 %__inl_8315_t35, ptr %__inl_8315_if_res_29
  br label %__inl_8315_if_end_9
__inl_8315_if_end_9:
  %__inl_8315_t36 = load i64, ptr %__inl_8315_if_res_29
  %__inl_8315_t37 = add i64 %__inl_8315_t28, %__inl_8315_t36
  %__inl_8315_t39 = add i64 0, 153
  %__inl_8315_t41 = mul i64 %__inl_8315_t39, %__inl_8315_t37
  %__inl_8315_t42 = add i64 0, 2
  %__inl_8315_t43 = add i64 %__inl_8315_t41, %__inl_8315_t42
  %__inl_8315_t44 = add i64 0, 5
  %__inl_8315_t45 = sdiv i64 %__inl_8315_t43, %__inl_8315_t44
  %__inl_8315_t46 = load i64, ptr %__inl_8315_slot_d
  %__inl_8315_t47 = add i64 %__inl_8315_t45, %__inl_8315_t46
  %__inl_8315_t48 = add i64 0, 1
  %__inl_8315_t49 = sub i64 %__inl_8315_t47, %__inl_8315_t48
  %__inl_8315_t51 = load i64, ptr %__inl_8315_var_yoe_21
  %__inl_8315_t52 = add i64 0, 365
  %__inl_8315_t53 = mul i64 %__inl_8315_t51, %__inl_8315_t52
  %__inl_8315_t54 = load i64, ptr %__inl_8315_var_yoe_21
  %__inl_8315_t55 = add i64 0, 4
  %__inl_8315_t56 = sdiv i64 %__inl_8315_t54, %__inl_8315_t55
  %__inl_8315_t57 = add i64 %__inl_8315_t53, %__inl_8315_t56
  %__inl_8315_t58 = load i64, ptr %__inl_8315_var_yoe_21
  %__inl_8315_t59 = add i64 0, 100
  %__inl_8315_t60 = sdiv i64 %__inl_8315_t58, %__inl_8315_t59
  %__inl_8315_t61 = sub i64 %__inl_8315_t57, %__inl_8315_t60
  %__inl_8315_t63 = add i64 %__inl_8315_t61, %__inl_8315_t49
  %__inl_8315_t64 = load i64, ptr %__inl_8315_var_era_9
  %__inl_8315_t65 = add i64 0, 146097
  %__inl_8315_t66 = mul i64 %__inl_8315_t64, %__inl_8315_t65
  %__inl_8315_t68 = add i64 %__inl_8315_t66, %__inl_8315_t63
  %__inl_8315_t69 = add i64 0, 719468
  %__inl_8315_t70 = sub i64 %__inl_8315_t68, %__inl_8315_t69
  store i64 %__inl_8315_t70, ptr %__inl_8315_res
  br label %__inl_8315_cont
__inl_8315_cont:
  %__inl_8314_t21 = load i64, ptr %__inl_8315_res
  store i64 %__inl_8314_t21, ptr %__inl_8314_var_lDays_7
  %__inl_8314_t23 = load i64, ptr %__inl_8314_var_up_4
  %__inl_8314_t24 = add i64 0, 20
  call void @__spec_mem_check_ptr(i64 %__inl_8314_t23)
  %__inl_8314_t25 = call i64 @__spec_mem_load_s32(i64 %__inl_8314_t23, i64 %__inl_8314_t24)
  %__inl_8314_t26 = add i64 0, 1900
  %__inl_8314_t27 = add i64 %__inl_8314_t25, %__inl_8314_t26
  %__inl_8314_t28 = load i64, ptr %__inl_8314_var_up_4
  %__inl_8314_t29 = add i64 0, 16
  call void @__spec_mem_check_ptr(i64 %__inl_8314_t28)
  %__inl_8314_t30 = call i64 @__spec_mem_load_s32(i64 %__inl_8314_t28, i64 %__inl_8314_t29)
  %__inl_8314_t31 = add i64 0, 1
  %__inl_8314_t32 = add i64 %__inl_8314_t30, %__inl_8314_t31
  %__inl_8314_t33 = load i64, ptr %__inl_8314_var_up_4
  %__inl_8314_t34 = add i64 0, 12
  call void @__spec_mem_check_ptr(i64 %__inl_8314_t33)
  %__inl_8314_t35 = call i64 @__spec_mem_load_s32(i64 %__inl_8314_t33, i64 %__inl_8314_t34)
  br label %__inl_8316_entry
__inl_8316_entry:
  store i64 %__inl_8314_t32, ptr %__inl_8316_slot_m
  store i64 %__inl_8314_t35, ptr %__inl_8316_slot_d
  store i64 %__inl_8314_t27, ptr %__inl_8316_var_yr_1
  %__inl_8316_t3 = load i64, ptr %__inl_8316_slot_m
  %__inl_8316_t4 = add i64 0, 2
  %__inl_8316_t5 = icmp sle i64 %__inl_8316_t3, %__inl_8316_t4
  br i1 %__inl_8316_t5, label %__inl_8316_if_then_1, label %__inl_8316_if_end_3
__inl_8316_if_then_1:
  %__inl_8316_t6 = load i64, ptr %__inl_8316_var_yr_1
  %__inl_8316_t7 = add i64 0, 1
  %__inl_8316_t8 = sub i64 %__inl_8316_t6, %__inl_8316_t7
  store i64 %__inl_8316_t8, ptr %__inl_8316_var_yr_1
  br label %__inl_8316_if_end_3
__inl_8316_if_end_3:
  %__inl_8316_t11 = load i64, ptr %__inl_8316_var_yr_1
  %__inl_8316_t12 = add i64 0, 0
  %__inl_8316_t13 = icmp sge i64 %__inl_8316_t11, %__inl_8316_t12
  br i1 %__inl_8316_t13, label %__inl_8316_if_then_4, label %__inl_8316_if_else_5
__inl_8316_if_then_4:
  %__inl_8316_t14 = load i64, ptr %__inl_8316_var_yr_1
  store i64 %__inl_8316_t14, ptr %__inl_8316_if_res_10
  br label %__inl_8316_if_end_6
__inl_8316_if_else_5:
  %__inl_8316_t15 = load i64, ptr %__inl_8316_var_yr_1
  %__inl_8316_t16 = add i64 0, 399
  %__inl_8316_t17 = sub i64 %__inl_8316_t15, %__inl_8316_t16
  store i64 %__inl_8316_t17, ptr %__inl_8316_if_res_10
  br label %__inl_8316_if_end_6
__inl_8316_if_end_6:
  %__inl_8316_t18 = load i64, ptr %__inl_8316_if_res_10
  %__inl_8316_t19 = add i64 0, 400
  %__inl_8316_t20 = sdiv i64 %__inl_8316_t18, %__inl_8316_t19
  store i64 %__inl_8316_t20, ptr %__inl_8316_var_era_9
  %__inl_8316_t22 = load i64, ptr %__inl_8316_var_yr_1
  %__inl_8316_t23 = load i64, ptr %__inl_8316_var_era_9
  %__inl_8316_t24 = add i64 0, 400
  %__inl_8316_t25 = mul i64 %__inl_8316_t23, %__inl_8316_t24
  %__inl_8316_t26 = sub i64 %__inl_8316_t22, %__inl_8316_t25
  store i64 %__inl_8316_t26, ptr %__inl_8316_var_yoe_21
  %__inl_8316_t28 = load i64, ptr %__inl_8316_slot_m
  %__inl_8316_t30 = load i64, ptr %__inl_8316_slot_m
  %__inl_8316_t31 = add i64 0, 2
  %__inl_8316_t32 = icmp sgt i64 %__inl_8316_t30, %__inl_8316_t31
  br i1 %__inl_8316_t32, label %__inl_8316_if_then_7, label %__inl_8316_if_else_8
__inl_8316_if_then_7:
  %__inl_8316_t33 = add i64 0, 3
  %__inl_8316_t34 = sub i64 0, %__inl_8316_t33
  store i64 %__inl_8316_t34, ptr %__inl_8316_if_res_29
  br label %__inl_8316_if_end_9
__inl_8316_if_else_8:
  %__inl_8316_t35 = add i64 0, 9
  store i64 %__inl_8316_t35, ptr %__inl_8316_if_res_29
  br label %__inl_8316_if_end_9
__inl_8316_if_end_9:
  %__inl_8316_t36 = load i64, ptr %__inl_8316_if_res_29
  %__inl_8316_t37 = add i64 %__inl_8316_t28, %__inl_8316_t36
  %__inl_8316_t39 = add i64 0, 153
  %__inl_8316_t41 = mul i64 %__inl_8316_t39, %__inl_8316_t37
  %__inl_8316_t42 = add i64 0, 2
  %__inl_8316_t43 = add i64 %__inl_8316_t41, %__inl_8316_t42
  %__inl_8316_t44 = add i64 0, 5
  %__inl_8316_t45 = sdiv i64 %__inl_8316_t43, %__inl_8316_t44
  %__inl_8316_t46 = load i64, ptr %__inl_8316_slot_d
  %__inl_8316_t47 = add i64 %__inl_8316_t45, %__inl_8316_t46
  %__inl_8316_t48 = add i64 0, 1
  %__inl_8316_t49 = sub i64 %__inl_8316_t47, %__inl_8316_t48
  %__inl_8316_t51 = load i64, ptr %__inl_8316_var_yoe_21
  %__inl_8316_t52 = add i64 0, 365
  %__inl_8316_t53 = mul i64 %__inl_8316_t51, %__inl_8316_t52
  %__inl_8316_t54 = load i64, ptr %__inl_8316_var_yoe_21
  %__inl_8316_t55 = add i64 0, 4
  %__inl_8316_t56 = sdiv i64 %__inl_8316_t54, %__inl_8316_t55
  %__inl_8316_t57 = add i64 %__inl_8316_t53, %__inl_8316_t56
  %__inl_8316_t58 = load i64, ptr %__inl_8316_var_yoe_21
  %__inl_8316_t59 = add i64 0, 100
  %__inl_8316_t60 = sdiv i64 %__inl_8316_t58, %__inl_8316_t59
  %__inl_8316_t61 = sub i64 %__inl_8316_t57, %__inl_8316_t60
  %__inl_8316_t63 = add i64 %__inl_8316_t61, %__inl_8316_t49
  %__inl_8316_t64 = load i64, ptr %__inl_8316_var_era_9
  %__inl_8316_t65 = add i64 0, 146097
  %__inl_8316_t66 = mul i64 %__inl_8316_t64, %__inl_8316_t65
  %__inl_8316_t68 = add i64 %__inl_8316_t66, %__inl_8316_t63
  %__inl_8316_t69 = add i64 0, 719468
  %__inl_8316_t70 = sub i64 %__inl_8316_t68, %__inl_8316_t69
  store i64 %__inl_8316_t70, ptr %__inl_8316_res
  br label %__inl_8316_cont
__inl_8316_cont:
  %__inl_8314_t36 = load i64, ptr %__inl_8316_res
  %__inl_8314_t38 = load i64, ptr %__inl_8314_var_lDays_7
  %__inl_8314_t39 = add i64 0, 86400
  %__inl_8314_t40 = mul i64 %__inl_8314_t38, %__inl_8314_t39
  %__inl_8314_t41 = load i64, ptr %__inl_8314_var_lp_1
  %__inl_8314_t42 = add i64 0, 8
  call void @__spec_mem_check_ptr(i64 %__inl_8314_t41)
  %__inl_8314_t43 = call i64 @__spec_mem_load_s32(i64 %__inl_8314_t41, i64 %__inl_8314_t42)
  %__inl_8314_t44 = add i64 0, 3600
  %__inl_8314_t45 = mul i64 %__inl_8314_t43, %__inl_8314_t44
  %__inl_8314_t46 = add i64 %__inl_8314_t40, %__inl_8314_t45
  %__inl_8314_t47 = load i64, ptr %__inl_8314_var_lp_1
  %__inl_8314_t48 = add i64 0, 4
  call void @__spec_mem_check_ptr(i64 %__inl_8314_t47)
  %__inl_8314_t49 = call i64 @__spec_mem_load_s32(i64 %__inl_8314_t47, i64 %__inl_8314_t48)
  %__inl_8314_t50 = add i64 0, 60
  %__inl_8314_t51 = mul i64 %__inl_8314_t49, %__inl_8314_t50
  %__inl_8314_t52 = add i64 %__inl_8314_t46, %__inl_8314_t51
  %__inl_8314_t53 = load i64, ptr %__inl_8314_var_lp_1
  %__inl_8314_t54 = add i64 0, 0
  call void @__spec_mem_check_ptr(i64 %__inl_8314_t53)
  %__inl_8314_t55 = call i64 @__spec_mem_load_s32(i64 %__inl_8314_t53, i64 %__inl_8314_t54)
  %__inl_8314_t56 = add i64 %__inl_8314_t52, %__inl_8314_t55
  %__inl_8314_t59 = add i64 0, 86400
  %__inl_8314_t60 = mul i64 %__inl_8314_t36, %__inl_8314_t59
  %__inl_8314_t61 = load i64, ptr %__inl_8314_var_up_4
  %__inl_8314_t62 = add i64 0, 8
  call void @__spec_mem_check_ptr(i64 %__inl_8314_t61)
  %__inl_8314_t63 = call i64 @__spec_mem_load_s32(i64 %__inl_8314_t61, i64 %__inl_8314_t62)
  %__inl_8314_t64 = add i64 0, 3600
  %__inl_8314_t65 = mul i64 %__inl_8314_t63, %__inl_8314_t64
  %__inl_8314_t66 = add i64 %__inl_8314_t60, %__inl_8314_t65
  %__inl_8314_t67 = load i64, ptr %__inl_8314_var_up_4
  %__inl_8314_t68 = add i64 0, 4
  call void @__spec_mem_check_ptr(i64 %__inl_8314_t67)
  %__inl_8314_t69 = call i64 @__spec_mem_load_s32(i64 %__inl_8314_t67, i64 %__inl_8314_t68)
  %__inl_8314_t70 = add i64 0, 60
  %__inl_8314_t71 = mul i64 %__inl_8314_t69, %__inl_8314_t70
  %__inl_8314_t72 = add i64 %__inl_8314_t66, %__inl_8314_t71
  %__inl_8314_t73 = load i64, ptr %__inl_8314_var_up_4
  %__inl_8314_t74 = add i64 0, 0
  call void @__spec_mem_check_ptr(i64 %__inl_8314_t73)
  %__inl_8314_t75 = call i64 @__spec_mem_load_s32(i64 %__inl_8314_t73, i64 %__inl_8314_t74)
  %__inl_8314_t76 = add i64 %__inl_8314_t72, %__inl_8314_t75
  %__inl_8314_t79 = sub i64 %__inl_8314_t56, %__inl_8314_t76
  store i64 %__inl_8314_t79, ptr %__inl_8314_res
  br label %__inl_8314_cont
__inl_8314_cont:
  %t34 = load i64, ptr %__inl_8314_res
  store i64 %t34, ptr %var_off_18
  br label %if_end_5
if_end_5:
  call void @__spec_mem_free(i64 %t10)
  call void @__spec_mem_free(i64 %t7)
  call void @__spec_mem_free(i64 %t4)
  %t38 = load i64, ptr %var_off_18
  ret i64 %t38
}

define i64 @MacOsTimeAbi_epochNs(ptr %self) alwaysinline {
entry:
  %t3 = add i64 0, 16
  %t4 = call i64 @__spec_mem_alloc(i64 %t3)
  %t6 = add i32 0, 0
  %var_out_7 = alloca i64
  %t8 = add i64 0, 0
  store i64 %t8, ptr %var_out_7
  %t10 = sext i32 %t6 to i64
  %t11 = add i64 0, 0
  %t12 = icmp eq i64 %t10, %t11
  br i1 %t12, label %if_then_1, label %if_end_3
if_then_1:
  %t14 = add i64 0, 0
  call void @__spec_mem_check_ptr(i64 %t4)
  %t15 = call i64 @__spec_mem_load_i64(i64 %t4, i64 %t14)
  %t16 = add i64 0, 1000000000
  %t17 = mul i64 %t15, %t16
  %t19 = add i64 0, 8
  call void @__spec_mem_check_ptr(i64 %t4)
  %t20 = call i64 @__spec_mem_load_i64(i64 %t4, i64 %t19)
  %t21 = add i64 %t17, %t20
  store i64 %t21, ptr %var_out_7
  br label %if_end_3
if_end_3:
  call void @__spec_mem_free(i64 %t4)
  %t23 = load i64, ptr %var_out_7
  ret i64 %t23
}

define i64 @MacOsTimeAbi_localOffsetSec(ptr %self, i64 %p_epochSec) {
entry:
  %__inl_8322_var_lDays_7 = alloca i64
  %__inl_8322_var_up_4 = alloca i64
  %__inl_8322_var_lp_1 = alloca i64
  %__inl_8322___inl_8319_res = alloca i64
  %__inl_8322___inl_8319_if_res_29 = alloca i64
  %__inl_8322___inl_8319_var_yoe_21 = alloca i64
  %__inl_8322___inl_8319_if_res_10 = alloca i64
  %__inl_8322___inl_8319_var_era_9 = alloca i64
  %__inl_8322___inl_8319_slot_m = alloca i64
  %__inl_8322___inl_8319_slot_d = alloca i64
  %__inl_8322___inl_8319_var_yr_1 = alloca i64
  %__inl_8322___inl_8320_res = alloca i64
  %__inl_8322___inl_8320_if_res_29 = alloca i64
  %__inl_8322___inl_8320_var_yoe_21 = alloca i64
  %__inl_8322___inl_8320_if_res_10 = alloca i64
  %__inl_8322___inl_8320_var_era_9 = alloca i64
  %__inl_8322___inl_8320_slot_m = alloca i64
  %__inl_8322___inl_8320_slot_d = alloca i64
  %__inl_8322___inl_8320_var_yr_1 = alloca i64
  %__inl_8322_res = alloca i64
  %t3 = add i64 0, 8
  %t4 = call i64 @__spec_mem_alloc(i64 %t3)
  %t6 = add i64 0, 64
  %t7 = call i64 @__spec_mem_alloc(i64 %t6)
  %t9 = add i64 0, 64
  %t10 = call i64 @__spec_mem_alloc(i64 %t9)
  %t12 = add i64 0, 0
  call void @__spec_mem_check_ptr(i64 %t4)
  call void @__spec_mem_store_i64(i64 %t4, i64 %t12, i64 %p_epochSec)
  %var_off_18 = alloca i64
  %t19 = add i64 0, 0
  store i64 %t19, ptr %var_off_18
  %t20 = alloca i1
  %t22 = ptrtoint ptr null to i64
  %t23 = add i64 0, 0
  %t24 = icmp ne i64 %t22, %t23
  store i1 %t24, ptr %t20
  br i1 %t24, label %sc_rhs_1, label %sc_end_2
sc_rhs_1:
  %t26 = ptrtoint ptr null to i64
  %t27 = add i64 0, 0
  %t28 = icmp ne i64 %t26, %t27
  store i1 %t28, ptr %t20
  br label %sc_end_2
sc_end_2:
  %t29 = load i1, ptr %t20
  br i1 %t29, label %if_then_3, label %if_end_5
if_then_3:
  %t31 = inttoptr i64 %t7 to ptr
  %t33 = inttoptr i64 %t10 to ptr
  br label %__inl_8322_entry
__inl_8322_entry:
  %__inl_8322_t3 = ptrtoint ptr %t31 to i64
  store i64 %__inl_8322_t3, ptr %__inl_8322_var_lp_1
  %__inl_8322_t6 = ptrtoint ptr %t33 to i64
  store i64 %__inl_8322_t6, ptr %__inl_8322_var_up_4
  %__inl_8322_t8 = load i64, ptr %__inl_8322_var_lp_1
  %__inl_8322_t9 = add i64 0, 20
  call void @__spec_mem_check_ptr(i64 %__inl_8322_t8)
  %__inl_8322_t10 = call i64 @__spec_mem_load_s32(i64 %__inl_8322_t8, i64 %__inl_8322_t9)
  %__inl_8322_t11 = add i64 0, 1900
  %__inl_8322_t12 = add i64 %__inl_8322_t10, %__inl_8322_t11
  %__inl_8322_t13 = load i64, ptr %__inl_8322_var_lp_1
  %__inl_8322_t14 = add i64 0, 16
  call void @__spec_mem_check_ptr(i64 %__inl_8322_t13)
  %__inl_8322_t15 = call i64 @__spec_mem_load_s32(i64 %__inl_8322_t13, i64 %__inl_8322_t14)
  %__inl_8322_t16 = add i64 0, 1
  %__inl_8322_t17 = add i64 %__inl_8322_t15, %__inl_8322_t16
  %__inl_8322_t18 = load i64, ptr %__inl_8322_var_lp_1
  %__inl_8322_t19 = add i64 0, 12
  call void @__spec_mem_check_ptr(i64 %__inl_8322_t18)
  %__inl_8322_t20 = call i64 @__spec_mem_load_s32(i64 %__inl_8322_t18, i64 %__inl_8322_t19)
  br label %__inl_8322___inl_8319_entry
__inl_8322___inl_8319_entry:
  store i64 %__inl_8322_t17, ptr %__inl_8322___inl_8319_slot_m
  store i64 %__inl_8322_t20, ptr %__inl_8322___inl_8319_slot_d
  store i64 %__inl_8322_t12, ptr %__inl_8322___inl_8319_var_yr_1
  %__inl_8322___inl_8319_t3 = load i64, ptr %__inl_8322___inl_8319_slot_m
  %__inl_8322___inl_8319_t4 = add i64 0, 2
  %__inl_8322___inl_8319_t5 = icmp sle i64 %__inl_8322___inl_8319_t3, %__inl_8322___inl_8319_t4
  br i1 %__inl_8322___inl_8319_t5, label %__inl_8322___inl_8319_if_then_1, label %__inl_8322___inl_8319_if_end_3
__inl_8322___inl_8319_if_then_1:
  %__inl_8322___inl_8319_t6 = load i64, ptr %__inl_8322___inl_8319_var_yr_1
  %__inl_8322___inl_8319_t7 = add i64 0, 1
  %__inl_8322___inl_8319_t8 = sub i64 %__inl_8322___inl_8319_t6, %__inl_8322___inl_8319_t7
  store i64 %__inl_8322___inl_8319_t8, ptr %__inl_8322___inl_8319_var_yr_1
  br label %__inl_8322___inl_8319_if_end_3
__inl_8322___inl_8319_if_end_3:
  %__inl_8322___inl_8319_t11 = load i64, ptr %__inl_8322___inl_8319_var_yr_1
  %__inl_8322___inl_8319_t12 = add i64 0, 0
  %__inl_8322___inl_8319_t13 = icmp sge i64 %__inl_8322___inl_8319_t11, %__inl_8322___inl_8319_t12
  br i1 %__inl_8322___inl_8319_t13, label %__inl_8322___inl_8319_if_then_4, label %__inl_8322___inl_8319_if_else_5
__inl_8322___inl_8319_if_then_4:
  %__inl_8322___inl_8319_t14 = load i64, ptr %__inl_8322___inl_8319_var_yr_1
  store i64 %__inl_8322___inl_8319_t14, ptr %__inl_8322___inl_8319_if_res_10
  br label %__inl_8322___inl_8319_if_end_6
__inl_8322___inl_8319_if_else_5:
  %__inl_8322___inl_8319_t15 = load i64, ptr %__inl_8322___inl_8319_var_yr_1
  %__inl_8322___inl_8319_t16 = add i64 0, 399
  %__inl_8322___inl_8319_t17 = sub i64 %__inl_8322___inl_8319_t15, %__inl_8322___inl_8319_t16
  store i64 %__inl_8322___inl_8319_t17, ptr %__inl_8322___inl_8319_if_res_10
  br label %__inl_8322___inl_8319_if_end_6
__inl_8322___inl_8319_if_end_6:
  %__inl_8322___inl_8319_t18 = load i64, ptr %__inl_8322___inl_8319_if_res_10
  %__inl_8322___inl_8319_t19 = add i64 0, 400
  %__inl_8322___inl_8319_t20 = sdiv i64 %__inl_8322___inl_8319_t18, %__inl_8322___inl_8319_t19
  store i64 %__inl_8322___inl_8319_t20, ptr %__inl_8322___inl_8319_var_era_9
  %__inl_8322___inl_8319_t22 = load i64, ptr %__inl_8322___inl_8319_var_yr_1
  %__inl_8322___inl_8319_t23 = load i64, ptr %__inl_8322___inl_8319_var_era_9
  %__inl_8322___inl_8319_t24 = add i64 0, 400
  %__inl_8322___inl_8319_t25 = mul i64 %__inl_8322___inl_8319_t23, %__inl_8322___inl_8319_t24
  %__inl_8322___inl_8319_t26 = sub i64 %__inl_8322___inl_8319_t22, %__inl_8322___inl_8319_t25
  store i64 %__inl_8322___inl_8319_t26, ptr %__inl_8322___inl_8319_var_yoe_21
  %__inl_8322___inl_8319_t28 = load i64, ptr %__inl_8322___inl_8319_slot_m
  %__inl_8322___inl_8319_t30 = load i64, ptr %__inl_8322___inl_8319_slot_m
  %__inl_8322___inl_8319_t31 = add i64 0, 2
  %__inl_8322___inl_8319_t32 = icmp sgt i64 %__inl_8322___inl_8319_t30, %__inl_8322___inl_8319_t31
  br i1 %__inl_8322___inl_8319_t32, label %__inl_8322___inl_8319_if_then_7, label %__inl_8322___inl_8319_if_else_8
__inl_8322___inl_8319_if_then_7:
  %__inl_8322___inl_8319_t33 = add i64 0, 3
  %__inl_8322___inl_8319_t34 = sub i64 0, %__inl_8322___inl_8319_t33
  store i64 %__inl_8322___inl_8319_t34, ptr %__inl_8322___inl_8319_if_res_29
  br label %__inl_8322___inl_8319_if_end_9
__inl_8322___inl_8319_if_else_8:
  %__inl_8322___inl_8319_t35 = add i64 0, 9
  store i64 %__inl_8322___inl_8319_t35, ptr %__inl_8322___inl_8319_if_res_29
  br label %__inl_8322___inl_8319_if_end_9
__inl_8322___inl_8319_if_end_9:
  %__inl_8322___inl_8319_t36 = load i64, ptr %__inl_8322___inl_8319_if_res_29
  %__inl_8322___inl_8319_t37 = add i64 %__inl_8322___inl_8319_t28, %__inl_8322___inl_8319_t36
  %__inl_8322___inl_8319_t39 = add i64 0, 153
  %__inl_8322___inl_8319_t41 = mul i64 %__inl_8322___inl_8319_t39, %__inl_8322___inl_8319_t37
  %__inl_8322___inl_8319_t42 = add i64 0, 2
  %__inl_8322___inl_8319_t43 = add i64 %__inl_8322___inl_8319_t41, %__inl_8322___inl_8319_t42
  %__inl_8322___inl_8319_t44 = add i64 0, 5
  %__inl_8322___inl_8319_t45 = sdiv i64 %__inl_8322___inl_8319_t43, %__inl_8322___inl_8319_t44
  %__inl_8322___inl_8319_t46 = load i64, ptr %__inl_8322___inl_8319_slot_d
  %__inl_8322___inl_8319_t47 = add i64 %__inl_8322___inl_8319_t45, %__inl_8322___inl_8319_t46
  %__inl_8322___inl_8319_t48 = add i64 0, 1
  %__inl_8322___inl_8319_t49 = sub i64 %__inl_8322___inl_8319_t47, %__inl_8322___inl_8319_t48
  %__inl_8322___inl_8319_t51 = load i64, ptr %__inl_8322___inl_8319_var_yoe_21
  %__inl_8322___inl_8319_t52 = add i64 0, 365
  %__inl_8322___inl_8319_t53 = mul i64 %__inl_8322___inl_8319_t51, %__inl_8322___inl_8319_t52
  %__inl_8322___inl_8319_t54 = load i64, ptr %__inl_8322___inl_8319_var_yoe_21
  %__inl_8322___inl_8319_t55 = add i64 0, 4
  %__inl_8322___inl_8319_t56 = sdiv i64 %__inl_8322___inl_8319_t54, %__inl_8322___inl_8319_t55
  %__inl_8322___inl_8319_t57 = add i64 %__inl_8322___inl_8319_t53, %__inl_8322___inl_8319_t56
  %__inl_8322___inl_8319_t58 = load i64, ptr %__inl_8322___inl_8319_var_yoe_21
  %__inl_8322___inl_8319_t59 = add i64 0, 100
  %__inl_8322___inl_8319_t60 = sdiv i64 %__inl_8322___inl_8319_t58, %__inl_8322___inl_8319_t59
  %__inl_8322___inl_8319_t61 = sub i64 %__inl_8322___inl_8319_t57, %__inl_8322___inl_8319_t60
  %__inl_8322___inl_8319_t63 = add i64 %__inl_8322___inl_8319_t61, %__inl_8322___inl_8319_t49
  %__inl_8322___inl_8319_t64 = load i64, ptr %__inl_8322___inl_8319_var_era_9
  %__inl_8322___inl_8319_t65 = add i64 0, 146097
  %__inl_8322___inl_8319_t66 = mul i64 %__inl_8322___inl_8319_t64, %__inl_8322___inl_8319_t65
  %__inl_8322___inl_8319_t68 = add i64 %__inl_8322___inl_8319_t66, %__inl_8322___inl_8319_t63
  %__inl_8322___inl_8319_t69 = add i64 0, 719468
  %__inl_8322___inl_8319_t70 = sub i64 %__inl_8322___inl_8319_t68, %__inl_8322___inl_8319_t69
  store i64 %__inl_8322___inl_8319_t70, ptr %__inl_8322___inl_8319_res
  br label %__inl_8322___inl_8319_cont
__inl_8322___inl_8319_cont:
  %__inl_8322_t21 = load i64, ptr %__inl_8322___inl_8319_res
  store i64 %__inl_8322_t21, ptr %__inl_8322_var_lDays_7
  %__inl_8322_t23 = load i64, ptr %__inl_8322_var_up_4
  %__inl_8322_t24 = add i64 0, 20
  call void @__spec_mem_check_ptr(i64 %__inl_8322_t23)
  %__inl_8322_t25 = call i64 @__spec_mem_load_s32(i64 %__inl_8322_t23, i64 %__inl_8322_t24)
  %__inl_8322_t26 = add i64 0, 1900
  %__inl_8322_t27 = add i64 %__inl_8322_t25, %__inl_8322_t26
  %__inl_8322_t28 = load i64, ptr %__inl_8322_var_up_4
  %__inl_8322_t29 = add i64 0, 16
  call void @__spec_mem_check_ptr(i64 %__inl_8322_t28)
  %__inl_8322_t30 = call i64 @__spec_mem_load_s32(i64 %__inl_8322_t28, i64 %__inl_8322_t29)
  %__inl_8322_t31 = add i64 0, 1
  %__inl_8322_t32 = add i64 %__inl_8322_t30, %__inl_8322_t31
  %__inl_8322_t33 = load i64, ptr %__inl_8322_var_up_4
  %__inl_8322_t34 = add i64 0, 12
  call void @__spec_mem_check_ptr(i64 %__inl_8322_t33)
  %__inl_8322_t35 = call i64 @__spec_mem_load_s32(i64 %__inl_8322_t33, i64 %__inl_8322_t34)
  br label %__inl_8322___inl_8320_entry
__inl_8322___inl_8320_entry:
  store i64 %__inl_8322_t32, ptr %__inl_8322___inl_8320_slot_m
  store i64 %__inl_8322_t35, ptr %__inl_8322___inl_8320_slot_d
  store i64 %__inl_8322_t27, ptr %__inl_8322___inl_8320_var_yr_1
  %__inl_8322___inl_8320_t3 = load i64, ptr %__inl_8322___inl_8320_slot_m
  %__inl_8322___inl_8320_t4 = add i64 0, 2
  %__inl_8322___inl_8320_t5 = icmp sle i64 %__inl_8322___inl_8320_t3, %__inl_8322___inl_8320_t4
  br i1 %__inl_8322___inl_8320_t5, label %__inl_8322___inl_8320_if_then_1, label %__inl_8322___inl_8320_if_end_3
__inl_8322___inl_8320_if_then_1:
  %__inl_8322___inl_8320_t6 = load i64, ptr %__inl_8322___inl_8320_var_yr_1
  %__inl_8322___inl_8320_t7 = add i64 0, 1
  %__inl_8322___inl_8320_t8 = sub i64 %__inl_8322___inl_8320_t6, %__inl_8322___inl_8320_t7
  store i64 %__inl_8322___inl_8320_t8, ptr %__inl_8322___inl_8320_var_yr_1
  br label %__inl_8322___inl_8320_if_end_3
__inl_8322___inl_8320_if_end_3:
  %__inl_8322___inl_8320_t11 = load i64, ptr %__inl_8322___inl_8320_var_yr_1
  %__inl_8322___inl_8320_t12 = add i64 0, 0
  %__inl_8322___inl_8320_t13 = icmp sge i64 %__inl_8322___inl_8320_t11, %__inl_8322___inl_8320_t12
  br i1 %__inl_8322___inl_8320_t13, label %__inl_8322___inl_8320_if_then_4, label %__inl_8322___inl_8320_if_else_5
__inl_8322___inl_8320_if_then_4:
  %__inl_8322___inl_8320_t14 = load i64, ptr %__inl_8322___inl_8320_var_yr_1
  store i64 %__inl_8322___inl_8320_t14, ptr %__inl_8322___inl_8320_if_res_10
  br label %__inl_8322___inl_8320_if_end_6
__inl_8322___inl_8320_if_else_5:
  %__inl_8322___inl_8320_t15 = load i64, ptr %__inl_8322___inl_8320_var_yr_1
  %__inl_8322___inl_8320_t16 = add i64 0, 399
  %__inl_8322___inl_8320_t17 = sub i64 %__inl_8322___inl_8320_t15, %__inl_8322___inl_8320_t16
  store i64 %__inl_8322___inl_8320_t17, ptr %__inl_8322___inl_8320_if_res_10
  br label %__inl_8322___inl_8320_if_end_6
__inl_8322___inl_8320_if_end_6:
  %__inl_8322___inl_8320_t18 = load i64, ptr %__inl_8322___inl_8320_if_res_10
  %__inl_8322___inl_8320_t19 = add i64 0, 400
  %__inl_8322___inl_8320_t20 = sdiv i64 %__inl_8322___inl_8320_t18, %__inl_8322___inl_8320_t19
  store i64 %__inl_8322___inl_8320_t20, ptr %__inl_8322___inl_8320_var_era_9
  %__inl_8322___inl_8320_t22 = load i64, ptr %__inl_8322___inl_8320_var_yr_1
  %__inl_8322___inl_8320_t23 = load i64, ptr %__inl_8322___inl_8320_var_era_9
  %__inl_8322___inl_8320_t24 = add i64 0, 400
  %__inl_8322___inl_8320_t25 = mul i64 %__inl_8322___inl_8320_t23, %__inl_8322___inl_8320_t24
  %__inl_8322___inl_8320_t26 = sub i64 %__inl_8322___inl_8320_t22, %__inl_8322___inl_8320_t25
  store i64 %__inl_8322___inl_8320_t26, ptr %__inl_8322___inl_8320_var_yoe_21
  %__inl_8322___inl_8320_t28 = load i64, ptr %__inl_8322___inl_8320_slot_m
  %__inl_8322___inl_8320_t30 = load i64, ptr %__inl_8322___inl_8320_slot_m
  %__inl_8322___inl_8320_t31 = add i64 0, 2
  %__inl_8322___inl_8320_t32 = icmp sgt i64 %__inl_8322___inl_8320_t30, %__inl_8322___inl_8320_t31
  br i1 %__inl_8322___inl_8320_t32, label %__inl_8322___inl_8320_if_then_7, label %__inl_8322___inl_8320_if_else_8
__inl_8322___inl_8320_if_then_7:
  %__inl_8322___inl_8320_t33 = add i64 0, 3
  %__inl_8322___inl_8320_t34 = sub i64 0, %__inl_8322___inl_8320_t33
  store i64 %__inl_8322___inl_8320_t34, ptr %__inl_8322___inl_8320_if_res_29
  br label %__inl_8322___inl_8320_if_end_9
__inl_8322___inl_8320_if_else_8:
  %__inl_8322___inl_8320_t35 = add i64 0, 9
  store i64 %__inl_8322___inl_8320_t35, ptr %__inl_8322___inl_8320_if_res_29
  br label %__inl_8322___inl_8320_if_end_9
__inl_8322___inl_8320_if_end_9:
  %__inl_8322___inl_8320_t36 = load i64, ptr %__inl_8322___inl_8320_if_res_29
  %__inl_8322___inl_8320_t37 = add i64 %__inl_8322___inl_8320_t28, %__inl_8322___inl_8320_t36
  %__inl_8322___inl_8320_t39 = add i64 0, 153
  %__inl_8322___inl_8320_t41 = mul i64 %__inl_8322___inl_8320_t39, %__inl_8322___inl_8320_t37
  %__inl_8322___inl_8320_t42 = add i64 0, 2
  %__inl_8322___inl_8320_t43 = add i64 %__inl_8322___inl_8320_t41, %__inl_8322___inl_8320_t42
  %__inl_8322___inl_8320_t44 = add i64 0, 5
  %__inl_8322___inl_8320_t45 = sdiv i64 %__inl_8322___inl_8320_t43, %__inl_8322___inl_8320_t44
  %__inl_8322___inl_8320_t46 = load i64, ptr %__inl_8322___inl_8320_slot_d
  %__inl_8322___inl_8320_t47 = add i64 %__inl_8322___inl_8320_t45, %__inl_8322___inl_8320_t46
  %__inl_8322___inl_8320_t48 = add i64 0, 1
  %__inl_8322___inl_8320_t49 = sub i64 %__inl_8322___inl_8320_t47, %__inl_8322___inl_8320_t48
  %__inl_8322___inl_8320_t51 = load i64, ptr %__inl_8322___inl_8320_var_yoe_21
  %__inl_8322___inl_8320_t52 = add i64 0, 365
  %__inl_8322___inl_8320_t53 = mul i64 %__inl_8322___inl_8320_t51, %__inl_8322___inl_8320_t52
  %__inl_8322___inl_8320_t54 = load i64, ptr %__inl_8322___inl_8320_var_yoe_21
  %__inl_8322___inl_8320_t55 = add i64 0, 4
  %__inl_8322___inl_8320_t56 = sdiv i64 %__inl_8322___inl_8320_t54, %__inl_8322___inl_8320_t55
  %__inl_8322___inl_8320_t57 = add i64 %__inl_8322___inl_8320_t53, %__inl_8322___inl_8320_t56
  %__inl_8322___inl_8320_t58 = load i64, ptr %__inl_8322___inl_8320_var_yoe_21
  %__inl_8322___inl_8320_t59 = add i64 0, 100
  %__inl_8322___inl_8320_t60 = sdiv i64 %__inl_8322___inl_8320_t58, %__inl_8322___inl_8320_t59
  %__inl_8322___inl_8320_t61 = sub i64 %__inl_8322___inl_8320_t57, %__inl_8322___inl_8320_t60
  %__inl_8322___inl_8320_t63 = add i64 %__inl_8322___inl_8320_t61, %__inl_8322___inl_8320_t49
  %__inl_8322___inl_8320_t64 = load i64, ptr %__inl_8322___inl_8320_var_era_9
  %__inl_8322___inl_8320_t65 = add i64 0, 146097
  %__inl_8322___inl_8320_t66 = mul i64 %__inl_8322___inl_8320_t64, %__inl_8322___inl_8320_t65
  %__inl_8322___inl_8320_t68 = add i64 %__inl_8322___inl_8320_t66, %__inl_8322___inl_8320_t63
  %__inl_8322___inl_8320_t69 = add i64 0, 719468
  %__inl_8322___inl_8320_t70 = sub i64 %__inl_8322___inl_8320_t68, %__inl_8322___inl_8320_t69
  store i64 %__inl_8322___inl_8320_t70, ptr %__inl_8322___inl_8320_res
  br label %__inl_8322___inl_8320_cont
__inl_8322___inl_8320_cont:
  %__inl_8322_t36 = load i64, ptr %__inl_8322___inl_8320_res
  %__inl_8322_t38 = load i64, ptr %__inl_8322_var_lDays_7
  %__inl_8322_t39 = add i64 0, 86400
  %__inl_8322_t40 = mul i64 %__inl_8322_t38, %__inl_8322_t39
  %__inl_8322_t41 = load i64, ptr %__inl_8322_var_lp_1
  %__inl_8322_t42 = add i64 0, 8
  call void @__spec_mem_check_ptr(i64 %__inl_8322_t41)
  %__inl_8322_t43 = call i64 @__spec_mem_load_s32(i64 %__inl_8322_t41, i64 %__inl_8322_t42)
  %__inl_8322_t44 = add i64 0, 3600
  %__inl_8322_t45 = mul i64 %__inl_8322_t43, %__inl_8322_t44
  %__inl_8322_t46 = add i64 %__inl_8322_t40, %__inl_8322_t45
  %__inl_8322_t47 = load i64, ptr %__inl_8322_var_lp_1
  %__inl_8322_t48 = add i64 0, 4
  call void @__spec_mem_check_ptr(i64 %__inl_8322_t47)
  %__inl_8322_t49 = call i64 @__spec_mem_load_s32(i64 %__inl_8322_t47, i64 %__inl_8322_t48)
  %__inl_8322_t50 = add i64 0, 60
  %__inl_8322_t51 = mul i64 %__inl_8322_t49, %__inl_8322_t50
  %__inl_8322_t52 = add i64 %__inl_8322_t46, %__inl_8322_t51
  %__inl_8322_t53 = load i64, ptr %__inl_8322_var_lp_1
  %__inl_8322_t54 = add i64 0, 0
  call void @__spec_mem_check_ptr(i64 %__inl_8322_t53)
  %__inl_8322_t55 = call i64 @__spec_mem_load_s32(i64 %__inl_8322_t53, i64 %__inl_8322_t54)
  %__inl_8322_t56 = add i64 %__inl_8322_t52, %__inl_8322_t55
  %__inl_8322_t59 = add i64 0, 86400
  %__inl_8322_t60 = mul i64 %__inl_8322_t36, %__inl_8322_t59
  %__inl_8322_t61 = load i64, ptr %__inl_8322_var_up_4
  %__inl_8322_t62 = add i64 0, 8
  call void @__spec_mem_check_ptr(i64 %__inl_8322_t61)
  %__inl_8322_t63 = call i64 @__spec_mem_load_s32(i64 %__inl_8322_t61, i64 %__inl_8322_t62)
  %__inl_8322_t64 = add i64 0, 3600
  %__inl_8322_t65 = mul i64 %__inl_8322_t63, %__inl_8322_t64
  %__inl_8322_t66 = add i64 %__inl_8322_t60, %__inl_8322_t65
  %__inl_8322_t67 = load i64, ptr %__inl_8322_var_up_4
  %__inl_8322_t68 = add i64 0, 4
  call void @__spec_mem_check_ptr(i64 %__inl_8322_t67)
  %__inl_8322_t69 = call i64 @__spec_mem_load_s32(i64 %__inl_8322_t67, i64 %__inl_8322_t68)
  %__inl_8322_t70 = add i64 0, 60
  %__inl_8322_t71 = mul i64 %__inl_8322_t69, %__inl_8322_t70
  %__inl_8322_t72 = add i64 %__inl_8322_t66, %__inl_8322_t71
  %__inl_8322_t73 = load i64, ptr %__inl_8322_var_up_4
  %__inl_8322_t74 = add i64 0, 0
  call void @__spec_mem_check_ptr(i64 %__inl_8322_t73)
  %__inl_8322_t75 = call i64 @__spec_mem_load_s32(i64 %__inl_8322_t73, i64 %__inl_8322_t74)
  %__inl_8322_t76 = add i64 %__inl_8322_t72, %__inl_8322_t75
  %__inl_8322_t79 = sub i64 %__inl_8322_t56, %__inl_8322_t76
  store i64 %__inl_8322_t79, ptr %__inl_8322_res
  br label %__inl_8322_cont
__inl_8322_cont:
  %t34 = load i64, ptr %__inl_8322_res
  store i64 %t34, ptr %var_off_18
  br label %if_end_5
if_end_5:
  call void @__spec_mem_free(i64 %t10)
  call void @__spec_mem_free(i64 %t7)
  call void @__spec_mem_free(i64 %t4)
  %t38 = load i64, ptr %var_off_18
  ret i64 %t38
}

declare void @GetSystemTimeAsFileTime(ptr %p_lpSystemTimeAsFileTime)

define i64 @WindowsTimeAbi_epochNs(ptr %self) {
entry:
  %t3 = add i64 0, 8
  %t4 = call i64 @__spec_mem_alloc(i64 %t3)
  %t6 = inttoptr i64 %t4 to ptr
  call void @GetSystemTimeAsFileTime(ptr %t6)
  %t9 = add i64 0, 0
  call void @__spec_mem_check_ptr(i64 %t4)
  %t10 = call i64 @__spec_mem_load_i64(i64 %t4, i64 %t9)
  call void @__spec_mem_free(i64 %t4)
  %t13 = add i64 0, 116444736000000000
  %t16 = icmp slt i64 %t10, %t13
  br i1 %t16, label %if_then_1, label %if_end_3
if_then_1:
  %t17 = add i64 0, 0
  ret i64 %t17
if_end_3:
  %t20 = sub i64 %t10, %t13
  %t21 = add i64 0, 100
  %t22 = mul i64 %t20, %t21
  ret i64 %t22
}

declare i32 @_localtime64_s(ptr %p_tmDest, ptr %p_sourceTime)

declare i32 @_gmtime64_s(ptr %p_tmDest, ptr %p_sourceTime)

define i64 @WindowsTimeAbi_localOffsetSec(ptr %self, i64 %p_epochSec) {
entry:
  %__inl_8325_var_lDays_7 = alloca i64
  %__inl_8325_var_up_4 = alloca i64
  %__inl_8325_var_lp_1 = alloca i64
  %__inl_8325___inl_8319_res = alloca i64
  %__inl_8325___inl_8319_if_res_29 = alloca i64
  %__inl_8325___inl_8319_var_yoe_21 = alloca i64
  %__inl_8325___inl_8319_if_res_10 = alloca i64
  %__inl_8325___inl_8319_var_era_9 = alloca i64
  %__inl_8325___inl_8319_slot_m = alloca i64
  %__inl_8325___inl_8319_slot_d = alloca i64
  %__inl_8325___inl_8319_var_yr_1 = alloca i64
  %__inl_8325___inl_8320_res = alloca i64
  %__inl_8325___inl_8320_if_res_29 = alloca i64
  %__inl_8325___inl_8320_var_yoe_21 = alloca i64
  %__inl_8325___inl_8320_if_res_10 = alloca i64
  %__inl_8325___inl_8320_var_era_9 = alloca i64
  %__inl_8325___inl_8320_slot_m = alloca i64
  %__inl_8325___inl_8320_slot_d = alloca i64
  %__inl_8325___inl_8320_var_yr_1 = alloca i64
  %__inl_8325_res = alloca i64
  %t3 = add i64 0, 8
  %t4 = call i64 @__spec_mem_alloc(i64 %t3)
  %t6 = add i64 0, 64
  %t7 = call i64 @__spec_mem_alloc(i64 %t6)
  %t9 = add i64 0, 64
  %t10 = call i64 @__spec_mem_alloc(i64 %t9)
  %t12 = add i64 0, 0
  call void @__spec_mem_check_ptr(i64 %t4)
  call void @__spec_mem_store_i64(i64 %t4, i64 %t12, i64 %p_epochSec)
  %t16 = inttoptr i64 %t7 to ptr
  %t18 = inttoptr i64 %t4 to ptr
  %t19 = call i32 @_localtime64_s(ptr %t16, ptr %t18)
  %t22 = inttoptr i64 %t10 to ptr
  %t24 = inttoptr i64 %t4 to ptr
  %t25 = call i32 @_gmtime64_s(ptr %t22, ptr %t24)
  %var_off_26 = alloca i64
  %t27 = add i64 0, 0
  store i64 %t27, ptr %var_off_26
  %t28 = alloca i1
  %t30 = sext i32 %t19 to i64
  %t31 = add i64 0, 0
  %t32 = icmp eq i64 %t30, %t31
  store i1 %t32, ptr %t28
  br i1 %t32, label %sc_rhs_1, label %sc_end_2
sc_rhs_1:
  %t34 = sext i32 %t25 to i64
  %t35 = add i64 0, 0
  %t36 = icmp eq i64 %t34, %t35
  store i1 %t36, ptr %t28
  br label %sc_end_2
sc_end_2:
  %t37 = load i1, ptr %t28
  br i1 %t37, label %if_then_3, label %if_end_5
if_then_3:
  %t39 = inttoptr i64 %t7 to ptr
  %t41 = inttoptr i64 %t10 to ptr
  br label %__inl_8325_entry
__inl_8325_entry:
  %__inl_8325_t3 = ptrtoint ptr %t39 to i64
  store i64 %__inl_8325_t3, ptr %__inl_8325_var_lp_1
  %__inl_8325_t6 = ptrtoint ptr %t41 to i64
  store i64 %__inl_8325_t6, ptr %__inl_8325_var_up_4
  %__inl_8325_t8 = load i64, ptr %__inl_8325_var_lp_1
  %__inl_8325_t9 = add i64 0, 20
  call void @__spec_mem_check_ptr(i64 %__inl_8325_t8)
  %__inl_8325_t10 = call i64 @__spec_mem_load_s32(i64 %__inl_8325_t8, i64 %__inl_8325_t9)
  %__inl_8325_t11 = add i64 0, 1900
  %__inl_8325_t12 = add i64 %__inl_8325_t10, %__inl_8325_t11
  %__inl_8325_t13 = load i64, ptr %__inl_8325_var_lp_1
  %__inl_8325_t14 = add i64 0, 16
  call void @__spec_mem_check_ptr(i64 %__inl_8325_t13)
  %__inl_8325_t15 = call i64 @__spec_mem_load_s32(i64 %__inl_8325_t13, i64 %__inl_8325_t14)
  %__inl_8325_t16 = add i64 0, 1
  %__inl_8325_t17 = add i64 %__inl_8325_t15, %__inl_8325_t16
  %__inl_8325_t18 = load i64, ptr %__inl_8325_var_lp_1
  %__inl_8325_t19 = add i64 0, 12
  call void @__spec_mem_check_ptr(i64 %__inl_8325_t18)
  %__inl_8325_t20 = call i64 @__spec_mem_load_s32(i64 %__inl_8325_t18, i64 %__inl_8325_t19)
  br label %__inl_8325___inl_8319_entry
__inl_8325___inl_8319_entry:
  store i64 %__inl_8325_t17, ptr %__inl_8325___inl_8319_slot_m
  store i64 %__inl_8325_t20, ptr %__inl_8325___inl_8319_slot_d
  store i64 %__inl_8325_t12, ptr %__inl_8325___inl_8319_var_yr_1
  %__inl_8325___inl_8319_t3 = load i64, ptr %__inl_8325___inl_8319_slot_m
  %__inl_8325___inl_8319_t4 = add i64 0, 2
  %__inl_8325___inl_8319_t5 = icmp sle i64 %__inl_8325___inl_8319_t3, %__inl_8325___inl_8319_t4
  br i1 %__inl_8325___inl_8319_t5, label %__inl_8325___inl_8319_if_then_1, label %__inl_8325___inl_8319_if_end_3
__inl_8325___inl_8319_if_then_1:
  %__inl_8325___inl_8319_t6 = load i64, ptr %__inl_8325___inl_8319_var_yr_1
  %__inl_8325___inl_8319_t7 = add i64 0, 1
  %__inl_8325___inl_8319_t8 = sub i64 %__inl_8325___inl_8319_t6, %__inl_8325___inl_8319_t7
  store i64 %__inl_8325___inl_8319_t8, ptr %__inl_8325___inl_8319_var_yr_1
  br label %__inl_8325___inl_8319_if_end_3
__inl_8325___inl_8319_if_end_3:
  %__inl_8325___inl_8319_t11 = load i64, ptr %__inl_8325___inl_8319_var_yr_1
  %__inl_8325___inl_8319_t12 = add i64 0, 0
  %__inl_8325___inl_8319_t13 = icmp sge i64 %__inl_8325___inl_8319_t11, %__inl_8325___inl_8319_t12
  br i1 %__inl_8325___inl_8319_t13, label %__inl_8325___inl_8319_if_then_4, label %__inl_8325___inl_8319_if_else_5
__inl_8325___inl_8319_if_then_4:
  %__inl_8325___inl_8319_t14 = load i64, ptr %__inl_8325___inl_8319_var_yr_1
  store i64 %__inl_8325___inl_8319_t14, ptr %__inl_8325___inl_8319_if_res_10
  br label %__inl_8325___inl_8319_if_end_6
__inl_8325___inl_8319_if_else_5:
  %__inl_8325___inl_8319_t15 = load i64, ptr %__inl_8325___inl_8319_var_yr_1
  %__inl_8325___inl_8319_t16 = add i64 0, 399
  %__inl_8325___inl_8319_t17 = sub i64 %__inl_8325___inl_8319_t15, %__inl_8325___inl_8319_t16
  store i64 %__inl_8325___inl_8319_t17, ptr %__inl_8325___inl_8319_if_res_10
  br label %__inl_8325___inl_8319_if_end_6
__inl_8325___inl_8319_if_end_6:
  %__inl_8325___inl_8319_t18 = load i64, ptr %__inl_8325___inl_8319_if_res_10
  %__inl_8325___inl_8319_t19 = add i64 0, 400
  %__inl_8325___inl_8319_t20 = sdiv i64 %__inl_8325___inl_8319_t18, %__inl_8325___inl_8319_t19
  store i64 %__inl_8325___inl_8319_t20, ptr %__inl_8325___inl_8319_var_era_9
  %__inl_8325___inl_8319_t22 = load i64, ptr %__inl_8325___inl_8319_var_yr_1
  %__inl_8325___inl_8319_t23 = load i64, ptr %__inl_8325___inl_8319_var_era_9
  %__inl_8325___inl_8319_t24 = add i64 0, 400
  %__inl_8325___inl_8319_t25 = mul i64 %__inl_8325___inl_8319_t23, %__inl_8325___inl_8319_t24
  %__inl_8325___inl_8319_t26 = sub i64 %__inl_8325___inl_8319_t22, %__inl_8325___inl_8319_t25
  store i64 %__inl_8325___inl_8319_t26, ptr %__inl_8325___inl_8319_var_yoe_21
  %__inl_8325___inl_8319_t28 = load i64, ptr %__inl_8325___inl_8319_slot_m
  %__inl_8325___inl_8319_t30 = load i64, ptr %__inl_8325___inl_8319_slot_m
  %__inl_8325___inl_8319_t31 = add i64 0, 2
  %__inl_8325___inl_8319_t32 = icmp sgt i64 %__inl_8325___inl_8319_t30, %__inl_8325___inl_8319_t31
  br i1 %__inl_8325___inl_8319_t32, label %__inl_8325___inl_8319_if_then_7, label %__inl_8325___inl_8319_if_else_8
__inl_8325___inl_8319_if_then_7:
  %__inl_8325___inl_8319_t33 = add i64 0, 3
  %__inl_8325___inl_8319_t34 = sub i64 0, %__inl_8325___inl_8319_t33
  store i64 %__inl_8325___inl_8319_t34, ptr %__inl_8325___inl_8319_if_res_29
  br label %__inl_8325___inl_8319_if_end_9
__inl_8325___inl_8319_if_else_8:
  %__inl_8325___inl_8319_t35 = add i64 0, 9
  store i64 %__inl_8325___inl_8319_t35, ptr %__inl_8325___inl_8319_if_res_29
  br label %__inl_8325___inl_8319_if_end_9
__inl_8325___inl_8319_if_end_9:
  %__inl_8325___inl_8319_t36 = load i64, ptr %__inl_8325___inl_8319_if_res_29
  %__inl_8325___inl_8319_t37 = add i64 %__inl_8325___inl_8319_t28, %__inl_8325___inl_8319_t36
  %__inl_8325___inl_8319_t39 = add i64 0, 153
  %__inl_8325___inl_8319_t41 = mul i64 %__inl_8325___inl_8319_t39, %__inl_8325___inl_8319_t37
  %__inl_8325___inl_8319_t42 = add i64 0, 2
  %__inl_8325___inl_8319_t43 = add i64 %__inl_8325___inl_8319_t41, %__inl_8325___inl_8319_t42
  %__inl_8325___inl_8319_t44 = add i64 0, 5
  %__inl_8325___inl_8319_t45 = sdiv i64 %__inl_8325___inl_8319_t43, %__inl_8325___inl_8319_t44
  %__inl_8325___inl_8319_t46 = load i64, ptr %__inl_8325___inl_8319_slot_d
  %__inl_8325___inl_8319_t47 = add i64 %__inl_8325___inl_8319_t45, %__inl_8325___inl_8319_t46
  %__inl_8325___inl_8319_t48 = add i64 0, 1
  %__inl_8325___inl_8319_t49 = sub i64 %__inl_8325___inl_8319_t47, %__inl_8325___inl_8319_t48
  %__inl_8325___inl_8319_t51 = load i64, ptr %__inl_8325___inl_8319_var_yoe_21
  %__inl_8325___inl_8319_t52 = add i64 0, 365
  %__inl_8325___inl_8319_t53 = mul i64 %__inl_8325___inl_8319_t51, %__inl_8325___inl_8319_t52
  %__inl_8325___inl_8319_t54 = load i64, ptr %__inl_8325___inl_8319_var_yoe_21
  %__inl_8325___inl_8319_t55 = add i64 0, 4
  %__inl_8325___inl_8319_t56 = sdiv i64 %__inl_8325___inl_8319_t54, %__inl_8325___inl_8319_t55
  %__inl_8325___inl_8319_t57 = add i64 %__inl_8325___inl_8319_t53, %__inl_8325___inl_8319_t56
  %__inl_8325___inl_8319_t58 = load i64, ptr %__inl_8325___inl_8319_var_yoe_21
  %__inl_8325___inl_8319_t59 = add i64 0, 100
  %__inl_8325___inl_8319_t60 = sdiv i64 %__inl_8325___inl_8319_t58, %__inl_8325___inl_8319_t59
  %__inl_8325___inl_8319_t61 = sub i64 %__inl_8325___inl_8319_t57, %__inl_8325___inl_8319_t60
  %__inl_8325___inl_8319_t63 = add i64 %__inl_8325___inl_8319_t61, %__inl_8325___inl_8319_t49
  %__inl_8325___inl_8319_t64 = load i64, ptr %__inl_8325___inl_8319_var_era_9
  %__inl_8325___inl_8319_t65 = add i64 0, 146097
  %__inl_8325___inl_8319_t66 = mul i64 %__inl_8325___inl_8319_t64, %__inl_8325___inl_8319_t65
  %__inl_8325___inl_8319_t68 = add i64 %__inl_8325___inl_8319_t66, %__inl_8325___inl_8319_t63
  %__inl_8325___inl_8319_t69 = add i64 0, 719468
  %__inl_8325___inl_8319_t70 = sub i64 %__inl_8325___inl_8319_t68, %__inl_8325___inl_8319_t69
  store i64 %__inl_8325___inl_8319_t70, ptr %__inl_8325___inl_8319_res
  br label %__inl_8325___inl_8319_cont
__inl_8325___inl_8319_cont:
  %__inl_8325_t21 = load i64, ptr %__inl_8325___inl_8319_res
  store i64 %__inl_8325_t21, ptr %__inl_8325_var_lDays_7
  %__inl_8325_t23 = load i64, ptr %__inl_8325_var_up_4
  %__inl_8325_t24 = add i64 0, 20
  call void @__spec_mem_check_ptr(i64 %__inl_8325_t23)
  %__inl_8325_t25 = call i64 @__spec_mem_load_s32(i64 %__inl_8325_t23, i64 %__inl_8325_t24)
  %__inl_8325_t26 = add i64 0, 1900
  %__inl_8325_t27 = add i64 %__inl_8325_t25, %__inl_8325_t26
  %__inl_8325_t28 = load i64, ptr %__inl_8325_var_up_4
  %__inl_8325_t29 = add i64 0, 16
  call void @__spec_mem_check_ptr(i64 %__inl_8325_t28)
  %__inl_8325_t30 = call i64 @__spec_mem_load_s32(i64 %__inl_8325_t28, i64 %__inl_8325_t29)
  %__inl_8325_t31 = add i64 0, 1
  %__inl_8325_t32 = add i64 %__inl_8325_t30, %__inl_8325_t31
  %__inl_8325_t33 = load i64, ptr %__inl_8325_var_up_4
  %__inl_8325_t34 = add i64 0, 12
  call void @__spec_mem_check_ptr(i64 %__inl_8325_t33)
  %__inl_8325_t35 = call i64 @__spec_mem_load_s32(i64 %__inl_8325_t33, i64 %__inl_8325_t34)
  br label %__inl_8325___inl_8320_entry
__inl_8325___inl_8320_entry:
  store i64 %__inl_8325_t32, ptr %__inl_8325___inl_8320_slot_m
  store i64 %__inl_8325_t35, ptr %__inl_8325___inl_8320_slot_d
  store i64 %__inl_8325_t27, ptr %__inl_8325___inl_8320_var_yr_1
  %__inl_8325___inl_8320_t3 = load i64, ptr %__inl_8325___inl_8320_slot_m
  %__inl_8325___inl_8320_t4 = add i64 0, 2
  %__inl_8325___inl_8320_t5 = icmp sle i64 %__inl_8325___inl_8320_t3, %__inl_8325___inl_8320_t4
  br i1 %__inl_8325___inl_8320_t5, label %__inl_8325___inl_8320_if_then_1, label %__inl_8325___inl_8320_if_end_3
__inl_8325___inl_8320_if_then_1:
  %__inl_8325___inl_8320_t6 = load i64, ptr %__inl_8325___inl_8320_var_yr_1
  %__inl_8325___inl_8320_t7 = add i64 0, 1
  %__inl_8325___inl_8320_t8 = sub i64 %__inl_8325___inl_8320_t6, %__inl_8325___inl_8320_t7
  store i64 %__inl_8325___inl_8320_t8, ptr %__inl_8325___inl_8320_var_yr_1
  br label %__inl_8325___inl_8320_if_end_3
__inl_8325___inl_8320_if_end_3:
  %__inl_8325___inl_8320_t11 = load i64, ptr %__inl_8325___inl_8320_var_yr_1
  %__inl_8325___inl_8320_t12 = add i64 0, 0
  %__inl_8325___inl_8320_t13 = icmp sge i64 %__inl_8325___inl_8320_t11, %__inl_8325___inl_8320_t12
  br i1 %__inl_8325___inl_8320_t13, label %__inl_8325___inl_8320_if_then_4, label %__inl_8325___inl_8320_if_else_5
__inl_8325___inl_8320_if_then_4:
  %__inl_8325___inl_8320_t14 = load i64, ptr %__inl_8325___inl_8320_var_yr_1
  store i64 %__inl_8325___inl_8320_t14, ptr %__inl_8325___inl_8320_if_res_10
  br label %__inl_8325___inl_8320_if_end_6
__inl_8325___inl_8320_if_else_5:
  %__inl_8325___inl_8320_t15 = load i64, ptr %__inl_8325___inl_8320_var_yr_1
  %__inl_8325___inl_8320_t16 = add i64 0, 399
  %__inl_8325___inl_8320_t17 = sub i64 %__inl_8325___inl_8320_t15, %__inl_8325___inl_8320_t16
  store i64 %__inl_8325___inl_8320_t17, ptr %__inl_8325___inl_8320_if_res_10
  br label %__inl_8325___inl_8320_if_end_6
__inl_8325___inl_8320_if_end_6:
  %__inl_8325___inl_8320_t18 = load i64, ptr %__inl_8325___inl_8320_if_res_10
  %__inl_8325___inl_8320_t19 = add i64 0, 400
  %__inl_8325___inl_8320_t20 = sdiv i64 %__inl_8325___inl_8320_t18, %__inl_8325___inl_8320_t19
  store i64 %__inl_8325___inl_8320_t20, ptr %__inl_8325___inl_8320_var_era_9
  %__inl_8325___inl_8320_t22 = load i64, ptr %__inl_8325___inl_8320_var_yr_1
  %__inl_8325___inl_8320_t23 = load i64, ptr %__inl_8325___inl_8320_var_era_9
  %__inl_8325___inl_8320_t24 = add i64 0, 400
  %__inl_8325___inl_8320_t25 = mul i64 %__inl_8325___inl_8320_t23, %__inl_8325___inl_8320_t24
  %__inl_8325___inl_8320_t26 = sub i64 %__inl_8325___inl_8320_t22, %__inl_8325___inl_8320_t25
  store i64 %__inl_8325___inl_8320_t26, ptr %__inl_8325___inl_8320_var_yoe_21
  %__inl_8325___inl_8320_t28 = load i64, ptr %__inl_8325___inl_8320_slot_m
  %__inl_8325___inl_8320_t30 = load i64, ptr %__inl_8325___inl_8320_slot_m
  %__inl_8325___inl_8320_t31 = add i64 0, 2
  %__inl_8325___inl_8320_t32 = icmp sgt i64 %__inl_8325___inl_8320_t30, %__inl_8325___inl_8320_t31
  br i1 %__inl_8325___inl_8320_t32, label %__inl_8325___inl_8320_if_then_7, label %__inl_8325___inl_8320_if_else_8
__inl_8325___inl_8320_if_then_7:
  %__inl_8325___inl_8320_t33 = add i64 0, 3
  %__inl_8325___inl_8320_t34 = sub i64 0, %__inl_8325___inl_8320_t33
  store i64 %__inl_8325___inl_8320_t34, ptr %__inl_8325___inl_8320_if_res_29
  br label %__inl_8325___inl_8320_if_end_9
__inl_8325___inl_8320_if_else_8:
  %__inl_8325___inl_8320_t35 = add i64 0, 9
  store i64 %__inl_8325___inl_8320_t35, ptr %__inl_8325___inl_8320_if_res_29
  br label %__inl_8325___inl_8320_if_end_9
__inl_8325___inl_8320_if_end_9:
  %__inl_8325___inl_8320_t36 = load i64, ptr %__inl_8325___inl_8320_if_res_29
  %__inl_8325___inl_8320_t37 = add i64 %__inl_8325___inl_8320_t28, %__inl_8325___inl_8320_t36
  %__inl_8325___inl_8320_t39 = add i64 0, 153
  %__inl_8325___inl_8320_t41 = mul i64 %__inl_8325___inl_8320_t39, %__inl_8325___inl_8320_t37
  %__inl_8325___inl_8320_t42 = add i64 0, 2
  %__inl_8325___inl_8320_t43 = add i64 %__inl_8325___inl_8320_t41, %__inl_8325___inl_8320_t42
  %__inl_8325___inl_8320_t44 = add i64 0, 5
  %__inl_8325___inl_8320_t45 = sdiv i64 %__inl_8325___inl_8320_t43, %__inl_8325___inl_8320_t44
  %__inl_8325___inl_8320_t46 = load i64, ptr %__inl_8325___inl_8320_slot_d
  %__inl_8325___inl_8320_t47 = add i64 %__inl_8325___inl_8320_t45, %__inl_8325___inl_8320_t46
  %__inl_8325___inl_8320_t48 = add i64 0, 1
  %__inl_8325___inl_8320_t49 = sub i64 %__inl_8325___inl_8320_t47, %__inl_8325___inl_8320_t48
  %__inl_8325___inl_8320_t51 = load i64, ptr %__inl_8325___inl_8320_var_yoe_21
  %__inl_8325___inl_8320_t52 = add i64 0, 365
  %__inl_8325___inl_8320_t53 = mul i64 %__inl_8325___inl_8320_t51, %__inl_8325___inl_8320_t52
  %__inl_8325___inl_8320_t54 = load i64, ptr %__inl_8325___inl_8320_var_yoe_21
  %__inl_8325___inl_8320_t55 = add i64 0, 4
  %__inl_8325___inl_8320_t56 = sdiv i64 %__inl_8325___inl_8320_t54, %__inl_8325___inl_8320_t55
  %__inl_8325___inl_8320_t57 = add i64 %__inl_8325___inl_8320_t53, %__inl_8325___inl_8320_t56
  %__inl_8325___inl_8320_t58 = load i64, ptr %__inl_8325___inl_8320_var_yoe_21
  %__inl_8325___inl_8320_t59 = add i64 0, 100
  %__inl_8325___inl_8320_t60 = sdiv i64 %__inl_8325___inl_8320_t58, %__inl_8325___inl_8320_t59
  %__inl_8325___inl_8320_t61 = sub i64 %__inl_8325___inl_8320_t57, %__inl_8325___inl_8320_t60
  %__inl_8325___inl_8320_t63 = add i64 %__inl_8325___inl_8320_t61, %__inl_8325___inl_8320_t49
  %__inl_8325___inl_8320_t64 = load i64, ptr %__inl_8325___inl_8320_var_era_9
  %__inl_8325___inl_8320_t65 = add i64 0, 146097
  %__inl_8325___inl_8320_t66 = mul i64 %__inl_8325___inl_8320_t64, %__inl_8325___inl_8320_t65
  %__inl_8325___inl_8320_t68 = add i64 %__inl_8325___inl_8320_t66, %__inl_8325___inl_8320_t63
  %__inl_8325___inl_8320_t69 = add i64 0, 719468
  %__inl_8325___inl_8320_t70 = sub i64 %__inl_8325___inl_8320_t68, %__inl_8325___inl_8320_t69
  store i64 %__inl_8325___inl_8320_t70, ptr %__inl_8325___inl_8320_res
  br label %__inl_8325___inl_8320_cont
__inl_8325___inl_8320_cont:
  %__inl_8325_t36 = load i64, ptr %__inl_8325___inl_8320_res
  %__inl_8325_t38 = load i64, ptr %__inl_8325_var_lDays_7
  %__inl_8325_t39 = add i64 0, 86400
  %__inl_8325_t40 = mul i64 %__inl_8325_t38, %__inl_8325_t39
  %__inl_8325_t41 = load i64, ptr %__inl_8325_var_lp_1
  %__inl_8325_t42 = add i64 0, 8
  call void @__spec_mem_check_ptr(i64 %__inl_8325_t41)
  %__inl_8325_t43 = call i64 @__spec_mem_load_s32(i64 %__inl_8325_t41, i64 %__inl_8325_t42)
  %__inl_8325_t44 = add i64 0, 3600
  %__inl_8325_t45 = mul i64 %__inl_8325_t43, %__inl_8325_t44
  %__inl_8325_t46 = add i64 %__inl_8325_t40, %__inl_8325_t45
  %__inl_8325_t47 = load i64, ptr %__inl_8325_var_lp_1
  %__inl_8325_t48 = add i64 0, 4
  call void @__spec_mem_check_ptr(i64 %__inl_8325_t47)
  %__inl_8325_t49 = call i64 @__spec_mem_load_s32(i64 %__inl_8325_t47, i64 %__inl_8325_t48)
  %__inl_8325_t50 = add i64 0, 60
  %__inl_8325_t51 = mul i64 %__inl_8325_t49, %__inl_8325_t50
  %__inl_8325_t52 = add i64 %__inl_8325_t46, %__inl_8325_t51
  %__inl_8325_t53 = load i64, ptr %__inl_8325_var_lp_1
  %__inl_8325_t54 = add i64 0, 0
  call void @__spec_mem_check_ptr(i64 %__inl_8325_t53)
  %__inl_8325_t55 = call i64 @__spec_mem_load_s32(i64 %__inl_8325_t53, i64 %__inl_8325_t54)
  %__inl_8325_t56 = add i64 %__inl_8325_t52, %__inl_8325_t55
  %__inl_8325_t59 = add i64 0, 86400
  %__inl_8325_t60 = mul i64 %__inl_8325_t36, %__inl_8325_t59
  %__inl_8325_t61 = load i64, ptr %__inl_8325_var_up_4
  %__inl_8325_t62 = add i64 0, 8
  call void @__spec_mem_check_ptr(i64 %__inl_8325_t61)
  %__inl_8325_t63 = call i64 @__spec_mem_load_s32(i64 %__inl_8325_t61, i64 %__inl_8325_t62)
  %__inl_8325_t64 = add i64 0, 3600
  %__inl_8325_t65 = mul i64 %__inl_8325_t63, %__inl_8325_t64
  %__inl_8325_t66 = add i64 %__inl_8325_t60, %__inl_8325_t65
  %__inl_8325_t67 = load i64, ptr %__inl_8325_var_up_4
  %__inl_8325_t68 = add i64 0, 4
  call void @__spec_mem_check_ptr(i64 %__inl_8325_t67)
  %__inl_8325_t69 = call i64 @__spec_mem_load_s32(i64 %__inl_8325_t67, i64 %__inl_8325_t68)
  %__inl_8325_t70 = add i64 0, 60
  %__inl_8325_t71 = mul i64 %__inl_8325_t69, %__inl_8325_t70
  %__inl_8325_t72 = add i64 %__inl_8325_t66, %__inl_8325_t71
  %__inl_8325_t73 = load i64, ptr %__inl_8325_var_up_4
  %__inl_8325_t74 = add i64 0, 0
  call void @__spec_mem_check_ptr(i64 %__inl_8325_t73)
  %__inl_8325_t75 = call i64 @__spec_mem_load_s32(i64 %__inl_8325_t73, i64 %__inl_8325_t74)
  %__inl_8325_t76 = add i64 %__inl_8325_t72, %__inl_8325_t75
  %__inl_8325_t79 = sub i64 %__inl_8325_t56, %__inl_8325_t76
  store i64 %__inl_8325_t79, ptr %__inl_8325_res
  br label %__inl_8325_cont
__inl_8325_cont:
  %t42 = load i64, ptr %__inl_8325_res
  store i64 %t42, ptr %var_off_26
  br label %if_end_5
if_end_5:
  call void @__spec_mem_free(i64 %t10)
  call void @__spec_mem_free(i64 %t7)
  call void @__spec_mem_free(i64 %t4)
  %t46 = load i64, ptr %var_off_26
  ret i64 %t46
}

