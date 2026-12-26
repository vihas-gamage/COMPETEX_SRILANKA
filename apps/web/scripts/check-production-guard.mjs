import fs from "node:fs";
import path from "node:path";

/**
 * Build-time guard (§2.7 & §16):
 * Verifies that no fixture-only datasets can leak into a production build.
 */
const env = (process.env.NEXT_PUBLIC_APP_ENV || process.env.NODE_ENV || "").toLowerCase();
const allowFixtures = (process.env.NEXT_PUBLIC_ALLOW_FIXTURES || "false").toLowerCase() === "true";

if (env === "production" && allowFixtures) {
  console.error("FATAL: NEXT_PUBLIC_ALLOW_FIXTURES=true is strictly forbidden in production builds.");
  process.exit(1);
}

// Verify no src/ files import anything from __fixtures__ or test fixtures
function walk(dir) {
  const results = [];
  if (!fs.existsSync(dir)) return results;
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) {
      if (entry.name !== "__tests__" && entry.name !== "node_modules") {
        results.push(...walk(full));
      }
    } else if (/\.(ts|tsx|js|jsx)$/.test(entry.name) && !/\.test\./.test(entry.name)) {
      results.push(full);
    }
  }
  return results;
}

const srcFiles = walk(path.resolve("src"));
for (const file of srcFiles) {
  const content = fs.readFileSync(file, "utf-8");
  if (content.includes("is_fixture: true") || content.includes("__fixtures__")) {
    console.error(`FATAL: Fixture reference detected in production source file: ${file}`);
    process.exit(1);
  }
}

console.log("Production fixture guard passed.");
