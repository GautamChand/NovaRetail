"""Bootstrap the initial schema over Neon HTTPS for networks blocking port 5432."""
import json
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlparse
import httpx
from dotenv import dotenv_values

root = Path(__file__).resolve().parents[2]
config = dotenv_values(sys.argv[1])
url = config["DATABASE_URL"]
host = urlparse(url).hostname
if config.get("NEON_PROJECT_ID") != "twilight-paper-10888775" or not host.endswith(".neon.tech"):
    raise SystemExit("Unexpected project")


def batch(queries):
    response = httpx.post("https://" + host + "/sql",
                          headers={"Neon-Connection-String": url},
                          json={"queries": queries}, timeout=60)
    if not response.is_success:
        print(response.status_code, response.text[:180])
        raise SystemExit(1)
    return response.json()["results"][-1]["rows"]


def query(sql, *params):
    return dict(query=sql, params=list(params))


exists = batch([query("SELECT to_regclass('public.alembic_version') AS version")])[0]["version"]
commands = []
if not exists:
    sql = subprocess.check_output([sys.executable, "-m", "alembic", "upgrade",
                                   "bb4834474f95", "--sql"], cwd=root / "backend", text=True)
    commands.extend(query(q.strip()) for q in sql.split(";")
                    if q.strip() not in ("", "BEGIN", "COMMIT"))
rows = json.loads((root / "frontend/demo.json").read_bytes())
commands.extend([
    query("""CREATE TABLE IF NOT EXISTS public.novaretail_demo_daily (
        sku text NOT NULL, day date NOT NULL, payload jsonb NOT NULL, PRIMARY KEY (sku, day))"""),
    query("""INSERT INTO public.novaretail_demo_daily
        SELECT r->>'sku', (r->>'date')::date, r FROM jsonb_array_elements($1::jsonb) r
        ON CONFLICT (sku, day) DO UPDATE SET payload=excluded.payload""", json.dumps(rows)),
    query("SELECT version_num FROM public.alembic_version")])
print("Migration", batch(commands))
result = batch([query("SELECT payload FROM public.novaretail_demo_daily ORDER BY sku,day")])
if [r["payload"] for r in result] != rows:
    raise ValueError("Demo data verification failed")
print("Verified", len(rows), "demo rows")
