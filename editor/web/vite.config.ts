import react from '@vitejs/plugin-react';
import {defineConfig} from 'vite';

// npm run build grava em ../site, que vai no repositório: quem só usa o editor não precisa do Node
export default defineConfig({plugins: [react()], build: {outDir: '../site', emptyOutDir: true}});
