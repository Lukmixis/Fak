/**
 * CRM Ferronik - JavaScript Principal
 */

// ============================================================
// CONSTANTES
// ============================================================

const API_BASE = '/api';
const IVA_RATE = 0.21;
const IVA_MEDIO = 0.105;

// ============================================================
// UTILIDADES
// ============================================================

function formatMoney(amount) {
    return new Intl.NumberFormat('es-AR', {
        style: 'currency',
        currency: 'ARS',
        minimumFractionDigits: 2
    }).format(amount);
}

function formatDate(dateString) {
    const date = new Date(dateString);
    return date.toLocaleDateString('es-AR', {
        day: '2-digit',
        month: '2-digit',
        year: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
    });
}

async function fetchAPI(endpoint, options = {}) {
    try {
        const response = await fetch(`${API_BASE}${endpoint}`, {
            headers: {
                'Content-Type': 'application/json',
                ...options.headers
            },
            ...options
        });

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Error en la solicitud');
        }

        return await response.json();
    } catch (error) {
        console.error('API Error:', error);
        throw error;
    }
}

// ============================================================
// CÁLCULOS DE IVA (espejo del backend)
// ============================================================

function calcularVentaPreview(tipoVenta, tipoFactura, monto, costoProducto = 0) {
    if (!monto || monto <= 0) {
        return null;
    }

    let neto, iva, total, ganancia;

    if (tipoVenta === 'mostrador_iva') {
        if (tipoFactura === 'A') {
            // Factura A: ingreso NETO, suma 21%
            neto = monto;
            iva = Math.round(neto * IVA_RATE * 100) / 100;
            total = neto + iva;
        } else {
            // Factura B: ingreso TOTAL, extrae IVA
            total = monto;
            neto = Math.round(total / (1 + IVA_RATE) * 100) / 100;
            iva = Math.round((total - neto) * 100) / 100;
        }
    } else if (tipoVenta === 'mostrador_sin_iva') {
        // Sin IVA: divide por 1.105
        total = monto;
        neto = Math.round(monto / (1 + IVA_MEDIO) * 100) / 100;
        iva = 0;
    } else if (tipoVenta === 'mercadolibre') {
        // MercadoLibre: igual que Factura B
        total = monto;
        neto = Math.round(total / (1 + IVA_RATE) * 100) / 100;
        iva = Math.round((total - neto) * 100) / 100;
    }

    ganancia = Math.round((neto - costoProducto) * 100) / 100;

    return { neto, iva, total, ganancia };
}

// ============================================================
// DASHBOARD
// ============================================================

async function cargarDashboard() {
    try {
        // Cargar resumen del día
        const resumen = await fetchAPI('/ventas/hoy/resumen');

        document.getElementById('ventasHoy').textContent = formatMoney(resumen.total_facturado || 0);
        document.getElementById('gananciaHoy').textContent = formatMoney(resumen.ganancia_neta || 0);
        document.getElementById('cantidadVentas').textContent = resumen.cantidad_ventas || 0;

        // Cargar balance IVA
        const balanceIVA = await fetchAPI('/reportes/balance-iva');
        const saldoIVA = balanceIVA.saldo_iva || 0;
        const elementoIVA = document.getElementById('ivaBalance');
        elementoIVA.textContent = formatMoney(Math.abs(saldoIVA));
        if (saldoIVA < 0) {
            elementoIVA.textContent += ' (a favor)';
            elementoIVA.style.color = '#10b981';
        } else if (saldoIVA > 0) {
            elementoIVA.textContent += ' (a pagar)';
            elementoIVA.style.color = '#f59e0b';
        }

        // Cargar últimas ventas
        const ventas = await fetchAPI('/ventas?limit=10');
        mostrarUltimasVentas(ventas);

        // Cargar productos para el formulario
        cargarProductosSelect();
        cargarClientesSelect();

    } catch (error) {
        console.log('Dashboard: Sin datos aún o error de conexión');
    }
}

function mostrarUltimasVentas(ventas) {
    const tbody = document.getElementById('ultimasVentas');

    if (!ventas || ventas.length === 0) {
        tbody.innerHTML = '<tr><td colspan="6" class="empty-state">No hay ventas registradas</td></tr>';
        return;
    }

    tbody.innerHTML = ventas.map(v => `
        <tr>
            <td>${formatDate(v.fecha)}</td>
            <td>${formatTipoVenta(v.tipo_venta)}</td>
            <td>${formatMoney(v.neto)}</td>
            <td>${formatMoney(v.iva)}</td>
            <td>${formatMoney(v.total)}</td>
            <td class="${v.ganancia_neta >= 0 ? 'positive' : 'negative'}">${formatMoney(v.ganancia_neta)}</td>
        </tr>
    `).join('');
}

function formatTipoVenta(tipo) {
    const tipos = {
        'mercadolibre': '🛒 ML',
        'mostrador_iva': '🧾 Factura',
        'mostrador_sin_iva': '💵 S/Fact'
    };
    return tipos[tipo] || tipo;
}

