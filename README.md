# Design Doc — Crypto Technical Analysis Platform

## Architecture

```mermaid
graph TB
    subgraph K8s Cluster
        subgraph "Python Image (3 binaries)"
            DC[collector<br/>CronJob: */5 * * * *]
            DA[analyzer<br/>Deployment: long-running worker]
            CL[cleaner<br/>CronJob: */5 * * * *]
        end

        subgraph "Java Spring"
            SV[spring-server<br/>Deployment + Service<br/>crypta-api.leanstax.com]
        end

        subgraph "React Frontend"
            FE[Static SPA + Nginx<br/>Deployment<br/>crypta.leanstax.com]
        end

        subgraph Infrastructure
            S3[S3 — LocalStack]
            RD[Redis / Valkey<br/>pub/sub]
            PG[PostgreSQL]
        end

        subgraph Observability
            PGW[Pushgateway] --> PR[Prometheus]
            VE[Vector<br/>DaemonSet] --> LK[Loki]
            PR --> GR[Grafana<br/>crypta-o11y.leanstax.com]
            LK --> GR
        end
    end

    Binance[Binance API] -->|fetch klines| DC
    DC -->|dump raw OHLCV| S3
    DC -->|publish event| RD
    RD -->|subscribe| DA
    DA -->|read raw data| S3
    DA -->|write indicators| PG
    CL -->|purge expired| S3
    CL -->|purge expired| PG
    SV -->|periodic sync| PG
    FE -->|/api/ proxy| SV
    FE -->|serve UI| User[End User]
```

## Data Flow

```mermaid
sequenceDiagram
    participant B as Binance API
    participant DC as Data Collector
    participant S3 as S3 (LocalStack)
    participant R as Redis
    participant DA as Data Analyzer
    participant PG as PostgreSQL
    participant SV as Spring Server
    participant U as User

    DC->>B: GET /api/v3/klines (per symbol, per interval)
    B-->>DC: OHLCV candles
    DC->>S3: PUT raw JSON
    DC->>R: PUBLISH {symbol, interval, s3_key}
    R-->>DA: event
    DA->>S3: GET raw JSON
    DA->>DA: compute SMA, EMA, RSI, MACD, Stoch
    DA->>PG: UPSERT indicators + signals
    SV->>PG: SELECT latest indicators (periodic sync)
    U->>SV: GET /api/analysis?symbol=BTCUSDT
    SV-->>U: indicators + summary
```

## Python Monorepo — 1 Docker Image, 3 Entrypoints

Single image built from one Python codebase. Container factory wires all dependencies; entrypoint picks which binary runs.

```
python/
├── cmd/
│   ├── collector.py        # builds CollectorContainer, calls .run()
│   ├── analyzer.py         # builds AnalyzerContainer, calls .run()
│   └── cleaner.py          # builds CleanerContainer, calls .run()
├── container/
│   ├── collector.py        # CollectorContainer(config) → wires BinanceClient, S3Client, RedisPublisher
│   ├── analyzer.py         # AnalyzerContainer(config) → wires RedisSubscriber, S3Client, IndicatorService, PgClient
│   └── cleaner.py          # CleanerContainer(config) → wires S3Client, PgClient, RetentionPolicy
├── internal/
│   ├── binance/
│   │   ├── client.py       # BinanceClient (interface: fetch_klines)
│   │   └── model.py        # Candle dataclass
│   ├── analysis/
│   │   ├── indicators.py   # pure functions: sma, ema, rsi, macd, stochastic
│   │   └── service.py      # IndicatorService (orchestrates indicators → signals → summary)
│   ├── storage/
│   │   └── s3.py           # S3Client (interface: put, get, delete, list)
│   ├── db/
│   │   └── pg.py           # PgClient (interface: upsert_candles, upsert_indicators, delete_before)
│   └── pubsub/
│       └── redis.py        # RedisPublisher / RedisSubscriber (interface: publish, subscribe)
├── config.py               # reads env vars → Config dataclass
├── Dockerfile
└── requirements.txt
```

