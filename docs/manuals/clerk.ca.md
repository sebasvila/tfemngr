# Manual de gestió acadèmica — OficinaTFE

**Estat:** Esborrany per revisar  
**Públic:** Administratiu (`CLERK_PLAIN`) i Administrador de gestió acadèmica (`CLERK_ADMIN`)  
**Abast:** Accés, visió general, Secretaria acadèmica, matrícula, lliuraments i aprovació per a defensa, importacions CSV, tribunals, planificació, substitucions, persones, referències i configuració<br>
**Versió:** 23 de desembre de 2026<br>
**Idioma:** Català

Aquest manual descriu les tasques habituals del personal de gestió acadèmica que treballa amb OficinaTFE. Està adreçat als dos rols de gestió: l'**Administratiu** (`CLERK_PLAIN`) i l'**Administrador de gestió acadèmica** (`CLERK_ADMIN`). Les operacions que pot fer l'Administratiu també les pot fer l'Administrador de gestió acadèmica; les operacions reservades a l'Administrador es marquen de manera explícita al llarg del manual.

> **Nota d'abast.** Aquest manual cobreix la consulta i la gestió operativa de l'àmbit acadèmic: tasques de Secretaria acadèmica, inscripció, elegibilitat, matrícula, lliuraments i aprovació per a defensa, importacions CSV, tribunals, planificació de defenses, substitucions, directori, dades de referència i configuració. També explica l'estat operatiu dels lliuraments, la caducitat de les matrícules per termini, el dossier i el registre d'accés. No inclou l'operativa de la gestió d'ofertes i sol·licituds (professorat), la revisió i aprovació dels lliuraments (director o tutor i Vicedegà), la confidencialitat ni la decisió d'incidències (Vicedegà), l'avaluació final del tribunal, l'administració d'esquemes d'avaluació (superusuari) ni les operacions exclusives del superusuari; se n'expliquen només el lloc en el circuit i els límits que us afecten.

> **Sobre els rols.** L'Administratiu és el rol bàsic del perfil PAS. L'Administrador de gestió acadèmica és una responsabilitat opcional del mateix perfil PAS; afegeix capacitats de correcció, govern de persones, referències, substitucions i planificació avançada. El superusuari no forma part d'aquest manual.

> **Sobre les captures.** Les figures utilitzen dades de demostració. Els noms, títols i dates serveixen per il·lustrar el circuit i no corresponen a expedients reals.

<div class="revision-legend">

**Historial de revisions.** La taula següent recull el registre complet de revisions.

</div>

| # | Data | Canvi |
|---|---|---|
| 15 | 2026-12-23 | Unificada la terminologia catalana a «director o tutor» als esquemes d'avaluació, l'avaluació i el dossier. |
| 14 | 2026-12-22 | Substituït «Espai TFE» per «OficinaTFE» al títol del manual. |
| 13 | 2026-12-22 | Convertit el diagrama de la Figura 2 en un diagrama de seqüència amb carrils per rol, en el mateix estil que la Figura 1. |
| 12 | 2026-12-22 | Reordenat el diagrama del circuit ordinari per situar l'assignació de tribunal i la planificació just després de la matrícula. |
| 11 | 2026-12-22 | Actualitzat el manual amb la Fase 3: estat del lliurament i la revisió al detall del treball, registre d'accés per a l'Administrador, terminis i caducitat automàtica de les matrícules, cancel·lació de cites i elegibilitat per a la convocatòria addicional, aprovació excepcional del Vicedegà, dossier i substitucions, nous avisos, recordatoris i glossari; afegides captures del bloc d'estat del lliurament i del registre d'accés, i renumerades les figures. |
| 10 | 2026-12-18 | Explicats a l'apartat 7.1 els valors d'**Abast** (**Convocatòria** o **Matrícula única**) i **Disparador** (**Principal**, **Matrícula tardana**, **Convocatòria addicional** o **Substitució**), i les combinacions possibles. |
| 9 | 2026-12-18 | Aclarit on es veu una tongada a la interfície: el detall de l'execució només mostra estat, recomptes i diagnòstics, mentre que **Tribunals** i **Defenses** mostren el resultat acumulat de la convocatòria sense agrupar per execució; afegida la pregunta freqüent corresponent. |
| 8 | 2026-12-18 | Aclarit el vocabulari dels objectes de les execucions: el text explica amb «treballs» què assigna o planifica cada execució i reserva **Objectius** per a l'etiqueta de pantalla. |
| 7 | 2026-12-18 | Revisada la terminologia d'execucions i tongades: l'execució és cada vegada que s'executa l'assignació o la planificació, i la tongada és el resultat que produeix; explicades les execucions successives, el caràcter additiu de les tongades de tribunals i el recàlcul de les defenses provisionals; renumerats els subapartats 3.3–3.7 com a 3.4–3.8. |
| 6 | 2026-12-17 | Revisada la terminologia de matrícula: substituït el terme intern anterior per «matrícula» i «treball matriculat» en el text, els diagrames, les taules, el glossari i les etiquetes de pantalla afectades. |
| 5 | 2026-12-17 | Afegides set captures parcials de pantalles de gestió (Secretaria acadèmica, fets oficials, importacions CSV, tribunals, substitucions, planificació i disponibilitat) amb peus de figura. |
| 4 | 2026-12-17 | Afegit el subapartat 3.2 amb els actors del procediment i les seves funcions; renumerats els subapartats 3.2–3.6 com a 3.3–3.7. |
| 3 | 2026-12-17 | Afegit el capítol 3 amb el circuit principal, els estats del treball, els procediments secundaris (incidències, canvis de tribunal, matrícula tardana i addicional, correccions i cancel·lacions) i diagrames de flux; numeració de capítols actualitzada. |
| 2 | 2026-12-17 | Afegit context del procediment i explicacions funcionals: rols, fases, efectes de cada decisió, relació entre pantalles i criteris d'actuació per a cada rol. |
| 1 | 2026-12-17 | Document nou. Primera versió catalana del manual de gestió acadèmica. |

## 1. Com llegir aquest manual

El manual està organitzat per tasques, no per pantalles. El capítol 3 dona la visió completa del procediment i dels circuits secundaris; els capítols següents detallen cada pantalla i cada tasca. Cada apartat indica quan cal actuar, què s'ha de fer a l'aplicació, quines conseqüències té i què cal fer si alguna cosa no funciona.

Els noms en **negreta** són les etiquetes que veieu a la pantalla. Els termes i els estats s'expliquen al glossari final.

A més dels passos, cada funcionalitat important inclou un bloqueig **Com funciona** que explica per què existeix, qui hi intervé, quines conseqüències tenen les decisions i com es relaciona amb la resta del circuit. Aquest context us ajuda a interpretar per què una acció no apareix, per què una dada és de només consulta i qui ha de continuar el procediment.

### 1.1 Marcadors de rol

Al llarg del manual trobareu tres marcadors visuals:

<div class="role-scope is-all"><span class="role-chip role-chip-all">Tots dos</span> Operació que poden fer tant l'<strong>Administratiu</strong> com l'<strong>Administrador de gestió acadèmica</strong>.</div>

<div class="role-scope is-admin"><span class="role-chip role-chip-admin">Només administrador</span> Operació reservada a l'<strong>Administrador de gestió acadèmica</strong> (i al superusuari, quan s'indica). L'Administratiu no la pot completar.</div>

<div class="role-scope is-super"><span class="role-chip role-chip-super">Només superusuari</span> Operació reservada al superusuari. L'Administrador de gestió acadèmica no la pot completar; en les pantalles de consulta compartides pot veure la configuració, però no modificar-la. Els esquemes d'avaluació no són accessibles als rols de gestió.</div>

Si l'aplicació mostra una acció però la rebutja amb un missatge de permisos, comproveu el rol del compte abans de repetir-la.

### 1.2 Resum de disponibilitat

| Àmbit o operació | Disponibilitat |
|---|---|
| **Inici**, **Visió general del TFE**, **Secretaria acadèmica**, **Tribunals** i **Planificació** | <span class="role-chip role-chip-all">Tots dos</span> |
| **Detall del treball**: bloc **Estat del lliurament i la revisió** | <span class="role-chip role-chip-all">Tots dos</span> |
| **Registre d'accés al lliurament** | <span class="role-chip role-chip-admin">Només administrador</span> |
| **Esquemes d'avaluació** | <span class="role-chip role-chip-super">Només superusuari</span> |
| **Directori** i **Dades de referència**: consulta | <span class="role-chip role-chip-all">Tots dos</span> |
| **Directori** i **Dades de referència**: creació i edició | <span class="role-chip role-chip-admin">Només administrador</span> |
| **Substitucions de tribunals**, **Política de persones**, **Franges de defensa** i **Cua de sortida** | <span class="role-chip role-chip-admin">Només administrador</span> |
| **Configuració**: consulta | <span class="role-chip role-chip-admin">Només administrador</span> |
| **Configuració**: edició, MFA, restabliment de MFA i contrasenya temporal | <span class="role-chip role-chip-super">Només superusuari</span> |

Les diferències més habituals dins de cada tasca són:

- **Secretaria acadèmica:** tots dos rols poden completar inscripcions, registrar l'elegibilitat inicial i confirmar matrícules. Corregir la inscripció, corregir l'elegibilitat, concedir elegibilitat en una matrícula manual i cancel·lar una matrícula són operacions de només administrador.
- **Importacions CSV:** tots dos rols poden carregar i aplicar lots. El rebuig d'inscripcions dins d'un lot CSV és de només administrador, i les correccions sempre es fan pel detall del treball, no per CSV.
- **Planificació:** tots dos rols poden sol·licitar execucions de la planificació de defenses, consultar-les, confirmar una defensa provisional, moure-la o cancel·lar-la. Confirmar el pla complet d'una execució, reprogramar una defensa confirmada i cancel·lar una defensa confirmada són de només administrador.
- **Tribunals:** tots dos rols poden executar l'assignació i consultar-la. Les substitucions de tribunal són de només administrador.
- **Lliuraments:** tots dos rols poden consultar el bloc **Estat del lliurament i la revisió** del detall del treball, però no tenen accés al contingut dels fitxers, les comprovacions, l'avaluació ni l'informe privat. Només l'Administrador de gestió acadèmica pot obrir el **Registre d'accés al lliurament**. Cap dels dos rols no pot revisar, avaluar ni aprovar un lliurament.
- **Esquemes d'avaluació:** només el superusuari els pot crear, editar i activar. Els rols de gestió no hi tenen accés des de la interfície.

## 2. Accés, navegació i compte

### 2.1 Entrada

<div class="role-scope is-all"><span class="role-chip role-chip-all">Tots dos</span> L'accés és comú als dos rols.</div>

Entreu amb l'**identificador corporatiu** i la contrasenya. El primer accés es fa amb l'enllaç d'activació i el canvi de contrasenya. Si heu perdut l'accés, feu servir **Primer accés o contrasenya oblidada**.

L'**autenticació de doble factor (MFA)** és obligatòria per als comptes amb rol d'**Administrador de gestió acadèmica**. Els comptes d'**Administratiu** la poden tenir requerida o no segons la configuració del compte. Si el vostre compte requereix MFA, l'aplicació us demanarà configurar-la en el primer accés i després un codi de sis dígits a cada inici de sessió. No podeu activar-la ni desactivar-la vosaltres mateixos.

Podeu canviar l'idioma amb el selector de la barra superior. La preferència es desa al compte i es conserva entre sessions.

### 2.2 Menú de gestió acadèmica

Al menú lateral veieu les seccions següents:

| Secció | Per a què serveix | Disponibilitat |
|---|---|---|
| **Inici** | Resum de les accions pendents, especialment les inscripcions pendents. | <span class="role-chip role-chip-all">Tots dos</span> |
| **Visió general del TFE** | Consulta global i de només lectura d'ofertes obertes i treballs en curs. | <span class="role-chip role-chip-all">Tots dos</span> |
| **Secretaria acadèmica** | Tasques d'inscripció, baixada de fitxers de candidats i accés a les importacions CSV. | <span class="role-chip role-chip-all">Tots dos</span> |
| **Planificació** | Execucions de planificació i calendari de defenses. | <span class="role-chip role-chip-all">Tots dos</span> |
| **Tribunals** | Assignació de tribunals, execucions de l'assignació i consulta de tribunals actius. | <span class="role-chip role-chip-all">Tots dos</span> |
| **Substitucions de tribunals** | Cua de substitucions pendents, reintents i rebuigs. | <span class="role-chip role-chip-admin">Només administrador</span> |
| **Directori** | Consulta de persones, perfils i accés; edició per a l'administrador. | <span class="role-chip role-chip-all">Tots dos</span> / <span class="role-chip role-chip-admin">edició només administrador</span> |
| **Dades de referència** | Cursos, períodes, titulacions, àrees de coneixement, aules i convocatòries. | <span class="role-chip role-chip-all">Tots dos</span> / <span class="role-chip role-chip-admin">edició només administrador</span> |
| **Política de persones** | Accés de l'estudiantat a les sol·licituds d'oferta i exclusions de disponibilitat. | <span class="role-chip role-chip-admin">Només administrador</span> |
| **Franges de defensa** | Patró de franges, generació de franges i bloqueig d'aules. | <span class="role-chip role-chip-admin">Només administrador</span> |
| **Cua de sortida** | Estat dels correus transaccionals, reintents i correu de prova. | <span class="role-chip role-chip-admin">Només administrador</span> |
| **Configuració** | Consulta de política d'ofertes, retenció i signatura dels correus. | <span class="role-chip role-chip-admin">Només administrador</span> / <span class="role-chip role-chip-super">edició només superusuari</span> |
| **Compte** | Resum del compte, contrasenya i seguretat. | <span class="role-chip role-chip-all">Tots dos</span> |

El botó **Importacions CSV** no apareix al menú lateral: s'obre des de **Secretaria acadèmica**. El superusuari també veu **Esquemes d'avaluació** a les seccions d'administració; aquesta pantalla no és accessible per als dos rols de gestió.

### 2.3 Compte i seguretat

Des de **Compte** podeu consultar el resum del compte, els perfils i els rols actius, l'últim accés i l'estat de la contrasenya i de l'MFA. Per canviar la contrasenya, seleccioneu **Canvia la contrasenya** i seguiu la política de contrasenyes.

Si teniu un compte amb MFA obligatòria i encara no l'heu configurada, l'aplicació us ho indicarà com a **Configuració d'MFA pendent** i us demanarà completar-la abans de continuar.

No compartiu contrasenyes, codis de doble factor ni enllaços d'activació. Els avisos de seguretat i compte sempre arriben al titular del compte.

### 2.4 Rols i responsabilitats

Per entendre cada pantalla cal tenir present qui fa cada part del circuit:

| Rol o funció | Què fa en el circuit |
|---|---|
| **Professorat titular de l'oferta** | Director o tutor, i director o tutor actual del treball. Crea i publica l'oferta, decideix les sol·licituds, accepta l'acord automàticament en acceptar una sol·licitud, acompanya el treball i, quan arriba el lliurament, en fa les comprovacions, completa l'avaluació de la rúbrica i l'aprova per a defensa abans de la data límit. És el vostre interlocutor principal en sol·licituds, acord, inscripció i revisió del lliurament. |
| **Codirector i director extern** | Acompanyen la supervisió del treball. El codirector intern veu les ofertes i els treballs en mode de només lectura i pot consultar i descarregar les versions del lliurament sense revisar-les ni aprovar-les; el director extern i el codirector extern no tenen compte a l'aplicació i només reben els avisos que els corresponen. |
| **Estudiantat** | Sol·licita ofertes, accepta o rebutja l'acord, completa la matrícula oficial al seu expedient acadèmic i puja el lliurament del treball en versions immutables abans de la data límit. Els estats de la seva sol·licitud i del seu treball us ajuden a saber qui ha de fer el pas següent. |
| **Secretaria acadèmica** | Confirma o rebutja la inscripció i registra els fets acadèmics oficials: elegibilitat, matrícula i correccions. Els dos rols de gestió operen aquestes tasques a l'aplicació segons el seu nivell de permisos. |
| **Gestió acadèmica** | Manté les persones, les dades de referència, la disponibilitat del professorat, l'assignació de tribunals, la planificació de defenses i les substitucions. |
| **Vicedegà** | Revisa la confidencialitat de les ofertes, decideix les incidències dels tribunals i pot aprovar excepcionalment un lliurament amb motiu i auditoria. També consulta el dossier i el registre d'accés per funcions de supervisió. No forma part de les tasques diàries d'inscripció, matrícula, persones o planificació. |
| **Superusuari** | Gestiona els comptes i rols tècnics, la seguretat dels comptes, els esquemes d'avaluació (rúbriques del director o tutor), la configuració global i les operacions de manteniment. Les seves accions són límits que heu de conèixer quan una operació no és vostra. |

## 3. El procediment de cap a cap

Aquest capítol és el mapa general del procediment. Els capítols següents expliquen les pantalles i les operacions; aquest capítol explica com es connecten i per què una acció pot dependre d'un fet que s'ha registrat en una altra pantalla o per una altra persona.

El personal de gestió no fa totes les accions del circuit, però n'ha de conèixer l'ordre i les conseqüències. Un expedient no avança només perquè una pantalla ho permeti: cal que s'hagin registrat els fets anteriors, que el rol sigui el correcte i que la persona que ha de fer el pas següent hi pugui accedir. Per això, abans de repetir una operació, situeu l'expedient en el circuit i comproveu quin és el darrer fet vàlid.

### 3.1 Els objectes del circuit

| Objecte | Què representa | Qui el fa avançar |
|---|---|---|
| **Oferta** | Proposta de treball del professorat, amb títol, modalitat, titulacions, àmbits i direcció. Passa d'**Esborrany** a **Publicat** i, quan s'accepta una sol·licitud, a **Assignada**. Si demana confidencialitat, abans passa per **Revisió de confidencialitat**. | Professorat titular; Vicedegà si hi ha confidencialitat |
| **Sol·licitud** | Interès d'un estudiant per una oferta publicada. Mentre és pendent, l'estudiant no pot sol·licitar-ne una altra. | Estudiantat i professorat titular |
| **Treball** | Expedient individual que es crea quan s'accepta una sol·licitud. Concentra l'acord, la inscripció, la matrícula, els lliuraments, el tribunal i la defensa. | Professorat, estudiantat, Secretaria acadèmica i Gestió acadèmica |
| **Acord** | Acceptació de les condicions per la direcció o tutoria (automàtica en acceptar la sol·licitud) i per l'estudiantat. Sense totes dues parts no neix la tasca d'inscripció. | Professorat titular i estudiantat |
| **Inscripció** | Confirmació oficial de la Secretaria acadèmica que el treball queda reconegut a l'expedient acadèmic. | Secretaria acadèmica |
| **Elegibilitat** | Decisió permanent de la Secretaria acadèmica que permet matricular el treball en una convocatòria ordinària. | Secretaria acadèmica |
| **Matrícula de període** | Agrupa la matrícula d'un estudiant en un treball i període acadèmic. Pot contenir una matrícula ordinària o ordinària tardana i, si escau, una d'addicional. Només pot haver-hi una matrícula de període activa per estudiant. | Estudiantat (tràmit oficial), Secretaria acadèmica i Gestió acadèmica |
| **Matrícula** | Registre oficial de l'estudiantat en una convocatòria. Cada matrícula ordinària, tardana o addicional correspon a una convocatòria dins la matrícula de període. | Estudiantat (tràmit oficial) i Secretaria acadèmica o Gestió acadèmica (registre) |
| **Lliurament** | Conjunt de versions de la memòria i del material complementari presentades en una convocatòria. La versió activa és la que es revisa; les anteriors es conserven com a **Substituïda**. | Estudiantat (pujada) i director o tutor actual (revisió i aprovació) |
| **Aprovació per a defensa** | Decisió del director o tutor actual que bloqueja el lliurament i deixa el treball **Autoritzat per a defensa**. També pot ser excepcional, amb motiu i auditoria, per part del Vicedegà. | Director o tutor actual; Vicedegà en la via excepcional |
| **Dossier de defensa** | Projecció formada per la versió aprovada, l'informe privat congelat i les dades de defensa disponibles. No inclou l'avaluació del director o tutor ni les comprovacions. | Tribunal actual; Vicedegà i coordinador de titulació en supervisió |
| **Tribunal** | Conjunt estable de tres membres (**President**, **Primer vocal** i **Segon vocal**) assignat a un treball matriculat. | Gestió acadèmica |
| **Cita de defensa** | Data, hora i aula d'una defensa; pot ser **Provisional** o **Confirmada**. Només la confirmada és ferma. | Gestió acadèmica |

