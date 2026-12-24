# Manual de supervisió acadèmica — Vicedegà i coordinació de titulació

**Estat:** Esborrany per revisar  
**Públic:** Professorat amb rol `VICEDEAN` o `DEGREE_COORDINATOR`  
**Abast:** Supervisió acadèmica: visió general, confidencialitat, incidències de tribunals, aprovació excepcional, registre d'accés i dossier de defensa<br>
**Complementa:** Manual del professorat (`docs/manuals/teacher.ca.md`)<br>
**Versió:** 24 de desembre de 2026<br>
**Idioma:** Català

Aquest manual és un complement del *Manual del professorat*. Els rols de **Vicedegà** (`VICEDEAN`) i de **coordinador de titulació** (`DEGREE_COORDINATOR`) són responsabilitats opcionals que poden acumular els comptes amb perfil de professorat; no són comptes diferents. Els circuits ordinaris d'ofertes, sol·licituds, acord, inscripció, matrícula, lliurament, revisió i aprovació per a defensa, tribunals i defensa es descriuen al manual base.

> **Nota d'abast.** Aquesta versió descriu només les funcions de supervisió implementades actualment: consulta de la visió general del TFE, visió general de tribunals i defenses, accés de supervisió al dossier de defensa, decisió de confidencialitat, decisió d'incidències de tribunals, aprovació excepcional i consulta del registre d'accés. No inclou l'avaluació final del tribunal, les actes de defensa, els resultats acadèmics ni les funcions de resultats o distincions que encara no estiguin implementades.

> **Sobre les captures.** Les figures utilitzen dades de demostració. Els noms, títols i dates serveixen per il·lustrar el circuit i no corresponen a expedients reals.

<div class="revision-legend">

**Historial de revisions.** La taula següent recull el registre complet de revisions.

</div>

| # | Data | Canvi |
|---|---|---|
| 3 | 2026-12-24 | Actualitzats els panells del dossier de defensa: **Memòria i material complementari** (Fitxers de la versió aprovada) i **Tribunal** amb el mateix estil de fets que el nomenament de defensa. |
| 2 | 2026-12-23 | Unificada la terminologia catalana a «director o tutor» a l'avaluació, la rúbrica i l'informe privat. |
| 1 | 2026-12-22 | Nou document. Manual complementari del professorat per als rols de Vicedegà i coordinador de titulació: rols i marcadors, visió general, dossier de supervisió, confidencialitat, incidències de tribunals, aprovació excepcional, registre d'accés, notificacions, diagnòstics, glossari i preguntes freqüents. |

## 1. Com llegir aquest manual

El manual està organitzat per tasques i per rols. Cada apartat indica quan cal actuar, què es pot fer a l'aplicació, quines conseqüències té i què cal fer si alguna cosa no funciona.

Els noms en **negreta** són les etiquetes que veieu a la pantalla. Els termes compartits amb la resta del professorat s'expliquen al glossari del *Manual del professorat*; aquí només es repeteixen els que són necessaris per entendre la supervisió.

A més dels passos, cada funcionalitat important inclou un bloqueig **Com funciona** que explica per què existeix, qui hi intervé i com es relaciona amb la resta del circuit.

### 1.1 Marcadors de rol

Al llarg del manual trobareu tres marcadors visuals:

<div class="role-scope is-all"><span class="role-chip role-chip-all">Tots dos</span> Pàgina, consulta o operació compartida pel <strong>Vicedegà</strong> i el <strong>coordinador de titulació</strong>, cadascun amb el seu àmbit d'accés.</div>

<div class="role-scope is-vicedean"><span class="role-chip role-chip-vicedean">Només Vicedegà</span> Operació reservada al <strong>Vicedegà</strong> (<code>VICEDEAN</code>). El coordinador de titulació no hi té accés.</div>

<div class="role-scope is-coordinator"><span class="role-chip role-chip-coordinator">Només coordinació</span> Operació o límit propi del <strong>coordinador de titulació</strong> (<code>DEGREE_COORDINATOR</code>), sempre dins dels àmbits de titulació assignats al compte.</div>

Si una secció no apareix o l'aplicació rebutja una acció amb un missatge de permisos, comproveu el rol assignat al compte i, en el cas del coordinador, els àmbits de titulació.

### 1.2 Resum de disponibilitat

| Àmbit o operació | Disponibilitat |
|---|---|
| **Visió general del TFE** | <span class="role-chip role-chip-all">Tots dos</span> |
| **Visió general de tribunals i defenses** | <span class="role-chip role-chip-all">Tots dos</span> |
| **Dossier de defensa**: consulta i descàrrega de la versió aprovada | <span class="role-chip role-chip-all">Tots dos</span> |
| **Confidencialitat** | <span class="role-chip role-chip-vicedean">Només Vicedegà</span> |
| **Incidències de tribunals** | <span class="role-chip role-chip-vicedean">Només Vicedegà</span> |
| **Aprovació excepcional** | <span class="role-chip role-chip-vicedean">Només Vicedegà</span> |
| **Registre d'accés al lliurament** | <span class="role-chip role-chip-vicedean">Només Vicedegà</span> |
| **Detall del treball**: panell operatiu **Estat del lliurament i la revisió** | <span class="role-chip role-chip-vicedean">Només Vicedegà</span> |
| Abast limitat als àmbits de titulació actius del compte | <span class="role-chip role-chip-coordinator">Només coordinació</span> |

Les diferències principals són:

- **Vicedegà:** té abast de tota l'escola i pot decidir la confidencialitat de les ofertes, acceptar o descartar incidències de tribunals, aprovar excepcionalment un lliurament i consultar el registre d'accés. També pot consultar les pàgines de supervisió i el dossier de defensa.
- **Coordinador de titulació:** té accés de només lectura a la visió general del TFE, a la visió general de tribunals i defenses i al dossier de defensa dels treballs inclosos en els seus àmbits de titulació. No pot decidir confidencialitat, incidències ni aprovacions excepcionals, ni consultar el registre d'accés.
- **Rol de professorat subjacent:** els dos rols opcionals conserven les funcions ordinàries del professorat descrites al manual base. Aquest manual només afegeix les pantalles i decisions de supervisió.

Si un compte acumula els dos rols, pot fer les operacions del Vicedegà i continua tenint l'abast de titulació del coordinador a les pàgines que en depenen.

## 2. Accés, navegació i compte

### 2.1 Entrada

Entreu amb l'**identificador corporatiu** i la contrasenya del compte. Si el compte requereix **autenticació de doble factor (MFA)**, l'aplicació us demanarà configurar-la en el primer accés i després un codi de sis dígits a cada inici de sessió.

