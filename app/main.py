"""
CRM Ferronik - Aplicación Principal FastAPI
"""
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import os

from .database import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Inicializa la base de datos al arrancar"""
    print("[*] Iniciando CRM Ferronik...")
    init_db()
    print("[OK] Base de datos inicializada")
    yield
    print("[*] Cerrando CRM Ferronik...")


app = FastAPI(
    title="CRM Ferronik",
    description="Sistema de gestión de ventas multi-canal con control de IVA",
    version="1.0.0",
    lifespan=lifespan
)

# Configurar CORS para el frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:8000"],  # Vite dev + producción
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Directorio base
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRONTEND_DIST = os.path.join(BASE_DIR, "frontend", "dist")

# Crear directorios si no existen
os.makedirs(os.path.join(BASE_DIR, "static"), exist_ok=True)
os.makedirs(os.path.join(BASE_DIR, "templates"), exist_ok=True)

# Montar archivos estáticos del frontend (producción)
if os.path.exists(FRONTEND_DIST):
    app.mount("/assets", StaticFiles(directory=os.path.join(FRONTEND_DIST, "assets")), name="frontend-assets")

# Montar archivos estáticos legacy (para compatibilidad)
app.mount("/static", StaticFiles(directory=os.path.join(BASE_DIR, "static")), name="static")


# Templates Jinja2 (legacy - solo para compatibilidad)
templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "templates"))


# ============================================================
# RUTAS PRINCIPALES (SPA FRONTEND)
# ============================================================

@app.get("/", response_class=HTMLResponse)
async def root(request: Request):
    """Serve Legacy Dashboard"""
    return templates.TemplateResponse("index.html", {"request": request})



@app.get("/ventas", response_class=HTMLResponse)
async def ventas_page(request: Request):
    """Página de ventas"""
    return templates.TemplateResponse("ventas.html", {"request": request})


@app.get("/productos", response_class=HTMLResponse)
async def productos_page(request: Request):
    """Página de productos"""
    return templates.TemplateResponse("productos.html", {"request": request})


@app.get("/clientes", response_class=HTMLResponse)
async def clientes_page(request: Request):
    """Página de clientes"""
    return templates.TemplateResponse("clientes.html", {"request": request})


@app.get("/reportes", response_class=HTMLResponse)
async def reportes_page(request: Request):
    """Pagina de reportes"""
    return templates.TemplateResponse("reportes.html", {"request": request})


@app.get("/chequera", response_class=HTMLResponse)
async def chequera_page(request: Request):
    """Pagina de chequera"""
    return templates.TemplateResponse("chequera.html", {"request": request})


@app.get("/compras", response_class=HTMLResponse)
async def compras_page(request: Request):
    """Pagina de compras"""
    return templates.TemplateResponse("compras.html", {"request": request})


@app.get("/proveedores", response_class=HTMLResponse)
async def proveedores_page(request: Request):
    """Pagina de proveedores"""
    return templates.TemplateResponse("proveedores.html", {"request": request})


@app.get("/gastos", response_class=HTMLResponse)
async def gastos_page(request: Request):
    """Pagina de gastos"""
    return templates.TemplateResponse("gastos.html", {"request": request})


@app.get("/cajas", response_class=HTMLResponse)
async def cajas_page(request: Request):
    """Pagina de cajas"""
    return templates.TemplateResponse("cajas.html", {"request": request})


# ============================================================
# IMPORTAR ROUTERS DE API
# ============================================================

from .routers import productos, ventas, clientes, acopios, reportes, cheques, compras, proveedores, gastos, cajas, mercadolibre, vendedores, presupuestos

app.include_router(productos.router, prefix="/api/productos", tags=["Productos"])
app.include_router(ventas.router, prefix="/api/ventas", tags=["Ventas"])
app.include_router(clientes.router, prefix="/api/clientes", tags=["Clientes"])
app.include_router(acopios.router, prefix="/api/acopios", tags=["Acopios"])
app.include_router(reportes.router, prefix="/api/reportes", tags=["Reportes"])
app.include_router(cheques.router, prefix="/api/cheques", tags=["Cheques"])
app.include_router(compras.router, prefix="/api/compras", tags=["Compras"])
app.include_router(proveedores.router, prefix="/api/proveedores", tags=["Proveedores"])
app.include_router(gastos.router, prefix="/api/gastos", tags=["Gastos"])
app.include_router(cajas.router, prefix="/api/cajas", tags=["Cajas"])
app.include_router(mercadolibre.router, prefix="/api/ml", tags=["MercadoLibre"])
app.include_router(vendedores.router, prefix="/api/vendedores", tags=["Vendedores"])
app.include_router(presupuestos.router, prefix="/api/presupuestos", tags=["Presupuestos"])


@app.get("/comisiones", response_class=HTMLResponse)
async def comisiones_page(request: Request):
    """Página de comisiones"""
    return templates.TemplateResponse("comisiones.html", {"request": request})

@app.get("/presupuestos", response_class=HTMLResponse)
async def presupuestos_page(request: Request):
    """Página de presupuestos"""
    return templates.TemplateResponse("presupuestos.html", {"request": request})


@app.get("/mercadolibre/productos", response_class=HTMLResponse)
async def ml_productos_page(request: Request):
    """Página de vinculación de productos ML"""
    return templates.TemplateResponse("ml_productos.html", {"request": request})


@app.get("/mercadolibre/ventas", response_class=HTMLResponse)
async def ml_ventas_page(request: Request):
    """Página de ventas de MercadoLibre"""
    return templates.TemplateResponse("ml_ventas.html", {"request": request})


# ============================================================
# HEALTH CHECK
# ============================================================

@app.get("/api/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "ok", "app": "CRM Ferronik", "version": "1.0.0"}
