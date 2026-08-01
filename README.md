# observability-lab

雲端監控課的觀測 Lab — 全部用 docker-compose 跑，零 k8s、零雲端帳號。

被觀測對象是 `devops-demo`（DevOps 課的 FastAPI app），這版加了：
- `/metrics` 端點 → Prometheus 抓
- application logging → 登入嘗試寫進 log，讓「攻擊指紋」看得見
  - `demo@example.com` / `secret` 登入成功
  - 其他帳密一律 401 + 寫 `login failed`

## 起 Lab

```bash
docker compose up -d --build
```

| 服務 | 位址 |
|------|------|
| devops-demo | http://localhost:8020 |
| devops-demo-otel（Ch2 示範） | http://localhost:8021 |
| Prometheus | http://localhost:9090 |
| Loki | http://localhost:3100 |
| Grafana | http://localhost:3000 （admin / admin） |

> devops-demo 用 8020（pentest-lab 已佔 8000）。若你環境 8000/8020 都空著，可自行改 port mapping。

## OTel 示範模式（Ch2 用）

Ch2 教 OpenTelemetry 自動埋點，用 **console exporter** 把 trace/metric 印到 stdout（先「看得到」，下一章才送 Prometheus）。不影響主 devops-demo：

```bash
docker compose --profile otel up -d --build
curl localhost:8021/            # 打幾下製造流量
curl localhost:8021/health
docker logs obs-devops-demo-otel   # 看自動埋點印出的 span
```

看完後停掉：

```bash
docker compose --profile otel down
```

## 結構

```
├── app/               # devops-demo（加 /metrics + logging）
├── Dockerfile
├── docker-compose.yml # devops-demo + prometheus + loki + alloy + grafana
├── prometheus.yml     # scrape devops-demo:8000
├── alloy.river        # docker socket 收集所有容器 log → Loki（取代已 EOL 的 promtail）
└── grafana/
    └── provisioning/  # 自動掛 Prometheus / Loki 資料源
```