Els rols de supervisió i els àmbits de titulació els assigna la Gestió acadèmica o el superusuari; no es poden canviar des d'aquestes pantalles. Si el compte no té el rol actiu, les seccions i accions corresponents no apareixen.

Podeu canviar l'idioma amb el selector de la barra superior. La preferència es desa al compte i es conserva entre sessions.

### 2.2 Menú de supervisió

A més de les seccions del professorat, els comptes amb rols de supervisió veuen el grup **Supervisió** al menú lateral:

| Secció | Per a què serveix | Disponibilitat |
|---|---|---|
| **Visió general del TFE** | Consulta de les ofertes obertes i dels treballs en curs. | <span class="role-chip role-chip-all">Tots dos</span> |
| **Visió general de tribunals i defenses** | Consulta de només lectura dels treballs matriculats, els tribunals i les cites de defensa. | <span class="role-chip role-chip-all">Tots dos</span> |
| **Confidencialitat** | Cua de sol·licituds de confidencialitat pendents i decisió. | <span class="role-chip role-chip-vicedean">Només Vicedegà</span> |
| **Incidències de tribunals** | Cua d'incidències dels membres del tribunal i decisió. | <span class="role-chip role-chip-vicedean">Només Vicedegà</span> |

Les pàgines **Aprovació excepcional** i **Registre d'accés al lliurament** no apareixen com a entrades pròpies del menú: s'obren des del detall del treball o, en el cas de l'aprovació excepcional, també des de la fila corresponent de **Visió general del TFE**.

### 2.3 Compte i seguretat

Des de **Compte** podeu consultar el resum del compte, els perfils i els rols actius, l'últim accés i l'estat de la contrasenya i de l'MFA. Per canviar la contrasenya, seleccioneu **Canvia la contrasenya** i seguiu la política de contrasenyes.

No compartiu contrasenyes, codis de doble factor ni enllaços d'activació. Els avisos de seguretat i compte sempre arriben al titular.

## 3. Visió general i consulta supervisada

<div class="role-scope is-all"><span class="role-chip role-chip-all">Tots dos</span> Les pàgines d'aquest capítol són de només lectura. El Vicedegà hi veu tots els registres de l'escola; el coordinador de titulació, només els dels seus àmbits de titulació.</div>

> **Com funciona la supervisió de lectura.** Les pàgines de visió general i el dossier mostren l'estat operatiu de les ofertes, els treballs, els tribunals i les defenses sense permetre editar-los. Els canvis operatius es fan a les pantalles de Secretaria acadèmica o Gestió acadèmica, segons el circuit. L'abast del coordinador es calcula sempre a partir de les titulacions actives assignades al seu rol; si un treball és d'un doble grau, el doble grau és un àmbit propi i els graus base no n'amplien l'accés.

### 3.1 Visió general del TFE

Obriu **Visió general del TFE** des de **Supervisió**. La pàgina té dues pestanyes:

- **Ofertes obertes**: consulta de les ofertes publicades. Podeu filtrar per **Cerca** (títol o director o tutor), **Titulació** i **Confidencialitat**. La taula mostra l'oferta, la modalitat, el director o tutor, les titulacions i l'estat de confidencialitat. El botó **Obre la descripció de l'oferta** obre un calaix amb el detall.
- **Treballs**: consulta dels treballs en curs. Podeu filtrar per **Cerca** (títol, estudiant o director o tutor), **Titulació**, **Convocatòria i període**, **Confidencialitat** i **Estat**. La taula mostra el treball, la modalitat, la convocatòria, el director o tutor, la confidencialitat, l'estudiant i l'estat visible.

Els recomptes de les pestanyes i les opcions dels filtres es calculen sobre l'abast del compte. El coordinador de titulació només veu els registres de les seves titulacions; el Vicedegà els veu tots.

A la pestanya **Treballs**, l'acció **Obre la descripció del treball** porta al detall del treball en mode de consulta. Si sou **Vicedegà** i un treball té una convocatòria elegible per a l'aprovació excepcional, la fila mostra també l'acció **Aprovació excepcional** amb una icona; el nom complet de l'acció és **Aprovació excepcional per a {{title}}**.

### 3.2 Visió general de tribunals i defenses

Obriu **Visió general de tribunals i defenses** des de **Supervisió**. La pàgina porta la marca **Només lectura** i mostra els treballs matriculats amb el tribunal actiu i la cita de defensa actual.

La part superior conté els recomptes **Matriculats**, **Tribunal assignat**, **Defensa programada** i **Requereixen atenció**. Els recomptes reflecteixen els filtres actius.

Els filtres són:

- **Cerca**: treball, estudiant, director o tutor o membre del tribunal.
- **Titulació**, **Convocatòria i període**.
- **Tribunal**: **Tots els tribunals**, **Assignat** o **No assignat**.
- **Cita de defensa**: **Totes les cites**, **Confirmada**, **Provisional**, **Cancel·lada** o **No programada**.

La taula mostra:

- el **Treball** i el seu estat visible;
- l'**Estudiant** i el codi de la titulació;
- la **Convocatòria · període**;
- el **Tribunal**, amb les inicials i el nom curt de cada membre (**P**, **1V** o **2V**);
- la **Cita de defensa**, amb data, hora, aula i estat, o **No programada**;
- les accions d'**Històric** i **Obre el treball**.

L'acció d'històric obre el calaix **Històric del tribunal i de la cita**, que és de només lectura i mostra:

- l'**Històric del tribunal** amb les versions del tribunal i els membres;
- els **Canvis del tribunal**, amb les substitucions de membre i el motiu;
- l'**Històric de la cita de defensa**, amb les cites successives, els estats, les aules i els motius de cancel·lació o substitució.

El calaix recorda que els canvis es registren al flux operatiu i inclou l'accés **Obre el treball**. Si una consulta queda fora del vostre àmbit de titulació, l'aplicació no la mostra.

<figure class="manual-figure manual-figure-wide">
  <img src="assets/supervision/visio-tribunals-defenses.png" alt="Visió general de tribunals i defenses amb la marca Només lectura, els recomptes, els filtres i una fila amb tribunal, cita confirmada i accions d'històric i d'obertura del treball." />
  <figcaption><strong>Figura 1.</strong> <strong>Visió general de tribunals i defenses</strong>: recomptes, filtres, tribunal, cita de defensa confirmada i accés a l'històric i al detall del treball. La vista és de només lectura per als dos rols de supervisió. Dades de demostració.</figcaption>
</figure>

### 3.3 Detall del treball i estat operatiu

Des de qualsevol de les dues visions generals podeu obrir el detall d'un treball. Les dades generals, els registres i els enllaços de tornada són els mateixos que veieu com a professorat; els elements de supervisió són els següents:

