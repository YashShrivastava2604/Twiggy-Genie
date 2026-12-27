import test from 'node:test';
import assert from 'node:assert/strict';
import {readEvents} from '../src/lib/sse.js';

test('parses fragmented SSE frames, Unicode and heartbeats', async () => {
  const bytes = new TextEncoder().encode(': heartbeat\n\nevent: message\ndata: {"content":"₹272"}\n\nevent: done\ndata: {}\n\n');
  const response = new Response(new ReadableStream({start(c){for(const byte of bytes)c.enqueue(Uint8Array.of(byte));c.close();}}));
  const actual=[];
  await readEvents(response,(event,data)=>actual.push([event,data]));
  assert.deepEqual(actual,[['message',{content:'₹272'}],['done',{}]]);
});

test('HTTP failure is not treated as a successful stream', async () => {
  await assert.rejects(readEvents(new Response('{"detail":"Unauthorized"}',{status:401}),()=>{}),/Unauthorized/);
});
