"""
CRM Ferronik - Modelos de Base de Datos
"""
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Enum, Text, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from datetime import datetime
import enum
from .database import Base


# ============================================================
# ENUMS
# ============================================================

class TipoVenta(enum.Enum):
    MERCADOLIBRE = "mercadolibre"
    MOSTRADOR_IVA = "mostrador_iva"
    MOSTRADOR_SIN_IVA = "mostrador_sin_iva"


class TipoFactura(enum.Enum):
    A = "A"  # Responsable Inscripto - Ingresa NETO
    B = "B"  # Consumidor Final - Ingresa TOTAL
    SIN_FACTURA = "sin_factura"  # Sin IVA


class TipoMovimientoStock(enum.Enum):
    ENTRADA = "entrada"
    SALIDA = "salida"


class TipoMovimientoCC(enum.Enum):
    DEBE = "debe"   # Genera deuda (Compra en CC) -> Suma al saldo deudor
    HABER = "haber" # Paga deuda (Pago, Devolución) -> Resta al saldo deudor


class TipoMovimientoCaja(enum.Enum):
    INGRESO = "ingreso"
    EGRESO = "egreso"


class MetodoPago(enum.Enum):
    TRANSFERENCIA = "transferencia"
    EFECTIVO = "efectivo"
    CHEQUE = "cheque"
    MERCADOPAGO = "mercadopago"  # Para ventas ML
    CUENTA_CORRIENTE = "cuenta_corriente" # Se fía


class EstadoEntrega(enum.Enum):
    ENTREGADO = "entregado"
    PENDIENTE = "pendiente"  # Genera acopio de mercadería


class EstadoPago(enum.Enum):
    PAGADO = "pagado"
    PENDIENTE = "pendiente" # Impago / Cuenta Corriente


class EstadoCheque(enum.Enum):
    PENDIENTE = "pendiente"  # En cartera
    COBRADO = "cobrado"      # Cobrado - resta CC cliente
    ENDOSADO = "endosado"    # Endosado a tercero - resta CC cliente
    RECHAZADO = "rechazado" # Rechazado - no resta CC


class DestinoCaja(enum.Enum):
    SANTANDER = "santander"
    MERCADOPAGO = "mercadopago"
    CAJA_EFECTIVO = "caja_efectivo"
    PROVEEDOR = "proveedor"


class TipoCompra(enum.Enum):
    C1 = "c1"  # Con IVA y retenciones
    C2 = "c2"  # Sin IVA


# ============================================================
# MODELOS
# ============================================================

class Producto(Base):
    """Producto con codigo unico, categoria, nombre y costo"""
    __tablename__ = "productos"
    
    codigo = Column(String(50), primary_key=True, index=True)
    categoria = Column(String(100), nullable=False)
    nombre = Column(String(255), nullable=False)
    
    # Unidad preferente: en que se mide el stock y el costo
    # "unidad", "kg", "metros"
    unidad_preferente = Column(String(20), default="unidad")
    
    # Stock e inventario (en la unidad preferente)
    inventario_inicial = Column(Float, default=0)  # Float para soportar kg/metros
    costo_neto = Column(Float, nullable=False)  # Costo por unidad preferente
    
    # Si tiene unidad alternativa para vender (conversion)
    # Ej: si unidad_preferente="kg", unidad_alternativa="unidad", factor=4.74
    # significa que 1 unidad = 4.74 kg
    unidad_alternativa = Column(String(20), nullable=True)
    factor_conversion = Column(Float, nullable=True)
    
    ml_item_id = Column(String(50), nullable=True)  # ID de MercadoLibre
    orden = Column(Integer, default=0) # Orden de visualizacion custom
    
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relaciones
    movimientos_stock = relationship("MovimientoStock", back_populates="producto")
    items_venta = relationship("VentaItem", back_populates="producto")
    
    @property
    def stock_actual(self):
        """Calcula el stock actual: inventario_inicial + entradas - salidas"""
        entradas = sum(m.cantidad for m in self.movimientos_stock if m.tipo == TipoMovimientoStock.ENTRADA)
        salidas = sum(m.cantidad for m in self.movimientos_stock if m.tipo == TipoMovimientoStock.SALIDA)
        return self.inventario_inicial + entradas - salidas


