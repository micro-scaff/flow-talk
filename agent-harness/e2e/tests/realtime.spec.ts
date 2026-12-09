import { randomUUID } from "node:crypto";

import { expect, test } from "@playwright/test";
import type { APIRequestContext, Page, WebSocket as PlaywrightWebSocket } from "@playwright/test";

interface TestAccount {
  id: number;
  username: string;
  password: string;
  token: string;
}

interface MessageEvent {
  type: string;
  payload?: { conversation_id?: number; content?: { text?: string } };
}

declare global {
  interface Window {
    flowTalkE2ESocket?: WebSocket;
  }
}

async function register(request: APIRequestContext, role: string): Promise<TestAccount> {
  const username = `e2e-${role}-${randomUUID().slice(0, 8)}`;
  const password = randomUUID();
  const response = await request.post("/api/auth/register", {
    data: { username, password }
  });
  expect(response.status(), `注册测试账号 ${role}`).toBe(200);
  const { data } = await response.json();

  return { id: data.user.id, username, password, token: data.token };
}

async function login(page: Page, account: TestAccount): Promise<void> {
  await page.goto("/login", { waitUntil: "domcontentloaded" });
  await page.getByPlaceholder("请输入账号").fill(account.username);
  await page.getByPlaceholder("请输入密码").fill(account.password);
  await page.getByRole("button", { name: /登录$/ }).click();
  await page.waitForURL(url => url.pathname === "/");
}

function realtimeSocket(page: Page): Promise<PlaywrightWebSocket> {
  return page.waitForEvent("websocket", socket => new URL(socket.url()).pathname === "/api/ws");
}

async function openConversation(page: Page, conversationID: number): Promise<PlaywrightWebSocket> {
  const [socket] = await Promise.all([
    realtimeSocket(page),
    page.goto(`/conversations/${conversationID}`, { waitUntil: "domcontentloaded" })
  ]);
  await expect(page.getByLabel("实时连接状态：实时在线")).toBeVisible();
  return socket;
}

function messageFrame(type: string, conversationID: number, text: string) {
  return ({ payload }: { payload: string | Buffer }) => {
    const event = JSON.parse(payload.toString()) as MessageEvent;
    return event.type === type && event.payload?.conversation_id === conversationID &&
      event.payload.content?.text === text;
  };
}

async function sendAndReceive(
  sender: Page,
  senderSocket: PlaywrightWebSocket,
  recipient: Page,
  recipientSocket: PlaywrightWebSocket,
  conversationID: number,
  text: string
): Promise<void> {
  await sender.getByLabel("流言内容").fill(text);
  await Promise.all([
    senderSocket.waitForEvent("framesent", messageFrame("message.send", conversationID, text)),
    recipientSocket.waitForEvent("framereceived", messageFrame("message.deliver", conversationID, text)),
    sender.getByRole("button", { name: "发送消息" }).click()
  ]);
  await expect(recipient.locator(".flow-message-row").getByText(text, { exact: true })).toBeVisible();
}

test("两个账号通过真实 WebSocket 收发消息并在接收端断线后恢复", async ({ page: sender, browser, request, baseURL }) => {
  const alice = await register(request, "alice");
  const bob = await register(request, "bob");
  const response = await request.post("/api/conversations/direct", {
    headers: { Authorization: `Bearer ${alice.token}` },
    data: { target_user_id: bob.id }
  });
  expect(response.status(), "创建测试单聊").toBe(200);
  const { data: { id: conversationID } } = await response.json();

  const recipientContext = await browser.newContext({ baseURL });
  try {
    for (const context of [sender.context(), recipientContext]) {
      await context.route("**/*", route => new URL(route.request().url()).origin === baseURL
        ? route.continue()
        : route.abort());
    }
    const recipient = await recipientContext.newPage();
    await recipient.addInitScript(() => {
      const NativeWebSocket = window.WebSocket;
      window.WebSocket = class extends NativeWebSocket {
        constructor(url: string | URL, protocols?: string | string[]) {
          super(url, protocols);
          if (new URL(this.url).pathname === "/api/ws") {
            window.flowTalkE2ESocket = this;
          }
        }
      };
    });

    await Promise.all([login(sender, alice), login(recipient, bob)]);
    const [senderSocket, recipientSocket] = await Promise.all([
      openConversation(sender, conversationID),
      openConversation(recipient, conversationID)
    ]);

    const first = `实时收发 ${randomUUID()}`;
    await sendAndReceive(sender, senderSocket, recipient, recipientSocket, conversationID, first);

    const [reconnected] = await Promise.all([
      realtimeSocket(recipient),
      recipientSocket.waitForEvent("close"),
      recipient.evaluate(() => {
        const socket = window.flowTalkE2ESocket;
        if (socket?.readyState !== WebSocket.OPEN) {
          throw new Error("接收端没有可断开的实时连接");
        }
        socket.close(1000, "e2e reconnect");
      })
    ]);
    await expect(recipient.getByLabel("实时连接状态：实时在线")).toBeVisible();

    const second = `重连后收发 ${randomUUID()}`;
    await sendAndReceive(sender, senderSocket, recipient, reconnected, conversationID, second);
    await expect(recipient.locator(".flow-message-row").getByText(first, { exact: true })).toHaveCount(1);
  } finally {
    await recipientContext.close();
  }
});
