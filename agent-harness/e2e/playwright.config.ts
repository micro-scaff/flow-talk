import { defineConfig } from "@playwright/test";

const baseURL = new URL(process.env.FLOW_TALK_E2E_BASE_URL ?? "http://127.0.0.1:4173");
const loopbackHosts = ["127.0.0.1", "localhost", "[::1]"];

if (baseURL.protocol !== "http:" || !loopbackHosts.includes(baseURL.hostname)) {
  throw new Error("FLOW_TALK_E2E_BASE_URL 必须指向本机隔离的 Flow Talk 联调服务");
}

export default defineConfig({
  testDir: "./tests",
  timeout: 60_000,
  use: {
    baseURL: baseURL.origin,
    browserName: "chromium",
    channel: process.env.FLOW_TALK_E2E_BROWSER_CHANNEL || undefined,
    actionTimeout: 15_000,
    trace: "off",
    screenshot: "off",
    video: "off"
  }
});
