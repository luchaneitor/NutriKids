# Analítica web NutriKids

La página pública no envía eventos hasta que un adulto/tutor acepta la medición opcional.
No se modifica ni se mide la APK, ni se abren escrituras públicas en Firestore.

## Activación (solo administradores)

1. En Firebase, habilitar Google Analytics si aún no está vinculado. En Google Analytics, crear o elegir un flujo de datos **Web** dedicado a https://luchaneitor.github.io/NutriKids/.
2. En Administrar > Flujos de datos copiar ID de medición (G-...), ID de flujo numérico. En la configuración de la propiedad copiar ID de propiedad numérico. Desactivar medición mejorada del flujo para evitar eventos automáticos no previstos; desactivar funciones publicitarias, Google Signals y personalización de anuncios.
3. Completar esos tres campos en docs/analytics-config.json: measurementId, propertyId, streamId. Son identificadores públicos, no contraseñas.
4. Habilitar Google Analytics Data API (analyticsdata.googleapis.com) en el proyecto Google Cloud nutrikids-e03b8. En Google Analytics, Administrar > Gestión de acceso a la propiedad, otorgar solo rol Lector a nk-panel-sync@nutrikids-e03b8.iam.gserviceaccount.com. No crear claves de cuenta de servicio.
5. Publicar GitHub Pages y ejecutar el workflow Actualizar estadísticas NutriKids en main. Verificar eventos page_view y apk_download_click en Google Analytics con consentimiento; los informes agregados pueden tener demora. El panel de visitas y descargas muestra el periodo de 30 días y por separado las descargas acumuladas del release actual registradas por GitHub.

No introducir datos personales en eventos, no activar seguimiento de menores y no conectar eventos con cuentas de NutriKids. Si el servicio no está configurado o no responde, el panel muestra que no hay datos, no un cero ficticio. No se requiere cambiar las reglas de Firestore ni la APK.
