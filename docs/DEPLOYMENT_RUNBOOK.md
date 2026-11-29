# FDE 企业私有化部署与运维手册 (Deployment & Ops Runbook)

## 1. 容器化与 Kubernetes 部署
```bash
docker build -t bay-transit-agent:latest .
kubectl apply -f k8s/deployment.yaml
kubectl rollout status deployment/bay-transit-agent
```

## 2. 健康检查与在线基准评测
- **健康探针**：`GET /health` 返回当前模式（`rule-demo` / `llm`）及已注册 MCP 工具列表。
- **在线评测门禁**：`GET /eval` 校验 5 类联程/澄清/预算冲突/熔断场景 `100%` 通过。
- **只读 NL2SQL**：`POST /nl2sql` 在内存 SQLite 上执行只读 `SELECT` 班次查询并拦截写操作。

## 3. 故障排查
- 若切换真实大模型模式，在环境变量注入 `OPENAI_BASE_URL`、`OPENAI_MODEL`、`OPENAI_API_KEY`。
- 若接入自定义时刻表快照，设置 `TRANSIT_DATA_DIR` 指向新目录后重启 Pod 即可。
