"""Fix ALL sales with total_a_acreditar = 0 using the corrected formula"""
from app.database import SessionLocal
from app.models import MLConfig, MLSale
import requests
import time

db = SessionLocal()
config = db.query(MLConfig).filter(MLConfig.id == 1).first()
headers = {"Authorization": f"Bearer {config.access_token}"}

zero_sales = db.query(MLSale).filter(MLSale.total_a_acreditar == 0).all()
print(f"Ventas con total_a_acreditar = 0: {len(zero_sales)}\n")

fixed = 0
failed = 0

for sale in zero_sales:
    order_id = sale.order_id
    
    # 1. Get order
    r = requests.get(f"https://api.mercadolibre.com/orders/{order_id}", headers=headers, timeout=15)
    if not r.ok:
        print(f"  [{order_id}] ERROR getting order: {r.status_code}")
        failed += 1
        continue
    
    order = r.json()
    
    # 2. Get net_received_amount from collections (with retries)
    net_received_total = 0
    total_paid_total = 0
    transaction_total = 0
    api_ok = False
    
    for p in order.get("payments", []):
        if p.get("status") != "approved":
            continue
        
        pid = p.get("id")
        trans_amt = p.get("transaction_amount", 0) or 0
        transaction_total += trans_amt
        
        for attempt in range(3):
            try:
                r2 = requests.get(
                    f"https://api.mercadolibre.com/collections/{pid}",
                    headers=headers,
                    timeout=15
                )
                if r2.ok:
                    c = r2.json()
                    nra = c.get("net_received_amount", 0) or 0
                    tpa = c.get("total_paid_amount", 0) or 0
                    net_received_total += nra
                    total_paid_total += tpa
                    if nra > 0:
                        api_ok = True
                    break
                else:
                    print(f"  [{order_id}] Collections {pid}: HTTP {r2.status_code}")
            except Exception as e:
                print(f"  [{order_id}] Collections {pid} attempt {attempt+1}: {e}")
                time.sleep(1)
    
    if not api_ok or net_received_total <= 0:
        # API no devuelve datos - calcular manualmente como: transaction - comisión real
        # Buscar comision del orden
        comision_pct = 0.14  # estimado 14% para la mayoría de productos
        net_received_total = transaction_total * (1 - comision_pct)
        total_paid_total = transaction_total
        print(f"  [{order_id}] API sin datos, usando estimado 14%: ${net_received_total:,.2f}")
    
    # 3. Get base_cost from shipment
    shp_id = order.get("shipping", {}).get("id")
    base_cost = 0
    logistic_type = ""
    if shp_id:
        try:
            r3 = requests.get(f"https://api.mercadolibre.com/shipments/{shp_id}", headers=headers, timeout=15)
            if r3.ok:
                shp = r3.json()
                base_cost = shp.get("base_cost", 0) or 0
                logistic_type = shp.get("logistic_type", "")
        except:
            pass
    
    # 4. Determine if shipping should be added
    max_item_price = max((item.get("unit_price", 0) or 0) for item in order.get("order_items", [])) if order.get("order_items") else 0
    envio_incluido_en_pago = (total_paid_total > transaction_total + 500)
    envio_gratis_por_precio = (max_item_price >= 33000)
    
    total_a_acreditar = net_received_total
    shipping_type = sale.shipping_type or ""
    
    if not envio_incluido_en_pago and not envio_gratis_por_precio and base_cost > 0 and shipping_type != "mercado_envios":
        total_a_acreditar += base_cost
    
    # 5. Recalculate ganancia
    ingreso_neto = total_a_acreditar / 1.21
    
    costo_envio_neto = sale.costo_envio_neto or 0
    if shipping_type == "mercado_envios":
        costo_envio_neto = 0
    
    costo_productos = sale.costo_productos_total or 0
    ganancia = ingreso_neto - costo_envio_neto - costo_productos
    margen = (ganancia / costo_productos * 100) if costo_productos > 0 else 0
    
    # 6. Update
    sale.total_a_acreditar = round(total_a_acreditar, 2)
    sale.ganancia_neta = round(ganancia, 2)
    sale.margen_neto = round(margen, 2)
    
    status = "API" if api_ok else "ESTIMADO"
    print(f"  [{order_id}] {sale.buyer_nickname} ({shipping_type}) [{status}]: total=${total_a_acreditar:,.2f} | ganancia=${ganancia:,.2f}")
    fixed += 1

db.commit()
print(f"\n=== RESULTADO ===")
print(f"Corregidas: {fixed}")
print(f"Fallidas: {failed}")

db.close()