class MovimientoStock(Base):
    """Movimiento de stock (entrada/salida)"""
    __tablename__ = "movimientos_stock"
    
    id = Column(Integer, primary_key=True, index=True)
    producto_codigo = Column(String(50), ForeignKey("productos.codigo"), nullable=False)
    fecha = Column(DateTime, default=func.now())
    tipo = Column(Enum(TipoMovimientoStock), nullable=False)
    cantidad = Column(Float, nullable=False)
    motivo = Column(String(255), nullable=True)
    
    # Relaciones
    producto = relationship("Producto", back_populates="movimientos_stock")


class Cliente(Base):
    """Cliente con datos fiscales y cuenta corriente"""
    __tablename__ = "clientes"
    
    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(255), nullable=False)
    cuit = Column(String(13), nullable=True)
    email = Column(String(255), nullable=True)
    telefono = Column(String(50), nullable=True)
    direccion = Column(Text, nullable=True)
    
    # Datos extra solicitados
    # Descripción: CF, Revendedor, Corralón
    descripcion = Column(String(50), default="CF") 
    tipo_fiscal = Column(String(50), default="consumidor_final")  # consumidor_final, resp_inscripto
    
    created_at = Column(DateTime, default=func.now())
    
    # Relaciones
    ventas = relationship("Venta", back_populates="cliente")
    movimientos_cc = relationship("MovimientoCuentaCorriente", back_populates="cliente")
    
    @property
    def saldo_cuenta_corriente(self):
        """Calcula el saldo de la cuenta corriente (Deuda). Positivo = Debe plata."""
        debe = sum(m.monto for m in self.movimientos_cc if m.tipo == TipoMovimientoCC.DEBE)
        haber = sum(m.monto for m in self.movimientos_cc if m.tipo == TipoMovimientoCC.HABER)
        return debe - haber


class MovimientoCuentaCorriente(Base):
    """Movimiento monetario de la cuenta corriente del cliente"""
    __tablename__ = "movimientos_cc"
    
    id = Column(Integer, primary_key=True, index=True)
    cliente_id = Column(Integer, ForeignKey("clientes.id"), nullable=False)
    fecha = Column(DateTime, default=func.now())
    tipo = Column(Enum(TipoMovimientoCC), nullable=False) # DEBE (Deuda) / HABER (Pago)
    monto = Column(Float, nullable=False)
    descripcion = Column(Text, nullable=True)
    
    venta_id = Column(Integer, ForeignKey("ventas.id"), nullable=True) # Si viene de una venta
    
    # Nuevo: Detalle de pago para caja
    metodo_pago = Column(Enum(MetodoPago), nullable=True)
    destino_caja = Column(Enum(DestinoCaja), nullable=True)

    # Relaciones
    cliente = relationship("Cliente", back_populates="movimientos_cc")
    venta = relationship("Venta")


