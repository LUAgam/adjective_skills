---
name: playwright-deep-page-capture
description: Use this skill when you need to collect a web page's current browser-accessible information with Playwright for AI analysis, element定位, UI复盘, iframe/DOM/网络/状态采集, or page-understanding diagnostics. This skill captures the current page, all frames, visual screenshots, structured DOM/control data, network responses/HAR, storage state, and safe interaction states. It does not claim to capture backend databases or inaccessible site-wide data.
---

# Playwright Deep Page Capture Skill

## 1. 目标

使用 Playwright 采集“当前浏览器会话可访问范围内”的页面信息，输出可复盘、可定位、可供 AI 分析的页面诊断包。

该 Skill 适用于：

- 理解当前页面真实渲染结果；
- 定位按钮、输入框、菜单、iframe、弹窗、Tab、表格等元素；
- 分析页面数据来源，包括 DOM、接口响应、本地状态；
- 复盘复杂页面，例如 iframe 编辑器、Canvas/SVG 编辑器、后台管理系统、低代码页面；
- 为后续自动化测试、页面分析、Bug 复现、需求理解提供完整上下文。

不要宣称“采集网站全部信息”。准确表述应为：

> 采集当前账号权限、当前浏览器会话、当前页面及安全可触发交互范围内的多层信息。

---

## 2. 采集边界

| 类型 | 是否覆盖 | 说明 |
|---|---:|---|
| 当前页面可见内容 | 是 | 通过截图、可见文本、Accessibility Tree 采集 |
| 当前页面隐藏 DOM | 是 | 通过 DOM、textContent、属性采集 |
| iframe 内容 | 是 | 必须遍历 `page.frames()`，作为独立页面采集 |
| 接口返回数据 | 是 | 通过 response 监听、HAR 采集 |
| WebSocket 消息 | 部分 | 可采集文本帧；二进制帧需要额外解码 |
| localStorage/sessionStorage/cookies | 是 | 当前 origin 范围内可采集 |
| IndexedDB | 部分 | 默认采库/表摘要；深度内容采集需谨慎 |
| Canvas/WebGL 内部语义 | 不保证 | 默认截图/dataURL；优先查找导出 API 或网络数据 |
| Shadow DOM | 是 | 需要单独递归采集 |
| 未访问页面 | 不默认覆盖 | 只有 site 模式下通过链接发现有限爬取 |
| 后端数据库全部数据 | 否 | 浏览器侧无法直接获取 |
| 未触发交互才返回的数据 | 不默认覆盖 | 需要安全交互策略 |

---

## 3. 模式

默认使用 `deep`。

| 模式 | 用途 | 覆盖范围 |
|---|---|---|
| `quick` | 快速理解当前页面 | 截图、主 frame 文本、DOM、控件、链接 |
| `deep` | 当前页面深度诊断 | quick + 所有 iframe + 网络/HAR + storage + Shadow DOM + Canvas/SVG + 安全交互 |
| `site` | 站点级有限采集 | deep + 同域链接发现 + 深度限制爬取 |

---

## 4. 输出目录结构

推荐输出为 artifact 包：

```text
artifacts/
  manifest.json
  summary.md
  page-snapshot.json
  raw/
    main.html
    frame-0.html
    frame-1.html
  frames/
    frame-0.json
    frame-1.json
  screenshots/
    viewport.png
    full-page.png
    iframe-0.png
    element-*.png
    interaction-*.png
  network/
    network-events.json
    network.har
    websocket-events.json
    failed-requests.json
  storage/
    storage-state.json
    local-session-storage.json
    indexeddb-summary.json
  accessibility/
    accessibility.json
  interactions/
    interaction-snapshots.json
```

---

## 5. 硬规则

### 5.1 必须采集所有 frame

不能只使用 `page.content()` 或 `document.body.innerText`。只要页面存在 iframe，必须遍历：

```ts
for (const frame of page.frames()) {
  // collect frame content independently
}
```

尤其是类似 `iframe#tfKetcher` 的编辑器，主页面 DOM 只包含 iframe 标签，不代表 iframe 内部状态。

### 5.2 必须采集网络层

