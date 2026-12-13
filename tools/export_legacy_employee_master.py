"""Read-only legacy employee export. Run locally with an authorized read-only PostgreSQL account."""
import csv
import getpass
import os
from pathlib import Path
import psycopg2

FIELDS=("employee_id","employee_name","division","department","designation","employee_type","shift","status","joining_date","monthly_salary","pf_applicable","esic_applicable")
def main():
    dsn=os.environ.get("LEGACY_READONLY_DSN") or getpass.getpass("Authorized read-only PostgreSQL connection string: ")
    if not dsn:raise SystemExit("Connection string required")
    target=Path("legacy_employee_master.csv")
    with psycopg2.connect(dsn,connect_timeout=10) as conn:
        conn.set_session(readonly=True)
        with conn.cursor() as cur:
            cur.execute("SELECT column_name FROM information_schema.columns WHERE table_schema='public' AND table_name='employees'")
            available={r[0] for r in cur.fetchall()}
            required={"employee_id","employee_name","division","status"}
            if not required<=available:raise SystemExit("Unexpected legacy schema; export stopped")
            fields=[f for f in FIELDS if f in available]
            from psycopg2 import sql
            cur.execute(sql.SQL("SELECT {} FROM public.employees ORDER BY employee_id").format(sql.SQL(",").join(map(sql.Identifier,fields))))
            records=cur.fetchall()
    with target.open("x",encoding="utf-8-sig",newline="") as f:
        writer=csv.writer(f);writer.writerow(fields);writer.writerows(records)
    print(f"Exported {len(records)} employees to {target.resolve()}. Keep this confidential file local.")
if __name__=="__main__":main()
