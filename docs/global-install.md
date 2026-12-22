# Instalacion global portable

Guia para cualquier agente que instale las skills de este repo en el scope personal de una
maquina. No contiene rutas ni datos de un usuario concreto: `<repo>` es la raiz de este clon y
`~` el directorio personal de quien ejecuta.

## Elegir una sola via por runtime

| Via | Cuando | Que instala |
|---|---|---|
| Marketplace de plugins | Uso estable | Skills namespaced y, segun el runtime, agentes y hooks |
| Enlaces desde un clon | Editar skills y probarlas en otros proyectos | Solo skills, con la fuente viva |

No combinar ambas para el mismo plugin en el mismo runtime: cada skill apareceria dos veces (por
ejemplo `/core:tdd` y `/tdd`), se cargaria doble contexto y la activacion automatica podria elegir
la copia vieja.

## Requisitos

- Python 3.9 o superior, sin paquetes adicionales.
- Python 3.11 o superior para Codex cuando el perfil tiene `config.toml`: antes no se puede leer
  el estado de plugins. La instalacion de ese perfil se detiene sin escribir y la auditoria informa
  `ERROR` y termina con codigo 1.
- En Windows el wrapper busca `python`, `python3` y `py`, en ese orden, y usa el primero que sea
  3.9 o superior. No prefiere un 3.11 que aparezca despues en la lista; en ese caso, ejecutar el
  script con el interprete adecuado.
- En Windows, los symlinks requieren Developer Mode o una terminal elevada. `-Junction` crea
  junctions y evita ese requisito.

## Destinos y perfiles

| Runtime | Destino en el perfil activo | Perfil activo |
|---|---|---|
| Claude Code | `<perfil>/skills/<skill>/` | `CLAUDE_CONFIG_DIR` o `~/.claude` |
| Codex | `~/.agents/skills/<skill>/` | `CODEX_HOME` o `~/.codex` |

La auditoria detecta el perfil activo, `~/.claude` o `~/.codex`, y los perfiles hermanos
`~/.claude-*` y `~/.codex-*` que contengan `plugins/`, `skills/` o el archivo de configuracion
(`settings.json` en Claude Code, `config.toml` en Codex).

La instalacion y el retiro solo escriben en el perfil activo. Para otro perfil hay que indicar un
runtime y su directorio; en un perfil de Codex que no es el activo, el destino es
`<perfil>/skills/`:

```powershell
./scripts/sync-skills.ps1 -Provider Claude -ProfilePath "$HOME/.claude-ejemplo" -All -Junction -WhatIf
```

```bash
python3 scripts/link-user-skills.py --provider claude --profile "$HOME/.claude-ejemplo" --all --dry-run
```

Sin indicar runtime (o con `all`), se omite el que no tenga directorio de perfil activo. Si
ninguno lo tiene, termina con codigo 2. Con un runtime explicito se crea lo que falte.

### Skills heredadas de Codex

En el perfil activo tambien se lee `<perfil>/skills/`, donde pueden quedar enlaces de
instalaciones anteriores. Un enlace a este clon en esa ruta se informa como `heredado`, cuenta
como sano y no se crea otro en `~/.agents/skills/`. Si la skill esta en las dos rutas se informa
`duplicado`.

El retiro normal solo actua sobre el destino. Para retirar los enlaces heredados hay que senalar
ese directorio con `--target`. El wrapper no tiene ese parametro, asi que se usa el script
directamente (`python3` en Linux y macOS), simulando primero:

```bash
python scripts/link-user-skills.py --provider codex --target "$HOME/.codex/skills" --all --remove --dry-run
```

## Procedimiento

1. Comprobar que `<repo>` es el clon esperado y revisar `git status` y el contenido a instalar.
   Un enlace expone cada cambio local, incluido un cambio de rama, sin ningun paso de revision.
2. Comprobar si los plugins ya estan instalados desde un marketplace (ver limites abajo).
3. Auditar el estado actual, sin escribir nada.
4. Simular la instalacion y leer la salida completa.
5. Instalar solo despues de la confirmacion del usuario.
6. Auditar de nuevo y abrir una sesion nueva del runtime.

Sin `-All` ni `-Plugin`, instalar y retirar actuan solo sobre `core`; la auditoria cubre todos los
plugins. El wrapper usa `-Provider All` por defecto, asi que ejecutarlo sin argumentos **escribe**
en Claude Code y Codex.

### Windows: instalacion completa

Desde `<repo>`, en PowerShell. Instala todos los plugins en los perfiles activos detectados:

```powershell
# Auditar (no escribe)
./scripts/sync-skills.ps1 -Audit -All

# Simular (no escribe)
./scripts/sync-skills.ps1 -All -Junction -WhatIf

# Instalar
./scripts/sync-skills.ps1 -All -Junction

# Comprobar: en los perfiles activos, ok, heredado o plugin (los demas perfiles pueden mostrar falta)
./scripts/sync-skills.ps1 -Audit -All
```

Para limitar la seleccion: `-Provider Claude` o `-Provider Codex`, y `-Plugin core`. No combinar
`-All` con `-Plugin`. Para simular se usa `-WhatIf`; `-Confirm` no pide confirmacion en este
wrapper.

### Linux y macOS: instalacion completa

