import { useCallback, useEffect, useMemo, useState } from 'react';
import ReactFlow, {
  Background,
  Controls,
  MiniMap,
  MarkerType,
  type Node,
  type Edge,
  useNodesState,
  useEdgesState,
} from 'reactflow';
import 'reactflow/dist/style.css';
import dagre from 'dagre';
import { fetchSchema, buildModel, type SchemaModel } from '../lib/schemaModel';
import { TypeNode, type TypeNodeData } from './TypeNode';

const nodeTypes = { gtype: TypeNode };

const NODE_WIDTH = 240;
const ROW_HEIGHT = 22;
const HEADER = 46;

function layout(model: SchemaModel, selected: string | null): { nodes: Node<TypeNodeData>[]; edges: Edge[] } {
  const g = new dagre.graphlib.Graph();
  g.setGraph({ rankdir: 'LR', nodesep: 40, ranksep: 120, marginx: 20, marginy: 20 });
  g.setDefaultEdgeLabel(() => ({}));

  const heightOf = (fields: number) => HEADER + fields * ROW_HEIGHT + 12;

  for (const n of model.nodes) {
    g.setNode(n.name, { width: NODE_WIDTH, height: heightOf(n.fields.length) });
  }
  for (const e of model.edges) g.setEdge(e.source, e.target);

  dagre.layout(g);

  const neighbors = new Set<string>();
  if (selected) {
    neighbors.add(selected);
    for (const e of model.edges) {
      if (e.source === selected) neighbors.add(e.target);
      if (e.target === selected) neighbors.add(e.source);
    }
  }

  const nodes: Node<TypeNodeData>[] = model.nodes.map((n) => {
    const pos = g.node(n.name);
    return {
      id: n.name,
      type: 'gtype',
      position: { x: pos.x - NODE_WIDTH / 2, y: pos.y - heightOf(n.fields.length) / 2 },
      data: {
        name: n.name,
        kind: n.kind,
        fields: n.fields,
        highlighted: selected ? neighbors.has(n.name) : false,
        onSelect: () => {},
      },
    };
  });

  const edges: Edge[] = model.edges.map((e) => {
    const active = selected ? e.source === selected || e.target === selected : false;
    return {
      id: e.id,
      source: e.source,
      target: e.target,
      label: e.label,
      animated: active,
      style: {
        stroke: active ? '#7c5cff' : '#4a4a5a',
        strokeWidth: active ? 2 : 1,
        opacity: selected && !active ? 0.15 : 1,
      },
      labelStyle: { fill: '#9aa', fontSize: 10 },
      labelBgStyle: { fill: '#1b1b24', opacity: 0.8 },
      markerEnd: { type: MarkerType.ArrowClosed, color: active ? '#7c5cff' : '#4a4a5a' },
    };
  });

  return { nodes, edges };
}

export function SchemaGraph({ active }: { active: boolean }) {
  const [model, setModel] = useState<SchemaModel | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [selected, setSelected] = useState<string | null>(null);
  const [nodes, setNodes, onNodesChange] = useNodesState<TypeNodeData>([]);
  const [edges, setEdges, onEdgesChange] = useEdgesState([]);

  useEffect(() => {
    let cancelled = false;
    fetchSchema()
      .then((schema) => !cancelled && setModel(buildModel(schema)))
      .catch((e) => !cancelled && setError(String(e)));
    return () => {
      cancelled = true;
    };
  }, []);

  const relayout = useCallback(
    (m: SchemaModel, sel: string | null) => {
      const laid = layout(m, sel);
      // wire up the per-node select callback
      laid.nodes.forEach((n) => (n.data.onSelect = (name: string) => setSelected((cur) => (cur === name ? null : name))));
      setNodes(laid.nodes);
      setEdges(laid.edges);
    },
    [setNodes, setEdges]
  );

  useEffect(() => {
    if (model) relayout(model, selected);
  }, [model, selected, relayout]);

  const stats = useMemo(() => {
    if (!model) return null;
    return { types: model.nodes.length, relations: model.edges.length };
  }, [model]);

  if (error) {
    return (
      <div className="pane-message error">
        <h3>Couldn’t load the schema</h3>
        <p>{error}</p>
        <p className="hint">Is the Python GraphQL server running on port 4000?</p>
      </div>
    );
  }
  if (!model) return <div className="pane-message">Loading schema…</div>;

  return (
    <div className="graph-wrap">
      <div className="graph-sidebar">
        <h3>Types</h3>
        <p className="muted">
          {stats?.types} types · {stats?.relations} relations
        </p>
        <ul className="type-list">
          {model.nodes.map((n) => (
            <li
              key={n.name}
              className={selected === n.name ? 'active' : ''}
              onClick={() => setSelected((cur) => (cur === n.name ? null : n.name))}
            >
              <span className={`dot ${n.kind}`} />
              {n.name}
              <span className="count">{n.fields.length}</span>
            </li>
          ))}
        </ul>
        {selected && (
          <button className="clear-btn" onClick={() => setSelected(null)}>
            Clear focus
          </button>
        )}
      </div>
      <div className="graph-canvas">
        <ReactFlow
          nodes={nodes}
          edges={edges}
          onNodesChange={onNodesChange}
          onEdgesChange={onEdgesChange}
          nodeTypes={nodeTypes}
          fitView
          minZoom={0.2}
          proOptions={{ hideAttribution: true }}
        >
          <Background color="#2a2a35" gap={20} />
          <Controls />
          <MiniMap
            nodeColor={(n) => ((n.data as TypeNodeData)?.kind === 'query' ? '#7c5cff' : '#3a3a48')}
            maskColor="rgba(10,10,14,0.7)"
            pannable
          />
        </ReactFlow>
      </div>
    </div>
  );
}