// ============================================================
// MODAL DE VENTA
// ============================================================

let productoSeleccionado = null;

function abrirModalVenta(tipo = 'mostrador_iva') {
    document.getElementById('tipoVenta').value = tipo;
    actualizarFormulario();
    document.getElementById('modalVenta').classList.add('active');
}

function cerrarModal() {
    document.getElementById('modalVenta').classList.remove('active');
    document.getElementById('formVenta').reset();
    document.getElementById('previewCalculo').innerHTML = '';
}

function actualizarFormulario() {
    const tipoVenta = document.getElementById('tipoVenta').value;
    const grupoFactura = document.getElementById('grupoFactura');
    const labelMonto = document.getElementById('labelMonto');
    const helpMonto = document.getElementById('helpMonto');
    const tipoFactura = document.getElementById('tipoFactura').value;

    if (tipoVenta === 'mostrador_iva') {
        grupoFactura.style.display = 'block';
        if (tipoFactura === 'A') {
            labelMonto.textContent = 'Monto NETO';
            helpMonto.textContent = 'Ingresá el monto sin IVA. El sistema sumará el 21%.';
        } else {
            labelMonto.textContent = 'Monto TOTAL';
            helpMonto.textContent = 'Ingresá el monto con IVA incluido. El sistema calculará el neto.';
        }
    } else if (tipoVenta === 'mostrador_sin_iva') {
        grupoFactura.style.display = 'none';
        labelMonto.textContent = 'Precio';
        helpMonto.textContent = 'El sistema dividirá por 1.105 para obtener el neto ficticio.';
    } else if (tipoVenta === 'mercadolibre') {
        grupoFactura.style.display = 'none';
        labelMonto.textContent = 'Precio de Venta (con IVA)';
        helpMonto.textContent = 'Ingresá el precio de venta de MercadoLibre.';
    }

    actualizarPreview();
}

function actualizarPreview() {
    const tipoVentaEl = document.getElementById('tipoVenta');
    const tipoFacturaEl = document.getElementById('tipoFactura');
    const montoEl = document.getElementById('montoVenta');
    const previewEl = document.getElementById('previewCalculo');

    // Si no existen los elementos básicos, salir
    if (!tipoVentaEl || !montoEl || !previewEl) return;

    const tipoVenta = tipoVentaEl.value;
    const tipoFactura = tipoFacturaEl ? tipoFacturaEl.value : 'B';
    const monto = parseFloat(montoEl.value) || 0;

    // Obtener costo del producto seleccionado (si existe el select viejo)
    let costoProducto = 0;
    const selectProducto = document.getElementById('productoVenta');
    if (selectProducto && selectProducto.selectedIndex > 0) {
        costoProducto = parseFloat(selectProducto.options[selectProducto.selectedIndex].dataset.costo) || 0;
    }

    // Para formulario multi-item, calcular costos de los items considerando el factor de conversión
    const itemRows = document.querySelectorAll('.item-row');
    if (itemRows.length > 0) {
        costoProducto = 0;
        itemRows.forEach(row => {
            const selectProd = row.querySelector('.item-producto');
            const selectUnidad = row.querySelector('.item-unidad');
            const cantInput = row.querySelector('.item-cantidad');

            if (selectProd && selectProd.selectedIndex > 0 && cantInput) {
                // Costo base por unidad preferente
                const costoBase = parseFloat(selectProd.options[selectProd.selectedIndex].dataset.costo) || 0;
                const cant = parseFloat(cantInput.value) || 1;

                // Obtener el factor de conversión de la unidad seleccionada
                let factor = 1.0;
                if (selectUnidad && selectUnidad.selectedIndex >= 0) {
                    factor = parseFloat(selectUnidad.options[selectUnidad.selectedIndex].dataset.factor) || 1.0;
                }

                // Si se vende en unidad alternativa, el costo real es: costoBase * factor * cantidad
                // Ejemplo: Si 1 unidad = 4.74 kg, y el costo es $1324/kg, 
                // entonces el costo de 1 unidad = 1324 * 4.74 = $6275.76
                costoProducto += costoBase * factor * cant;
            }
        });
    } else {
        // Formulario viejo con cantidad
        const cantidadEl = document.getElementById('cantidad');
        if (cantidadEl) {
            const cantidad = parseInt(cantidadEl.value) || 1;
            costoProducto *= cantidad;
        }
    }

    const calculo = calcularVentaPreview(tipoVenta, tipoFactura, monto, costoProducto);

    if (!calculo) {
        previewEl.innerHTML = '';
        return;
    }

    // Calcular margen porcentual
    let margenPorcentaje = 0;
    if (calculo.neto > 0 && costoProducto > 0) {
        margenPorcentaje = ((calculo.neto - costoProducto) / costoProducto) * 100;
    } else if (calculo.neto > 0 && costoProducto === 0) {
        margenPorcentaje = 100; // 100% de margen si no hay costo
    }

    const margenClass = margenPorcentaje >= 0 ? 'positive' : 'negative';
    const margenSign = margenPorcentaje >= 0 ? '+' : '';

    previewEl.innerHTML = `
        <h4>Vista Previa del Calculo</h4>
        <div class="row">
            <span>Neto:</span>
            <span>${formatMoney(calculo.neto)}</span>
        </div>
        <div class="row">
            <span>IVA (21%):</span>
            <span>${formatMoney(calculo.iva)}</span>
        </div>
        <div class="row">
            <span>Total:</span>
            <span>${formatMoney(calculo.total)}</span>
        </div>
        <div class="row">
            <span>Costo producto:</span>
            <span>-${formatMoney(costoProducto)}</span>
        </div>
        <div class="row total">
            <span>Ganancia Neta:</span>
            <span class="${calculo.ganancia >= 0 ? 'positive' : 'negative'}">${formatMoney(calculo.ganancia)}</span>
        </div>
        <div class="row margen">
            <span>Margen (%):</span>
            <span class="${margenClass}">${margenSign}${margenPorcentaje.toFixed(1)}%</span>
        </div>
    `;
}

