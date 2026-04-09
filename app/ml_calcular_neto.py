"""
ml_calcular_neto.py
===================
Función robusta para calcular el Total Acreditado (neto) de una venta de MercadoLibre.

Escenarios contemplados:
  1. Mercado Envíos (ME2 / cross_docking / drop_off / fulfillment)
     a) Precio ítem < $33.999: comprador paga el envío pero ML cobra un costo fijo al vendedor.
     b) Precio ítem >= $33.999: envío GRATIS al comprador; ML descuenta el costo de envío al vendedor.
     En ambos casos el net_received_amount de /collections ya viene NETO de comisión + envío.

  2. Mercado Envíos Flex (logistic_type = "self_service")
     ML paga directamente al delivery, pero puede acreditar una BONIFICACIÓN de envío
     al vendedor. El costo del flete (zona Cercano/Medio/Lejano) se resta de la ganancia.

Fórmula central:
  Total Acreditado = net_received_amount  (obtenido de /collections/{payment_id})
  Ingreso Neto (sin IVA) = Total Acreditado / 1.21
  Ganancia = Ingreso Neto - Costo Envío Neto - Costo Productos Neto

Fuentes de datos:
  - order:    GET /orders/{order_id}  o resultado de /orders/search
  - shipment: GET /shipments/{shipping_id}
  - token:    access_token vigente de ML

Uso:
  from app.ml_calcular_neto import calcular_neto_orden

  resultado = calcular_neto_orden(
      order=order_json,
      shipment=shipment_json,
      access_token="APP_USR-...",
      costos_flex={"flex_cercano": 4500, "flex_medio": 6500, "flex_lejano": 8500},
      costo_acordar=9500,           # bruto c/IVA
      umbral_envio_gratis=33_999,   # precio mínimo para que el vendedor pague el envío
  )
"""

from __future__ import annotations
import time
import requests
from typing import Optional


# ---------------------------------------------------------------------------
# Constantes por defecto (actualizables vía parámetros)
# ---------------------------------------------------------------------------
UMBRAL_ENVIO_GRATIS_DEFAULT = 33_999   # A partir de este precio el vendedor paga el envío
TASA_IVA = 1.21

# Zonas Flex (se asignan internamente según ciudad del receptor)
_ZONA_1_CERCANO = {"MORENO", "PASO DEL REY", "FRANCISCO ALVAREZ", "TRUJUY"}
_ZONA_2_MEDIO = {
    "GENERAL RODRIGUEZ", "MERLO", "PADUA", "SAN ANTONIO DE PADUA", "MARIANO ACOSTA",
    "LIBERTAD", "PONTEVEDRA", "CASTELAR", "ITUZAINGO", "HURLINGHAM", "MORON",
    "SAN MARTIN", "GENERAL SAN MARTIN", "SAN MIGUEL", "MUNIZ", "BELLA VISTA",
    "MALVINAS ARGENTINAS", "SANTOS LUGARES", "CIUDADELA", "CASEROS",
    "MARTIN CORONADO", "EL PALOMAR", "HAEDO", "VILLA BOSCH", "VILLA TESEI",
}


# ---------------------------------------------------------------------------
# Helpers internos
# ---------------------------------------------------------------------------

def _norm(txt: str) -> str:
    """Normaliza texto para comparación: mayúsculas + elimina tildes."""
    replacements = str.maketrans("ÁÉÍÓÚáéíóúüÜ", "AEIOUaeiouuU")
    return (txt or "").upper().translate(replacements).strip()


def _detectar_zona_flex(shipment: dict) -> str:
    """Devuelve 'flex_cercano' | 'flex_medio' | 'flex_lejano' según la ciudad del receptor."""
    receiver = shipment.get("receiver_address", {})
    city  = _norm(receiver.get("city", {}).get("name", ""))
    neigh = _norm(receiver.get("neighborhood", {}).get("name", ""))
    if city in _ZONA_1_CERCANO or neigh in _ZONA_1_CERCANO:
        return "flex_cercano"
    if city in _ZONA_2_MEDIO or neigh in _ZONA_2_MEDIO:
        return "flex_medio"
    return "flex_lejano"