### Container Pattern (DI)

```python
# container/collector.py
class CollectorContainer:
    def __init__(self, config: Config):
        self.s3 = S3Client(config.s3_endpoint, config.s3_bucket)
        self.redis = RedisPublisher(config.redis_url)
        self.binance = BinanceClient(config.binance_base_url)

    def run(self):
        """Fetch all symbols/intervals, dump to S3, publish events."""
        for symbol in self.config.symbols:
            for interval in self.config.intervals:
                candles = self.binance.fetch_klines(symbol, interval)
                key = self.s3.put(candles, symbol, interval)
                self.redis.publish("candle.collected", {symbol, interval, key})

# cmd/collector.py
if __name__ == "__main__":
    config = Config.from_env()
    container = CollectorContainer(config)
    container.run()
```

### Testing — swap real clients for fakes

```python
# test: inject fakes into container
container = CollectorContainer.__new__(CollectorContainer)
container.binance = FakeBinanceClient(fixture_candles)
container.s3 = FakeS3Client()
container.redis = FakeRedisPublisher()
container.run()

assert container.s3.stored_keys == ["raw/BTCUSDT/1h/..."]
assert container.redis.published == [{"symbol": "BTCUSDT", ...}]
```

### K8s Manifests

```yaml
# CronJob — collector (runs every 5 min, exits after one pass)
apiVersion: batch/v1
kind: CronJob
metadata:
  name: collector
spec:
  schedule: "*/5 * * * *"
  jobTemplate:
    spec:
      template:
        spec:
          containers:
          - name: collector
            image: crypto-python:latest
            command: ["python", "-m", "cmd.collector"]
          restartPolicy: OnFailure

---
# Deployment — analyzer (long-running worker, subscribes to Redis)
apiVersion: apps/v1
kind: Deployment
metadata:
  name: analyzer
spec:
  replicas: 1
  template:
    spec:
      containers:
      - name: analyzer
        image: crypto-python:latest
        command: ["python", "-m", "cmd.analyzer"]

---
# CronJob — cleaner (runs every 5 min, purges old data)
apiVersion: batch/v1
kind: CronJob
metadata:
  name: cleaner
spec:
  schedule: "*/5 * * * *"
  jobTemplate:
    spec:
      template:
        spec:
          containers:
          - name: cleaner
            image: crypto-python:latest
            command: ["python", "-m", "cmd.cleaner"]
          restartPolicy: OnFailure
```

## Components

### collector (CronJob)
- Fetches klines from Binance per `(symbol, interval)` pair
- Dumps raw OHLCV JSON to S3 keyed as `raw/{symbol}/{interval}/{timestamp}.json`
- Publishes event to Redis channel `candle.collected`
- Exits after one pass

### analyzer (Deployment — long-running worker)
- Subscribes to Redis `candle.collected`, blocks waiting for events
- Reads raw data from S3, computes indicators:
  - Moving Averages: SMA/EMA (10, 20, 30, 50, 100, 200)
  - Oscillators: RSI(14), MACD(12,26,9), Stochastic(14,3,3)
  - Summary: count Buy/Sell/Neutral → overall signal
- Upserts results to PostgreSQL

### cleaner (CronJob)
- Runs every 5 min, exits after one pass
- Purges S3 objects and Postgres rows older than retention policy:

| Interval | Retention |
|----------|-----------|
| 1m       | 1 day     |
| 5m       | 3 days    |
| 15m      | 7 days    |
| 1h       | 30 days   |
| 4h       | 90 days   |
| 1d       | 1 year    |

### Web Server (Java, Spring Boot)
- Container pattern for DI (same idea, Spring-native)