- <span class="role-chip role-chip-all">Tots dos</span> **Dossier**: apareix quan el lliurament del treball ja està aprovat i el treball és **Autoritzat per a defensa** o **Defensat**. Obre el **Dossier de defensa** en mode de consulta.
- <span class="role-chip role-chip-vicedean">Només Vicedegà</span> **Estat del lliurament i la revisió**: mostra de què consta la matrícula actual, l'estat del lliurament, la versió activa i, si escau, la data de bloqueig. No mostra el contingut dels fitxers, les comprovacions, l'avaluació ni l'informe privat.
- <span class="role-chip role-chip-vicedean">Només Vicedegà</span> **Consulta el registre d'accés**: apareix al panell anterior quan hi ha una versió activa i porta al **Registre d'accés al lliurament**.
- <span class="role-chip role-chip-vicedean">Només Vicedegà</span> **Aprovació excepcional**: apareix quan el treball té una matrícula en estat **En revisió** o **Caducat**, una versió activa oberta i cap altra matrícula posterior del mateix treball i període. Porta a la pàgina d'aprovació excepcional.

El coordinador de titulació no veu el panell **Estat del lliurament i la revisió**, ni el botó del registre d'accés, ni l'acció d'aprovació excepcional. Només pot obrir el dossier quan el lliurament ja està aprovat.

### 3.4 Dossier de defensa

<div class="role-scope is-all"><span class="role-chip role-chip-all">Tots dos</span> El Vicedegà pot consultar el dossier de defensa de qualsevol titulació. El coordinador de titulació només el pot consultar si la titulació principal del treball és dins els seus àmbits actius; en un doble grau, l'àmbit és el del doble grau.</div>

El **Dossier de defensa** és la projecció de només lectura de la versió aprovada del lliurament. Requereix que el lliurament estigui aprovat i que el treball tingui un tribunal actiu. La pàgina mostra:

- l'estudiant, la titulació, la convocatòria, el període i la data límit de lliurament;
- la **Versió aprovada** del lliurament;
- la **Memòria i material complementari** (Fitxers de la versió aprovada): la memòria i, si n'hi ha, el material complementari, amb descàrrega;
- l'**Informe privat del director o tutor** congelat, si existeix;
- el **Tribunal** amb els tres membres;
- el **Nomenament de defensa** amb data, hora, aula, estat i data de confirmació, o **No programat** si encara no s'ha programat.

El dossier no inclou les comprovacions de plagi i format, l'avaluació de la rúbrica del director o tutor, les versions substituïdes, els esborranys d'informe privat ni el motiu o la categoria d'una aprovació excepcional. Els accessos i les descàrregues queden registrats al **Registre d'accés al lliurament** amb l'àmbit **Supervisió del vicedegà** o **Supervisió del coordinador de titulació**.

Si el dossier encara no és disponible, veureu **El dossier de defensa encara no és disponible.** i l'explicació que estarà disponible per al tribunal actual i la supervisió acadèmica quan el lliurament s'hagi aprovat per a la defensa. Si el coordinador intenta obrir un dossier d'una titulació fora del seu àmbit, l'aplicació rebutja la consulta.

<figure class="manual-figure manual-figure-wide">
  <img src="assets/supervision/dossier.png" alt="Pàgina Dossier de defensa amb les dades del treball, la versió aprovada, els fitxers, l'informe privat congelat, el tribunal actual i el nomenament de defensa." />
  <figcaption><strong>Figura 2.</strong> <strong>Dossier de defensa</strong> en mode de supervisió: la versió aprovada, els fitxers descarregables, l'informe privat congelat, el tribunal actual i el nomenament de defensa. Les comprovacions i l'avaluació del director o tutor no hi apareixen. Dades de demostració.</figcaption>
</figure>

## 4. Vicedegà: confidencialitat

<div class="role-scope is-vicedean"><span class="role-chip role-chip-vicedean">Només Vicedegà</span> Aquesta secció és exclusiva del Vicedegà. El coordinador de titulació no pot decidir ni consultar la cua de confidencialitat.</div>

> **Com funciona la confidencialitat.** Quan el professorat vol protegir temporalment una oferta, la deixa en **Esborrany** i envia una sol·licitud amb un motiu i una justificació escrita. L'oferta passa a **Revisió de confidencialitat** i queda bloquejada fins a la decisió del Vicedegà. L'aprovació publica l'oferta automàticament amb la marca **Confidencial** i l'embargament corresponent; el rebuig la retorna a **Esborrany**. La decisió no es pot desfer des de la mateixa cua: si cal corregir-la, el professorat ha de retornar l'oferta a esborrany i tornar-la a sol·licitar.

### 4.1 Cua de confidencialitat

Obriu **Confidencialitat** des de **Supervisió**. La pantalla mostra la **Cua de confidencialitat** amb les sol·licituds **Pendent** i les columnes **Oferta**, **Director / Tutor**, **Motiu**, **Sol·licitat** i **Accions**.

Els motius possibles són **Dades personals no anonimitzables**, **Contracte industrial confidencial** i **Intenció d'invenció o patent**. El botó **Revisar** obre el calaix de decisió.

Si no hi ha sol·licituds pendents, veureu **No hi ha sol·licituds de confidencialitat pendents.** Un cop decidida una sol·licitud, desapareix de la cua.

<figure class="manual-figure manual-figure-wide">
  <img src="assets/supervision/confidencialitat.png" alt="Cua de confidencialitat amb una sol·licitud pendent, l'oferta, el director o tutor, el motiu, la data de sol·licitud i l'acció Revisar." />
  <figcaption><strong>Figura 3.</strong> <strong>Cua de confidencialitat</strong>: sol·licituds pendents amb l'oferta, el director o tutor, el motiu, la data de sol·licitud i l'acció <strong>Revisar</strong>. Dades de demostració.</figcaption>
</figure>

### 4.2 Decidir una sol·licitud

1. Seleccioneu **Revisar** a la fila de la sol·licitud.
2. Al calaix **Revisar sol·licitud de confidencialitat**, comproveu el director o tutor, el motiu, la data de sol·licitud i la **Justificació escrita**.
3. Si voleu deixar constància, escriviu una **Nota de decisió (opcional)**.
4. Seleccioneu **Aprovar** o **Rebutjar**.

En **Aprovar**:

- l'oferta es publica automàticament al catàleg amb la marca **Confidencial** i l'embargament que correspongui;
- el titular de l'oferta i la supervisió quan correspongui reben l'avís;
- la decisió i el canvi d'estat queden auditats;
- el coordinador de titulació i la resta de rols no reben cap acció pendent.

En **Rebutjar**:

