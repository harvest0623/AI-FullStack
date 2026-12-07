// ============================================================
// 文件名称: sse_server.js
// 文件用途: Day04 一个 Node SSE 流式后端，用于配合 Nginx 反代测试
// 运行方式: node "Day04 - 反向代理/Code/sse_server.js"
// 然后:    访问 http://localhost:3000/api/chat/stream 观察流式输出
// ============================================================
const http = require('http');

const server = http.createServer((req, res) => {
  const url = new URL(req.url, `http://${req.headers.host}`);

  if (url.pathname === '/api/chat/stream') {
    // SSE 响应头
    res.writeHead(200, {
      'Content-Type': 'text/event-stream; charset=utf-8',
      'Cache-Control': 'no-cache',
      'Connection': 'keep-alive',
    });

    // 逐 token 推送模拟 LLM 流式输出
    const tokens = ['Hello', ', ', '这是', 'SSE', ' 流式', '输出', '…', '\n'];
    let i = 0;

    const timer = setInterval(() => {
      if (i >= tokens.length) {
        res.write('data: [DONE]\n\n');
        clearInterval(timer);
        return res.end();
      }
      // SSE 格式: data: <内容>\n\n
      res.write(`data: ${tokens[i]}\n\n`);
      i++;
    }, 200);

    req.on('close', () => clearInterval(timer));
    return;
  }

  if (url.pathname === '/api/hello') {
    // 同时支持 JSON 接口
    res.writeHead(200, { 'Content-Type': 'application/json; charset=utf-8' });
    return res.end(JSON.stringify({ hello: 'world', ip: req.headers['x-real-ip'] || null }));
  }

  res.writeHead(404);
  res.end('Not Found');
});

server.listen(3000, () => {
  console.log('SSE 后端已启动: http://localhost:3000');
  console.log('流式测试: curl -N http://localhost:3000/api/chat/stream');
});