```
server/
├── src/main/java/com/crypto/
│   ├── Application.java
│   ├── config/
│   │   └── AppConfig.java          # @Configuration — beans for PgClient, CacheService
│   ├── domain/
│   │   ├── Indicator.java           # entity
│   │   ├── Summary.java             # entity
│   │   └── AnalysisResult.java      # aggregated response DTO
│   ├── repository/
│   │   └── IndicatorRepository.java # interface → Spring Data / JDBC template
│   ├── service/
│   │   ├── CacheService.java        # in-memory cache, periodic sync from Postgres
│   │   └── AnalysisService.java     # reads from cache, formats response
│   └── controller/
│       └── AnalysisController.java  # GET /api/analysis?symbol=BTCUSDT&interval=1h
├── src/test/java/com/crypto/
│   ├── service/
│   │   └── AnalysisServiceTest.java # inject mock IndicatorRepository
│   └── controller/
│       └── AnalysisControllerTest.java # MockMvc, mock AnalysisService
└── build.gradle / pom.xml
```

- `CacheService` syncs with Postgres on a `@Scheduled` interval, serves from memory
- Tests inject mocks via constructor / `@MockBean` — no real DB needed for unit tests

## DB Schema

```sql
-- raw candle data (also in S3, this is for analyzer lookback)
CREATE TABLE candles (
    symbol      TEXT,
    interval    TEXT,
    timestamp   BIGINT,
    open        DECIMAL,
    high        DECIMAL,
    low         DECIMAL,
    close       DECIMAL,
    volume      DECIMAL,
    PRIMARY KEY (symbol, interval, timestamp)
);

-- computed indicators
CREATE TABLE indicators (
    symbol      TEXT,
    interval    TEXT,
    timestamp   BIGINT,
    name        TEXT,        -- e.g. "SMA_50", "RSI_14", "MACD"
    value       DECIMAL,
    signal      TEXT,        -- "Buy" | "Sell" | "Neutral"
    PRIMARY KEY (symbol, interval, timestamp, name)
);

-- overall summary per symbol/interval
CREATE TABLE summaries (
    symbol      TEXT,
    interval    TEXT,
    timestamp   BIGINT,
    ma_buy      INT,
    ma_sell     INT,
    ma_neutral  INT,
    ma_overall  TEXT,
    osc_buy     INT,
    osc_sell    INT,
    osc_neutral INT,
    osc_overall TEXT,
    overall     TEXT,
    PRIMARY KEY (symbol, interval, timestamp)
);
```

## Observability

```mermaid
graph TB
    subgraph K8s Cluster
        subgraph "Application Pods"
            DC[collector<br/>CronJob]
            DA[analyzer<br/>Deployment]
            CL[cleaner<br/>CronJob]
            SV[spring-server<br/>Deployment]
            FE[frontend<br/>Deployment]
        end

        subgraph "Metrics Pipeline"
            PG_GW[Pushgateway<br/>:9091]
            PR[Prometheus<br/>:9090]
        end

        subgraph "Log Pipeline"
            VE[Vector<br/>DaemonSet]
            LK[Loki<br/>:3100]
        end

        subgraph "Visualization"
            GR[Grafana<br/>:3000<br/>crypta-o11y.leanstax.com]
        end
    end

    %% Metrics flow
    DC -->|push on completion| PG_GW
    DA -->|push on completion| PG_GW
    CL -->|push on completion| PG_GW
    PR -->|scrape /metrics| PG_GW
    PR -->|scrape /actuator/prometheus| SV

    %% Log flow
    DC -->|stdout JSON| VE
    DA -->|stdout JSON| VE
    CL -->|stdout JSON| VE
    SV -->|stdout| VE
    FE -->|nginx access logs| VE
    VE -->|kubernetes_logs source<br/>ship to Loki| LK

    %% Grafana datasources
    PR -->|datasource| GR
    LK -->|datasource| GR
```

### Spring Server
- Spring Actuator + Micrometer → exposes `/actuator/prometheus`
- Metrics:
  - `http_server_requests` (latency, status codes, per endpoint) — auto
  - `cache.sync.duration` — custom timer on DB sync
  - `analysis.requests.total` — custom counter by symbol/interval
