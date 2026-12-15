"""V13.4: public login-only artwork, isolated from ERP data."""
import os, json, hashlib, re
from contextlib import contextmanager
from fastapi import Depends, HTTPException, Request
from fastapi.responses import Response, JSONResponse
from pydantic import BaseModel, Field
from typing import Literal

LIMIT=40*1024*1024
TOTAL=160*1024*1024
ID=re.compile(r"^[a-f0-9]{64}$")
class Preferences(BaseModel):
    mode:Literal["animation","video","image"]="video"
    theme:Literal["aurora","ocean","violet","space","corporate","nature"]="ocean"
    glass:int=Field(75,ge=25,le=100)
    brightness:int=Field(80,ge=20,le=100)
    blur:int=Field(0,ge=0,le=16)
    speed:float=Field(1,ge=.5,le=1.5)
    quality:Literal["auto","hd","fhd","uhd"]="auto"
    performance:Literal["eco","balanced","ultra"]="balanced"
    transition:Literal["cinematic","smooth","instant"]="cinematic"
    welcome:str=Field("Welcome",max_length=60)
    rotation:Literal[0,15,30,60]=30
    assignments:dict[str,str]=Field(default_factory=dict,max_length=3)
    selected:str=Field("",max_length=64)
    engine:Literal["real","reality"]="real"
    audio:bool=False
class Media(BaseModel):
    id:str=Field(pattern=r"^[a-f0-9]{64}$")
    name:str=Field(min_length=1,max_length=120)
    kind:Literal["video","image"]
class Manifest(BaseModel):
    preferences:Preferences
    media:list[Media]=Field(max_length=10)

def validate_manifest(m):
    ids={x.id for x in m.media}
    p=m.preferences
    if len(ids)!=len(m.media) or set(p.assignments)-{"admin","hr","md"} or any(v and v not in ids for v in p.assignments.values()):
        raise HTTPException(422,"Invalid library or role assignment")
    if p.mode!="animation" and not any(x.id==p.selected and x.kind==p.mode for x in m.media):
        raise HTTPException(422,"Select a published background of the chosen kind")
def mime_kind(data,mime):
    if mime=="video/mp4" and len(data)>12 and data[4:8]==b"ftyp":return "video"
    if mime=="image/png" and data.startswith(b"\x89PNG\r\n\x1a\n"):return "image"
    if mime=="image/jpeg" and data.startswith(b"\xff\xd8\xff"):return "image"
    if mime=="image/webp" and data[:4]==b"RIFF" and data[8:12]==b"WEBP":return "image"
    raise HTTPException(415,"Only MP4, PNG, JPEG and WebP backgrounds are accepted")
def byte_range(header,size):
    if not header:return 0,size-1,200
    match=re.fullmatch(r"bytes=(\d*)-(\d*)",header)
    if not match or not any(match.groups()):raise HTTPException(416,"Invalid range",headers={"Content-Range":f"bytes */{size}"})
    first,last=match.groups()
    if not first:start=max(0,size-int(last));end=size-1
    else:start=int(first);end=min(size-1,int(last)) if last else size-1
    if start>end or start>=size:raise HTTPException(416,"Invalid range",headers={"Content-Range":f"bytes */{size}"})
    return start,end,206

@contextmanager
def database():
    dsn=os.environ.get("ERP_APPEARANCE_DATABASE_URL","").strip()
    if not dsn:raise HTTPException(503,"Shared appearance storage is not configured")
    import psycopg2
    from psycopg2.extensions import parse_dsn
    # Fail closed: never use the ERP database or generic DATABASE_URL.
    try:
        if parse_dsn(dsn).get("dbname")!="erp_appearance":raise ValueError()
        conn=psycopg2.connect(dsn,sslmode="require",connect_timeout=8)
    except Exception:raise HTTPException(503,"Dedicated appearance database unavailable")
    try:
        with conn:
            with conn.cursor() as c:
                c.execute("SELECT current_database()")
                if c.fetchone()[0]!="erp_appearance":raise HTTPException(503,"Wrong appearance database")
                c.execute("CREATE TABLE IF NOT EXISTS appearance_media (id text PRIMARY KEY, mime text NOT NULL, kind text NOT NULL, data bytea NOT NULL, size integer NOT NULL)")
                c.execute("CREATE TABLE IF NOT EXISTS appearance_manifest (id integer PRIMARY KEY CHECK(id=1), body jsonb NOT NULL)")
                yield c
    except HTTPException:raise
    except psycopg2.Error:raise HTTPException(503,"Appearance storage operation failed")
    finally:conn.close()
