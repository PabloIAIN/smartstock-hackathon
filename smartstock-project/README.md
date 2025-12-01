# 📦 SmartStock - Control Inteligente de Incentivos Corporativos

> **Hackathon 2024** - Sistema de validación automática de pedidos con Regla de Oro

## 🎯 ¿Qué es este proyecto?

SmartStock es un sistema que resuelve el problema de gestión de tarjetas de incentivos corporativos. Conecta tres fuentes de datos (contratos, uso real, inventario) para validar pedidos automáticamente en menos de 5 segundos.

### El Problema que Resolvemos

1. **Acaparamiento**: Clientes con miles de tarjetas sin usar pidiendo más
2. **Desabasto**: No hay visibilidad del inventario hasta que es muy tarde
3. **Validación Manual**: Roberto tarda 2-4 horas validando cada pedido

### La Solución

- ✅ Motor de validación automática con "Regla de Oro"
- ✅ Dashboard en tiempo real con KPIs
- ✅ Sistema de alertas de inventario multinivel
- ✅ Respuesta instantánea al cliente con explicación clara

---

## 📁 Estructura del Proyecto

```
smartstock-project/
├── README.md              ← Este archivo
├── backend/
│   ├── app.py             ← Servidor Flask (API REST)
│   ├── motor_reglas.py    ← Lógica de la Regla de Oro
│   └── requirements.txt   ← Dependencias de Python
├── frontend/
│   └── index.html         ← Dashboard interactivo (React)
├── data/
│   ├── tabla_clientes.csv
│   ├── contratos_clientes.csv
│   └── productos.csv
└── docs/
    ├── documento_tecnico.docx
    └── descripcion_proyecto.docx
```

---

## 🚀 Cómo Empezar

### Requisitos Previos

- Python 3.8 o superior
- pip (gestor de paquetes de Python)
- Un navegador web moderno
- Git (para control de versiones)

### Instalación

1. **Clonar el repositorio**
   ```bash
   git clone https://github.com/[tu-usuario]/smartstock-project.git
   cd smartstock-project
   ```

2. **Instalar dependencias de Python**
   ```bash
   cd backend
   pip install -r requirements.txt
   ```

3. **Ejecutar el servidor backend**
   ```bash
   python app.py
   ```
   El servidor estará en: `http://localhost:5000`

4. **Abrir el frontend**
   - Simplemente abre `frontend/index.html` en tu navegador
   - O usa Live Server en VS Code

---

## 🔧 División del Trabajo por Roles

### 👨‍💻 Desarrollador Backend (Python)
**Archivos a trabajar:** `backend/`

Tareas:
- [ ] Revisar y entender `motor_reglas.py`
- [ ] Completar endpoints en `app.py`
- [ ] Agregar validaciones adicionales
- [ ] Implementar conexión a base de datos (opcional)

### 🎨 Desarrollador Frontend (React/HTML)
**Archivos a trabajar:** `frontend/`

Tareas:
- [ ] Mejorar diseño del dashboard
- [ ] Conectar frontend con API del backend
- [ ] Agregar animaciones y feedback visual
- [ ] Hacer responsive para móviles

### 📊 Analista de Datos / QA
**Archivos a trabajar:** `data/`

Tareas:
- [ ] Validar integridad de los datos CSV
- [ ] Crear casos de prueba
- [ ] Documentar escenarios de validación
- [ ] Preparar datos para demo

### 📝 Documentación y Presentación
**Archivos a trabajar:** `docs/`

Tareas:
- [ ] Completar documento técnico
- [ ] Preparar pitch deck (10 min)
- [ ] Grabar video demo (3 min)
- [ ] Ensayar presentación

---

## 📡 Endpoints de la API

| Método | Endpoint | Descripción |
|--------|----------|-------------|
| GET | `/api/health` | Verificar que el servidor está activo |
| POST | `/api/pedido/validar` | Validar un pedido nuevo |
| GET | `/api/inventario` | Obtener estado del inventario |
| GET | `/api/contratos/acaparamiento` | Listar contratos problemáticos |
| GET | `/api/estadisticas` | Obtener métricas globales |
| GET | `/api/clientes` | Listar todos los clientes |
| GET | `/api/productos` | Listar todos los productos |

### Ejemplo: Validar un Pedido

```bash
curl -X POST http://localhost:5000/api/pedido/validar \
  -H "Content-Type: application/json" \
  -d '{"cliente_id": 3, "producto_id": 6, "cantidad": 1000}'
```

---

## 🧠 La Regla de Oro (Explicación Simple)

```
Si tienes tarjetas sin usar → Solo puedes pedir la cantidad que SÍ estás usando

Ejemplo:
- Cliente tiene 1,000 tarjetas
- 800 están sin usar (guardadas en cajón)
- 200 están en uso (activas)
- Máximo que puede pedir = 200 nuevas tarjetas
```

**Fórmula:**
```
tarjetas_en_uso = tarjetas_actuales - tarjetas_inactivas
maximo_autorizable = MIN(tarjetas_en_uso, espacio_en_contrato, stock_disponible)
```

---

## 📈 Métricas del Análisis de Datos

| Métrica | Valor |
|---------|-------|
| Total de tarjetas emitidas | 2,316,474 |
| Tarjetas activas (en uso) | 1,011,884 (43.7%) |
| Tarjetas inactivas (desperdicio) | 1,304,590 (56.3%) |
| Contratos problemáticos (>50% inactivas) | 57 de 90 |
| Desperdicio estimado | $65,229,500 MXN |

---

## 🤝 Flujo de Trabajo en Equipo

1. **Antes de empezar a trabajar:**
   ```bash
   git pull origin main
   ```

2. **Crear una rama para tu tarea:**
   ```bash
   git checkout -b feature/nombre-de-tu-tarea
   ```

3. **Hacer commits frecuentes:**
   ```bash
   git add .
   git commit -m "Descripción de lo que hiciste"
   ```

4. **Subir tus cambios:**
   ```bash
   git push origin feature/nombre-de-tu-tarea
   ```

5. **Crear Pull Request en GitHub** para que otros revisen

---

## 📞 Contacto y Soporte

- **Discord del Hackathon:** Canal #desafio-control-tarjetas
- **Mentora asignada:** Barbara Saldaña

---

## 📄 Licencia

Proyecto desarrollado para el Hackathon 2024.
