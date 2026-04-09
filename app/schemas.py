"""
CRM Ferronik - Schemas Pydantic
===============================
Schemas para validación de datos de entrada/salida de la API.
"""
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from enum import Enum


# ============================================================
# ENUMS
# ============================================================

class TipoVentaEnum(str, Enum):
    MERCADOLIBRE = "mercadolibre"
    MOSTRADOR_IVA = "mostrador_iva"
    MOSTRADOR_SIN_IVA = "mostrador_sin_iva"


class TipoFacturaEnum(str, Enum):
    A = "A"
    B = "B"
    SIN_FACTURA = "sin_factura"


class TipoMovimientoStockEnum(str, Enum):
    ENTRADA = "entrada"
    SALIDA = "salida"


class TipoMovimientoCCEnum(str, Enum):
    DEBE = "debe"
    HABER = "haber"


class FormaPagoMovimientoCCEnum(str, Enum):
    EFECTIVO = "efectivo"
    TRANSFERENCIA = "transferencia"
    TRANSFERENCIA_TERCEROS = "transferencia_terceros"
    CHEQUE = "cheque"


class MetodoPagoEnum(str, Enum):
    TRANSFERENCIA = "transferencia"
    EFECTIVO = "efectivo"
    CHEQUE = "cheque"
    MERCADOPAGO = "mercadopago"
    CUENTA_CORRIENTE = "cuenta_corriente"


class EstadoEntregaEnum(str, Enum):
    ENTREGADO = "entregado"
    PENDIENTE = "pendiente"


class EstadoChequeEnum(str, Enum):
    PENDIENTE = "pendiente"
    COBRADO = "cobrado"
    ENDOSADO = "endosado"
    RECHAZADO = "rechazado"


class TipoCompraEnum(str, Enum):
    C1 = "c1"  # Con IVA y retenciones
    C2 = "c2"  # Sin IVA


class DestinoCajaEnum(str, Enum):
    SANTANDER = "santander"
    MERCADOPAGO = "mercadopago"
    CAJA_EFECTIVO = "caja_efectivo"
    CAJA_FUERTE = "caja_fuerte"
    PROVEEDOR = "proveedor"


class TipoMovimientoComisionEnum(str, Enum):
    DEBE = "debe"
    HABER = "haber"


# ============================================================
# PROVEEDOR
# ============================================================

class ProveedorCreate(BaseModel):
    cuit_dni: str = Field(..., description="CUIT o DNI del proveedor")
    razon_social: str = Field(..., description="Razón Social o Nombre")
    rubro: Optional[str] = None
    tiene_cc: bool = Field(default=False, description="Si tiene Cuenta Corriente")
    telefono: Optional[str] = None
    email: Optional[str] = None
    direccion: Optional[str] = None
    observaciones: Optional[str] = None


class ProveedorUpdate(BaseModel):
    razon_social: Optional[str] = None
    rubro: Optional[str] = None
    tiene_cc: Optional[bool] = None
    telefono: Optional[str] = None
    email: Optional[str] = None
    direccion: Optional[str] = None
    observaciones: Optional[str] = None
    activo: Optional[bool] = None


class ProveedorResponse(BaseModel):
    id: int
    cuit_dni: str
    razon_social: str
    rubro: Optional[str]
    tiene_cc: bool
    saldo_cc: float
    saldo_facturas_impagas: float
    telefono: Optional[str]
    email: Optional[str]
    direccion: Optional[str]
    observaciones: Optional[str]
    activo: bool
    created_at: datetime
    
    class Config:
        from_attributes = True


# ============================================================
# PRODUCTO (INVENTARIO)
# ============================================================

class ProductoBase(BaseModel):
    codigo: str = Field(..., description="Codigo unico del producto")
    categoria: str = Field(..., description="Categoria del producto")
    nombre: str = Field(..., description="Nombre del producto")
    unidad_preferente: str = Field(default="unidad", description="Unidad para medir stock y costo: unidad, kg, metros")
    inventario_inicial: float = Field(default=0, description="Stock inicial en unidad preferente")
    costo_neto: float = Field(..., description="Costo neto por unidad preferente")
    # Conversion a unidad alternativa
    unidad_alternativa: Optional[str] = Field(None, description="Unidad alternativa para vender")
    factor_conversion: Optional[float] = Field(None, description="Factor: 1 unidad alternativa = X unidad preferente")
    ml_item_id: Optional[str] = Field(None, description="ID de MercadoLibre si aplica")


class ProductoCreate(ProductoBase):
    pass


