# DIVREINT La Libertad · Delta 07

## Contenido
- `app.py`: aplicación Flask.
- `datos.db`: base de datos SQLite proporcionada.
- `buho.webp`: logotipo.
- `Sistema de Consulta Telefónica DIVREINT.webp`: portada.
- `requirements.txt`: dependencias.
- `INICIAR.bat`: inicio local en Windows.
- `clave.txt`: clave privada de sesión generada para este paquete.

## Inicio en Windows
1. Instala Python 3.10 o superior.
2. Descomprime toda la carpeta en una ubicación segura.
3. Abre `INICIAR.bat`.
4. En la primera ejecución, la consola solicitará crear el usuario administrador y una contraseña de al menos 10 caracteres.
5. Abre `http://localhost:8000`.

No borres ni renombres los archivos de la carpeta. Haz una copia de seguridad de `datos.db` antes de actualizar.

## Publicación en un servidor
Este proyecto es una aplicación Flask, no una página HTML estática. Debe desplegarse en un servidor compatible con Python/Flask, instalando `requirements.txt` y ejecutando `app.py` mediante un servidor WSGI. No publiques `datos.db`, `clave.txt` ni información personal en repositorios públicos.

## Seguridad y uso de datos
La base puede contener datos personales y vinculaciones. Limita el acceso a personal autorizado, documenta la finalidad y base legal de cada consulta, protege el servidor con HTTPS y controles de acceso, y conserva registros conforme a las políticas institucionales y la legislación aplicable. No uses datos para hostigar, exponer o identificar indebidamente a particulares.

## Nota técnica
La portada y el logotipo se sirven directamente desde los archivos `.webp` incluidos. El contenido de la aplicación se genera desde `app.py`; no requiere un `index.html` independiente.
