"""
SmartStock - Servidor API REST (Versión Completa)
=================================================
"""

from flask import Flask, jsonify, request
from flask_cors import CORS
import pandas as pd
import os
from datetime import datetime

from motor_reglas import MotorReglas, AnalizadorInventario, AnalizadorContratos

app = Flask(__name__)
CORS(app)

# ============================================================================
# ALMACENAMIENTO EN MEMORIA (para el hackathon)
# ============================================================================

HISTORIAL_PEDIDOS = []  # Lista para guardar pedidos

# ============================================================================
# CARGA DE DATOS
# ============================================================================

def cargar_datos():
    base_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    data_path = os.path.join(base_path, 'data')
    
    try:
        clientes = pd.read_csv(os.path.join(data_path, 'tabla_clientes.csv'))
        contratos = pd.read_csv(os.path.join(data_path, 'contratos_clientes.csv'))
        productos = pd.read_csv(os.path.join(data_path, 'productos.csv'))
        
        print(f"✅ Datos cargados: {len(clientes)} clientes, {len(contratos)} contratos, {len(productos)} productos")
        return clientes, contratos, productos
    except Exception as e:
        print(f"❌ Error: {e}")
        return None, None, None

CLIENTES, CONTRATOS, PRODUCTOS = cargar_datos()

# ============================================================================
# ENDPOINTS
# ============================================================================

@app.route('/')
def home():
    return jsonify({
        "nombre": "SmartStock API",
        "version": "2.0.0",
        "estado": "activo"
    })


@app.route('/api/health')
def health():
    return jsonify({
        "status": "ok",
        "mensaje": "Servidor funcionando",
        "datos_cargados": CLIENTES is not None
    })


@app.route('/api/clientes')
def listar_clientes():
    if CLIENTES is None:
        return jsonify({"error": "Datos no cargados"}), 500
    
    return jsonify({
        "total": len(CLIENTES),
        "clientes": CLIENTES.to_dict(orient='records')
    })


@app.route('/api/productos')
def listar_productos():
    if PRODUCTOS is None:
        return jsonify({"error": "Datos no cargados"}), 500
    
    return jsonify({
        "total": len(PRODUCTOS),
        "productos": PRODUCTOS.to_dict(orient='records')
    })


@app.route('/api/inventario')
def obtener_inventario():
    if PRODUCTOS is None:
        return jsonify({"error": "Datos no cargados"}), 500
    
    return jsonify(AnalizadorInventario.generar_reporte(PRODUCTOS))


@app.route('/api/estadisticas')
def obtener_estadisticas():
    if CONTRATOS is None:
        return jsonify({"error": "Datos no cargados"}), 500
    
    stats = AnalizadorContratos.estadisticas_globales(CONTRATOS)
    stats["pedidos_hoy"] = len([p for p in HISTORIAL_PEDIDOS 
                                if p["fecha"].startswith(datetime.now().strftime("%Y-%m-%d"))])
    stats["pedidos_aprobados"] = len([p for p in HISTORIAL_PEDIDOS if p["estado"] == "aprobado"])
    return jsonify(stats)


@app.route('/api/contratos/acaparamiento')
def detectar_acaparamiento():
    if CONTRATOS is None or CLIENTES is None:
        return jsonify({"error": "Datos no cargados"}), 500
    
    umbral = request.args.get('umbral', 50, type=int)
    problemas = AnalizadorContratos.detectar_acaparamiento(CONTRATOS, CLIENTES, umbral)
    
    return jsonify({
        "umbral_porcentaje": umbral,
        "total_problematicos": len(problemas),
        "contratos": problemas
    })


@app.route('/api/contratos')
def listar_contratos():
    """Lista todos los contratos con información completa."""
    if CONTRATOS is None or CLIENTES is None or PRODUCTOS is None:
        return jsonify({"error": "Datos no cargados"}), 500
    
    resultado = []
    for _, contrato in CONTRATOS.iterrows():
        cliente = CLIENTES[CLIENTES['id'] == int(contrato['client_id'])]
        producto = PRODUCTOS[PRODUCTOS['id'] == int(contrato['product_id'])]
        
        nombre_cliente = str(cliente.iloc[0]['name']) if not cliente.empty else 'Desconocido'
        nombre_producto = str(producto.iloc[0]['name']) if not producto.empty else 'Desconocido'
        
        card_current = int(contrato['card_current_amount'])
        card_inactive = int(contrato['card_inactive_amount'])
        card_limit = int(contrato['card_limit_amount'])
        
        porcentaje = (card_inactive / card_current * 100) if card_current > 0 else 0
        
        resultado.append({
            "id": int(contrato['id']),
            "cliente_id": int(contrato['client_id']),
            "cliente_nombre": nombre_cliente,
            "producto_id": int(contrato['product_id']),
            "producto_nombre": nombre_producto,
            "limite": card_limit,
            "actuales": card_current,
            "inactivas": card_inactive,
            "en_uso": card_current - card_inactive,
            "porcentaje_inactivas": round(porcentaje, 1),
            "maximo_pedido": int(MotorReglas.aplicar_regla_oro(contrato))
        })
    
    # Ordenar por porcentaje de inactivas
    resultado.sort(key=lambda x: x['porcentaje_inactivas'], reverse=True)
    
    return jsonify({
        "total": len(resultado),
        "contratos": resultado
    })


