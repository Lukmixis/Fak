"""Verificar TODAS las ordenes del usuario"""
from app.database import SessionLocal
from app.models import MLSale

db = SessionLocal()

orders = {
    "2000015097206948": ("ANACTORRENT (Flex < $33K) - ML: $29,759.62", 29759.62),
    "2000015071164806": ("TERZOLI (Flex < $33K) - ML: $29,798.64", 29798.64),
    "2000015052581828": ("BOBCOL (Flex > $33K) - ML: $64,111.55", 64111.55),
    "2000015105156946": ("MARIANAPZ08 (Flex > $33K) - ML: $69,082.67", 69082.67),
    "2000015094877678": ("DUFA (Acordar)", None),
}

print("RESUMEN FINAL:\n")
for oid, (label, ml_total) in orders.items():
    sale = db.query(MLSale).filter(MLSale.order_id == oid).first()
    if sale:
        diff = ""
        if ml_total:
            d = sale.total_a_acreditar - ml_total
            pct = (d / ml_total) * 100
            status = "OK" if abs(pct) < 3 else "MAL"
            diff = f" | diff: ${d:+,.2f} ({pct:+.1f}%) [{status}]"
        
        print(f"{label}")
        print(f"  Total: ${sale.total_a_acreditar:,.2f}{diff}")
        print(f"  Ganancia: ${sale.ganancia_neta:,.2f} | Margen: {sale.margen_neto:.1f}%")
        print()
    else:
        print(f"{label} = NOT FOUND\n")

db.close()
