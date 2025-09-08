# ChatEditor 🚀

**Renovador de Espacios Google Chat** - Aplicación web para renovar espacios de Google Chat creando nuevos espacios limpios (sin historial) manteniendo la configuración y migrando selectivamente los miembros actuales.

## ✨ Características

- **🔐 Autenticación segura** con Google OAuth2
- **📋 Lista completa** de espacios de Google Chat
- **✅ Selección múltiple** de espacios a renovar
- **👥 Migración selectiva** de miembros
- **🧹 Espacios completamente limpios** (sin historial de mensajes)
- **📊 Seguimiento en tiempo real** del progreso
- **🛡️ Operación segura** con confirmaciones

## 🎯 Problema que Resuelve

Cuando los monitores de tu empresa cambian, los espacios de Google Chat mantienen conversaciones antiguas que los nuevos monitores no necesitan ver. Esta aplicación permite:

1. **Crear espacios nuevos** con la misma configuración
2. **Migrar solo los miembros actuales** (excluyendo monitores antiguos)
3. **Eliminar espacios antiguos** automáticamente
4. **Resultado**: Espacios renovados sin historial previo

## 🚀 Instalación Rápida

### 1. Clonar y configurar
```bash
git clone <repo-url>
cd ChatEditor
cp .env.example .env
```

### 2. Configurar Google Cloud Console

1. Ve a [Google Cloud Console](https://console.cloud.google.com/)
2. Crea un proyecto nuevo o selecciona uno existente
3. Habilita la **Google Chat API**
4. Ve a **Credenciales** → **Crear credenciales** → **ID de cliente OAuth 2.0**
5. Selecciona **Aplicación web**
6. En **URIs de redirección autorizados** añade:
   ```
   http://localhost:5000/api/auth/callback
   ```
7. Copia el **Client ID** y **Client Secret**

### 3. Configurar variables de entorno

Edita el archivo `.env`:
```env
GOOGLE_CLIENT_ID=tu_client_id_aqui.apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=tu_client_secret_aqui
FLASK_SECRET_KEY=una_clave_muy_segura_aqui
```

### 4. Instalar dependencias
```bash
pip install -r requirements.txt
```

### 5. Ejecutar la aplicación
```bash
python server.py
```

Abre tu navegador en: `http://localhost:5000`

## 🖥️ Uso de la Aplicación

### Paso 1: Autenticación
- Haz clic en **"Conectar con Google"**
- Autoriza los permisos necesarios
- La aplicación cargará automáticamente tus espacios

### Paso 2: Seleccionar Espacios
- Marca los espacios que deseas renovar
- Ve el número de miembros en cada espacio
- Configura filtros de miembros si es necesario

### Paso 3: Configurar Filtros
- **Excluir miembros inactivos**: Omite usuarios que no han participado recientemente
- **Solo monitores actuales**: Incluye únicamente los monitores designados

### Paso 4: Ejecutar Renovación
- Haz clic en **"Renovar Espacios Seleccionados"**
- Confirma la operación (⚠️ no se puede deshacer)
- Observa el progreso en tiempo real

## 📁 Estructura del Proyecto

```
ChatEditor/
├── index.html              # Interfaz web principal
├── app.js                  # JavaScript frontend
├── server.py               # Servidor Flask backend
├── google_chat_client.py   # Cliente de Google Chat API
├── config.py               # Configuración de la aplicación
├── requirements.txt        # Dependencias Python
├── .env.example           # Plantilla de variables de entorno
└── README.md              # Este archivo
```

## 🔧 Configuración Avanzada

### Variables de Entorno Adicionales

```env
# Configuración del servidor
HOST=0.0.0.0
PORT=5000
BASE_URL=http://localhost:5000

# Configuración de logging
LOG_LEVEL=INFO

# Configuración de trabajos
JOB_TIMEOUT_MINUTES=30
MAX_CONCURRENT_JOBS=5
```

### Desarrollo

Para desarrollo con hot-reload:
```bash
FLASK_ENV=development python server.py
```

## 🔒 Permisos Requeridos

La aplicación requiere los siguientes permisos de Google:

- **`chat.spaces`**: Leer, crear y eliminar espacios
- **`chat.memberships`**: Gestionar miembros de espacios
- **`chat.messages`**: Acceso a mensajes (para funcionalidades futuras)

## ⚠️ Consideraciones Importantes

1. **Operación irreversible**: Los espacios eliminados no se pueden recuperar
2. **Límites de API**: Google Chat tiene límites de creación (35 espacios/minuto)
3. **Permisos**: Necesitas ser administrador de los espacios que deseas renovar
4. **Miembros externos**: Los espacios que permiten invitados externos tienen limitaciones especiales

## 🐛 Solución de Problemas

### Error: "Not authenticated"
- Verifica que las credenciales de Google estén correctamente configuradas
- Asegúrate de que la URI de redirección coincida exactamente

### Error: "Insufficient permissions"
- Confirma que seas administrador de los espacios que intentas renovar
- Verifica que la API de Google Chat esté habilitada

### Error: "Rate limit exceeded"
- Google Chat limita la creación de espacios a 35 por minuto
- La aplicación manejará automáticamente estos límites

## 📝 Registro de Cambios

### v1.0.0 (2025-01-XX)
- ✨ Primera versión funcional
- 🔐 Autenticación OAuth2 con Google
- 📋 Listado de espacios con detalles
- 🔄 Renovación completa de espacios
- 👥 Migración selectiva de miembros
- 📊 Seguimiento en tiempo real

## 🤝 Contribuir

1. Fork el proyecto
2. Crea una rama para tu funcionalidad (`git checkout -b feature/AmazingFeature`)
3. Commit tus cambios (`git commit -m 'Add some AmazingFeature'`)
4. Push a la rama (`git push origin feature/AmazingFeature`)
5. Abre un Pull Request

## 📄 Licencia

Este proyecto está bajo la Licencia MIT. Ve el archivo `LICENSE` para más detalles.

## 🆘 Soporte

¿Tienes problemas? ¿Sugerencias?

- 📧 Email: soporte@tu-empresa.com
- 🐛 Issues: [GitHub Issues](link-to-issues)
- 📖 Documentación: Este README

---

**⚡ ¡Hecho con ❤️ para mantener tus espacios de Google Chat siempre actualizados!**