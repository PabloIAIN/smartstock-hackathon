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
        
        Args:
            contrato: Diccionario con datos del contrato
            
        Returns:
            int: Número de tarjetas en uso
        """
        tarjetas_actuales = contrato['card_current_amount']
        tarjetas_inactivas = contrato['card_inactive_amount']
        return tarjetas_actuales - tarjetas_inactivas
    
    @staticmethod
    def calcular_espacio_contrato(contrato):
        """
        Calcula cuántas tarjetas más permite el contrato.
        
        Fórmula: espacio = límite_contrato - tarjetas_actuales
        
        Args:
            contrato: Diccionario con datos del contrato
            
        Returns:
            int: Espacio disponible en el contrato
        """
        limite = contrato['card_limit_amount']
        actuales = contrato['card_current_amount']
        return max(0, limite - actuales)
    
    @staticmethod
    def calcular_porcentaje_inactivas(contrato):
        """
        Calcula el porcentaje de tarjetas inactivas.
        
        Útil para identificar clientes con acaparamiento.
        
        Args:
            contrato: Diccionario con datos del contrato
            
        Returns:
            float: Porcentaje de tarjetas inactivas
        """
        if contrato['card_current_amount'] == 0:
            return 0
        return (contrato['card_inactive_amount'] / contrato['card_current_amount']) * 100
    
    @staticmethod
    def aplicar_regla_oro(contrato):
        """
        Aplica la Regla de Oro y devuelve el máximo autorizable.
        
        La Regla de Oro limita los pedidos a la cantidad de tarjetas
        que el cliente tiene actualmente en uso.
        
        Args:
            contrato: Diccionario con datos del contrato
            
        Returns:
            int: Máximo de tarjetas que puede solicitar
        """
        tarjetas_en_uso = MotorReglas.calcular_tarjetas_en_uso(contrato)
        espacio_contrato = MotorReglas.calcular_espacio_contrato(contrato)
        
        # El máximo es el MENOR entre las tarjetas en uso y el espacio en contrato
        maximo_regla_oro = min(tarjetas_en_uso, espacio_contrato)
        
        return max(0, maximo_regla_oro)  # Nunca negativo
    
    @staticmethod
    def validar_pedido(cliente_id, producto_id, cantidad_solicitada, contratos_df, productos_df):
        """
        Valida un pedido aplicando todas las reglas de negocio.
        
        Pasos de validación:
        1. Verificar que existe el contrato cliente-producto
        2. Verificar stock disponible
        3. Aplicar Regla de Oro
        4. Calcular cantidad autorizable
        
        Args:
            cliente_id: ID del cliente
            producto_id: ID del producto
            cantidad_solicitada: Cantidad de tarjetas solicitadas
            contratos_df: DataFrame de contratos
            productos_df: DataFrame de productos
            
        Returns:
            dict: Resultado de la validación con detalles completos
        """
        from datetime import datetime
        
        # Preparar respuesta base
        resultado = {
            "timestamp": datetime.now().isoformat(),
            "cliente_id": cliente_id,
            "producto_id": producto_id,
            "cantidad_solicitada": cantidad_solicitada,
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
        stock_disponible = producto['stock_current']
        
        # PASO 3: Calcular valores de la Regla de Oro
        tarjetas_en_uso = MotorReglas.calcular_tarjetas_en_uso(contrato)
        espacio_contrato = MotorReglas.calcular_espacio_contrato(contrato)
        maximo_regla_oro = MotorReglas.aplicar_regla_oro(contrato)
        porcentaje_inactivas = MotorReglas.calcular_porcentaje_inactivas(contrato)
        
        # Guardar detalles para transparencia
        resultado["detalles"] = {
            "contrato": {
                "limite": contrato['card_limit_amount'],
                "actuales": contrato['card_current_amount'],
                "inactivas": contrato['card_inactive_amount'],
                "en_uso": tarjetas_en_uso,
                "espacio_disponible": espacio_contrato,
                "porcentaje_inactivas": round(porcentaje_inactivas, 2)
            },
            "inventario": {
                "stock_actual": stock_disponible,
                "stock_alerta": producto['stock_alert']
            },
            "regla_oro": {
                "maximo_autorizable": maximo_regla_oro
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
            # ✅ Pedido completamente aprobado
            resultado["estado"] = "aprobado"
            resultado["cantidad_aprobada"] = cantidad_solicitada
            resultado["mensaje"] = "¡Pedido aprobado exitosamente!"
            
        elif limite_final > 0:
            # ⚠️ Pedido parcialmente aprobado
            resultado["estado"] = "aprobado_parcial"
            resultado["cantidad_aprobada"] = limite_final
            
            if cantidad_solicitada > maximo_regla_oro:
                resultado["mensaje"] = (
                    f"Pedido ajustado por Regla de Oro. "
                    f"Tienes {contrato['card_inactive_amount']:,} tarjetas sin usar "
                    f"({porcentaje_inactivas:.1f}%). "
                    f"Máximo autorizable: {maximo_regla_oro:,}"
                )
            else:
                resultado["mensaje"] = f"Stock insuficiente. Disponible: {stock_disponible:,}"
        else:
            # ❌ Pedido rechazado
            resultado["estado"] = "rechazado_regla_oro"
            resultado["mensaje"] = (
                f"Pedido rechazado por Regla de Oro. "
                f"Tienes {contrato['card_inactive_amount']:,} tarjetas sin usar "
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
        
        Niveles:
        - CRÍTICO: stock <= 50% del mínimo
        - BAJO: stock <= 100% del mínimo  
        - NORMAL: stock <= 200% del mínimo
        - ÓPTIMO: stock > 200% del mínimo
        
        Args:
            stock_actual: Stock actual del producto
            stock_alerta: Nivel de alerta configurado
            
        Returns:
            str: Nivel de alerta
        """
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
        
        Args:
            productos_df: DataFrame de productos
            
        Returns:
            dict: Reporte con resumen y detalles por producto
        """
        from datetime import datetime
        
        reporte = {
            "timestamp": datetime.now().isoformat(),
            "resumen": {
                "total_productos": len(productos_df),
                "criticos": 0,
                "bajos": 0,
                "normales": 0,
                "optimos": 0
            },
            "productos": [],
            "alertas": []
        }
        
        for _, producto in productos_df.iterrows():
            nivel = AnalizadorInventario.clasificar_nivel_alerta(
                producto['stock_current'], 
                producto['stock_alert']
            )
            
            info = {
                "id": int(producto['id']),
                "nombre": producto['name'],
                "stock_actual": int(producto['stock_current']),
                "stock_alerta": int(producto['stock_alert']),
                "nivel": nivel
            }
            
            reporte["productos"].append(info)
            
            # Contar por nivel
            if nivel == "critico":
                reporte["resumen"]["criticos"] += 1
                reporte["alertas"].append({
                    "tipo": "CRITICO",
                    "producto": producto['name'],
                    "mensaje": f"Stock crítico: {producto['stock_current']:,} unidades"
                })
            elif nivel == "bajo":
                reporte["resumen"]["bajos"] += 1
                reporte["alertas"].append({
                    "tipo": "BAJO",
                    "producto": producto['name'],
                    "mensaje": f"Stock bajo: {producto['stock_current']:,} unidades"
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
        
        Args:
            contratos_df: DataFrame de contratos
            clientes_df: DataFrame de clientes
            umbral: Porcentaje mínimo de inactividad para considerar problemático
            
        Returns:
            list: Lista de contratos problemáticos
        """
        problemas = []
        
        for _, contrato in contratos_df.iterrows():
            porcentaje = MotorReglas.calcular_porcentaje_inactivas(contrato)
            
            if porcentaje > umbral:
                cliente = clientes_df[clientes_df['id'] == contrato['client_id']]
                nombre = cliente.iloc[0]['name'] if not cliente.empty else 'Desconocido'
                
                problemas.append({
                    "contrato_id": int(contrato['id']),
                    "cliente_id": int(contrato['client_id']),
                    "cliente_nombre": nombre,
                    "producto_id": int(contrato['product_id']),
                    "tarjetas_totales": int(contrato['card_current_amount']),
                    "tarjetas_inactivas": int(contrato['card_inactive_amount']),
                    "tarjetas_en_uso": int(contrato['card_current_amount'] - contrato['card_inactive_amount']),
                    "porcentaje_inactivas": round(porcentaje, 2),
                    "maximo_pedido": MotorReglas.aplicar_regla_oro(contrato)
                })
        
        # Ordenar por gravedad
        problemas.sort(key=lambda x: x['porcentaje_inactivas'], reverse=True)
        
        return problemas
    
    @staticmethod
    def estadisticas_globales(contratos_df):
        """
        Genera estadísticas globales sobre el uso de tarjetas.
        
        Args:
            contratos_df: DataFrame de contratos
            
        Returns:
            dict: Estadísticas agregadas
        """
        total_tarjetas = contratos_df['card_current_amount'].sum()
        total_inactivas = contratos_df['card_inactive_amount'].sum()
        total_en_uso = total_tarjetas - total_inactivas
        
        # Contar contratos problemáticos
        problematicos = 0
        for _, c in contratos_df.iterrows():
            if c['card_current_amount'] > 0:
                if (c['card_inactive_amount'] / c['card_current_amount']) > 0.5:
                    problematicos += 1
        
        return {
            "total_tarjetas": int(total_tarjetas),
            "total_en_uso": int(total_en_uso),
            "total_inactivas": int(total_inactivas),
            "porcentaje_uso": round((total_en_uso / total_tarjetas) * 100, 2) if total_tarjetas > 0 else 0,
            "porcentaje_inactivas": round((total_inactivas / total_tarjetas) * 100, 2) if total_tarjetas > 0 else 0,
            "desperdicio_estimado_mxn": int(total_inactivas * 50),
            "total_contratos": len(contratos_df),
            "contratos_problematicos": problematicos
        }