### 3.2 Els actors del procediment

Aquesta taula amplia la visió de rols del capítol 2 i recull el paper de cada actor dins del circuit. Un mateix compte pot acumular diversos rols, però cada rol té funcions i límits propis.

| Actor | Què és | Funcions en el procediment |
|---|---|---|
| **Professorat titular de l'oferta** | Director o tutor del treball, segons la modalitat, i director o tutor actual del lliurament. | Crea i publica l'oferta, decideix les sol·licituds, assumeix la seva part de l'acord en acceptar una sol·licitud, acompanya el treball i, quan arriba el lliurament, en fa les comprovacions, completa l'avaluació de la rúbrica i l'aprova per a defensa abans de la data límit. No confirma inscripcions ni matrícules. |
| **Codirector** | Col·laborador de la direcció en modalitat A, intern o extern. | Acompanya el treball i rep els avisos que li corresponen. Si és intern, consulta ofertes i treballs en mode de només lectura i pot consultar i descarregar les versions del lliurament sense revisar-les ni aprovar-les; si és extern, no té compte a l'aplicació. No decideix sol·licituds ni edita l'oferta. |
| **Director extern** | Direcció externa en modalitat B. | Acompanya el treball i consta a la supervisió, sense compte a l'aplicació; el tutor intern és el referent acadèmic i operatiu. |
| **Estudiantat** | Persona que cursa el TFE. | Sol·licita ofertes, accepta o rebutja l'acord, completa la matrícula oficial al seu expedient acadèmic i puja el lliurament del treball en versions immutables abans de la data límit. Només pot mantenir una sol·licitud activa i rep els avisos dels canvis d'estat. |
| **Secretaria acadèmica** | Oficina que confirma els actes acadèmics formals. | Confirma o rebutja la inscripció, registra la decisió d'elegibilitat, registra la confirmació de la matrícula i conserva la referència externa de l'expedient. Les tasques de secretaria s'operen amb els rols de gestió segons el seu nivell de permisos; les correccions de fets ja registrats requereixen l'Administrador de gestió acadèmica. |
| **Administratiu** (`CLERK_PLAIN`) | Rol bàsic del personal de gestió acadèmica. | Executa la gestió diària: consulta, inscripcions, elegibilitat inicial, matrícules, importacions CSV, assignació de tribunals, planificació, defensa provisional i consulta de l'estat operatiu dels lliuraments. No pot corregir fets registrats, gestionar persones o referències, accedir a substitucions o franges, confirmar plans complets, consultar el registre d'accés ni la configuració. |
| **Administrador de gestió acadèmica** (`CLERK_ADMIN`) | Responsabilitat opcional del personal de gestió acadèmica. | Afegeix correccions, govern de persones i perfils, dades de referència, substitucions, franges de defensa, confirmació de plans complets, reprogramació o cancel·lació de defenses confirmades, consulta del registre d'accés al lliurament, cua de sortida i consulta de configuració. Té MFA obligatòria i no pot gestionar comptes d'altres administradors ni de superusuaris. |
| **Gestió acadèmica** | Funció administrativa àmplia que ordena el circuit. | Agrupa les tasques del personal de gestió: mantenir persones i referències, controlar la disponibilitat, assignar tribunals, planificar defenses, resoldre substitucions i corregir fets. L'operen l'Administratiu i l'Administrador segons els permisos de cada rol; no és un rol diferent. |
| **Vicedegà** | Responsabilitat acadèmica sobre confidencialitat, incidències i aprovació excepcional. | Revisa les sol·licituds de confidencialitat de les ofertes, decideix si accepta o descarta les incidències dels tribunals i pot aprovar excepcionalment un lliurament quan el director o tutor no hi pot intervenir, amb un motiu i registre d'auditoria. També pot consultar el dossier i el registre d'accés per funcions de supervisió. No intervé en la inscripció, la matrícula, la gestió de persones ni la planificació diària. |
| **Superusuari** | Compte tècnic amb privilegis complets. | Gestiona comptes i rols tècnics, la seguretat dels comptes (MFA i contrasenyes temporals), els esquemes d'avaluació (rúbriques del director o tutor), la configuració global i les operacions de manteniment. Les seves decisions són límits excepcionals i no substitueixen les decisions acadèmiques. |
| **OficinaTFE** | Aplicació que dona suport al circuit. | Registra estats i fets, aplica validacions i regles, crea tasques, calcula tribunals i planificació, envia avisos per la cua de sortida i conserva l'auditoria i l'historial. No pren decisions acadèmiques ni substitueix l'actuació de les persones. |
| **Sistema d'Informació Acadèmica** | Sistema oficial de l'expedient acadèmic. | És la font de la matrícula oficial i de les dades de l'expedient; l'estudiantat hi completa el tràmit i la Secretaria acadèmica o la Gestió acadèmica en traslladen la confirmació a OficinaTFE. |

### 3.3 Execucions i tongades

Les operacions d'assignació de tribunals i de planificació de defenses es poden executar més d'una vegada. Convé separar tres nivells:

| Concepte | Què és | On el veieu |
|---|---|---|
| **Operació** | L'assignació de tribunals o la planificació de defenses: el procés que executeu o sol·liciteu. | Botó **Executar assignació de tribunals** o **Sol·licitar planificació**. |
| **Execució** | Cada vegada que executeu l'operació. Té estat, abast, instantània de dades i política, recomptes, diagnòstics i dates. | Taules **Execucions de l'assignació** i **Execucions de planificació**; calaix **Detall de l'execució**. |
| **Tongada** | El resultat d'una execució: el conjunt de tribunals o de defenses que produeix. | No té una vista pròpia a la interfície: es resumeix en els recomptes i diagnòstics de l'execució, i el resultat acumulat es consulta a **Tribunals** o **Defenses**. |

A les taules de la interfície, la columna **Objectius** indica quants treballs ha de resoldre l'execució.

**Assignació de tribunals.** Cada execució selecciona els treballs matriculats de la convocatòria que encara no tenen tribunal actiu i genera una **tongada de tribunals** amb els tribunals nous o reutilitzats. Les tongades són additives: els tribunals ja actius no es modifiquen ni es tornen a calcular, les tongades anteriors es conserven a l'historial i una execució nova només pot afegir tribunals als treballs que encara no en tenen. Si no hi ha cap treball pendent, l'execució queda registrada sense assignacions. No hi ha cap acció per recalcular una tongada: per canviar un tribunal actiu es fa una substitució.

**Planificació de defenses.** Cada execució parteix dels treballs sense cita i de les defenses **Provisional** vigents, i respecta les defenses **Confirmada** com a fixes. La **tongada de planificació** és el conjunt de defenses **Provisional** i diagnòstics resultant. Una execució nova torna a calcular el conjunt vigent de defenses provisionals: les que es mantenen a la mateixa franja i aula conserven la cita, les que canvien queden **Substituïdes** i es crea una cita provisional nova, i les **Confirmada** no es recalculen mai. L'historial d'una execució no s'edita ni es recalcula; cada nova execució genera una tongada nova.

Només hi pot haver una execució de planificació **Pendent** o **En curs** alhora per convocatòria; mentre dura, no es poden fer canvis manuals de planificació ni sol·licitar-ne una altra. Els treballs amb estat **Caducat** no entren a les noves execucions d'assignació ni de planificació; si una matrícula caduca mentre una execució de planificació ja ha començat, l'execució descarta el treball amb un diagnòstic i no li crea cap defensa.

**On es veu cada cosa.** La interfície separa el resum de les execucions del resultat acumulat de la convocatòria:

- **Execucions:** les taules **Execucions de l'assignació** i **Execucions de planificació** mostren cada execució amb l'estat, l'abast, els recomptes, la política i els diagnòstics. El calaix **Detall de l'execució** amplia aquestes dades, però no enumera els tribunals o les defenses concretes que formen la tongada.
- **Tribunals:** la taula **Tribunals** mostra tots els tribunals actius i substituïts de la convocatòria, sense agrupar-los ni filtrar-los per execució o tongada; també recull els canvis fets amb substitucions.
- **Defenses:** la taula **Defenses** mostra totes les defenses de la convocatòria segons els filtres d'estat, data i aula, sense agrupar-les per execució o tongada; també inclou els canvis manuals posteriors, com moure, confirmar, reprogramar o cancel·lar una defensa.

Per tant, la composició concreta d'una tongada no té una pantalla pròpia: es resumeix en els recomptes i diagnòstics de l'execució, mentre que els tribunals i les defenses resultants es consulten a les llistes globals de la convocatòria.

### 3.4 El circuit principal i els estats del treball

El circuit ordinari té nou fases. Es poden agrupar en tres blocs: origen (1 i 2), formalització acadèmica i revisió (3, 4, 5 i 6) i assignació i defensa (7, 8 i 9). La taula següent indica qui fa cada pas i què desencadena.

| Fase | Qui hi intervé | Què passa i quina conseqüència té |
|---|---|---|
| **1. Oferta i publicació** | Professorat titular; Vicedegà si es demana confidencialitat | L'oferta passa d'**Esborrany** a **Publicat** i queda visible per a l'estudiantat de les titulacions ofertes. Si és confidencial, primer ha de rebre l'aprovació del Vicedegà. No crea cap treball. |
| **2. Sol·licitud i acord** | Estudiantat i professorat titular | L'estudiantat sol·licita l'oferta i el titular l'accepta o la rebutja. Acceptar-la crea el treball en esborrany, assigna l'oferta i tanca les altres sol·licituds pendents. L'estudiantat ha d'acceptar l'acord; si el rebutja, l'esborrany s'elimina i l'oferta torna a **Publicat**. Quan accepta, es crea la tasca d'inscripció. |
| **3. Inscripció** | Secretaria acadèmica | La Secretaria acadèmica confirma o rebutja la inscripció a l'expedient. Confirmar-la deixa el treball **Inscrit** i obre el pas cap a l'elegibilitat i la matrícula; rebutjar-la cancel·la el treball, torna a publicar l'oferta i retorna la sol·licitud a pendent. |
| **4. Elegibilitat** | Secretaria acadèmica | És una decisió permanent sobre el treball. Per matricular-se en una convocatòria ordinària, l'estudiantat necessita una decisió positiva vigent abans del tancament. L'Administrador de gestió acadèmica pot corregir-la mentre el treball no tingui cap matrícula. |
| **5. Matrícula** | Estudiantat (tràmit oficial) i Secretaria acadèmica o Gestió acadèmica (registre) | La matrícula vincula el treball a una convocatòria i pot ser ordinària, ordinària tardana o addicional. La matrícula addicional no concedeix elegibilitat nova i requereix que la matrícula ordinària del mateix període hagi acabat. La matrícula confirmada és la que habilita el tribunal, el lliurament i la defensa. |
| **6. Lliurament i aprovació** | Estudiantat, director o tutor actual i, excepcionalment, Vicedegà | L'estudiantat puja una memòria PDF i, opcionalment, material complementari en versions immutables. El director o tutor actual registra les comprovacions de plagi i format, completa l'avaluació de la rúbrica, pot afegir un informe privat i aprova per a defensa abans de la data límit. L'aprovació bloqueja el lliurament i obre el **Dossier de defensa** al tribunal actual. Si el termini passa sense aprovació, la matrícula caduca, les cites es cancel·len i, si la convocatòria és ordinària, es registra l'elegibilitat per a la convocatòria addicional. |
| **7. Tribunal** | Gestió acadèmica | L'assignació de tribunals assigna **President**, **Primer vocal** i **Segon vocal** a cada treball matriculat de la convocatòria que encara no en tingui. Cada execució genera una tongada de tribunals additiva amb els tribunals assignats o reutilitzats; no modifica els tribunals ja actius. Els candidats han de complir les regles de la política (temps complet, no ser supervisors del treball, àmbits i titulacions, disponibilitat i capacitat de servei). En una convocatòria addicional es pot reutilitzar el tribunal de l'ordinària si tots els membres continuen sent vàlids. El tribunal no s'edita directament. Un cop aprovat el lliurament, el tribunal actual accedeix al dossier; una substitució actualitza aquest accés. |
| **8. Planificació i cita** | Gestió acadèmica | Amb el patró de franges, les aules, els bloqueigs i la disponibilitat, cada execució de la planificació proposa defenses **Provisional** i genera una tongada de planificació. Només són planificables els treballs amb matrícula en estat **Matriculat**, **En revisió** o **Autoritzat per a defensa**; els que estan en estat **Caducat** queden exclosos. Les defenses **Confirmada** queden fixes. La confirmació individual o de tot el pla d'una execució les converteix en **Confirmada**, que és ferma i genera avisos. Una cita provisional es pot moure o cancel·lar; una confirmada només la pot reprogramar o cancel·lar l'Administrador de gestió acadèmica amb un motiu. |
| **9. Defensa i tancament** | Estudiantat, tribunal i supervisió | La defensa es fa a la cita confirmada. Després de la defensa, el treball deixa de formar part de les llistes actives quan s'esgota la retenció configurada. L'avaluació final del tribunal i el resultat acadèmic queden fora de l'operativa d'aquest manual. |

La figura 1 resumeix el circuit des del punt de vista de les persones i de l'aplicació. Les fletxes representen accions registrades o fets; els avisos automàtics surten després del canvi d'estat i no substitueixen el registre. La Gestió acadèmica pot assignar tribunal i planificar just després de la matrícula, abans que el lliurament estigui aprovat; si el termini passa sense aprovació, la matrícula caduca, les cites es cancel·len i el tribunal es conserva per a la convocatòria addicional. El diagrama mostra l'ordre habitual del circuit.

```mermaid
sequenceDiagram
  autonumber
  actor E as Estudiantat
  actor P as Professorat
  participant S as Secretaria acadèmica
  participant G as Gestió acadèmica
  participant A as Aplicació

  P->>A: Publica l'oferta
  E->>A: Sol·licita l'oferta
  P->>A: Accepta la sol·licitud
  E->>A: Accepta l'acord
  A-->>S: Tasca d'inscripció pendent
  S->>A: Confirma la inscripció i registra l'elegibilitat
  E->>S: Completa la matrícula oficial
  S->>A: Registra la matrícula
  G->>A: Assigna el tribunal
  G->>A: Planifica i confirma la defensa
  A-->>E: Cita confirmada
  E->>A: Puja el lliurament
  A-->>P: Lliurament pendent de revisió
  P->>A: Revisa i aprova per a defensa
  A-->>G: Autoritzat per a defensa i dossier disponible
```

<p class="diagram-caption"><strong>Figura 1.</strong> Circuit ordinari, de l'oferta a la cita de defensa confirmada. Les fletxes discontínues són respostes o avisos. La Gestió acadèmica pot assignar tribunal i planificar just després de la matrícula, abans que el lliurament estigui aprovat; si el termini passa sense aprovació, la matrícula caduca, les cites es cancel·len i el tribunal es conserva per a la convocatòria addicional.</p>

El treball té un estat visible que indica en quin punt és i per què algunes accions no estan disponibles. Els estats **En revisió** i **Autoritzat per a defensa** ja formen part de l'operativa descrita en aquest manual; l'avaluació final del tribunal continua fora d'abast.

| Estat visible | Qui fa el pas següent | Què significa |
|---|---|---|
| **Acord de l'estudiant pendent** | Estudiantat | La sol·licitud s'ha acceptat i el professorat ja ha registrat la seva part de l'acord. Encara no arriba a Secretaria. |
| **Pendent d'inscripció** | Secretaria acadèmica | L'estudiantat ha acceptat l'acord i s'ha creat la tasca d'inscripció. |
| **Pendent de matrícula** | Estudiantat i Secretaria acadèmica o Gestió acadèmica | La inscripció està confirmada; falta completar la matrícula oficial i registrar-ne la confirmació. |
| **Pendent de lliurament** | Estudiantat | La matrícula està confirmada i falta pujar la memòria abans de la data límit de lliurament. |
| **En revisió** | Director o tutor actual; Vicedegà en l'aprovació excepcional | Hi ha una versió activa del lliurament. El director o tutor actual ha de fer les comprovacions, completar l'avaluació i aprovar per a defensa abans del termini. Si el termini passa sense aprovació, la matrícula caduca. |
| **Autoritzat per a defensa** | Gestió acadèmica | El lliurament s'ha aprovat abans del termini o per aprovació excepcional. El lliurament està bloquejat i el dossier és disponible per al tribunal actual; la Gestió acadèmica pot assignar el tribunal i planificar la defensa. |
| **Defensat** | — | La defensa s'ha fet; el treball es manté visible a les llistes segons la retenció configurada. |
| **Tancat** | — | El treball ha acabat el circuit, s'ha cancel·lat o la matrícula ha caducat. Es conserva com a historial; la matrícula o el registre del treball poden mostrar **Caducat** i la indicació que va caducar abans de completar-se. |

### 3.5 Incidències i canvis de membres del tribunal

Un tribunal nomenat és un òrgan estable: no s'edita directament ni es canvia un membre per la pantalla del tribunal. Qualsevol canvi es fa mitjançant una **substitució**, que és una operació traçada amb origen, àmbit, mode, motiu, comprovacions i resultat. La substitució pot néixer de dues vies:

- **Incidència.** Un membre del tribunal informa que no pot participar-hi. Només pot informar de la seva pròpia participació, una sola vegada per servei, mentre el període d'incidències de la convocatòria és obert. El **Vicedegà** la revisa i decideix si l'accepta o la descarta.
- **Substitució excepcional.** L'**Administrador de gestió acadèmica** la ordena directament des del detall del treball o des de **Substitucions de tribunals**, amb un motiu obligatori. Pot afectar un membre o tot el tribunal. No necessita una segona aprovació, però l'aplicació valida igualment totes les regles.

Quan una substitució s'executa, l'aplicació revalida el tribunal, la disponibilitat, les titulacions i els àmbits, la capacitat de servei, els conflictes i la cita. Si troba un substitut vàlid, el canvi es completa immediatament: el tribunal anterior queda substituït, es crea el nou tribunal i la cita s'actualitza si cal. Si no el troba, no força el canvi: deixa la substitució **Pendent** a la cua perquè l'Administrador de gestió acadèmica la reintenti o la rebutgi.

Tingueu presents aquests límits:

- Un docent que ja ha estat retirat d'un tribunal no hi pot tornar en una substitució posterior.
- No hi pot haver dues substitucions pendents per al mateix tribunal.
- El **Mode** fixa el marge de moviment de la cita: **Abans de la planificació**, **Mantenir franja i aula** o **Permetre un moviment**. Si el mode és **Mantenir franja i aula** i no hi ha cap franja fixa viable, cal reintentar la substitució amb **Permetre un moviment**.
- Si la substitució ve d'una incidència i finalment es rebutja, la incidència també queda **Descartada** i el professorat que l'havia informat rep l'avís. Si la substitució es completa, reben l'avís el membre substituït, el nou tribunal i la direcció o tutoria interna; si la nova cita queda provisional, l'avís arriba en confirmar-se.
- Una incidència no és una exclusió de disponibilitat: la incidència és puntual i es decideix per servei de tribunal; l'exclusió es registra abans de l'assignació i actua com a filtre de les properes execucions de l'assignació de tribunals i de la planificació de defenses.

