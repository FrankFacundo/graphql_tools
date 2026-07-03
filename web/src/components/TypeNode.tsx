import { Handle, Position, type NodeProps } from 'reactflow';
import type { FieldInfo } from '../lib/schemaModel';

export interface TypeNodeData {
  name: string;
  kind: 'object' | 'query';
  fields: FieldInfo[];
  highlighted: boolean;
  onSelect: (name: string) => void;
}

/** A card that renders a GraphQL object type with its field list. */
export function TypeNode({ data }: NodeProps<TypeNodeData>) {
  return (
    <div className={`gnode ${data.kind} ${data.highlighted ? 'hl' : ''}`}>
      <Handle type="target" position={Position.Left} className="gnode-handle" />
      <div className="gnode-title" onClick={() => data.onSelect(data.name)}>
        <span className="gnode-kind">{data.kind === 'query' ? 'root' : 'type'}</span>
        {data.name}
      </div>
      <div className="gnode-fields">
        {data.fields.map((f) => (
          <div className="gnode-field" key={f.name}>
            <span className="gf-name">{f.name}</span>
            <span className={`gf-type ${f.targetType ? 'ref' : 'scalar'}`}>{f.typeLabel}</span>
          </div>
        ))}
      </div>
      <Handle type="source" position={Position.Right} className="gnode-handle" />
    </div>
  );
}
