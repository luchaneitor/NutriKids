# NutriKids · Portal web y panel administrativo

Portal público en `docs/` y panel en `docs/admin/`. Preparados para GitHub Pages, sin compilación ni VS Code. El enlace de descarga consulta la APK de la última versión de GitHub Releases. No incluye la APK: publícala cuando esté lista.

## 1. Publicar las páginas

1. Abre https://github.com/luchaneitor/NutriKids/settings/pages
2. En **Build and deployment > Source**, elige **Deploy from a branch**.
3. Selecciona **main** y **/docs**, y guarda. Si GitHub pide esperar al primer deploy, consulta Actions.
4. Una vez publicado:
   - Portal: https://luchaneitor.github.io/NutriKids/
   - Panel: https://luchaneitor.github.io/NutriKids/admin/

El panel tiene código públicamente visible, como cualquier página de GitHub Pages; **los datos no son públicos**. La autorización se aplica en Firestore, no mediante una contraseña fija en JavaScript. La clave API pública de Firebase identifica al proyecto; no es una cuenta de servicio ni un secreto de administrador. No publiques credenciales, archivos JSON de cuenta de servicio, contraseñas, APK de depuración ni datos exportados de usuarios.

## 2. Configurar el panel en Firebase (una sola vez)

### 2.1 Reglas de Firestore

Abre https://console.firebase.google.com/project/nutrikids-e03b8/firestore/databases/-default-/rules

Haz un respaldo de las reglas publicadas. Si sigues usando exactamente las del parche 02.2, puedes utilizar `firebase/firestore.rules`, que conserva esas reglas y añade dos rutas. Si las modificaste, copia únicamente `firebase/AGREGAR_REGLAS.txt` **dentro** de `match /databases/{database}/documents { ... }`, antes de su llave de cierre. Requiere las funciones isAuthenticated() e isOwner(uid) del parche 02.2. No abras lectura general en usuarios, resultados, progreso o sugerencias. Publica solo después de verificar las reglas. Los alumnos conservan sus permisos previos.

### 2.2 Autorizar tu cuenta adulta

- En Authentication > Users encuentra una cuenta **adulta** con Google (o con correo/contraseña verificado). Usa el mismo UID de Firebase que ya tiene esa cuenta. No necesitas una contraseña si accedes con Google ni hace falta registrar un perfil infantil.
- En Authentication > Settings > Authorized domains, agrega `luchaneitor.github.io` (sin https:// ni /NutriKids). En Sign-in method confirma que Google esté habilitado. Después, utiliza **Continuar con Google**.
- Copia su UID (no el correo).
- En Firestore > Datos, crea colección **administradores** y documento cuyo ID sea exactamente ese UID.
- Campo **activo** de tipo booleano con valor **true**.
- Para revocar el acceso, cambia activo a false o elimina el documento desde la consola. Nadie puede otorgarse permisos desde la web.
- No compartas tu contraseña.

## 3. Automatizar las estadísticas (una sola vez)

GitHub Actions genera una instantánea agregada cada 30 minutos (minutos 13 y 43, en UTC; el horario puede retrasarse). El panel consulta el agregado automáticamente cada minuto mientras esté visible y la sesión siga abierta. No es una transmisión en tiempo real. El botón Actualizar relee la última instantánea.

### Activación segura

Abre https://shell.cloud.google.com/ con la cuenta propietaria de NutriKids. Ejecuta una vez:

```bash
cd ~ && (test -d nutrikids-panel/.git || git clone https://github.com/luchaneitor/NutriKids.git nutrikids-panel) && cd nutrikids-panel && git pull --ff-only && bash tools/configurar_automatizacion.sh
```

El script crea una cuenta de servicio dedicada y configura Workload Identity Federation, limitada a este repositorio, propietario, rama main y workflow de GitHub. No usa claves privadas, no habilita facturación y no modifica las reglas. El rol IAM específico permite leer, crear y actualizar documentos, sin borrarlos; IAM no limita ese rol a una colección. El código solo escribe `panel_estadisticas/actual`; protege main y no autorices colaboradores no confiables en ese repositorio. La primera instantánea se genera al final con la sesión autorizada de Cloud Shell. Los permisos federados pueden tardar varios minutos en propagarse. Puedes consultar la ejecución o iniciarla desde https://github.com/luchaneitor/NutriKids/actions/workflows/actualizar-panel.yml.

Las ejecuciones programadas en repositorios públicos pueden desactivarse tras 60 días sin actividad del repositorio; se reactivan desde Actions. Cada ejecución automática limita las lecturas estimadas a 500 documentos/consultas vacías; si supera el límite deja intacta la última instantánea completa. Esto no garantiza ausencia de costes: revisa uso de Firestore y ajusta frecuencia o presupuesto si crece la app. Los runners estándar son gratuitos en repositorios públicos. No requiere Functions ni Blaze para esta solución.

### Revisión privada de sugerencias y reportes manuales

En Cloud Shell, desde el repositorio actualizado:

```bash
cd ~/nutrikids-panel && git pull --ff-only
python3 tools/actualizar_panel.py
```

Para revisar mensajes en privado y reemplazar las síntesis publicadas:
```bash
python3 tools/actualizar_panel.py --revisar-sugerencias
```
No publiques datos personales. Las actualizaciones normales y automáticas conservan las síntesis revisadas; para retirarlas ejecuta `python3 tools/actualizar_panel.py --limpiar-resumenes`. Los motivos de despedida siempre se cuentan.

La web no descarga documentos individuales. El script no copia correos, apodos, UID, textos libres de alimentos ni mensajes crudos al panel. Excluye perfiles sin consentimiento o pendientes de eliminación; posteriores instantáneas excluyen resultados de perfiles eliminados. Las estadísticas no son el total de cuentas de Authentication. Estrellas y puntos usan progreso por dispositivo y partidas se contabilizan una vez por documento; se excluyen formatos antiguos fuera de la estructura 02.1.

## 4. Publicar la APK oficial

En https://github.com/luchaneitor/NutriKids/releases/new crea un Release con una etiqueta de versión, adjunta solamente la APK final firmada y publícalo como versión estable. El sitio detecta el primer recurso `.apk` de la última versión publicada; adjunta una sola APK por versión. Hasta entonces la descarga aparece deshabilitada. Si el nombre cambia no hace falta editar los archivos. La página de privacidad es un resumen de funcionamiento, no sustituye un aviso institucional completo.

## 5. Pruebas antes de compartir

- Visita el sitio, revisa tamaño móvil y escritorio, enlaces y mapas.
- Sin login: la página pública funciona; el panel no muestra información.
- Una cuenta normal/verificada NO puede leer `panel_estadisticas/actual` ni crear `administradores/{uid}`.
- Tu cuenta verificada autorizada sí puede leer el agregado y exportar CSV; no puede leer perfiles ajenos desde la web ni escribir los agregados con credenciales de cliente.
- Revoca activo y comprueba que ya no se puede actualizar. Restaura activo desde consola si procede.
- Genera la primera instantánea y compara sus conteos con las cuentas de prueba.
- Repite pruebas de login, perfil, progreso, sugerencias y borrado en la APK. El cambio de reglas no debería modificar el comportamiento existente.

Las reglas son un prototipo de extensión de las reglas 02.2, diseñado para conservar el aislamiento de cada alumno y permitir solo lectura agregada a administradores verificados. Revisa y verifica las reglas antes de compartir ampliamente la app. No se ha ejecutado contra el proyecto Firebase real ni desplegado aquí.
