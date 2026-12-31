import {defineConfig} from '@playwright/test'
export default defineConfig({testDir:'./browser',workers:1,timeout:480000,expect:{timeout:180000},use:{channel:'chrome',baseURL:'http://127.0.0.1:3000',trace:'off',screenshot:'off'}})
