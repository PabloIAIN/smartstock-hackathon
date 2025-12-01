"""
SmartStock - Servidor API REST
==============================

Este archivo contiene el servidor Flask con todos los endpoints
de la API para el sistema SmartStock.

Para ejecutar:
    python app.py

El servidor estará disponible en: http://localhost:5000
"""

from flask import Flask, jsonify, request
from flask_cors import CORS
import pandas as pd
import os

# Importar nuestro motor de reglas
from motor_reglas import MotorReglas, AnalizadorInventario, AnalizadorContratos

# ============================================================================
# CONFIGURACIÓN DE LA APLICACIÓN
# ============================================================================

app = Flask(__name__)
CORS(app)  # Permitir peticiones desde el frontend

# ============================================================================
# CARGA DE DATOS
# ============================================================================

def cargar_datos():
    """
    Carga los datos desde los archivos CSV.
    Busca los archivos en la carpeta 'data' del proyecto.
    """
    # Determinar la ruta base del proyecto
    base_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    data_path = os.path.join(base_path, 'data')
    
    try:
        clientes = pd.read_csv(os.path.join(data_path, 'tabla_clientes.csv'))
        contratos = pd.read_csv(os.path.join(data_path, 'contratos_clientes.csv'))
        productos = pd.read_csv(os.path.join(data_path, 'productos.csv'))
        
        print(f"✅ Datos cargados correctamente:")
        print(f"   - Clientes: {len(clientes)}")
        print(f"   - Contratos: {len(contratos)}")
        print(f"   - Productos: {len(productos)}")
        
        return clientes, contratos, productos
    except Exception as e:
        print(f"❌ Error cargando datos: {e}")
        print(f"   Buscando en: {data_path}")
        return None, None, None

# Cargar datos al iniciar
CLIENTES, CONTRATOS, PRODUCTOS = cargar_datos()

# ============================================================================
# ENDPOINTS DE LA API
# ============================================================================

@app.route('/')
def home():
    """Página de inicio con información de la API."""
    return jsonify({
        "nombre": "SmartStock API",
        "version": "1.0.0",
        "descripcion": "Control Inteligente de Incentivos Corporativos",
        "endpoints": {
            "GET /api/health": "Verificar estado del servidor",
            "GET /api/clientes": "Listar todos los clientes",
            "GET /api/productos": "Listar todos los productos",
            "GET /api/inventario": "Estado del inventario con alertas",
            "GET /api/estadisticas": "Métricas globales del sistema",
            "GET /api/contratos/acaparamiento": "Contratos con problemas",
            "POST /api/pedido/validar": "Validar un pedido nuevo"
        }
    })


@app.route('/api/health')
def health():
    """Endpoint de salud del servicio."""
    return jsonify({
        "status": "ok",
        "mensaje": "Servidor funcionando correctamente",
        "datos_cargados": CLIENTES is not None
    })


@app.route('/api/clientes')
def listar_clientes():
    """Obtiene la lista de todos los clientes."""
    if CLIENTES is None:
        return jsonify({"error": "Datos no cargados"}), 500
    
    return jsonify({
        "total": len(CLIENTES),
        "clientes": CLIENTES.to_dict(orient='records')
    })


@app.route('/api/productos')
def listar_productos():
    """Obtiene la lista de todos los productos."""
    if PRODUCTOS is None:
        return jsonify({"error": "Datos no cargados"}), 500
    
    return jsonify({
        "total": len(PRODUCTOS),
        "productos": PRODUCTOS.to_dict(orient='records')
    })


@app.route('/api/inventario')
def obtener_inventario():
    """Obtiene el estado completo del inventario con alertas."""
    if PRODUCTOS is None:
        return jsonify({"error": "Datos no cargados"}), 500
    
    reporte = AnalizadorInventario.generar_reporte(PRODUCTOS)
    return jsonify(reporte)


@app.route('/api/estadisticas')
def obtener_estadisticas():
    """Obtiene estadísticas globales del sistema."""
    if CONTRATOS is None:
        return jsonify({"error": "Datos no cargados"}), 500
    
    stats = AnalizadorContratos.estadisticas_globales(CONTRATOS)
    return jsonify(stats)