El wrapper no hace falta; se ejecuta el script con Python:

```bash
python3 scripts/link-user-skills.py --audit --all
python3 scripts/link-user-skills.py --provider all --all --dry-run
python3 scripts/link-user-skills.py --provider all --all
python3 scripts/link-user-skills.py --audit --all
```

Indicar siempre `--provider` al instalar. Sin `--provider` ni `--audit`, el script usa un modo
basico que solo enlaza en `~/.agents/skills/` (o en `--target`), no detecta plugins ni perfiles e
imprime rutas absolutas.

### Probar sin tocar perfiles reales

`-HomePath` (`--home`) reemplaza el directorio personal e ignora `CLAUDE_CONFIG_DIR` y
`CODEX_HOME`. Con un directorio temporal vacio y un runtime explicito:

```powershell
$prueba = Join-Path ([IO.Path]::GetTempPath()) ([IO.Path]::GetRandomFileName())
New-Item -ItemType Directory $prueba | Out-Null
./scripts/sync-skills.ps1 -HomePath $prueba -Provider Claude -All -Junction -WhatIf
```

```bash
prueba="$(mktemp -d)"
python3 scripts/link-user-skills.py --home "$prueba" --provider claude --all --dry-run
```

## Leer la auditoria

| Estado | Significado |
|---|---|
| `ok` | Enlace a este clon en el destino |
| `heredado` | Enlace a este clon en otro directorio que el runtime tambien lee |
| `plugin` | Cubierta por un plugin detectado; no se enlaza |
| `falta` | No se encontro en el perfil |
| `copia` | Directorio real con el mismo `SKILL.md`; no se compara el resto |
| `ajeno` | Otra skill con el mismo nombre |
| `roto` | Enlace cuyo destino no existe |
| `duplicado` | Aparece mas de una vez, o como enlace o copia y ademas como plugin |
| `politica (...)` | Frontmatter y `agents/openai.yaml` del repo no son coherentes |

| Codigo | Significado |
|---|---|
| 0 | Sin conflictos. **Puede haber skills en `falta`** |
| 1 | Hay `copia`, `ajeno`, `roto`, `duplicado`, `politica` o un error en algun perfil |
| 2 | Argumentos invalidos, ningun perfil detectado o error que impide continuar |

Un codigo 0 no demuestra que la instalacion este completa: hay que leer los estados. Tampoco un
codigo 1 en una instalacion significa que no se escribio nada: las skills en `falta` se enlazan
aunque otras tengan conflictos.

## Limites de la deteccion de plugins

`INSTALADO` solo aparece para plugins que cumplan todo esto:

- el marketplace se llama `ai-skills` o `ai-skills-<sufijo>`
- estan registrados en el perfil que se esta revisando y no estan deshabilitados
- en Claude Code, segun `plugins/installed_plugins.json` y `settings.json`, con scope `user`
- en Codex, segun las entradas `plugins` de `config.toml`

No se detectan, entre otros: marketplaces con otro nombre, plugins cargados con `--plugin-dir`,
instalaciones de scope `project` o `local`, skills dentro de un proyecto ni plugins de otro
perfil. Esto ultimo importa en Codex porque sus perfiles comparten `~/.agents/skills/`. Que no
aparezca `INSTALADO` no garantiza que no haya duplicados: revisar tambien desde el runtime.

## Colisiones, retiro y clon movido

- Una entrada existente con el mismo nombre no se sobreescribe ni se borra. Se informa y decide el
  usuario.
- `-Remove` (`--remove`) solo retira enlaces del destino que apunten a `<repo>`. Simular primero;
  la simulacion imprime `REMOVE`, igual que el retiro real, pero no borra.
- Si el clon se mueve o se borra, los enlaces quedan `roto`. El script no los reemplaza ni los
  retira: hay que eliminar cada enlace (no su destino) con aprobacion del usuario y volver a
  instalar.

```powershell
./scripts/sync-skills.ps1 -All -Remove -WhatIf
```

```bash
python3 scripts/link-user-skills.py --provider all --all --remove --dry-run
```

## Seguridad y privacidad

- Las skills y sus scripts se ejecutan con los permisos del agente. Instalar solo desde un clon
  revisado y de confianza.
- Activacion automatica significa que el runtime puede cargar una skill sin que se nombre. No
  concede permisos: las acciones destructivas, externas o sobre credenciales siguen requiriendo
  autorizacion explicita.
- No elevar privilegios ni cambiar politicas del sistema (Developer Mode, politica de ejecucion de
  PowerShell) sin permiso del usuario.
- No copiar `settings.local.json`, credenciales, tokens, historiales ni archivos de entorno.
- No escribir en el repo nombres de usuario, correos ni rutas absolutas de la maquina.
- La auditoria abrevia las rutas, pero muestra nombres de perfiles, skills y marketplaces, y los
  errores de argumentos o de PowerShell pueden incluir rutas completas. Revisar la salida antes de
  pegarla en issues o PR.

## Limitaciones de los enlaces

- No instalan agentes ni hooks. Las skills deben funcionar con su fallback.
- Las skills de `design` usan `../../scripts/`, fuera de su directorio. Desde un enlace hay que
  resolver primero la ruta real de la skill; si el runtime no lo hace, usar el plugin.
