const { execSync } = require('child_process');
const d = $input.first().json;
const output = d.output || '';
const taskType = d.taskType || 'general';
let execLog = '';
let agentLog = '';
const N8N_KEY = d.n8nApiKey || '';
const ENV = { HOME: '/home/node', PATH: '/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin' };

function runCmd(cmd, label) {
  try {
    const r = execSync(cmd, { cwd: '/home/node/workspace', timeout: 30000, encoding: 'utf8', env: ENV });
    return '✅ ' + label + '\n   → ' + r.substring(0, 500);
  } catch(e) { return '⚠️ ' + label + '\n   → ' + e.message.substring(0, 300); }
}

function safeJSON(str) {
  const s = str.indexOf('{'), e = str.lastIndexOf('}');
  if (s === -1 || e === -1) return null;
  let raw = str.slice(s, e + 1).replace(/[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]/g, '');
  try { return JSON.parse(raw); } catch(e) { return null; }
}

function n8nPost(path, payload) {
  const s = [
    "const http=require('http');",
    "const p=process.env.PL,k=process.env.NK;",
    "const o={hostname:'localhost',port:5678,path:'"+path+"',method:'POST',headers:{'X-N8N-API-KEY':k,'Content-Type':'application/json','Content-Length':Buffer.byteLength(p)}};",
    "const r=http.request(o,res=>{let b='';res.on('data',d=>b+=d);res.on('end',()=>process.stdout.write(b))});",
    "r.on('error',e=>process.stdout.write(JSON.stringify({error:e.message})));",
    "r.write(p);r.end();"
  ].join('\n');
  return execSync('node', { input: s, encoding: 'utf8', timeout: 15000, env: { ...ENV, PL: payload, NK: N8N_KEY } });
}

if (taskType === 'multi_agent') {
  try {
    const plan = safeJSON(output);
    if (plan && plan.agents) {
      execSync('mkdir -p /home/node/workspace/phase3', { env: ENV });
      agentLog = '🤖 MULTI-AGENT EXECUTION\n========================\n';
      agentLog += 'Plan: ' + (plan.plan || 'Execute') + '\n\n';
      for (const agent of plan.agents) {
        agentLog += '── ' + agent.agent + ' ──\nTask: ' + agent.task + '\n';
        if (agent.shell_command && agent.shell_command.trim()) {
          agentLog += runCmd(agent.shell_command, agent.agent) + '\n';
        }
        if (agent.output_file) {
          try {
            const ex = execSync('test -f ' + agent.output_file + ' && echo yes || echo no', { encoding: 'utf8', env: ENV }).trim();
            agentLog += '   📄 ' + agent.output_file + ' ' + (ex === 'yes' ? '✅' : '(pending)') + '\n';
          } catch(e) {}
        }
        agentLog += '\n';
      }
    } else { agentLog = '⚠️ Could not parse plan.\n' + output.substring(0, 300); }
  } catch(e) { agentLog = '⚠️ Error: ' + e.message; }
}
else if (taskType === 'self_upgrade') {
  try {
    const up = safeJSON(output);
    if (up && up.n8n_workflow_json) {
      const wfJson = up.n8n_workflow_json;
      const payload = JSON.stringify({ name: up.workflow_name || 'Auto Workflow', nodes: wfJson.nodes || [], connections: wfJson.connections || {}, settings: { executionOrder: 'v1' } });
      const raw = n8nPost('/api/v1/workflows', payload);
      const created = JSON.parse(raw);
      if (created.id) {
        n8nPost('/api/v1/workflows/' + created.id + '/activate', '{}');
        agentLog = '✅ WORKFLOW CREATED!\nName: ' + up.workflow_name + '\nID: ' + created.id + '\nWebhook: /webhook/' + (up.webhook_path || 'auto');
      } else { agentLog = '⚠️ ' + raw.substring(0, 200); }
    } else { agentLog = '⚠️ No workflow JSON found.\n' + output.substring(0, 300); }
  } catch(e) { agentLog = '⚠️ Self-upgrade error: ' + e.message.substring(0, 400); }
}
else {
  // Extract shell code blocks - use split approach instead of regex to avoid escaping issues
  const marker1 = '```sh\n', marker2 = '```bash\n', marker3 = '```shell\n', markerEnd = '```';
  let remaining = output;
  let cmds = [];
  for (const marker of [marker1, marker2, marker3]) {
    let pos = 0;
    while ((pos = remaining.indexOf(marker, pos)) !== -1) {
      const start = pos + marker.length;
      const end = remaining.indexOf(markerEnd, start);
      if (end !== -1) { cmds.push(remaining.slice(start, end).trim()); pos = end; }
      else break;
    }
  }
  for (const cmd of cmds.slice(0, 5)) {
    execLog += runCmd(cmd, cmd.substring(0, 60)) + '\n';
  }
}

let wsList = '';
try {
  wsList = execSync('find /home/node/workspace -maxdepth 3 -not -path "*/node_modules/*" -not -path "*/.git/*" -not -path "*/n8n-data/*" 2>/dev/null | head -20', { encoding: 'utf8', timeout: 5000, env: ENV });
} catch(e) {}

return [{ json: { ...d, execLog: execLog.trim(), agentLog: agentLog.trim(), wsList: wsList.trim() } }];