@app.route('/api/contratos/acaparamiento')
def detectar_acaparamiento():
    """Detecta contratos con problemas de acaparamiento."""
    if CONTRATOS is None or CLIENTES is None:
        return jsonify({"error": "Datos no cargados"}), 500
    
    # Obtener umbral de los parámetros (default 50%)
    umbral = request.args.get('umbral', 50, type=int)
    
    problemas = AnalizadorContratos.detectar_acaparamiento(CONTRATOS, CLIENTES, umbral)
    
    return jsonify({
        "umbral_porcentaje": umbral,
        "total_problematicos": len(problemas),
        "contratos": problemas
    })


@app.route('/api/cliente/<int:cliente_id>/contratos')
def contratos_cliente(cliente_id):
    """Obtiene todos los contratos de un cliente específico."""
    if CONTRATOS is None or PRODUCTOS is None:
        return jsonify({"error": "Datos no cargados"}), 500
    
    # Filtrar contratos del cliente
    contratos_cliente = CONTRATOS[CONTRATOS['client_id'] == cliente_id]
    
    if contratos_cliente.empty:
        return jsonify({"error": "Cliente no tiene contratos"}), 404
    
    resultado = []
    for _, contrato in contratos_cliente.iterrows():
        producto = PRODUCTOS[PRODUCTOS['id'] == contrato['product_id']]
        nombre_producto = producto.iloc[0]['name'] if not producto.empty else 'Desconocido'
        
        resultado.append({
            "contrato_id": int(contrato['id']),
            "producto_id": int(contrato['product_id']),
            "producto_nombre": nombre_producto,
            "limite_contrato": int(contrato['card_limit_amount']),
            "tarjetas_actuales": int(contrato['card_current_amount']),
            "tarjetas_inactivas": int(contrato['card_inactive_amount']),
            "tarjetas_en_uso": int(contrato['card_current_amount'] - contrato['card_inactive_amount']),
            "porcentaje_inactivas": round(MotorReglas.calcular_porcentaje_inactivas(contrato), 2),
            "maximo_pedido": MotorReglas.aplicar_regla_oro(contrato)
        })
    
    return jsonify({
        "cliente_id": cliente_id,
        "total_contratos": len(resultado),
        "contratos": resultado
    })


@app.route('/api/pedido/validar', methods=['POST'])
def validar_pedido():
    """
    Valida un pedido aplicando la Regla de Oro.
    
    Body JSON esperado:
    {
        "cliente_id": 3,
        "producto_id": 6,
        "cantidad": 1000
    }
    """
    if CONTRATOS is None or PRODUCTOS is None:
        return jsonify({"error": "Datos no cargados"}), 500
    
    # Obtener datos del request
    datos = request.get_json()
    
    if not datos:
        return jsonify({"error": "Se requiere body JSON"}), 400
    
    cliente_id = datos.get('cliente_id')
    producto_id = datos.get('producto_id')
    cantidad = datos.get('cantidad')
    
    # Validar campos requeridos
    if cliente_id is None:
        return jsonify({"error": "Se requiere cliente_id"}), 400
    if producto_id is None:
        return jsonify({"error": "Se requiere producto_id"}), 400
    if cantidad is None:
        return jsonify({"error": "Se requiere cantidad"}), 400
    
    # Ejecutar validación
    resultado = MotorReglas.validar_pedido(
        cliente_id=int(cliente_id),
        producto_id=int(producto_id),
        cantidad_solicitada=int(cantidad),
        contratos_df=CONTRATOS,
        productos_df=PRODUCTOS
    )
    
    return jsonify(resultado)


# ============================================================================
# PUNTO DE ENTRADA
# ============================================================================

if __name__ == '__main__':
    print("")
    print("=" * 60)
    print("  🚀 SmartStock - Control Inteligente de Incentivos")
    print("=" * 60)
    print("")
    print("  Servidor iniciando en: http://localhost:5000")
    print("")
    print("  Endpoints disponibles:")
    print("    GET  /api/health              - Estado del servidor")
    print("    GET  /api/clientes            - Lista de clientes")
    print("    GET  /api/productos           - Lista de productos")
    print("    GET  /api/inventario          - Estado del inventario")
    print("    GET  /api/estadisticas        - Métricas globales")
    print("    GET  /api/contratos/acaparamiento - Contratos problemáticos")
    print("    POST /api/pedido/validar      - Validar un pedido")
    print("")
    print("=" * 60)
    print("")
    
    app.run(host='0.0.0.0', port=5000, debug=True)