La gestió operativa de la cua i del formulari és al capítol 8.

```mermaid
sequenceDiagram
  autonumber
  participant V as Vicedegà
  participant G as Administrador de gestió acadèmica
  participant A as Aplicació

  alt Via d'incidència
    V->>A: Accepta la incidència
    Note over V,A: Si la descarta, queda Descartada<br/>i el professorat rep l'avís
  else Via excepcional
    G->>A: Ordena substitució excepcional
  end
  A->>A: Revalida tribunal, disponibilitat,<br/>titulacions, àmbits, capacitat,<br/>conflictes i cita
  alt Substitució viable
    A-->>V: Substitució completada
    A-->>G: Nou tribunal i cita actualitzada
  else Substitució no viable
    A-->>G: Substitució pendent a la cua
    loop Mentre quedi pendent
      G->>A: Torna a provar o rebutja
      alt Reintent viable
        A-->>G: Substitució completada
        A-->>V: Nou tribunal i cita actualitzada
      else Encara no viable
        A-->>G: Continua pendent
      else Rebuig
        A-->>G: Substitució rebutjada
        A-->>V: Incidència vinculada descartada
      end
    end
  end
```

<p class="diagram-caption"><strong>Figura 2.</strong> Circuit d'una incidència o d'una substitució excepcional en carrils per rol. La mateixa validació de l'aplicació s'aplica a les dues vies; el Vicedegà decideix sobre la incidència i l'Administrador de gestió acadèmica gestiona la substitució pendent o la via excepcional.</p>

### 3.6 Matrícula de període, caducitat i convocatòria addicional

Quan es confirma una matrícula, l'aplicació crea o reutilitza una **matrícula de període** per a l'estudiant, el treball i el període acadèmic. Una matrícula de període pot agrupar una matrícula ordinària o ordinària tardana i, si escau, una matrícula addicional del mateix període. Només hi pot haver una matrícula de període activa per estudiant a tota la Universitat: si l'estudiant en té una altra d'activa, la confirmació es rebutja amb el missatge **L'estudiant ja té una altra matrícula de període activa.** Una matrícula de període tancada, caducada o cancel·lada allibera el lloc.

La matrícula ordinària és la ruta normal i vincula el treball a la convocatòria ordinària. Quan una matrícula no encaixa en la ruta ordinària, l'aplicació permet dos camins secundaris que no són intercanviables:

- **Ordinària tardana.** És l'origen de matrícula que es registra quan la matrícula ordinària es fa fora del termini habitual. Requereix el **Motiu de la tardança** i la mateixa decisió d'elegibilitat positiva vigent abans del tancament de la convocatòria. No crea una matrícula addicional.
- **Addicional.** Requereix que la matrícula ordinària del mateix període hagi acabat i que existeixi una matrícula de període activa; si no existeix, l'aplicació rebutja la matrícula addicional perquè falta una matrícula de període activa. No concedeix elegibilitat nova. La matrícula addicional es registra a la convocatòria addicional corresponent; el tribunal es pot reutilitzar si tots els membres continuen sent vàlids i, si no, cal executar l'assignació per al treball i obtenir-ne una tongada nova. La planificació utilitza les franges i les aules de la convocatòria addicional i no toca les defenses confirmades de la convocatòria ordinària.

**Data límit de lliurament i caducitat.** Cada convocatòria té una única **Data límit de lliurament** (a **Dades de referència**, **Termini de lliurament**). És el límit perquè l'estudiant pugui pujar el lliurament i perquè el director o tutor actual l'aprovi per a la defensa; no hi ha un termini separat d'aprovació. Quan una matrícula pendent de lliurament o en revisió arriba a la data límit sense autorització per a defensa:

- la matrícula passa a **Caducat** (a les dades de matrícula i als registres del treball; l'estat visible del treball pot aparèixer com a **Tancat**);
- qualsevol defensa **Provisional** o **Confirmada** d'aquella convocatòria es cancel·la immediatament, amb la data de cancel·lació i el motiu registrats;
- el tribunal es conserva i es pot reutilitzar o substituir per a la convocatòria addicional;
- si la matrícula és de la convocatòria ordinària, l'aplicació registra l'elegibilitat per a la convocatòria addicional amb la data exacta del termini, i l'estudiantat la veu al seu calendari;
- si la matrícula és de la convocatòria addicional, no es genera cap elegibilitat nova;
- un treball amb estat **Caducat** no és planificable i no es pot reactivar per la via ordinària de la matrícula.

Un lliurament aprovat abans del termini deixa el treball **Autoritzat per a defensa** i no mostra la convocatòria addicional com a oportunitat. La cancel·lació manual d'una matrícula ordinària no genera per si sola una nova elegibilitat per a la convocatòria addicional; els valors d'elegibilitat que ja constaven es conserven. El Vicedegà pot aprovar excepcionalment un lliurament d'una matrícula en estat **En revisió** o **Caducat** sense cap altra matrícula posterior del mateix treball i període. Si la matrícula havia caducat, l'aplicació suprimeix l'elegibilitat addicional no exercida i reconcilia les defenses.

Per a la gestió diària, la diferència pràctica és important: una matrícula tardana continua sent una matrícula ordinària i no allibera el circuit addicional; una matrícula addicional crea una matrícula nova dins de la mateixa matrícula de període i obliga a comprovar si el tribunal existent és reutilitzable i si la convocatòria addicional ja té franges i aules. El registre de la matrícula es fa al capítol 5 i la planificació al capítol 9.

```mermaid
flowchart LR
  O["Matrícula ordinària<br/>o ordinària tardana"] -->|lliurament<br/>aprovat| D["Defensa a la<br/>convocatòria ordinària"]
  O -->|matrícula ordinària<br/>caducada sense autorització| AD["Matrícula addicional<br/>convocatòria addicional"]
  AD --> T["Tribunal reutilitzat<br/>o tongada nova"]
  T --> P["Planificar amb franges<br/>i aules de l'addicional"]
```

<p class="diagram-caption"><strong>Figura 3.</strong> Matrícula ordinària, ordinària tardana i addicional. La matrícula addicional només té sentit quan la matrícula ordinària del mateix període ha acabat; la caducitat de la matrícula ordinària sense autorització activa l'elegibilitat per a la convocatòria addicional i no concedeix elegibilitat nova.</p>

### 3.7 Altres circuits que alteren la ruta ordinària

Aquests circuits no formen part de la ruta ordinària, però els heu de reconèixer perquè expliquen la majoria d'estats i diagnòstics que veureu a les pantalles.

| Circuit | Quan es produeix i què desencadena | Qui hi intervé | On es detalla |
|---|---|---|---|
| **Rebuig de la inscripció** | La Secretaria acadèmica no pot confirmar la inscripció. El treball queda **Cancel·lat**, l'oferta torna a **Publicat** i la sol·licitud acceptada torna a pendent; s'envien avisos i el treball es conserva com a historial. | Secretaria acadèmica | Capítol 5.2 |
| **Rebuig del treball per l'estudiantat** | L'estudiant rebutja el treball en esborrany abans d'acceptar l'acord. L'esborrany s'elimina, la sol·licitud queda rebutjada i l'oferta torna a **Publicat**. | Estudiantat | Aquest capítol |
| **Correcció de la inscripció** | L'Administrador corregeix una inscripció ja confirmada mentre no hi hagi elegibilitat, matrícula, tribunal ni cita. Es crea una nova tasca i s'envien avisos. | Administrador de gestió acadèmica | Capítol 5.3 |
| **Correcció de l'elegibilitat** | L'Administrador substitueix la decisió vigent mentre el treball no tingui cap matrícula. Cal un motiu i conserva l'historial. | Administrador de gestió acadèmica | Capítol 5.3 |
| **Elegibilitat amb matrícula manual** | L'Administrador concedeix o substitueix l'elegibilitat permanent i registra la matrícula en una sola operació, amb motiu. | Administrador de gestió acadèmica | Capítol 5.3 |
| **Cancel·lació o reactivació d'una matrícula** | L'Administrador cancel·la una matrícula activa o reactiva una matrícula cancel·lada amb una correcció; l'historial es conserva. | Administrador de gestió acadèmica | Capítol 5.3 |
| **Exclusió de disponibilitat** | El professorat no està disponible per un període o una convocatòria. L'exclusió filtra les properes assignacions i planificacions; no modifica els tribunals ni les cites ja vigents. | Administrador de gestió acadèmica | Capítol 12.2 |
| **Diagnòstic de tribunal** | L'execució de l'assignació no ha pogut assignar tribunal a un treball perquè no hi ha prou candidats o no es compleix alguna regla. El treball queda sense tribunal; cal corregir la causa i tornar a executar l'assignació. | Gestió acadèmica (tots dos rols) | Capítol 7.2 |
| **Diagnòstic de planificació** | L'execució de planificació ha acabat **No factible**, **Fallit** o **Resultat desconegut**. No hi ha un pla parcial per confirmar i les defenses ja vigents no es modifiquen; cal revisar franges, aules, bloqueigs, disponibilitat i límits. | Gestió acadèmica (tots dos rols) | Capítol 9.1 |
| **Canvi d'una cita confirmada** | L'Administrador reprograma o cancel·la una defensa ferma amb un motiu; es crea una cita nova o queda cancel·lada, amb historial i avisos. No es pot fer mentre hi ha una execució de planificació activa. | Administrador de gestió acadèmica | Capítol 9.3 |
| **Caducitat per termini de lliurament** | Si un treball amb matrícula en estat **Matriculat** o **En revisió** arriba a la data límit sense autorització per a defensa, l'aplicació el marca **Caducat**, cancel·la les defenses provisionals o confirmades, conserva el tribunal i, si la convocatòria és ordinària, registra l'elegibilitat per a la convocatòria addicional. El treball deixa de ser planificable. | Sistema (treballador automàtic); Vicedegà per a l'aprovació excepcional | Capítols 3.6 i 9.5 |
| **Aprovació excepcional** | El Vicedegà aprova excepcionalment un lliurament d'una matrícula en estat **En revisió** o **Caducat** sense cap altra matrícula posterior, amb categoria i motiu obligatoris i auditoria. Pot registrar per excepció les comprovacions o l'avaluació que faltin i reutilitzar les vàlides. Si la matrícula havia caducat, suprimeix l'elegibilitat addicional no exercida i reconcilia les defenses. | Vicedegà | Capítol 4.6 |
| **Desactivació d'una titulació** | Es cancel·len les sol·licituds pendents i els treballs no inscrits de la titulació, les ofertes tornen a esborrany i els dobles graus afectats també es desactiven. Reactivar la titulació no restaura res. | Administrador de gestió acadèmica | Capítol 13.2 |
| **Bloqueig de sol·licituds d'oferta** | L'Administrador bloqueja la creació de sol·licituds noves d'un estudiant; les existents, els treballs en curs, l'acord i la inscripció continuen. L'estudiant no rep cap avís. | Administrador de gestió acadèmica | Capítol 12.1 |

### 3.8 Ordre de comprovació abans d'actuar

Quan una operació no està disponible o una execució no acaba com espereu, seguiu sempre el mateix ordre:

1. **Estat de l'expedient.** Comproveu l'estat visible del treball, els registres i si la tasca o el lot ja s'ha resolt. Una acció repetida sobre un registre ja resolt no és una correcció: és un duplicat.
2. **Fets oficials.** Reviseu la inscripció, l'elegibilitat i la matrícula, amb les seves dates, finestres i referències. Si cal substituir un fet ja registrat, feu servir l'operació de correcció corresponent i no una acció nova.
3. **Restriccions de planificació i configuració.** Reviseu la disponibilitat, el patró de franges, les aules, els bloqueigs, els límits de servei i els conflictes, i comproveu que no hi hagi una execució de planificació activa. Els diagnòstics us diuen quina regla bloqueja el càlcul.
4. **Rol i finestra.** Si una acció no apareix, pot ser que el rol no la permeti, que l'estat no sigui l'adequat o que la finestra sigui tancada. Demaneu el canvi de rol o la intervenció del superusuari només quan la via ordinària no existeixi.
5. **Conseqüències i avisos.** Abans de confirmar, tingueu clar quins avisos es generaran, quin historial quedarà i si l'acció és reversible. Després de l'acció, actualitzeu la pàgina i comproveu l'estat; no canvieu dades de referència ni executeu l'assignació de tribunals ni la planificació a cegues per provar, perquè tots els canvis queden auditats.

## 4. Pàgina d'inici i visió general

### 4.1 Pàgina d'inici

> **Com funciona la pàgina d'inici.** La pàgina **Inici** no és una safata de notificacions ni un historial: és un resum de les accions operatives que esperen una decisió de la Secretaria acadèmica. Les targetes corresponen a tasques d'inscripció pendents; en confirmar-les o rebutjar-les, desapareixen. Si no hi apareix una acció feta per una altra persona o hi continua apareixent una targeta ja resolta, actualitzeu la pàgina abans de repetir res.

<div class="role-scope is-all"><span class="role-chip role-chip-all">Tots dos</span> La pàgina d'inici és comuna als dos rols.</div>

La pàgina **Inici** mostra les accions pendents de la Secretaria acadèmica, principalment les tasques d'inscripció pendents de confirmar o rebutjar. Cada targeta indica l'estudiant, el treball, la titulació i l'estat **Pendent de confirmació**, amb l'acció **Registrar resultat** per obrir la tasca.

Si no hi ha cap inscripció pendent, veureu **Tot al dia** amb el text **No hi ha cap inscripció pendent.** Les llistes completes són sempre a **Secretaria acadèmica**, **Visió general del TFE**, **Tribunals** o **Planificació**.

### 4.2 Visió general del TFE

> **Com funciona la visió general.** Aquesta pantalla és una vista de consulta i supervisió, no un lloc per editar expedients. Reuneix en una sola taula les ofertes obertes i els treballs en curs perquè pugueu localitzar ràpidament un registre i obrir-ne el detall. Els treballs cancel·lats o tancats no hi apareixen com a registres actius; si necessiteu consultar-ne un, busqueu-lo des d'una altra via o demaneu-ho a qui correspongui. Els filtres redueixen el que ja s'ha carregat a la vista.

<div class="role-scope is-all"><span class="role-chip role-chip-all">Tots dos</span> La vista és de només lectura per als dos rols.</div>

Obriu **Visió general del TFE** per consultar l'estat global de les ofertes obertes i dels treballs en curs. La pantalla té dues pestanyes:

- **Ofertes obertes**: títol, modalitat, director o tutor, titulacions, confidencialitat i accés al detall de l'oferta.
- **Treballs**: títol, estudiant, titulació, estat visible, convocatòria i període, confidencialitat i accés al detall del treball.

Podeu cercar per títol, estudiant o director o tutor i filtrar per titulació, convocatòria i període, confidencialitat i estat. Els filtres actuen sobre les dades carregades a la vista; cada pestanya carrega fins a 500 registres.

Aquesta vista no permet modificar ofertes ni treballs. Per operar sobre un treball, obriu-ne el detall i feu servir les accions que corresponguin al vostre rol.

### 4.3 Detall del treball

> **Com funciona el detall del treball.** El detall és la vista de referència d'un expedient individual. Reuneix en un sol lloc l'estat visible, les dades acadèmiques, els registres oficials i les accions de secretaria. Des d'aquí podeu veure per què una tasca està pendent, quina elegibilitat o matrícula consta, qui supervisa el treball i com ha evolucionat fins a l'estat actual. La major part de la vista és de només lectura; les operacions que canvien dades es fan als blocs **Fets oficials d'aquest treball** i **Substitució excepcional**, o des de les pantalles de Secretaria acadèmica, planificació i substitucions.

Podeu obrir un treball des de **Visió general del TFE**, **Secretaria acadèmica**, **Tribunals**, **Substitucions de tribunals** o el registre de la seva oferta. El detall mostra:

- **Estat del treball** i el camí de tornada a la vista d'origen;
- **Fets oficials d'aquest treball**, si teniu rol de gestió;
- **Contingut del treball** i **Dades acadèmiques**;
- **Registres** de la sol·licitud, l'acord, la inscripció, la matrícula, el lliurament, el tribunal i la defensa;
- **Estat del lliurament i la revisió**, si hi ha una matrícula, per als dos rols de gestió;
- **Substitució excepcional**, només per a l'Administrador de gestió acadèmica quan hi ha un tribunal actiu i el treball no està tancat ni defensat.

La resta del detall és de només lectura. Els canvis oficials es fan des de **Fets oficials d'aquest treball** o, quan correspongui, des de les pantalles de Secretaria acadèmica, planificació o substitucions.

### 4.4 Estat del lliurament i la revisió

> **Com funciona aquest bloc.** El detall del treball incorpora el bloc **Estat del lliurament i la revisió** perquè la Gestió acadèmica pugui consultar l'estat operatiu del lliurament sense accedir al contingut dels fitxers ni a la informació privada de la revisió. El bloc és de només lectura per als dos rols i no permet revisar, declarar comprovacions, avaluar ni aprovar el lliurament.

El bloc mostra:

- la convocatòria i l'estat de la matrícula;
- l'**Estat** del lliurament: **Obert per al lliurament** o **Bloquejat després de l'aprovació**;
- la **Versió activa** (per exemple, `v2`) o **Cap versió activa**;
- la data de **Bloquejat** quan el lliurament ja està aprovat.

Si encara no s'ha pujat cap lliurament per a la convocatòria actual, el bloc ho indica. No mostra la memòria ni el material complementari, les comprovacions de plagi i format, l'avaluació de la rúbrica, l'informe privat ni els motius d'una aprovació excepcional. Si necessiteu informació sobre el contingut acadèmic, adreceu-vos al director o tutor actual o al Vicedegà segons el circuit.

<figure class="manual-figure manual-figure-wide">
  <img src="assets/clerk/estat-lliurament.png" alt="Bloc Estat del lliurament i la revisió amb la convocatòria i l'estat de la matrícula, la versió activa i el botó Consulta el registre d'accés." />
  <figcaption><strong>Figura 4.</strong> Bloc <strong>Estat del lliurament i la revisió</strong> al detall del treball: la convocatòria i l'estat de la matrícula, l'<strong>Estat</strong> del lliurament, la <strong>Versió activa</strong> i, per a l'Administrador de gestió acadèmica, el botó <strong>Consulta el registre d'accés</strong> quan hi ha una versió activa. Dades de demostració.</figcaption>
</figure>

### 4.5 Registre d'accés al lliurament

> **Quan cal obrir el registre d'accés.** El registre és una eina d'auditoria de lectures i descàrregues sensibles. No és una eina per revisar el contingut del lliurament i no mostra fitxers, qualificacions ni informes privats. Només l'**Administrador de gestió acadèmica** hi pot accedir entre els dos rols d'aquest manual; l'Administratiu no veu el botó ni pot obrir la pàgina. El Vicedegà i el superusuari també hi tenen accés per funcions de supervisió; la coordinació de titulació pot consultar el dossier, però no aquest registre.

Quan el treball té una versió activa, l'**Administrador de gestió acadèmica** veu el botó **Consulta el registre d'accés** al bloc **Estat del lliurament i la revisió**. El botó porta a **Registre d'accés al lliurament** (amb el sobretítol **Accés d'auditoria**), que mostra les lectures i descàrregues sensibles registrades per a aquella versió.

La pàgina té dos filtres i una taula paginada:

