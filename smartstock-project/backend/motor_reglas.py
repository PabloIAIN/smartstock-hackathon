"""
SmartStock - Motor de Reglas de Negocio
=======================================

Este módulo contiene la lógica central de validación de pedidos,
incluyendo la implementación de la "Regla de Oro".

REGLA DE ORO:
"Si tienes tarjetas sin usar (inactivas), te surtimos únicamente 
la cantidad que tienes en uso."
"""


class MotorReglas:
    """
    Motor de reglas que implementa la lógica de validación de pedidos.
    """
    
    @staticmethod
    def calcular_tarjetas_en_uso(contrato):
        """
        Calcula cuántas tarjetas están realmente en uso.
        
        Fórmula: tarjetas_en_uso = tarjetas_actuales - tarjetas_inactivas
        """
        tarjetas_actuales = int(contrato['card_current_amount'])
        tarjetas_inactivas = int(contrato['card_inactive_amount'])
        return tarjetas_actuales - tarjetas_inactivas
    
    @staticmethod
    def calcular_espacio_contrato(contrato):
        """
        Calcula cuántas tarjetas más permite el contrato.
        
        Fórmula: espacio = límite_contrato - tarjetas_actuales
        """
        limite = int(contrato['card_limit_amount'])
        actuales = int(contrato['card_current_amount'])
        return max(0, limite - actuales)
    
    @staticmethod
    def calcular_porcentaje_inactivas(contrato):
        """
        Calcula el porcentaje de tarjetas inactivas.
        """
        current = int(contrato['card_current_amount'])
        if current == 0:
            return 0.0
        inactive = int(contrato['card_inactive_amount'])
        return (inactive / current) * 100
    
    @staticmethod
    def aplicar_regla_oro(contrato):
        """
        Aplica la Regla de Oro y devuelve el máximo autorizable.
        """
        tarjetas_en_uso = MotorReglas.calcular_tarjetas_en_uso(contrato)
        espacio_contrato = MotorReglas.calcular_espacio_contrato(contrato)
        
        maximo_regla_oro = min(tarjetas_en_uso, espacio_contrato)
        
        return max(0, maximo_regla_oro)
    
    @staticmethod
    def validar_pedido(cliente_id, producto_id, cantidad_solicitada, contratos_df, productos_df):
        """
        Valida un pedido aplicando todas las reglas de negocio.
        """
        from datetime import datetime
        
        resultado = {
            "timestamp": datetime.now().isoformat(),
            "cliente_id": int(cliente_id),
            "producto_id": int(producto_id),
            "cantidad_solicitada": int(cantidad_solicitada),
            "cantidad_aprobada": 0,
            "estado": None,
            "mensaje": "",
            "detalles": {}
        }
        
        # PASO 1: Buscar el contrato
        contrato = contratos_df[
            (contratos_df['client_id'] == cliente_id) & 
            (contratos_df['product_id'] == producto_id)
        ]
        
        if contrato.empty:
            resultado["estado"] = "rechazado_sin_contrato"
            resultado["mensaje"] = f"No existe contrato para cliente {cliente_id} con producto {producto_id}"
            return resultado
        
        contrato = contrato.iloc[0].to_dict()
        
        # PASO 2: Verificar stock
        producto = productos_df[productos_df['id'] == producto_id]
        if producto.empty:
            resultado["estado"] = "rechazado_sin_stock"
            resultado["mensaje"] = "Producto no encontrado en inventario"
            return resultado
        
        producto = producto.iloc[0].to_dict()
        stock_disponible = int(producto['stock_current'])
        
        # PASO 3: Calcular valores de la Regla de Oro
        tarjetas_en_uso = MotorReglas.calcular_tarjetas_en_uso(contrato)
        espacio_contrato = MotorReglas.calcular_espacio_contrato(contrato)
        maximo_regla_oro = MotorReglas.aplicar_regla_oro(contrato)
        porcentaje_inactivas = MotorReglas.calcular_porcentaje_inactivas(contrato)
        
        # Guardar detalles (convertir todo a int nativo)
        resultado["detalles"] = {
            "contrato": {
                "limite": int(contrato['card_limit_amount']),
                "actuales": int(contrato['card_current_amount']),
                "inactivas": int(contrato['card_inactive_amount']),
                "en_uso": int(tarjetas_en_uso),
                "espacio_disponible": int(espacio_contrato),
                "porcentaje_inactivas": round(float(porcentaje_inactivas), 2)
            },
            "inventario": {
                "stock_actual": int(producto['stock_current']),
                "stock_alerta": int(producto['stock_alert'])
            },
            "regla_oro": {
                "maximo_autorizable": int(maximo_regla_oro)
            }
        }
        
        # PASO 4: Determinar cantidad aprobada
        limite_final = min(maximo_regla_oro, stock_disponible)
        
        if cantidad_solicitada <= 0:
            resultado["estado"] = "rechazado"
            resultado["mensaje"] = "La cantidad solicitada debe ser mayor a cero"
            
        elif stock_disponible <= 0:
            resultado["estado"] = "rechazado_sin_stock"
            resultado["mensaje"] = "No hay stock disponible para este producto"
            
        elif cantidad_solicitada <= limite_final:
            resultado["estado"] = "aprobado"
            resultado["cantidad_aprobada"] = int(cantidad_solicitada)
            resultado["mensaje"] = "¡Pedido aprobado exitosamente!"
            
        elif limite_final > 0:
            resultado["estado"] = "aprobado_parcial"
            resultado["cantidad_aprobada"] = int(limite_final)
            
            if cantidad_solicitada > maximo_regla_oro:
                resultado["mensaje"] = (
                    f"Pedido ajustado por Regla de Oro. "
                    f"Tienes {int(contrato['card_inactive_amount']):,} tarjetas sin usar "
                    f"({porcentaje_inactivas:.1f}%). "
                    f"Máximo autorizable: {maximo_regla_oro:,}"
                )
            else:
                resultado["mensaje"] = f"Stock insuficiente. Disponible: {stock_disponible:,}"
        else:
            resultado["estado"] = "rechazado_regla_oro"
            resultado["mensaje"] = (
                f"Pedido rechazado por Regla de Oro. "
                f"Tienes {int(contrato['card_inactive_amount']):,} tarjetas sin usar "
                f"({porcentaje_inactivas:.1f}%). "
                f"Primero debes activar las tarjetas existentes."
            )
        
        return resultado