如果目标是完整理解页面，必须采集至少一种网络数据：

- `page.on('response')`；
- HAR；
- WebSocket frames。

DOM 是渲染结果，不等于接口原始数据。

### 5.3 必须采集控件状态

`innerText` 不包含 input/select/textarea 的真实值。必须结构化采集：

- `value`；
- `checked`；
- `selected`；
- `disabled`；
- `readonly`；
- `placeholder`；
- `title`；
- `aria-*`；
- bounding box。

### 5.4 必须采集可视层

至少保存：

- viewport screenshot；
- fullPage screenshot；
- iframe screenshot；
- 关键元素 screenshot。

### 5.5 必须记录限制

最终 `summary.md` 和 `manifest.json` 必须包含 `limitations`，说明未覆盖内容，避免误判为“全量网站数据”。

---

## 6. 安全交互规则

在 deep/site 模式中，可以尝试安全交互以发现隐藏状态，但必须跳过危险动作。

默认跳过包含以下文本或属性的按钮/链接：

```ts
const dangerousWords = [
  '删除', '移除', '提交', '保存', '发布', '支付', '确认', '发送', '注销', '退出', '清空', '重置',
  'delete', 'remove', 'submit', 'save', 'publish', 'pay', 'confirm', 'send', 'logout', 'reset',
];
```

默认允许尝试：

- Tab 切换；
- 展开/收起；
- 菜单打开；
- 下拉框展开；
- 弹窗打开但不提交；
- 分页预览，需避免触发写操作；
- 内部滚动容器滚动；
- 表格行详情打开，需避免保存/删除/提交。

---

## 7. 推荐实现骨架

### 7.1 启动上下文与监听网络

```ts
import { chromium, Browser, BrowserContext, Page, Frame } from 'playwright';
import fs from 'node:fs/promises';
import path from 'node:path';

async function ensureDir(dir: string) {
  await fs.mkdir(dir, { recursive: true });
}

async function writeJson(file: string, data: unknown) {
  await ensureDir(path.dirname(file));
  await fs.writeFile(file, JSON.stringify(data, null, 2), 'utf-8');
}

async function writeText(file: string, data: string) {
  await ensureDir(path.dirname(file));
  await fs.writeFile(file, data, 'utf-8');
}

async function createCaptureContext(browser: Browser, artifactDir: string) {
  const context = await browser.newContext({
    recordHar: {
      path: path.join(artifactDir, 'network/network.har'),
      content: 'embed',
    },
    viewport: { width: 1440, height: 1200 },
  });

  const page = await context.newPage();

  const networkEvents: any[] = [];
  const failedRequests: any[] = [];
  const consoleEvents: any[] = [];
  const pageErrors: any[] = [];
  const websocketEvents: any[] = [];

  page.on('response', async (res) => {
    const req = res.request();
    const headers = res.headers();
    const contentType = headers['content-type'] || '';

    let body: string | null = null;
    if (
      contentType.includes('application/json') ||
      contentType.includes('text/') ||
      contentType.includes('xml') ||
      contentType.includes('html')
    ) {
      body = await res.text().catch(() => null);
    }

    networkEvents.push({
      url: res.url(),
      status: res.status(),
      method: req.method(),
      requestPostData: req.postData(),
      contentType,
      headers,
      body,
    });
  });

  page.on('requestfailed', (req) => {
    failedRequests.push({
      url: req.url(),
      method: req.method(),
      failure: req.failure(),
    });
  });

  page.on('console', (msg) => {
    consoleEvents.push({
      type: msg.type(),
      text: msg.text(),
      location: msg.location(),
    });
  });

  page.on('pageerror', (err) => {
    pageErrors.push({
      name: err.name,
      message: err.message,
      stack: err.stack,
    });
  });

  page.on('websocket', (ws) => {
    const item = {
      url: ws.url(),
      framesSent: [] as string[],
      framesReceived: [] as string[],
    };
    ws.on('framesent', (event) => item.framesSent.push(String(event.payload)));
    ws.on('framereceived', (event) => item.framesReceived.push(String(event.payload)));
    websocketEvents.push(item);
  });

  return {
    context,
    page,
    diagnostics: {
      networkEvents,
      failedRequests,
      consoleEvents,
      pageErrors,
      websocketEvents,
    },
  };
}
```