- **Tipus d'esdeveniment**: **Tots els tipus d'esdeveniment**, **Descàrrega de fitxer**, **Consulta de revisió**, **Consulta de revisió excepcional**, **Consulta del dossier** o **Descàrrega de fitxer del dossier**.
- **Àmbit del rol**: **Tots els àmbits de rol**, **Estudiant propietari**, **Director o tutor actual**, **Codirector**, **Tribunal actual**, **Vice-deganat excepcional**, **Supervisió del vicedegà** o **Supervisió del coordinador de titulació**.
- Columnes: **Data**, **Actor**, **Esdeveniment**, **Àmbit del rol**, **Estat de la versió**, **Fitxer**, **Concessió**, **Sol·licitud** i **Adreça IP**. Si l'actor s'ha suprimit, es mostra **Actor suprimit o del sistema**.

El registre no mostra el contingut dels fitxers ni de l'informe privat, ni les comprovacions o l'avaluació. Els registres són append-only: no es poden modificar ni esborrar des de l'aplicació i no s'esborren automàticament. Cada consulta del registre també queda auditada. Si no hi ha cap esdeveniment, veureu **No s'ha registrat cap esdeveniment d'accés per a aquesta versió.**

<figure class="manual-figure manual-figure-wide">
  <img src="assets/clerk/registre-acces.png" alt="Registre d'accés al lliurament amb els filtres de tipus d'esdeveniment i àmbit del rol i una taula de lectures i descàrregues." />
  <figcaption><strong>Figura 5.</strong> <strong>Registre d'accés al lliurament</strong>: filtres per tipus d'esdeveniment i àmbit del rol, i taula paginada amb data, actor, esdeveniment, estat de la versió, fitxer, concessió, sol·licitud i adreça IP. Dades de demostració.</figcaption>
</figure>

### 4.6 Aprovació excepcional del Vicedegà

> **Quan apareix.** L'aprovació excepcional és una competència exclusiva del **Vicedegà** i no forma part de les accions de la Gestió acadèmica. Apareix quan una matrícula en estat **En revisió** o **Caducat**, amb una versió activa i sense cap altra matrícula posterior del mateix treball i període, necessita una aprovació per a defensa i el director o tutor no hi pot intervenir.

El Vicedegà pot obrir l'**Aprovació excepcional** des de la icona d'aquesta acció a **Visió general del TFE** o des del botó del detall del treball. Ha d'indicar una **Categoria del motiu** (**Director o tutor no disponible**, **Conflicte d'interessos**, **Contingència administrativa** o **Altre**) i un **Motiu** de fins a 300 caràcters. Pot registrar per excepció les comprovacions o l'avaluació que faltin, o reutilitzar les que ja siguin vàlides, i pot afegir o reutilitzar un informe privat. No cal cap fitxer d'evidència.

L'aprovació excepcional bloqueja el lliurament, el congela i el deixa **Autoritzat per a defensa**, amb els mateixos efectes sobre el dossier que l'aprovació normal. Si la matrícula havia caducat, l'aplicació elimina l'elegibilitat addicional no exercida, cancel·la les defenses residuals que hi pugui haver i deixa el treball de nou planificable amb el tribunal existent. L'excepció de termini, si escau, i el motiu queden auditats i no es poden desfer.

## 5. Secretaria acadèmica

> **Com funciona la Secretaria acadèmica.** Quan l'estudiant accepta l'acord, l'aplicació crea una tasca d'inscripció perquè la Secretaria acadèmica en registri el resultat. Si confirmeu la inscripció, el treball queda **Inscrit** i s'obre el camí cap a l'elegibilitat i la matrícula; si la rebutgeu, el treball es cancel·la i l'oferta torna a publicar-se. Després de la inscripció, l'estudiant necessita una decisió d'elegibilitat positiva vigent abans del tancament de la convocatòria per matricular-se en una convocatòria ordinària. La matrícula vincula el treball a una convocatòria i pot ser ordinària, ordinària tardana o addicional. Les correccions de fets ja registrats són singulars, tenen finestres i límits, i requereixen Administrador de gestió acadèmica. Els lots CSV són un transport massiu per registrar fets nous, no un substitut de les correccions.

### 5.1 Baixar fitxers de candidats

> **Com funcionen els fitxers de candidats.** Aquests CSV són plantilles ja omplertes amb les dades que l'aplicació coneix en el moment de descarregar-les. Serveixen per preparar el pas d'importació o per creuar-les amb el Sistema d'Informació Acadèmica; no executen cap acció fins que les pugeu i apliqueu a **Importacions CSV**. El contingut depèn del període i la convocatòria seleccionats, i pot quedar desactualitzat si altres persones canvien dades mentrestant: torneu a descarregar el fitxer si cal.

<div class="role-scope is-all"><span class="role-chip role-chip-all">Tots dos</span> Els dos rols poden baixar els fitxers de candidats.</div>

A la part superior de **Secretaria acadèmica**, el bloc **Baixar fitxers de candidats** us permet descarregar un CSV ja preparat per omplir-lo i pujar-lo després a **Importacions CSV**. També podeu fer servir un fitxer del Sistema d'Informació Acadèmica o un fitxer preparat manualment.

- **Inscripcions pendents**: tasques d'inscripció que encara no s'han completat.
- **Candidats a elegibilitat**: treballs inscrits, en un període acadèmic actiu, que encara no tenen una decisió d'elegibilitat vigent.
- **Matrícules esperades**: treballs inscrits amb elegibilitat positiva vigent, per a un període i una convocatòria concrets, que encara no tenen cap matrícula en aquella convocatòria.

Els fitxers són un emplenament opcional; no són obligatoris per importar un lot.

### 5.2 Tasques d'inscripció

> **Com funciona una tasca d'inscripció.** La tasca existeix des que l'estudiant i la direcció o tutoria han completat l'acord. Mentre és **Pendent**, el treball està esperant la comprovació de la Secretaria acadèmica. Confirmar-la dona el treball per inscrit i genera els avisos a l'estudiant i a la direcció o tutoria. Rebutjar-la no esborra l'expedient: cancel·la el treball, reobre l'oferta i retorna la sol·licitud a pendent perquè es pugui tornar a decidir. En tots dos casos la tasca queda a l'historial amb el resultat, la referència i les notes, i no heu de repetir l'acció si ja consta com a completada o fallida.

<div class="role-scope is-all"><span class="role-chip role-chip-all">Tots dos</span> Els dos rols poden completar una tasca d'inscripció, tant si confirma com si rebutja la inscripció.</div>

La pantalla **Secretaria acadèmica** llista les tasques d'inscripció. Per defecte el filtre **Estat** mostra les **Pendents**. Cada fila mostra l'estudiant i el seu identificador de l'expedient acadèmic, el treball, la titulació, l'estat de la tasca, l'estat del treball, la data d'actualització i l'acció **Completar tasca**.

1. Seleccioneu **Completar tasca** en una tasca **Pendent**.
2. Al calaix **Registrar el resultat de la inscripció**, trieu el **Resultat**: **Inscripció confirmada** o **Inscripció rebutjada**.
3. Indiqueu el **Curs acadèmic** i la **Referència externa de l'expedient acadèmic**.
4. Si rebutgeu la inscripció, trieu el **Motiu estructurat de rebuig** i escriviu les **Notes** (obligatòries en cas de rebuig).
5. Deseu la tasca.

En confirmar la inscripció:

- el treball passa a **Inscrit** i la tasca passa a **Completat**;
- l'estudiant i la direcció o tutoria reben l'avís;
- l'operació queda registrada a l'auditoria.

En rebutjar la inscripció:

- el treball queda **Cancel·lat** i la tasca queda a l'historial com a **Fallit**, amb el motiu i les notes;
- l'oferta torna a estar publicada;
- la sol·licitud acceptada torna a estar pendent;
- l'estudiant, la direcció o tutoria, la codirecció, la direcció externa i els estudiants interessats reben l'avís;
- el treball rebutjat continua consultable com a historial.

Fins que la Secretaria acadèmica no enregistra el resultat, la inscripció continua pendent. Si la tasca ja no és pendent, actualitzeu la pàgina i consulteu l'historial.

<figure class="manual-figure manual-figure-wide">
  <img src="assets/clerk/secretaria-tasques.png" alt="Tasques d'inscripció amb el bloc de descàrrega de fitxers de candidats i dues tasques pendents." />
  <figcaption><strong>Figura 6.</strong> Pantalla de la Secretaria acadèmica: el bloc de descàrrega de candidats i la llista de tasques d'inscripció pendents. <strong>Completar tasca</strong> obre el calaix amb el resultat de la inscripció. Dades de demostració.</figcaption>
</figure>

### 5.3 Fets oficials d'aquest treball

> **Com funcionen els fets oficials.** Aquest bloc és el registre oficial de la Secretaria acadèmica dins del treball. No és un formulari lliure: cada operació correspon a un fet acadèmic (inscripció, elegibilitat, matrícula) i té condicions de finestra i de rol. Registrar un fet nou és diferent de corregir-ne un d'existent: la correcció substitueix el fet anterior però conserva l'historial. Per això les operacions de correcció són de només administrador i demanen un motiu. Si una acció no apareix, pot ser que el fet ja existeixi, que la finestra sigui tancada o que el rol no la permeti.

Al detall d'un treball, el bloc **Fets oficials d'aquest treball** (amb el sobretítol **Accions de secretaria**) agrupa les operacions de la Secretaria acadèmica. Els dos rols veuen el bloc, però algunes operacions són de només administrador.

<figure class="manual-figure manual-figure-wide">
  <img src="assets/clerk/fets-oficials.png" alt="Bloc Fets oficials d'aquest treball amb les targetes de tasca d'inscripció, elegibilitat oficial i matrícula." />
  <figcaption><strong>Figura 7.</strong> Bloc <strong>Fets oficials d'aquest treball</strong>: les targetes de tasca d'inscripció, elegibilitat i matrícula comparteixen el mateix registre oficial. Les accions de correcció són de només administrador. Dades de demostració.</figcaption>
</figure>

#### Tasca d'inscripció

- **Completar inscripció** <span class="role-chip role-chip-all">Tots dos</span>: obre el mateix calaix de resultat d'inscripció descrit a l'apartat 5.2.
- **Corregir la inscripció** <span class="role-chip role-chip-admin">Només administrador</span>: només apareix si el treball està **Inscrit** i la finestra de correcció és oberta, és a dir, si encara no hi ha cap decisió d'elegibilitat, cap matrícula, cap tribunal ni cap cita de defensa. Cal indicar el **Motiu de la correcció de la inscripció**. El treball torna a **Pendent d'inscripció**, es crea una nova tasca d'inscripció i s'avisa l'estudiant i la supervisió. Si la finestra és tancada o no teniu prou permisos, veureu **La finestra de correcció de la inscripció és tancada o requereix un administrador.**

#### Elegibilitat oficial

- **Registrar elegibilitat** <span class="role-chip role-chip-all">Tots dos</span>: es pot fer quan el treball està **Inscrit** i encara no hi ha cap decisió d'elegibilitat ni cap matrícula. Trieu **Resultat** (**Elegible** o **No elegible**); si és **No elegible**, cal un **Codi de motiu** i, quan correspongui, el **Motiu**. Indiqueu la **Referència externa de l'expedient acadèmic** i la **Data de decisió**. L'elegibilitat és una decisió permanent del treball: un cop positiva, permet matricular-lo en qualsevol convocatòria ordinària futura la data de tancament de la qual sigui posterior a la decisió.
- **Registrar correcció** <span class="role-chip role-chip-admin">Només administrador</span>: permet substituir la decisió d'elegibilitat vigent mentre el treball no tingui cap matrícula. Cal indicar el **Motiu de la correcció**. Quan existeix una decisió vigent, l'Administratiu veu el missatge **Només un administrador pot corregir la decisió d'elegibilitat actual.**
- La finestra de correcció es tanca quan existeix una matrícula: veureu **La finestra de correcció de l'elegibilitat es tanca quan existeix una matrícula.**

#### Matrícula

- **Confirmar matrícula** <span class="role-chip role-chip-all">Tots dos</span>: seleccioneu el **Període**, la **Convocatòria**, l'**Origen de la matrícula** (**Ordinària**, **Ordinària tardana** o **Convocatòria addicional** segons el tipus de convocatòria), la **Data de matrícula** i la **Referència externa de l'expedient acadèmic**. Per a una matrícula ordinària tardana cal indicar el **Motiu de la tardança**.
- En una convocatòria ordinària cal una decisió d'elegibilitat positiva vigent abans del tancament de la convocatòria. Si falta, veureu **Cal una decisió d'elegibilitat positiva vigent abans del tancament de la convocatòria.** L'Administratiu ha de registrar primer l'elegibilitat o demanar-ho a un administrador.
- En confirmar una matrícula ordinària o tardana, l'aplicació crea o reutilitza la **matrícula de període** de l'estudiant, el treball i el període. Si l'estudiant ja té una altra matrícula de període activa, l'operació es rebutja amb **L'estudiant ja té una altra matrícula de període activa.**
- **Concedir elegibilitat i confirmar la matrícula** <span class="role-chip role-chip-admin">Només administrador</span>: casella de correcció que crea o substitueix la decisió d'elegibilitat permanent i registra la matrícula en una sola operació. Requereix el **Motiu de la correcció**.
- **Cancel·lar matrícula** <span class="role-chip role-chip-admin">Només administrador</span>: cancel·la la matrícula activa del treball. Cal indicar el **Motiu de la cancel·lació**. La matrícula cancel·lada es conserva a l'historial i es pot reactivar amb una correcció posterior; les altres matrícules i la matrícula de període no s'esborren.
- Una matrícula addicional no concedeix elegibilitat nova i requereix que la matrícula ordinària del mateix període hagi acabat i que existeixi una matrícula de període activa. Si no n'hi ha, no es pot confirmar la matrícula addicional perquè falta una matrícula de període activa.
- Quan una matrícula ha caducat perquè ha arribat la data límit de lliurament sense aprovació, no es pot reactivar des de la matrícula. Només el Vicedegà el pot aprovar excepcionalment si es compleixen els requisits.
- L'**Historial** del bloc mostra les decisions d'elegibilitat i les matrícules, amb dates, referències, substitucions i cancel·lacions.

> **Ordre habitual dels fets.** El recorregut normal és: inscripció confirmada → elegibilitat positiva vigent → matrícula confirmada a la convocatòria → lliurament i aprovació per a defensa. Si un treball matriculat a la convocatòria ordinària no arriba a l'aprovació abans de la data límit de lliurament, la matrícula caduca i es pot obrir una matrícula addicional a la convocatòria addicional corresponent. Les correccions es fan sobre el fet existent: la inscripció només es pot corregir si encara no hi ha elegibilitat, matrícula, tribunal ni cita; l'elegibilitat només es pot corregir mentre el treball no tingui cap matrícula; i una matrícula cancel·lada es pot reactivar amb una correcció. Un cop hi ha matrícula, l'elegibilitat ja no es corregeix per la pantalla.

### 5.4 Errors habituals de la Secretaria acadèmica

| Què veieu | Causa habitual | Què feu |
|---|---|---|
| La tasca ja no és pendent. | Una altra persona l'ha completada o el treball ha canviat d'estat. | Actualitzeu la pàgina i consulteu l'historial de la tasca. |
| No es pot corregir la inscripció. | La finestra de correcció és tancada perquè ja hi ha elegibilitat, matrícula, tribunal o cita, o no teniu rol d'administrador. | Comproveu les dades dependents; contacteu amb el superusuari si cal una intervenció extraordinària. |
| No es pot registrar o corregir l'elegibilitat. | Ja hi ha una matrícula del treball en aquella convocatòria, la decisió vigent requereix un administrador o el treball no està inscrit. | Consulteu l'historial; demaneu la correcció a un administrador si escau. |
| Cal una decisió d'elegibilitat positiva vigent. | La convocatòria ordinària no té una decisió positiva efectiva abans del tancament. | Registreu l'elegibilitat o demaneu a un administrador que la concedeixi amb la matrícula. |
| No es pot confirmar la matrícula. | L'estudiant ja té una altra matrícula de període activa o falta una matrícula de període activa per a la convocatòria addicional. | Reviseu la matrícula de període de l'estudiant i l'estat de la matrícula ordinària. |
| L'acció falla per versió desactualitzada. | Una altra persona ha canviat el registre. | Actualitzeu la pàgina i torneu-ho a provar. |
| No teniu permís per fer aquesta acció. | L'operació és de només administrador o de només superusuari. | Comproveu el rol del compte o demaneu-ho a la persona amb el rol adequat. |

## 6. Importacions CSV

> **Com funcionen les importacions.** Un CSV és un mitjà de transport massiu, no una segona manera de fer qualsevol operació. Cada fila passa per les mateixes regles de domini que l'acció singular equivalent: si una fila és invàlida, no s'aplica, però les altres files vàlides del mateix lot sí que es poden aplicar. La simulació valida i classifica les files sense tocar dades; només l'aplicació del lot registra els fets. Els fitxers idèntics es reconeixen automàticament i reobren el lot existent. Les correccions i les operacions que substitueixen un fet existent es fan sempre des del detall del treball, mai per CSV.

<div class="role-scope is-all"><span class="role-chip role-chip-all">Tots dos</span> Els dos rols poden carregar, simular, revisar, aplicar i descartar lots CSV. Algunes operacions dins dels lots tenen restriccions de rol.</div>

### 6.1 Plantilles disponibles

A **Importacions CSV** (des de **Secretaria acadèmica**) el selector de **Plantilla** mostra cinc fitxers. La capçalera del fitxer ha de coincidir exactament amb la plantilla; la columna `template_version` identifica la plantilla durant la càrrega.

| Fitxer | Per a què serveix | Restricció de rol |
|---|---|---|
| `tfemngr-inscription-v1.csv` | Registra el resultat de tasques d'inscripció existents: confirmació o rebuig. | <span class="role-chip role-chip-all">Tots dos</span> per a confirmacions; el rebuig en lot és <span class="role-chip role-chip-admin">Només administrador</span>. |
| `tfemngr-eligibility-v2.csv` | Registra decisions inicials d'elegibilitat oficial. | <span class="role-chip role-chip-all">Tots dos</span>; no admet correccions per CSV. |
| `tfemngr-enrolment-v1.csv` | Registra confirmacions de matrícula en una convocatòria. | <span class="role-chip role-chip-all">Tots dos</span>; no admet correccions ni reactivacions per CSV. |
| `tfemngr-student-onboarding-v1.csv` | Crea o actualitza persones amb perfil d'estudiantat i el seu compte de primer accés. | <span class="role-chip role-chip-all">Tots dos</span> |
| `tfemngr-teacher-onboarding-v1.csv` | Crea o actualitza persones amb perfil de professorat i el seu compte de primer accés. | <span class="role-chip role-chip-all">Tots dos</span> |

Els col·laboradors externs no tenen plantilla CSV: els ha de crear o editar l'Administrador de gestió acadèmica des del **Directori**.

### 6.2 Carregar, revisar i aplicar un lot

> **Com funciona la revisió d'un lot.** En carregar el fitxer, l'aplicació detecta la plantilla per la columna `template_version`, comprova la capçalera i valida cada fila contra les dades actuals. Un lot **Validat** encara no ha canviat res: és una proposta. Quan l'apliqueu, l'aplicació torna a validar cada fila i aplica les que continuen sent vàlides; les que han canviat o fallen queden com a **Invàlides** i a l'informe. Per això és important revisar els diagnòstics just abans d'aplicar i no reutilitzar un lot antic si les dades del període o dels treballs han canviat.

