import { useState } from 'react';
import { SchemaGraph } from './components/SchemaGraph';
import { QueryRunner } from './components/QueryRunner';

type Tab = 'graph' | 'query';

export function App() {
  const [tab, setTab] = useState<Tab>('graph');

  return (
    <div className="app">
      <header className="topbar">
        <div className="brand">
          <span className="brand-mark">◆</span>
          <span className="brand-name">GraphQL Studio</span>
          <span className="brand-sub">bank schema</span>
        </div>
        <nav className="tabs">
          <button
            className={tab === 'graph' ? 'tab active' : 'tab'}
            onClick={() => setTab('graph')}
          >
            Schema Graph
          </button>
          <button
            className={tab === 'query' ? 'tab active' : 'tab'}
            onClick={() => setTab('query')}
          >
            Query Runner
          </button>
        </nav>
        <a className="endpoint" href="/graphql" target="_blank" rel="noreferrer">
          /graphql ↗
        </a>
      </header>

      <main className="content">
        {/* Keep both mounted so GraphiQL state survives tab switches, but hide the inactive one. */}
        <div style={{ display: tab === 'graph' ? 'block' : 'none', height: '100%' }}>
          <SchemaGraph active={tab === 'graph'} />
        </div>
        <div style={{ display: tab === 'query' ? 'block' : 'none', height: '100%' }}>
          <QueryRunner />
        </div>
      </main>
    </div>
  );
}