def _detectar_shipping_type(order: dict, shipment: dict) -> str:
    """
    Determina el tipo de envío de la orden.

    Retorna:
        'mercado_envios' | 'flex_cercano' | 'flex_medio' | 'flex_lejano' | 'acordar'
    """
    logistic_type  = shipment.get("logistic_type", "")
    shipping_mode  = shipment.get("mode") or order.get("shipping", {}).get("shipping_mode", "")
    shipping_option = shipment.get("shipping_option", {}) or {}
    op_name = (shipping_option.get("name") or "").lower()

    # --- Flex (self_service) ---
    if logistic_type == "self_service":
        # Si la opción menciona retiro en tienda/vendedor → Acordar
        if "retiro" in op_name and any(k in op_name for k in ("vendedor", "tienda")):
            return "acordar"
        return _detectar_zona_flex(shipment)

    # --- Mercado Envíos (colecta / drop_off / fulfillment) ---
    if logistic_type in ("cross_docking", "xd_drop_off", "fulfillment", "drop_off") or shipping_mode == "me2":
        return "mercado_envios"

    # --- Fallback ---
    return "acordar"


def _obtener_net_received(
    order: dict,
    access_token: str,
    max_reintentos: int = 3,
) -> tuple[float, float, float]:
    """
    Consulta /collections/{payment_id} para obtener el monto exacto acreditado por ML.

    Retorna:
        (net_received_total, total_paid_total, transaction_total)
    """
    headers = {"Authorization": f"Bearer {access_token}"}
    net_received_total = 0.0
    total_paid_total   = 0.0
    transaction_total  = 0.0

    for payment in order.get("payments", []):
        if payment.get("status") != "approved":
            continue

        pid = payment.get("id")
        tx  = float(payment.get("transaction_amount") or 0)
        transaction_total += tx

        success = False
        for attempt in range(max_reintentos):
            try:
                r = requests.get(
                    f"https://api.mercadolibre.com/collections/{pid}",
                    headers=headers,
                    timeout=15,
                )
                if r.ok:
                    coll = r.json()
                    net_received_total += float(coll.get("net_received_amount") or 0)
                    total_paid_total   += float(coll.get("total_paid_amount") or 0)
                    success = True
                    break
                elif r.status_code == 401:
                    # Token expirado → no tiene sentido reintentar
                    break
            except Exception as exc:
                print(f"[ml_calcular_neto] Intento {attempt+1}/{max_reintentos} fallido para payment {pid}: {exc}")
                time.sleep(1)

        if not success:
            # Fallback: usar transaction_amount como estimado (subestima ligeramente)
            print(f"[ml_calcular_neto] FALLBACK para payment {pid}: usando transaction_amount")
            net_received_total += tx
            total_paid_total   += float(payment.get("total_paid_amount") or 0)

    return net_received_total, total_paid_total, transaction_total


def _reconstruir_precio_bruto(order: dict) -> float:
    """Suma precio × cantidad de todos los ítems si total_amount viene en 0."""
    total = 0.0
    for item in order.get("order_items", []):
        total += float(item.get("unit_price") or 0) * int(item.get("quantity") or 1)
    return total


def _max_precio_item(order: dict) -> float:
    items = order.get("order_items", [])
    if not items:
        return 0.0
    return max(float(i.get("unit_price") or 0) for i in items)


# ---------------------------------------------------------------------------
# Función principal
# ---------------------------------------------------------------------------