### 7.2 等待页面稳定

```ts
async function waitForPageStable(page: Page) {
  await page.waitForLoadState('domcontentloaded').catch(() => {});
  await page.waitForLoadState('networkidle', { timeout: 10000 }).catch(() => {});
  await page.waitForTimeout(1000);
}
```

### 7.3 滚动主页面与内部滚动容器

```ts
async function autoScroll(page: Page) {
  await page.evaluate(async () => {
    await new Promise<void>((resolve) => {
      let lastHeight = 0;
      let sameCount = 0;
      const timer = setInterval(() => {
        window.scrollBy(0, 800);
        const currentHeight = document.documentElement.scrollHeight;
        if (currentHeight === lastHeight) {
          sameCount++;
        } else {
          sameCount = 0;
          lastHeight = currentHeight;
        }
        if (sameCount >= 3) {
          clearInterval(timer);
          resolve();
        }
      }, 300);
    });
  }).catch(() => {});

  await page.evaluate(async () => {
    const scrollables = Array.from(document.querySelectorAll('*')).filter((el: any) => {
      const style = getComputedStyle(el);
      return el.scrollHeight > el.clientHeight && ['auto', 'scroll'].includes(style.overflowY);
    });

    for (const el of scrollables as any[]) {
      el.scrollTop = 0;
      await new Promise((r) => setTimeout(r, 100));
      el.scrollTop = el.scrollHeight;
      await new Promise((r) => setTimeout(r, 100));
    }
  }).catch(() => {});
}
```

---

## 8. Frame 采集

### 8.1 控件

```ts
async function collectControls(frame: Frame) {
  return await frame.locator('input, textarea, select, button, [role="button"], [role="tab"], [role="menuitem"], [role="combobox"]').evaluateAll((els) =>
    els.map((el: any) => {
      const r = el.getBoundingClientRect();
      return {
        tag: el.tagName,
        type: el.type || null,
        id: el.id || null,
        name: el.name || null,
        className: String(el.className || ''),
        text: el.innerText || null,
        value: el.value ?? null,
        placeholder: el.placeholder || null,
        checked: el.checked ?? null,
        selected: el.selected ?? null,
        disabled: el.disabled ?? null,
        readonly: el.readOnly ?? null,
        ariaLabel: el.getAttribute('aria-label'),
        ariaRole: el.getAttribute('role'),
        ariaExpanded: el.getAttribute('aria-expanded'),
        ariaSelected: el.getAttribute('aria-selected'),
        ariaControls: el.getAttribute('aria-controls'),
        title: el.getAttribute('title'),
        boundingBox: { x: r.x, y: r.y, width: r.width, height: r.height },
      };
    })
  ).catch(() => []);
}
```

### 8.2 链接、图片、表格

```ts
async function collectLinks(frame: Frame) {
  return await frame.locator('a').evaluateAll((els) =>
    els.map((a: any) => ({
      text: a.innerText,
      href: a.href,
      target: a.target,
      rel: a.rel,
      title: a.title,
    }))
  ).catch(() => []);
}

async function collectImages(frame: Frame) {
  return await frame.locator('img').evaluateAll((els) =>
    els.map((img: any) => ({
      src: img.src,
      currentSrc: img.currentSrc,
      alt: img.alt,
      title: img.title,
      naturalWidth: img.naturalWidth,
      naturalHeight: img.naturalHeight,
      clientWidth: img.clientWidth,
      clientHeight: img.clientHeight,
    }))
  ).catch(() => []);
}

async function collectTables(frame: Frame) {
  return await frame.locator('table').evaluateAll((tables) =>
    tables.map((table: any) => ({
      text: table.innerText,
      html: table.outerHTML,
      rows: Array.from(table.rows).map((row: any) =>
        Array.from(row.cells).map((cell: any) => cell.innerText)
      ),
    }))
  ).catch(() => []);
}
```

### 8.3 SVG、Canvas、Shadow DOM

