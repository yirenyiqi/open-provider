import { strict as assert } from "node:assert";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { runInNewContext } from "node:vm";

const read = file => readFileSync(new URL("../" + file, import.meta.url), "utf8");
const catalog = JSON.parse(read("data/models.json"));
const plans = JSON.parse(read("data/subscriptions.json"));

// Use the real search handlers with a small in-memory document and local data.
async function load(data = catalog) {
  function element() {
    return {
      value: "", children: [], events: {},
      append(...nodes) { this.children.push(...nodes); },
      replaceChildren(...nodes) { this.children = nodes; },
      add(item) { this.append(item); },
      addEventListener(event, fn) { this.events[event] = fn; },
      setAttribute(key, value) { this[key] = value; },
    };
  }
  const nodes = Object.fromEntries([...read("index.html").matchAll(/\bid="([^"]+)"/g)]
    .map(match => [match[1], element()]));
  nodes["model-sort"].value = "name";
  await runInNewContext("(async () => {\n" + read("app.js") + "\n})()", {
    document: { createElement: element, getElementById: id => nodes[id], querySelectorAll: () => [] },
    location: { hash: "#models" }, window: { addEventListener() {} }, URL, Option: element,
    fetch: async url => ({ ok: true, json: () => url === "./data/models.json" ? data : plans }),
  });
  assert.equal(nodes.status.hidden, true, nodes.status.textContent);
  return nodes;
}

test("every search row resolves to its own static quote in the published snapshot", async () => {
  const ui = await load();
  const prices = catalog.providers.flatMap(p => p.models);
  const more = ui["more-models"];
  for (let i = 0; !more.hidden && i < Math.ceil(prices.length / 50); i++) more.events.click();
  assert.equal(more.hidden, true);
  assert.equal(ui["model-rows"].children.length, prices.length);
  assert.equal(ui["sub-rows"].children.length, plans.subscriptions.length);
  const links = [...ui["model-rows"].children, ...ui["sub-rows"].children]
    .map(r => r.children[0].children[0].href);
  const rows = [...read("prices.html").matchAll(/<tr id="([^"]+)">/g)];
  assert.deepEqual(links.sort(), rows.map(m => "./prices.html#" + m[1]).sort());
  assert.equal(new Set(links).size, links.length);
});

test("tier filtering, per-provider identity and exact cross-provider matches", async () => {
  const item = { id: "m", name: "One", input: 1.5, output: 4, currency: "USD" };
  const provider = catalog.providers[0];
  const first = { ...provider, models: [{ ...item, tier: "Alpha" }, { ...item, tier: "Beta" }] };
  const second = { ...provider, id: "second", models: [{ ...item, id: "vendor/m" }] };
  const ui = await load({ providers: [first, second] });
  assert.match(ui["provider-list"].children[0].children[2].textContent, /1 个模型 ID · 2 条报价/);
  assert.match(ui["model-count"].textContent, /2 个模型 ID · 3 条报价/);
  const search = ui["model-search"];
  search.value = "ALpha";
  search.events.input();
  assert.equal(ui["model-rows"].children.length, 1);
  assert.equal(ui["model-rows"].children[0].children[2].textContent, "USD 1.5");
  search.value = "";
  ui["shared-only"].checked = true;
  ui["shared-only"].events.input();
  assert.match(ui["model-count"].textContent, /没有完全匹配/);
  assert.equal(ui["model-rows"].children.length, 0);
  const alternate = await load({ providers: [first, { ...second, models: [item] }] });
  alternate["shared-only"].checked = true;
  alternate["shared-only"].events.input();
  assert.match(alternate["model-count"].textContent, /1 个模型 ID · 3 条报价/);
});
