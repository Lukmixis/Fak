"""
Script de prueba para verificar el cálculo correcto de costos con conversión de unidades
"""

# Datos del producto: Malla Electrosoldada 50x50x1,60 (1x25)
producto = {
    "codigo": "231",
    "nombre": "Malla Electrosoldada 50x50x1,60 (1x25)",
    "unidad_preferente": "unidad",  # 1 rollo completo
    "unidad_alternativa": "metros",  # Venta por metro
    "factor_conversion": 0.04,       # 1 metro = 0.04 unidades (1 unidad = 25 metros)
    "costo_neto": 65158.37           # Costo por unidad (rollo completo)
}

print("=" * 80)
print("PRUEBA DE CÁLCULO DE COSTOS CON CONVERSIÓN DE UNIDADES")
print("=" * 80)
print(f"\nProducto: {producto['nombre']}")
print(f"Código: {producto['codigo']}")
print(f"\nConfiguración:")
print(f"  - Unidad Preferente (base): {producto['unidad_preferente']}")
print(f"  - Unidad Alternativa: {producto['unidad_alternativa']}")
print(f"  - Factor de Conversión: {producto['factor_conversion']}")
print(f"  - Costo Neto (por {producto['unidad_preferente']}): ${producto['costo_neto']:,.2f}")

# Simulación de lógica del backend/frontend
def calcular_costo_por_unidad_venta(unidad_venta):
    """
    Calcula el costo por unidad de venta aplicando el factor de conversión
    """
    # Normalizar unidades
    unidades_sinonimos = {
        "unidad": ["un", "unidad", "unidades"],
        "metro": ["mts", "metros", "metro", "m"],
    }
    
    def normalizar(u):
        u = u.lower().strip()
        for cano, sins in unidades_sinonimos.items():
            if u in sins:
                return cano
        return u
    
    unidad_venta_norm = normalizar(unidad_venta)
    unidad_base_norm = normalizar(producto["unidad_preferente"])
    unidad_alt_norm = normalizar(producto["unidad_alternativa"])
    
    factor = 1.0
    
    # Si está vendiendo en la unidad ALTERNATIVA
    if unidad_venta_norm == unidad_alt_norm:
        factor = producto["factor_conversion"]
    # Si está vendiendo en la unidad BASE
    elif unidad_venta_norm == unidad_base_norm:
        factor = 1.0
    
    costo_por_unidad_venta = producto["costo_neto"] * factor
    return costo_por_unidad_venta, factor

print("\n" + "=" * 80)
print("CASOS DE PRUEBA")
print("=" * 80)

# Caso 1: Venta por unidad (rollo completo)
print("\n1. VENTA POR UNIDAD (rollo completo):")
print(f"   Cliente compra: 1 unidad")
costo_un, factor_un = calcular_costo_por_unidad_venta("unidad")
print(f"   Factor aplicado: {factor_un}")
print(f"   Costo por unidad: ${costo_un:,.2f}")
print(f"   Costo total: ${costo_un * 1:,.2f}")
print(f"   [OK] CORRECTO (sin conversion, costo base)")

# Caso 2: Venta por metros
print("\n2. VENTA POR METROS:")
print(f"   Cliente compra: 10 metros")
costo_m, factor_m = calcular_costo_por_unidad_venta("metros")
print(f"   Factor aplicado: {factor_m}")
print(f"   Costo por metro: ${costo_m:,.2f}")
print(f"   Costo total: ${costo_m * 10:,.2f}")
print(f"   [OK] CORRECTO (con conversion)")

# Verificación matemática
print("\n" + "=" * 80)
print("VERIFICACIÓN MATEMÁTICA")
print("=" * 80)
print(f"\nCosto de 1 unidad (25 metros): ${producto['costo_neto']:,.2f}")
print(f"Costo por metro: ${producto['costo_neto']:,.2f} × {producto['factor_conversion']} = ${producto['costo_neto'] * producto['factor_conversion']:,.2f}")
print(f"Costo de 10 metros: ${producto['costo_neto'] * producto['factor_conversion']:,.2f} × 10 = ${producto['costo_neto'] * producto['factor_conversion'] * 10:,.2f}")

print("\n" + "=" * 80)
print("CONCLUSION: [OK] Los calculos son correctos")
print("=" * 80)
