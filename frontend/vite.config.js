import {defineConfig} from 'vite'
import react from '@vitejs/plugin-react'
export default defineConfig({
 plugins:[react()],
 base:'/',
 build:{outDir:'dist'},
 server:{host:'127.0.0.1',proxy:{'/api':'http://127.0.0.1:3700','/account':'http://127.0.0.1:3700'}}
})
