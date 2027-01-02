import assert from 'node:assert/strict';
import { once } from 'node:events';
import { fork } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { serve } from '@hono/node-server';
import { createMcpHonoApp } from '@modelcontextprotocol/hono';
import { createMcpHandler, McpServer } from '@modelcontextprotocol/server';
import { InMemoryTaskStore, TasksExtension } from '@modelcontextprotocol/server/ext/tasks';
import { Client, StreamableHTTPClientTransport } from '@modelcontextprotocol/client';
import { TasksClientExtension } from '@modelcontextprotocol/client/ext/tasks';
import * as z from 'zod/v4';

const schema = z.object({ layers: z.number().int(), frosting: z.string() });
const methods = [];
let calls = 0, failPoll = false;
let store = new InMemoryTaskStore();
let serverTasks = new TasksExtension(store, { defaultPollIntervalMs: 20 });
const inputRequest = { frosting: { method: 'elicitation/create', params: {
  message: 'Choose a simulated frosting', mode: 'form',
  requestedSchema: { type: 'object', properties: { frosting: { type: 'string' } } }
}}};
function buildServer() {
  const st = serverTasks, s = store;
  const mcp = new McpServer({ name: 'course-task-probe', version: '1' }, { extensions: [st] });
  mcp.registerTool('cake', {
    description: 'Synthetic cake, no external effect',
    inputSchema: z.object({ mode: z.enum(['good','bad','error','cancel','ttl']) }),
    outputSchema: schema,
  }, async ({mode}, ctx) => {
    calls++;
    const task = await st.create(ctx, { ttlMs: mode === 'ttl' ? 1000 : 60000 });
    const h = s.handle(task.taskId);
    if (mode === 'ttl') {
      await h.complete({content:[], structuredContent:{layers:3,frosting:'chocolate'}});
    } else {
      void (async () => {
        try {
          const answer = await h.requireInput(inputRequest);
          if (mode === 'error') {
            await h.complete({content:[{type:'text',text:'synthetic error'}],isError:true});
          } else {
            await h.complete({content:[], structuredContent:{
              layers: mode === 'bad' ? '3' : 3, frosting: answer.frosting?.content?.frosting ?? 'plain'
            }});
          }
        } catch(e) {
          await h.complete({content:[{type:'text',text:String(e)}],isError:true});
        }
      })();
    }
    return task;
  });
  return mcp;
}
const handler = createMcpHandler(buildServer);
const app = createMcpHonoApp();
app.all('/mcp', async c => {
  const req = c.req.raw;
  if (req.method === 'POST') {
    const body = await req.clone().json();
    methods.push({method:body.method,taskId:body.params?.taskId,version:req.headers.get('mcp-protocol-version')});
    if (body.method === 'tasks/get' && failPoll) {
      failPoll = false;
      return new Response('simulated transient failure',{status:503,headers:{'Retry-After':'0'}});
    }
  }
  return handler.fetch(req);
});
const http = serve({fetch:app.fetch,hostname:'127.0.0.1',port:process.argv[2]==='--server-only' ? Number(process.argv[3]??0) : 0});
if (!http.listening) await once(http,'listening');
const url = new URL('http://127.0.0.1:'+http.address().port+'/mcp');
const clients = [];
async function connect(endpoint = url) {
  const tasks = new TasksClientExtension();
  const client = new Client({name:'course-probe',version:'1'},{
    versionNegotiation:{mode:'auto'},capabilities:{elicitation:{form:{}}},extensions:[tasks]
  });
  clients.push(client);
  await client.connect(new StreamableHTTPClientTransport(endpoint));
  assert.ok('io.modelcontextprotocol/tasks' in (client.getServerCapabilities()?.extensions ?? {}));
  return {client,tasks};
}
async function start(c,mode) {
  // Explicitly list tools so client has the originating output validator.
  const tools = await c.client.listTools();
  assert.ok(tools.tools.find(x=>x.name === 'cake')?.outputSchema);
  const outcome = await c.tasks.callTool({name:'cake',arguments:{mode}});
  assert.equal(outcome.kind,'task');
  return outcome.task.taskId;
}
async function answer(c,id) {
  let answered = false;
  return c.tasks.waitFor(id,{
    signal:AbortSignal.timeout(5000),
    onUpdate:async t=>{
      if(t.status==='input_required' && !answered){
        answered=true;
        await c.tasks.update(id,{frosting:{action:'accept',content:{frosting:'chocolate'}}});
      }
    }
  });
}
function businessSuccess(t) {
  return t.status==='completed' && !t.result.isError && schema.safeParse(t.result.structuredContent).success;
}
async function stopChild(child) {
  if(child.exitCode !== null || child.signalCode !== null) return;
  const exited = once(child, 'exit');
  child.send('shutdown');
  const timeout = setTimeout(()=>child.kill('SIGKILL'),2000);
  try { await exited; } finally { clearTimeout(timeout); }
}
async function launchChild(port=0) {
  const child = fork(fileURLToPath(import.meta.url), ['--server-only',String(port)],
    {stdio:['ignore','ignore','inherit','ipc']});
  const timeout = setTimeout(()=>child.kill('SIGKILL'),5000);
  try {
    const address = await Promise.race([
      once(child,'message').then(([m])=>m),
      once(child,'exit').then(()=>{throw new Error('server exited before ready');})
    ]);
    assert.ok(address.port>0);
    return {child,port:address.port,url:new URL('http://127.0.0.1:'+address.port+'/mcp')};
  } finally { clearTimeout(timeout); }
}

