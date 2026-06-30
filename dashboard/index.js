const express = require('express');
const { Pool } = require('pg');
const app = express();
const pool = new Pool({
  host: process.env.DB_HOST || 'db',
  database: process.env.POSTGRES_DB || 'notifdb',
  user: process.env.POSTGRES_USER || 'postgres',
  password: process.env.POSTGRES_PASSWORD || 'postgres',
});

app.get('/', async (req, res) => {
  const filter = req.query.type ? `WHERE event_type = '${req.query.type}'` : '';
  const result = await pool.query(
    `SELECT id, event_type, payload, channel, processed_at FROM events ${filter} ORDER BY processed_at DESC LIMIT 100`
  );
  const rows = result.rows.map(r =>
    `<tr><td>${r.id}</td><td class="t-${r.event_type.toLowerCase()}">${r.event_type}</td>
     <td>${r.channel}</td><td style="font-size:11px">${new Date(r.processed_at).toLocaleString('pt-BR')}</td></tr>`
  ).join('');
  res.send(`<!DOCTYPE html><html><head><meta charset="utf-8"><meta http-equiv="refresh" content="3">
  <title>Notificações</title>
  <style>body{font-family:sans-serif;padding:2rem}table{border-collapse:collapse;width:100%}
  th,td{padding:8px 12px;border:1px solid #ddd;text-align:left}th{background:#f5f5f5}
  .t-info{color:#185FA5}.t-warning{color:#BA7517;font-weight:500}.t-error{color:#D85A30;font-weight:700}
  .filters{margin-bottom:1rem}</style></head>
  <body><h2>📋 Histórico de Notificações</h2>
  <div class="filters">
    <a href="/">Todos</a> | <a href="/?type=INFO">INFO</a> |
    <a href="/?type=WARNING">WARNING</a> | <a href="/?type=ERROR">ERROR</a>
  </div>
  <table><thead><tr><th>ID</th><th>Tipo</th><th>Canal</th><th>Processado em</th></tr></thead>
  <tbody>${rows}</tbody></table></body></html>`);
});

app.listen(3000, '0.0.0.0', () => {
    console.log('Dashboard na porta 3000');
});    