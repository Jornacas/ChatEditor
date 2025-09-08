# ChatEditor - Renovador de Espacios Google Chat

## Descripción
ChatEditor es una aplicación web que permite gestionar espacios de Google Chat con dos funcionalidades principales:
1. **Renovar espacios completos**: Crear espacios nuevos y limpios (sin historial) manteniendo configuración y **conservando TODOS los miembros originales por defecto**
2. **Limpiar mensajes por fecha**: Eliminar mensajes anteriores a una fecha específica manteniendo el espacio y sus miembros

## Funcionalidades

### 🔄 Renovación Completa de Espacios
- **Por defecto**: Se conservan TODOS los miembros del espacio original
- **Filtros opcionales**:
  - Excluir miembros inactivos (que no tienen estado 'JOINED')
  - Solo conservar administradores/monitores (con rol 'ROLE_MANAGER')
- **Proceso**: Crea espacio nuevo → Migra miembros → Elimina espacio original
- **Logs detallados**: Seguimiento completo del proceso
- **Solo espacios grupales**: Se excluyen automáticamente los mensajes directos privados

### 🧹 Limpieza de Mensajes por Fecha
- **Funcionalidad**: Elimina mensajes anteriores a una fecha específica
- **Conserva**: Miembros, configuración del espacio y mensajes posteriores a la fecha
- **Seguridad**: Fecha máxima = hoy (no se pueden eliminar mensajes futuros)
- **Proceso**: Lista mensajes → Filtra por fecha → Elimina selectivamente
- **Solo espacios grupales**: Se excluyen automáticamente los mensajes directos privados

## Configuración

### Variables de Entorno Requeridas (.env)
```
GOOGLE_CLIENT_ID=tu_client_id_aqui
GOOGLE_CLIENT_SECRET=tu_client_secret_aqui
FLASK_SECRET_KEY=tu_clave_secreta_aqui
DEBUG=true
HOST=0.0.0.0
PORT=5000
BASE_URL=http://localhost:5000
LOG_LEVEL=INFO
```

### Permisos de Google Chat API
La aplicación requiere los siguientes scopes de OAuth2:
- `https://www.googleapis.com/auth/chat.spaces` - Leer y crear espacios
- `https://www.googleapis.com/auth/chat.memberships` - Gestionar miembros
- `https://www.googleapis.com/auth/chat.messages` - Acceder a mensajes
- `https://www.googleapis.com/auth/chat.delete` - Eliminar espacios
- `https://www.googleapis.com/auth/chat.admin.spaces` - Administración de espacios
- `https://www.googleapis.com/auth/userinfo.email` - Información del usuario
- `https://www.googleapis.com/auth/userinfo.profile` - Perfil del usuario
- `openid` - Identificación OpenID

## Instalación

1. Instalar dependencias:
```bash
pip install -r requirements.txt
```

2. Configurar variables de entorno en archivo `.env`

3. Ejecutar servidor:
```bash
python server.py
```

## Estructura del Proyecto

```
ChatEditor/
├── templates/
│   └── index.html          # Plantilla principal (única)
├── static/
│   └── app.js              # JavaScript de la aplicación (único)
├── server.py               # Servidor Flask principal
├── google_chat_client.py   # Cliente de Google Chat API
├── config.py               # Configuración de la aplicación
├── requirements.txt        # Dependencias Python
└── README.md              # Documentación del proyecto
```

**Nota**: Se han eliminado los archivos duplicados que causaban conflictos:
- `index.html` en la raíz (redundante)
- `app.js` en la raíz (redundante)

Flask ahora usa correctamente:
- `templates/index.html` para la plantilla principal
- `static/app.js` para el JavaScript
- `render_template()` para servir las páginas
- Sistema estático automático para archivos CSS/JS

## Uso

1. Acceder a `http://localhost:5000`
2. Conectar con cuenta de Google (debe tener permisos de administrador en los espacios)
3. Seleccionar espacios a renovar
4. Configurar filtros de miembros
5. Ejecutar proceso de renovación

## Comandos Útiles

### Desarrollo
- `python server.py` - Iniciar servidor de desarrollo
- `python -m pip install -r requirements.txt` - Instalar dependencias

### Verificación
- Verificar que las variables de entorno están configuradas correctamente
- Confirmar que la cuenta tiene permisos de administrador en Google Chat
- Revisar logs en consola para diagnosticar problemas

## Notas Importantes

- **Operación Irreversible**: La eliminación de espacios antiguos es permanente
- **Permisos Requeridos**: Se necesitan permisos de administrador para eliminar espacios
- **Autenticación**: Si cambian los permisos/scopes, es necesario reautorizar la aplicación
- **Performance**: Con muchos espacios, la carga inicial puede ser lenta

## Solución de Problemas

### Error "Scope has changed"
1. Ir a https://myaccount.google.com/permissions
2. Revocar permisos de la aplicación ChatEditor
3. Volver a autenticar con los nuevos permisos

### Error "invalid_grant"
1. Verificar que las credenciales en `.env` sean correctas
2. Comprobar que el redirect URI esté configurado correctamente en Google Cloud Console
3. Usar navegador en modo incógnito para evitar cache

### Problemas de Performance
- La aplicación está optimizada para no cargar detalles de miembros hasta que sea necesario
- Use filtros de búsqueda para navegar por espacios grandes