#!/usr/bin/env node
/**
 * Generates strict TypeScript types directly from packages/api-client/openapi.json.
 * Zero hand-written request/response interfaces drift from FastAPI Pydantic v2 schemas.
 */
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(__dirname, "..");
const specPath = path.join(root, "openapi.json");
const outPath = path.join(root, "src", "types.generated.ts");

const spec = JSON.parse(fs.readFileSync(specPath, "utf-8"));
const schemas = spec.components?.schemas || {};

function toTsType(schema) {
  if (!schema) return "unknown";
  if (schema.$ref) {
    return schema.$ref.split("/").pop();
  }
  if (schema.anyOf) {
    return schema.anyOf.map(toTsType).join(" | ");
  }
  if (schema.oneOf) {
    return schema.oneOf.map(toTsType).join(" | ");
  }
  if (schema.enum) {
    return schema.enum.map((v) => JSON.stringify(v)).join(" | ");
  }
  switch (schema.type) {
    case "string":
      return "string";
    case "integer":
    case "number":
      return "number";
    case "boolean":
      return "boolean";
    case "null":
      return "null";
    case "array":
      return `Array<${toTsType(schema.items)}>`;
    case "object": {
      if (schema.additionalProperties && typeof schema.additionalProperties === "object") {
        return `Record<string, ${toTsType(schema.additionalProperties)}>`;
      }
      return "Record<string, unknown>";
    }
    default:
      return "unknown";
  }
}

const lines = [
  "/* eslint-disable */",
  "// AUTO-GENERATED FROM packages/api-client/openapi.json — DO NOT EDIT BY HAND.",
  `// OpenAPI title: ${spec.info?.title || "COMPETEX"} v${spec.info?.version || "1.0.0"}`,
  "",
];

for (const [name, schema] of Object.entries(schemas)) {
  const required = new Set(schema.required || []);
  const props = schema.properties || {};
  lines.push(`export interface ${name} {`);
  for (const [propName, propSchema] of Object.entries(props)) {
    const opt = required.has(propName) ? "" : "?";
    lines.push(`  ${propName}${opt}: ${toTsType(propSchema)};`);
  }
  lines.push("}");
  lines.push("");
}

fs.mkdirSync(path.dirname(outPath), { recursive: true });
fs.writeFileSync(outPath, lines.join("\n"), "utf-8");
console.log(`Generated ${Object.keys(schemas).length} TypeScript interfaces -> ${outPath}`);