```ts
async function collectSvg(frame: Frame) {
  return await frame.locator('svg').evaluateAll((svgs) =>
    svgs.map((svg: any) => ({
      outerHTML: svg.outerHTML,
      text: svg.textContent,
      width: svg.getAttribute('width'),
      height: svg.getAttribute('height'),
      viewBox: svg.getAttribute('viewBox'),
    }))
  ).catch(() => []);
}

async function collectCanvas(frame: Frame) {
  return await frame.locator('canvas').evaluateAll((canvases) =>
    canvases.map((canvas: any, index) => {
      let dataUrl = null;
      try {
        dataUrl = canvas.toDataURL('image/png');
      } catch {
        dataUrl = null;
      }
      return {
        index,
        width: canvas.width,
        height: canvas.height,
        clientWidth: canvas.clientWidth,
        clientHeight: canvas.clientHeight,
        dataUrl,
      };
    })
  ).catch(() => []);
}

async function collectShadowDom(frame: Frame) {
  return await frame.evaluate(() => {
    function serializeElement(el: Element): any {
      const htmlEl = el as HTMLElement;
      const result: any = {
        tag: el.tagName,
        id: htmlEl.id || null,
        className: String(htmlEl.className || ''),
        text: htmlEl.innerText || el.textContent,
        attrs: Array.from(el.attributes || []).map(attr => ({ name: attr.name, value: attr.value })),
      };
      const shadowRoot = htmlEl.shadowRoot;
      if (shadowRoot) {
        result.shadowRoot = Array.from(shadowRoot.children).map(serializeElement);
      }
      return result;
    }

    return Array.from(document.querySelectorAll('*'))
      .filter((el: any) => !!el.shadowRoot)
      .map(serializeElement);
  }).catch(() => []);
}
```

### 8.4 单个 frame 快照

```ts
async function collectFrameSnapshot(frame: Frame, artifactDir: string, index: number) {
  const html = await frame.content().catch(() => null);
  const htmlPath = `raw/frame-${index}.html`;

  if (html) {
    await writeText(path.join(artifactDir, htmlPath), html);
  }

  const snapshot = {
    index,
    name: frame.name(),
    url: frame.url(),
    title: await frame.title().catch(() => null),
    text: {
      innerText: await frame.locator('body').innerText().catch(() => null),
      textContent: await frame.locator('body').evaluate((el) => el.textContent).catch(() => null),
    },
    htmlPath: html ? htmlPath : null,
    controls: await collectControls(frame),
    links: await collectLinks(frame),
    images: await collectImages(frame),
    tables: await collectTables(frame),
    svg: await collectSvg(frame),
    canvas: await collectCanvas(frame),
    shadowDom: await collectShadowDom(frame),
  };

  await writeJson(path.join(artifactDir, `frames/frame-${index}.json`), snapshot);
  return snapshot;
}
```

---

## 9. 视觉采集

```ts
async function collectScreenshots(page: Page, artifactDir: string) {
  await ensureDir(path.join(artifactDir, 'screenshots'));

  await page.screenshot({
    path: path.join(artifactDir, 'screenshots/viewport.png'),
    fullPage: false,
  }).catch(() => {});

  await page.screenshot({
    path: path.join(artifactDir, 'screenshots/full-page.png'),
    fullPage: true,
  }).catch(() => {});

  const iframeElements = await page.locator('iframe').elementHandles().catch(() => []);
  for (let i = 0; i < iframeElements.length; i++) {
    await iframeElements[i].screenshot({
      path: path.join(artifactDir, `screenshots/iframe-${i}.png`),
    }).catch(() => {});
  }

  const keySelectors = [
    'header', 'nav', 'main', 'form', 'table', 'canvas', 'svg',
    '[role="dialog"]', '[role="menu"]', '[role="tablist"]',
  ];

  for (const selector of keySelectors) {
    const count = await page.locator(selector).count().catch(() => 0);
    for (let i = 0; i < Math.min(count, 20); i++) {
      const safeName = selector.replace(/[^a-zA-Z0-9]/g, '_');
      await page.locator(selector).nth(i).screenshot({
        path: path.join(artifactDir, `screenshots/element-${safeName}-${i}.png`),
      }).catch(() => {});
    }
  }
}
```

