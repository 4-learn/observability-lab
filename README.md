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

## SQLi → Webhook 自動回應 Workshop（Ch5）

這個 Workshop 使用獨立的 `sqli-response` profile，不會修改既有
`devops-demo`。Receiver 與 SQLi App 共用隔離的 network namespace，直接在
該 namespace 操作 `ipset`，不會操作主機 firewall：

```bash
docker compose --profile sqli-response up -d --build
```

| 服務 | 位址 |
|------|------|
| SQLi 練習 App | http://localhost:8022 |
| Alert Receiver | http://localhost:18000 |
| Grafana | http://localhost:3000 （admin / admin） |

先送出測試請求，從 App response 或 log 找到 App 實際看到的來源 IP：

```bash
curl -i -G http://localhost:8022/search \
  --data-urlencode "q=' OR '1'='1"
docker compose logs sqli-vulnerable-app
```

在 1 分鐘內重複 4 次後，Grafana 的 `SQLInjectionBurst` rule 會把告警送到
Webhook receiver。來源 IP 加入 `ipset` 後，App port 的後續 request 會 timeout；
TTL 到期或執行 `unban` 後恢復。

```bash
curl http://localhost:18000/bans
curl -X POST http://localhost:18000/unban/<CLIENT_IP> \
  -H 'Authorization: Bearer workshop-secret'
curl -X POST http://localhost:18000/reset \
  -H 'Authorization: Bearer workshop-secret'
```

完整教材：
[SQLi → Grafana Webhook → 自動封鎖與恢復](https://hackmd.io/@yillkid/SkpcaaMLGg)

## 結構

```
├── app/               # devops-demo（加 /metrics + logging）
├── Dockerfile
├── docker-compose.yml # devops-demo + prometheus + loki + alloy + grafana
├── prometheus.yml     # scrape devops-demo:8000
├── alloy.river        # docker socket 收集所有容器 log → Loki（取代已 EOL 的 promtail）
└── grafana/
    └── provisioning/  # 資料源與 SQLi alert/contact point provisioning
└── workshops/
    └── sqli-response/ # 故意脆弱 App 與隔離 ipset alert receiver
```

## 教師盲測：Incident Runner

`scripts/incident_runner.py` 是綜合 Workshop 的事件產生器。學員自己執行 `--challenge`，但不先知道這次是哪一種情境；接著只透過 Grafana、Prometheus、Loki 調查結果。

```bash
# 先確定 lab 已啟動，再執行盲測（隨機情境）
python3 scripts/incident_runner.py --challenge
```

可單獨測試的情境：

```bash
python3 scripts/incident_runner.py --scenario normal
python3 scripts/incident_runner.py --scenario brute-force
python3 scripts/incident_runner.py --scenario sqli
python3 scripts/incident_runner.py --scenario scan
```

runner 只會對 `devops-demo` 發送 HTTP 流量，不會停止容器或修改主機。要測試服務中斷，教師另外執行：

```bash
docker compose stop devops-demo
docker compose start devops-demo
```

事件完成後，學生應調查：正常流量、暴力破解、SQLi、路徑掃描，以及服務中斷各自是否被偵測與告警。
