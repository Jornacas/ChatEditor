# Guía para Gemini

Este documento proporciona un contexto rápido para que el agente de IA (Gemini) pueda asistir en el desarrollo de este proyecto de manera eficiente.

## 1. Descripción del Proyecto

**ChatEditor** es una aplicación web con un backend de Flask (Python) y un frontend de HTML/JavaScript. Su propósito es "renovar" espacios de Google Chat. Esto implica:
1.  Crear un nuevo espacio con la misma configuración que uno antiguo.
2.  Migrar selectivamente a los miembros.
3.  Eliminar el espacio antiguo.

También incluye una funcionalidad para limpiar mensajes de un espacio basándose en un filtro de fecha.

## 2. Arquitectura y Archivos Clave

La aplicación sigue una estructura cliente-servidor clásica:

-   `server.py`: El servidor web principal de **Flask**. Maneja las rutas de la API, la autenticación OAuth, y gestiona los trabajos en segundo plano (`threading`).
-   `google_chat_client.py`: Un cliente dedicado que encapsula toda la lógica para interactuar con la **API de Google Chat**. Contiene métodos para listar espacios, crear/eliminar espacios, y gestionar miembros y mensajes.
-   `config.py`: Gestiona la configuración de la aplicación, cargando variables desde un archivo `.env`.
-   `templates/index.html`: El archivo principal de la **interfaz de usuario**.
-   `static/app.js`: El código **JavaScript** del lado del cliente que maneja la interacción del usuario, las llamadas a la API del backend y la actualización de la UI.
-   `requirements.txt`: Las dependencias de Python.

## 3. Comandos Esenciales

Para poner en marcha el entorno de desarrollo:

1.  **Instalar dependencias:**
    ```bash
    pip install -r requirements.txt
    ```

2.  **Ejecutar la aplicación:**
    Asegúrate de que el archivo `.env` está configurado con las credenciales de Google.
    ```bash
    python server.py
    ```

3.  **Ejecutar en modo de desarrollo (con hot-reload):**
    ```bash
    FLASK_ENV=development python server.py
    ```

## 4. Tareas Comunes

-   **Backend:** Las modificaciones de lógica de negocio se realizan principalmente en `server.py` (para los flujos de trabajo) y `google_chat_client.py` (para la interacción con la API).
-   **Frontend:** Los cambios visuales o de interacción con el usuario se realizan en `templates/index.html` y `static/app.js`.
-   **Dependencias:** Si añades una nueva biblioteca de Python, no olvides añadirla a `requirements.txt`.