class ProductoResponse(ProductoBase):
    stock_actual: float = Field(..., description="Stock calculado actual en unidad preferente")
    created_at: datetime
    
    class Config:
        from_attributes = True


# ============================================================
# CLIENTE
# ============================================================

class ClienteBase(BaseModel):
    nombre: str = Field(..., description="Nombre del cliente")
    cuit: Optional[str] = Field(None, description="CUIT del cliente")
    email: Optional[str] = None
    telefono: Optional[str] = None
    direccion: Optional[str] = None
    descripcion: str = Field(default="CF", description="Descripcion: CF, Revendedor, Corralón")
    tipo_fiscal: str = Field(default="consumidor_final")


class ClienteCreate(ClienteBase):
    pass


class ClienteResponse(ClienteBase):
    id: int
    saldo_cuenta_corriente: float = Field(default=0, description="Saldo de CC (Deuda). Positivo = Debe.")
    created_at: datetime
    
    class Config:
        from_attributes = True


# ============================================================
# CUENTA CORRIENTE (Ex Acopio Money)
# ============================================================

class MovimientoCCCreate(BaseModel):
    cliente_id: int
    tipo: TipoMovimientoCCEnum
    forma_pago: FormaPagoMovimientoCCEnum = Field(default=FormaPagoMovimientoCCEnum.EFECTIVO)
    proveedor_id: Optional[int] = Field(None, description="ID del proveedor (solo para transferencia a terceros)")
    monto: float = Field(..., gt=0)
    descripcion: Optional[str] = None
    metodo_pago: Optional[MetodoPagoEnum] = None
    destino_caja: Optional[DestinoCajaEnum] = None
    # Datos de cheque (si forma_pago == cheque)
    cheque_numero: Optional[str] = None
    cheque_cuit_emisor: Optional[str] = None
    cheque_banco: Optional[str] = None
    cheque_fecha_emision: Optional[datetime] = None
    cheque_fecha_cobro: Optional[datetime] = None


class MovimientoCCResponse(BaseModel):
    id: int
    fecha: datetime
    tipo: str
    monto: float
    descripcion: Optional[str]
    venta_id: Optional[int]
    
    class Config:
        from_attributes = True


class CuentaCorrienteDetalleResponse(BaseModel):
    cliente_id: int
    cliente_nombre: str
    saldo_total: float
    movimientos: List[MovimientoCCResponse]


# ============================================================
# VENTA
# ============================================================

class VentaItemCreate(BaseModel):
    producto_codigo: str
    cantidad: float = Field(default=1, gt=0)
    precio_unitario: float = Field(..., ge=0)
    unidad: Optional[str] = None
    factor: Optional[float] = 1.0


class VentaCreate(BaseModel):
    tipo_venta: TipoVentaEnum
    tipo_factura: Optional[TipoFacturaEnum] = None
    cliente_id: Optional[int] = None
    cliente_snapshot: Optional[str] = None # Eventual
    monto_ingresado: float = Field(..., description="Monto ingresado segun tipo de venta")
    items: List[VentaItemCreate] = Field(..., description="Items de la venta")
    observaciones: Optional[str] = None
    # Metodo de pago y entrega
    metodo_pago: MetodoPagoEnum = Field(default=MetodoPagoEnum.EFECTIVO)
    destino_caja: Optional[DestinoCajaEnum] = Field(None, description="Destino de fondos")
    entregado: EstadoEntregaEnum = Field(default=EstadoEntregaEnum.ENTREGADO)
    # Datos de cheque (si aplica)
    cheque_numero: Optional[str] = None
    cheque_cuit_emisor: Optional[str] = None
    cheque_banco: Optional[str] = None
    cheque_fecha_emision: Optional[datetime] = None
    cheque_fecha_cobro: Optional[datetime] = None
    # Solo para ML
    ml_order_id: Optional[str] = None
    ml_comision: Optional[float] = None
    ml_envio: Optional[float] = None
    # Comisiones
    vendedor_id: Optional[int] = None
    # Comisiones
    vendedor_id: Optional[int] = None
    comision_porcentaje: Optional[float] = None
    # Envío mostrador
    envio_cobrado: Optional[float] = 0
    envio_costo: Optional[float] = 0
    # Proveedor (para pagos directos)
    proveedor_id: Optional[int] = None


class VentaItemResponse(BaseModel):
    id: int
    producto_codigo: str
    cantidad: float
    cantidad_entregada: Optional[float] = 0.0
    precio_unitario: float
    unidad: Optional[str]
    factor: Optional[float]
    costo_unitario: Optional[float] = None
    
    class Config:
        from_attributes = True


