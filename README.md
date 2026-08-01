# observability-lab

雲端監控課的觀測 Lab — 全部用 docker-compose 跑，零 k8s、零雲端帳號。

被觀測對象是 `devops-demo`（DevOps 課的 FastAPI app），這版加了：
- `/metrics` 端點 → Prometheus 抓
- application logging → 登入嘗試寫進 log，讓「攻擊指紋」看得見

## 起 Lab

```bash
docker compose up -d --build
```

| 服務 | 位址 |
|------|------|
| devops-demo | http://localhost:8000 |
| Prometheus | http://localhost:9090 |
| Loki | http://localhost:3100 |
| Grafana | http://localhost:3000 （admin / admin） |

> 若 port 8000 被佔用（例如 pentest-lab 還開著），先 `docker compose -f ../pentest-lab/docker-compose.yml down`，或改這個檔的 port mapping。

## 結構

```
├── app/               # devops-demo（加 /metrics + logging）
├── Dockerfile
├── docker-compose.yml # devops-demo + prometheus + loki + promtail + grafana
├── prometheus.yml     # scrape devops-demo:8000
├── promtail.yml       # docker socket 收集所有容器 log → Loki
└── grafana/
    └── provisioning/  # 自動掛 Prometheus / Loki 資料源
```
