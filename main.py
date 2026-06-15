import qrcode
import random
import string

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import RedirectResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from database import engine, SessionLocal
from models import Base, URL
from schemas import URLCreate
from io import BytesIO

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="URL Shortener API",
    version="1.0.0",
    description="LongURL to ShortURL API",
    docs_url="/docs",
    redoc_url="/redoc"
)

templates = Jinja2Templates(directory="templates")
app.mount("/static", StaticFiles(directory="static"), name="static")

# ── Helpers ────────────────────────────────────────────────────────────

def generate_short_code(length: int = 6):
    chars = string.ascii_letters + string.digits
    return "".join(random.choice(chars) for _ in range(length))

def get_unique_code(db, base_url: str):
    code = generate_short_code()
    short_url = f"{base_url}{code}"
    while db.query(URL).filter(URL.short_url == short_url).first():
        code = generate_short_code()
        short_url = f"{base_url}{code}"
    return code, short_url

# ── Basic endpoints ────────────────────────────────────────────────────

@app.get("/")
def root():
    return {"message": "URL Shortener API"}

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/ui")
def home(request: Request):
    return templates.TemplateResponse(request=request, name="index.html")

# ── API endpoint (used by the frontend JS) ─────────────────────────────

@app.post("/api/shorten")
def api_shorten(payload: URLCreate, request: Request):
    db = SessionLocal()
    try:
        long_url = str(payload.url)

        # Return existing short URL if already in DB
        existing = db.query(URL).filter(URL.long_url == long_url).first()
        if existing:
            code = existing.short_url.rstrip("/").split("/")[-1]
            return {
                "short_url": existing.short_url,
                "long_url":  existing.long_url,
                "qr_url":    f"{request.base_url}qr/{code}",
            }

        code, short_url = get_unique_code(db, str(request.base_url))
        new_url = URL(long_url=long_url, short_url=short_url)
        db.add(new_url)
        db.commit()

        return {
            "short_url": short_url,
            "long_url":  long_url,
            "qr_url":    f"{request.base_url}qr/{code}",
        }
    finally:
        db.close()

# ── QR code ────────────────────────────────────────────────────────────

@app.get("/qr/{short_code}")
def get_qr_code(short_code: str, request: Request):
    db = SessionLocal()
    try:
        short_url = f"{request.base_url}{short_code}"
        url = db.query(URL).filter(URL.short_url == short_url).first()
        if not url:
            raise HTTPException(status_code=404, detail="Short code not found")

        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=15,
            border=1,
        )
        qr.add_data(short_url)
        qr.make(fit=True)
        img = qr.make_image(fill_color="black", back_color="white")
        buffer = BytesIO()
        # pyrefly: ignore [unexpected-keyword]
        img.save(buffer, format="PNG")
        buffer.seek(0)

        return StreamingResponse(buffer, media_type="image/png")
    finally:
        db.close()

# ── Redirect ───────────────────────────────────────────────────────────

@app.get("/{short_code}")
def redirect_to_url(short_code: str, request: Request):
    if short_code in ("ui", "docs", "redoc", "health", "static", "api"):
        raise HTTPException(status_code=404, detail="Not found")

    db = SessionLocal()
    try:
        short_url = f"{request.base_url}{short_code}"
        url = db.query(URL).filter(URL.short_url == short_url).first()
        if not url:
            raise HTTPException(status_code=404, detail="Short code not found")
        return RedirectResponse(url=url.long_url, status_code=307)
    finally:
        db.close()