- l'oferta torna a **Esborrany**;
- el titular rep l'avís de rebuig;
- el professorat pot publicar l'oferta sense confidencialitat o tornar a sol·licitar-la si encara la necessita.

Si l'oferta ha canviat de versió o una altra persona ha resolt la sol·licitud, l'aplicació rebutja la decisió i us demana actualitzar la pàgina. El text de la nota és opcional i no substitueix la justificació del professorat.

## 5. Vicedegà: incidències de tribunals

<div class="role-scope is-vicedean"><span class="role-chip role-chip-vicedean">Només Vicedegà</span> Aquesta secció és exclusiva del Vicedegà. El coordinador de titulació no pot consultar ni decidir incidències de tribunals.</div>

> **Com funciona una incidència.** Un membre actiu del tribunal pot informar d'una incidència puntual que li impedeix participar en el tribunal o en la defensa. La incidència només pot afectar la seva pròpia participació i es presenta una sola vegada per servei de tribunal mentre el **període d'incidències** és obert. El Vicedegà decideix si l'accepta o la descarta. Si l'accepta, l'aplicació crea una substitució d'un sol membre i intenta executar-la immediatament; si no la pot completar, la deixa **Pendent** perquè la Secretaria acadèmica la reintenti o la rebutgi.

### 5.1 Cua d'incidències

Obriu **Incidències de tribunals** des de **Supervisió**. La pantalla mostra la cua amb el filtre **Estat**, que per defecte és **Sense resoldre** i que també permet **Oberta**, **Substitució pendent**, **Resolta**, **Descartada** i **Retirada**.

La taula mostra:

- el **Tribunal** amb el títol del treball i el nom de la convocatòria;
- el **Membre** que ha informat la incidència i el seu rol;
- el **Motiu**;
- la data **Registrada**;
- l'**Estat**, amb la indicació **Gestionada per la Secretaria acadèmica** quan la substitució està pendent;
- les **Accions** i l'accés al treball.

Només les incidències **Oberta** mostren els botons **Acceptar** i **Descartar**. Si no hi ha incidències amb el filtre seleccionat, veureu **No hi ha incidències amb aquest filtre.** Si no n'hi ha cap de pendent, veureu **No hi ha incidències pendents.**

<figure class="manual-figure manual-figure-wide">
  <img src="assets/supervision/incidencies-tribunals.png" alt="Cua d'incidències de tribunals amb el filtre Estat, una incidència oberta i les accions Acceptar i Descartar." />
  <figcaption><strong>Figura 4.</strong> <strong>Incidències de tribunals</strong>: filtre per estat i incidència oberta amb el membre, el motiu, la data i les accions <strong>Acceptar</strong> i <strong>Descartar</strong>. Dades de demostració.</figcaption>
</figure>

### 5.2 Acceptar una incidència

1. Seleccioneu **Acceptar** a la fila d'una incidència **Oberta**.
2. Reviseu el calaix **Acceptar aquesta incidència?**, que recorda que l'acceptació crea una substitució d'un sol membre i intenta executar-la immediatament, i que no es pot desfer.
3. Confirmeu amb **Acceptar**.

La incidència passa a **Substitució pendent** mentre l'aplicació executa la substitució. El resultat pot ser:

- **Substitució completada**: la incidència passa a **Resolta** i el missatge és **Incidència acceptada; substitució completada.** El membre substituït, el nou tribunal i la direcció o tutoria interna reben l'avís; si la cita queda provisional, l'avís arriba en confirmar-se.
- **Substitució pendent**: la incidència continua com a **Substitució pendent** i el missatge és **Incidència acceptada; substitució pendent de la Secretaria acadèmica.** La cua mostra els diagnòstics de les regles que han impedit la substitució i indica que la Secretaria acadèmica la reintentarà o la rebutjarà; no cal que el Vicedegà faci cap acció. Si la substitució s'acaba rebutjant, la incidència passa a **Descartada** i el professorat que l'havia informada rep l'avís.

El Vicedegà no tria el docent substitut des d'aquest calaix ni pot reintentar o rebutjar la substitució pendent: això correspon a l'Administrador de gestió acadèmica a **Substitucions de tribunals**.

### 5.3 Descartar una incidència

1. Seleccioneu **Descartar** a la fila d'una incidència **Oberta**.
2. Al calaix **Descartar aquesta incidència?**, tingueu present que el descart és definitiu i que el professorat rebrà una notificació.
3. Si cal, escriviu un **Motiu (opcional)**.
4. Confirmeu amb **Descartar**.

La incidència queda **Descartada** amb el motiu si n'heu indicat. El professorat que l'havia informada rep l'avís i aquella participació no pot presentar una altra incidència. Si la substitució vinculada a una incidència acceptada acaba rebutjada, la incidència també queda **Descartada** i el professorat rep l'avís corresponent.

## 6. Vicedegà: aprovació excepcional

<div class="role-scope is-vicedean"><span class="role-chip role-chip-vicedean">Només Vicedegà</span> Aquesta secció és exclusiva del Vicedegà. El professorat, el coordinador de titulació, la Secretaria acadèmica i la Gestió acadèmica no poden registrar una aprovació excepcional.</div>

> **Com funciona l'aprovació excepcional.** És la via reservada al Vicedegà per aprovar per a la defensa un lliurament que no ha estat aprovat pel director o tutor, per exemple quan el termini ha passat o quan la matrícula ha quedat **Caducat** i no hi ha cap altra matrícula posterior del mateix treball i període. El Vicedegà pot completar per excepció les comprovacions o l'avaluació que faltin, reutilitzar les que ja siguin vàlides i afegir o reutilitzar un informe privat. L'aprovació bloqueja el lliurament, en congela la revisió i obre el dossier al tribunal actual; no es pot desfer.

### 6.1 Quan apareix i com s'obre

L'acció **Aprovació excepcional** apareix quan el treball té una matrícula en estat **En revisió** o **Caducat**, una versió activa del lliurament i cap altra matrícula posterior del mateix treball i període. La podeu obrir:

- des de la icona **Aprovació excepcional** de la fila del treball a **Visió general del TFE**;
- des del botó **Aprovació excepcional** del detall del treball.

Si el lliurament no és elegible, la pàgina mostra **Aquest lliurament no es pot aprovar excepcionalment en l'estat actual.** Si una altra persona ha modificat la matrícula o el lliurament, actualitzeu la pàgina abans de repetir l'acció.

### 6.2 Revisar el lliurament i completar les dades

La pàgina **Aprovació excepcional** mostra:

- la **Data límit de lliurament** amb l'estat de la matrícula;
- la **Versió del lliurament**;
- el **Director o tutor original**, o **No consta** si no es pot resoldre;
- els **Fitxers** de la versió, amb descàrrega.

