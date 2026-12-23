"""Serve only the isolated synthetic dataset."""
import os
from contextlib import closing

import psycopg2
from fastapi import FastAPI, HTTPException, Response

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)


@app.get("/api/sales")
def sales(response: Response, sku: str | None = None):
    try:
        with closing(psycopg2.connect(os.environ["DATABASE_URL"], sslmode="require",
                                      connect_timeout=8)) as conn:
            with conn.cursor() as cur:
                cur.execute("""SELECT payload FROM public.novaretail_demo_daily
                               WHERE (%s IS NULL OR sku = %s) ORDER BY sku, day""",
                            (sku, sku))
                rows = [r[0] for r in cur.fetchall()]
    except (KeyError, psycopg2.Error):
        raise HTTPException(503, "Demo database unavailable") from None
    response.headers["Cache-Control"] = "public, s-maxage=300"
    response.headers["X-Data-Source"] = "neon-synthetic"
    return rows