- Health: `/actuator/health` (DB connectivity, cache freshness)

### Python Jobs
- Prometheus Pushgateway — jobs are short-lived (CronJob), can't be scraped, so push on completion
- Metrics:
  - `collector_run_duration_seconds` — how long each collection took
  - `collector_candles_fetched` — count by symbol/interval
  - `analyzer_run_duration_seconds`
  - `analyzer_indicators_computed`
  - `cleaner_rows_deleted` — count by table
- Structured JSON logging (symbol, interval, duration_ms, status)

### Logs — Vector + Loki
- **Vector** (DaemonSet) — tails pod stdout, ships to Loki. Single binary, ~30MB RAM
- **Loki** — log storage, queryable from Grafana
- All apps log structured JSON to stdout, Vector picks it up automatically
- Grafana queries: `{app="collector"} |= "error"`, `{app="spring-server"} | json`

### Grafana Dashboards
- **System**: request rate, latency p50/p95/p99, error rate, uptime (`up{}`)
- **Business**: collector runs, candles fetched, analysis freshness, cleaner activity
- **Logs**: live tail + search per service
- Alerts: collector not running for >10 min, analyzer lag, error spike

### K8s
- Liveness probe: `/actuator/health` (Spring), process exit code (Python jobs)
- Readiness probe: `/actuator/health` (Spring)
- Prometheus scrapes via `ServiceMonitor` or pod annotations

### Infra (Docker Compose / K8s)
```yaml
prometheus:
  image: prom/prometheus
  volumes:
    - ./prometheus.yml:/etc/prometheus/prometheus.yml

pushgateway:
  image: prom/pushgateway

loki:
  image: grafana/loki

vector:
  image: timberio/vector
  volumes:
    - /var/log/pods:/var/log/pods

grafana:
  image: grafana/grafana
  environment:
    - GF_SECURITY_ADMIN_PASSWORD=admin
```

## Testing

### Python — Unit Tests (pytest)

| Module | What to test | Mocking |
|---|---|---|
| `internal/analysis/indicators.py` | SMA, EMA, RSI, MACD, Stochastic math against known values | None — pure functions |
| `internal/analysis/service.py` | Signal logic (RSI > 70 = Sell, etc.), summary aggregation | None — pure logic |
| `internal/binance/client.py` | Parses kline response correctly | Mock HTTP response |
| `internal/storage/s3.py` | Put/get/delete/list | FakeS3Client (in-memory dict) |
| `internal/db/pg.py` | Upsert/delete queries | FakePgClient |
| `internal/pubsub/redis.py` | Publish/subscribe | FakeRedisClient |
| `container/collector.py` | Full collector flow: fetch → S3 → publish | Inject all fakes |
| `container/analyzer.py` | Full analyzer flow: receive event → S3 → compute → DB | Inject all fakes |
| `container/cleaner.py` | Purges correct rows based on retention config | Inject fakes |

```bash
cd python && pytest tests/ -v
```

### Java — Unit Tests (JUnit 5 + Mockito)

| Class | What to test | Mocking |
|---|---|---|
| `AnalysisService` | Formats response from cached data correctly | Mock `IndicatorRepository` |
| `CacheService` | Syncs data, serves from memory, handles empty state | Mock `IndicatorRepository` |
| `AnalysisController` | Correct HTTP status, response shape, 404 on unknown symbol | MockMvc + mock `AnalysisService` |

```bash
cd server && ./gradlew test
```

### E2E Tests (Docker Compose)

Full pipeline test — spin up all infra, run collector→analyzer→server, assert API response.