Si la data límit ja ha passat, veureu l'avís **Excepció de termini**: **Ha passat la data límit de lliurament. Aquesta aprovació excepcional registra una excepció de termini.**

A continuació reviseu les comprovacions:

- **Declaracions de comprovació vàlides existents**: mostra les declaracions ja registrades per a la versió, amb el resultat, el tipus de registre (**Declaració normal** o **Declaració excepcional**) i les notes si n'hi ha.
- **Declaracions de comprovació que falten**: apareixen les targetes **Declaració de plagi** i/o **Declaració de format** que cal confirmar. Per a cada una heu de marcar la confirmació afirmativa; les **Notes** són opcionals i les notes en blanc no es desen.

Si ja existeix una avaluació completa i vàlida del director o tutor, veureu **Avaluació vàlida existent del director o tutor** amb la puntuació i les dimensions en només lectura. Si no existeix, el bloc **Rúbrica del director o tutor a registrar per excepció** mostra les dimensions de l'esquema actiu perquè les puntueu de 0,00 a 10,00 amb un màxim de dos decimals. Si no hi ha cap esquema actiu per al nivell de la titulació, veureu **No hi ha cap rúbrica activa del director o tutor per a aquest nivell d'estudis.** i caldrà contactar amb el superusuari.

El bloc **Informe privat pel tribunal** és opcional. Si ja existeix un esborrany d'informe privat, es reutilitzarà i es mostrarà en només lectura amb l'avís **Ja existeix un esborrany d'informe privat i es reutilitzarà. No introduïu-ne cap de nou.** Si no existeix, podeu escriure'n un de nou fins a 2.500 caràcters.

### 6.3 Motiu i confirmació

El bloc **Motiu i aprovació excepcional** conté:

- la **Categoria del motiu**: **Director o tutor no disponible**, **Conflicte d'interessos**, **Contingència administrativa** o **Altre**;
- el **Motiu**, obligatori, de fins a 300 caràcters.

Seleccioneu **Aprova excepcionalment** i confirmeu l'acció al diàleg **Aprovar aquest lliurament excepcionalment?**. El diàleg recorda que el lliurament es congela i es bloqueja sota l'aprovació excepcional, que l'excepció de termini i el motiu queden auditats i que l'acció no es pot desfer.

En confirmar, la pàgina mostra **Aprovació excepcional registrada** amb l'identificador de l'excepció, la categoria, el motiu, l'estat anterior del lliurament, l'elegibilitat anterior per a la convocatòria addicional, si hi havia excepció de termini i la data d'aprovació.

### 6.4 Efectes de l'aprovació

L'aprovació excepcional té els mateixos efectes de bloqueig i congelació que l'aprovació normal:

- el lliurament queda bloquejat i no admet versions noves;
- les comprovacions, l'avaluació i l'informe privat queden congelats;
- el treball queda **Autoritzat per a defensa**;
- el **Dossier de defensa** queda disponible per al tribunal actual;
- l'estudiant rep l'avís de lliurament aprovat i el tribunal actual rep l'avís de dossier disponible, si ja existeix; si el tribunal es constitueix més endavant, l'avís arriba en aquell moment.

Si la matrícula prèvia era **Caducat**, l'aprovació excepcional també:

- elimina l'elegibilitat no exercida per a la convocatòria addicional;
- reactiva la matrícula de període caducada i en reobre el resultat si constava com a no defensa;
- cancel·la qualsevol cita residual que hi pugui haver i deixa el treball planificable amb el tribunal existent.

Les defenses cancel·lades no es restauren; si cal programar de nou la defensa, es crea una cita nova. L'excepció, el termini i el motiu queden a l'auditoria i no es poden desfer.

<figure class="manual-figure manual-figure-wide">
  <img src="assets/supervision/aprovacio-excepcional.png" alt="Pàgina Aprovació excepcional amb l'avís d'excepció de termini, la data límit amb estat Caducat, la versió del lliurament, el director o tutor original i els fitxers." />
  <figcaption><strong>Figura 5.</strong> <strong>Aprovació excepcional</strong>: dades de la convocatòria i del lliurament, avís d'excepció de termini, director o tutor original i fitxers. Els blocs de comprovacions, avaluació, informe privat i motiu apareixen a continuació. Dades de demostració.</figcaption>
</figure>

## 7. Vicedegà: registre d'accés al lliurament

<div class="role-scope is-vicedean"><span class="role-chip role-chip-vicedean">Només Vicedegà</span> Aquesta secció és exclusiva del Vicedegà. El coordinador de titulació no pot consultar el registre d'accés, tot i que les seves consultes i descàrregues del dossier sí que hi queden registrades.</div>

> **Com funciona el registre d'accés.** El registre és una eina d'auditoria de lectures i descàrregues sensibles d'una versió del lliurament o del dossier. No és una eina per revisar el contingut acadèmic i no mostra fitxers, comprovacions, avaluacions ni informes privats. Els registres són append-only: no es poden modificar ni esborrar des de l'aplicació, i cada consulta del registre també queda auditada.

### 7.1 Obrir el registre

1. Obriu el detall d'un treball des de **Visió general del TFE**, **Visió general de tribunals i defenses** o una altra pantalla que hi enllaci.
2. Al bloc **Estat del lliurament i la revisió**, seleccioneu **Consulta el registre d'accés** quan hi hagi una versió activa.
3. La pàgina **Registre d'accés al lliurament**, amb el sobretítol **Accés d'auditoria**, mostra les lectures i descàrregues sensibles de la versió activa.

Si no hi ha cap esdeveniment, veureu **No s'ha registrat cap esdeveniment d'accés per a aquesta versió.** El botó **Torna al treball** us porta de nou al detall.

### 7.2 Filtres i columnes

La pàgina té dos filtres i una taula paginada:

- **Tipus d'esdeveniment**: **Tots els tipus d'esdeveniment**, **Descàrrega de fitxer**, **Consulta de revisió**, **Consulta de revisió excepcional**, **Consulta del dossier** o **Descàrrega de fitxer del dossier**.
- **Àmbit del rol**: **Tots els àmbits de rol**, **Estudiant propietari**, **Director o tutor actual**, **Codirector**, **Tribunal actual**, **Vice-deganat excepcional**, **Supervisió del vicedegà** o **Supervisió del coordinador de titulació**.
- Columnes: **Data**, **Actor**, **Esdeveniment**, **Àmbit del rol**, **Estat de la versió**, **Fitxer**, **Concessió**, **Sol·licitud** i **Adreça IP**. Si l'actor s'ha suprimit, es mostra **Actor suprimit o del sistema**.

