#! Package specdraw:coordinator
#! Self-contained CIMV sub-coordinator for SpecDraw layers, layer groups, and shape ordering.

## Manages the layer/shape tree, visibility toggles, duplication, reordering, and deletion.
Class of ILayersCoordinator is LayersCoordinator{
	replace [String] is namespace: ['specdraw', 'coordinator'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', IntEmitter],
		['base', 'wardrobe', TreeNode],
		['specdraw', 'model', [DrawDoc, DrawLayer, DrawShape, ShapeKind]],
		['specdraw', 'util', SpecDrawIcons],
		['specdraw', 'coordinator', 'interfaces', [IDocHost, ILayersCoordinator]]
	];

	held String is NODE_SHAPE_PREFIX: 'shape:';
	held String is NODE_LAYER_PREFIX: 'layer:';

	local IDocHost is host;
	local Function() is onDeleteSelected: local Function(){};
	local IntEmitter is layersRevEm: (initial: 0);

	## Initializes [LayersCoordinator] backed by [host] and [onDeleteSelected].
	replace Function is init(IDocHost is host, Function() is onDeleteSelected: local Function(){}){
		:host: host;
		:onDeleteSelected: onDeleteSelected;
	}

	replace Function of IntEmitter is layersRevision(){ return layersRevEm; }

	## Increments the layers revision emitter so [LayersView] refreshes its tree.
	Function is bumpRevision(){
		layersRevEm:emit(value: layersRevEm:current() + 1);
	}

	local Function is withActiveDoc(Function(DrawDoc) is action){
		if { !host:hasActiveDoc() } then { return; }
		local DrawDoc is doc: host:currentDoc();
		doc:ensureLayerIds();
		action(doc);
	}

	local Function of String is shapeIconSvg(ShapeKind is kind){
		return match kind when [
			ShapeKind:CIRCLE: { SpecDrawIcons:SHAPE_CIRCLE },
			ShapeKind:POLYGON: { SpecDrawIcons:SHAPE_POLY },
			ShapeKind:CURVE: { SpecDrawIcons:SHAPE_CURVE },
			ShapeKind:IMAGE: { SpecDrawIcons:SHAPE_IMAGE },
			ShapeKind:TEXT: { SpecDrawIcons:SHAPE_TEXT },
			ShapeKind:TEXT_BOX: { SpecDrawIcons:SHAPE_TEXT_BOX },
			else: { SpecDrawIcons:SHAPE_RECT }
		];
	}

	local Function of String is shapeKindLabel(ShapeKind is kind){
		return match kind when [
			ShapeKind:CIRCLE: { 'Circle' },
			ShapeKind:POLYGON: { 'Polygon' },
			ShapeKind:CURVE: { 'Curve' },
			ShapeKind:IMAGE: { 'Image' },
			ShapeKind:TEXT: { 'Text' },
			ShapeKind:TEXT_BOX: { 'Text Box' },
			else: { 'Rectangle' }
		];
	}

	local Function of TreeNode is buildLayerTreeNode(DrawLayer is layer){
		local Array of TreeNode is childNodes: Array();
		local Int is cLen: layer:children:length();
		times cLen { (Int is idx)
			childNodes:add(item: buildLayerTreeNode(layer: layer:children:get(index: cLen - 1 - idx)));
		}
		local Int is sLen: layer:shapes:length();
		times sLen { (Int is idx)
			local DrawShape is s: layer:shapes:get(index: sLen - 1 - idx);
			local String is kindName: shapeKindLabel(kind: s:kind);
			childNodes:add(item: TreeNode(
				id: "{{LayersCoordinator:NODE_SHAPE_PREFIX}}{{s:id}}",
				label: "{{kindName}} #{{s:id}}",
				iconSvg: shapeIconSvg(kind: s:kind),
				hasToggle: true,
				toggled: s:visible
			));
		}
		return TreeNode(
			id: "{{LayersCoordinator:NODE_LAYER_PREFIX}}{{layer:id}}",
			label: layer:name,
			expandable: true,
			expanded: layer:expanded,
			loaded: true,
			iconSvg: if({ layer:isGroup }, { SpecDrawIcons:GROUP }, { SpecDrawIcons:LAYER }),
			hasToggle: true,
			toggled: layer:visible,
			canDropInto: layer:isGroup,
			children: childNodes
		);
	}

	replace Function of Array of TreeNode is layerTreeRoots(){
		local Array of TreeNode is roots: Array();
		withActiveDoc(action: local Function(DrawDoc is doc){
			local Int is n: doc:layers:length();
			times n { (Int is idx)
				roots:add(item: buildLayerTreeNode(layer: doc:layers:get(index: n - 1 - idx)));
			}
		});
		return roots;
	}

	replace Function of String is selectedTreeNodeId(){
		if { !host:hasActiveDoc() } then { return ''; }
		local Int is sid: host:primarySelectedShapeId();
		if { sid > 0 } then { return "{{LayersCoordinator:NODE_SHAPE_PREFIX}}{{sid}}"; }
		local DrawDoc is doc: host:currentDoc();
		doc:ensureLayerIds();
		local DrawLayer is al: doc:findLayerById(layerId: doc:activeLayerId);
		if { al:id > 0 } then { return "{{LayersCoordinator:NODE_LAYER_PREFIX}}{{al:id}}"; }
		return "{{LayersCoordinator:NODE_LAYER_PREFIX}}{{doc:activeLayer():id}}";
	}

	local Function of Int is parseNodeNumId(String is id, String is prefix){
		if { !id:startsWith(prefix: prefix) } then { return -1; }
		local Int is p: prefix:byteLength();
		local Int is end: id:byteLength();
		if { p >= end } then { return -1; }
		local Int is val: 0;
		while { p < end } {
			local Int is ch: id:codePointAt(byteIndex: p, default: -1);
			if { ch < 48 || ch > 57 } then { return -1; }
			val: val * 10 + (ch - 48);
			p: p + 1;
		}
		return val;
	}

	local Function is insertAt[T](Array of T is arr, Int is index, T is item){
		local Int is idx: if({ index < 0 }, { 0 }, { index });
		if { idx >= arr:length() } then {
			arr:add(item: item);
			return;
		}
		arr:add(item: arr:get(index: arr:length() - 1));
		local Int is k: arr:length() - 2;
		while { k > idx } {
			arr:set(index: k, item: arr:get(index: k - 1));
			k: k - 1;
		}
		arr:set(index: idx, item: item);
	}

	replace Function is onTreeSelect(TreeNode is node){
		selectTreeNode(id: node:id);
	}

	replace Function is onTreeToggle(TreeNode is node){
		toggleTreeNodeExpanded(id: node:id, expanded: node:expanded);
	}

	replace Function is onTreeAction(TreeNode is node){
		toggleNodeVisibility(id: node:id);
	}

	replace Function is onTreeReorder(TreeNode is src, TreeNode is dst, Int is zone){
		reorderTreeNode(srcId: src:id, dstId: dst:id, zone: zone);
	}

	replace Function is selectTreeNode(String is id){
		withActiveDoc(action: local Function(DrawDoc is doc){
			local Int is sid: parseNodeNumId(id: id, prefix: LayersCoordinator:NODE_SHAPE_PREFIX);
			if { sid > 0 } then {
				local DrawShape is s: doc:findShapeById(shapeId: sid);
				if { s:id > 0 } then {
					host:setSingleSelection(id: s:id);
					host:setPagePropSelected(selected: false);
					host:syncAllEmitters();
					host:emitStatus(text: "Selected #{{s:id}}");
				}
				return;
			}
			local Int is lid: parseNodeNumId(id: id, prefix: LayersCoordinator:NODE_LAYER_PREFIX);
			if { lid > 0 } then {
				local DrawLayer is layer: doc:findLayerById(layerId: lid);
				if { layer:id > 0 } then {
					doc:activeLayerId: lid;
					times doc:layers:length() { (Int is ri)
						if { doc:layers:get(index: ri):id == lid } then { doc:activeLayerIndex: ri; }
					}
					host:clearSelection();
					host:syncAllEmitters();
				}
			}
		});
	}

	replace Function is toggleTreeNodeExpanded(String is id, Boolean is expanded){
		withActiveDoc(action: local Function(DrawDoc is doc){
			local Int is lid: parseNodeNumId(id: id, prefix: LayersCoordinator:NODE_LAYER_PREFIX);
			if { lid <= 0 } then { return; }
			local DrawLayer is layer: doc:findLayerById(layerId: lid);
			if { layer:id > 0 } then {
				layer:expanded: expanded;
			}
		});
	}

	replace Function is toggleNodeVisibility(String is id){
		withActiveDoc(action: local Function(DrawDoc is doc){
			local Int is sid: parseNodeNumId(id: id, prefix: LayersCoordinator:NODE_SHAPE_PREFIX);
			if { sid > 0 } then {
				local DrawShape is s: doc:findShapeById(shapeId: sid);
				if { s:id > 0 } then {
					host:pushUndoSnapshot(snap: host:captureUndoSnapshot());
					s:visible: !s:visible;
					doc:dirty: true;
					host:syncAllEmitters();
				}
				return;
			}
			local Int is lid: parseNodeNumId(id: id, prefix: LayersCoordinator:NODE_LAYER_PREFIX);
			if { lid > 0 } then {
				local DrawLayer is layer: doc:findLayerById(layerId: lid);
				if { layer:id > 0 } then {
					host:pushUndoSnapshot(snap: host:captureUndoSnapshot());
					layer:visible: !layer:visible;
					doc:dirty: true;
					host:syncAllEmitters();
				}
			}
		});
	}

	replace Function is addLayer(){
		withActiveDoc(action: local Function(DrawDoc is doc){
			host:pushUndoSnapshot(snap: host:captureUndoSnapshot());
			local Int is lid: doc:nextLayerId;
			doc:nextLayerId: doc:nextLayerId + 1;
			local DrawLayer is nl: (id: lid, name: "Layer {{lid}}", visible: true);
			doc:layers:add(item: nl);
			doc:activeLayerId: lid;
			doc:activeLayerIndex: doc:layers:length() - 1;
			doc:dirty: true;
			host:clearSelection();
			host:emitStatus(text: "Added {{nl:name}}");
			host:syncAllEmitters();
		});
	}

	replace Function is addLayerGroup(){
		withActiveDoc(action: local Function(DrawDoc is doc){
			host:pushUndoSnapshot(snap: host:captureUndoSnapshot());
			local Int is lid: doc:nextLayerId;
			doc:nextLayerId: doc:nextLayerId + 1;
			local DrawLayer is grp: (id: lid, name: "Group {{lid}}", visible: true, isGroup: true, expanded: true);
			doc:layers:add(item: grp);
			doc:activeLayerId: lid;
			doc:activeLayerIndex: doc:layers:length() - 1;
			doc:dirty: true;
			host:clearSelection();
			host:emitStatus(text: "Added {{grp:name}}");
			host:syncAllEmitters();
		});
	}

	local Function of DrawLayer is cloneLayerSubtree(DrawLayer is src, DrawDoc is doc){
		local Int is lid: doc:nextLayerId;
		doc:nextLayerId: doc:nextLayerId + 1;
		local DrawLayer is copy: (
			id: lid, name: "{{src:name}} Copy", visible: src:visible, isGroup: src:isGroup, expanded: src:expanded
		);
		src:shapes:each(action: local Function(DrawShape is sh){
			local Int is nsid: doc:nextShapeId;
			doc:nextShapeId: doc:nextShapeId + 1;
			copy:shapes:add(item: sh:cloneWithId(newId: nsid));
		});
		src:children:each(action: local Function(DrawLayer is ch){
			copy:children:add(item: cloneLayerSubtree(src: ch, doc: doc));
		});
		return copy;
	}

	local Function of DrawLayer is findParentLayerOfShape(DrawDoc is doc, Int is shapeId){
		local [DrawLayer] is stack: [];
		doc:layers:each(action: local Function(DrawLayer is l){ stack:push(item: l); });
		while { stack:length() > 0 } {
			local DrawLayer is cur: stack:get(index: stack:length() - 1, default: DrawLayer());
			stack:pop();
			if { indexOfShapeIn(list: cur:shapes, shapeId: shapeId) >= 0 } then { return cur; }
			cur:children:each(action: local Function(DrawLayer is ch){ stack:push(item: ch); });
		}
		return DrawLayer();
	}

	local Function of Array of DrawLayer is findContainerForLayer(DrawDoc is doc, Int is layerId){
		if { indexOfLayerIn(list: doc:layers, layerId: layerId) >= 0 } then { return doc:layers; }
		local [DrawLayer] is stack: [];
		doc:layers:each(action: local Function(DrawLayer is l){ stack:push(item: l); });
		while { stack:length() > 0 } {
			local DrawLayer is cur: stack:get(index: stack:length() - 1, default: DrawLayer());
			stack:pop();
			if { indexOfLayerIn(list: cur:children, layerId: layerId) >= 0 } then { return cur:children; }
			cur:children:each(action: local Function(DrawLayer is ch){ stack:push(item: ch); });
		}
		return Array();
	}

	local Function of Int is indexOfLayerIn(Array of DrawLayer is list, Int is layerId){
		local Int is found: -1;
		times list:length() { (Int is i)
			if { found < 0 && list:get(index: i):id == layerId } then { found: i; }
		}
		return found;
	}

	local Function of Int is indexOfShapeIn(Array of DrawShape is list, Int is shapeId){
		local Int is found: -1;
		times list:length() { (Int is i)
			if { found < 0 && list:get(index: i):id == shapeId } then { found: i; }
		}
		return found;
	}

	replace Function is duplicateSelectedLayerItem(){
		withActiveDoc(action: local Function(DrawDoc is doc){
			local Int is sid: host:primarySelectedShapeId();
			if { sid > 0 } then {
				local DrawLayer is parent: findParentLayerOfShape(doc: doc, shapeId: sid);
				local Int is idx: indexOfShapeIn(list: parent:shapes, shapeId: sid);
				if { parent:id > 0 && idx >= 0 } then {
					host:pushUndoSnapshot(snap: host:captureUndoSnapshot());
					local Int is nsid: doc:nextShapeId;
					doc:nextShapeId: doc:nextShapeId + 1;
					local DrawShape is copy: parent:shapes:get(index: idx):cloneWithId(newId: nsid);
					copy:moveBy(dx: 12, dy: 12);
					insertAt(arr: parent:shapes, index: idx + 1, item: copy);
					host:setSingleSelection(id: nsid);
					doc:dirty: true;
					host:emitStatus(text: "Duplicated shape #{{sid}}");
					host:syncAllEmitters();
				}
				return;
			}
			local Int is lid: doc:activeLayerId;
			local Array of DrawLayer is cont: findContainerForLayer(doc: doc, layerId: lid);
			local Int is lidx: indexOfLayerIn(list: cont, layerId: lid);
			if { lidx >= 0 } then {
				host:pushUndoSnapshot(snap: host:captureUndoSnapshot());
				local DrawLayer is copyL: cloneLayerSubtree(src: cont:get(index: lidx), doc: doc);
				insertAt(arr: cont, index: lidx + 1, item: copyL);
				doc:activeLayerId: copyL:id;
				doc:dirty: true;
				host:emitStatus(text: "Duplicated {{copyL:name}}");
				host:syncAllEmitters();
			}
		});
	}

	local Function is moveSelectedItemStep(Int is dir){
		withActiveDoc(action: local Function(DrawDoc is doc){
			local Int is sid: host:primarySelectedShapeId();
			if { sid > 0 } then {
				local DrawLayer is parent: findParentLayerOfShape(doc: doc, shapeId: sid);
				local Int is idx: indexOfShapeIn(list: parent:shapes, shapeId: sid);
				local Int is nextIdx: idx + dir;
				if { idx >= 0 && nextIdx >= 0 && nextIdx < parent:shapes:length() } then {
					host:pushUndoSnapshot(snap: host:captureUndoSnapshot());
					local DrawShape is item: parent:shapes:get(index: idx);
					parent:shapes:removeAt(index: idx);
					insertAt(arr: parent:shapes, index: nextIdx, item: item);
					doc:dirty: true;
					host:syncAllEmitters();
				}
				return;
			}
			local Int is lid: doc:activeLayerId;
			local Array of DrawLayer is cont: findContainerForLayer(doc: doc, layerId: lid);
			local Int is lidx: indexOfLayerIn(list: cont, layerId: lid);
			local Int is nextL: lidx + dir;
			if { lidx >= 0 && nextL >= 0 && nextL < cont:length() } then {
				host:pushUndoSnapshot(snap: host:captureUndoSnapshot());
				local DrawLayer is itemL: cont:get(index: lidx);
				cont:removeAt(index: lidx);
				insertAt(arr: cont, index: nextL, item: itemL);
				doc:dirty: true;
				host:syncAllEmitters();
			}
		});
	}

	replace Function is moveSelectedLayerItemUp(){ moveSelectedItemStep(dir: 1); }
	replace Function is moveSelectedLayerItemDown(){ moveSelectedItemStep(dir: -1); }

	replace Function is toggleSelectedVisibility(){
		local String is id: selectedTreeNodeId();
		if { id:length() > 0 } then { toggleNodeVisibility(id: id); }
	}

	replace Function is deleteSelectedLayerItem(){
		withActiveDoc(action: local Function(DrawDoc is doc){
			if { host:primarySelectedShapeId() > 0 } then {
				local Function() is delCb: onDeleteSelected;
				delCb();
				return;
			}
			local Int is lid: doc:activeLayerId;
			local Array of DrawLayer is cont: findContainerForLayer(doc: doc, layerId: lid);
			if { cont is doc:layers && doc:layers:length() <= 1 } then {
				host:emitStatus(text: 'Cannot delete the last layer');
				return;
			}
			local Int is lidx: indexOfLayerIn(list: cont, layerId: lid);
			if { lidx >= 0 } then {
				host:pushUndoSnapshot(snap: host:captureUndoSnapshot());
				cont:removeAt(index: lidx);
				if { doc:layers:length() > 0 } then {
					doc:activeLayerIndex: 0;
					doc:activeLayerId: doc:layers:get(index: 0):id;
				}
				doc:dirty: true;
				host:clearSelection();
				host:emitStatus(text: 'Deleted layer');
				host:syncAllEmitters();
			}
		});
	}

	replace Function is reorderTreeNode(String is srcId, String is dstId, Int is zone){
		if { srcId == dstId } then { return; }
		withActiveDoc(action: local Function(DrawDoc is doc){
			local Int is srcSid: parseNodeNumId(id: srcId, prefix: LayersCoordinator:NODE_SHAPE_PREFIX);
			local Int is dstSid: parseNodeNumId(id: dstId, prefix: LayersCoordinator:NODE_SHAPE_PREFIX);
			local Int is srcLid: parseNodeNumId(id: srcId, prefix: LayersCoordinator:NODE_LAYER_PREFIX);
			local Int is dstLid: parseNodeNumId(id: dstId, prefix: LayersCoordinator:NODE_LAYER_PREFIX);
			if { srcSid > 0 } then {
				reorderShapeNode(doc: doc, srcSid: srcSid, dstSid: dstSid, dstLid: dstLid, zone: zone);
				return;
			}
			if { srcLid > 0 && dstLid > 0 } then {
				reorderLayerNode(doc: doc, srcLid: srcLid, dstLid: dstLid, zone: zone);
			}
		});
	}

	local Function is reorderShapeNode(DrawDoc is doc, Int is srcSid, Int is dstSid, Int is dstLid, Int is zone){
		local DrawLayer is srcParent: findParentLayerOfShape(doc: doc, shapeId: srcSid);
		local Int is sIdx: indexOfShapeIn(list: srcParent:shapes, shapeId: srcSid);
		if { sIdx < 0 } then { return; }
		local DrawShape is movingShape: srcParent:shapes:get(index: sIdx);
		if { dstSid > 0 } then {
			local DrawLayer is dstParent: findParentLayerOfShape(doc: doc, shapeId: dstSid);
			local Int is dIdx: indexOfShapeIn(list: dstParent:shapes, shapeId: dstSid);
			if { dIdx < 0 } then { return; }
			host:pushUndoSnapshot(snap: host:captureUndoSnapshot());
			srcParent:shapes:removeAt(index: sIdx);
			local Int is newDIdx: indexOfShapeIn(list: dstParent:shapes, shapeId: dstSid);
			local Int is insIdx: if({ zone > 0 }, { newDIdx + 1 }, { newDIdx });
			insertAt(arr: dstParent:shapes, index: insIdx, item: movingShape);
			doc:dirty: true;
			host:syncAllEmitters();
			return;
		}
		if { dstLid > 0 } then {
			local DrawLayer is dstLayer: doc:findLayerById(layerId: dstLid);
			if { dstLayer:id > 0 && !dstLayer:isGroup } then {
				host:pushUndoSnapshot(snap: host:captureUndoSnapshot());
				srcParent:shapes:removeAt(index: sIdx);
				dstLayer:shapes:add(item: movingShape);
				doc:dirty: true;
				host:syncAllEmitters();
			}
		}
	}

	local Function is reorderLayerNode(DrawDoc is doc, Int is srcLid, Int is dstLid, Int is zone){
		local DrawLayer is srcLayer: doc:findLayerById(layerId: srcLid);
		local DrawLayer is dstLayer: doc:findLayerById(layerId: dstLid);
		if { srcLayer:id <= 0 || dstLayer:id <= 0 } then { return; }
		if { srcLayer:findLayerById(layerId: dstLid):id > 0 } then { return; }
		local Array of DrawLayer is srcCont: findContainerForLayer(doc: doc, layerId: srcLid);
		local Int is sIdx: indexOfLayerIn(list: srcCont, layerId: srcLid);
		if { sIdx < 0 } then { return; }
		if { zone == 0 && dstLayer:isGroup } then {
			host:pushUndoSnapshot(snap: host:captureUndoSnapshot());
			srcCont:removeAt(index: sIdx);
			dstLayer:children:add(item: srcLayer);
			dstLayer:expanded: true;
			doc:dirty: true;
			host:syncAllEmitters();
			return;
		}
		local Array of DrawLayer is dstCont: findContainerForLayer(doc: doc, layerId: dstLid);
		local Int is dIdx: indexOfLayerIn(list: dstCont, layerId: dstLid);
		if { dIdx < 0 } then { return; }
		host:pushUndoSnapshot(snap: host:captureUndoSnapshot());
		srcCont:removeAt(index: sIdx);
		local Int is newDIdx: indexOfLayerIn(list: dstCont, layerId: dstLid);
		local Int is insIdx: if({ zone > 0 }, { newDIdx + 1 }, { newDIdx });
		insertAt(arr: dstCont, index: insIdx, item: srcLayer);
		doc:dirty: true;
		host:syncAllEmitters();
	}
}