if (process.argv[2]==='--server-only') {
  process.send({port:http.address().port});
  process.on('message',m=>{
    if(m==='shutdown'){
      http.closeAllConnections?.();
      http.close(()=>process.exit(0));
    }
  });
} else try {
  const a = await connect();
  let baseline = await start(a,'good');
  const before = calls;
  const mark = methods.length;
  failPoll = true;
  // A failed poll is not a failed original tool call. Retry only the handle.
  try { await a.tasks.get(baseline); } catch(e) { console.log('injected poll error:', e.constructor.name); }
  const good = await answer(a,baseline);
  assert.equal(good.taskId,baseline); assert.ok(businessSuccess(good));
  assert.equal(calls,before);
  assert.ok(methods.slice(mark).filter(x=>x.method==='tasks/get' && x.taskId===baseline).length>=2);
  assert.equal(methods.slice(mark).filter(x=>x.method==='tools/call').length,0);
  console.log('PASS valid result, transient 503 and input, no repeated tools/call');

  const b = await connect();
  const goodAgain = await b.tasks.get(baseline);
  assert.ok(businessSuccess(goodAgain)); assert.equal(goodAgain.taskId,baseline);
  console.log('PASS fresh client retrieves same terminal valid task');

  const bad = await start(a,'bad');
  const count = calls;
  await assert.rejects(answer(a,bad), e => { console.log('initiator malformed result:', e.message); return /schema|validat|invalid/i.test(e.message); });
  const badAgain = await b.tasks.get(bad);
  assert.equal(badAgain.taskId,bad);
  assert.equal(badAgain.status,'completed');
  assert.equal(badAgain.result.structuredContent.layers,'3');
  assert.equal(businessSuccess(badAgain),false);
  assert.equal(calls,count);
  console.log('PASS original rejects, fresh handle-only client receives malformed result, host rejects');

  const errored = await start(a,'error');
  const err = await answer(a,errored);
  assert.equal(err.status,'completed'); assert.equal(err.result.isError,true); assert.equal(businessSuccess(err),false);
  console.log('PASS completed + isError is not success');

  const cancel = await start(a,'cancel');
  const stopped = await a.tasks.waitFor(cancel,{signal:AbortSignal.timeout(5000),onUpdate: async t=>{
    if(t.status==='input_required') await a.tasks.cancel(cancel);
  }});
  assert.equal(stopped.status,'cancelled');
  console.log('PASS cancel while input_required');

  const ttl = await start(a,'ttl');
  await new Promise(r=>setTimeout(r,1300));
  await assert.rejects(a.tasks.get(ttl),e=>e.code===-32602);
  console.log('PASS expired task is unavailable');

  // Swap only the volatile store to simulate loss of in-memory records; no claim of process restart.
  store = new InMemoryTaskStore();
  serverTasks = new TasksExtension(store,{defaultPollIntervalMs:20});
  await assert.rejects(b.tasks.get(baseline),e=>e.code===-32602);
  console.log('PASS replaced in-memory task store loses handle');
  console.log('wire versions', [...new Set(methods.map(m=>m.version).filter(Boolean))]);
  console.log('methods', Object.fromEntries([...new Set(methods.map(x=>x.method))].map(m=>[m,methods.filter(x=>x.method===m).length])));
  console.log('tool starts',calls);
  // A separate process restart on the same loopback port, not merely a new client.
  let worker = await launchChild();
  try {
    const first = await connect(worker.url);
    const id = await start(first,'good');
    assert.ok(businessSuccess(await answer(first,id)));
    await first.client.close();
    const port = worker.port;
    await stopChild(worker.child);
    worker = await launchChild(port);
    const afterRestart = await connect(worker.url);
    await assert.rejects(afterRestart.tasks.get(id),e=>e.code===-32602);
    console.log('PASS actual server process restart on same port loses in-memory handle');
  } finally {
    await stopChild(worker.child);
  }
} finally {
  await Promise.allSettled(clients.map(c=>c.close()));
  http.closeAllConnections?.();
  await new Promise(r=>http.close(r));
}
