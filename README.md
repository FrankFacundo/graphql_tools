# GraphQL Studio — "DBeaver for GraphQL"

An end-to-end playground that goes **SQL tables → GraphQL layer → visual UI**:

1. **SQL tables** — a small banking schema (SQLite), modeled on the
   [`bank_lab`](../bank_lab) data dictionary, filled with reproducible synthetic data.
2. **GraphQL layer** — a Python [Strawberry](https://strawberry.rocks) API over those tables.
3. **Schema Graph UI** — an interactive graph of GraphQL types and their relationships.
4. **Query Runner UI** — an embedded GraphiQL IDE to execute queries.

The backend is **Python**; only the frontend is TypeScript.

```
┌────────────┐    introspection + queries    ┌──────────────────────────┐
│  web (TS)  │  ───────────────────────────▶ │  backend (Python)        │
│  Vite +    │      /graphql (proxied)       │  Strawberry + Starlette  │
│  React     │                               │        │                 │
│  • Graph   │                               │     SQLite (bank.db)     │
│  • Runner  │                               └──────────────────────────┘
└────────────┘
```

## Layout

```
backend/            Python GraphQL backend
  schema.sql          banking DDL (party, account, transaction, ...)
  db.py               SQLite connection helpers
  seed.py             reproducible synthetic-data generator
  gql_schema.py       Strawberry types + resolvers over the tables
  server.py           ASGI app: GraphQL API + GraphiQL on /graphql
  data/bank.db        generated SQLite database (git-ignored)
web/                React + TypeScript app (the "DBeaver for GraphQL")
  src/components/SchemaGraph.tsx   type/relationship graph (React Flow + dagre)
  src/components/QueryRunner.tsx   embedded GraphiQL
  src/lib/schemaModel.ts           introspection → nodes/edges
Makefile            dev orchestration
```

## Quick start

Requires **Python 3.10+** and **Node 18+**.

```bash
# 1. Install backend (venv) + frontend, and seed the database
make setup

# 2. In one terminal — GraphQL API + GraphiQL on http://localhost:4000/graphql
make backend

# 3. In another terminal — the UI on http://localhost:5173
make web
```

Then open **http://localhost:5173**:

- **Schema Graph** tab — every GraphQL type as a card; edges are field relationships.
  Click a type (canvas or sidebar) to focus its neighborhood.
- **Query Runner** tab — a full GraphiQL IDE (docs explorer, autocomplete, history).

> `make dev` runs both together in a single terminal.

## Manual commands (no Make)

```bash
python3 -m venv .venv && .venv/bin/pip install -r backend/requirements.txt
npm install

.venv/bin/python -m backend.seed          # (re)generate data/bank.db
.venv/bin/python -m backend.server         # API on :4000
npm run dev:web                            # UI on :5173
```

## Configuration

| Variable          | Where     | Default | Purpose                                  |
| ----------------- | --------- | ------- | ---------------------------------------- |
| `N_PARTIES`       | `seed.py` | `40`    | number of parties to generate            |
| `N_TRANSACTIONS`  | `seed.py` | `300`   | number of transactions to generate       |
| `SEED`            | `seed.py` | `42`    | PRNG seed (determinism)                  |
| `PORT`            | `server`  | `4000`  | GraphQL server port                      |
| `DB_PATH`         | both      | `backend/data/bank.db` | SQLite file location      |

Regenerate a bigger dataset, for example:

```bash
N_PARTIES=200 N_TRANSACTIONS=2000 .venv/bin/python -m backend.seed
```

## The data model

`party` ─┬─ `party_name` · `party_tax_identity`
         └─ `account_party_role` ─ `account` ─┬─ `account_identifier`
                                              ├─ `account_balance_state`
                                              └─ `transaction_entry` ─ `transaction_header`

Every table is projected onto a GraphQL type with its relationships resolved as
nested fields (e.g. `Party.accountRoles[].account.balance.postedBalance`).

## Example query

```graphql
query {
  accounts(limit: 5) {
    accountNumber
    currency
    balance { postedBalance pendingBalance }
    partyRoles {
      roleType
      party { displayName type }
    }
  }
}
```
