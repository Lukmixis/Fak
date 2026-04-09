"""
CRM Ferronik - Cálculos de IVA
==============================
Implementa las 4 lógicas de cálculo de IVA según tipo de venta.
"""
import sys
sys.path.append('..')
from config import IVA_RATE, IVA_MEDIO


def calcular_neto_desde_bruto(bruto: float) -> float:
    """Calcula el valor neto (sin IVA) a partir del bruto"""
    if bruto is None or bruto == 0:
        return 0
    return round(bruto / (1 + IVA_RATE), 2)


def calcular_iva_desde_bruto(bruto: float) -> float:
    """Calcula el IVA a partir del valor bruto"""
    if bruto is None or bruto == 0:
        return 0
    neto = calcular_neto_desde_bruto(bruto)
    return round(bruto - neto, 2)


# ============================================================
# TIPO 1: VENTAS MERCADOLIBRE
# ============================================================

def calcular_venta_ml(venta_bruta: float, comision_ml_bruta: float = 0, 
                       costo_envio_bruto: float = 0, costo_producto_neto: float = 0) -> dict:
    """
    Calcula una venta de MercadoLibre con todos sus costos.
    Todo se pasa a neto y se calcula el IVA a favor.
    
    Args:
        venta_bruta: Precio de venta con IVA
        comision_ml_bruta: Comisión de ML con IVA
        costo_envio_bruto: Costo de envío con IVA
        costo_producto_neto: Costo neto del producto
    
    Returns:
        dict con neto, iva_debito, iva_credito, ganancia
    """
    # Venta
    venta_neta = calcular_neto_desde_bruto(venta_bruta)
    iva_debito = calcular_iva_desde_bruto(venta_bruta)
    
    # Comisión ML (genera IVA crédito)
    comision_neta = calcular_neto_desde_bruto(comision_ml_bruta)
    iva_comision = calcular_iva_desde_bruto(comision_ml_bruta)
    
    # Envío (genera IVA crédito)
    envio_neto = calcular_neto_desde_bruto(costo_envio_bruto)
    iva_envio = calcular_iva_desde_bruto(costo_envio_bruto)
    
    # Costo producto (genera IVA crédito - asumimos que compramos con factura)
    iva_producto = round(costo_producto_neto * IVA_RATE, 2)
    
    # Total IVA crédito fiscal
    iva_credito = iva_comision + iva_envio + iva_producto
    
    # Ganancia neta
    ganancia = venta_neta - comision_neta - envio_neto - costo_producto_neto
    
    return {
        "monto_ingresado": venta_bruta,
        "neto": round(venta_neta, 2),
        "iva": round(iva_debito, 2),
        "total": round(venta_bruta, 2),
        "iva_debito": round(iva_debito, 2),
        "iva_credito": round(iva_credito, 2),
        "comision_neta": round(comision_neta, 2),
        "envio_neto": round(envio_neto, 2),
        "costo_producto": round(costo_producto_neto, 2),
        "ganancia_neta": round(ganancia, 2)
    }


# ============================================================
# TIPO 2A: MOSTRADOR - FACTURA A (Responsable Inscripto)
# ============================================================

def calcular_factura_a(neto: float, costo_producto_neto: float = 0) -> dict:
    """
    Factura A: Usuario ingresa NETO, sistema suma 21% IVA.
    El cliente es Responsable Inscripto.
    
    Args:
        neto: Monto neto ingresado
        costo_producto_neto: Costo neto del producto
    
    Returns:
        dict con neto, iva, total, ganancia
    """
    iva = round(neto * IVA_RATE, 2)
    total = round(neto + iva, 2)
    
    # IVA crédito del producto
    iva_producto = round(costo_producto_neto * IVA_RATE, 2)
    
    ganancia = neto - costo_producto_neto
    
    return {
        "monto_ingresado": neto,
        "neto": round(neto, 2),
        "iva": iva,
        "total": total,
        "iva_debito": iva,
        "iva_credito": iva_producto,
        "costo_producto": round(costo_producto_neto, 2),
        "ganancia_neta": round(ganancia, 2)
    }


# ============================================================
# TIPO 2B: MOSTRADOR - FACTURA B (Consumidor Final)
# ============================================================