class AnalizadorInventario:
    """
    Analiza el estado del inventario y genera alertas.
    """
    
    @staticmethod
    def clasificar_nivel_alerta(stock_actual, stock_alerta):
        """
        Clasifica un producto según su nivel de stock.
        """
        stock_actual = int(stock_actual)
        stock_alerta = int(stock_alerta)
        
        if stock_alerta == 0:
            return "optimo"
        
        ratio = stock_actual / stock_alerta
        
        if ratio <= 0.5:
            return "critico"
        elif ratio <= 1.0:
            return "bajo"
        elif ratio <= 2.0:
            return "normal"
        else:
            return "optimo"
    
    @staticmethod
    def generar_reporte(productos_df):
        """
        Genera un reporte completo del estado del inventario.
        """
        from datetime import datetime
        
        reporte = {
            "timestamp": datetime.now().isoformat(),
            "resumen": {
                "total_productos": int(len(productos_df)),
                "criticos": 0,
                "bajos": 0,
                "normales": 0,
                "optimos": 0
            },
            "productos": [],
            "alertas": []
        }
        
        for _, producto in productos_df.iterrows():
            stock_current = int(producto['stock_current'])
            stock_alert = int(producto['stock_alert'])
            
            nivel = AnalizadorInventario.clasificar_nivel_alerta(stock_current, stock_alert)
            
            info = {
                "id": int(producto['id']),
                "nombre": str(producto['name']),
                "stock_actual": stock_current,
                "stock_alerta": stock_alert,
                "nivel": nivel
            }
            
            reporte["productos"].append(info)
            
            if nivel == "critico":
                reporte["resumen"]["criticos"] += 1
                reporte["alertas"].append({
                    "tipo": "CRITICO",
                    "producto": str(producto['name']),
                    "mensaje": f"Stock crítico: {stock_current:,} unidades"
                })
            elif nivel == "bajo":
                reporte["resumen"]["bajos"] += 1
                reporte["alertas"].append({
                    "tipo": "BAJO",
                    "producto": str(producto['name']),
                    "mensaje": f"Stock bajo: {stock_current:,} unidades"
                })
            elif nivel == "normal":
                reporte["resumen"]["normales"] += 1
            else:
                reporte["resumen"]["optimos"] += 1
        
        return reporte


class AnalizadorContratos:
    """
    Analiza los contratos para detectar problemas de acaparamiento.
    """
    
    @staticmethod
    def detectar_acaparamiento(contratos_df, clientes_df, umbral=50):
        """
        Detecta contratos con alto porcentaje de tarjetas inactivas.
        """
        problemas = []
        
        for _, contrato in contratos_df.iterrows():
            porcentaje = MotorReglas.calcular_porcentaje_inactivas(contrato)
            
            if porcentaje > umbral:
                cliente = clientes_df[clientes_df['id'] == int(contrato['client_id'])]
                nombre = str(cliente.iloc[0]['name']) if not cliente.empty else 'Desconocido'
                
                card_current = int(contrato['card_current_amount'])
                card_inactive = int(contrato['card_inactive_amount'])
                
                problemas.append({
                    "contrato_id": int(contrato['id']),
                    "cliente_id": int(contrato['client_id']),
                    "cliente_nombre": nombre,
                    "producto_id": int(contrato['product_id']),
                    "tarjetas_totales": card_current,
                    "tarjetas_inactivas": card_inactive,
                    "tarjetas_en_uso": card_current - card_inactive,
                    "porcentaje_inactivas": round(float(porcentaje), 2),
                    "maximo_pedido": int(MotorReglas.aplicar_regla_oro(contrato))
                })
        
        # Ordenar por gravedad
        problemas.sort(key=lambda x: x['porcentaje_inactivas'], reverse=True)
        
        return problemas
    
    @staticmethod
    def estadisticas_globales(contratos_df):
        """
        Genera estadísticas globales sobre el uso de tarjetas.
        """
        total_tarjetas = int(contratos_df['card_current_amount'].sum())
        total_inactivas = int(contratos_df['card_inactive_amount'].sum())
        total_en_uso = total_tarjetas - total_inactivas
        
        # Contar contratos problemáticos
        problematicos = 0
        for _, c in contratos_df.iterrows():
            current = int(c['card_current_amount'])
            inactive = int(c['card_inactive_amount'])
            if current > 0:
                if (inactive / current) > 0.5:
                    problematicos += 1
        
        return {
            "total_tarjetas": total_tarjetas,
            "total_en_uso": total_en_uso,
            "total_inactivas": total_inactivas,
            "porcentaje_uso": round((total_en_uso / total_tarjetas) * 100, 2) if total_tarjetas > 0 else 0,
            "porcentaje_inactivas": round((total_inactivas / total_tarjetas) * 100, 2) if total_tarjetas > 0 else 0,
            "desperdicio_estimado_mxn": total_inactivas * 50,
            "total_contratos": int(len(contratos_df)),
            "contratos_problematicos": problematicos
        }