def install_appearance(app,permit):
    admin=permit("admin")
    @app.get("/v134/appearance")
    def manifest():
        if not os.environ.get("ERP_APPEARANCE_DATABASE_URL"):return {"configured":False,"manifest":None}
        with database() as c:
            c.execute("SELECT body FROM appearance_manifest WHERE id=1")
            row=c.fetchone()
        return JSONResponse({"configured":True,"manifest":row[0] if row else None},headers={"Cache-Control":"no-store"})
    @app.put("/v134/appearance/media")
    async def upload(request:Request,user=Depends(admin)):
        mime=request.headers.get("content-type","").split(";")[0]
        if mime not in ("video/mp4","image/png","image/jpeg","image/webp"):raise HTTPException(415,"Unsupported media")
        data=bytearray()
        async for chunk in request.stream():
            if len(data)+len(chunk)>LIMIT:raise HTTPException(413,"Background exceeds 40 MiB")
            data.extend(chunk)
        kind=mime_kind(data,mime)
        ident=hashlib.sha256(data).hexdigest()
        # DB work runs in a thread, not the async request loop.
        from starlette.concurrency import run_in_threadpool
        def save():
            with database() as c:
                c.execute("LOCK TABLE appearance_media IN SHARE ROW EXCLUSIVE MODE")
                c.execute("SELECT 1 FROM appearance_media WHERE id=%s",(ident,))
                if not c.fetchone():
                    c.execute("SELECT COALESCE(SUM(size),0) FROM appearance_media")
                    if c.fetchone()[0]+len(data)>TOTAL:raise HTTPException(413,"Shared media storage quota reached")
                    c.execute("INSERT INTO appearance_media VALUES (%s,%s,%s,%s,%s)",(ident,mime,kind,bytes(data),len(data)))
        await run_in_threadpool(save)
        return {"id":ident,"kind":kind}
    @app.put("/v134/appearance")
    def publish(m:Manifest,user=Depends(admin)):
        validate_manifest(m)
        with database() as c:
            c.execute("LOCK TABLE appearance_media IN SHARE ROW EXCLUSIVE MODE")
            for item in m.media:
                c.execute("SELECT kind FROM appearance_media WHERE id=%s",(item.id,))
                row=c.fetchone()
                if not row or row[0]!=item.kind:raise HTTPException(422,"Missing or incompatible uploaded media")
            c.execute("INSERT INTO appearance_manifest VALUES (1,%s::jsonb) ON CONFLICT(id) DO UPDATE SET body=EXCLUDED.body",(m.model_dump_json(),))
            c.execute("DELETE FROM appearance_media WHERE NOT (id=ANY(%s::text[]))",([x.id for x in m.media],))
        return {"saved":True}
    @app.get("/v134/appearance/media/{ident}")
    def media(ident:str,request:Request):
        if not ID.fullmatch(ident):raise HTTPException(404,"Not found")
        with database() as c:
            c.execute("SELECT body FROM appearance_manifest WHERE id=1")
            row=c.fetchone()
            if not row or ident not in {x["id"] for x in row[0]["media"]}:raise HTTPException(404,"Not found")
            c.execute("SELECT mime,size FROM appearance_media WHERE id=%s",(ident,))
            row=c.fetchone()
            if not row:raise HTTPException(404,"Not found")
            mime,size=row
            start,end,status=byte_range(request.headers.get("range"),size)
            c.execute("SELECT substring(data from %s for %s) FROM appearance_media WHERE id=%s",(start+1,end-start+1,ident))
            data=bytes(c.fetchone()[0])
        headers={"Accept-Ranges":"bytes","Content-Length":str(len(data)),"Cache-Control":"public, max-age=3600","X-Content-Type-Options":"nosniff"}
        if status==206:headers["Content-Range"]=f"bytes {start}-{end}/{size}"
        return Response(data,status_code=status,media_type=mime,headers=headers)
