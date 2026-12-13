# Integración de los tres componentes

Se propone un **monorepositorio** para el equipo; los ZIP se complementan, no son tres proyectos autónomos. Crea `agrimarket` privado y vacío en https://github.com/new. Invita las cuentas individuales de Luis y Jesús como colaboradores; nunca compartas contraseña ni token. La creación remota requiere intervención del propietario. Se suministra un proyecto integrado, repositorio Git local reproducible e instrucciones de publicación; no se ha creado ni publicado un repositorio remoto. El usuario autenticado comprobado es `YanuardStevinMB`.

## Reparto sugerido (confirmar con el equipo)

- Yanuard: paquete 01, backend, infraestructura y revisión de seguridad.
- Luis: paquete 02, frontend, accesibilidad y revisión del prototipo.
- Jesús: paquete 03, QA, documentación, pruebas moderadas y presentación.

Cada paquete contiene rutas desde la raíz. No subas el archivo ZIP: extrae sus archivos. Las tres partes deben quedar juntas en la raíz del repositorio. El código es una base asistida; no atribuyas al equipo trabajos que no haya realizado. Los commits deben describir la incorporación, revisión y modificaciones reales. Se sugiere una revisión cruzada antes de merge.

### Primera contribución (repositorio vacío)

Yanuard extrae el ZIP 01 en una carpeta de trabajo llamada `agrimarket`, abre una terminal dentro y ejecuta:

```bash
git init -b main
git remote add origin https://github.com/YanuardStevinMB/agrimarket.git
git add .
git commit -m "chore: incorporar base asistida de API e infraestructura"
git push -u origin main
```

El repositorio debe existir primero. El backend no sirve la interfaz hasta incorporar el frontend. Cada integrante revisa su paquete antes de integrarlo y documenta los cambios propios.

### Segunda contribución

Luis clona desde su propia cuenta: `git clone https://github.com/YanuardStevinMB/agrimarket.git`. En la carpeta clonada, `git switch -c feature/frontend`; extrae ZIP 02 sobre la raíz. Revisa, prueba y modifica lo necesario. `git add frontend`, `git commit -m "feat: integrar y revisar interfaz de AgriMarket"`, `git push -u origin feature/frontend`. Abre PR hacia main y, tras revisión, fusiona.

### Tercera contribución

Jesús clona o ejecuta `git switch main` y `git pull`. Crea rama `git switch -c feature/validacion-documentacion`, extrae ZIP 03 sobre la raíz. Ejecuta pruebas, modera sesiones reales, actualiza resultados y retrospectiva del equipo. `git add docs tests .github`, `git commit -m "test: integrar documentación y evidencias verificadas"`, `git push -u origin feature/validacion-documentacion`. Abre PR hacia main y fusiona tras revisión.

### Verificación final

En main actualizado, ejecutar las instrucciones de README. Confirmar que no hay archivos .env, bases de datos ni datos personales. Revisar https://github.com/YanuardStevinMB/agrimarket/commits/main (solo estará disponible tras la creación). Registrar los enlaces de los PR reales en el documento de entrega. No falsificar fechas, autoría ni sesiones de usuario.

## Validación CI
Al fusionar los paquetes, el workflow `.github/workflows/validation.yml` se ejecuta en push a main, PR o ejecución manual. Descarga los artefactos de Actions y copia los resultados reales de PostgreSQL y Firefox a la entrega. El repositorio puede crearse desde GitHub web; si tienes GitHub CLI instalado, `gh auth login` y `gh repo create agrimarket --private --source=. --remote=origin --push` desde el proyecto local. No uses ambos métodos a la vez.