1. Obriu **Secretaria acadèmica** i seleccioneu **Importacions CSV**.
2. Trieu la **Plantilla** al selector. Podeu seleccionar **Descarregar capçalera** per obtenir un CSV buit i consultar **Columnes de la plantilla**.
3. Trieu el **Fitxer CSV** i seleccioneu **Carregar i simular**.
4. L'aplicació valida el fitxer i crea un lot en estat **Validat** o **Rebutjat**. La simulació mostra les files **Vàlides** i **Invàlides** sense aplicar res.
5. Seleccioneu **Revisar** per obrir el detall del lot i dels resultats per fila.
6. Per aplicar les files vàlides, seleccioneu **Aplicar lot** i confirmeu **Aplicar aquest lot d'importació?**. Les files invàlides no s'apliquen i queden a l'informe.
7. Per descartar un lot validat sense aplicar-lo, seleccioneu **Descartar lot** i confirmeu **Descartar aquest lot d'importació?**.
8. Podeu baixar l'informe de resultats amb **Descarregar informe**.

<figure class="manual-figure manual-figure-narrow">
  <img src="assets/clerk/importacions-lot.png" alt="Detall d'un lot CSV després de la simulació amb files vàlides i una fila invàlida." />
  <figcaption><strong>Figura 8.</strong> Detall d'un lot després de la simulació: les files <strong>Vàlides</strong> es poden aplicar i les <strong>Invàlides</strong> queden a l'informe amb el diagnòstic. El lot encara no ha canviat cap dada. Dades de demostració.</figcaption>
</figure>

Els lots es filtren per **Plantilla** i **Estat**. Els fitxers idèntics ja carregats reobren el lot existent. Un lot **Validat** pendent es pot descartar o aplicar; un cop aplicat, queda com a **Aplicat** i les accions d'aplicació i descart desapareixen.

### 6.3 Regles dels lots

> **Per què algunes operacions no es poden fer en lot.** Les decisions que tanquen un cicle o substitueixen un fet ja registrat (rebuig d'inscripcions, correccions d'elegibilitat, reactivacions o cancel·lacions de matrícula) requereixen una revisió individual i un motiu. Els lots només registren fets inicials o confirmacions noves. Si una fila intenta una operació reservada, queda invàlida sense aturar la resta del lot, però l'operació s'ha de fer des de la pantalla singular amb el rol adequat.

- El fitxer ha de ser UTF-8, de fins a 10 MiB i de fins a 10.000 files de dades.
- La capçalera ha de coincidir exactament amb la plantilla i totes les files han de tenir la mateixa amplada.
- Els lots d'inscripció actualitzen tasques d'inscripció existents. El rebuig en lot requereix **Administrador de gestió acadèmica**; si un lot enviî una fila de rebuig amb un compte d'Administratiu, la fila quedarà invàlida.
- Els lots d'elegibilitat només registren decisions inicials. No poden substituir una decisió vigent; les correccions es fan des de **Fets oficials d'aquest treball** i requereixen administrador.
- Els lots de matrícula només confirmen matrícules noves. No poden reactivar una matrícula cancel·lada ni corregir una matrícula existent; aquestes operacions es fan des de **Fets oficials d'aquest treball** i requereixen administrador.
- Els lots d'onboarding creen o actualitzen persones i comptes de primer accés; els perfils interns comencen actius i el compte queda pendent del primer accés.

### 6.4 Errors habituals d'importació

| Què veieu | Causa habitual | Què feu |
|---|---|---|
| Lot **Rebutjat** en carregar. | Fitxer buit, codificació incorrecta, capçalera incorrecta, plantilla desconeguda o massa files. | Reviseu el fitxer amb la capçalera descarregada i torneu-lo a carregar. |
| Files **Invàlides** dins d'un lot **Validat**. | Referències desconegudes, camps obligatoris absents, valors no permesos o una operació reservada a un altre rol. | Reviseu el detall de la fila i l'informe; corregeu el CSV o feu l'operació pel detall del treball si és una correcció. |
| Una fila de rebuig d'inscripció queda invàlida. | El lot de rebuig requereix Administrador de gestió acadèmica. | Demaneu-ho a un administrador o completeu la tasca singular des de **Secretaria acadèmica**. |
| No es pot aplicar el lot. | El lot ja no és **Validat** o una altra persona l'ha aplicat o descartat. | Actualitzeu la pàgina i consulteu l'estat del lot. |

## 7. Tribunals

> **Com funciona l'assignació de tribunals.** Quan executeu l'assignació de tribunals, l'aplicació selecciona els treballs matriculats de la convocatòria que encara no tenen tribunal actiu i busca un tribunal de tres membres (**President**, **Primer vocal** i **Segon vocal**) per a cadascun. Els candidats han de complir les regles de la política vigent: no poden ser supervisors del treball, han de constar a temps complet, han de cobrir els àmbits i les titulacions requerides segons el rol, han de tenir disponibilitat per a la convocatòria i han de respectar la capacitat de servei. En convocatòries addicionals, l'aplicació pot reutilitzar el tribunal de la convocatòria ordinària si tots els membres continuen sent vàlids. Cada execució guarda una instantània de les dades i de la política aplicada i produeix una tongada de tribunals amb els tribunals assignats o reutilitzats; l'execució i la tongada queden registrades a l'historial i no es poden desfer. L'assignació es pot executar diverses vegades: les tongades són additives, només inclouen els treballs que encara no tenien tribunal i no modifiquen els tribunals ja actius. No hi ha cap acció per recalcular una tongada; si cal canviar un tribunal actiu, es fa amb una substitució de tribunal. L'assignació no envia cap correu; els avisos arriben quan es confirma la cita de defensa.

<div class="role-scope is-all"><span class="role-chip role-chip-all">Tots dos</span> Els dos rols poden executar l'assignació de tribunals i consultar-ne els resultats.</div>

### 7.1 Executar l'assignació de tribunals

Obriu **Tribunals** i seleccioneu la **Convocatòria**. El botó **Executar assignació de tribunals** assigna tribunal a tots els treballs matriculats de la convocatòria que encara no en tinguin. En seleccionar-lo, confirmeu l'acció al diàleg **Executar l'assignació de tribunals?**: es crea una execució nova, que queda registrada i no es pot desfer.

La pàgina mostra:

- **Execucions de l'assignació**: estat, **Abast** i **Disparador**, **Objectius** (quants treballs ha de resoldre l'execució), assignats, reutilitzats, diagnòstics, finalització i acció **Revisar**. A la columna **Abast**, la primera línia indica l'abast de l'execució i la segona, el disparador. Cada fila és una execució; els tribunals que ha assignat o reutilitzat formen la seva tongada de tribunals i passen a la llista global de **Tribunals** de la convocatòria, sense agrupar-los per execució.
- **Tribunals**: cada tribunal amb el títol del treball, l'estudiant, l'estat (**Actiu** o **Substituïda**), el nombre i els noms dels membres, i l'acció **Revisar** i l'enllaç al treball.

La columna **Abast** indica quants treballs cobreix l'execució:

- **Convocatòria**: tots els treballs de la convocatòria seleccionada que encara no tenen tribunal actiu.
- **Matrícula única**: una sola matrícula, és a dir, un sol treball de la convocatòria.

El **Disparador** indica per quin circuit s'ha originat l'execució:

- **Principal**: l'execució general creada amb **Executar assignació de tribunals**.
- **Matrícula tardana**: una execució limitada a una matrícula ordinària tardana.
- **Convocatòria addicional**: una execució limitada a una matrícula de la convocatòria addicional; pot reutilitzar el tribunal de l'ordinària.
- **Substitució**: una execució creada en resoldre una substitució de tribunal.

A la pràctica, l'execució general del botó sempre és **Convocatòria** amb disparador **Principal**. La resta de combinacions són **Matrícula única** amb un dels altres disparadors:

| Abast | Disparador | Quan apareix |
|---|---|---|
| **Convocatòria** | **Principal** | Execució general de la convocatòria. |
| **Matrícula única** | **Matrícula tardana** | Matrícula ordinària tardana. |
| **Matrícula única** | **Convocatòria addicional** | Matrícula de la convocatòria addicional; pot reutilitzar el tribunal de l'ordinària. |
| **Matrícula única** | **Substitució** | Execució originada per una substitució de tribunal. |

El calaix **Detall de l'execució** mostra els recomptes, la política aplicada i els diagnòstics amb el codi, el missatge i les regles bloquejants; no desglossa els tribunals concrets de la tongada. Per consultar els tribunals, feu servir la taula **Tribunals**, que reuneix tots els tribunals actius i substituïts de la convocatòria. El calaix **Detall del tribunal** mostra els membres, el rol, si consten a temps complet, els àmbits, les titulacions, el nombre de participacions, la càrrega ponderada i la **Traça de regles**.

L'assignació de tribunal no envia cap correu pel sol fet de nomenar el tribunal: els avisos a l'estudiant, al tribunal i a la supervisió arriben quan es confirma la cita de defensa.

El botó **Obrir planificació** porta a la pantalla **Planificació** de la convocatòria.

<figure class="manual-figure manual-figure-wide">
  <img src="assets/clerk/tribunals.png" alt="Pantalla de Tribunals amb la convocatòria, les execucions de l'assignació i els tribunals actius." />
  <figcaption><strong>Figura 9.</strong> Pantalla <strong>Tribunals</strong>: la convocatòria seleccionada, les execucions de l'assignació amb la tongada resultant i els tribunals actius amb els tres membres. <strong>Revisar</strong> obre el detall i la traça de regles. Dades de demostració.</figcaption>
</figure>

### 7.2 Si l'execució té diagnòstics

Els diagnòstics expliquen per què un o més treballs no han pogut rebre tribunal o per què s'ha canviat un resultat. Revisiu les regles bloquejants i les dades de referència, disponibilitat, titulacions i àmbits implicats. No canvieu les dades per provar sense deixar constància del motiu; els canvis queden auditats.

> **Com interpretar una tongada de tribunals.** Els treballs sense matrícula confirmada o amb la matrícula en estat **Caducat** no entren a l'execució. L'estat **Completat** vol dir que l'execució ha assignat o reutilitzat tribunal per a tots els treballs i no ha deixat cap diagnòstic; **Parcial** vol dir que alguns treballs s'han resolt i altres han quedat amb diagnòstic; **Fallit** indica un error inesperat i **Pendent** o **En curs** que encara no ha acabat. Un treball pot quedar amb diagnòstic perquè el tribunal no compleix alguna regla o perquè no hi ha prou disponibilitat. Corregiu la causa (per exemple, una exclusió de disponibilitat) i torneu a executar l'assignació de tribunals: l'aplicació no modifica els tribunals ja actius, la nova execució només assigna tribunal als treballs que encara no en tenen i la tongada anterior es conserva a l'historial. Si no hi ha cap treball pendent, la nova execució queda registrada sense assignacions.

## 8. Substitucions de tribunals

> **Com funciona una substitució.** Un tribunal nomenat no es pot editar lliurement: només es pot canviar mitjançant una substitució, que és una operació traçable amb origen, mode, motiu i resultat. La substitució es pot originar per una incidència que accepta el Vicedegà o per una decisió excepcional de l'Administrador de gestió acadèmica. En tots dos casos l'aplicació revalida les regles del tribunal, la disponibilitat, la cita i els conflictes actuals; si troba un substitut vàlid, executa el canvi immediatament i actualitza el tribunal i la cita. Si no el troba, no força el canvi: deixa la substitució **Pendent** amb diagnòstics perquè la pugueu reintentar quan canviïn les dades o rebutjar-la. Un docent retirat prèviament d'aquell tribunal no hi pot tornar en una substitució posterior. No hi pot haver dues substitucions pendents per al mateix tribunal.

<div class="role-scope is-admin"><span class="role-chip role-chip-admin">Només administrador</span> Aquesta secció és exclusiva de l'Administrador de gestió acadèmica. L'Administratiu no hi té accés.</div>

### 8.1 D'on surten les substitucions

Una substitució pot tenir dos orígens:

- **Incidència**: un membre del tribunal informa d'una incidència; el Vicedegà l'accepta i l'aplicació intenta la substitució immediatament. Si no es pot completar, la substitució queda **Pendent** a la cua de **Substitucions de tribunals** perquè l'Administrador de gestió acadèmica la reintenti o la rebutgi.
- **Excepcional**: l'Administrador de gestió acadèmica crea una substitució directament des del detall d'un treball, sense incidència prèvia.

El Vicedegà decideix les incidències; la cua de substitucions pendents la gestiona l'Administrador de gestió acadèmica, que executa, reintenta o rebutja substitucions, però no accepta ni descarta incidències.

### 8.2 Cua de substitucions

> **Com llegir la cua.** La cua només mostra les substitucions pendents de resolució; les completades i rebutjades són historial. El **Mode** indica el marge de moviment: **Abans de la planificació** encara no hi ha cita; **Mantenir franja i aula** exigeix conservar la franja i l'aula actuals i, si no és possible, cal reintentar amb **Permetre un moviment**; **Permetre un moviment** permet canviar de franja o aula si no hi ha cap opció fixa. Si un reintent falla, el diagnòstic us diu quina regla impedeix la substitució; el rebuig és definitiu i, si la substitució ve d'una incidència, tanca també la incidència i avisa el professorat.

Obriu **Substitucions de tribunals** des de **Supervisió**. Per defecte es mostren les **Pendents**; podeu filtrar per **Completades**, **Rebutjades** o **Totes**.

La taula mostra el tribunal i la convocatòria, l'**Origen** (**Incidència** o **Excepcional**), el membre substituït i el seu rol, l'**Àmbit** (**Un membre** o **Tot el tribunal**), el **Mode** (**Abans de la planificació**, **Mantenir franja i aula** o **Permetre un moviment**), l'estat, els diagnòstics, la data de creació i les accions.

<figure class="manual-figure manual-figure-wide">
  <img src="assets/clerk/substitucions.png" alt="Cua de Substitucions de tribunals amb dues substitucions pendents i les accions Tornar a provar i Rebutjar." />
  <figcaption><strong>Figura 10.</strong> Cua de <strong>Substitucions de tribunals</strong>: origen, membre afectat, àmbit, mode, estat, diagnòstics i accions per reintentar o rebutjar una substitució pendent. Dades de demostració.</figcaption>
</figure>

Per a una substitució **Pendent**:

1. **Tornar a provar** <span class="role-chip role-chip-admin">Només administrador</span>: revalida el tribunal i la disponibilitat actuals. Si el mode és **Mantenir franja i aula** i no hi ha cap franja fixa viable, podeu marcar **Permetre un moviment si no hi ha cap franja fixa disponible**. Si continua sent inviable, el calaix mostra els diagnòstics actualitzats i la substitució continua **Pendent**.
2. **Rebutjar** <span class="role-chip role-chip-admin">Només administrador</span>: el rebuig és definitiu. Si la substitució prové d'una incidència, la incidència queda **Descartada** i el professorat que la va presentar rep un avís. Si és excepcional, no s'envia cap avís. Podeu afegir una **Nota (opcional)**.

Quan una substitució es completa, el membre substituït, el nou tribunal i la direcció o tutoria interna reben l'avís; si la nova cita queda provisional, l'avís arriba en confirmar-se. Si el lliurament del treball ja estava aprovat, la substitució també actualitza l'accés al **Dossier de defensa**: els membres sortints perden l'accés immediatament, els membres que continuen el conserven i els nous el reben. Els accessos queden registrats al registre d'accés amb la concessió associada.

### 8.3 Substitució excepcional

> **Quan fer servir la via excepcional.** La substitució excepcional serveix per resoldre una necessitat administrativa que no ve d'una incidència del professorat (per exemple, una baixa sobrevinguda o una reorganització). La decideix directament l'Administrador de gestió acadèmica amb un motiu obligatori i no necessita una segona aprovació; tot i així, l'aplicació continua validant totes les regles del tribunal i de la planificació. Si la substitució no es pot executar, queda pendent a la cua i no deixa el tribunal en un estat invàlid.

Des del detall d'un treball amb tribunal actiu i estat no tancat ni defensat, l'Administrador de gestió acadèmica veu el bloc **Substitució excepcional**. També la podeu iniciar des de **Substitucions de tribunals** amb **Ordenar una substitució**: trieu un treball amb tribunal actiu, seleccioneu **Continuar** i s'obre el detall del treball amb el formulari preparat.

1. Seleccioneu **Substitució excepcional**.
2. Trieu l'**Àmbit**: **Un membre** o **Tot el tribunal**.
3. Si substituïu un sol membre, seleccioneu el **Membre a substituir** i, si voleu, un **Professorat sol·licitat (opcional)**. El selector només mostra docents que compleixen les regles actuals del tribunal per a aquest rol.
4. Si el treball ja té una cita de defensa, podeu marcar **Permetre un moviment si no hi ha cap franja fixa disponible**.
5. Escriviu el **Motiu de la substitució** i seleccioneu **Crear i executar la substitució**.

L'acció es crea i s'executa immediatament, sense una segona aprovació. Si no es pot completar, queda **Pendent** a la cua de substitucions i el formulari mostra l'enllaç **Obrir la cua de substitucions**. Si el tribunal ja té una substitució pendent, no se'n pot crear una altra des del detall: el bloc mostra l'enllaç a la cua per reintentar-la o rebutjar-la.

## 9. Planificació de defenses

> **Com funciona la planificació.** La planificació assigna una data, una hora i una aula a cada defensa que ho necessita. Cada vegada que seleccioneu **Sol·licitar planificació** es crea una execució nova per a tota la convocatòria; l'aplicació calcula una proposta tenint en compte les franges generades, les aules actives i la seva capacitat, els bloqueigs d'aula, els conflictes de tribunal i de supervisió, el límit de franges consecutives i la disponibilitat. La **tongada de planificació** resultant és el conjunt de defenses **Provisional** (internes, no fermes) i diagnòstics per als treballs que no s'han pogut col·locar. Les defenses provisionals ocupen recursos mentre existeixen, però es poden moure o cancel·lar; només quan es confirmen esdevenen **Confirmada** i queden fixades per a les planificacions posteriors. Les defenses ja **Confirmada** no es modifiquen ni es recalculen, i una execució que acaba **No factible**, **Fallit** o **Resultat desconegut** no aplica cap pla nou ni desfà les defenses existents.

### 9.1 Execucions de planificació

> **Com funciona una execució de planificació.** Cada execució parteix dels treballs sense cita i de les defenses **Provisional** vigents; les **Confirmada** queden fixes com a restriccions. Si el resultat és **No factible**, **Fallit** o **Resultat desconegut**, no hi ha un pla parcial per confirmar i les defenses ja existents es conserven: cal revisar els diagnòstics i les dades que bloquegen el pla. Mentre una execució és **Pendent** o **En curs**, no es pot sol·licitar una altra planificació ni fer canvis manuals a la convocatòria, perquè no entrin en conflicte amb el càlcul.

<div class="role-scope is-all"><span class="role-chip role-chip-all">Tots dos</span> Els dos rols poden sol·licitar execucions de la planificació i consultar-ne els resultats i diagnòstics.</div>

Obriu **Planificació** i trieu la **Convocatòria**. El botó **Sol·licitar planificació** crea una execució nova per a tota la convocatòria. La taula **Execucions de planificació** mostra la data de creació, l'estat, les defenses assignades respecte dels treballs, els diagnòstics i l'acció **Revisar el pla**.

