# -*- coding: utf-8 -*-
"""
Script de analisis completo de una venta de MercadoLibre
Extrae TODOS los costos e ingresos reales de la API
"""
import requests
from app.database import SessionLocal
from app.models import MLConfig

def analizar_venta(order_id):
    db = SessionLocal()
    config = db.query(MLConfig).first()
    headers = {"Authorization": f"Bearer {config.access_token}"}
    
    print("=" * 70)
    print(f"ANALISIS COMPLETO DE VENTA: {order_id}")
    print("=" * 70)
    
    # 1. Obtener Order
    r_order = requests.get(f"https://api.mercadolibre.com/orders/{order_id}", headers=headers)
    if not r_order.ok:
        print(f"Error obteniendo orden: {r_order.text}")
        return
    
    order = r_order.json()
    
    # 2. Obtener Shipment
    shipping_id = order.get("shipping", {}).get("id")
    shipment = {}
    if shipping_id:
        r_ship = requests.get(f"https://api.mercadolibre.com/shipments/{shipping_id}", headers=headers)
        if r_ship.ok:
            shipment = r_ship.json()
    
    # ANALISIS POR ITEM
    for idx, order_item in enumerate(order.get("order_items", []), 1):
        item = order_item.get("item", {})
        unit_price = order_item.get("unit_price", 0)
        quantity = order_item.get("quantity", 1)
        
        print(f"\n{'-' * 70}")
        print(f"ITEM #{idx}: {item.get('id')}")
        print(f"{'-' * 70}")
        
        # PRECIO
        precio_bruto = unit_price * quantity
        precio_neto = precio_bruto / 1.21
        print(f"\nPRECIO DE VENTA:")
        print(f"   Precio Unitario: ${unit_price:,.2f}")
        print(f"   Cantidad: {quantity}")
        print(f"   Total Bruto: ${precio_bruto:,.2f}")
        print(f"   Total Neto: ${precio_neto:,.2f}")
        
        # COMISION (SALE FEE)
        sale_fee_bruto = order_item.get("sale_fee", 0) or 0
        sale_fee_neto = sale_fee_bruto / 1.21
        porcentaje = (sale_fee_bruto / precio_bruto * 100) if precio_bruto > 0 else 0
        
        print(f"\nCOMISION ML (REAL):")
        print(f"   Sale Fee Bruto: ${sale_fee_bruto:,.2f}")
        print(f"   Sale Fee Neto: ${sale_fee_neto:,.2f}")
        print(f"   Porcentaje Efectivo: {porcentaje:.2f}%")
        
        # Detectar costo fijo
        tiene_costo_fijo = precio_bruto < 33999
        print(f"   Tiene Costo Fijo: {'SI' if tiene_costo_fijo else 'NO'} (venta < $33.999)")
        
        # COSTO DE CUOTAS (Financing Fee)
        financing_fee_bruto = order_item.get("financing_fee", 0) or 0
        financing_fee_neto = financing_fee_bruto / 1.21
        
        print(f"\nFINANCIACION:")
        if financing_fee_bruto > 0:
            print(f"   Costo Cuotas Bruto: ${financing_fee_bruto:,.2f}")
            print(f"   Costo Cuotas Neto: ${financing_fee_neto:,.2f}")
        else:
            print(f"   Sin costo de financiacion")
    
    # ANALISIS DE ENVIO
    print(f"\n{'-' * 70}")
    print("ANALISIS DE ENVIO")
    print(f"{'-' * 70}")
    
    # Que pago el comprador?
    shipping_cost_buyer = 0
    payments = order.get("payments", [])
    if payments:
        shipping_cost_buyer = payments[0].get("shipping_cost", 0) or 0
    
    shipping_cost_buyer_neto = shipping_cost_buyer / 1.21
    
    print(f"\nENVIO PAGADO POR COMPRADOR:")
    print(f"   Bruto: ${shipping_cost_buyer:,.2f}")
    print(f"   Neto: ${shipping_cost_buyer_neto:,.2f}")
    
    # Que pagamos nosotros?
    logistic_type = shipment.get("logistic_type", "N/A")
    base_cost = shipment.get("base_cost", 0) or 0
    list_cost = shipment.get("shipping_option", {}).get("list_cost", 0) or 0
    shipping_cost_option = shipment.get("shipping_option", {}).get("cost", 0) or 0
    
    print(f"\nENVIO QUE PAGAMOS NOSOTROS:")
    print(f"   Tipo Logistica: {logistic_type}")
    print(f"   Base Cost (etiqueta): ${base_cost:,.2f}")
    print(f"   List Cost (c/descuento): ${list_cost:,.2f}")
    print(f"   Shipping Option Cost: ${shipping_cost_option:,.2f}")
    
    # Bonificacion (diferencia)
    bonificacion_bruto = 0
    if base_cost > list_cost and list_cost > 0:
        bonificacion_bruto = base_cost - list_cost
    
    bonificacion_neto = bonificacion_bruto / 1.21
    
    print(f"\nBONIFICACION FLEX:")
    if bonificacion_bruto > 0:
        print(f"   Bruto: ${bonificacion_bruto:,.2f}")
        print(f"   Neto: ${bonificacion_neto:,.2f}")
    else:
        print(f"   Sin bonificacion")
    
    # Se netean?
    print(f"\nBALANCE DE ENVIO:")
    if shipping_cost_buyer > 0 and list_cost > 0:
        if abs(shipping_cost_buyer - list_cost) < 1:
            print(f"   SE NETEAN (comprador pago lo mismo que nosotros)")
            print(f"   Costo neto de envio: $0.00")
        else:
            diferencia = shipping_cost_buyer - list_cost
            print(f"   NO SE NETEAN")
            print(f"   Diferencia: ${diferencia:,.2f}")
            if diferencia > 0:
                print(f"   -> Ganamos ${diferencia:,.2f} en envio")
            else:
                print(f"   -> Perdemos ${abs(diferencia):,.2f} en envio")
    elif shipping_cost_buyer > 0:
        print(f"   COMPRADOR PAGO, nosotros no pagamos nada")
        print(f"   Ganancia pura: ${shipping_cost_buyer_neto:,.2f} (neto)")
    elif list_cost > 0:
        costo_real_neto = list_cost / 1.21 if not logistic_type.startswith("self") else list_cost
        print(f"   NOSOTROS PAGAMOS, comprador no pago")
        print(f"   Costo neto: ${costo_real_neto:,.2f}")
    
    print("\n" + "=" * 70)
    print("FIN DEL ANALISIS")
    print("=" * 70)

if __name__ == "__main__":
    # Analizar la venta del Torniquete de Salazar
    analizar_venta("2000014767875274")
