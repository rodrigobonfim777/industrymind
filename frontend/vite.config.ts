import { defineConfig } from 'vite';

const api = 'http://127.0.0.1:8000';

export default defineConfig({
  base: '/app/',
  server: {
    proxy: {
      '/empresas': api,
      '/motores': api,
      '/modelo': api,
      '/previsoes': api,
      '/analises': api,
    },
  },
});