class Venta(Base):
    """Venta con calculos de IVA, CC y Acopios"""
    __tablename__ = "ventas"
    
    id = Column(Integer, primary_key=True, index=True)
    fecha = Column(DateTime, default=func.now())
    tipo_venta = Column(Enum(TipoVenta), nullable=False)
    tipo_factura = Column(Enum(TipoFactura), nullable=True)
    cliente_id = Column(Integer, ForeignKey("clientes.id"), nullable=True)
    cliente_snapshot = Column(String(100), nullable=True) # Nombre del cliente eventual / CF
    
    # Montos calculados
    monto_ingresado = Column(Float, nullable=False)  # Lo que el usuario ingresa
    neto = Column(Float, nullable=False)
    iva = Column(Float, default=0)
    total = Column(Float, nullable=False)
    
    # Costos y ganancia
    costo_total = Column(Float, default=0)
    ganancia_neta = Column(Float, default=0)
    
    # Datos especificos de MercadoLibre
    ml_order_id = Column(String(50), nullable=True)
    ml_comision = Column(Float, default=0)
    ml_envio = Column(Float, default=0)
    
    # Envío mostrador
    envio_cobrado = Column(Float, default=0)  # Monto cobrado al cliente por envío
    envio_costo = Column(Float, default=0)    # Costo real del flete
    
    # IVA fiscal
    iva_debito = Column(Float, default=0)
    iva_credito = Column(Float, default=0)
    
    # Estados
    metodo_pago = Column(Enum(MetodoPago), default=MetodoPago.EFECTIVO)
    destino_caja = Column(Enum(DestinoCaja), nullable=True) # Nuevo: Destino de fondos
    estado_pago = Column(Enum(EstadoPago), default=EstadoPago.PAGADO) # PAGADO / PENDIENTE (CC)
    entregado = Column(Enum(EstadoEntrega), default=EstadoEntrega.ENTREGADO) # ENTREGADO / PENDIENTE (Acopio)
    
    cheque_id = Column(Integer, ForeignKey("cheques.id"), nullable=True)
    proveedor_id = Column(Integer, ForeignKey("proveedores.id"), nullable=True) # Pago directo a proveedor
    
    observaciones = Column(Text, nullable=True)
    
    # Comisiones
    # Usar string 'vendedores.id' para evitar problemas de referencia circular inmediata, aunque SQLAlch los maneja bien
    vendedor_id = Column(Integer, ForeignKey("vendedores.id"), nullable=True) 
    comision_porcentaje = Column(Float, default=0.0)
    comision_monto = Column(Float, default=0.0)
    
    created_at = Column(DateTime, default=func.now())
    
    # Relaciones
    cliente = relationship("Cliente", back_populates="ventas")
    vendedor = relationship("Vendedor")
    items = relationship("VentaItem", back_populates="venta", cascade="all, delete-orphan")
    cheque = relationship("Cheque", back_populates="venta")


class VentaItem(Base):
    """Item de una venta"""
    __tablename__ = "venta_items"
    
    id = Column(Integer, primary_key=True, index=True)
    venta_id = Column(Integer, ForeignKey("ventas.id"), nullable=False)
    producto_codigo = Column(String(50), ForeignKey("productos.codigo"), nullable=False)
    cantidad = Column(Float, nullable=False, default=1)
    
    # Control de entregas (Acopio de mercadería)
    cantidad_entregada = Column(Float, default=0.0)
    
    # Unidad y factores
    unidad = Column(String(20), nullable=True)
    factor = Column(Float, default=1.0)
    precio_unitario = Column(Float, nullable=False)
    costo_unitario = Column(Float, nullable=False)
    
    # Relaciones
    venta = relationship("Venta", back_populates="items")
    producto = relationship("Producto", back_populates="items_venta")
    retiros = relationship("RetiroAcopio", back_populates="venta_item", cascade="all, delete-orphan")


class RetiroAcopio(Base):
    """Registro de retiros parciales de mercadería (Acopio)"""
    __tablename__ = "retiros_acopio"
    
    id = Column(Integer, primary_key=True, index=True)
    venta_item_id = Column(Integer, ForeignKey("venta_items.id"), nullable=False)
    fecha = Column(DateTime, default=func.now())
    cantidad = Column(Float, nullable=False) # Cantidad retirada en este movimiento
    usuario = Column(String(100), nullable=True) # Quien registró el retiro (opcional)
    
    venta_item = relationship("VentaItem", back_populates="retiros")


class MetodoPagoGasto(enum.Enum):
    EFECTIVO = "efectivo"
    TRANSFERENCIA = "transferencia"
    TRANSFERENCIA_TERCEROS = "transferencia_terceros"


