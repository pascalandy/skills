import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";
import { linesOf, parseDot } from "../frontends/dot.ts";
import { readMessages } from "../frontends/messages.ts";
import { readTrace } from "../frontends/trace.ts";
import { readVerdict } from "../frontends/verdict.ts";
import { fileLines } from "../run.ts";

const corpus = fileURLToPath(new URL("./corpus/", import.meta.url));
const lf = (text: string) => text.replaceAll("\r\n", "\n");
const crlf = (text: string) => lf(text).replaceAll("\n", "\r\n");

test("FirstRule keeps its violation and counts with either line ending and input shape", () => {
  const text = fs.readFileSync(path.join(corpus, "FirstRule/verdict-1.out"), "utf8");
  for (const input of [lf(text), crlf(text), lf(text).split("\n"), crlf(text).split("\n")]) {
    assert.deepEqual(readVerdict(readMessages(input)), {
      broke: { kind: "invariant", name: "NotOne" }, distinct: 2, initial: 1,
    });
  }
});

test("CRLF replays every recorded TLC message, trace, verdict, and DOT graph", () => {
  for (const dir of fs.readdirSync(corpus)) {
    for (const name of fs.readdirSync(path.join(corpus, dir))) {
      if (!name.endsWith(".out") && !name.endsWith(".dot")) continue;
      const file = path.join(corpus, dir, name);
      const text = lf(fs.readFileSync(file, "utf8"));
      for (const input of [crlf(text), crlf(text).split("\n")]) {
        if (name.endsWith(".dot")) assert.deepEqual(parseDot(input), parseDot(text), file);
        else {
          assert.deepEqual([...readMessages(input)], [...readMessages(text)], file);
          assert.deepEqual(readVerdict(readMessages(input)), readVerdict(readMessages(text)), file);
          assert.deepEqual(readTrace(readMessages(input)), readTrace(readMessages(text)), file);
        }
      }
    }
  }
});

test("file input keeps CRLF messages intact, including a final carriage return", () => {
  const folder = fs.mkdtempSync(path.join(os.tmpdir(), "statechart-lines-"));
  try {
    const file = path.join(folder, "verdict.out");
    const text = fs.readFileSync(path.join(corpus, "FirstRule/verdict-1.out"), "utf8");
    fs.writeFileSync(file, crlf(text).replace(/\r\n$/, "\r"));
    assert.deepEqual(readVerdict(readMessages(fileLines(file))), {
      broke: { kind: "invariant", name: "NotOne" }, distinct: 2, initial: 1,
    });
  } finally {
    fs.rmSync(folder, { recursive: true, force: true });
  }
});

test("line normalization preserves whitespace, blank lines, and iterator cleanup", () => {
  assert.deepEqual([...linesOf("  value  \r\n\r\nlast\r")], ["  value  ", "", "last"]);
  let closed = false;
  function* source() {
    try { yield "  value  \r"; yield "\r"; } finally { closed = true; }
  }
  for (const line of linesOf(source())) { assert.equal(line, "  value  "); break; }
  assert.equal(closed, true);
});
