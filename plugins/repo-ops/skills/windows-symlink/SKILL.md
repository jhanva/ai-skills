---
name: windows-symlink
description: >
  Audita, habilita y repara symlinks de Git en Windows: Developer Mode, core.symlinks y
  links que quedaron como archivos de texto. Usar ante fallos de symlinks en Windows. Audita
  por defecto.
allowed-tools:
  - Read
  - Grep
  - Glob
---

# Windows Symlink — Soporte de symlinks en Windows

## Uso

- Invocacion explicita con la skill `windows-symlink`.
- Usa PowerShell y `git` para auditar el entorno; lee solo los archivos de config o repo que sean necesarios.
- Modos: `audit` por defecto, `setup` para habilitar soporte, `repair` para recuperar un checkout roto.
- `audit` es read-only.
- `setup` puede modificar config global de Git y, si el usuario lo autoriza y la sesion es elevada, settings del sistema fuera del workspace. Explica siempre que vas a tocar antes de hacerlo.
- `repair` puede requerir re-clonar o re-checkout del repo. Si el repo no esta limpio, detente antes de proponer acciones destructivas.

La activacion automatica siempre arranca en `audit`. Solo pasar a `setup` o `repair` si el
usuario pidio cambiar el entorno o el checkout; un re-checkout o `git reset --hard` requiere
confirmacion explicita.

## Objetivo

Conseguir que los symlinks de archivo funcionen de forma real en Windows y que Git no los deje convertidos en archivos de texto plano dentro del checkout.

## Carga just-in-time

- Lee `references/windows-requirements.md` cuando necesites validar prerequisitos, permisos, filesystem o alternativas como junctions y hard links.
- Lee `references/git-recovery.md` cuando el repo ya este clonado y los symlinks salgan como archivos planos o cuando debas escoger entre fresh clone e in-place repair.

## Flujo

1. Determinar modo.
2. Confirmar que estas en Windows.
3. Ejecutar la auditoria base.
4. Si el modo es `setup`, habilitar lo faltante y volver a auditar.
5. Si el modo es `repair`, validar el estado del repo y elegir la estrategia de recuperacion mas segura.

## Determinar modo

- Si el prompt contiene `setup`, usa modo `setup`.
- Si el prompt contiene `repair`, `fix` o `recover`, usa modo `repair`.
- Si no, usa modo `audit`.

## Paso 1: Auditoria base

Ejecuta (desde la raiz del repo):

```powershell
powershell -ExecutionPolicy Bypass -File <ruta-resuelta-de-audit-windows-symlink.ps1> -RepoPath .
```

Si el usuario paso otra ruta, usala en `-RepoPath`.

La auditoria debe responder como minimo:

- Windows detectado o no
- PowerShell y Git disponibles o no
- si el volumen parece NTFS
- si la sesion es admin
- si Developer Mode parece activo
- valor global de `git config --global core.symlinks`
- valor efectivo de `core.symlinks` dentro de `-RepoPath` y si existe override local
- si se pudo crear un symlink real en una carpeta temporal
- si el repo tiene entradas `120000` en Git y si hoy existen como symlink real o como archivo plano

## Paso 2: Setup

Antes de modificar nada, explica el plan. El setup ideal incluye:

1. asegurar `git config --global core.symlinks true`
2. si `-RepoPath` es un repo Git y tiene override local en `false`, corregir `git -C <repo> config --local core.symlinks true`
3. si el sistema no puede crear symlinks y el usuario autoriza cambios del OS:
   - intentar habilitar Developer Mode desde PowerShell elevada
   - si no se puede, dar la ruta exacta en Settings para activarlo manualmente
4. volver a correr la auditoria

Usa (desde la raiz del repo):

```powershell
powershell -ExecutionPolicy Bypass -File <ruta-resuelta-de-setup-windows-symlink.ps1> -RepoPath .
```

Si el usuario autorizo cambios del sistema y la shell esta elevada, agrega `-TryEnableDeveloperMode`.

## Paso 3: Repair

Si el repo ya esta mal chequeado:

1. leer `references/git-recovery.md`
2. revisar `git status --short`
3. si hay cambios locales, no intentes repair destructivo
4. si el repo esta limpio, preferir fresh clone despues de habilitar symlinks
5. solo si el usuario pide repair in-place y el repo esta limpio, proponer un re-checkout o `git reset --hard HEAD`

## Reglas importantes

- No confundas symlink con junction o hard link: para entradas Git `120000`, no son reemplazos equivalentes.
- Si el filesystem no soporta bien symlinks o la politica del equipo los bloquea, dilo explicitamente y usa el fallback documentado en `references/git-recovery.md`.

Resolver [audit-windows-symlink.ps1](scripts/audit-windows-symlink.ps1) y
[setup-windows-symlink.ps1](scripts/setup-windows-symlink.ps1) desde esta skill antes de ejecutar.
- Si la auditoria ya muestra `can_create_symlink = true` y el valor efectivo de `core.symlinks` en el repo es `true`, pero el repo sigue roto, el problema casi siempre es el checkout previo.

## Output esperado

```markdown
## Windows symlink status

### Estado
- OS:
- Filesystem:
- Admin:
- Developer Mode:
- Git core.symlinks global:
- Git core.symlinks efectivo:
- Override local en repo:
- Temp symlink test:

### Repo
- Entradas symlink en Git:
- Entradas rotas en checkout:
- Ejemplos:

### Siguiente paso recomendado
- audit limpio / setup / fresh clone / repair in-place
```

## Entrada esperada

Toma del prompt del usuario cualquier ruta, modo o contexto adicional que acompane a la invocacion de la skill.