class VentaResponse(BaseModel):
    id: int
    fecha: datetime
    tipo_venta: str
    tipo_factura: Optional[str]
    monto_ingresado: float
    neto: float
    iva: float
    total: float
    costo_total: float
    ganancia_neta: float
    iva_debito: float
    iva_credito: float
    iva_credito: float
    cliente_id: Optional[int]
    cliente_snapshot: Optional[str]
    metodo_pago: str
    estado_pago: str
    entregado: str
    entregado: str
    cheque_id: Optional[int]
    cheque: Optional[ChequeResponse] = None
    # ML
    ml_comision: Optional[float] = None
    ml_envio: Optional[float] = None
    # Envío mostrador
    envio_cobrado: Optional[float] = 0
    envio_costo: Optional[float] = 0
    # Comisiones
    vendedor_id: Optional[int] = None
    comision_porcentaje: Optional[float] = None
    observaciones: Optional[str]
    items: List[VentaItemResponse] = []
    created_at: datetime
    
    class Config:
        from_attributes = True


# ============================================================
# CHEQUE
# ============================================================

class ChequeCreate(BaseModel):
    numero: str = Field(..., description="Numero de cheque")
    cuit_emisor: str = Field(..., description="CUIT del emisor")
    banco: str = Field(..., description="Banco del cheque")
    fecha_emision: datetime = Field(..., description="Fecha de emision")
    fecha_cobro: datetime = Field(..., description="Fecha de cobro")
    monto: float = Field(..., gt=0)
    cliente_id: Optional[int] = None
    observaciones: Optional[str] = None


class ChequeResponse(BaseModel):
    id: int
    numero: str
    cuit_emisor: str
    banco: str
    fecha_emision: datetime
    fecha_cobro: datetime
    monto: float
    estado: str
    cliente_id: Optional[int]
    observaciones: Optional[str]
    created_at: datetime
    
    class Config:
        from_attributes = True


class ChequeUpdateEstado(BaseModel):
    estado: EstadoChequeEnum
    observaciones: Optional[str] = None


# ============================================================
# MOVIMIENTO STOCK
# ============================================================

class MovimientoStockCreate(BaseModel):
    producto_codigo: str
    tipo: TipoMovimientoStockEnum
    cantidad: float = Field(..., gt=0)
    motivo: Optional[str] = None


class MovimientoStockResponse(BaseModel):
    id: int
    producto_codigo: str
    fecha: datetime
    tipo: str
    cantidad: float
    motivo: Optional[str]
    
    class Config:
        from_attributes = True


# ============================================================
# GASTO
# ============================================================

class GastoCreate(BaseModel):
    categoria: str
    descripcion: Optional[str] = None
    monto_neto: float = Field(..., gt=0)
    con_iva: bool = Field(default=True, description="Si el gasto tiene IVA")
    proveedor: Optional[str] = None
    # Campos método pago
    metodo_pago: Optional[str] = "efectivo"
    destino_caja: Optional[str] = None
    cliente_id: Optional[int] = None


class GastoResponse(BaseModel):
    id: int
    fecha: datetime
    categoria: str
    descripcion: Optional[str]
    monto_neto: float
    iva: float
    total: float
    proveedor: Optional[str]
    
    class Config:
        from_attributes = True


# ============================================================
# REPORTES / RESÚMENES
# ============================================================

class BalanceIVAResponse(BaseModel):
    iva_debito_total: float
    iva_credito_total: float
    saldo_iva: float
    iva_a_favor: float
    iva_a_pagar: float


class ResumenVentasResponse(BaseModel):
    total_ventas: int
    facturado_bruto: float
    facturado_neto: float
    ganancia_neta: float
    balance_iva: BalanceIVAResponse


# ============================================================
# RETIROS ACOPIO (MERCADERIA)
# ============================================================

class RetiroAcopioCreate(BaseModel):
    venta_item_id: int = Field(..., description="ID del item de venta a retirar")
    cantidad: float = Field(..., gt=0, description="Cantidad a retirar")
    usuario: Optional[str] = None


# ============================================================
# COMPRAS
# ============================================================

class CompraItemCreate(BaseModel):
    producto_codigo: str
    cantidad: float = Field(..., gt=0)
    unidad: Optional[str] = None
    factor: float = Field(default=1.0)
    costo_unitario_neto: float = Field(..., ge=0)


