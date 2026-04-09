# ANÁLISIS DE PROBLEMAS EN CÁLCULO DE LIQUIDACIÓN DE MERCADOLIBRE

## 🔍 PROBLEMAS IDENTIFICADOS

### 1. ❌ NO SE DISTINGUE ENTRE INGRESO Y GASTO DE ENVÍO

**Problema actual (Línea 505, 727):**
```python
costo_envio_api = shipping_option.get("cost", 0) or 0
```

**Issue:**
- El código NO verifica el **signo** del monto de envío
- Siempre trata `costo_envio` como un GASTO (se resta en la ganancia)
- Cuando el comprador paga el envío (`shipping_amount` > 0), ML acredita ese dinero → debería ser un INGRESO, no un costo

**En las imágenes del usuario:**
- Imagen 1: "Envíos: $10.245,99" → Es POSITIVO = el comprador pagó → INGRESO
- Imagen 2: "Descuentos y bonificaciones: $1.024,60" → Es POSITIVO = bonificación → INGRESO

**Código problemático (Línea 546, 827):**
```python
ganancia = precio_neto - comision_neta - envio_neto - costo_total_prod
```

Siempre RESTA `envio_neto`, sin importar si es un ingreso o gasto.

---

### 2. ❌ NO SE CONSIDERA EL CAMPO DE BONIFICACIONES

**Problema:**
El código NO está extrayendo ni procesando el campo `"fees" → "sale_fee_discount"` o similar que contiene las bonificaciones de ML (ej. bonificación Flex).

**Datos de MercadoLibre que NO se usan:**
- `payments[].shipping_cost` → Cuánto pagó el comprador por envío
- `payments[].transaction_amount` → Total que pagó el comprador
- `sale_fee` → Comisión final (puede incluir descuentos)

---

### 3. ❌ NO HAY AGRUPAMIENTO POR PACK_ID (Carritos)

**Problema actual (Línea 487, 704):**
```python
for order_item in order.get("order_items", []):
    # ... procesa cada item individualmente
    # ... asigna costo de envío a CADA item
```

**Issue:**
- Cuando un cliente compra múltiples productos en un solo paquete
- El código procesa cada producto como venta separada
- **DUPLICA** el costo de envío en cada item
- El envío es ÚNICO por paquete, no por producto

**Ejemplo:**
Cliente compra:
- Producto A ($35.999)
- Producto B ($7.490)

En un solo paquete con envío de $3.500

**Comportamiento actual (INCORRECTO):**
- Venta A: costo_envio = $3.500
- Venta B: costo_envio = $3.500
- **Total envío descontado: $7.000** ❌

**Comportamiento esperado:**
- Venta A (principal): costo_envio = $3.500
- Venta B (secundaria): costo_envio = $0
- **Total envío descontado: $3.500** ✅

---

### 4. ❌ LÓGICA DE CÁLCULO NO SEPARA INGRESOS DE EGRESOS

**Estructura actual:**
```python
# SIEMPRE resta todo
ganancia = precio_neto - comision_neta - envio_neto - costo_total_prod
```

**Estructura correcta debería ser:**
```python
# Ingresos
ingresos = precio_neto + envio_ingreso + bonificaciones_ingreso

# Egresos
egresos = comision_neta + envio_egreso + costo_total_prod

# Ganancia
ganancia = ingresos - egresos
```

---

### 5. ❌ NO SE APLICA LA "REGLA DE ORO" DEL SIGNO

**Regla de Oro solicitada:**
> Antes de descontar dinero por concepto de envío, validar el signo:
> - Si es Negativo → Es un costo (Gasto)
> - Si es Positivo → Es un reembolso/pago del cliente (Ingreso)

**Código actual:**
NO hay ninguna validación de signo. Todo se trata como costo.

---

## 📊 CAMPOS DE LA API DE ML QUE DEBEMOS USAR

### De `order`:
```json
{
  "id": 2000001130...,
  "total_amount": 51659.61,  // Total que pagó el comprador
  "paid_amount": 51659.61,    // Monto efectivamente pagado
  "pack_id": "...",           // ID del paquete (agrupa multi-item)
  
  "payments": [
    {
      "shipping_cost": 10245.99,     // 👈 POSITIVO = comprador pagó
      "transaction_amount": 51659.61
    }
  ],
  
  "shipping": {
    "id": "...",
    "shipping_mode": "me2",
    "shipping_option": {
      "cost": 10245.99,     // Costo para el comprador
      ...
    }
  }
}
```

### De `/shipments/{id}`:
```json
{
  "id": "...",
  "logistic_type": "self_service",  // Flex
  "base_cost": 7500.0,              // Costo base de etiqueta
  "cost_components": {
    "special_discount": 1024.60,    // 👈 BONIFICACIÓN (ingreso)
    "loyalty_discount": 0,
    "charges": [...]
  }
}
```

---

## 🎯 SOLUCIÓN PROPUESTA

### 1. Extraer todos los costos e ingresos de la API
### 2. Clasificar por signo (positivo = ingreso, negativo = gasto)
### 3. Agrupar por pack_id para evitar duplicación
### 4. Calcular: Ganancia = Σ Ingresos - Σ Egresos
### 5. Convertir todo a neto (quitar IVA donde corresponda)

---

## 📝 NOTAS IMPORTANTES

1. **Flex NO tiene IVA** en el costo de envío (ya es neto)
2. **MercadoEnvíos SÍ tiene IVA** (debe dividirse por 1.21)
3. **Bonificaciones** pueden venir como descuento en comisión O como campo separado
4. **El comprador puede pagar el envío** en ventas < umbral de envío gratis

---

## ⚠️ CASOS QUE NO SE ESTÁN MANEJANDO CORRECTAMENTE

### Caso 1: Comprador paga envío (Imagen 1)
```
Precio producto: $55.098,10
Cargo por venta: -$13.333,74  (comisión)
Envíos: $10.245,99           👈 POSITIVO (ingreso)
Impuestos: -$350,74
Total: $51.659,61

Ganancia actual (INCORRECTA):
  = 55098.10/1.21 - 13333.74/1.21 - 10245.99/1.21 - costo_producto
  = 45535 - 11019 - 8468 - costo
  
Ganancia correcta (DEBE SER):
  = (55098.10 + 10245.99)/1.21 - 13333.74/1.21 - costo_producto
  = 53986 - 11019 - costo
```

### Caso 2: Bonificación Flex (Imagen 2)
```
Precio productos: $58.496,10
Cargo por venta: -$11.466,96
Descuentos y bonif.: $1.024,60  👈 POSITIVO (ingreso/bonificación)
Impuestos: -$664,23
Total: $47.389,61

Actualmente: NO se está sumando la bonificación
Debe ser: Ingreso adicional que reduce el costo de envío
```

---

## 🚀 PRÓXIMO PASO

Refactorizar las funciones:
1. `delayed_process_notification()` (webhooks en tiempo real)
2. `import_historical_sales()` (importación histórica)

Con la nueva lógica que contemple:
✅ Signo de montos (ingreso vs egreso)
✅ Bonificaciones
✅ Agrupamiento por pack_id
✅ Cálculo correcto: Ingresos - Egresos
