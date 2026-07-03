import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// The GraphQL API runs on :4000. We proxy /graphql through the Vite dev
// server so the web app can talk to it same-origin (no CORS surprises).
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      '/graphql': {
        target: 'http://localhost:4000',
        changeOrigin: true,
      },
    },
  },
});