El registre no mostra el contingut dels fitxers ni de l'informe privat, ni les comprovacions o l'avaluació. Serveix per comprovar qui ha consultat o descarregat una versió, amb quin àmbit de rol i en quina adreça IP; no substitueix la revisió acadèmica ni les decisions d'aprovació.

<figure class="manual-figure manual-figure-wide">
  <img src="assets/supervision/registre-acces.png" alt="Registre d'accés al lliurament amb els filtres de tipus d'esdeveniment i àmbit del rol i una taula amb una consulta de revisió excepcional i una consulta del dossier." />
  <figcaption><strong>Figura 6.</strong> <strong>Registre d'accés al lliurament</strong>: filtres per tipus d'esdeveniment i àmbit del rol, i taula paginada amb la data, l'actor, l'esdeveniment, l'àmbit, l'estat de la versió, el fitxer, la concessió, la sol·licitud i l'adreça IP. Dades de demostració.</figcaption>
</figure>

### 7.3 Interpretar una consulta

- **Vice-deganat excepcional**: lectura d'una versió des de la pàgina d'aprovació excepcional.
- **Supervisió del vicedegà**: consulta o descàrrega del dossier aprovat per part del Vicedegà.
- **Supervisió del coordinador de titulació**: consulta o descàrrega del dossier aprovat per part d'un coordinador dins del seu àmbit.
- **Estudiant propietari**, **Director o tutor actual**, **Codirector** i **Tribunal actual**: accessos dels rols ordinaris del treball.

Els accessos a una versió anterior conserven l'estat **Substituïda** de la versió en el moment del registre. Un mateix esdeveniment de descàrrega pot quedar lligat a una **Concessió** quan el rol que hi accedeix en necessita una, o sense concessió en els accessos de supervisió.

## 8. Coordinació de titulació

<div class="role-scope is-coordinator"><span class="role-chip role-chip-coordinator">Només coordinació</span> Aquesta secció descriu l'abast del coordinador de titulació. Les pàgines que utilitza són les de supervisió compartides del capítol 3; no té accés a les operacions exclusives del Vicedegà.</div>

> **Com funciona la coordinació de titulació.** El coordinador és una responsabilitat docent limitada a les titulacions actives que tingui assignades. La seva funció actual és de supervisió de només lectura: consulta la visió general del TFE, la visió general de tribunals i defenses i el dossier de defensa dels treballs del seu àmbit. No pot modificar ofertes, treballs, tribunals, cites, confidencialitat, incidències ni aprovacions.

### 8.1 Àmbit de titulació

L'aplicació calcula l'abast del coordinador a partir de les titulacions actives assignades al seu rol:

- les consultes de **Visió general del TFE** i **Visió general de tribunals i defenses** només retornen registres de les titulacions de l'àmbit;
- el **Dossier de defensa** només és accessible si la titulació principal del treball és dins l'àmbit;
- en un doble grau, l'àmbit és el del doble grau; els graus base no n'amplien l'accés;
- si una titulació de l'àmbit es desactiva, deixa de formar part de l'abast actiu.

El Vicedegà té abast global i no està limitat per titulacions.

### 8.2 Què pot fer

- Consultar **Visió general del TFE** i els detalls de les ofertes i dels treballs del seu àmbit.
- Consultar **Visió general de tribunals i defenses**, els recomptes, els filtres i l'històric de tribunal i cita.
- Obrir el **Dossier de defensa** d'un lliurament aprovat del seu àmbit i descarregar-ne la memòria o el material complementari.
- Continuar utilitzant les funcions ordinaris del professorat descrites al *Manual del professorat*.

### 8.3 Què no pot fer

El coordinador de titulació no pot accedir a:

- **Confidencialitat** ni decidir sol·licituds de confidencialitat;
- **Incidències de tribunals** ni acceptar o descartar incidències;
- **Aprovació excepcional**;
- **Registre d'accés al lliurament**;
- el panell **Estat del lliurament i la revisió** del detall del treball;
- la gestió operativa d'ofertes, sol·licituds, inscripcions, matrícules, tribunals, planificació o substitucions.

Les consultes i descàrregues del dossier del coordinador queden registrades al registre d'accés amb l'àmbit **Supervisió del coordinador de titulació**, tot i que el coordinador no pot consultar aquest registre.

## 9. Notificacions i correu

> **Com funcionen els avisos.** El correu és una conseqüència del canvi d'estat, no el registre oficial: l'estat sempre es consulta a l'aplicació. Per a cada canvi d'estat s'envia com a màxim un correu per persona; qui fa l'acció no rep còpia. Els avisos de seguretat i compte sempre arriben al titular.

Aquestes són les fites habituals relacionades amb les decisions de supervisió:

- **Confidencialitat aprovada o rebutjada**: el titular de l'oferta rep l'avís; si s'aprova, l'oferta es publica i la supervisió que correspongui també rep l'avís de publicació.
- **Incidència descartada**: el professorat que l'havia informada rep l'avís amb el motiu, si s'ha indicat.
- **Substitució vinculada a una incidència rebutjada**: el professorat que havia informat la incidència rep l'avís que la substitució no s'ha pogut completar i que la incidència s'ha descartat.
- **Substitució completada**: el membre substituït, el nou tribunal i la direcció o tutoria interna reben l'avís; si la cita queda provisional, l'avís arriba en confirmar-se.
- **Lliurament aprovat per la defensa**: l'estudiant rep l'avís, també quan l'aprovació és excepcional.
- **Dossier de defensa disponible**: els membres del tribunal actual reben l'avís quan el lliurament s'aprova o quan el tribunal es constitueix després de l'aprovació.

Els recordatoris de lliurament no s'escalen automàticament al Vicedegà ni a la Gestió acadèmica. Les consultes de supervisió al dossier generen registres d'accés, no correus. Si no rebeu un correu que espereu, comproveu l'adreça corporativa i el correu brossa, actualitzeu la pàgina i consulteu el registre d'accés si sou el Vicedegà.

## 10. Situacions no estàndard i a qui contacto

### 10.1 Taula de diagnòstic

