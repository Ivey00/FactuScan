// Disposable local integration check. Never connects to the user's application database.
// First: docker build -f deploy/render/Dockerfile -t factuscan-render-free:check .
import { execFileSync } from "node:child_process";
import { randomUUID, createHash } from "node:crypto";
import { mkdirSync, writeFileSync } from "node:fs";
import assert from "node:assert/strict";

const prefix = `factuscan-render-check-${randomUUID().slice(0, 8)}`;
const network = `${prefix}-net`, database = `${prefix}-db`, app = `${prefix}-app`;
const image = process.env.RENDER_CHECK_IMAGE ?? "factuscan-render-free:check";
const port = Number(process.env.RENDER_CHECK_PORT ?? 19301), base = `http://localhost:${port}`;
const checks = [], resources = [];
const pause = ms => new Promise(resolve => setTimeout(resolve, ms));
const docker = args => execFileSync("docker", args, { encoding: "utf8", windowsHide: true, maxBuffer: 2 * 1024 * 1024 }).trim();
const hash = bytes => createHash("sha256").update(bytes).digest("hex");
let cookie = "";

async function until(check, label, timeout = 240000) {
  const deadline = Date.now() + timeout;
  while (Date.now() < deadline) {
    try { if (await check()) return; }
    catch (error) { if (error.name === "AssertionError" || error.message.startsWith("OCR failed:")) throw error; }
    await pause(1000);
  }
  throw Error(`Timed out: ${label}`);
}
async function request(path, options = {}) {
  return fetch(base + path, { ...options, signal: AbortSignal.timeout(45000), headers: {
    Origin: base, "Sec-Fetch-Site": "same-origin", ...(cookie ? { Cookie: cookie } : {}),
    ...(typeof options.body === "string" ? { "Content-Type": "application/json" } : {}), ...options.headers,
  } });
}
function runApp() {
  docker(["run", "-d", "--name", app, "--network", network, "--memory=512m", "--memory-swap=512m", "--cpus=0.1",
    "-p", `127.0.0.1:${port}:10000`, "-e", `DATABASE_URL=postgresql+psycopg://postgres:local-test-only@${database}:5432/factuscan`,
    "-e", `FRONTEND_URL=${base}`, "-e", "COOKIE_SECURE=false", image]);
}
function memory(stage) {
  const bytes = Number(docker(["exec", app, "cat", "/sys/fs/cgroup/memory.peak"]));
  resources.push({ stage, peakMiB: Math.round(bytes / 1048576 * 10) / 10 });
}
const fixtureCode = `
import base64, io, json
from PIL import Image, ImageDraw, ImageFont
from reportlab.pdfgen import canvas
lines = ['FACTURE', 'Fournisseur : ATLAS SARL', 'ICE : 001234567890123', 'Facture N : FAC-2026-101', 'Date : 06/12/2026', 'Total HT : 1000.00 MAD', 'TVA 20% : 200.00 MAD', 'Total TTC : 1200.00 MAD']
pdf = io.BytesIO()
c = canvas.Canvas(pdf)
for index, line in enumerate(lines): c.drawString(55, 780-index*35, line)
c.save()
image = Image.new('RGB', (1200, 900), 'white')
draw = ImageDraw.Draw(image)
font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 26)
for index, line in enumerate(lines): draw.text((50, 50+index*65), line.replace('101', '102'), font=font, fill='black')
png = io.BytesIO(); image.save(png, format='PNG')
print(json.dumps({'pdf': base64.b64encode(pdf.getvalue()).decode(), 'png': base64.b64encode(png.getvalue()).decode()}))
`;
try {
  docker(["network", "create", network]);
  docker(["run", "-d", "--name", database, "--network", network, "-e", "POSTGRES_PASSWORD=local-test-only", "-e", "POSTGRES_DB=factuscan", "postgres:16"]);
  await until(() => docker(["exec", database, "pg_isready", "-U", "postgres"]).includes("accepting connections"), "test PostgreSQL");
  runApp();
  await until(async () => (await request("/ready")).ok, "combined app readiness");
  assert.equal((await request("/login")).status, 200);
  checks.push("Startup migrations and same-origin UI/API readiness");
  const registration = await request("/api/v1/auth/register", { method: "POST", body: JSON.stringify({
    full_name: "Render Demo Check", email: `${prefix}@example.com`, password: "Local-test-password-123", organization_name: "Render Check",
  }) });
  assert.equal(registration.status, 201, await registration.text().then(text => registration.status === 201 ? "" : text));
  // Registration body was consumed by the assertion; read the persisted session through the cookie.
  cookie = registration.headers.getSetCookie().map(value => value.split(";")[0]).join("; ");
  assert.ok(registration.headers.getSetCookie().some(value => /httponly/i.test(value) && /samesite=lax/i.test(value)));
  const session = await (await request("/api/v1/auth/me")).json();
  const org = session.organizations[0].id, query = `?organization_id=${org}`;
  checks.push("Same-origin cookie registration and authenticated session");
  const folderResponse = await request("/api/v1/clients" + query, { method: "POST", body: JSON.stringify({ name: "Client demo" }) });
  assert.equal(folderResponse.status, 201);
  const folder = (await folderResponse.json()).id;
  const fixtures = JSON.parse(docker(["exec", app, "python", "-c", fixtureCode]));
  const documents = [];
  for (const [extension, mime] of [["pdf", "application/pdf"], ["png", "image/png"]]) {
    const bytes = Buffer.from(fixtures[extension], "base64"), body = new FormData();
    body.set("client_folder_id", folder);
    body.set("file", new Blob([bytes], { type: mime }), `render-check.${extension}`);
    const upload = await request("/api/v1/invoices" + query, { method: "POST", body });
    assert.equal(upload.status, 202);
    const invoice = await upload.json();
    await until(async () => {
      const response = await request(`/api/v1/invoices/${invoice.id}${query}`);
      const current = await response.json();
      if (["read", "requires_validation"].includes(current.status)) {
        assert.ok(current.extraction.raw_text.length > 10);
        return true;
      }
      if (current.status === "failed") throw Error("OCR failed: " + current.processing_error);
      return false;
    }, `${extension} real document processing`, 360000);
    const original = await request(`/api/v1/invoices/${invoice.id}/file${query}`);
    assert.equal(hash(Buffer.from(await original.arrayBuffer())), hash(bytes));
    documents.push({ id: invoice.id, hash: hash(bytes) });
    memory(`processed-${extension}`);
    checks.push(`${extension.toUpperCase()} upload, real processing, durable original download`);
  }
  const stats = await (await request("/api/v1/dashboard/statistics" + query)).json();
  assert.equal(stats.total_invoices, 2);
  assert.equal(stats.invoices_outside_ttc, 2);
  checks.push("Dashboard statistics reflect real processed documents");
  // Delete only this generated app container, recreating its ephemeral filesystem.
  docker(["rm", "-f", app]);
  runApp();
  await until(async () => (await request("/ready")).ok, "recreated service readiness");
  assert.equal((await request("/api/v1/auth/me")).status, 200);
  for (const document of documents) {
    const original = await request(`/api/v1/invoices/${document.id}/file${query}`);
    assert.equal(hash(Buffer.from(await original.arrayBuffer())), document.hash);
    const detail = await (await request(`/api/v1/invoices/${document.id}${query}`)).json();
    assert.ok(["read", "requires_validation"].includes(detail.status));
  }
  memory("recreated-service");
  checks.push("Session, invoice metadata, OCR results and original bytes survive container replacement");
  const transport = await (await request(`/api/v1/organizations/${org}/invitations/delivery`)).json();
  assert.equal(transport.mode, "disabled");
  checks.push("Unconfigured email reports disabled, not successful delivery");
  mkdirSync(".qa", { recursive: true });
  writeFileSync(".qa/render-free-check.json", JSON.stringify({ checks, resources, cpuLimit: 0.1, memoryLimitMiB: 512 }, null, 2));
  console.log(JSON.stringify({ checks, resources }, null, 2));
} catch (error) {
  console.error(error.message);
  try { console.error(docker(["logs", "--tail", "60", app])); } catch {}
  process.exitCode = 1;
} finally {
  // Names are generated here; no user-created container, network or volume is selected.
  for (const name of [app, database]) { try { docker(["rm", "-fv", name]); } catch {} }
  try { docker(["network", "rm", network]); } catch {}
}