---

## 10. Storage 采集

```ts
async function collectStorage(context: BrowserContext, page: Page, artifactDir: string) {
  const storageState = await context.storageState().catch(() => null);

  const localSessionStorage = await page.evaluate(() => {
    const readStorage = (storage: Storage) => Object.fromEntries(
      Array.from({ length: storage.length }, (_, i) => {
        const key = storage.key(i)!;
        return [key, storage.getItem(key)];
      })
    );

    return {
      localStorage: readStorage(window.localStorage),
      sessionStorage: readStorage(window.sessionStorage),
    };
  }).catch(() => null);

  const indexedDbSummary = await page.evaluate(async () => {
    if (!('indexedDB' in window)) return null;
    const anyIndexedDB = indexedDB as any;
    if (!anyIndexedDB.databases) return { supported: true, databasesApi: false, databases: [] };
    const databases = await anyIndexedDB.databases();
    return {
      supported: true,
      databasesApi: true,
      databases: databases.map((db: any) => ({ name: db.name, version: db.version })),
    };
  }).catch(() => null);

  await writeJson(path.join(artifactDir, 'storage/storage-state.json'), storageState);
  await writeJson(path.join(artifactDir, 'storage/local-session-storage.json'), localSessionStorage);
  await writeJson(path.join(artifactDir, 'storage/indexeddb-summary.json'), indexedDbSummary);

  return { storageState, localSessionStorage, indexedDbSummary };
}
```

---

## 11. Accessibility Tree

```ts
async function collectAccessibility(page: Page, artifactDir: string) {
  const accessibility = await page.accessibility.snapshot({ interestingOnly: false }).catch(() => null);
  await writeJson(path.join(artifactDir, 'accessibility/accessibility.json'), accessibility);
  return accessibility;
}
```

---

## 12. 安全交互采集

```ts
function isDangerousText(text: string) {
  const dangerousWords = [
    '删除', '移除', '提交', '保存', '发布', '支付', '确认', '发送', '注销', '退出', '清空', '重置',
    'delete', 'remove', 'submit', 'save', 'publish', 'pay', 'confirm', 'send', 'logout', 'reset',
  ];
  const lower = text.toLowerCase();
  return dangerousWords.some(w => lower.includes(w.toLowerCase()));
}

async function collectAfterSafeInteractions(page: Page, artifactDir: string) {
  const interactionSnapshots: any[] = [];

  const candidates = [
    '[role="tab"]',
    '[aria-expanded="false"]',
    '[role="button"]',
    '[role="menuitem"]',
    'button',
  ];

  for (const selector of candidates) {
    const count = await page.locator(selector).count().catch(() => 0);
    for (let i = 0; i < Math.min(count, 30); i++) {
      const locator = page.locator(selector).nth(i);
      const text = await locator.innerText().catch(() => '');
      const ariaLabel = await locator.getAttribute('aria-label').catch(() => '');
      const title = await locator.getAttribute('title').catch(() => '');
      const label = [text, ariaLabel, title].filter(Boolean).join(' ');

      if (isDangerousText(label)) continue;

      const box = await locator.boundingBox().catch(() => null);
      if (!box) continue;

      await locator.click({ timeout: 2000 }).catch(() => null);
      await page.waitForTimeout(500);

      const safeName = selector.replace(/[^a-zA-Z0-9]/g, '_');
      const screenshotPath = `screenshots/interaction-${safeName}-${i}.png`;

      await page.screenshot({
        path: path.join(artifactDir, screenshotPath),
        fullPage: true,
      }).catch(() => {});

      interactionSnapshots.push({
        selector,
        index: i,
        text,
        ariaLabel,
        title,
        url: page.url(),
        screenshotPath,
        resultingText: await page.locator('body').innerText().catch(() => null),
      });
    }
  }

  await writeJson(path.join(artifactDir, 'interactions/interaction-snapshots.json'), interactionSnapshots);
  return interactionSnapshots;
}
```

---

## 13. Ketcher / iframe 编辑器特殊处理

遇到 `iframe#tfKetcher` 或其他编辑器类 iframe 时，不要只看 DOM。需要尝试：

