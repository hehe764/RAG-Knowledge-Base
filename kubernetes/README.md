# Kubernetes 部署说明

当前目录已经切换为与本项目现状一致的 Kubernetes 模板，覆盖以下服务：

- `frontend`：Vue 静态站点 + nginx
- `backend`：FastAPI + Alembic + LangChain
- `mysql`：会话、消息、文档元数据持久化
- `qdrant`：文档向量检索

## 使用前准备

1. 先将前后端镜像构建并推送到你自己的镜像仓库。
2. 修改 `deploy.yaml` 中这两个镜像地址：
   - `ghcr.io/your-org/rag-knowledge-frontend:latest`
   - `ghcr.io/your-org/rag-knowledge-backend:latest`
3. 修改 `rag-app-config` 与 `rag-app-secrets` 中的真实配置：
   - `SECRET_KEY`
   - `OPENAI_CHAT_API_KEY`
   - `OPENAI_CHAT_API_BASE`
   - `OPENAI_CHAT_MODEL`
   - `OPENAI_EMBEDDING_API_KEY`
   - `OPENAI_EMBEDDING_API_BASE`
   - `OPENAI_EMBEDDING_MODEL`
   - `MYSQL_ROOT_PASSWORD`
   - `MYSQL_PASSWORD`
4. 如果集群没有默认 `StorageClass`，还需要按你的环境补充存储类配置。

## 部署

```bash
kubectl apply -f kubernetes/deploy.yaml
```

## 接入 Ingress

应用 `ingress.yaml` 之前，请先修改：

- 域名 `rag.example.com`
- TLS Secret 名称 `rag-knowledge-base-tls`

然后执行：

```bash
kubectl apply -f kubernetes/ingress.yaml
```

## 常用检查命令

```bash
kubectl get pods -n rag-knowledge-base
kubectl get svc -n rag-knowledge-base
kubectl logs deploy/backend -n rag-knowledge-base
kubectl describe pod -n rag-knowledge-base
```
