// ============================================================
// 文件名称: lb_server.js
// 文件用途: Day05 多后端负载测试用
//           每个实例返回自身端口号, 便于观察分发效果
// 运行方式: 分别用不同端口启动多个实例
//   node "Day05 - 负载均衡 upstream/Code/lb_server.js" 3101
//   node "Day05 - 负载均衡 upstream/Code/lb_server.js" 3102
// ============================================================
const http = require('http');

const port = Number(process.argv[2] || 3000);

const server = http.createServer((req, res) => {
  res.writeHead(200, { 'Content-Type': 'application/json; charset=utf-8' });
  res.end(JSON.stringify({
    node: `127.0.0.1:${port}`,
    url: req.url,
    time: new Date().toISOString(),
  }));
});

server.listen(port, () => {
  console.log(`后端已启动: http://127.0.0.1:${port}`);
});