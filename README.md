# Pipeline Orchestrator

Template para orquestração de pipelines Python via HTTP com observabilidade.

> Quem monitora não pode morrer junto com o que é monitorado.

## Estrutura

```
pipeline-orchestrator/
├── pipeline.py        # ← SUA LÓGICA AQUI
├── worker.py          # Worker que executa o pipeline (Arch Linux)
├── .env               # Configuração (WORKER_URL)
├── .env.example       # Exemplo de .env
├── pyproject.toml
├── uv.lock
└── app/
    ├── main.py        # API orquestradora (macOS)
    └── jobs.py        # Persistência de jobs (SQLite)
```

## Como funciona

A API (macOS) orquestra e monitora. O worker (Arch Linux) executa o pipeline. O cronjob fica no macOS.

```
1. Cronjob (macOS)
   │  curl -X POST http://localhost:8000/pipelines/run
   ▼
2. API (macOS - app/main.py)
   │  cria job no SQLite (status: pending)
   │  abre thread em background
   ▼
3. Thread (macOS)
   │  atualiza job (status: running)
   │  HTTP POST → http://<arch-linux>:8001/execute
   ▼
4. Worker (Arch Linux - worker.py)
   │  executa pipeline.run()
   │  devolve resultado ou erro
   ▼
5. Thread (macOS - de volta)
   │  atualiza job no SQLite (status: completed ou failed)
   ▼
6. Consulta
   GET /jobs ou GET /health no macOS
```

Se o Arch Linux cair, o passo 4 falha, mas o passo 5 ainda acontece — o job é registrado como `failed` com o erro `Connection refused`. Você fica sabendo sem precisar de SSH.

## Guia de configuração

### Pré-requisitos

Nas duas máquinas:
- Python 3.12+
- uv ([instalar](https://docs.astral.sh/uv/getting-started/installation/))
- As duas máquinas na mesma rede Wi-Fi/cabo

### Passo 1: Descubra os IPs

No **Arch Linux**:

```bash
ip addr show | grep "inet " | grep -v 127.0.0.1
# anote o IP, ex: 192.168.1.100
```

No **macOS**:

```bash
ipconfig getifaddr en0
# anote o IP, ex: 192.168.1.200
```

### Passo 2: Configure o Arch Linux (worker)

```bash
git clone <url-do-repo>
cd pipeline-orchestrator
uv sync
uv run uvicorn worker:app --host 0.0.0.0 --port 8001
```

Teste no próprio Arch Linux:

```bash
curl http://localhost:8001/health
# deve retornar: {"status":"ok", ...}
```

### Passo 3: Configure o macOS (API)

```bash
git clone <url-do-repo>
cd pipeline-orchestrator
uv sync
```

Crie o arquivo `.env` com o IP do Arch Linux:

```bash
cp .env.example .env
```

Edite o `.env`:

```
WORKER_URL=http://192.168.1.100:8001
```

Suba a API:

```bash
uv run uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### Passo 4: Teste a conexão

No macOS:

```bash
# Verifica se API e worker estão funcionando
curl http://localhost:8000/health
# deve retornar: {"database":"ok", "worker":"ok", "status":"ok", ...}

# Dispara o pipeline
curl -X POST http://localhost:8000/pipelines/run

# Lista os jobs
curl http://localhost:8000/jobs
```

### Passo 5: Configure o cronjob no macOS

```bash
crontab -e
```

Adicione a linha (exemplo: a cada 1 minuto):

```
* * * * * curl -s -X POST http://localhost:8000/pipelines/run >> /tmp/pipeline-cron.log 2>&1
```

A partir daqui, o sistema roda sozinho. Se o Arch Linux cair, os jobs serão registrados como `failed` e você verá via `GET /health` ou `GET /jobs`.

## Endpoints

| Metodo | Endpoint              | Descricao                        |
|--------|-----------------------|----------------------------------|
| POST   | /pipelines/run        | Dispara o pipeline               |
| GET    | /jobs/{job_id}        | Consulta status de um job        |
| GET    | /jobs                 | Lista todos os jobs              |
| GET    | /health               | Health check (API + worker)      |

Documentacao interativa: http://localhost:8000/docs

## Consultando o resultado

```bash
# Dispara e captura o job_id
JOB_ID=$(curl -s -X POST http://localhost:8000/pipelines/run | python3 -c "import sys,json; print(json.load(sys.stdin)['job_id'])")

# Consulta o status
curl http://localhost:8000/jobs/$JOB_ID
```

Exemplo de resposta:

```json
{
  "job_id": "a3f1c2d4-...",
  "status": "completed",
  "created_at": "2026-03-12T11:37:00",
  "started_at": "2026-03-12T11:37:00",
  "finished_at": "2026-03-12T11:37:01",
  "result": "Mensagem: sao 11:37 de 12 de marco de 2026",
  "error": null
}
```

## Adaptando para um novo projeto

1. Abra `pipeline.py`
2. Troque o conteudo da funcao `run()` pela logica do seu pipeline
3. A funcao deve retornar uma string descrevendo o resultado (ex: "15.420 linhas atualizadas")
4. O resto da API nao precisa mudar
