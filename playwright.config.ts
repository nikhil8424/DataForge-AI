import {defineConfig} from '@playwright/test'
export default defineConfig({testDir:'./browser',workers:1,timeout:480000,expect:{timeout:process.env.OMNI_FINAL==="1"?180000:20000},use:{channel:'chrome',baseURL:process.env.OMNI_BASE||(process.env.OMNI_FINAL==='1'?'http://127.0.0.1:3000':'http://127.0.0.1:3012'),trace:'off',screenshot:'off'}})