El detall de l'execució mostra l'estat, les defenses assignades respecte del total de treballs, els diagnòstics i la política aplicada. Cada execució té la seva pròpia tongada de planificació: el conjunt de defenses **Provisional** que proposa, però el detall no les enumera. Les defenses resultants es consulten a la taula **Defenses**, que reuneix totes les defenses de la convocatòria sense agrupar-les per execució o tongada i també reflecteix els canvis manuals posteriors. La planificació només inclou treballs amb matrícula en estat **Matriculat**, **En revisió** o **Autoritzat per a defensa**; els que estan en estat **Caducat** no són objectiu de cap execució nova. Mentre una execució és **Pendent** o **En curs**, la pantalla s'actualitza automàticament. Si és **No factible**, **Fallit** o **Resultat desconegut**, consulteu els diagnòstics i les regles bloquejants abans de tornar a sol·licitar la planificació.

> **Què passa quan torneu a executar la planificació.** Tornar a sol·licitar la planificació no recalcula la tongada històrica: crea una execució nova i una tongada nova. L'aplicació torna a planificar tots els treballs sense cita o amb defensa **Provisional**, respectant les **Confirmada** com a fixes. Les defenses provisionals que queden a la mateixa franja i aula conserven la cita; les que canvien queden **Substituïdes** i es crea una cita provisional nova; els treballs nous reben una cita provisional. Si l'execució acaba sense pla, les defenses vigents no es toquen. No hi ha cap acció per recalcular o editar una tongada de planificació històrica: per obtenir una tongada nova, torneu a executar la planificació, o mogueu, confirmeu o cancel·leu defensa per defensa a **Defenses**.

<figure class="manual-figure manual-figure-wide">
  <img src="assets/clerk/planificacio.png" alt="Pantalla de Planificació amb les execucions de planificació i la taula de defenses amb una cita provisional i una de confirmada." />
  <figcaption><strong>Figura 11.</strong> Pantalla <strong>Planificació</strong>: execucions de planificació i taula <strong>Defenses</strong> amb una cita <strong>Provisional</strong> (confirmar, moure o cancel·lar) i una de <strong>Confirmada</strong> (reprogramar o cancel·lar). Dades de demostració.</figcaption>
</figure>

<div class="role-scope is-admin"><span class="role-chip role-chip-admin">Només administrador</span> Només l'Administrador de gestió acadèmica pot confirmar el pla complet d'una execució completada amb <strong>Confirmar el pla</strong>. La confirmació fa fermes totes les defenses provisionals de la tongada que encara són <strong>Provisional</strong>.</div>

### 9.2 Defenses provisionals

> **Per què una defensa provisional no és definitiva.** Una defensa provisional és una proposta de planificació: pot canviar si es torna a executar la planificació, si es mou una altra defensa o si canvia la disponibilitat. Per això l'estudiantat no la veu fins que es confirma. Confirmar una defensa provisional la fixa, la treu del conjunt de defenses movibles i genera els avisos corresponents. Moure o cancel·lar una defensa provisional només canvia la planificació interna i no envia correu.

<div class="role-scope is-all"><span class="role-chip role-chip-all">Tots dos</span> Els dos rols poden confirmar, moure i cancel·lar una defensa provisional.</div>

A la taula **Defenses** de la convocatòria, les defenses **Provisional** es poden gestionar així:

- **Confirmar** <span class="role-chip role-chip-all">Tots dos</span>: confirmeu la defensa al diàleg **Confirmar aquesta defensa?**. La defensa esdevé ferma, es fixa per a planificacions posteriors i s'avisa l'estudiant, el tribunal i la direcció o tutoria.
- **Moure** <span class="role-chip role-chip-all">Tots dos</span>: trieu una **Franja de destí** candidata i, si cal, un **Motiu**. Moure una defensa provisional no envia cap correu; només canvia la planificació. La franja ha de ser futura i sense conflictes.
- **Cancel·lar** <span class="role-chip role-chip-all">Tots dos</span>: indiqueu el **Motiu** de la cancel·lació. Cancel·lar una defensa provisional no envia cap correu.

### 9.3 Defenses confirmades

> **Per què cal un administrador.** Una defensa confirmada és ferma: la seva reprogramació o cancel·lació afecta l'estudiantat, el tribunal, la supervisió i les aules, i per això requereix un motiu i queda reservada a l'Administrador de gestió acadèmica. El canvi crea una cita nova o deixa la cita cancel·lada, conserva l'historial de la cita anterior i envia l'avís corresponent. La franja de destí ha de ser futura i complir totes les regles de conflicte; si no, l'aplicació rebutja el canvi.

<div class="role-scope is-admin"><span class="role-chip role-chip-admin">Només administrador</span> La reprogramació i la cancel·lació d'una defensa confirmada requereixen l'Administrador de gestió acadèmica.</div>

Una defensa **Confirmada** és ferma i fixada. L'Administrador de gestió acadèmica pot:

- **Reprogramar**: trieu una **Franja de destí** candidata i indiqueu el **Motiu** (obligatori). Es crea una nova cita confirmada, l'anterior queda substituïda i s'avisa l'estudiant, el tribunal i la supervisió.
- **Cancel·lar**: indiqueu el **Motiu** (obligatori). La defensa queda cancel·lada i s'avisa l'estudiant, el tribunal i la supervisió.

Els canvis de planificació només es poden fer si no hi ha cap execució de planificació **Pendent** o **En curs** per a la convocatòria. Si la franja ha començat o no compleix les regles, l'aplicació rebutja el canvi i cal triar una altra franja o actualitzar les dades.

### 9.4 Confirmar el pla complet

> **Quan confirmar el pla complet.** Confirmar el pla d'una execució sencera és útil quan heu revisat el pla global i totes les defenses provisionals són correctes. L'operació confirma totes les defenses provisionals de la tongada alhora i genera els avisos de totes; per això és una decisió d'administrador. Si només voleu fermar una defensa concreta, podeu confirmar-la individualment a la taula **Defenses** amb el rol de tots dos.

<div class="role-scope is-admin"><span class="role-chip role-chip-admin">Només administrador</span> Només l'Administrador de gestió acadèmica pot confirmar el pla complet d'una execució completada.</div>

Quan l'estat d'una execució és **Completat** i la seva tongada encara té defenses provisionals, el detall mostra **Reviseu les defenses provisionals i els diagnòstics abans de confirmar aquest pla.** i el botó **Confirmar el pla**. En confirmar-lo, totes les defenses provisionals de la tongada que encara són **Provisional** esdevenen fermes i es fixen per a planificacions posteriors. La confirmació torna a validar les regles i és atòmica: si una defensa ha quedat obsoleta o la franja és passada, no es confirma cap. Les defenses que ja són **Confirmada**, **Substituïda** o **Cancel·lada** no es toquen.

### 9.5 Caducitat i defenses

> **Què passa quan caduca una matrícula.** La caducitat no és una cancel·lació manual: l'aplicació la resol automàticament quan arriba la data límit de lliurament d'una convocatòria sense autorització per a defensa. No cal que cap persona cancel·li les defenses ni faci cap acció a **Defenses**; les defenses existents es tanquen amb la cancel·lació registrada i el tribunal es conserva per a la convocatòria addicional.

Quan un treball amb matrícula en estat **Matriculat** o **En revisió** arriba a la data límit de lliurament sense aprovació:

- la matrícula passa a **Caducat** i el treball deixa de ser planificable;
- qualsevol defensa **Provisional** o **Confirmada** d'aquella convocatòria es cancel·la immediatament, conservant la data, el motiu i l'historial;
- si una execució de planificació ja estava en curs, el treball deixa de ser objectiu i la planificació el descarta amb un diagnòstic (`ATTEMPT_NOT_SCHEDULABLE`) sense crear-li cap defensa;
- les defenses provisionals o confirmades d'altres convocatòries no es toquen;
- el tribunal es conserva i es pot reutilitzar o substituir per a la convocatòria addicional.

Si el Vicedegà aprova excepcionalment el lliurament d'una matrícula caducada, l'aplicació elimina l'elegibilitat addicional no exercida, cancel·la qualsevol defensa residual i torna a deixar el treball planificable amb el tribunal existent. Les defenses cancel·lades no es restauren; si cal programar de nou la defensa, es crea una cita nova.

## 10. Franges de defensa

> **Com funciona el calendari de franges.** El patró de franges defineix l'esquelet temporal d'una convocatòria: un període diari dividit en franges iguals i les dates de defensa actives. A partir d'aquí l'aplicació genera les franges on es podran col·locar defenses. Els bloqueigs d'aula retiren una aula d'una, diverses o totes les franges sense canviar el patró; la planificació els té en compte com una restricció. Les defenses confirmades protegeixen el patró, les aules i les franges perquè un canvi de configuració no invalidï una cita ferma. El patró queda bloquejat si ja hi ha defenses o una execució de planificació pendent o en curs.

<div class="role-scope is-admin"><span class="role-chip role-chip-admin">Només administrador</span> Aquesta secció és exclusiva de l'Administrador de gestió acadèmica.</div>

### 10.1 Patró de franges

Obriu **Franges de defensa** i seleccioneu la **Convocatòria de defensa**. El bloc **Patró de franges** defineix el **Període diari** (**Inici del període**, **Fi del període**), la **Durada de la franja (minuts)** i les **Dates de defensa** que s'inclouen o s'exclouen.

El període diari s'ha de dividir en franges iguals d'almenys un minut. Les dates de defensa es poden marcar o desmarcar individualment o amb **Selecciona-ho tot** i **Neteja**. En desar, l'aplicació genera les franges i mostra el resum de dates actives i franges generades.

Si ja existeix un patró i el vols substituir, el diàleg **Voleu substituir el patró de franges?** avisa que s'eliminaran les franges generades i els bloqueigs d'aula actuals; l'acció no es pot desfer. No es pot canviar el patró si ja hi ha defenses o una execució de planificació pendent o en curs.

### 10.2 Bloqueig d'aules

> **Com funciona un bloqueig.** Un bloqueig no elimina la franja: elimina la combinació d'aquella aula amb una o més franges. Per això una mateixa franja pot estar bloquejada en una aula i disponible en una altra. Si una franja ja té una defensa confirmada, l'aplicació no permet bloquejar-la; si només hi ha una defensa provisional, el bloqueig es pot crear però la defensa provisional haurà de moure's abans de confirmar-se. Alliberar un bloqueig torna l'aula a estar disponible per a planificacions futures.

El bloc **Bloqueja una aula** permet retirar una aula de determinades franges. Trieu l'**Aula**, escriviu el **Motiu** i seleccioneu la **Data del bloqueig** i les franges de l'aula.

- **Bloqueja les franges seleccionades** bloqueja les franges marcades.
- **Bloqueja tot el dia** bloqueja totes les franges generades del dia seleccionat, amb confirmació.
- **Bloqueja totes les dates** bloqueja totes les dates de defensa actives de la convocatòria, amb confirmació.

Els bloqueigs existents es mostren agrupats per aula. Podeu alliberar-ne un amb **Allibera el bloqueig** i confirmar-ho al diàleg **Voleu alliberar aquest bloqueig d'aula?**.

Una franja que ja té una defensa confirmada no es pot bloquejar; l'aplicació omet aquestes franges i us ho indica. Una defensa provisional sí que es pot bloquejar, però després caldrà moure-la abans de confirmar-la. Els canvis d'aula o de capacitat a **Dades de referència** també poden quedar bloquejats si hi ha defenses confirmades.

## 11. Directori i accés de persones

> **Com funcionen les persones i els comptes.** Al directori, una **persona** és la identitat real; un **compte** és l'accés d'inici de sessió associat a una persona; un **perfil** indica el tipus de relació (PAS, Professorat, Estudiantat o Col·laborador extern); i una **responsabilitat** és un rol opcional afegit a un perfil. Una persona pot tenir diversos perfils interns, però comparteix un sol compte i un sol identificador corporatiu. Els perfils interns tenen compte; els col·laboradors externs no en tenen i són un perfil exclusiu. Les persones i els perfils no s'esborren: es desactiven per conservar l'historial. Desactivar un perfil elimina les seves responsabilitats opcionals i no es recuperen automàticament en reactivar-lo. Els canvis queden auditats i l'Administrador de gestió acadèmica no pot gestionar comptes d'altres administradors ni de superusuaris.

### 11.1 Consultar el directori

<div class="role-scope is-all"><span class="role-chip role-chip-all">Tots dos</span> Els dos rols poden consultar el directori i els perfils de les persones.</div>

Obriu **Directori** per consultar les persones. Podeu cercar per nom, correu, identificador o expedient acadèmic i filtrar per **Perfil** (**Professorat**, **Estudiantat**, **PAS** o **Col·laborador extern**) i per **Estat** d'accés. La llista mostra el nom, el correu, l'identificador corporatiu, els perfils i l'estat d'accés.

L'Administratiu només pot consultar. Els botons d'alta, edició i accés només apareixen per a l'Administrador de gestió acadèmica.

### 11.2 Gestionar persones i perfils

> **Com funciona l'alta i l'edició.** Quan creeu una persona amb un perfil intern, l'aplicació crea també el seu compte en estat de primer accés pendent; la persona rebrà les instruccions d'accés quan s'enviï el correu corresponent. El perfil determina quins camps addicionals es demanen (per exemple, titulació d'estudiant o àmbits del professorat). Les responsabilitats opcionals s'assignen a la pestanya **Responsabilitats** del formulari d'alta o edició, però només si el perfil corresponent és actiu. Si un perfil es desactiva, les seves responsabilitats opcionals es perden definitivament. L'aplicació impedeix quedar-se sense cap perfil intern actiu; en aquest cas cal desactivar l'accés del compte.

<div class="role-scope is-admin"><span class="role-chip role-chip-admin">Només administrador</span> L'alta i l'edició de persones, perfils i responsabilitats és exclusiva de l'Administrador de gestió acadèmica.</div>

Per donar d'alta una persona, seleccioneu **Afegeix persona** i completeu les pestanyes **Identitat**, **Perfil** i **Responsabilitats**. El perfil pot ser **PAS**, **Professorat**, **Estudiantat** o **Col·laborador extern**.

- Els perfils interns (**PAS**, **Professorat** i **Estudiantat**) creen un compte de primer accés pendent.
- El perfil **Col·laborador extern** no té compte i no es pot combinar amb altres perfils.
- Deixeu l'**Identificador corporatiu** buit si voleu que es derivi del correu corporatiu.

Per editar una persona, seleccioneu **Edita**. Podeu canviar la identitat, els perfils, les seves dades i les responsabilitats. Desactivar un perfil elimina permanentment les seves responsabilitats opcionals (per exemple, Vicedegà o coordinador de titulació); en reactivar-lo no es restableixen i cal tornar-les a assignar. No es pot desactivar l'últim perfil intern actiu ni el perfil del darrer superusuari actiu.

L'Administrador de gestió acadèmica pot gestionar comptes ordinaris, però no els comptes amb rol d'Administrador de gestió acadèmica o de superusuari. Només el superusuari pot gestionar aquests comptes.

### 11.3 Accés i seguretat del compte

> **Com funciona l'accés.** L'estat d'accés del compte és independent de l'estat dels perfils: un compte actiu amb tots els perfils desactivats no és vàlid, i un compte desactivat bloqueja l'entrada encara que tingui perfils actius. Desactivar l'accés no esborra la persona ni els perfils; en tornar-lo a activar, els perfils que estaven desactivats continuen desactivats. Les accions de seguretat com canviar el requisit d'MFA, restablir l'MFA o generar una contrasenya temporal són del superusuari perquè afecten les credencials i les sessions del compte.

<div class="role-scope is-admin"><span class="role-chip role-chip-admin">Només administrador</span> L'Administrador de gestió acadèmica pot enviar el correu d'accés, activar o desactivar l'accés i gestionar els perfils.</div>

Al menú d'accions de la fila:

- **Envia el correu d'accés** envia les instruccions d'accés quan el compte està pendent del primer accés.
- **Desactiva l'accés** requereix un **Motiu de desactivació** i tanca l'accés sense eliminar la persona, els perfils ni l'historial. Si torneu a activar l'accés, els perfils desactivats no es reactiven automàticament.
- **Activa l'accés** reactiva un compte desactivat si té algun perfil intern actiu.
- **Requereix MFA** / **Desactiva l'MFA**, **Restableix l'MFA** i **Contrasenya temporal** són accions de seguretat reservades al superusuari. La contrasenya temporal es mostra una sola vegada i la persona l'ha de canviar en el proper accés; restablir l'MFA tanca les sessions de la persona.

Els estats d'accés que podeu veure són **Actiu**, **Desactivat**, **Primer accés pendent**, **Cal canviar la contrasenya**, **Configuració d'MFA pendent** i **Sense compte**. Les persones i els perfils no s'eliminen: es desactiven i es conserven per a l'historial.

## 12. Política de persones

> **Com funciona la política de persones.** Aquesta pantalla conté dos controls molt diferents. El primer control és una porta d'accés per a la creació de sol·licituds d'oferta: bloqueja un estudiant només perquè no pugui crear sol·licituds noves, sense tocar les existents ni els treballs en curs. El segon és la disponibilitat del professorat: una exclusió és una restricció de planificació que l'aplicació té en compte en les properes assignacions de tribunals i planificacions de defenses. Cap dels dos controls envia correu a l'estudiantat o al professorat afectat; els canvis queden a l'auditoria i a l'historial.

<div class="role-scope is-admin"><span class="role-chip role-chip-admin">Només administrador</span> Aquesta secció és exclusiva de l'Administrador de gestió acadèmica.</div>

### 12.1 Accés de l'estudiantat a les sol·licituds d'oferta

> **Com funciona el bloqueig de sol·licituds.** L'accés de l'estudiantat a les sol·licituds d'oferta és una porta manual de gestió acadèmica, no un estat acadèmic del treball. **Permeses** és el valor per defecte i permet crear sol·licituds noves. **Bloquejades** impedeix crear-ne de noves, però no cancel·la les pendents, no tanca els treballs en curs i no bloqueja l'acceptació d'una sol·licitud existent ni la inscripció. Cada canvi exigeix un motiu nou i una confirmació si bloquegeu; l'estudiant no ho veu ni rep cap avís.

A la pestanya **Sol·licituds d'oferta** de **Política de persones** trieu un **Estudiant** i consulteu el seu accés actual: **Permeses** o **Bloquejades**, la data des de la qual és vigent, el motiu i qui l'ha modificat.

Per canviar l'accés:

1. Trieu el nou estat a **Sol·licituds d'oferta**.
2. Escriviu un **Motiu** nou (obligatori; no es reutilitza el motiu anterior).
3. Deseu el canvi. Si passeu l'estudiant a **Bloquejades**, cal confirmar el diàleg **Voleu bloquejar les sol·licituds d'oferta de [estudiant]?**.

El bloqueig només impedeix crear sol·licituds d'oferta noves. Les sol·licituds existents, els treballs en curs i els registres de la Secretaria acadèmica no es veuen afectats. L'estudiant no rep cap notificació ni veu aquest estat. Cada canvi queda registrat a l'**Historial d'accés** amb data, estat, motiu i persona que l'ha modificat.

### 12.2 Disponibilitat del professorat

> **Com funciona una exclusió de disponibilitat.** Una exclusió s'aplica a un professor durant tot un període acadèmic o una convocatòria concreta i és un filtre previ per a l'assignació de tribunals i la planificació de defenses. El factor de capacitat pot ser 0,00 (el professor no és candidat en aquella convocatòria) o un valor intermedi que redueix la seva capacitat de càrrega. Les exclusions no reescriuen els tribunals ja nomenats ni les defenses ja programades: afecten les properes execucions de l'assignació de tribunals i de la planificació de defenses. Per això una cancel·lació no canvia una cita ja confirmada; només allibera el professorat per a les properes assignacions i planificacions. Les exclusions solapades actives es rebutgen i la nota privada no s'inclou a les instantànies ni als diagnòstics de planificació.

A la pestanya **Disponibilitat del professorat** es mostren les exclusions de disponibilitat amb el professor, el període acadèmic, la convocatòria (o **Període complet**), la categoria del motiu, el factor de capacitat, l'estat i les accions.