1. 截取 iframe；
2. 采集 iframe 内 frame content；
3. 监听接口响应；
4. 查找编辑器暴露 API；
5. 尝试导出业务数据。

示例：

```ts
async function collectKetcherLikeEditor(page: Page) {
  const frame = page.frameLocator('iframe#tfKetcher');

  return await frame.locator('body').evaluate(() => {
    const w = window as any;
    const keys = Object.keys(w).filter(k => k.toLowerCase().includes('ketcher'));

    const result: any = {
      hasKetcher: !!w.ketcher,
      possibleKeys: keys,
    };

    // 不同版本 API 可能不同，优先只做无副作用探测。
    try {
      if (w.ketcher) {
        result.ketcherKeys = Object.keys(w.ketcher);
      }
    } catch (e: any) {
      result.error = String(e?.message || e);
    }

    return result;
  }).catch(() => null);
}
```

如果确认 API 可用，可进一步调用只读导出方法，例如 `getMolfile()`、`getSmiles()`、`getKet()` 等，但不能调用会修改页面状态的方法。

---

## 14. site 模式链接发现

只有用户明确要求站点级采集时才启用。

```ts
function shouldVisit(url: string, baseHost: string) {
  let u: URL;
  try {
    u = new URL(url);
  } catch {
    return false;
  }

  if (u.host !== baseHost) return false;

  const denyPatterns = [
    /logout/i,
    /delete/i,
    /remove/i,
    /pay/i,
    /submit/i,
    /download/i,
  ];

  return !denyPatterns.some(pattern => pattern.test(url));
}

async function discoverLinks(page: Page) {
  return await page.locator('a').evaluateAll((links) =>
    Array.from(new Set(
      links.map((a: any) => a.href).filter(Boolean)
    ))
  ).catch(() => []);
}
```

默认限制：

- 最大深度：2；
- 最大页面数：30；
- 仅同域；
- 跳过危险路径；
- 不下载大文件；
- 不跨账号权限。

---

## 15. 主流程示例

