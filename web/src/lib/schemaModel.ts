import {
  buildClientSchema,
  getIntrospectionQuery,
  getNamedType,
  isObjectType,
  isEnumType,
  isScalarType,
  type GraphQLSchema,
  type GraphQLObjectType,
  type IntrospectionQuery,
} from 'graphql';
import { GRAPHQL_ENDPOINT } from '../config';

export interface FieldInfo {
  name: string;
  typeLabel: string; // e.g. "[Account!]!"
  targetType: string | null; // named object type this field points to, if any
  isList: boolean;
}

export interface TypeNode {
  name: string;
  kind: 'object' | 'query';
  fields: FieldInfo[];
}

export interface RelationEdge {
  id: string;
  source: string;
  target: string;
  label: string;
  isList: boolean;
}

export interface SchemaModel {
  nodes: TypeNode[];
  edges: RelationEdge[];
}

/** Fetch the live schema from the running GraphQL server via introspection. */
export async function fetchSchema(): Promise<GraphQLSchema> {
  const res = await fetch(GRAPHQL_ENDPOINT, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ query: getIntrospectionQuery() }),
  });
  if (!res.ok) throw new Error(`Introspection failed: HTTP ${res.status}`);
  const json = (await res.json()) as { data: IntrospectionQuery; errors?: unknown };
  if (json.errors) throw new Error('Introspection returned errors: ' + JSON.stringify(json.errors));
  return buildClientSchema(json.data);
}

function typeLabel(type: any): string {
  // Reconstruct SDL-ish wrappers (NonNull / List) around the named type.
  if (type.ofType && type.constructor.name === 'GraphQLNonNull') return `${typeLabel(type.ofType)}!`;
  if (type.ofType && type.constructor.name === 'GraphQLList') return `[${typeLabel(type.ofType)}]`;
  return type.name;
}

function isListType(type: any): boolean {
  let t = type;
  while (t?.ofType) {
    if (t.constructor.name === 'GraphQLList') return true;
    t = t.ofType;
  }
  return false;
}

/** Turn a schema into a node/edge model of object types and their relationships. */
export function buildModel(schema: GraphQLSchema): SchemaModel {
  const typeMap = schema.getTypeMap();
  const objectTypes: GraphQLObjectType[] = [];

  for (const t of Object.values(typeMap)) {
    if (t.name.startsWith('__')) continue; // introspection types
    if (t.name === 'Mutation' || t.name === 'Subscription') continue;
    if (isObjectType(t)) objectTypes.push(t);
  }

  const objectNames = new Set(objectTypes.map((t) => t.name));
  const nodes: TypeNode[] = [];
  const edges: RelationEdge[] = [];
  const seenEdge = new Set<string>();

  for (const type of objectTypes) {
    const fields: FieldInfo[] = [];
    for (const field of Object.values(type.getFields())) {
      const named = getNamedType(field.type);
      const target = objectNames.has(named.name) ? named.name : null;
      const list = isListType(field.type);
      fields.push({
        name: field.name,
        typeLabel: typeLabel(field.type),
        targetType: target,
        isList: list,
      });

      if (target && target !== type.name) {
        const id = `${type.name}->${target}:${field.name}`;
        if (!seenEdge.has(id)) {
          seenEdge.add(id);
          edges.push({ id, source: type.name, target, label: field.name, isList: list });
        }
      }
    }
    nodes.push({
      name: type.name,
      kind: type.name === 'Query' ? 'query' : 'object',
      fields,
    });
  }

  return { nodes, edges };
}

/** Small helper for the field-type coloring in the UI. */
export function scalarKind(schema: GraphQLSchema, typeName: string): 'scalar' | 'enum' | 'object' | 'other' {
  const t = schema.getType(typeName);
  if (!t) return 'other';
  if (isScalarType(t)) return 'scalar';
  if (isEnumType(t)) return 'enum';
  if (isObjectType(t)) return 'object';
  return 'other';
}