def calcular_factura_b(total: float, costo_producto_neto: float = 0) -> dict:
    """
    Factura B: Usuario ingresa TOTAL, sistema extrae IVA (÷1.21).
    El cliente es Consumidor Final.
    
    Ejemplo: ingreso 1000 → Neto 826.45, IVA 173.55
    
    Args:
        total: Monto total ingresado (con IVA incluido)
        costo_producto_neto: Costo neto del producto
    
    Returns:
        dict con neto, iva, total, ganancia
    """
    neto = round(total / (1 + IVA_RATE), 2)
    iva = round(total - neto, 2)
    
    # IVA crédito del producto
    iva_producto = round(costo_producto_neto * IVA_RATE, 2)
    
    ganancia = neto - costo_producto_neto
    
    return {
        "monto_ingresado": total,
        "neto": neto,
        "iva": iva,
        "total": round(total, 2),
        "iva_debito": iva,
        "iva_credito": iva_producto,
        "costo_producto": round(costo_producto_neto, 2),
        "ganancia_neta": round(ganancia, 2)
    }


# ============================================================
# TIPO 3: MOSTRADOR - SIN IVA (Sin Factura)
# ============================================================

def calcular_sin_iva(precio: float, costo_producto_neto: float = 0) -> dict:
    """
    Venta sin IVA: Se divide por 1.105 para obtener neto ficticio.
    El 1.105 representa la mitad del IVA (10.5%) como ajuste.
    El excedente (Precio - Neto) se asigna a iva_credito (IVA a recuperar).
    
    Args:
        precio: Precio ingresado
        costo_producto_neto: Costo neto del producto
    
    Returns:
        dict con neto, total, ganancia (sin IVA)
    """
    if precio is None or precio == 0:
        return {
            "monto_ingresado": 0,
            "neto": 0,
            "iva": 0,
            "total": 0,
            "iva_debito": 0,
            "iva_credito": 0,
            "costo_producto": 0,
            "ganancia_neta": 0
        }

    neto = round(precio / (1 + IVA_MEDIO), 2)
    excedente = round(precio - neto, 2)
    
    ganancia = neto - costo_producto_neto
    
    return {
        "monto_ingresado": precio,
        "neto": neto,
        "iva": 0,
        "total": round(precio, 2),
        "iva_debito": 0,
        "iva_credito": excedente, # Registramos el excedente como IVA a recuperar
        "costo_producto": round(costo_producto_neto, 2),
        "ganancia_neta": round(ganancia, 2)
    }


# ============================================================
# FUNCIÓN PRINCIPAL
# ============================================================

def calcular_venta(tipo_venta: str, tipo_factura: str, monto: float, 
                   costo_producto_neto: float = 0, **kwargs) -> dict:
    """
    Función principal que enruta al cálculo correcto según tipo de venta.
    
    Args:
        tipo_venta: "mercadolibre", "mostrador_iva", "mostrador_sin_iva"
        tipo_factura: "A", "B", "sin_factura"
        monto: Monto ingresado por el usuario
        costo_producto_neto: Costo neto del producto
        **kwargs: Argumentos adicionales (comision_ml, envio, etc.)
    
    Returns:
        dict con todos los cálculos
    """
    if tipo_venta == "mercadolibre":
        return calcular_venta_ml(
            venta_bruta=monto,
            comision_ml_bruta=kwargs.get("comision_ml", 0),
            costo_envio_bruto=kwargs.get("envio", 0),
            costo_producto_neto=costo_producto_neto
        )
    
    elif tipo_venta == "mostrador_iva":
        if tipo_factura == "A":
            return calcular_factura_a(neto=monto, costo_producto_neto=costo_producto_neto)
        else:  # Factura B
            return calcular_factura_b(total=monto, costo_producto_neto=costo_producto_neto)
    
    elif tipo_venta == "mostrador_sin_iva":
        return calcular_sin_iva(precio=monto, costo_producto_neto=costo_producto_neto)
    
    else:
        raise ValueError(f"Tipo de venta no reconocido: {tipo_venta}")


# ============================================================
# BALANCE DE IVA
# ============================================================

def calcular_balance_iva(ventas: list) -> dict:
    """
    Calcula el balance de IVA (débito - créditos fiscales) de una lista de ventas.
    
    Args:
        ventas: Lista de objetos Venta con iva_debito e iva_credito
    
    Returns:
        dict con totales de IVA
    """
    iva_debito_total = sum(v.iva_debito or 0 for v in ventas)
    iva_credito_total = sum(v.iva_credito or 0 for v in ventas)
    saldo = iva_debito_total - iva_credito_total
    
    return {
        "iva_debito_total": round(iva_debito_total, 2),
        "iva_credito_total": round(iva_credito_total, 2),
        "saldo_iva": round(saldo, 2),  # Positivo = a pagar, Negativo = a favor
        "iva_a_favor": round(max(0, -saldo), 2),
        "iva_a_pagar": round(max(0, saldo), 2)
    }