```ts
export async function capturePage(targetUrl: string, options?: {
  mode?: 'quick' | 'deep' | 'site';
  artifactDir?: string;
}) {
  const mode = options?.mode || 'deep';
  const artifactDir = options?.artifactDir || 'artifacts';

  await ensureDir(artifactDir);

  const browser = await chromium.launch({ headless: true });
  const { context, page, diagnostics } = await createCaptureContext(browser, artifactDir);

  const limitations: string[] = [
    '采集范围仅限当前浏览器会话、当前账号权限和安全可触发交互范围。',
    '浏览器无法直接采集后端数据库中未返回的数据。',
    'Canvas/WebGL 语义无法保证还原，优先通过截图、dataURL、接口响应或编辑器导出 API 推断。',
    '危险操作按钮已跳过，例如删除、提交、支付、发送、保存、发布。',
    'WebSocket 二进制消息默认未解码。',
  ];

  try {
    await page.goto(targetUrl, { waitUntil: 'domcontentloaded', timeout: 60000 });
    await waitForPageStable(page);

    await autoScroll(page);
    await collectScreenshots(page, artifactDir);

    const frameSnapshots = [];
    const frames = page.frames();
    for (let i = 0; i < frames.length; i++) {
      frameSnapshots.push(await collectFrameSnapshot(frames[i], artifactDir, i));
    }

    const mainHtml = await page.content().catch(() => null);
    if (mainHtml) await writeText(path.join(artifactDir, 'raw/main.html'), mainHtml);

    const accessibility = mode === 'quick' ? null : await collectAccessibility(page, artifactDir);
    const storage = mode === 'quick' ? null : await collectStorage(context, page, artifactDir);
    const interactions = mode === 'deep' || mode === 'site'
      ? await collectAfterSafeInteractions(page, artifactDir)
      : [];

    await writeJson(path.join(artifactDir, 'network/network-events.json'), diagnostics.networkEvents);
    await writeJson(path.join(artifactDir, 'network/websocket-events.json'), diagnostics.websocketEvents);
    await writeJson(path.join(artifactDir, 'network/failed-requests.json'), diagnostics.failedRequests);

    const manifest = {
      meta: {
        targetUrl,
        finalUrl: page.url(),
        mode,
        capturedAt: new Date().toISOString(),
        userAgent: await page.evaluate(() => navigator.userAgent).catch(() => null),
        viewport: page.viewportSize(),
      },
      page: {
        title: await page.title().catch(() => null),
        url: page.url(),
        mainHtmlPath: mainHtml ? 'raw/main.html' : null,
        screenshots: {
          viewport: 'screenshots/viewport.png',
          fullPage: 'screenshots/full-page.png',
        },
      },
      frames: frameSnapshots.map((f) => ({
        index: f.index,
        name: f.name,
        url: f.url,
        title: f.title,
        htmlPath: f.htmlPath,
        counts: {
          controls: f.controls.length,
          links: f.links.length,
          images: f.images.length,
          tables: f.tables.length,
          svg: f.svg.length,
          canvas: f.canvas.length,
          shadowDom: f.shadowDom.length,
        },
      })),
      network: {
        harPath: 'network/network.har',
        responsesPath: 'network/network-events.json',
        failedRequestsPath: 'network/failed-requests.json',
        websocketPath: 'network/websocket-events.json',
      },
      storage: storage ? {
        storageStatePath: 'storage/storage-state.json',
        localSessionStoragePath: 'storage/local-session-storage.json',
        indexedDbSummaryPath: 'storage/indexeddb-summary.json',
      } : null,
      accessibility: accessibility ? 'accessibility/accessibility.json' : null,
      interactions: {
        count: interactions.length,
        path: 'interactions/interaction-snapshots.json',
      },
      diagnostics: {
        consoleEvents: diagnostics.consoleEvents,
        pageErrors: diagnostics.pageErrors,
        failedRequestCount: diagnostics.failedRequests.length,
      },
      limitations,
    };

    await writeJson(path.join(artifactDir, 'manifest.json'), manifest);

    const summary = [
      '# Playwright Deep Page Capture Summary',
      '',
      `- Target URL: ${targetUrl}`,
      `- Final URL: ${page.url()}`,
      `- Mode: ${mode}`,
      `- Captured At: ${manifest.meta.capturedAt}`,
      `- Frames: ${frameSnapshots.length}`,
      `- Network Responses: ${diagnostics.networkEvents.length}`,
      `- Failed Requests: ${diagnostics.failedRequests.length}`,
      `- Safe Interaction Snapshots: ${interactions.length}`,
      '',
      '## Limitations',
      ...limitations.map(item => `- ${item}`),
    ].join('\n');

    await writeText(path.join(artifactDir, 'summary.md'), summary);

    return manifest;
  } finally {
    await context.close().catch(() => {});
    await browser.close().catch(() => {});
  }
}
```

---

## 16. 采集结果判断标准

采集完成后，必须检查：

1. `manifest.json` 是否存在；
2. `summary.md` 是否存在；
3. `screenshots/full-page.png` 是否存在；
4. `network/network.har` 是否存在；
5. `frames/frame-*.json` 是否覆盖所有 `page.frames()`；
6. 如果存在 iframe，是否生成 iframe screenshot 和 frame json；
7. 控件状态中是否包含 input/select/textarea/button 的 value/disabled/checked/aria 信息；
8. 是否记录 limitations；
9. 是否跳过危险操作；
10. 如果页面核心内容来自 Canvas/iframe/编辑器，是否有额外说明或特殊采集结果。

---

## 17. 回答用户时的建议表述

当用户问“是否采集全面”时，应回答：

- 对当前页面理解来说，截图 + 文本 + DOM 是基础但不够；
- 要接近完整，需要补充 iframe、网络响应、storage、控件状态、交互状态、Canvas/SVG/Shadow DOM；
- 不应承诺采集后端或未触发数据；
- 对 iframe 编辑器必须单独处理；
- 最终应输出 artifact 包，并明确 limitations。

推荐结论：

> 该 Skill 可以较完整采集浏览器当前会话可访问范围内的页面信息，但不是网站全量数据采集器。它适合 AI 页面理解、元素定位、交互复盘和前端诊断。