Per afegir una exclusió, seleccioneu **Afegeix una exclusió** i completeu el calaix **Afegeix una exclusió de disponibilitat**:

- **Professor** i **Període acadèmic**;
- **Convocatòria** o **Període complet** si afecta tot el període;
- **Categoria del motiu**: **Baixa**, **Any sabàtic**, **Càrrega reduïda** o **Altres**;
- **Factor de capacitat** de 0,00 a 1,00: 0,00 exclou el professorat de les assignacions i els valors intermedis en redueixen la capacitat;
- **Nota privada** opcional.

<figure class="manual-figure manual-figure-narrow">
  <img src="assets/clerk/disponibilitat-exclusio.png" alt="Formulari Afegeix una exclusió de disponibilitat amb professor, període, convocatòria, categoria del motiu, factor de capacitat i nota privada." />
  <figcaption><strong>Figura 12.</strong> Formulari <strong>Afegeix una exclusió de disponibilitat</strong>: professor, període o convocatòria, categoria del motiu, factor de capacitat i nota privada. El factor 0,00 exclou el professorat de les assignacions. Dades de demostració.</figcaption>
</figure>

Per a **Baixa** i **Any sabàtic**, si no s'indica factor, s'aplica 0,00; per a **Càrrega reduïda** i **Altres**, el factor és obligatori. Les exclusions solapades per al mateix professorat i període es rebutgen amb un missatge d'error.

Per cancel·lar una exclusió activa, seleccioneu **Cancel·la l'exclusió** i confirmeu el diàleg. L'exclusió es conserva a la taula com a **Cancel·lada** i el professorat torna a estar disponible per a les planificacions futures. La nota privada no entra a les instantànies de planificació, als diagnòstics ni al tribunal.

## 13. Dades de referència

> **Com funcionen les dades de referència.** Són el vocabulari i el calendari compartits de tot l'aplicació. L'estructura bàsica és: **curs acadèmic** → **període acadèmic** → **convocatòries de defensa**; al costat hi ha les **titulacions** (simples o dobles graus), les **àrees de coneixement**, les **aules** i els **paràmetres** de cada convocatòria. Les ofertes, les sol·licituds, la matrícula, els tribunals i la planificació validen les seves dades contra aquesta referència. Per això un canvi aquí pot afectar molts expedients: desactivar una titulació cancel·la treballs no inscrits i sol·licituds pendents, i canviar dates o capacitats pot quedar bloquejat per defenses confirmades. Tots els canvis queden registrats a l'auditoria.

### 13.1 Consultar i editar

<div class="role-scope is-all"><span class="role-chip role-chip-all">Tots dos</span> Els dos rols poden consultar les dades de referència.</div>

<div class="role-scope is-admin"><span class="role-chip role-chip-admin">Només administrador</span> Només l'Administrador de gestió acadèmica pot crear, editar, activar o desactivar registres de referència.</div>

Obriu **Dades de referència**. Les pestanyes són **Cursos acadèmics**, **Períodes acadèmics**, **Titulacions**, **Àrees de coneixement**, **Aules** i **Convocatòries de defensa**.

- **Cursos acadèmics**: codi, nom, dates d'inici i fi i estat.
- **Períodes acadèmics**: curs acadèmic, codi, nom, seqüència, dates, **Termini d'inscripció**, **Obertura de matrícula**, **Tancament de matrícula** i estat.
- **Titulacions**: codi, nom, tipus (**Titulació simple** o **Doble grau**), nivell (**Grau** o **Màster**), crèdits TFE i estat. Un doble grau es crea a partir de dues titulacions simples actives del mateix nivell; els seus crèdits són la suma de les titulacions base. Els crèdits d'una titulació simple són immutables un cop informats.
- **Àrees de coneixement**: codi, nom, descripció i estat. Són les àrees de referència del professorat i de la classificació d'ofertes.
- **Aules**: codi, nom, **Defenses simultànies** (1 significa ús exclusiu) i estat.
- **Convocatòries de defensa**: període acadèmic, codi, nom, tipus (**Ordinària** o **Addicional**), **Termini de lliurament**, **Inici de la defensa**, **Fi de la defensa**, **Límit de servei consecutiu K**, **Defenses simultànies màximes**, **Límit de temps del planificador (segons)**, **Termini d'incidències del tribunal (setmanes)** i estat.

El **Termini de lliurament** és l'única data límit de la convocatòria: marca el final del termini perquè l'estudiant pugui pujar el lliurament i perquè el director o tutor actual l'aprovi normalment per a defensa. No hi ha un termini separat d'aprovació. Quan arriba aquesta data, les matrícules en estat **Matriculat** o **En revisió** que no tenen autorització passen a **Caducat**, es cancel·len les defenses i, si la convocatòria és ordinària, s'activa l'elegibilitat per a la convocatòria addicional.

El **Termini d'incidències** es calcula en setmanes abans de l'inici del període de defensa: les incidències es tanquen a les 00:00 del dia resultant. Un valor 0 les tanca a l'inici del període de defensa.

Els canvis queden registrats a l'auditoria. En desactivar un registre, l'aplicació demana confirmació i el registre es conserva a l'historial; es pot tornar a activar més endavant.

### 13.2 Efectes de desactivar una titulació

> **Per què la desactivació és tan contundent.** Una titulació desactivada no ha d'acceptar ofertes ni assignacions noves, però els treballs ja inscrits es conserven perquè formen part de l'expedient acadèmic. Per això l'aplicació cancel·la només el que encara no ha arribat a la inscripció i retorna les ofertes afectades a esborrany. Com que aquestes cancel·lacions són irreversibles, cal revisar l'avís i confirmar l'acció amb consciència que tornar a activar la titulació no restaura res.

Desactivar una titulació té efectes en cascada. L'aplicació ho avisa abans de confirmar:

- es cancel·len les sol·licituds d'oferta pendents;
- es cancel·len tots els treballs encara no inscrits de la titulació o del doble grau;
- les ofertes afectades tornen a esborrany;
- si es tracta d'una titulació simple, els dobles graus que la inclouen també es desactiven amb el mateix efecte;
- estudiants i professorat reben un avís.

Tornar a activar la titulació no restaura les sol·licituds, els treballs ni les ofertes afectades.

### 13.3 Bloquejos de configuració

> **Per què existeixen els bloquejos.** Un cop hi ha una defensa confirmada, la data, l'aula, la capacitat i el tribunal formen part d'un compromís ferm amb l'estudiantat i el professorat. Els bloquejos impedeixen que una edició de referència o de franges invalidi una cita sense passar pels circuits de reprogramació o substitució, que són els que generen avisos i historial.

Les convocatòries, les aules i les franges tenen bloquejos de seguretat per protegir defenses confirmades. Entre altres:

- no es pot canviar el període de defensa d'una convocatòria si ja hi ha defenses o una execució de planificació pendent o en curs;
- no es pot canviar el límit de servei consecutiu ni el màxim de defenses simultànies si hi ha defenses confirmades;
- no es pot reduir la capacitat d'una aula per sota de les defenses confirmades que ja acull, ni desactivar una aula amb defenses confirmades;
- no es pot bloquejar una franja d'aula que ja té una defensa confirmada.

Si l'aplicació rebutja un canvi per aquest motiu, reviseu primer les defenses i les execucions de planificació afectades.

## 14. Configuració

> **Com funciona la configuració.** Aquests paràmetres són globals per a tot el desplegament i afecten el comportament de tot el circuit: el llindar d'inactivitat decideix quan una oferta publicada sense interès nou torna a esborrany; la retenció controla només la visibilitat temporal dels treballs defensats a les llistes, no l'esborrat de dades; i la signatura s'afegeix en el moment d'enviar els correus del flux de treball. Com que són decisions de política i no operatives, l'Administrador de gestió acadèmica les pot consultar però només el superusuari les modifica.

<div class="role-scope is-admin"><span class="role-chip role-chip-admin">Només administrador</span> L'Administrador de gestió acadèmica pot consultar la configuració, però no modificar-la.</div>

<div class="role-scope is-super"><span class="role-chip role-chip-super">Només superusuari</span> L'edició de la configuració és exclusiva del superusuari.</div>

A **Configuració** es mostren tres blocs:

- **Política d'ofertes**: llindar d'inactivitat en períodes acadèmics complets. Una oferta publicada sense interès nou durant aquest nombre de períodes torna a esborrany.
- **Signatura dels correus**: signatura en català i en anglès, en text pla, fins a 200 caràcters. S'afegeix als correus del flux de treball, però no als correus de seguretat. Si es deixa buida, s'utilitza la predeterminada.
- **Retenció de treballs defensats**: dies que un treball defensat roman visible a les llistes, de 0 a 365. Amb 0 desapareix el mateix dia de la defensa; sense cita confirmada s'utilitza el final del període de defensa de la convocatòria.

## 15. Cua de sortida

> **Com funciona la cua de sortida.** Els correus del flux de treball no s'envien durant la transacció que canvia l'estat: s'escriuen a la cua en la mateixa transacció i un treballador els envia després. Per això la cua és la font de veritat per saber si un avís està pendent, en curs, completat o fallit definitivament. Un esdeveniment **Fallit definitiu** ha esgotat els reintents; podeu tornar-lo a posar a la cua amb **Reintenta**, però abans convé comprovar el destinatari i el motiu de l'error. La cua no canvia l'estat del treball ni substitueix una acció de l'aplicació.

<div class="role-scope is-admin"><span class="role-chip role-chip-admin">Només administrador</span> Aquesta secció és exclusiva de l'Administrador de gestió acadèmica.</div>

A **Cua de sortida** podeu consultar els correus transaccionals pendents, en curs, completats o amb fallit definitiu. La pàgina s'actualitza automàticament i permet filtrar per **Estat**.

- **Posa a la cua un missatge de prova**: indiqueu el **Destinatari** i l'**Idioma del correu** i seleccioneu **Envia el correu de prova**.
- Per als esdeveniments en estat **Fallit definitiu**, el botó **Reintenta** torna a posar l'esdeveniment a la cua. El **Motiu** mostra el darrer error.

Entre els esdeveniments que podeu veure a la cua hi ha els nous avisos de lliurament: **Lliurament pendent de revisió**, **Lliurament aprovat per a la defensa**, **Dossier de defensa disponible**, **Data límit de lliurament superada**, **Recordatori de data límit de lliurament** i **Recordatori de revisió del lliurament**.

La cua és una eina de diagnòstic i suport; no substituïu amb un correu de prova una acció que hàgiu de fer a l'aplicació.

## 16. Notificacions i comunicacions

> **Com funcionen els avisos.** El correu és una conseqüència del canvi d'estat, no el registre oficial: l'estat sempre es consulta a l'aplicació. Per a cada canvi d'estat s'envia com a màxim un correu per persona; si una persona té diversos rols, rep un sol avís; i qui ha fet l'acció no rep còpia. Els destinataris poden ser l'estudiant, la direcció o tutoria, la supervisió, el tribunal o el professorat que ha informat d'una incidència. Els avisos de seguretat i compte són l'excepció i sempre arriben al titular.

<div class="role-scope is-all"><span class="role-chip role-chip-all">Tots dos</span> Les regles de notificació són les mateixes per als dos rols.</div>

L'aplicació envia correu a la persona afectada quan una acció vostra canvia el seu estat o li crea una acció pendent. No rebeu correu per les vostres pròpies accions: la confirmació apareix a la pantalla. Els avisos de seguretat i compte sempre arriben al titular.

Aquestes són les fites habituals que generen avís:

- **Inscripció confirmada**: estudiant i director o tutor.
- **Inscripció rebutjada**: estudiant, direcció i tutoria, codirecció, direcció externa i estudiants interessats, amb el motiu i les notes.
- **Elegibilitat confirmada o corregida**: estudiant.
- **Matrícula tardana confirmada**: estudiant.
- **Inscripció corregida (desinscripció)**: estudiant i supervisió.
- **Cita de defensa confirmada, reprogramada o cancel·lada**: estudiant, tribunal i supervisió.
- **Substitució de tribunal completada**: membre substituït, nou tribunal i direcció o tutoria interna; si la cita és provisional, l'avís arriba en confirmar-se.
- **Incidència descartada o substitució vinculada rebutjada**: professorat que va informar de la incidència.
- **Lliurament pujat o substituït**: director o tutor actual, amb el títol, la convocatòria, la versió i la data límit; no inclou comprovacions, avaluació ni informe privat.
- **Recordatori de revisió del lliurament**: director o tutor actual, quan la versió activa porta 5 dies pendent de revisió o falten 2 dies per a la data límit.
- **Recordatori de data límit de lliurament**: estudiant, 7 dies i 2 dies abans de la data límit.
- **Lliurament aprovat per a la defensa**: estudiant; també s'usa en l'aprovació excepcional del Vicedegà.
- **Dossier de defensa disponible**: membres del tribunal actual quan el lliurament s'aprova o quan el tribunal es constitueix després de l'aprovació.
- **Data límit de lliurament superada**: estudiant, director o tutor actual i tribunal actual, consolidat en un sol avís per persona; si hi havia una cita, inclou la cancel·lació i no s'envia un avís separat de cancel·lació per la caducitat.

Els recordatoris no s'escalen automàticament al Vicedegà ni a la Gestió acadèmica i no s'envien després del termini. No hi ha avís quan un lliurament es deixa sense aprovar perquè l'aplicació no té cap estat de «canvis sol·licitats» ni cap acció de rebuig.

Els destinataris es resolen per persona: si una persona té diversos rols, rep un sol avís per estat. El correu del flux de treball no s'envia a qui ha fet l'acció.

Si no rebeu un correu que espereu, comproveu primer l'adreça i el correu brossa, actualitzeu la pàgina per confirmar que l'acció s'ha completat i consulteu la **Cua de sortida** si hi teniu accés. No repetiu l'acció si ja consta com a feta.

## 17. Situacions no estàndard i a qui contacto

> **Com llegir aquesta taula.** La majoria de situacions no estàndard són conseqüència de l'estat del registre, del rol o d'una altra persona que ha canviat una dada. Abans de repetir una operació, actualitzeu la pàgina i comproveu l'estat; les accions queden registrades a l'auditoria i a l'historial, i no s'han de duplicar. Si el problema és de permisos o de política, el contacte és el superusuari; si és un fet acadèmic, la Secretaria acadèmica; si és tècnic, el suport.

### 17.1 Taula de diagnòstic

| Què veieu | Causa habitual | Què feu |
|---|---|---|
| No trobo una secció al menú. | El vostre rol no la té assignada, per exemple **Substitucions de tribunals** o **Franges de defensa** per a un Administratiu. | Comproveu el rol o demaneu el canvi a qui correspongui. |
| No puc completar una operació. | Requereix Administrador de gestió acadèmica o superusuari. | Demaneu-ho a un compte amb el rol adequat. |
| Una llista o un detall no mostren el canvi. | La pàgina és desactualitzada o una altra persona ha modificat el registre. | Actualitzeu la pàgina; si apareix un error de versió, torneu a obrir el registre. |
| No puc aplicar un lot CSV. | El lot no és **Validat**, ja s'ha aplicat o conté una operació reservada a un altre rol. | Reviseu l'estat i els errors del lot; feu les correccions pel detall del treball. |
| La inscripció d'una tasca no avança. | La tasca és **Completada**, **Fallida** o **Cancel·lada**, o el treball ja no és pendent d'inscripció. | Actualitzeu la pàgina i consulteu l'historial de la tasca i del treball. |
| No puc confirmar o corregir una elegibilitat. | El treball ja té una matrícula, no hi ha una decisió vigent o l'operació requereix administrador. | Reviseu l'historial; demaneu la correcció a un administrador si escau. |
| No puc confirmar la matrícula. | Falta una elegibilitat positiva vigent, la convocatòria o el període no és actiu, el treball ja està matriculat en aquella convocatòria o l'estudiant té una altra matrícula de període activa. | Completeu l'elegibilitat, reviseu la convocatòria o la matrícula de període existent; cancel·leu la matrícula si cal. |
| La matrícula ha caducat (**Caducat**) o el treball apareix com a **Tancat**. | Ha arribat la data límit de lliurament sense autorització per a defensa. Les defenses d'aquella convocatòria s'han cancel·lat i, si era ordinària, s'ha activat l'elegibilitat addicional. | No repetiu cap acció de matrícula ni de planificació. Reviseu les dates i el tribunal; el Vicedegà pot valorar l'aprovació excepcional si es compleixen els requisits. |
| No puc planificar un treball. | El treball està **Tancat** o **Defensat**, la matrícula ha caducat o no té tribunal actiu. | Els treballs amb la matrícula caducada no són planificables. Comproveu l'estat de la matrícula i el tribunal; si hi ha hagut una aprovació excepcional, reconcilieu les defenses i torneu a planificar. |
| No veig l'avaluació, les comprovacions o l'informe privat. | Són dades privades del director o tutor actual; la Gestió acadèmica només consulta l'estat operatiu. L'informe privat congelat només és visible per al tribunal actual dins del dossier. | No hi podeu accedir des dels rols de gestió. Adreceu-vos al director o tutor actual o al Vicedegà segons el circuit. |
| No veig el **Registre d'accés al lliurament**. | El registre és exclusiu de l'Administrador de gestió acadèmica (i del Vicedegà i el superusuari); l'Administratiu no hi té accés. També pot faltar una versió activa. | Comproveu el rol o demaneu-ho a un administrador. |
| La planificació dona **No factible**. | No hi ha cap pla que compleixi aules, franges, tribunals, disponibilitat i límits. | Reviseu els diagnòstics, les aules, les franges, la disponibilitat i les dades de referència. |
| No puc reprogramar o cancel·lar una defensa confirmada. | Requereix Administrador de gestió acadèmica, o hi ha una execució de planificació pendent o en curs, o la franja és passada. | Demaneu-ho a un administrador o espereu que acabi l'execució. |
| No puc bloquejar una franja d'aula. | La franja ja té una defensa confirmada o un bloqueig existent. | Trieu una altra franja o allibereu el bloqueig existent. |
| No puc desactivar una titulació o un perfil. | Hi ha una regla de protecció: última persona interna, darrer superusuari o defensa confirmada. | Reviseu el missatge i les dades dependents. |
| La sessió ha caducat. | Heu estat inactiu massa estona. | Torneu a entrar; no repetiu l'acció fins a confirmar l'estat. |

### 17.2 A qui contacto

| Situació | Contacte |
|---|---|
| Permisos, rols, MFA, contrasenyes temporals, comptes de gestió o superusuari | Superusuari |
| Configuració, política d'ofertes, retenció o signatura dels correus | Superusuari |
| Confidencialitat, decisió d'incidències de tribunal i aprovació excepcional d'un lliurament | Vicedegà |
| Inscripció, matrícula o expedient acadèmic | Secretaria acadèmica |
| Estat operatiu del lliurament o substitució d'un tribunal | Gestió acadèmica; si afecta la revisió o l'aprovació, el director o tutor actual o el Vicedegà |
| Dossier de defensa | Tribunal actual; Vicedegà o coordinació de titulació en supervisió. La Gestió acadèmica no hi té accés. |
| Esquemes d'avaluació (rúbriques del director o tutor) | Superusuari |
| Errors d'accés o errors tècnics | Suport tècnic de la Universitat |
| Dubtes sobre una substitució, una planificació o una referència | Superusuari o suport tècnic, segons si és una decisió de política o un error de funcionament |

## 18. Checklist i preguntes freqüents

### 18.1 Abans de completar una inscripció

