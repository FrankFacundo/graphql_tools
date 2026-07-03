import { useMemo } from 'react';
import { GraphiQL } from 'graphiql';
import { createGraphiQLFetcher } from '@graphiql/toolkit';
import 'graphiql/graphiql.css';
import { GRAPHQL_ENDPOINT } from '../config';

const DEFAULT_QUERY = `# Explore the bank GraphQL API.
# Cmd/Ctrl-Enter runs the query. Try the docs explorer on the right.

query TopAccounts {
  accounts(limit: 5) {
    accountNumber
    currency
    type
    balance {
      postedBalance
      pendingBalance
    }
    partyRoles {
      roleType
      party {
        displayName
        type
      }
    }
  }
}
`;

/** GraphiQL IDE bound to our GraphQL endpoint — the "run queries" surface. */
export function QueryRunner() {
  const fetcher = useMemo(() => createGraphiQLFetcher({ url: GRAPHQL_ENDPOINT }), []);
  return (
    <div className="graphiql-host">
      <GraphiQL fetcher={fetcher} defaultQuery={DEFAULT_QUERY} />
    </div>
  );
}