class Gasto(Base):
    """Gasto del negocio"""
    __tablename__ = "gastos"
    
    id = Column(Integer, primary_key=True, index=True)
    fecha = Column(DateTime, default=func.now())
    categoria = Column(String(100), nullable=False)
    descripcion = Column(Text, nullable=True)
    monto_neto = Column(Float, nullable=False)
    iva = Column(Float, default=0)
    total = Column(Float, nullable=False)
    proveedor = Column(String(255), nullable=True)
    
    # Nuevos campos
    metodo_pago = Column(Enum(MetodoPagoGasto), default=MetodoPagoGasto.EFECTIVO)
    destino_caja = Column(Enum(DestinoCaja), nullable=True) # Nuevo
    cliente_id = Column(Integer, ForeignKey("clientes.id"), nullable=True) # Para transf. terceros
    
    # Referencia al movimiento de cuenta corriente (si aplica)
    movimiento_cc_id = Column(Integer, ForeignKey("movimientos_cc.id"), nullable=True)

    # Relaciones
    cliente = relationship("Cliente")
    movimiento_cc = relationship("MovimientoCuentaCorriente")


class Cheque(Base):
    """Cheque recibido"""
    __tablename__ = "cheques"
    
    id = Column(Integer, primary_key=True, index=True)
    numero = Column(String(50), nullable=False)
    cuit_emisor = Column(String(13), nullable=False)
    banco = Column(String(100), nullable=False)
    fecha_emision = Column(DateTime, nullable=False)
    fecha_cobro = Column(DateTime, nullable=False)
    monto = Column(Float, nullable=False)
    estado = Column(Enum(EstadoCheque), default=EstadoCheque.PENDIENTE)
    cliente_id = Column(Integer, ForeignKey("clientes.id"), nullable=True)
    observaciones = Column(Text, nullable=True)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relaciones
    cliente = relationship("Cliente")
    venta = relationship("Venta", back_populates="cheque", uselist=False)


class MovimientoCaja(Base):
    """Movimiento de caja"""
    __tablename__ = "movimientos_caja"
    
    id = Column(Integer, primary_key=True, index=True)
    fecha = Column(DateTime, default=func.now())
    tipo = Column(Enum(TipoMovimientoCaja), nullable=False)
    concepto = Column(String(255), nullable=False)
    monto = Column(Float, nullable=False)
    referencia_id = Column(Integer, nullable=True)
    referencia_tipo = Column(String(50), nullable=True)


# ============================================================
# PROVEEDORES
# ============================================================

class Proveedor(Base):
    """Proveedor de mercadería"""
    __tablename__ = "proveedores"
    
    id = Column(Integer, primary_key=True, index=True)
    cuit_dni = Column(String(20), unique=True, nullable=False, index=True)
    razon_social = Column(String(255), nullable=False)
    rubro = Column(String(100), nullable=True)
    
    # Cuenta Corriente
    tiene_cc = Column(Boolean, default=False)
    saldo_cc = Column(Float, default=0)  # Saldo de CC (si tiene_cc=True)
    saldo_facturas_impagas = Column(Float, default=0)  # Facturas impagas (si tiene_cc=False)
    
    # Contacto (opcionales)
    telefono = Column(String(50), nullable=True)
    email = Column(String(100), nullable=True)
    direccion = Column(String(255), nullable=True)
    
    observaciones = Column(Text, nullable=True)
    activo = Column(Boolean, default=True)
    created_at = Column(DateTime, default=func.now())
    
    # Relaciones
    compras = relationship("Compra", back_populates="proveedor_rel")
    movimientos_cc = relationship("MovimientoProveedorCC", back_populates="proveedor")


class TipoMovimientoProveedorCC(enum.Enum):
    DEBE = "debe"   # Genera deuda (Compra) -> Suma al saldo
    HABER = "haber" # Paga deuda (Pago, Transferencia terceros) -> Resta al saldo