class CompraCreate(BaseModel):
    tipo_compra: TipoCompraEnum
    proveedor_id: Optional[int] = Field(None, description="ID del proveedor (si existe)")
    proveedor: Optional[str] = Field(None, description="Nombre del proveedor (legacy/fallback)")
    tiene_plazo: bool = Field(default=False)
    dias_plazo: Optional[int] = Field(None, ge=1)
    items: List[CompraItemCreate] = Field(..., min_length=1)
    porcentaje_retencion_iibb: float = Field(default=0, ge=0, le=100, description="Retención IIBB % (Solo C1)")
    porcentaje_retencion_iva: float = Field(default=0, ge=0, le=100, description="Retención IVA % (Solo C1)")
    metodo_pago: Optional[MetodoPagoEnum] = None
    destino_caja: Optional[DestinoCajaEnum] = None
    observaciones: Optional[str] = None


class CompraItemResponse(BaseModel):
    id: int
    producto_codigo: str
    cantidad: float
    unidad: Optional[str]
    factor: float
    costo_unitario_neto: float
    costo_total_neto: float
    
    class Config:
        from_attributes = True


class CompraResponse(BaseModel):
    id: int
    fecha: datetime
    tipo_compra: str
    proveedor_id: Optional[int]
    proveedor: Optional[str]
    proveedor_tiene_cc: Optional[bool] = None
    tiene_plazo: bool
    dias_plazo: Optional[int]
    fecha_vencimiento: Optional[datetime]
    costo_neto_total: float
    porcentaje_retencion_iibb: float
    monto_retencion_iibb: float
    porcentaje_retencion_iva: float
    monto_retencion_iva: float
    iva: float
    costo_total: float
    pagada: bool
    fecha_pago: Optional[datetime]
    observaciones: Optional[str]
    items: List[CompraItemResponse] = []
    created_at: datetime
    
    class Config:
        from_attributes = True


# ============================================================
# COMISIONES Y VENDEDORES
# ============================================================

class VendedorCreate(BaseModel):
    nombre: str
    activo: bool = True

class VendedorResponse(BaseModel):
    id: int
    nombre: str
    activo: bool
    created_at: datetime
    saldo: Optional[float] = 0.0 
    
    class Config:
        from_attributes = True

class MovimientoComisionCreate(BaseModel):
    vendedor_id: int
    tipo: TipoMovimientoComisionEnum
    monto: float = Field(..., gt=0)
    descripcion: Optional[str] = None
    metodo_pago: Optional[str] = None 
    destino_caja: Optional[DestinoCajaEnum] = None
    cliente_id: Optional[int] = None # Para transferencia de terceros

class MovimientoComisionResponse(BaseModel):
    id: int
    fecha: datetime
    tipo: str
    monto: float
    descripcion: Optional[str]
    venta_id: Optional[int]
    
    class Config:
        from_attributes = True

class VendedorDetalleResponse(VendedorResponse):
    movimientos: List[MovimientoComisionResponse] = []
# MERCADOLIBRE DTOs
# ============================================================

class MLItemLink(BaseModel):
    ml_id: str
    producto_codigo: str
    stock_multiplier: float = Field(default=1.0, description="Cantidad del producto local que ocupa 1 unidad de ML")

# ============================================================
# PRESUPUESTOS
# ============================================================

class PresupuestoItemCreate(BaseModel):
    producto_codigo: Optional[str] = None
    descripcion: str
    cantidad: float
    unidad: str
    precio_unitario: float
    iva_tasa: float = 21.0
    subtotal: float

class PresupuestoItemResponse(PresupuestoItemCreate):
    id: int
    presupuesto_id: int
    class Config:
        from_attributes = True

class PresupuestoCreate(BaseModel):
    cliente_id: Optional[int] = None
    nombre_cliente: Optional[str] = None
    cuit_cliente: Optional[str] = None
    direccion_cliente: Optional[str] = None
    telefono_cliente: Optional[str] = None
    email_cliente: Optional[str] = None
    
    tipo_factura: TipoFacturaEnum
    
    items: List[PresupuestoItemCreate]
    
    costo_envio: float = 0
    descripcion_envio: Optional[str] = None
    
    metodo_pago_texto: Optional[str] = None
    observaciones: Optional[str] = None
    validez_dias: int = 15

    subtotal: float
    iva_total: float
    total: float

class PresupuestoResponse(PresupuestoCreate):
    id: int
    fecha: datetime
    estado: str # Enum as string
    items: List[PresupuestoItemResponse] = []
    
    class Config:
        from_attributes = True
