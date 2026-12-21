import { defineConfig } from '@playwright/test'
import dotenv from 'dotenv'

dotenv.config({ path: '.env.e2e' })

const API_URL = process.env.E2E_API_URL
const BASE_URL = process.env.E2E_BASE_URL || 'http://127.0.0.1:5174'

if (!API_URL) {
  throw new Error('Для Playwright задайте E2E_API_URL в .env.e2e.')
}
if (process.env.E2E_DATABASE_ISOLATED !== 'true') {
  throw new Error('Для Playwright задайте E2E_DATABASE_ISOLATED=true для отдельной тестовой базы.')
}

export default defineConfig({
  testDir: './e2e',
  workers: 1,
  fullyParallel: false,
  timeout: 60_000,
  expect: { timeout: 15_000 },
  retries: 0,
  globalSetup: './e2e/global-setup.js',
  globalTeardown: './e2e/global-teardown.js',
  webServer: {
    command: 'npm run dev -- --host 127.0.0.1 --port 5174 --strictPort',
    url: `${BASE_URL}/login`,
    reuseExistingServer: false,
    timeout: 30_000,
    env: {
      ...process.env,
      VITE_API_PROXY_TARGET: API_URL,
    },
  },
  use: {
    baseURL: BASE_URL,
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
  },
  reporter: [['list'], ['html', { outputFolder: 'playwright-report', open: 'never' }]],
  metadata: { apiUrl: API_URL },
})