class MovimientoProveedorCC(Base):
    """Movimiento de cuenta corriente del proveedor"""
    __tablename__ = "movimientos_proveedor_cc"
    
    id = Column(Integer, primary_key=True, index=True)
    proveedor_id = Column(Integer, ForeignKey("proveedores.id"), nullable=False)
    fecha = Column(DateTime, default=func.now())
    tipo = Column(Enum(TipoMovimientoProveedorCC), nullable=False)
    monto = Column(Float, nullable=False)
    descripcion = Column(Text, nullable=True)
    
    # Nuevo detalles pago
    metodo_pago = Column(Enum(MetodoPago), nullable=True)
    destino_caja = Column(Enum(DestinoCaja), nullable=True)

    # Referencias opcionales
    compra_id = Column(Integer, ForeignKey("compras.id"), nullable=True)
    cliente_movimiento_id = Column(Integer, nullable=True)  # ID del movimiento CC del cliente que originó esto
    
    # Relaciones
    proveedor = relationship("Proveedor", back_populates="movimientos_cc")


# ============================================================
# COMPRAS
# ============================================================

class Compra(Base):
    """Compra de mercadería (C1 con IVA/retenciones, C2 sin IVA)"""
    __tablename__ = "compras"
    
    id = Column(Integer, primary_key=True, index=True)
    fecha = Column(DateTime, default=func.now())
    tipo_compra = Column(Enum(TipoCompra), nullable=False)
    
    # Proveedor (FK opcional para compatibilidad)
    proveedor_id = Column(Integer, ForeignKey("proveedores.id"), nullable=True)
    proveedor = Column(String(255), nullable=True)  # Legacy/fallback nombre
    
    # Plazo de pago
    tiene_plazo = Column(Boolean, default=False)
    dias_plazo = Column(Integer, nullable=True)
    fecha_vencimiento = Column(DateTime, nullable=True)
    
    # Montos
    costo_neto_total = Column(Float, default=0)
    
    # Retenciones (Solo C1)
    porcentaje_retencion_iibb = Column(Float, default=0)  # Retención IIBB %
    monto_retencion_iibb = Column(Float, default=0)       # Calculado
    porcentaje_retencion_iva = Column(Float, default=0)   # Retención IVA %
    monto_retencion_iva = Column(Float, default=0)        # Calculado
    
    iva = Column(Float, default=0)                        # IVA 21%
    costo_total = Column(Float, default=0)
    
    # Estado de pago
    pagada = Column(Boolean, default=False)
    fecha_pago = Column(DateTime, nullable=True)

    # Nuevo: Como se pago?
    metodo_pago = Column(Enum(MetodoPago), nullable=True)
    destino_caja = Column(Enum(DestinoCaja), nullable=True)
    
    observaciones = Column(Text, nullable=True)
    created_at = Column(DateTime, default=func.now())
    
    # Relaciones
    proveedor_rel = relationship("Proveedor", back_populates="compras")
    items = relationship("CompraItem", back_populates="compra", cascade="all, delete-orphan")


class CompraItem(Base):
    """Item de una compra"""
    __tablename__ = "compra_items"
    
    id = Column(Integer, primary_key=True, index=True)
    compra_id = Column(Integer, ForeignKey("compras.id"), nullable=False)
    producto_codigo = Column(String(50), ForeignKey("productos.codigo"), nullable=False)
    
    cantidad = Column(Float, nullable=False)
    unidad = Column(String(20), nullable=True)
    factor = Column(Float, default=1.0)
    costo_unitario_neto = Column(Float, nullable=False)
    costo_total_neto = Column(Float, nullable=False)  # cantidad * factor * costo_unitario
    
    # Relaciones
    compra = relationship("Compra", back_populates="items")
    producto = relationship("Producto")


class MLConfig(Base):
    """Configuración y Tokens de MercadoLibre"""
    __tablename__ = "ml_config"
    
    id = Column(Integer, primary_key=True, index=True)
    access_token = Column(String(255), nullable=True)
    refresh_token = Column(String(255), nullable=True)
    expires_in = Column(Integer, nullable=True) # Segundos
    token_type = Column(String(50), nullable=True)
    user_id = Column(String(50), nullable=True) # ID de vendedor en ML
    scope = Column(String(255), nullable=True)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())