| Què veieu | Causa habitual | Què feu |
|---|---|---|
| No apareix una secció de supervisió al menú. | El compte no té el rol actiu o, en el cas de coordinació, no té cap àmbit de titulació assignat. | Comproveu el rol i els àmbits; demaneu el canvi a Gestió acadèmica o al superusuari. |
| No veig una oferta o un treball. | És fora de l'àmbit de titulació del coordinador o el registre ha canviat. | Comproveu la titulació del registre i l'àmbit assignat; actualitzeu la pàgina. |
| No puc obrir un dossier. | El lliurament encara no està aprovat, no hi ha tribunal actiu o la titulació és fora de l'àmbit del coordinador. | Espereu l'aprovació o comproveu la titulació i el tribunal. |
| No puc obrir una sol·licitud de confidencialitat. | No és **Pendent** o una altra persona l'ha decidida; la cua només mostra les pendents. | Actualitzeu la pàgina; la sol·licitud ja no és a la cua. |
| No puc acceptar o descartar una incidència. | La incidència ja no és **Oberta**, una altra persona l'ha decidida o la pàgina és desactualitzada. | Actualitzeu i consulteu l'estat; no repetiu l'acció. |
| La substitució d'una incidència queda pendent. | Les regles actuals del tribunal o la disponibilitat impedeixen una substitució automàtica. | No cal cap acció del Vicedegà: la Secretaria acadèmica la reintentarà o la rebutjarà. |
| No puc aprovar excepcionalment. | El lliurament no és elegible, la versió no és activa, hi ha una altra matrícula posterior o falta alguna comprovació o dimensió. | Reviseu l'estat, el termini i els missatges de validació; actualitzeu la pàgina. |
| No hi ha cap rúbrica activa per al nivell de la titulació. | El superusuari no ha activat cap esquema d'avaluació per a aquell nivell. | Contacteu amb el superusuari; no podeu crear ni activar esquemes. |
| No veig el registre d'accés. | No sou el Vicedegà, no hi ha una versió activa o el treball no té el panell operatiu. | Comproveu el rol i l'estat del lliurament. |
| No veig comprovacions, avaluació o informe privat des de la supervisió. | La supervisió operativa no mostra dades privades; l'aprovació excepcional té una revisió pròpia. | Feu servir la revisió excepcional només quan el lliurament sigui elegible. |
| L'acció falla per versió desactualitzada. | Una altra persona ha canviat el registre. | Actualitzeu la pàgina i torneu-ho a provar. |
| La sessió ha caducat. | Heu estat inactiu massa estona. | Torneu a entrar; no repetiu l'acció fins a confirmar l'estat. |

### 10.2 A qui contacto

| Situació | Contacte |
|---|---|
| Rols, permisos, MFA o àmbits de titulació del coordinador | Gestió acadèmica o superusuari |
| Confidencialitat, incidències de tribunals o aprovació excepcional | Vicedegà |
| Estat operatiu d'un treball, tribunal, cita o substitució | Gestió acadèmica |
| Inscripció, matrícula o expedient acadèmic | Secretaria acadèmica |
| Esquemes d'avaluació o rúbrica activa | Superusuari |
| Errors d'accés o errors tècnics | Suport tècnic de la Universitat |

## 11. Glossari i estats

### 11.1 Termes

| Terme | Significat |
|---|---|
| **Vicedegà** | Responsabilitat docent opcional (`VICEDEAN`) amb abast global per decidir confidencialitat, incidències de tribunals i aprovacions excepcionals, i per consultar el registre d'accés i el dossier. |
| **Coordinador de titulació** | Responsabilitat docent opcional (`DEGREE_COORDINATOR`) amb abast limitat a les titulacions actives assignades; actualment fa supervisió de només lectura de la visió general, dels tribunals i defenses i del dossier. |
| **Àmbit de titulació** | Conjunt de titulacions actives assignades a un coordinador. En un doble grau, l'àmbit és el del doble grau. |
| **Confidencialitat** | Restricció temporal de la difusió pública d'una oferta, aprovada pel Vicedegà, que publica l'oferta amb la marca **Confidencial** i l'embargament corresponent. |
| **Embargament** | Període durant el qual una oferta o un treball confidencial no es pot fer públic. |
| **Incidència** | Avís d'un membre del tribunal que no pot participar en el tribunal o en la defensa; el Vicedegà decideix si l'accepta o la descarta. |
| **Substitució de tribunal** | Canvi d'un membre o del tribunal després d'una incidència o d'una decisió administrativa. Si l'acceptació d'una incidència no la pot completar immediatament, queda **Substitució pendent** i la gestiona la Secretaria acadèmica. |
| **Aprovació excepcional** | Aprovació per a defensa feta pel Vicedegà amb categoria, motiu i auditoria quan el lliurament no ha estat aprovat pel director o tutor. |
| **Excepció de termini** | Constància que l'aprovació excepcional s'ha registrat després de la data límit de lliurament. |
| **Comprovació reutilitzable** | Declaració de plagi o format vàlida ja registrada per a la versió i que l'aprovació excepcional pot reutilitzar. |
| **Avaluació reutilitzable** | Avaluació del director o tutor completa i vàlida per a la versió que l'aprovació excepcional pot reutilitzar. |
| **Informe privat pel tribunal** | Text opcional del director o tutor actual visible només per al tribunal actual després de l'aprovació; queda congelat amb la versió aprovada. |
| **Dossier de defensa** | Projecció de la versió aprovada, l'informe privat congelat i les dades de defensa per al tribunal actual i la supervisió autoritzada. No inclou comprovacions ni avaluació. |
| **Registre d'accés** | Registre append-only de lectures i descàrregues sensibles d'un lliurament o dossier; el Vicedegà el pot consultar i cada consulta també queda auditada. |

Per als termes generals del professorat, els estats del treball, del lliurament, de la matrícula, de la sol·licitud i del tribunal, consulteu el glossari del *Manual del professorat*.

### 11.2 Estats de la confidencialitat

| Estat | Significat |
|---|---|
| **Pendent** | Sol·licitud pendent de decisió; l'oferta és en **Revisió de confidencialitat** i no es pot editar ni publicar. |
| **Aprovada** | El Vicedegà ha aprovat la confidencialitat; l'oferta s'ha publicat amb l'embargament corresponent. |
| **Rebutjada** | El Vicedegà ha rebutjat la sol·licitud; l'oferta ha tornat a **Esborrany**. |
| **Retirada** | La sol·licitud s'ha retirat perquè l'oferta ha canviat d'estat o s'ha tornat a esborrany. |

### 11.3 Estats de la incidència i de la substitució

| Estat | Significat |
|---|---|
| **Oberta** | La incidència espera la decisió del Vicedegà. |
| **Substitució pendent** | El Vicedegà ha acceptat la incidència; la substitució no s'ha pogut completar i la gestiona la Secretaria acadèmica. |
| **Resolta** | La substitució vinculada s'ha completat. |
| **Descartada** | El Vicedegà no ha acceptat la incidència o la substitució vinculada s'ha rebutjat. |
| **Retirada** | La incidència s'ha retirat. |
| **Pendent** | La substitució espera un reintent o un rebuig per part de la Secretaria acadèmica. |
| **Completada** | La substitució s'ha executat. |
| **Rebutjada** | La substitució no s'ha pogut completar i s'ha tancat. |

