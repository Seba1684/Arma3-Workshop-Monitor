# Arma 3 Workshop Monitor Zeller

Monitor externo de Steam Workshop para una lista de mods de Arma 3. Se ejecuta en GitHub Actions y envía un correo cuando cambia `time_updated` de un elemento.

## Incluye
- Mods cargados via exportados.html
- Comprobación programada dos veces por hora a 17 y 47 para evitar horarios congestionados.
- Estado persistente en `state.json`, guardado por GitHub Actions.
- Aviso por email usando Gmail SMTP.
- Ejecución manual desde la pestaña Actions.

## Configuración

1. En GitHub, abre **Settings → Secrets and variables → Actions → New repository secret** y crea:
   - `SMTP_USER`: dirección Gmail que enviará los avisos.
   - `SMTP_APP_PASSWORD`: contraseña de aplicación de Google (no la contraseña normal de Gmail).
   - `ALERT_EMAIL`: dirección que recibirá los avisos.
2. En **Settings → Actions → General → Workflow permissions**, habilita **Read and write permissions**.

## Primera ejecución
**no envía un correo**. A partir de la segunda ejecución, los cambios en `time_updated` generan avisos. Esto evita recibir 35 alertas iniciales.

## Gmail
Para `SMTP_APP_PASSWORD`, tu cuenta Google debe tener activada la verificación en dos pasos y permitir crear una contraseña de aplicación. Crea una contraseña de aplicación para este monitor y guárdala únicamente como secreto de GitHub. No la escribas en los archivos del repositorio.

## Mantener la lista
1. Subir el archivo exportado del launcher de arma 3 nombrado como exportados.html
2. Borrar state.json

## Limitaciones
- Github actions no asegura que se ejecute el programa seguido como esta configurado, pero es aceptable y no pienso cargarlo a un server, el registro muestra de 1 a 6 horas.
- Actualizar algo cada 60 dias para que siga corriendo sino lo sacan del actions.
