import base64
import io
import tempfile
from pathlib import Path
from fastapi import FastAPI, File, Form, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from PIL import Image
from editor_engine import (
    add_subtle_date,
    add_watermark,
    apply_adjustments,
    apply_mood_2050,
    auto_hall_light_balance,
    fit_story_with_blur,
    smart_skin_smooth,
)

app = FastAPI(title="Nour Studio 2050")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE_DIR = Path(__file__).resolve().parent
WEB_DIR = BASE_DIR / "web"
WEB_DIR.mkdir(exist_ok=True)
app.mount("/static", StaticFiles(directory=str(WEB_DIR)), name="static")


@app.get("/", response_class=HTMLResponse)
def home() -> str:
    return (WEB_DIR / "index.html").read_text(encoding="utf-8")


@app.get("/favicon.ico")
def favicon() -> Response:
    return Response(status_code=204)


@app.post("/api/edit")
async def edit_photo(
    image: UploadFile = File(...),
    logo: UploadFile | None = File(default=None),
    mood: str = Form("Royal Gold"),
    hall_balance: bool = Form(True),
    skin_smooth: float = Form(0.35),
    brightness: float = Form(1.0),
    contrast: float = Form(1.0),
    color: float = Form(1.0),
    sharpness: float = Form(1.0),
    logo_opacity: float = Form(0.85),
    logo_position: str = Form("bottom_right"),
    story_mode: bool = Form(False),
    enable_date: bool = Form(False),
    date_text: str = Form(""),
    date_opacity: float = Form(0.22),
    date_position: str = Form("bottom_left"),
):
    img = Image.open(io.BytesIO(await image.read())).convert("RGB")

    if hall_balance:
        img = auto_hall_light_balance(img)

    img = apply_mood_2050(img, mood)
    img = smart_skin_smooth(img, strength=skin_smooth)
    img = apply_adjustments(
        img,
        brightness=brightness,
        contrast=contrast,
        color=color,
        sharpness=sharpness,
    )

    if story_mode:
        img = fit_story_with_blur(img)

    if enable_date and date_text.strip():
        img = add_subtle_date(
            img,
            date_text=date_text,
            opacity=date_opacity,
            position=date_position,
        )

    if logo is not None:
        logo_bytes = await logo.read()
        if logo_bytes:
            with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
                tmp.write(logo_bytes)
                tmp_path = tmp.name
            try:
                img = add_watermark(
                    img,
                    tmp_path,
                    opacity=logo_opacity,
                    position=logo_position,
                )
            finally:
                Path(tmp_path).unlink(missing_ok=True)

    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=95)
    b64 = base64.b64encode(buf.getvalue()).decode("utf-8")
    return JSONResponse({"image_base64": f"data:image/jpeg;base64,{b64}"})