- [ ] Heu comprovat l'estudiant, el treball i la titulació.
- [ ] Teniu el curs acadèmic i la referència externa de l'expedient acadèmic.
- [ ] Si rebutgeu, heu triat el motiu estructurat i heu escrit les notes.
- [ ] Heu entès que el rebuig retorna l'oferta a publicada i la sol·licitud a pendent.

### 18.2 Abans de confirmar una matrícula

- [ ] La convocatòria i el període són actius.
- [ ] L'estudiant té una decisió d'elegibilitat positiva vigent abans del tancament, o un administrador la concedeix amb la matrícula.
- [ ] L'origen de la matrícula correspon al tipus de convocatòria.
- [ ] Per a una matrícula ordinària tardana, heu indicat el motiu.
- [ ] Si és matrícula addicional, la matrícula ordinària del mateix període ha acabat i existeix una matrícula de període activa.

### 18.3 Abans d'aplicar un lot CSV

- [ ] La plantilla i la capçalera coincideixen.
- [ ] Heu revisat la simulació i les files invàlides.
- [ ] Les files que voleu aplicar no contenen correccions ni operacions reservades a un altre rol.
- [ ] Heu confirmat que el lot és **Validat**.

### 18.4 Preguntes freqüents

**Quina diferència hi ha entre l'Administratiu i l'Administrador de gestió acadèmica?**  
L'Administratiu pot fer la gestió diària: consultar, completar inscripcions, registrar elegibilitat inicial, confirmar matrícules, importar lots, executar tribunals i planificació, gestionar defenses provisionals i consultar l'estat operatiu dels lliuraments. L'Administrador de gestió acadèmica hi afegeix correccions, govern de persones i referències, substitucions, franges de defensa, consulta del registre d'accés al lliurament, cua de sortida i configuració de consulta.

**Puc corregir una elegibilitat o una matrícula?**  
Només l'Administrador de gestió acadèmica, des de **Fets oficials d'aquest treball**. Si el treball ja té una matrícula, la finestra de correcció de l'elegibilitat és tancada. Els lots CSV no fan correccions.

**Puc tornar a executar l'assignació de tribunals o la planificació de defenses?**<br>
Sí. Cada execució genera una tongada nova i queda a l'historial. En l'assignació de tribunals, les tongades són additives: la nova execució només assigna tribunal als treballs que encara no en tenen i no modifica els tribunals actius; si cal canviar-ne un, feu una substitució. En la planificació, cada execució torna a calcular les defenses **Provisional** vigents respectant les **Confirmada** com a fixes; les provisionals que canvien de franja o aula queden **Substituïdes** i es crea una cita provisional nova.

**Es pot recalcular una tongada?**<br>
No hi ha cap acció per recalcular una tongada ja registrada. Per obtenir una tongada nova, torneu a executar l'assignació o torneu a sol·licitar la planificació. Les execucions i les tongades anteriors es conserven a l'historial; en la planificació, una execució nova pot mantenir o substituir les defenses provisionals vigents, però mai no recalcula les **Confirmada**.

**Puc veure la tongada d'una execució concreta?**<br>
No hi ha una pantalla separada per a cada tongada. El detall de l'execució mostra l'estat, els recomptes, la política i els diagnòstics, però no la llista de tribunals o defenses que la formen. Els tribunals es consulten a **Tribunals** i les defenses a **Defenses**; totes dues taules recullen el resultat acumulat de la convocatòria, sense agrupar per execució, i inclouen els canvis manuals o les substitucions posteriors.

**Per què un lot de rebuig d'inscripció falla?**  
El rebuig d'inscripcions dins d'un lot CSV requereix Administrador de gestió acadèmica. Podeu completar la tasca singular des de **Secretaria acadèmica**.

**Per què no veig la Política de persones o les Franges de defensa?**  
Són seccions de només administrador. L'Administratiu no les té assignades.

**Quan s'envia l'avís d'una defensa?**  
En confirmar, reprogramar o cancel·lar una defensa confirmada, o en confirmar una defensa provisional. Moure o cancel·lar una defensa provisional no envia cap correu.

**Qui decideix una incidència de tribunal?**  
El Vicedegà. L'Administrador de gestió acadèmica només rebrà la substitució a la cua si la incidència s'accepta i la substitució no es pot completar de seguida.

**Els canvis a les dades de referència són reversibles?**  
Els registres es poden tornar a activar, però les conseqüències de desactivar una titulació (sol·licituds cancel·lades, treballs no inscrits cancel·lats i ofertes retornades a esborrany) no es restauren automàticament.

**Què passa si rebutjo una inscripció?**  
El treball es cancel·la, la tasca queda a l'historial com a fallida, l'oferta torna a estar publicada i la sol·licitud acceptada torna a estar pendent. L'estudiant, la direcció o tutoria, la codirecció, la direcció externa i els estudiants interessats reben l'avís. El treball rebutjat es conserva com a historial amb el motiu i les notes.

**Per què no puc canviar un membre d'un tribunal directament?**  
Perquè els canvis de tribunal han de quedar traçats i han de complir les regles de substitució. Tant les incidències acceptades pel Vicedegà com les substitucions excepcionals de l'Administrador de gestió acadèmica passen pel circuit de **Substitucions de tribunals** i validen de nou disponibilitat, titulacions, àmbits, conflictes i cita.

**Una exclusió de disponibilitat canvia una defensa ja programada?**  
No. Les exclusions afecten les properes assignacions de tribunals i planificacions. Per canviar una defensa ja assignada o confirmada cal fer servir el circuit de substitució o de reprogramació corresponent.

**Per què bloquejar les sol·licituds d'oferta d'un estudiant no atura el seu treball?**<br>
Perquè el bloqueig només impedeix crear sol·licituds noves. Les sol·licituds pendents, els treballs en curs, l'acord, la inscripció i la matrícula continuen el seu circuit normal.

**Què és la matrícula de període?**<br>
És el conjunt format per la matrícula d'un estudiant en un treball i un període acadèmic. Pot incloure una matrícula ordinària o ordinària tardana i, si escau, una d'addicional. Només pot haver-hi una matrícula de període activa per estudiant; una matrícula addicional requereix que aquesta matrícula de període existeixi i que la matrícula ordinària hagi acabat.

**Qui revisa i aprova el lliurament?**<br>
El director o tutor actual: director en modalitat A i tutor intern en modalitat B. La Gestió acadèmica i la Secretaria només consulten l'estat operatiu. En casos excepcionals, el Vicedegà pot aprovar-lo amb motiu i auditoria. Els codirectors interns tenen accés de només lectura als fitxers, sense revisió ni aprovació.

**Què veig dels lliuraments des del detall del treball?**<br>
Veieu el bloc **Estat del lliurament i la revisió**, amb la convocatòria i l'estat de la matrícula, l'**Estat** (**Obert per al lliurament** o **Bloquejat després de l'aprovació**), la **Versió activa** i la data de bloqueig. No veieu el contingut dels fitxers, les comprovacions, l'avaluació ni l'informe privat.

**Quan puc obrir el registre d'accés al lliurament?**<br>
Només l'Administrador de gestió acadèmica pot obrir-lo des del detall del treball quan hi ha una versió activa (també el Vicedegà i el superusuari per funcions de supervisió). L'Administratiu no hi té accés. El registre mostra lectures i descàrregues sensibles, no contingut de fitxers ni valoracions.

**Què passa si arriba la data límit de lliurament sense aprovació?**<br>
La matrícula passa a **Caducat**; qualsevol cita provisional o confirmada d'aquella convocatòria es cancel·la i el tribunal es conserva. Si la matrícula era de la convocatòria ordinària, l'estudiant queda elegible per a la convocatòria addicional; una matrícula de la convocatòria addicional que caduca no genera cap elegibilitat nova. El Vicedegà pot valorar l'aprovació excepcional si es compleixen els requisits.

**Com afecta una substitució de tribunal al dossier?**<br>
Si el lliurament ja està aprovat, el membre sortint perd l'accés al dossier immediatament, els membres que continuen el conserven i el nou membre el rep. L'historial de concessions i accessos es conserva.

**Puc crear o modificar un esquema d'avaluació?**<br>
No. L'administració dels esquemes d'avaluació i de les rúbriques del director o tutor és exclusiva del superusuari. Si cal un canvi o falta una rúbrica activa, contacteu amb el superusuari.

## 19. Glossari i estats

### 19.1 Termes

| Terme | Significat |
|---|---|
| **Persona** | Identitat real representada una sola vegada al directori, tingui o no compte d'accés. |
| **Compte** | Accés d'inici de sessió associat a una persona. Una persona pot tenir diversos perfils dins del mateix compte. |
| **Perfil** | Tipus de relació d'una persona amb la Universitat: PAS, Professorat, Estudiantat o Col·laborador extern. |
| **Rol o responsabilitat** | Permisos o funcions addicionals associats a un perfil. Les responsabilitats opcionals es perden si es desactiva el perfil. |
| **Administratiu** | Rol bàsic del personal de gestió (`CLERK_PLAIN`). |
| **Administrador de gestió acadèmica** | Rol opcional del personal de gestió (`CLERK_ADMIN`) amb permisos addicionals de correcció, referències, persones, substitucions i configuració de consulta. |
| **Superusuari** | Compte amb privilegis tècnics complets. Les operacions exclusives s'indiquen al manual. |
| **Titular de l'oferta** | Director o tutor que crea i publica l'oferta, en decideix les sol·licituds i acompanya el treball. |
| **Supervisió** | Conjunt de rols que acompanyen el treball: director o tutor, codirector i director extern. |
| **Curs acadèmic** | Contenidor de períodes acadèmics, convocatòries i polítiques. |
| **Període acadèmic** | Divisió del curs acadèmic amb dates, matrícula i convocatòries de defensa. |
| **Convocatòria** | Període de defensa dins d'un període acadèmic; pot ser ordinària o addicional. |
| **Capacitat / factor de capacitat** | Grau de disponibilitat d'un professor per a una convocatòria; 0,00 l'exclou i els valors intermedis redueixen la càrrega. |
| **Secretaria acadèmica** | Oficina que confirma la inscripció i els actes acadèmics formals. |
| **Gestió acadèmica** | Funció administrativa àmplia que inclou matrícula, expedients, títols i processos formals. |
| **Inscripció** | Confirmació de la Secretaria acadèmica que el treball queda inscrit a l'expedient. |
| **Matrícula de període** | Agrupa la matrícula d'un estudiant en un treball i un període acadèmic; pot contenir una matrícula ordinària o tardana i, si escau, una d'addicional. Només pot haver-hi una matrícula de període activa per estudiant. |
| **Matrícula** | Registre oficial de l'estudiant a una convocatòria de defensa. Cada matrícula ordinària, tardana o addicional correspon a una convocatòria dins la matrícula de període; la matrícula addicional no concedeix elegibilitat nova. |
| **Treball matriculat** | Treball que té una matrícula activa en una convocatòria de defensa. |
| **Lliurament** | Conjunt de versions de la memòria i del material complementari presentades en una convocatòria. |
| **Versió del lliurament** | Cada pujada immutable del lliurament. La vigent és **Activa**; les anteriors queden **Substituïda**. |
| **Memòria** | Document PDF obligatori de cada versió del lliurament. |
| **Material complementari** | Fitxer opcional `.zip`, `.tar.gz` o `.tgz` que acompanya la memòria. |
| **Comprovació de plagi / format** | Declaracions afirmatives obligatòries del director o tutor actual per a la versió activa; no requereixen cap fitxer ni informe de suport. |
| **Avaluació del director o tutor** | Aplicació privada de la rúbrica del director o tutor a la versió activa; es completa abans de l'aprovació i es congela amb ella. |
| **Rúbrica** | Conjunt ponderat de dimensions d'avaluació. |
| **Esquema d'avaluació** | Definició versionada de les rúbriques, els pesos i els criteris d'avaluació; l'administra exclusivament el superusuari. |
| **Informe privat pel tribunal** | Text opcional del director o tutor actual visible només per al tribunal actual després de l'aprovació; queda congelat amb la versió aprovada. |
| **Aprovació per a defensa** | Decisió del director o tutor actual que bloqueja el lliurament i deixa el treball **Autoritzat per a defensa**. |
| **Aprovació excepcional** | Aprovació per a defensa feta pel Vicedegà amb categoria, motiu i auditoria quan el director o tutor no hi pot intervenir. |
| **Dossier de defensa** | Conjunt format per la versió aprovada, l'informe privat congelat i les dades de defensa disponibles per al tribunal actual. No inclou comprovacions ni avaluació del director o tutor. |
| **Registre d'accés** | Registre append-only de lectures i descàrregues sensibles d'un lliurament o dossier; només el consulten l'Administrador de gestió acadèmica, el Vicedegà i el superusuari. |
| **Elegibilitat** | Decisió permanent de la Secretaria acadèmica que permet matricular un treball en una convocatòria ordinària. |
| **Incidència** | Situació que impedeix a un membre del tribunal participar-hi. |
| **Substitució de tribunal** | Canvi d'un membre o del tribunal després d'una incidència o d'una decisió administrativa. |
| **Execució** | Cada vegada que es demana o s'executa l'assignació de tribunals o la planificació de defenses. Té estat, abast, instantània de dades i política, diagnòstics i resultat. |
| **Tongada de tribunals** | Conjunt de tribunals assignats o reutilitzats que produeix una execució de l'assignació de tribunals. Les tongades són additives: no modifiquen els tribunals ja actius i es conserven a l'historial. No té una llista pròpia a la interfície; el resultat acumulat es consulta a **Tribunals**. |
| **Tongada de planificació** | Conjunt de defenses **Provisional** i diagnòstics que proposa una execució de la planificació de defenses. Cada execució nova torna a calcular les defenses provisionals vigents i genera una tongada nova; les **Confirmada** queden fixes. No té una llista pròpia a la interfície; el resultat acumulat es consulta a **Defenses**. |
| **Pla de defenses** | Proposta completa d'una execució de planificació, formada per les defenses **Provisional** de la tongada i els diagnòstics. El botó **Confirmar el pla** fa fermes totes les defenses provisionals que encara en formen part. |
| **Cita de defensa** | Defensa programada amb data, hora i aula; pot ser provisional o confirmada. |
| **Exclusió de disponibilitat** | Període aprovat en què un professor no pot ser assignat. |

### 19.2 Estats del compte i de les persones

| Estat | Significat |
|---|---|
| **Actiu** | El compte o el perfil es pot utilitzar. |
| **Desactivat** | El compte o el perfil no permet l'accés. |
| **Primer accés pendent** | El compte encara no ha completat l'activació. |
| **Cal canviar la contrasenya** | La persona ha de canviar la contrasenya abans de continuar. |
| **Configuració d'MFA pendent** | El compte requereix MFA i encara no l'ha configurada. |
| **Sense compte** | La persona no té compte d'accés, com els col·laboradors externs. |

### 19.3 Estats de les tasques i dels lots

| Estat | Significat |
|---|---|
| **Pendent** | La tasca o el lot espera una acció. |
| **Completat** | La tasca o el lot ha acabat correctament. |
| **Fallit** | La tasca o el lot ha acabat amb error; en una inscripció rebutjada, el treball queda cancel·lat. |
| **Cancel·lat** | La tasca o l'element s'ha anul·lat. |
| **Validat** | El lot CSV s'ha simulat i encara no s'ha aplicat. |
| **Aplicat** | Les files vàlides del lot CSV s'han aplicat. |
| **Rebutjat** | El lot CSV no ha superat la validació del fitxer. |
| **Descartat** | El lot CSV s'ha descartat sense aplicar. |

### 19.4 Estats de les execucions, de les defenses i dels tribunals

| Estat | Significat |
|---|---|
| **Pendent** | L'execució encara no ha començat, o la cita encara no és ferma. |
| **En curs** | L'execució s'està duent a terme. |
| **Completat** | L'execució ha acabat correctament. En l'assignació, tots els treballs s'han resolt sense diagnòstics. |
| **Parcial** | L'execució de l'assignació ha acabat amb algun treball sense tribunal o amb diagnòstics. |
| **Fallit** | L'execució ha fallat abans de produir una tongada. |
| **No factible** | L'execució de planificació ha acabat sense cap pla factible i no ha aplicat cap tongada nova. |
| **Resultat desconegut** | L'execució de planificació ha acabat sense un resultat concloent i no ha aplicat cap tongada nova. |
| **Provisional** | La cita existeix però encara no és ferma i es pot moure. |
| **Confirmada** | La cita és ferma i fixada per a planificacions posteriors. |
| **Cancel·lada** | La cita s'ha anul·lat. |
| **Substituïda** | La cita o el tribunal s'ha substituït per una altra cita o un altre tribunal. |
| **Actiu** | El tribunal o el registre és vigent. |

### 19.5 Estats de la incidència i la substitució

| Estat | Significat |
|---|---|
| **Oberta** | La incidència espera la decisió del Vicedegà. |
| **Substitució pendent** | La incidència s'ha acceptat i la substitució encara no s'ha completat. |
| **Resolta** | La substitució s'ha completat. |
| **Descartada** | La incidència no s'ha acceptat o la substitució vinculada s'ha rebutjat. |
| **Retirada** | La incidència s'ha retirat. |
| **Pendent** | La substitució espera un reintent o un rebuig. |
| **Completada** | La substitució s'ha executat. |
| **Rebutjada** | La substitució no s'ha pogut completar i s'ha tancat. |

### 19.6 Estats de l'accés de l'estudiantat a les sol·licituds d'oferta

| Estat | Significat |
|---|---|
| **Permeses** | L'estudiant pot crear sol·licituds d'oferta noves. |
| **Bloquejades** | L'estudiant no pot crear sol·licituds d'oferta noves; les existents i els treballs en curs continuen. |

### 19.7 Estats de les matrícules, dels lliuraments i de l'aprovació

| Estat | Significat |
|---|---|
| **Matriculat** | Matrícula confirmada; l'estudiant encara no ha pujat cap versió del lliurament o la revisió està pendent d'iniciar-se. |
| **En revisió** | Hi ha una versió activa; el director o tutor actual ha de revisar i aprovar el lliurament abans de la data límit. |
| **Autoritzat per a defensa** | Lliurament aprovat abans del termini o per aprovació excepcional; el lliurament està bloquejat i el dossier és disponible per al tribunal actual. |
| **Defensat** | La defensa s'ha realitzat. |
| **Caducat** | La matrícula ha arribat a la data límit de lliurament sense autorització; el treball deixa de ser planificable i les seves cites es cancel·len. |
| **Tancat** | Fase posterior tancada o treball cancel·lat. |
| **Obert per al lliurament** | El lliurament admet versions o substitucions abans de l'aprovació i del termini. |
| **Bloquejat després de l'aprovació** | El lliurament està congelat i no admet més versions. |
| **Activa** / **Substituïda** | Versió vigent o versió anterior conservada a l'historial. |
| **Completa** / **Incompleta** | Estat de les dues comprovacions obligatòries a la cua de revisió. |
| **No iniciada** / **Esborrany** / **Completada** / **Congelada** | Estat de l'avaluació de la rúbrica; **Congelada** és immutable després de l'aprovació. |
| **Present** / **Cap** | Si la versió té o no un informe privat. |

## 20. Comentaris sobre aquest esborrany

Aquesta versió del manual de gestió acadèmica inclou la revisió de contingut feta el 22 de desembre de 2026, amb les novetats de la Fase 3 sobre lliuraments, caducitat, dossier i registre d'accés. Els comentaris més útils són:

- passos que no coincideixen amb la pantalla;
- operacions que falten o que no s'expliquen prou;
- terminologia que no és la que feu servir;
- casos en què el límit entre l'Administratiu i l'Administrador de gestió acadèmica no és clar;
- casos en què el contacte o la responsabilitat no són clars.

Els comentaris es podran incorporar abans d'ampliar el manual, afegir captures i generar la versió final.