class MLItem(Base):
    """Vincula una publicación de ML (o variante) con un producto local"""
    __tablename__ = "ml_items"
    
    id = Column(Integer, primary_key=True, index=True)
    ml_id = Column(String(50), index=True, nullable=False)  # ID de publicación (MLA...)
    
    # NUEVO: Soporte de variantes
    variation_id = Column(String(50), nullable=True, index=True)  # ID de variante (NULL = toda la publicación)
    variation_attribute_name = Column(String(100), nullable=True)  # Ej: "Color"
    variation_attribute_value = Column(String(100), nullable=True)  # Ej: "Ladrillo Beige"
    
    producto_codigo = Column(String(50), ForeignKey("productos.codigo"), nullable=False)
    
    # Datos informativos de ML (para mostrar en lista)
    title = Column(String(255), nullable=True)
    price = Column(Float, nullable=True)
    permalink = Column(String(500), nullable=True) 
    thumbnail = Column(String(500), nullable=True)
    
    # Control
    is_excluded = Column(Boolean, default=False)  # Si True, no se trackea
    stock_multiplier = Column(Float, default=1.0) # Cantidad a descontar por venta (ej: pack x3)
    
    # Relación
    producto = relationship("Producto")


class MLShippingConfig(Base):
    """Configuración de costos de envío (Flex y Acordar)"""
    __tablename__ = "ml_shipping_config"
    
    id = Column(Integer, primary_key=True, index=True)
    # Costos Flex (sin IVA recuperable)
    flex_cercano = Column(Float, default=4500.0)
    flex_medio = Column(Float, default=6000.0)
    flex_lejano = Column(Float, default=7500.0)
    # Costo Acordar
    acordar_envio = Column(Float, default=9500.0)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())


class MLSale(Base):
    """Venta COMPLETA de MercadoLibre (agrupada por orden, puede tener multiples items)"""
    __tablename__ = "ml_sales"
    
    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(String(50), unique=True, index=True, nullable=False)  # ID único de orden ML
    
    # Datos de la orden
    fecha_venta = Column(DateTime, nullable=False)
    buyer_nickname = Column(String(100), nullable=True)
    
    # Tipo de envío: 'mercado_envios', 'flex_cercano', 'flex_medio', 'flex_lejano', 'acordar'
    shipping_type = Column(String(50), nullable=False)
    
    # Detalle de items (JSON con productos de la orden)
    # Formato: [{"codigo": "180", "cantidad": 1, "ml_item_id": "MLA...", "precio_unit_neto": 123.45, "sale_fee_neto": 10.0}, ...]
    items_detalle = Column(Text, nullable=True)  # JSON string
    
    # === MONTOS NETOS (SIN IVA) ===
    
    # Ingresos
    precio_total_neto = Column(Float, default=0.0)  # Suma total de venta sin IVA
    ingreso_envio_comprador_neto = Column(Float, default=0.0)  # Si comprador pagó envío
    bonificacion_envio_neta = Column(Float, default=0.0)  # Bonificación Flex ML
    
    # Egresos
    comision_total_neta = Column(Float, default=0.0)  # Suma de todos los sale_fee netos
    costo_fijo_neto = Column(Float, default=0.0)  # Costo fijo si aplica
    financiacion_neta = Column(Float, default=0.0)  # Costo de cuotas si aplica
    costo_envio_neto = Column(Float, default=0.0)  # Lo que pagamos por envío
    costo_productos_total = Column(Float, default=0.0)  # Suma de costos de productos (con multiplicador)
    
    # Resultado
    ganancia_neta = Column(Float, default=0.0)  # Ingresos - Egresos
    margen_neto = Column(Float, default=0.0)  # % sobre costo
    
    # Nueva fórmula: Total a Acreditar
    total_a_acreditar = Column(Float, default=0.0)  # Lo que ML deposita (precio - comisión - impuestos)
    costo_envio_manual = Column(Float, nullable=True)  # Override manual del costo envío (para Acordar)
    
    created_at = Column(DateTime, default=func.now())


# ============================================================
# COMISIONES Y VENDEDORES
# ============================================================