def calcular_neto_orden(
    order: dict,
    shipment: dict,
    access_token: str,
    costos_flex: Optional[dict] = None,
    costo_acordar: float = 9_500,
    umbral_envio_gratis: float = UMBRAL_ENVIO_GRATIS_DEFAULT,
    debug: bool = False,
) -> dict:
    """
    Calcula el Total Acreditado y la ganancia neta de una orden de MercadoLibre.

    Parámetros
    ----------
    order : dict
        Respuesta de GET /orders/{id} o elemento de /orders/search.
    shipment : dict
        Respuesta de GET /shipments/{id}. Puede ser {} si no hay envío.
    access_token : str
        Token de ML vigente para consultar /collections.
    costos_flex : dict, opcional
        Costos netos (sin IVA) por zona Flex.
        Ejemplo: {"flex_cercano": 4500, "flex_medio": 6500, "flex_lejano": 8500}
        Si no se provee se usan los valores por defecto.
    costo_acordar : float
        Costo BRUTO (con IVA) del envío acordado. Se divide por 1.21 internamente.
    umbral_envio_gratis : float
        Precio mínimo del ítem para que el vendedor asuma el costo de envío en ME2.
    debug : bool
        Si True, imprime pasos de cálculo en pantalla.

    Retorna
    -------
    dict con las claves:
        total_acreditado      float  Monto bruto que acredita ML (c/IVA).
        ingreso_neto          float  Total acreditado / 1.21 (base imponible).
        comision_ml           float  Suma de selling_fees declarados en la orden (neto s/IVA).
        costo_fijo_neto       float  Costo fijo ML en ventas < umbral (estimado, neto s/IVA).
        costo_envio_neto      float  Costo de envío que asume el vendedor (neto s/IVA).
        bonificacion_flex     float  Bonificación que ML otorga en Flex (base_cost acreditado).
        ingreso_envio_comprador float Monto cobrado por envío al comprador (neto s/IVA).
        ganancia_bruta        float  ingreso_neto - costo_envio_neto.
        shipping_type         str    Tipo de envío detectado.
        precio_bruto          float  Suma precio × cantidad de todos los ítems.
        desglose              dict   Variables intermedias para auditoría.
    """
    _costos_flex = costos_flex or {
        "flex_cercano": 4_500,
        "flex_medio":   6_500,
        "flex_lejano":  8_500,
    }

    def _log(msg):
        if debug:
            print(f"[ml_calcular_neto] {msg}")

    # ------------------------------------------------------------------
    # 0. Validación de estado de la orden
    # ------------------------------------------------------------------
    order_status = order.get("status", "")
    payments = order.get("payments", [])
    has_approved = any(p.get("status") == "approved" for p in payments)

    if order_status == "cancelled" or (payments and not has_approved):
        _log(f"Orden descartada (status={order_status}, has_approved={has_approved})")
        return {
            "valida": False,
            "motivo": f"Orden cancelada o sin pagos aprobados (status={order_status})",
        }

    # ------------------------------------------------------------------
    # 1. Datos base de la orden
    # ------------------------------------------------------------------
    precio_bruto = float(order.get("total_amount") or 0)
    if precio_bruto == 0:
        # Reconstruir a partir de los ítems si total_amount viene vacío
        precio_bruto = _reconstruir_precio_bruto(order)
        _log(f"total_amount=0 -> reconstruido desde items: ${precio_bruto:.2f}")

    # Comisión ML (selling_fee declarada en la orden, bruta con IVA)
    comision_total_bruta = 0.0
    financiacion_total_bruta = 0.0
    for item in order.get("order_items", []):
        qty       = int(item.get("quantity") or 1)
        fee_unit  = float(item.get("sale_fee") or 0)
        financing = float(item.get("financing_fee") or 0)
        comision_total_bruta     += fee_unit * qty
        financiacion_total_bruta += financing

    comision_total_neta  = comision_total_bruta  / TASA_IVA
    financiacion_neta    = financiacion_total_bruta / TASA_IVA

    # Costo fijo (estimado para ítems < umbral)
    costo_fijo_total_bruto = 0.0
    for item in order.get("order_items", []):
        qty       = int(item.get("quantity") or 1)
        u_price   = float(item.get("unit_price") or 0)
        fee_unit  = float(item.get("sale_fee") or 0)
        precio_linea = u_price * qty
        if precio_linea < umbral_envio_gratis:
            # El costo fijo es la diferencia entre la fee cobrada y la base comisión (13,5%)
            porcentaje_base = 0.135
            cf = max(0.0, fee_unit * qty - precio_linea * porcentaje_base)
            costo_fijo_total_bruto += cf

    costo_fijo_neto = costo_fijo_total_bruto / TASA_IVA

    _log(f"Precio bruto: ${precio_bruto:.2f}")
    _log(f"Comision bruta: ${comision_total_bruta:.2f} -> neta: ${comision_total_neta:.2f}")
    _log(f"Costo fijo estimado neto: ${costo_fijo_neto:.2f}")

    # ------------------------------------------------------------------
    # 2. Tipo de envío
    # ------------------------------------------------------------------
    shipping_type = _detectar_shipping_type(order, shipment)
    _log(f"Shipping type detectado: {shipping_type}")

    # ------------------------------------------------------------------
    # 3. Monto exacto acreditado (net_received de /collections)
    # ------------------------------------------------------------------
    net_received_total, total_paid_total, transaction_total = _obtener_net_received(
        order, access_token
    )
    _log(
        f"net_received=${net_received_total:.2f} | "
        f"total_paid=${total_paid_total:.2f} | "
        f"transaction=${transaction_total:.2f}"
    )

    # ------------------------------------------------------------------
    # 4. Total a acreditar
    # ------------------------------------------------------------------
    # net_received_amount de /collections ya refleja el monto EXACTO que ML deposita:
    # precio - comision - envio_a_cargo_vendedor + pago_envio_comprador - impuestos.
    # No es necesario sumar ni restar nada más.
    base_cost = float(shipment.get("base_cost") or 0)  # se guarda solo para auditoría

    bonificacion_flex       = 0.0
    ingreso_envio_comprador = 0.0
    total_a_acreditar       = net_received_total

    # Para Flex: base_cost puede representar una bonificación que ML acredita extra.
    # Para ME2:  net_received ya incluye todo.
    if shipping_type.startswith("flex") and base_cost > 0:
        # Si hay base_cost en flex es una bonificacion adicional de ML al vendedor
        # NOTA: verificar con datos reales si esto aplica; por ahora no sumamos
        # para no inflar el valor con datos no confirmados.
        bonificacion_flex = 0.0  # pendiente de confirmación

    _log(f"Total a Acreditar (bruto): ${total_a_acreditar:.2f}")


    # ------------------------------------------------------------------
    # 5. Costo de envío que asume el vendedor
    # ------------------------------------------------------------------
    costo_envio_neto = 0.0

    if shipping_type == "mercado_envios":
        # ME2: el costo ya fue descontado por ML en net_received → no se resta de nuevo
        costo_envio_neto = 0.0

    elif shipping_type.startswith("flex"):
        # Flex: se paga en efectivo al delivery → costo real configurado por zona
        costo_envio_neto = float(_costos_flex.get(shipping_type, 7_500))

    elif shipping_type == "acordar":
        costo_envio_neto = costo_acordar / TASA_IVA

    _log(f"Costo envío neto: ${costo_envio_neto:.2f} (tipo: {shipping_type})")

    # ------------------------------------------------------------------
    # 6. Ganancia final
    # ------------------------------------------------------------------
    ingreso_neto   = total_a_acreditar / TASA_IVA
    ganancia_bruta = ingreso_neto - costo_envio_neto   # Sin restar costo de productos

    _log(f"Ingreso neto: ${ingreso_neto:.2f}")
    _log(f"Ganancia bruta (sin productos): ${ganancia_bruta:.2f}")

    # ------------------------------------------------------------------
    # 7. Resultado
    # ------------------------------------------------------------------
    return {
        "valida": True,
        "shipping_type": shipping_type,

        # Macros
        "precio_bruto":             round(precio_bruto, 2),
        "total_acreditado":         round(total_a_acreditar, 2),
        "ingreso_neto":             round(ingreso_neto, 2),

        # Cargos ML (netos s/IVA)
        "comision_ml":              round(comision_total_neta, 2),
        "financiacion_neta":        round(financiacion_neta, 2),
        "costo_fijo_neto":          round(costo_fijo_neto, 2),

        # Envío
        "costo_envio_neto":         round(costo_envio_neto, 2),
        "bonificacion_flex":        round(bonificacion_flex, 2),
        "ingreso_envio_comprador":  round(ingreso_envio_comprador, 2),

        # Resultado (sin costo de productos porque eso lo calcula el CRM)
        "ganancia_bruta":           round(ganancia_bruta, 2),

        # Auditoría / depuración
        "desglose": {
            "net_received_total":   round(net_received_total, 2),
            "total_paid_total":     round(total_paid_total, 2),
            "transaction_total":    round(transaction_total, 2),
            "base_cost_shipment":   round(base_cost, 2),
            "comision_bruta":       round(comision_total_bruta, 2),
            "costo_fijo_bruto":     round(costo_fijo_total_bruto, 2),
            "umbral_envio_gratis":  umbral_envio_gratis,
        },
    }


# ---------------------------------------------------------------------------
# Ejemplo de uso / test manual
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    import json, sys

    # Lee order.json y shipment.json desde archivos locales para testing
    if len(sys.argv) >= 3:
        with open(sys.argv[1]) as f:
            order_data = json.load(f)
        with open(sys.argv[2]) as f:
            shipment_data = json.load(f)
        token = sys.argv[3] if len(sys.argv) > 3 else ""
    else:
        print("Uso: python ml_calcular_neto.py order.json shipment.json [access_token]")
        sys.exit(0)

    resultado = calcular_neto_orden(
        order=order_data,
        shipment=shipment_data,
        access_token=token,
        costos_flex={"flex_cercano": 4500, "flex_medio": 6500, "flex_lejano": 8500},
        costo_acordar=9500,
        debug=True,
    )
    print("\n=== RESULTADO ===")
    print(json.dumps(resultado, indent=2, ensure_ascii=False))