```mermaid
sequenceDiagram
    participant T as Test Runner
    participant DC as Collector
    participant S3 as LocalStack S3
    participant R as Redis
    participant DA as Analyzer
    participant PG as Postgres
    participant SV as Spring Server

    T->>T: docker compose up (infra + apps)
    T->>DC: trigger collector run
    DC->>S3: dump candles
    DC->>R: publish event
    R-->>DA: event
    DA->>PG: write indicators
    T->>T: wait for DB populated (poll)
    T->>SV: GET /api/analysis/BTCUSDT?interval=1h
    T->>T: assert response has moving_averages, oscillators, summary
    T->>SV: GET /api/symbols
    T->>T: assert BTCUSDT in list
    T->>SV: GET /api/analysis/INVALIDPAIR
    T->>T: assert 404
    T->>T: docker compose down
```

```bash
# run from repo root
docker compose -f docker-compose.test.yml up -d
pytest tests/e2e/ -v
docker compose -f docker-compose.test.yml down
```

E2E test cases:
- **Happy path**: collector fetches → analyzer computes → server returns valid analysis
- **Multi-symbol**: add ETHUSDT, verify both symbols in `/api/symbols` and both return analysis
- **Interval switch**: request different intervals, verify different results
- **404**: unknown symbol returns error
- **Stale data**: cleaner removes old data, server reflects updated state
- **Health**: `/api/health` returns ok + last_sync timestamp

## CI/CD

```mermaid
graph LR
    subgraph "GitHub Actions"
        A[Push / PR] --> B[Lint + Unit Tests]
        B --> C[Build Docker Images]
        C --> D[E2E Tests]
        D --> E[Push Images to Registry]
        E --> F[Deploy to K8s]
    end
```

### Pipeline Stages

**1. Lint + Unit Tests** (parallel)
```yaml
jobs:
  python-test:
    runs-on: ubuntu-latest
    steps:
      - run: cd python && pip install -r requirements.txt
      - run: cd python && pytest tests/ -v --tb=short

  java-test:
    runs-on: ubuntu-latest
    steps:
      - run: cd server && ./gradlew test

  react-lint:
    runs-on: ubuntu-latest
    steps:
      - run: cd frontend && npm ci && npm run lint && npm run build
```

**2. Build Docker Images**
- Build `crypto-python`, `crypto-server`, `crypto-frontend` images
- Tag with git SHA

**3. E2E Tests**
- `docker compose -f docker-compose.test.yml up`
- Run `pytest tests/e2e/`
- Tear down

**4. Push to Registry** (main branch only)
- Push images to container registry (GHCR / DockerHub)

**5. Deploy to K8s** (main branch only)
- `kubectl set image` or Kustomize/Helm to roll out new images on k3s cluster

## Tech Stack

| Component | Tech |
|-----------|------|
| Collector, Analyzer, Cleaner | Python 3 (1 image, 3 entrypoints) |
| Web Server | Java, Spring Boot |
| Message Queue | Redis / Valkey pub/sub |
| Object Storage | LocalStack S3 |
| Database | PostgreSQL |
| O11y | Vector + Loki + Prometheus + Pushgateway + Grafana |
| Testing | pytest (Python), JUnit 5 + Mockito (Java), pytest E2E |
| CI/CD | GitHub Actions → build → test → push → deploy |
| Infra | K8s (CronJob + Deployment), Docker Compose for local dev |

## Rubric Coverage

| Requirement | Covered by |
|-------------|-----------|
| Web application | Spring server |
| Data collection | Data Collector |
| Data analyzer | Data Analyzer |
| Unit tests | Indicator math, analyzer logic |
| Data persistence | PostgreSQL + S3 |
| REST collaboration | Spring REST API |
| Production environment | K8s |
| Integration tests | End-to-end collector→analyzer→DB |
| Mock objects | Mock Binance API, mock S3 |
| Continuous integration | GitHub Actions |
| Production monitoring | Prometheus + Grafana + Spring Actuator + Pushgateway |
| Event collaboration | Redis pub/sub |
| Continuous delivery | Docker build + deploy pipeline |
