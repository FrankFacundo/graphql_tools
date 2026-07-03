// Single source of truth for where the GraphQL API lives.
// In dev, Vite proxies /graphql to http://localhost:4000 (see vite.config.ts).
export const GRAPHQL_ENDPOINT = import.meta.env.VITE_GRAPHQL_ENDPOINT ?? '/graphql';