class Vendedor(Base):
    """Vendedor con cuenta corriente de comisiones"""
    __tablename__ = "vendedores"
    
    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(100), nullable=False)
    activo = Column(Boolean, default=True)
    created_at = Column(DateTime, default=func.now())
    
    # Saldo CC (lo que la empresa le debe al vendedor)
    # Se calcula dinámicamente sumando movimientos (Haber - Debe)
    
    # Relaciones
    movimientos_comision = relationship("MovimientoComision", back_populates="vendedor")


class TipoMovimientoComision(enum.Enum):
    DEBE = "debe"   # Resta deuda (Pago al vendedor)
    HABER = "haber" # Suma deuda (Generación de comisión)


class MovimientoComision(Base):
    """Movimiento de cuenta corriente de comisiones"""
    __tablename__ = "movimientos_comision"
    
    id = Column(Integer, primary_key=True, index=True)
    vendedor_id = Column(Integer, ForeignKey("vendedores.id"), nullable=False)
    fecha = Column(DateTime, default=func.now())
    tipo = Column(Enum(TipoMovimientoComision), nullable=False)
    monto = Column(Float, nullable=False)
    descripcion = Column(Text, nullable=True)
    
    # Referencia a venta (si es generación)
    venta_id = Column(Integer, ForeignKey("ventas.id"), nullable=True)
    
    # Relaciones
    vendedor = relationship("Vendedor", back_populates="movimientos_comision")
    venta = relationship("Venta")


# ============================================================
# PRESUPUESTOS (COTIZACIONES)
# ============================================================

class EstadoPresupuesto(enum.Enum):
    BORRADOR = "borrador"
    ENVIADO = "enviado"
    APROBADO = "aprobado"
    RECHAZADO = "rechazado"

class Presupuesto(Base):
    __tablename__ = "presupuestos"

    id = Column(Integer, primary_key=True, index=True)
    fecha = Column(DateTime, default=func.now())
    cliente_id = Column(Integer, ForeignKey("clientes.id"), nullable=True)
    
    # Datos snapshot del cliente por si cambia o es eventual
    nombre_cliente = Column(String(100), nullable=True) 
    cuit_cliente = Column(String(20), nullable=True) 
    direccion_cliente = Column(String(200), nullable=True)
    telefono_cliente = Column(String(50), nullable=True)
    email_cliente = Column(String(100), nullable=True)

    tipo_factura = Column(Enum(TipoFactura), default=TipoFactura.B)
    estado = Column(Enum(EstadoPresupuesto), default=EstadoPresupuesto.BORRADOR)
    
    # Datos económicos
    subtotal = Column(Float, default=0.0) 
    descuento_global = Column(Float, default=0.0)
    
    # Envío
    costo_envio = Column(Float, default=0.0)
    descripcion_envio = Column(String(200), nullable=True)
    
    iva_total = Column(Float, default=0.0) # Monto IVA
    total = Column(Float, default=0.0)     # Total Final
    
    validez_dias = Column(Integer, default=15)
    metodo_pago_texto = Column(String(200), nullable=True) # Checkbox convertidos a texto
    observaciones = Column(Text, nullable=True)
    
    # Relaciones
    cliente = relationship("Cliente")
    items = relationship("PresupuestoItem", back_populates="presupuesto", cascade="all, delete-orphan")


class PresupuestoItem(Base):
    __tablename__ = "presupuestos_items"
    
    id = Column(Integer, primary_key=True, index=True)
    presupuesto_id = Column(Integer, ForeignKey("presupuestos.id"), nullable=False)
    producto_codigo = Column(String(50), ForeignKey("productos.codigo"), nullable=True)
    
    descripcion = Column(String(255)) 
    cantidad = Column(Float, default=1.0)
    unidad = Column(String(20)) 
    
    # Precios
    precio_unitario = Column(Float, default=0.0) # El precio unitario ingresado (Neto o Final segun FC)
    iva_tasa = Column(Float, default=21.0)       # % IVA (21, 10.5, 0)
    subtotal = Column(Float, default=0.0)        # precio_unitario * cantidad
    
    # Relaciones
    presupuesto = relationship("Presupuesto", back_populates="items")
    producto = relationship("Producto")


