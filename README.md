# Arma 3 Workshop Monitor

Monitor externo de Steam Workshop para una lista de mods de Arma 3. Se ejecuta en GitHub Actions y envía un correo cuando cambia `time_updated` de un elemento.

## Incluye
- Mods cargados en `mods.json`.
- Comprobación programada dos veces por hora (aprox. cada 30 minutos; GitHub puede retrasar los horarios, o directamente anular ejecucuciones).
- Estado persistente en `state.json`, guardado por GitHub Actions.
- Aviso por email usando Gmail SMTP.
- Ejecución manual desde la pestaña Actions.

## Configuración

1. Crea un repositorio **privado** en GitHub, por ejemplo `arma3-workshop-monitor`.
2. Sube el contenido de esta carpeta a la raíz del repositorio, incluyendo `.github/workflows/check.yml`.
3. En GitHub, abre **Settings → Secrets and variables → Actions → New repository secret** y crea:
   - `SMTP_USER`: dirección Gmail que enviará los avisos.
   - `SMTP_APP_PASSWORD`: contraseña de aplicación de Google (no la contraseña normal de Gmail).
   - `ALERT_EMAIL`: dirección que recibirá los avisos.
4. En **Settings → Actions → General → Workflow permissions**, habilita **Read and write permissions**.
5. Abre **Actions → Arma 3 Workshop Monitor → Run workflow** para la primera ejecución.

## Importante: primera ejecución
La primera ejecución crea la línea base de fechas y **no envía un correo**. A partir de la segunda ejecución, los cambios en `time_updated` generan avisos. Esto evita recibir 35 alertas iniciales.

## Gmail
Para `SMTP_APP_PASSWORD`, tu cuenta Google debe tener activada la verificación en dos pasos y permitir crear una contraseña de aplicación. Crea una contraseña de aplicación para este monitor y guárdala únicamente como secreto de GitHub. No la escribas en los archivos del repositorio.

## Mantener la lista
Edita `mods.json` para agregar, quitar o cambiar mods. Cada entrada tiene `name` e `id`. El ID es el número de la URL de Steam Workshop.

## Limitaciones
- Comprueba la fecha de modificación que publica Steam; no compara los archivos descargados en el servidor.
- No descarga ni actualiza mods automáticamente.
- El horario de GitHub Actions no es un reloj exacto: puede retrasarse.
- Si Steam no devuelve temporalmente un elemento, el monitor lo informa en el log y conserva el último estado conocido.