@app.route('/api/cliente/<int:cliente_id>/contratos')
def contratos_cliente(cliente_id):
    if CONTRATOS is None or PRODUCTOS is None:
        return jsonify({"error": "Datos no cargados"}), 500
    
    contratos_cliente = CONTRATOS[CONTRATOS['client_id'] == cliente_id]
    
    if contratos_cliente.empty:
        return jsonify({"error": "Cliente no tiene contratos", "contratos": []}), 200
    
    resultado = []
    for _, contrato in contratos_cliente.iterrows():
        producto = PRODUCTOS[PRODUCTOS['id'] == int(contrato['product_id'])]
        nombre_producto = str(producto.iloc[0]['name']) if not producto.empty else 'Desconocido'
        
        card_current = int(contrato['card_current_amount'])
        card_inactive = int(contrato['card_inactive_amount'])
        
        resultado.append({
            "contrato_id": int(contrato['id']),
            "producto_id": int(contrato['product_id']),
            "producto_nombre": nombre_producto,
            "limite_contrato": int(contrato['card_limit_amount']),
            "tarjetas_actuales": card_current,
            "tarjetas_inactivas": card_inactive,
            "tarjetas_en_uso": card_current - card_inactive,
            "porcentaje_inactivas": round((card_inactive / card_current * 100) if card_current > 0 else 0, 2),
            "maximo_pedido": int(MotorReglas.aplicar_regla_oro(contrato))
        })
    
    return jsonify({
        "cliente_id": cliente_id,
        "total_contratos": len(resultado),
        "contratos": resultado
    })


@app.route('/api/pedido/validar', methods=['POST'])
def validar_pedido():
    if CONTRATOS is None or PRODUCTOS is None:
        return jsonify({"error": "Datos no cargados"}), 500
    
    datos = request.get_json()
    
    if not datos:
        return jsonify({"error": "Se requiere body JSON"}), 400
    
    cliente_id = datos.get('cliente_id')
    producto_id = datos.get('producto_id')
    cantidad = datos.get('cantidad')
    
    if not all([cliente_id, producto_id, cantidad]):
        return jsonify({"error": "Faltan campos requeridos"}), 400
    
    resultado = MotorReglas.validar_pedido(
        cliente_id=int(cliente_id),
        producto_id=int(producto_id),
        cantidad_solicitada=int(cantidad),
        contratos_df=CONTRATOS,
        productos_df=PRODUCTOS
    )
    
    return jsonify(resultado)


@app.route('/api/pedido/confirmar', methods=['POST'])
def confirmar_pedido():
    """Confirma un pedido y lo guarda en el historial."""
    if CONTRATOS is None or PRODUCTOS is None or CLIENTES is None:
        return jsonify({"error": "Datos no cargados"}), 500
    
    datos = request.get_json()
    
    if not datos:
        return jsonify({"error": "Se requiere body JSON"}), 400
    
    cliente_id = datos.get('cliente_id')
    producto_id = datos.get('producto_id')
    cantidad = datos.get('cantidad')
    
    if not all([cliente_id, producto_id, cantidad]):
        return jsonify({"error": "Faltan campos requeridos"}), 400
    
    # Primero validar
    resultado = MotorReglas.validar_pedido(
        cliente_id=int(cliente_id),
        producto_id=int(producto_id),
        cantidad_solicitada=int(cantidad),
        contratos_df=CONTRATOS,
        productos_df=PRODUCTOS
    )
    
    # Si está aprobado o parcialmente aprobado, guardar en historial
    if resultado['estado'] in ['aprobado', 'aprobado_parcial'] and resultado['cantidad_aprobada'] > 0:
        cliente = CLIENTES[CLIENTES['id'] == int(cliente_id)]
        producto = PRODUCTOS[PRODUCTOS['id'] == int(producto_id)]
        
        pedido = {
            "id": len(HISTORIAL_PEDIDOS) + 1,
            "fecha": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "cliente_id": int(cliente_id),
            "cliente_nombre": str(cliente.iloc[0]['name']) if not cliente.empty else 'Desconocido',
            "producto_id": int(producto_id),
            "producto_nombre": str(producto.iloc[0]['name']) if not producto.empty else 'Desconocido',
            "cantidad_solicitada": int(cantidad),
            "cantidad_aprobada": resultado['cantidad_aprobada'],
            "estado": resultado['estado'],
            "mensaje": resultado['mensaje'],
            "tracking": f"SS-{datetime.now().strftime('%Y%m%d')}-{len(HISTORIAL_PEDIDOS) + 1:04d}"
        }
        
        HISTORIAL_PEDIDOS.append(pedido)
        
        return jsonify({
            "success": True,
            "mensaje": "Pedido confirmado exitosamente",
            "pedido": pedido
        })
    else:
        return jsonify({
            "success": False,
            "mensaje": resultado['mensaje'],
            "resultado": resultado
        })


@app.route('/api/pedidos/historial')
def historial_pedidos():
    """Obtiene el historial de pedidos."""
    return jsonify({
        "total": len(HISTORIAL_PEDIDOS),
        "pedidos": list(reversed(HISTORIAL_PEDIDOS))  # Más recientes primero
    })


@app.route('/api/pedidos/historial/<int:pedido_id>')
def detalle_pedido(pedido_id):
    """Obtiene el detalle de un pedido específico."""
    pedido = next((p for p in HISTORIAL_PEDIDOS if p['id'] == pedido_id), None)
    
    if pedido:
        return jsonify(pedido)
    else:
        return jsonify({"error": "Pedido no encontrado"}), 404


# ============================================================================
# MAIN
# ============================================================================

if __name__ == '__main__':
    print("")
    print("=" * 50)
    print("  🚀 SmartStock API v2.0")
    print("=" * 50)
    print("  http://localhost:5000")
    print("=" * 50)
    print("")
    
    app.run(host='0.0.0.0', port=5000, debug=True)