### 11.4 Estats de l'aprovació excepcional i del lliurament

| Estat | Significat |
|---|---|
| **En revisió** | Hi ha una versió activa del lliurament i encara no hi ha aprovació normal ni excepcional. |
| **Caducat** | La matrícula ha arribat a la data límit de lliurament sense aprovació; pot ser objecte d'aprovació excepcional si no hi ha cap altra matrícula posterior. |
| **Autoritzat per a defensa** | El lliurament està aprovat, bloquejat i amb dossier disponible per al tribunal actual. |
| **Obert per al lliurament** | El lliurament admet versions abans de l'aprovació i del termini. |
| **Bloquejat després de l'aprovació** | El lliurament està congelat i no admet versions noves. |
| **Excepció de termini** | L'aprovació excepcional s'ha registrat després de la data límit de lliurament. |
| **Declaració normal** / **Declaració excepcional** | Declaració registrada pel procediment ordinari o per l'aprovació excepcional del Vicedegà. |
| **Supervisió del vicedegà** / **Supervisió del coordinador de titulació** | Àmbits del registre d'accés corresponents a consultes o descàrregues del dossier aprovat per part d'aquests rols. |

## 12. Checklist i preguntes freqüents

### 12.1 Abans de decidir una confidencialitat

- [ ] Heu comprovat el director o tutor, el motiu i la justificació escrita.
- [ ] Teniu clar que **Aprovar** publica l'oferta immediatament amb l'embargament corresponent.
- [ ] Teniu clar que **Rebutjar** retorna l'oferta a **Esborrany** i que el titular rep l'avís.
- [ ] La nota de decisió, si l'afegiu, és coherent amb la decisió i no substitueix la justificació.

### 12.2 Abans d'acceptar o descartar una incidència

- [ ] La incidència és **Oberta** i el membre del tribunal és correcte.
- [ ] Heu entès que **Acceptar** crea una substitució d'un sol membre i no es pot desfer.
- [ ] Si la substitució queda **Substitució pendent**, sabeu que la gestionarà la Secretaria acadèmica.
- [ ] Si descarteu la incidència, el descart és definitiu i el professorat rebrà l'avís.

### 12.3 Abans d'aprovar excepcionalment un lliurament

- [ ] El lliurament és elegible: estat **En revisió** o **Caducat**, versió activa i cap altra matrícula posterior del mateix treball i període.
- [ ] Heu revisat la data límit, la versió i els fitxers.
- [ ] Les comprovacions vàlides existents són correctes i heu confirmat les que falten.
- [ ] L'avaluació existent és reutilitzable o heu completat totes les dimensions de la rúbrica.
- [ ] Heu revisat l'informe privat, si n'hi ha o si l'afegiu.
- [ ] Heu indicat la categoria del motiu i un motiu de fins a 300 caràcters.
- [ ] Heu entès que l'aprovació bloqueja el lliurament, en congela la revisió i no es pot desfer; si la matrícula era caducada, també elimina l'elegibilitat addicional no exercida i reconcilia les defenses.

### 12.4 Abans d'obrir el dossier o el registre d'accés

- [ ] En el cas del coordinador, el treball és dins dels vostres àmbits de titulació.
- [ ] El dossier només es pot obrir quan el lliurament està aprovat i hi ha un tribunal actiu.
- [ ] Recordeu que les consultes i descàrregues del dossier queden registrades al registre d'accés.
- [ ] El registre d'accés és una eina d'auditoria: no conté el contingut dels fitxers, les comprovacions, l'avaluació ni l'informe privat.

### 12.5 Preguntes freqüents

**Puc decidir una confidencialitat si ja no és a la cua?**<br>
No. La cua només mostra les sol·licituds **Pendent**. Si una altra persona l'ha decidida o el professorat l'ha retirada, actualitzeu la pàgina i consulteu l'estat de l'oferta.

**Què passa si accepto una incidència i la substitució no es pot completar?**<br>
La incidència queda **Substitució pendent** i la Secretaria acadèmica la reintentarà o la rebutjarà. El Vicedegà no ha de reintentar-la ni triar el substitut des de la cua d'incidències. Si finalment es rebutja, la incidència queda **Descartada** i el professorat rep l'avís.

**Puc aprovar excepcionalment un lliurament d'una matrícula posterior?**<br>
L'aprovació excepcional ha d'anar dirigida a la matrícula elegible actual, en estat **En revisió** o **Caducat**, amb una versió activa i sense cap altra matrícula posterior del mateix treball i període. Si existeix una matrícula posterior, cal treballar sobre aquella.

**L'aprovació excepcional es pot desfer?**<br>
No. Bloqueja el lliurament, congela comprovacions, avaluació i informe privat, deixa el treball **Autoritzat per a defensa** i obre el dossier al tribunal actual. L'excepció de termini i el motiu queden auditats.

**Què passa amb l'elegibilitat per a la convocatòria addicional si aprovo excepcionalment una matrícula caducada?**<br>
S'elimina l'elegibilitat addicional no exercida, es reactiva la matrícula de període caducada i es reconcilien les defenses: qualsevol cita residual es cancel·la i el treball torna a ser planificable amb el tribunal existent. Les defenses cancel·lades no es restauren.

**El coordinador de titulació pot aprovar un lliurament o veure el registre d'accés?**<br>
No. El coordinador només té accés de només lectura a la visió general del TFE, a la visió general de tribunals i defenses i al dossier de defensa dels treballs del seu àmbit. Les seves consultes del dossier queden registrades al registre d'accés, que només pot consultar el Vicedegà, l'Administrador de gestió acadèmica o el superusuari.

**El dossier de supervisió mostra l'avaluació del director o tutor?**<br>
No. El dossier conté la versió aprovada, els fitxers, l'informe privat congelat, el tribunal actual i el nomenament de defensa. No inclou comprovacions, avaluació ni versions substituïdes.

**On veig les notificacions?**<br>
Al correu corporatiu. No hi ha cap safata de notificacions dins de l'aplicació. Les decisions que feu vosaltres no us arriben per correu: la confirmació apareix a la pantalla.

## 13. Comentaris sobre aquest esborrany

Aquesta primera versió del manual de supervisió acadèmica recull les funcions de Vicedegà i de coordinació de titulació disponibles el 22 de desembre de 2026. Els comentaris més útils són:

- passos que no coincideixen amb la pantalla;
- operacions que falten o que no s'expliquen prou;
- terminologia que no és la que feu servir;
- casos en què el límit entre el Vicedegà, el coordinador de titulació i la Gestió acadèmica no és clar.

Els comentaris es podran incorporar abans de traduir el manual a l'anglès i generar la versió final.
