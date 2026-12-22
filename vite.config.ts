import {defineConfig} from 'vite'

export default defineConfig({
  // Workers can start well after the page. Never bind them to a transient optimizer URL.
  optimizeDeps: {exclude: ['@mediapipe/tasks-vision']},
  worker: {format: 'es'},
  server: {
    host: '127.0.0.1',
    fs: {deny: ['.env','.env.*','*.{crt,pem}','**/.git/**','**/projects/**','**/review/**','**/*.blend','**/workshop/**']},
    watch: {ignored: ['**/review/**','**/projects/**']},
  },
  preview: {host: '127.0.0.1'}
})