async function cargarProductosSelect() {
    try {
        const productos = await fetchAPI('/productos');
        const select = document.getElementById('productoVenta');

        select.innerHTML = '<option value="">Seleccionar producto...</option>';
        productos.forEach(p => {
            const option = document.createElement('option');
            option.value = p.codigo;
            option.textContent = `${p.codigo} - ${p.nombre}`;
            option.dataset.costo = p.costo_neto;
            select.appendChild(option);
        });
    } catch (error) {
        console.log('Sin productos cargados');
    }
}

async function cargarClientesSelect() {
    try {
        const clientes = await fetchAPI('/clientes');
        const select = document.getElementById('clienteVenta');

        select.innerHTML = '<option value="">Sin cliente</option>';
        clientes.forEach(c => {
            const option = document.createElement('option');
            option.value = c.id;
            option.textContent = c.nombre;
            select.appendChild(option);
        });
    } catch (error) {
        console.log('Sin clientes cargados');
    }
}

async function guardarVenta(event) {
    event.preventDefault();

    const tipoVenta = document.getElementById('tipoVenta').value;
    const tipoFactura = document.getElementById('tipoFactura').value;
    const productoCodigo = document.getElementById('productoVenta').value;
    const cantidad = parseInt(document.getElementById('cantidad').value);
    const monto = parseFloat(document.getElementById('montoVenta').value);
    const clienteId = document.getElementById('clienteVenta').value;

    if (!productoCodigo) {
        alert('Seleccioná un producto');
        return;
    }

    // Obtener precio unitario
    const selectProducto = document.getElementById('productoVenta');
    const costoProducto = parseFloat(selectProducto.options[selectProducto.selectedIndex].dataset.costo) || 0;

    const data = {
        tipo_venta: tipoVenta,
        tipo_factura: tipoVenta === 'mostrador_iva' ? tipoFactura : 'sin_factura',
        cliente_id: clienteId ? parseInt(clienteId) : null,
        monto_ingresado: monto,
        items: [{
            producto_codigo: productoCodigo,
            cantidad: cantidad,
            precio_unitario: monto / cantidad
        }]
    };

    try {
        await fetchAPI('/ventas', {
            method: 'POST',
            body: JSON.stringify(data)
        });

        alert('✅ Venta registrada correctamente');
        cerrarModal();
        cargarDashboard();
    } catch (error) {
        alert('❌ Error: ' + error.message);
    }
}

// ============================================================
// EVENT LISTENERS
// ============================================================

document.addEventListener('DOMContentLoaded', () => {
    // Mostrar fecha actual
    const fechaElement = document.getElementById('currentDate');
    if (fechaElement) {
        fechaElement.textContent = new Date().toLocaleDateString('es-AR', {
            weekday: 'long',
            year: 'numeric',
            month: 'long',
            day: 'numeric'
        });
    }

    // Cargar dashboard si estamos en la página principal
    if (document.querySelector('.dashboard')) {
        cargarDashboard();
    }

    // Listeners para actualizar preview
    const montoInput = document.getElementById('montoVenta');
    if (montoInput) {
        montoInput.addEventListener('input', actualizarPreview);
    }

    const cantidadInput = document.getElementById('cantidad');
    if (cantidadInput) {
        cantidadInput.addEventListener('input', actualizarPreview);
    }

    const productoSelect = document.getElementById('productoVenta');
    if (productoSelect) {
        productoSelect.addEventListener('change', actualizarPreview);
    }

    const tipoFacturaSelect = document.getElementById('tipoFactura');
    if (tipoFacturaSelect) {
        tipoFacturaSelect.addEventListener('change', actualizarFormulario);
    }
});

// Cerrar modal al hacer clic fuera
window.onclick = function (event) {
    const modal = document.getElementById('modalVenta');
    if (event.target === modal) {
        cerrarModal();
    }
};
