<div align="center">

# ai-skills

Marketplace de plugins para desarrollo asistido por IA: skills, agentes y hooks que imponen flujos disciplinados (diseno antes de codear, TDD, debugging con causa raiz, verificacion con evidencia).

**30 skills en 6 plugins. Un catalogo, dos runtimes: Claude Code y Codex.**

[![Plugins](https://img.shields.io/badge/plugins-6-0ea5e9?style=for-the-badge)](#plugins)
[![Skills](https://img.shields.io/badge/skills-29-84cc16?style=for-the-badge)](#skills)
[![Codex Agents](https://img.shields.io/badge/codex%20agents-5-8b5cf6?style=for-the-badge)](#agentes)
[![Hooks](https://img.shields.io/badge/hooks-codex%20%2B%20claude-f97316?style=for-the-badge)](#hooks)

[Inicio rapido](#inicio-rapido) • [Plugins](#plugins) • [Instalacion](#instalacion) • [Skills](#skills) • [Flujos](#flujos-de-trabajo) • [Contribuir](#contribuir)

</div>

## Inicio rapido

Desde cualquier proyecto abierto en Claude Code:

```bash
/plugin marketplace add jhanva/ai-skills
```

```bash
/plugin install core@ai-skills
```

Listo. Ya tienes `/core:brainstorm`, `/core:plan`, `/core:tdd`, `/core:debug`, `/core:verify` y el resto del plugin `core`, mas el agente `prompt-artist` y los hooks de proteccion de `.env`. Instala `android`, `image`, `design` o `repo-ops` solo si el proyecto los necesita.

## Indice

- [Como funciona](#como-funciona)
- [Plugins](#plugins)
- [Instalacion](#instalacion)
  - [Instalacion global portable](./docs/global-install.md)
  - [Claude Code](#claude-code)
  - [Codex](#codex)
  - [Otros agentes](#otros-agentes)
  - [Actualizar y desinstalar](#actualizar-y-desinstalar)
- [Skills](#skills)
- [Agentes](#agentes)
- [Hooks](#hooks)
- [Flujos de trabajo](#flujos-de-trabajo)
- [Estructura del repositorio](#estructura-del-repositorio)
- [Contribuir](#contribuir)
- [Solucion de problemas](#solucion-de-problemas)
- [Repos relacionados](#repos-relacionados)
- [Principios](#principios)
- [Ahorro de tokens](#ahorro-de-tokens)

## Como funciona

El repositorio tiene tres piezas:

| Pieza | Que es | Donde vive |
|---|---|---|
| **Skill** | Un directorio con `SKILL.md` (instrucciones + frontmatter) y opcionalmente `references/`, `scripts/` y `agents/openai.yaml` | `plugins/<plugin>/skills/<skill>/` |
| **Plugin** | Un paquete instalable: un conjunto de skills, mas agentes y hooks si aplica, con un manifest que declara nombre y version | `plugins/<plugin>/` |
| **Marketplace** | El catalogo que lista los plugins y de donde obtenerlos | `.claude-plugin/marketplace.json` (Claude Code) y `.agents/plugins/marketplace.json` (Codex) |

Cada skill existe **una sola vez** y sirve a ambos runtimes:

- Claude Code lee el frontmatter de `SKILL.md` (`description`, `disable-model-invocation`, `argument-hint`, `allowed-tools`).
- Codex lee el mismo `SKILL.md` y toma la politica de invocacion de `agents/openai.yaml` (`allow_implicit_invocation`).
- Los `SKILL.md` usan enlaces relativos para sus recursos, de modo que la misma instruccion sea portable entre runtimes.

Al instalar un plugin, sus skills quedan **namespaced** con el nombre del plugin para evitar colisiones con otros plugins: la skill `tdd` del plugin `core` se invoca como `/core:tdd`. Todas las skills pueden activarse solas cuando su `description` coincide con la tarea, y tambien invocarse a mano. La activacion no concede permisos para acciones que requieren autorizacion.

Cada plugin declara una `version`. Solo recibes cambios cuando esa version sube en `main`, asi que una actualizacion nunca te cambia el comportamiento sin que lo pidas con `/plugin update`.

## Plugins

| Plugin | Para que | Skills | Extras |
|---|---|---|---|
| **`core`** | Cualquier proyecto. El flujo completo de desarrollo | `optimize`, `brainstorm`, `plan`, `tdd`, `debug`, `verify`, `execute`, `orchestrate`, `review`, `parallel`, `secure`, `codegraph`, `humanize` | Agentes `prompt-artist`, `reviewer`, `security-auditor`; hooks `session-context` y `block-env-access`; suite de evals |
| **`android`** | Apps Android con Clean Architecture, Room o ML on-device | `android-arch`, `bitmap-safety`, `room-audit`, `ml-ondevice` | — |
| **`image`** | Features de procesamiento de imagen (hashing, similitud, pipelines) y preparar disenos con Image Studio | `image-algo`, `image-pipeline`, `image-studio` | — |
| **`design`** | Interfaces con criterio: sistema de diseno por modo de superficie, auditoria de UI y tokens para Jetpack Compose y web | `design-system`, `ui-review`, `ui-tokens` | Agente `ui-reviewer`; catalogo CSV (estilos, paletas con contraste validado, tipografia, guias UX con criterio WCAG y de composicion, motion, reglas por stack), buscador `search.py` y detector determinista `detect.py` con hook PostToolUse, todo sin dependencias |
| **`repo-ops`** | Operaciones de entorno y repositorio | `git-identity`, `windows-symlink`, `browser-control` | — |
| **`clone`** | Reconstruir apps Android o Windows para uso propio | `clone-recon`, `clone-arch`, `clone-build`, `clone-diff` | Scripts sin dependencias: captura via adb y UI Automation, diff de arbol de UI y reporte de paridad |

Instala `core` siempre; el resto segun el proyecto. Los plugins son independientes entre si: `android` no requiere `image`, aunque `ml-ondevice` suele encadenarse con `image-pipeline`.

## Instalacion

Para instalar en el scope personal de una maquina, sin duplicar skills, seguir
[`docs/global-install.md`](./docs/global-install.md).

### Claude Code

**1. Registrar el marketplace** (una vez por maquina):

```bash
/plugin marketplace add jhanva/ai-skills
```

**2. Instalar los plugins que necesites:**

```bash
/plugin install core@ai-skills
```

```bash
/plugin install android@ai-skills
```

```bash
/plugin install image@ai-skills
```

```bash
/plugin install design@ai-skills
```

```bash
/plugin install repo-ops@ai-skills
```

```bash
/plugin install clone@ai-skills
```

**3. Comprobar:** `/help` muestra las skills bajo su namespace (`core:tdd`, `android:room-audit`...). Tambien puedes abrir `/plugin` para ver el estado de cada plugin y sus errores de carga, si los hubiera.

#### Activacion automatica por proyecto

Para que un proyecto instale y active los plugins solo con abrirlo (util para equipos), anade a su `.claude/settings.json`:

```json
{
  "extraKnownMarketplaces": {
    "ai-skills": {
      "source": { "source": "github", "repo": "jhanva/ai-skills" }
    }
  },
  "enabledPlugins": {
    "core@ai-skills": true,
    "android@ai-skills": true
  }
}
```

Cuando alguien abre el proyecto y confia en la carpeta, Claude Code registra el marketplace e instala lo que aparece en `enabledPlugins`. Es la forma recomendada de fijar que plugins usa un repo.

#### Desarrollo local sin instalar

Para probar cambios en este repo o cargar los plugins desde un clon local:

```bash
claude --plugin-dir ./plugins/core --plugin-dir ./plugins/android
```

Una bandera por plugin. Tras editar una skill, `/reload-plugins` recarga sin reiniciar. Cargar la carpeta `plugins/` completa con una sola bandera requiere Claude Code 2.1.265 o superior.

Si un plugin local tiene el mismo nombre que uno instalado desde el marketplace, el local gana durante esa sesion.

### Codex

Codex lee el catalogo desde `.agents/plugins/marketplace.json` (formato nativo) y tambien reconoce `.claude-plugin/marketplace.json`. Dentro de la CLI:

```
codex
/plugins
```

Busca `ai-skills`, instala el plugin que necesites y abre una sesion nueva. Las skills se invocan con `$skill` (por ejemplo `$tdd`, `$brainstorm`).

#### Desarrollo vivo desde este clon

El marketplace instala una version cacheada: es estable, pero no refleja cada edicion local. Para
usar la unica copia viva de este repo desde cualquier proyecto, crea enlaces por skill en el
directorio global del usuario:

```bash
python scripts/link-user-skills.py --plugin core --dry-run
python scripts/link-user-skills.py --plugin core
```

Usa `--all` para todos los plugins, `--status` para auditar y `--remove` para retirar solo los
enlaces que apuntan a este clon. El script preserva skills ajenas y detecta colisiones. En Windows
puede requerir Developer Mode o una terminal elevada para crear symlinks.

Si no puedes cambiar esa politica, `--junction` crea junctions de directorio en Windows. Siguen
apuntando a la fuente viva y no requieren copiar las skills:

```bash
python scripts/link-user-skills.py --plugin core --junction
```

Esto resuelve el caso de trabajo diario: editar `plugins/core/skills/...` aqui y abrir una sesion
nueva de Codex en cualquier proyecto. `.codex/` y `AGENTS.md` siguen siendo adaptadores de este
repo; las skills no dependen de ellos y funcionan con fallback si no hay agentes custom.

### Otros agentes

Para Cursor, Copilot, OpenCode, Cline, Windsurf y demas agentes compatibles con el formato Agent Skills:

```bash
npx skills add jhanva/ai-skills
```

El instalador detecta los directorios `skills/` de cada plugin y enlaza las skills en los agentes que tengas instalados. Solo instala skills (no agentes ni hooks). Usa `--copy` si tu sistema no permite symlinks y `-g` para instalarlas globalmente en lugar de por proyecto.

### Actualizar y desinstalar

```bash
/plugin marketplace update
```

Refresca el catalogo. Despues:

```bash
/plugin update core@ai-skills
```

Solo llega una version nueva cuando `version` sube en el `plugin.json` correspondiente.

```bash
/plugin uninstall core@ai-skills
```

```bash
/plugin marketplace remove ai-skills
```

## Skills

Los nombres de las tablas son los cortos; con el plugin instalado se invocan como `/<plugin>:<skill>` en Claude Code y `$<skill>` en Codex.

**Activacion:**

- **Contextual + explicita** — el runtime puede activarla cuando detecta la situacion descrita, y ademas se puede invocar a mano. Es la politica de las 30 skills.

### `core` — desarrollo general

| Skill | Activacion | Proposito |
|---|---|---|
| [`optimize`](./plugins/core/skills/optimize/SKILL.md) | Contextual + explicita | Auditoria de contexto, latencia, costo y delegacion innecesaria |
| [`brainstorm`](./plugins/core/skills/brainstorm/SKILL.md) | Contextual + explicita | Diseno antes de implementar: preguntas una a una, 2-3 enfoques con tradeoffs, spec escrita y auto-revisada |
| [`plan`](./plugins/core/skills/plan/SKILL.md) | Contextual + explicita | Convierte una spec aprobada en tareas de 2-5 minutos con codigo real, comandos y output esperado. Cero placeholders |
| [`tdd`](./plugins/core/skills/tdd/SKILL.md) | Contextual + explicita | RED-GREEN-REFACTOR para cambios de comportamiento comprobables; fallback verificable cuando no hay harness viable |
| [`debug`](./plugins/core/skills/debug/SKILL.md) | Contextual + explicita | Debugging en 4 fases con rastreo de causa raiz; regla de los 3 intentos |
| [`verify`](./plugins/core/skills/verify/SKILL.md) | Contextual + explicita | Ninguna afirmacion de exito sin ejecutar la verificacion y leer el output |
| [`execute`](./plugins/core/skills/execute/SKILL.md) | Contextual + explicita | Ejecuta un plan por dependencias, con especialistas opcionales, fallback local y revision de spec/calidad |
| [`orchestrate`](./plugins/core/skills/orchestrate/SKILL.md) | Contextual + explicita | Coordina manager y workers con routing por riesgo, contratos acotados, resultados estructurados y escalamiento limitado |
| [`review`](./plugins/core/skills/review/SKILL.md) | Contextual + explicita | Code review con severidades (critico / importante / menor) y manejo de feedback sin sycophancy |
| [`parallel`](./plugins/core/skills/parallel/SKILL.md) | Contextual + explicita | Despacha agentes en paralelo para problemas independientes entre si |
| [`secure`](./plugins/core/skills/secure/SKILL.md) | Contextual + explicita | Analisis de seguridad: secrets, injection, auth, crypto, infra. Modo `quick` (solo diff) o `full` (proyecto). Incluye `scan-secrets.py` sin dependencias |
| [`codegraph`](./plugins/core/skills/codegraph/SKILL.md) | Contextual + explicita | Knowledge graph del proyecto: extraccion deterministica (Python via `ast`, 16 lenguajes via regex), comunidades, tags de confianza, y `query`/`path`/`explain` sin releer codigo. Zero deps, incremental, `codegraph-out/` committeable |
| [`humanize`](./plugins/core/skills/humanize/SKILL.md) | Contextual + explicita | Diagnostico (`review`) y reescritura (`rewrite`) de texto generado por IA, en espanol e ingles |

### `android`

| Skill | Activacion | Proposito |
|---|---|---|
| [`android-arch`](./plugins/android/skills/android-arch/SKILL.md) | Contextual + explicita | Valida boundaries de Clean Architecture (domain / data / presentation) |
| [`bitmap-safety`](./plugins/android/skills/bitmap-safety/SKILL.md) | Contextual + explicita | Audita pipelines de imagen: memoria, threading, manejo de errores |
| [`room-audit`](./plugins/android/skills/room-audit/SKILL.md) | Contextual + explicita | Audita seguridad de datos con Room: migraciones, schema, data safety |
| [`ml-ondevice`](./plugins/android/skills/ml-ondevice/SKILL.md) | Contextual + explicita | Integracion de modelos ML on-device: seleccion de framework y runtime |

### `image`

| Skill | Activacion | Proposito |
|---|---|---|
| [`image-algo`](./plugins/image/skills/image-algo/SKILL.md) | Contextual + explicita | Diseno de algoritmos de imagen: hashing perceptual, similitud, clustering |
| [`image-pipeline`](./plugins/image/skills/image-pipeline/SKILL.md) | Contextual + explicita | Arquitectura de pipelines multi-paso: stages, memoria, concurrencia, errores, cache |
| [`image-studio`](./plugins/image/skills/image-studio/SKILL.md) | Contextual + explicita | Maneja la app Image Studio por comandos: quitar fondo, editar, semitonos DTF, vectorizar y exportar con aprobacion previa. Requiere la app 0.16.0 o superior en Windows |

### `design`

| Skill | Activacion | Proposito |
|---|---|---|
| [`design-system`](./plugins/design/skills/design-system/SKILL.md) | Contextual + explicita | Design Read en una linea, modo por superficie (persuadir / operar / leer / experimentar), estilo, paleta, tipografia, espaciado, motion y reglas de stack desde el catalogo; persiste `PRODUCT.md` (verdad del producto, nunca se sobreescribe), `MASTER.md` (look) y overrides por pantalla |
| [`ui-review`](./plugins/design/skills/ui-review/SKILL.md) | Contextual + explicita | Auditoria de solo lectura: primero el detector determinista (`detect.py`), despues el agente para lo que un regex no ve (contraste efectivo, orden de lectura, estados, composicion segun el modo). Reporte con severidades y `archivo:linea` |
| [`ui-tokens`](./plugins/design/skills/ui-tokens/SKILL.md) | Contextual + explicita | Traduce `MASTER.md` a codigo: `Theme.kt`/`Color.kt`/`Type.kt` en Compose o `tokens.css` + tema Tailwind en web, con test de contraste primero (`/tdd`) |

### `repo-ops`

| Skill | Activacion | Proposito |
|---|---|---|
| [`git-identity`](./plugins/repo-ops/skills/git-identity/SKILL.md) | Contextual + explicita | Auditoria y setup de identidades git separadas (4 capas: `includeIf`, shell guards, pre-commit, SSH). Soporta mismo host con aliases SSH |
| [`windows-symlink`](./plugins/repo-ops/skills/windows-symlink/SKILL.md) | Contextual + explicita | Audita, habilita y repara soporte de symlinks en Windows (Developer Mode, `core.symlinks`, recuperacion de checkouts) |
| [`browser-control`](./plugins/repo-ops/skills/browser-control/SKILL.md) | Contextual + explicita | Control del Chrome real del usuario via CDP: navegacion, screenshots, clicks, teclado, JS, tabs. Un WebSocket, sin frameworks; helpers Python autocontenidos |

### `clone`

| Skill | Activacion | Proposito |
|---|---|---|
| [`clone-recon`](./plugins/clone/skills/clone-recon/SKILL.md) | Contextual + explicita | Desarma una app Android o Windows instalada: captura screenshot y arbol de UI por pantalla y arma flujos, modelo de datos y matriz de features |
| [`clone-arch`](./plugins/clone/skills/clone-arch/SKILL.md) | Contextual + explicita | Elige el stack con una matriz ponderada, define el esquema y el orden de construccion |
| [`clone-build`](./plugins/clone/skills/clone-build/SKILL.md) | Contextual + explicita | Construye pantalla por pantalla y compara cada una contra el original como definicion de terminado |
| [`clone-diff`](./plugins/clone/skills/clone-diff/SKILL.md) | Contextual + explicita | Feature score, score de arbol de UI por pantalla, pasos por flujo y veredicto (incompleto, usable, completo) |

## Agentes

| Agente | Runtime | Proposito |
|---|---|---|
| [`prompt-artist`](./plugins/core/agents/prompt-artist.md) | Claude Code (plugin `core`) | Transforma ideas en prompts narrativos para generacion de imagenes (Gemini, DALL-E, Midjourney, Stable Diffusion). Formula de 7 componentes con pesos por dominio; anexos en [`references/prompt-artist/`](./plugins/core/references/prompt-artist/) |
| [`reviewer`](./plugins/core/agents/reviewer.md) | Claude Code (plugin `core`) | Revisor opcional de solo lectura para correccion, regresiones, tests y seguridad |
| [`security-auditor`](./plugins/core/agents/security-auditor.md) | Claude Code (plugin `core`) | Auditor opcional de seguridad de solo lectura por area (code, infra, deps) |
| [`ui-reviewer`](./plugins/design/agents/ui-reviewer.md) | Claude Code (plugin `design`) | Auditor opcional de UI de solo lectura para Compose y web |
| [`prompt_artist`](./.codex/agents/prompt-artist.toml) | Codex | Equivalente de `prompt-artist` como agente custom de Codex |
| [`reviewer`](./.codex/agents/reviewer.toml) | Codex | Equivalente de `reviewer`; backend de `$review` |
| [`security_auditor`](./.codex/agents/security-auditor.toml) | Codex | Equivalente de `security-auditor`; backend de `$secure` |
| [`ui_reviewer`](./.codex/agents/ui-reviewer.toml) | Codex | Equivalente de `ui-reviewer`; backend de `$ui-review` |
| [`task_implementer`](./.codex/agents/task-implementer.toml) | Codex | Especialista opcional para una tarea acotada; `execute` tambien funciona sin el |
| [`harness_explorer`](./.codex/agents/harness-explorer.toml) | Codex | Explorer Luna de solo lectura para contratos de bajo riesgo |
| [`harness_implementer`](./.codex/agents/harness-implementer.toml) | Codex | Worker Terra para una implementacion acotada y verificable |
| [`harness_reviewer`](./.codex/agents/harness-reviewer.toml) | Codex | Reviewer Terra de solo lectura para correccion, seguridad y regresiones |

Los agentes de Claude Code son de solo lectura por definicion (`tools` sin `Write`/`Edit`), asi que un review o una auditoria nunca modifica el codigo.

## Hooks

Los hooks corren automaticamente en eventos del runtime. El plugin `core` los trae para Claude Code; `.codex/` los trae para Codex. Misma politica, dos implementaciones.

| Evento | Claude Code (plugin `core`) | Codex (`.codex/hooks/codex_hooks.py`) | Que hace |
|---|---|---|---|
| SessionStart | [`session-context.sh`](./plugins/core/hooks/session-context.sh) | `session-context` | Muestra branch, ultimos commits y archivos sin commit al iniciar |
| PreToolUse | [`block-env-access.sh`](./plugins/core/hooks/block-env-access.sh) | `pre-tool-policy` | Bloquea leer, escribir, redirigir, `source`, `cp`/`mv` sobre `.env*`. Permite `.env.example`, `.env.sample`, `.env.template`. En Codex ademas bloquea comandos destructivos de git |
| SubagentStop | No aplica | `subagent-stop` | Exige `RESULT_ENVELOPE` JSON valido a los perfiles `harness_*` antes de permitir que terminen |
| PostToolUse | [`detect-ui.sh`](./plugins/design/hooks/detect-ui.sh) (plugin `design`) | `ui-detect` | Tras `Edit`/`Write` (o `apply_patch`) sobre `.kt`, `.tsx`, `.vue`, `.html`, `.css`..., corre [`detect.py`](./plugins/design/scripts/detect.py): 24 reglas deterministas (color literal, `contentDescription = null`, `outline: none` sin `:focus-visible`, `<img>` sin `alt`, eyebrows de mas, easing con rebote...) y devuelve los hallazgos como contexto adicional. Nunca bloquea; se suprime en linea con `design-detect: ignore <regla>` |

Los hooks de Claude Code se registran en el `hooks/hooks.json` de cada plugin ([`core`](./plugins/core/hooks/hooks.json), [`design`](./plugins/design/hooks/hooks.json)) y se suman a los que el proyecto ya tenga en su `settings.json`. Los de Codex se registran en [`.codex/hooks.json`](./.codex/hooks.json) con `command` y `commandWindows` separados para no asumir un binario fijo de Python.

### Harness manager-worker

La skill `orchestrate` define contratos portables y los perfiles `harness_*` aplican el routing de
Codex. El manager puede validar un contrato, obtener la ruta y comprobar el resultado con:

```bash
python plugins/core/skills/orchestrate/scripts/harness.py validate-task <task.json>
python plugins/core/skills/orchestrate/scripts/harness.py route <task.json>
python plugins/core/skills/orchestrate/scripts/harness.py validate-result <task.json> <result.json>
```

El router devuelve `explorer`, `implementer` u `orchestrator`. Los workers `harness_*` deben terminar
con `RESULT_ENVELOPE:` y JSON valido; `SubagentStop` pide otra pasada si el sobre falta o es
invalido. El hook valida solo la estructura del sobre; el manager ejecuta `validate-result` para
comprobar el alcance contra el contrato. El diff, las pruebas y la aceptacion final siguen bajo
responsabilidad del manager.

## Flujos de trabajo

### Desarrollo general

```
/core:brainstorm  -->  /core:plan  -->  /core:execute (aplica tdd por tarea)
                                              |
                                        /core:review  -->  /core:verify  -->  merge
```

### Debugging

```
/core:debug  -->  tdd (test que reproduce el bug)  -->  /core:verify
```

### Features de imagen

```
/image:image-algo      -->  /image:image-pipeline  -->  /core:plan  -->  /core:execute
/android:ml-ondevice   -->  /image:image-pipeline  -->  /core:plan  -->  /core:execute
```

### Interfaces (Compose o web)

```
/design:design-system  -->  /core:plan  -->  /core:execute (+ /design:ui-tokens)  -->  /design:ui-review  -->  /core:verify
   (MASTER.md)              (pantallas)       (tokens con test de contraste)          (auditoria a11y/UX)
```

`PRODUCT.md` (audiencia, contexto, voz, superficies y su modo) y `MASTER.md` (look) viven en el proyecto consumidor (`design-system/<proyecto>/`) y son la fuente de verdad que `plan`, `execute` y `ui-tokens` leen antes de tocar UI. Con el plugin instalado, cada edicion de un archivo de UI pasa por el detector determinista. Consultas puntuales al catalogo: `python plugins/design/scripts/search.py "<terminos>" --domain ux` o `--stack compose`; escaneo manual: `python plugins/design/scripts/detect.py <ruta>`.

### Auditorias

```
/android:android-arch     boundaries de Clean Architecture
/android:bitmap-safety    memoria, threading y errores en pipelines de imagen
/android:room-audit       migraciones, schema, data safety
/core:secure quick        solo archivos cambiados (antes de commit/PR)
/core:secure full         proyecto completo (antes de release)
```

### Texto

```
/core:humanize review [archivo o texto]     diagnostico sin modificar
/core:humanize rewrite [archivo o texto]    reescritura completa
```

### Knowledge graph

```
/core:codegraph build [ruta]            construye o actualiza el grafo (incremental)
/core:codegraph query [ruta] "..."      responde desde el grafo
/core:codegraph path [ruta] "A" "B"     camino mas corto entre dos conceptos
/core:codegraph explain [ruta] "X"      un nodo y todas sus conexiones
```

### Entorno

```
/repo-ops:git-identity           auditar cuentas git
/repo-ops:git-identity setup     configurar separacion de cuentas
/repo-ops:windows-symlink        auditar symlinks en Windows (setup | repair)
/repo-ops:browser-control [tarea]
```

En Codex, sustituye `/<plugin>:` por `$`.

## Estructura del repositorio

```
.claude-plugin/marketplace.json     catalogo para Claude Code
.agents/plugins/marketplace.json    catalogo para Codex (mismos plugins y fuentes)
plugins/
  core/
    .claude-plugin/plugin.json      manifest para Claude Code (name, version, description)
    plugin.json                     manifest portable (estandar Agent Plugins), mismo contenido
    skills/<skill>/
      SKILL.md                      instrucciones + frontmatter
      agents/openai.yaml            politica de invocacion para Codex
      references/                   anexos que se cargan on-demand
      scripts/                      scripts de la skill (Python sin deps, PowerShell)
    agents/*.md                     agentes de Claude Code (prompt-artist, reviewer, security-auditor)
    evals/<caso>/                   suite de evals: prompt.md + graders/
    references/prompt-artist/       anexos del agente (fuera de agents/, que solo admite agentes)
    hooks/hooks.json                registro de hooks + scripts .sh
  design/
    data/*.csv, data/stacks/*.csv   catalogo UI/UX (estilos, paletas, tipografia, guias, motion, reglas por stack)
    scripts/catalog.py, search.py   indice BM25 sin dependencias, generador de PRODUCT.md/MASTER.md, calculo de contraste
    scripts/detect.py               detector determinista (24 reglas compose/web) usado por el hook y por ui-review
    hooks/hooks.json, detect-ui.sh  PostToolUse: corre detect.py tras editar archivos de UI
    agents/ui-reviewer.md           auditor de UI de solo lectura
  android/  image/  repo-ops/       misma estructura, sin agentes ni hooks
.codex/
  agents/*.toml                     agentes custom de Codex
  config.toml                       settings de subagentes
  hooks.json                        registro de hooks nativos
  hooks/codex_hooks.py              handlers multiplataforma
.claude/settings.json               dogfooding: este repo instala sus propios plugins
tests/                              validacion de manifests, layout de skills, hooks y scanner
docs/architecture.md                fuente unica, desarrollo vivo y presupuesto de contexto
docs/model-selection.md             criterio y pins de agentes Codex
docs/global-install.md              instalacion global portable, seguridad y duplicados
docs/repo-workflow.md               gitflow, versiones y checklist de PR
AGENTS.md                           reglas concisas de trabajo del repo
CLAUDE.md                           adaptador de contexto para Claude Code
```

## Contribuir

Las reglas completas estan en [`AGENTS.md`](./AGENTS.md). Resumen operativo:

### Anadir una skill

1. Crear `plugins/<plugin>/skills/<nombre>/SKILL.md` con frontmatter:
   - `name` igual al directorio, `description` que diga **cuando** usarla.
   - Sin `disable-model-invocation: true`: las skills se activan de forma automatica, asi que la `description` debe acotar cuando aplica.
2. Crear `agents/openai.yaml` en la skill con `allow_implicit_invocation: true`.
3. Mantener `SKILL.md` por debajo de 500 lineas; anexos a `references/`, scripts a `scripts/`.
4. Referenciar archivos propios con enlaces relativos al directorio de la skill, nunca con rutas de una instalacion concreta.
5. Subir `version` en `plugins/<plugin>/.claude-plugin/plugin.json`, `plugins/<plugin>/plugin.json` y en la entrada del marketplace de Claude Code. El catalogo Codex toma la version del manifest portable.
6. Actualizar las tablas de este README.

### Verificar antes de abrir PR

```bash
python -m unittest discover -s tests
```

```bash
claude plugin validate .
```

```bash
claude --plugin-dir ./plugins/<plugin>
```

### Evals: medir si las skills se activan

`plugins/core/evals/` contiene casos positivos de activacion e invocacion por nombre, casos negativos contra sobreactivacion y un caso de fallback sin subagentes. Cada caso usa `prompt.md` y uno o mas `graders/*.md` sobre invocacion o resultado.

```bash
cd plugins/core
```

```bash
claude plugin eval . --runs 3
```

Cada caso corre con el plugin y sin el; la columna `Δ` dice cuanto aporta el plugin. Un `Δ` cercano a cero con `skill-fired` fallando significa que la `description` de la skill no dispara con frases naturales: ese es el momento de reescribirla. Los resultados van a `evals/results/` (ignorado por git). Requiere una version de Claude Code que incluya `claude plugin eval`.

Los tests comprueban que los dos marketplaces listan los mismos plugins con la misma version, que cada plugin tiene sus dos manifests en sync, que `agents/` solo contiene agentes, que los hooks apuntan a scripts existentes, que cada skill tiene `openai.yaml` coherente, que ningun `SKILL.md` supera las 500 lineas ni referencia capas antiguas, que los agentes `reviewer` y `security-auditor` existen en ambos runtimes y que cada caso de eval tiene prompt y graders validos.

### Flujo git

Gitflow con `main` (publicado) y `develop` (integracion). Ramas `feature/`, `fix/`, `docs/` desde `develop`; PR con squash hacia `develop`; publicacion con merge commit `develop → main`. Commits en Conventional Commits, en espanol, sin atribucion de asistentes. Un usuario solo recibe un plugin nuevo cuando llega a `main`, porque el marketplace apunta ahi.

## Solucion de problemas

| Sintoma | Causa probable | Solucion |
|---|---|---|
| `/plugin install core@ai-skills` no encuentra el plugin | El marketplace no esta registrado o esta desactualizado | `/plugin marketplace add jhanva/ai-skills` y luego `/plugin marketplace update` |
| Instale el plugin pero no veo `/core:...` en `/help` | Los plugins se cargan al inicio de sesion | `/reload-plugins` o reiniciar Claude Code |
| Hice `git pull` y no cambio nada | La version del plugin no subio, o no actualizaste | `/plugin update core@ai-skills`; si desarrollas, usa `--plugin-dir` |
| `--plugin-dir ./plugins` carga cero plugins | Cargar una carpeta de plugins requiere 2.1.265+ | Una bandera por plugin: `--plugin-dir ./plugins/core` |
| Edite una skill local pero Codex sigue viendo la anterior | La instalacion del marketplace usa cache | Usar `scripts/link-user-skills.py` para desarrollo vivo y abrir una sesion nueva |
| Un hook de `.env` bloquea un comando legitimo | El patron cubre `.env*` salvo `.example`/`.sample`/`.template` | Renombrar el archivo a uno de los sufijos permitidos o ejecutar el comando fuera del agente |
| Tengo mi propio `prompt-artist` en `.claude/agents/` | Los agentes del proyecto tienen prioridad sobre los del plugin | Borrar la copia local para usar la del plugin |

## Repos relacionados

Las skills, agentes y hooks de **game development** (Godot 4, pixel art, Aseprite, produccion por sprints) viven en [`gamedev-skills`](https://github.com/jhanva/gamedev-skills). Se usan junto con `core` de este repo:

```bash
claude --add-dir /ruta/a/gamedev-skills
```

## Principios

1. **Disenar donde hay decisiones** — `brainstorm` para alcance ambiguo o tradeoffs reales
2. **Probar comportamiento** — `tdd` cuando existe un harness viable
3. **No adivinar fixes** — `debug` con causa raiz primero
4. **No decir "listo" sin evidencia** — `verify` antes de reportar
5. **No confiar en reportes de subagentes** — verificar independientemente
6. **No referenciar origenes externos** — el contenido se presenta como propio

## Ahorro de tokens

Las reglas de `AGENTS.md` mantienen el contexto acotado. La skill explicita `optimize` audita
flujos que necesiten una reduccion adicional:

| Tecnica | Efecto esperado |
|---|---|
| Filtrar output de comando con pipes | Menos ruido en contexto |
| Delegar solo tareas independientes | Menos coordinacion y duplicacion |
| Elegir capacidades segun riesgo | Mejor relacion calidad/costo |
| Cargar referencias bajo demanda | Menor contexto inicial |

Los beneficios se miden cuando haya telemetria; el repo no publica cifras de ahorro sin una prueba reproducible.

## Licencia

Uso personal.
