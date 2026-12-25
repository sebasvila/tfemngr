# Manual del professorat — OficinaTFE

**Estat:** Esborrany per revisar  
**Públic:** Professorat amb rol `TEACHER`  
**Abast:** Ofertes, sol·licituds, acord, inscripció, matrícula, lliurament, revisió i aprovació per a defensa, tribunal, defensa i agenda docent<br>
**Versió:** 25 de desembre de 2026<br>
**Idioma:** Català

Aquest manual descriu el circuit habitual del professorat i les situacions que més sovint requereixen una actuació fora del circuit. És un esborrany de treball: les captures ja hi són com a suport visual, i la traducció anglesa i els detalls de suport s'afegiran després de la revisió del contingut.

> **Nota d'abast.** Aquesta versió cobreix les funcions disponibles actualment: ofertes, sol·licituds, acord, inscripció, matrícula, lliurament i versions, revisió i aprovació per a defensa, dossier de defensa, tribunal, defensa i agenda docent amb exportació `.ics`. L'avaluació final del tribunal, la qualificació, les actes de defensa i els resultats acadèmics no formen part d'aquest manual; l'avaluació de la rúbrica del director o tutor sí que s'hi inclou com a part de la revisió del lliurament.

> **Sobre les captures.** Les figures utilitzen dades de demostració. Els noms, títols i dates serveixen per il·lustrar el circuit i no corresponen a expedients reals.

<div class="revision-legend">

**Historial de revisions.** La taula següent recull el registre complet de revisions.

</div>

| # | Data | Canvi |
|---|---|---|
| 16 | 2026-12-25 | Substituït el nombre de membres de la columna **Tribunal** pels noms curts dels altres dos membres, amb el nom complet en passar-hi el cursor. |
| 15 | 2026-12-25 | Eliminades les accions d'accés de l'**Agenda** perquè mostri només la planificació cronològica; recuperada la columna **Tribunal** a la taula de participació en tribunals amb **Nomenat**, el nombre de membres i el context de substitució; actualitzades les indicacions per obrir el treball i el dossier. |
| 14 | 2026-12-24 | Afegida la pàgina **La meva defensa** amb dues pestanyes (**Agenda** per defecte i **Participació en tribunals**), l'accés directe **Agenda** al menú lateral, la finestra de defenses properes i dels darrers 30 dies amb la marca **Passada**, la descàrrega autenticada **Descarregar el calendari (.ics)** i els retorns a l'agenda; actualitzats navegació, circuit, glossari i preguntes freqüents. |
| 13 | 2026-12-24 | Actualitzada la taula de participació en tribunals: acció **Dossier** com a icona, estudiant en text normal, títol retallat amb el títol complet en tooltip, columna **Tribunal** eliminada i estat de substitució mogut a **Incidència**; unificada la retolació catalana **Informar incidència**. |
| 12 | 2026-12-24 | Actualitzats els panells del dossier de defensa: **Memòria i material complementari** (Fitxers de la versió aprovada) i **Tribunal** amb el mateix estil de fets que el nomenament de defensa. |
| 11 | 2026-12-23 | Unificada la terminologia catalana del professorat a «director o tutor» a les rúbriques, l'avaluació i l'informe privat. |
| 10 | 2026-12-22 | Substituït «Espai TFE» per «OficinaTFE» al títol del manual. |
| 9 | 2026-12-22 | Afegit el diagrama del circuit estàndard al capítol 3; renumerades les figures. |
| 8 | 2026-12-22 | Separat el contingut específic de Vicedegà i de coordinació de titulació en el manual complementari de supervisió acadèmica; el manual del professorat queda limitat al rol bàsic i hi enllaça. |
| 7 | 2026-12-22 | Actualitzat el manual amb la Fase 3: lliurament i versions del treball, cua i revisió de lliuraments, comprovacions de plagi i format, avaluació del director o tutor, informe privat pel tribunal, aprovació normal i excepcional, dossier de defensa, terminis, recordatoris i caducitat de les matrícules; actualitzats navegació, avisos, glossari i preguntes freqüents; afegides captures de la cua i la revisió del lliurament i del dossier, i actualitzada la de participació en tribunals. |
| 6 | 2026-12-17 | Afegit context del procediment i explicacions funcionals: rols, fases, responsabilitats, efectes de les decisions i relació entre pantalles. |
| 5 | 2026-12-17 | Maquetació del PDF: portada, numeració de pàgines, salts de secció i mides de figura. |
| 4 | 2026-12-17 | Revisió completa del contingut: accessos i navegació, confidencialitat i publicació, sol·licituds i rebuig d'inscripció, estats visibles, participació en tribunals, notificacions i glossari; s'elimina l'estat acadèmic local obsolet. |
| 3 | 2026-12-16 | Actualitzada la terminologia d'aprovació: **Autoritzat per a defensa**. |
| 2 | 2026-11-28 | Actualitzada la terminologia catalana: període acadèmic, àmbit, participació en tribunals, període i tongada; es manté incidència. |
| 1 | 2026-11-26 | Document nou. Primera versió catalana per revisar. |

## 1. Com llegir aquest manual

El manual està organitzat per tasques, no per pantalles. Cada apartat indica:

- **Quan ho necessiteu:** la situació que obre el circuit.
- **Què feu:** els passos a l'aplicació.
- **Què passa després:** qui rep la notificació i qui continua el circuit.
- **Què feu si no funciona:** la causa habitual i el contacte correcte.

Els noms en **negreta** són les etiquetes que veieu a la pantalla. Els estats i els rols s'expliquen al glossari final.

> **Rols addicionals.** Aquest manual es refereix al professorat amb rol bàsic `TEACHER`. Si el compte també té el rol de **Vicedegà** (`VICEDEAN`) o de **coordinador de titulació** (`DEGREE_COORDINATOR`), les pantalles i decisions addicionals es descriuen al *Manual de supervisió acadèmica — Vicedegà i coordinació de titulació*, que complementa aquest manual. Aquí només es recullen les conseqüències que afecten el professorat.

A més dels passos, cada funcionalitat important inclou un bloqueig **Com funciona** que explica per què existeix, qui hi intervé i quines conseqüències tenen les decisions. Aquest context us ajuda a interpretar per què una acció no apareix, per què un estat canvia sol o qui ha de fer el pas següent.

## 2. Accés i navegació

### 2.1 Entrada

Entreu amb l'**identificador corporatiu** i la contrasenya que us hagi assignat la Universitat. El primer accés es fa amb l'enllaç d'activació i el canvi de contrasenya. Si heu perdut l'accés, feu servir **Primer accés o contrasenya oblidada**.

Si el compte requereix **autenticació de doble factor (MFA)**, l'aplicació us demanarà configurar-la en el primer accés i després un codi de sis dígits a cada inici de sessió. No podeu activar-la ni desactivar-la vosaltres mateixos: el requisit el gestiona un superusuari.

Podeu canviar l'idioma amb el selector de la barra superior. La preferència es desa al compte i es conserva entre sessions.

### 2.2 Menú del professorat

| Secció | Per a què serveix |
|---|---|
| **Inici** | Resum de les accions pendents i accessos a la resta de l'espai. |
| **Les meves ofertes** | Crear, editar, publicar i fer el seguiment de les ofertes. |
| **Safata de sol·licituds** | Acceptar o rebutjar les sol·licituds de les ofertes que dirigiu o tutoritzeu. |
| **Els meus TFEs** | Treballs en què participeu com a director, tutor o codirector. |
| **Lliuraments per revisar** | Lliuraments pendents de revisió dels treballs on sou director o tutor actual, amb el comptador de pendents. |
| **Agenda** | Agenda de les defenses confirmades de les tasques TFE (tribunal i estudiants que superviseu), exportació `.ics` i segona pestanya **Participació en tribunals** amb els tribunals, la disponibilitat, les incidències i el dossier de defensa. |
| **Compte** | Resum del compte, contrasenya i seguretat (inclosa l'autenticació de doble factor). |

Les seccions **Les meves ofertes**, **Safata de sol·licituds**, **Els meus TFEs**, **Lliuraments per revisar** i **Agenda** apareixen al grup **El meu TFE** del menú lateral. L'entrada **Agenda** obre directament la pestanya **Agenda** de **La meva defensa**, sense cap pàgina intermèdia ni submenú. El comptador de **Lliuraments per revisar** indica quants lliuraments teniu pendents de revisió. Aquest manual es refereix al professorat amb rol bàsic. Els rols opcionals de Vicedegà i de coordinador de titulació es tracten al manual complementari de supervisió acadèmica.

### 2.3 Notificacions

L'aplicació envia correu a l'adreça corporativa quan hi ha un canvi rellevant per a una altra persona. Normalment no rebreu correu per les vostres pròpies accions: la confirmació apareix a la pantalla.

No hi ha cap safata de notificacions dins de l'aplicació. El correu és el canal oficial d'avís; si no el trobeu, reviseu el correu brossa i el filtre de l'adreça corporativa.

## 3. Circuit general

El circuit habitual és:

1. **Oferta en esborrany.** La prepareu i decidiu si demaneu confidencialitat. Si la demaneu, l'oferta passa a **Revisió de confidencialitat** fins que el Vicedegà decideix.
2. **Oferta publicada.** Els estudiants elegibles la poden sol·licitar. Si el Vicedegà aprova la confidencialitat, l'oferta es publica en aquell moment.
3. **Sol·licitud.** Accepteu o rebutgeu.
4. **Treball en esborrany.** En acceptar, es crea el treball i la vostra part de l'acord queda registrada automàticament.
5. **Acord complet.** L'estudiant accepta; després la Secretaria acadèmica confirma la inscripció.
6. **Matrícula.** L'estudiant completa la matrícula oficial a la convocatòria; la Secretaria acadèmica o la Gestió acadèmica en registren la confirmació a l'aplicació.
7. **Lliurament i aprovació per a defensa.** L'estudiant puja la memòria PDF i, si cal, material complementari en una versió immutable. El director o tutor actual fa les comprovacions de plagi i format, completa l'avaluació de la rúbrica, pot afegir un informe privat i aprova per a la defensa abans de la data límit. Si no s'aprova abans del termini, la matrícula de la convocatòria caduca.
8. **Tribunal i defensa.** La Gestió acadèmica assigna el tribunal i programa i confirma la defensa; vosaltres podeu formar-ne part. Un cop aprovat el lliurament, el tribunal actual pot consultar el dossier de defensa.

La figura següent resumeix el circuit estàndard des del punt de vista del professorat; les principals variacions s'expliquen a les taules i els capítols següents. Les fletxes representen accions registrades o fets; els avisos automàtics surten després del canvi d'estat i no substitueixen el registre.

```mermaid
sequenceDiagram
  autonumber
  actor P as Professorat
  participant A as Aplicació
  actor E as Estudiantat
  participant S as Secretaria acadèmica
  participant G as Gestió acadèmica

  P->>A: Crea i publica l'oferta
  E->>A: Sol·licita l'oferta
  A-->>P: Sol·licitud pendent
  P->>A: Accepta la sol·licitud
  E->>A: Accepta l'acord
  A-->>S: Tasca d'inscripció pendent
  S->>A: Confirma la inscripció
  E->>S: Completa la matrícula oficial
  S->>A: Registra la matrícula
  G->>A: Assigna el tribunal
  G->>A: Planifica i confirma la defensa
  A-->>E: Cita confirmada
  E->>A: Puja el lliurament
  A-->>P: Lliurament pendent de revisió
  P->>A: Revisa i aprova per a defensa
  A-->>G: Autoritzat per a defensa i dossier disponible
  A-->>P: Participació en tribunal i dossier
```

<p class="diagram-caption"><strong>Figura 1.</strong> Circuit estàndard, de l'oferta en esborrany a la defensa realitzada. Les fletxes discontínues són respostes o avisos. La Gestió acadèmica pot assignar tribunal i planificar just després de la matrícula, abans que el lliurament estigui aprovat; si el termini passa sense aprovació, la matrícula caduca i les cites es cancel·len.</p>

La vostra responsabilitat principal és l'oferta, la decisió de les sol·licituds, l'acompanyament acadèmic del treball i, quan sou el director o tutor actual, la revisió i l'aprovació del lliurament. La inscripció, la matrícula, l'assignació del tribunal i la programació de la defensa corresponen a la Secretaria acadèmica i a la Gestió acadèmica.

> **Com funciona el circuit.** Una oferta és una proposta de treball; una sol·licitud és l'interès d'un estudiant per una oferta concreta; i un treball és l'expedient individual que neix quan accepteu una sol·licitud. Les decisions es prenen en aquest ordre: primer decidiu si l'oferta es publica, després decidiu qui la sol·licita i, finalment, acompanyeu el treball mentre la Secretaria acadèmica i la Gestió acadèmica completen la inscripció, la matrícula, el tribunal i la defensa. Quan el treball arriba al lliurament, el director o tutor actual n'és el revisor i l'aprovador; l'aprovació per a defensa bloqueja el lliurament i obre el dossier al tribunal. L'aplicació no fa cap tràmit administratiu per vosaltres: registra les decisions, les conseqüències i els avisos.

### 3.1 Oferta, sol·licitud i treball

Tres conceptes que sovint es confonen:

| Concepte | Què és | On el veieu |
|---|---|---|
| **Oferta** | La proposta de treball que publiqueu perquè l'estudiantat la sol·liciti. Té títol, resum, modalitat, titulacions, àmbits i direcció. | **Les meves ofertes** |
| **Sol·licitud** | La petició d'un estudiant per una oferta concreta. | **Safata de sol·licituds** |
| **Treball** | L'expedient individual que es crea quan accepteu una sol·licitud. Té estudiant, acord, inscripció, matrícula, lliuraments, tribunal i defensa. | **Els meus TFEs** |

A més, durant el procediment apareixen aquests elements:

| Element | Què és | Qui hi intervé |
|---|---|---|
| **Lliurament** | Conjunt de versions de la memòria i del material complementari presentades en una convocatòria. La versió activa és la que es revisa; les anteriors es conserven com a **Substituïda**. | Estudiantat (pujada) i director o tutor actual (revisió i aprovació) |
| **Aprovació per a defensa** | Decisió del director o tutor actual que bloqueja el lliurament i converteix el treball en **Autoritzat per a defensa**. També pot ser excepcional per part del Vicedegà. | Director o tutor actual; Vicedegà en la via excepcional |
| **Dossier de defensa** | Conjunt format per la versió aprovada, l'informe privat congelat i les dades de defensa disponibles. No inclou l'avaluació del director o tutor ni les comprovacions. | Tribunal actual; supervisió autoritzada |

- Una oferta pot existir sense cap treball.
- Un treball sempre neix d'una oferta assignada.
- Quan accepteu una sol·licitud, l'oferta queda **Assignada** i es crea un **treball**. A partir d'aquí, el treball és l'expedient que heu de seguir; l'oferta només conserva la proposta i el seu historial.
- A la pestanya **Assignades** de **Les meves ofertes** veieu l'oferta, l'estudiant i l'etapa del treball. El botó **Obrir treball** porta al treball, no a l'oferta.
- Si heu de canviar l'oferta abans d'assignar, feu-ho a **Les meves ofertes**. Després d'assignar, els canvis de dades del treball es fan amb la Gestió acadèmica.

<figure class="manual-figure manual-figure-wide">
  <img src="assets/teacher/offers-assigned.png" alt="Pestanya Assignades amb una oferta, l'estudiant i l'etapa del treball." />
  <figcaption><strong>Figura 2.</strong> La pestanya <strong>Assignades</strong> mostra l'oferta i l'etapa del treball. <strong>Obrir treball</strong> porta a l'expedient del treball, no a l'oferta. Dades de demostració.</figcaption>
</figure>

### 3.2 Fases del procediment

| Fase | Què passa | Qui hi intervé | On ho seguiu |
|---|---|---|---|
| **1. Oferta** | Es preparen el títol, el resum, la modalitat, els àmbits i les titulacions. Si demaneu confidencialitat, la revisa el Vicedegà. Quan es publica, entra al catàleg dels estudiants de les titulacions ofertes. | Professorat titular; Vicedegà si hi ha confidencialitat | **Les meves ofertes** |
| **2. Sol·licitud** | Un estudiant demana l'oferta. Només pot tenir una sol·licitud activa alhora. La rebeu a la safata i decidiu acceptar-la o rebutjar-la. | Estudiant sol·licitant i professorat titular | **Safata de sol·licituds** i **Les meves ofertes > Assignades** |
| **3. Acord** | Acceptar la sol·licitud crea el treball en esborrany i registra la vostra acceptació. L'estudiant ha d'acceptar l'acord des del seu espai. Si el rebutja, el treball en esborrany s'elimina i l'oferta torna a publicar-se. | Professorat titular o tutor i estudiant | **Els meus TFEs** i detall del treball |
| **4. Inscripció** | La Secretaria acadèmica comprova i confirma la inscripció del treball a l'expedient acadèmic. Si la rebutja, el treball es cancel·la, l'oferta torna a publicar-se i la sol·licitud torna a estar pendent. | Secretaria acadèmica; estudiant i supervisió com a observadors | **Els meus TFEs** i detall del treball |
| **5. Matrícula** | L'estudiant completa la matrícula oficial a l'expedient acadèmic per a una convocatòria. La Secretaria acadèmica o la Gestió acadèmica en registren la confirmació a l'aplicació. La inscripció i la matrícula són passos diferents: la inscripció reconeix el treball a l'expedient; la matrícula el vincula a una convocatòria de defensa. | Estudiant, Secretaria acadèmica i Gestió acadèmica | **Els meus TFEs** |
| **6. Lliurament i aprovació** | L'estudiant puja una memòria PDF i, opcionalment, material complementari. El director o tutor actual fa les comprovacions de plagi i format, completa l'avaluació de la rúbrica, pot afegir un informe privat i aprova per a la defensa abans de la data límit. L'aprovació bloqueja el lliurament i obre el dossier al tribunal; si el termini passa sense aprovació, la matrícula de la convocatòria caduca. | Estudiantat, director o tutor actual i Vicedegà en l'aprovació excepcional | **Lliuraments per revisar**, detall del treball i **Els meus TFEs** |
| **7. Tribunal i defensa** | La Gestió acadèmica assigna un tribunal de tres membres als treballs matriculats i programa les defenses en franges i aules. Les cites provisionals no són fermes fins que es confirmen. Un cop aprovat el lliurament, el tribunal actual consulta el dossier de defensa. | Gestió acadèmica, tribunal i professorat supervisor | **Els meus TFEs**, **Agenda** i **Participació en tribunals** |

> **Per què de vegades no podeu fer una acció?** Cada pantalla només mostra les accions que el vostre rol i l'estat actual permeten. A més, l'aplicació aplica permisos i comprovacions de propietat: només el titular de l'oferta decideix les sol·licituds, només el director o tutor actual revisa i aprova el lliurament, el codirector té accés de només lectura i les dades del treball assignat es corregeixen amb la Gestió acadèmica. Si una acció no apareix o és rebutjada, comproveu l'estat i el rol abans de repetir-la.

### 3.3 Rols i responsabilitats

| Rol o funció | Què fa en el circuit |
|---|---|
| **Director** (modalitat A) o **Tutor** (modalitat B) | És el titular de l'oferta i el director o tutor actual del treball. Crea i publica l'oferta, decideix les sol·licituds, accepta l'acord automàticament en acceptar la sol·licitud, acompanya el treball i, quan el treball arriba al lliurament, el revisa, fa les comprovacions i l'avaluació de la rúbrica, pot afegir un informe privat i aprova o no aprova per a defensa abans de la data límit. |
| **Codirector** | Col·labora en la direcció en modalitat A. Pot ser professor intern o persona externa; no decideix sol·licituds ni modifica l'oferta. Si és intern, veu les ofertes i els treballs en mode de només lectura i pot consultar i descarregar les versions del lliurament sense revisar-les ni aprovar-les. |
| **Director extern** | Persona externa de la modalitat B. No té compte a l'aplicació; rep els avisos de publicació i consta a la supervisió del treball, mentre que el tutor n'és el referent intern. |
| **Secretaria acadèmica** | Confirma o rebutja la inscripció i registra els fets acadèmics oficials, com l'elegibilitat i la matrícula. |
| **Gestió acadèmica** | Gestiona persones, referències, disponibilitat, assignació de tribunals, planificació de defenses, substitucions i correccions de dades del treball. També consulta l'estat operatiu dels lliuraments sense accés a l'avaluació privada ni als fitxers. |
| **Vicedegà** | Decideix la confidencialitat de les ofertes, les incidències dels tribunals i, en casos excepcionals, l'aprovació de lliuraments. No intervé en les sol·licituds ni en la direcció ordinària dels treballs. |
| **Superusuari** | Administra els comptes, els rols tècnics, la configuració global i els esquemes d'avaluació (rúbriques del director o tutor). Les seves decisions són límits excepcionals i no substitueixen les decisions acadèmiques. |

## 4. Pàgina d'inici

> **Com funciona.** La pàgina **Inici** no és una safata de notificacions: és un resum de les accions que esperen una decisió vostra i un accés ràpid a la resta de l'espai. Les targetes de tasques inclouen les sol·licituds pendents de les ofertes de les quals sou titular i els lliuraments pendents de revisió dels treballs on sou director o tutor actual. El comptador **Lliuraments per revisar** del menú lateral i les targetes de revisió fan servir la mateixa cua. Quan una acció desapareix, és que ja s'ha resolt des d'una altra pantalla o per una altra persona.

La pàgina **Inici** us dona la benvinguda, resumeix les accions pendents i us dona accés a la resta de l'espai:

- sol·licituds pendents de decisió;
- lliuraments pendents de revisió, amb l'acció **Revisa el lliurament**;
- el resum de les vostres ofertes, amb els comptadors **Publicades**, **Esborranys** i **Assignades**;
- el context de **Participació en tribunals** quan teniu alguna participació activa, que obre directament la pestanya **Participació en tribunals** de **La meva defensa**.

Les targetes de revisió mostren el treball, l'estudiant, la titulació, la convocatòria, la versió i la data límit de lliurament. Si no teniu cap oferta, la pàgina us proposa **Crear oferta**. Si teniu ofertes i no teniu cap acció pendent, veureu **Tot al dia**. Quan hi ha més de tres accions pendents, en veureu tres i un enllaç a la resta de la cua.

Els comptadors i la llista de tasques són un resum. La llista completa és sempre a **Les meves ofertes**, **Safata de sol·licituds**, **Lliuraments per revisar** o **Els meus TFEs**. Si una acció feta per una altra persona no apareix, actualitzeu la pàgina abans de repetir-la.

## 5. Ofertes de TFE

> **Com funciona una oferta.** L'oferta és la carta de presentació pública del treball. El títol i el resum són el que llegeix l'estudiantat al catàleg; els àmbits i les titulacions determinen qui la pot veure i sol·licitar; la modalitat i la direcció identifiquen qui assumeix la supervisió. Quan accepteu una sol·licitud, l'aplicació copia el títol, el resum, la modalitat, els àmbits i les titulacions dins del treball, que a partir d'aquell moment és l'expedient individual. Per això és important revisar bé l'oferta abans d'assignar-la. Un cop assignada, l'oferta ja no es pot editar.

### 5.1 Crear una oferta

1. Obriu **Les meves ofertes**.
2. Seleccioneu **Nova oferta**.
3. Completeu:
   - **Títol**;
   - **Resum** (admet un subconjunt de Markdown i mostra una vista prèvia);
   - **Modalitat**: **A-Universitat** o **B-Entitat col·laboradora**;
   - **Àmbit principal** i, si voleu, **Àmbit secundari (opcional)**;
   - **Ofertat a les titulacions**;
   - **Codirector (opcional)** o **Director extern**, segons la modalitat.
4. Seleccioneu **Crear oferta**.

L'oferta es crea sempre en **Esborrany**. El contingut de l'esborrany és privat fins que la publiqueu.

<figure class="manual-figure manual-figure-narrow">
  <img src="assets/teacher/offer-form.png" alt="Formulari de creació d'una oferta amb títol, resum, modalitat, àmbits i titulacions." />
  <figcaption><strong>Figura 3.</strong> Formulari de creació d'una oferta. El resum admet Markdown; la modalitat, les titulacions i la direcció determinen les validacions de publicació. Dades de demostració.</figcaption>
</figure>

El **Resum** és el text públic que llegeix l'estudiantat al catàleg i que després es copia al treball. Admet paràgrafs, salts de línia, negreta, cursiva, llistes, enllaços, codi en línia i matemàtiques en línia amb `$...$`. No s'admeten equacions en bloc, HTML, imatges, encapçalaments ni taules. Per escriure un símbol de dòlar literal, feu servir `\$`.

**Titulacions.** Podeu oferir una oferta a una o més titulacions simples o a exactament un doble grau. Si oferiu un doble grau, seleccioneu-lo com a conjunt; no el combineu amb titulacions simples ni seleccioneu les seves titulacions base. La interfície només us mostra les titulacions que podeu oferir, perquè l'aplicació comprova que hi impartiu docència o que en sou docent d'alguna titulació base en el cas d'un doble grau. Només els estudiants d'aquestes titulacions veuran l'oferta al catàleg.

**Modalitat A.** El **Codirector (opcional)** pot ser un professor intern o una persona externa. Si no n'hi ha, la direcció és individual. Les persones externes han d'existir prèviament al directori; si no hi són, cal que la Gestió acadèmica les registri. El codirector acompanya el treball, però no decideix sol·licituds ni pot modificar l'oferta.

**Modalitat B.** El **Director extern** és obligatori i ha d'existir prèviament al directori. La persona externa no té compte a l'aplicació; rebrà les notificacions que li corresponguin i no podrà entrar a la plataforma. En aquesta modalitat, el titular de l'oferta fa de tutor intern i és el referent acadèmic del treball.

**Abans de publicar, comproveu:**

- que el títol i el resum descriuen l'oferta sense dades confidencials;
- que l'àmbit principal és correcte;
- que les titulacions són les que voleu oferir i compleixen els requisits (titulacions actives i crèdits TFE informats);
- que en modalitat A el codirector, si n'hi ha, és correcte, o que en modalitat B el director extern és correcte;
- que heu decidit si necessiteu confidencialitat.

Si participeu com a codirector en una oferta, la veieu a **Les meves ofertes** amb la indicació **Vista de codirector — només lectura**; no la podeu editar, publicar ni decidir sol·licituds.

### 5.2 Publicar una oferta

> **Com funciona la publicació.** Publicar no assigna cap estudiant ni crea cap treball: només posa l'oferta al catàleg dels estudiants de les titulacions ofertes perquè la puguin sol·licitar. Si teniu codirector o director extern, l'aplicació els envia un sol avís amb el títol, la persona que exerceix la direcció o tutoria i les titulacions ofertes; vosaltres no rebeu còpia de la vostra pròpia acció.

Amb l'oferta en **Esborrany**, seleccioneu **Publicar**. L'oferta passa a **Publicat** i els estudiants elegibles la poden sol·licitar.

En publicar:

- els codirectors i els directors externs reben un correu amb el títol, la persona que exerceix la direcció o tutoria i les titulacions ofertes;
- l'oferta apareix al catàleg dels estudiants que cursen les titulacions corresponents;
- l'oferta queda disponible per rebre sol·licituds.

No podeu publicar si:

- l'oferta no és en **Esborrany**, per exemple perquè està en **Revisió de confidencialitat** o ja està **Assignada**;
- la confidencialitat encara està **Pendent**;
- alguna titulació oferta o alguna base del doble grau no és activa o no té els crèdits TFE configurats;
- falta el director extern en modalitat B.

Si el Vicedegà aprova la confidencialitat, l'oferta es publica automàticament i passa a **Publicat**.

### 5.3 Editar o retornar a esborrany

> **Com funciona el retorn a esborrany.** Un cop publicada, una oferta ja és visible i pot tenir sol·licituds obertes; per això l'aplicació no permet editar-la directament. Retornar-la a esborrany la retira del catàleg i cancel·la les sol·licituds pendents, que els estudiants reben com un avís. Si l'havíeu publicat amb confidencialitat aprovada, la confidencialitat també es retira i caldrà tornar-la a demanar abans de publicar-la de nou.

Només es poden editar les ofertes en **Esborrany**. Una oferta en **Revisió de confidencialitat** no es pot editar ni publicar fins que el Vicedegà decideixi. Si l'oferta ja està publicada, primer heu de seleccionar **Retornar a esborrany**.

En retornar una oferta publicada a esborrany:

- les sol·licituds pendents es cancel·len i els estudiants reben un avís;
- la confidencialitat aprovada es retira; caldrà tornar-la a sol·licitar abans de publicar-la de nou;
- l'oferta deixa de ser visible al catàleg.

Una oferta assignada no es pot editar ni retornar a esborrany. Si necessiteu corregir alguna cosa d'un treball ja assignat, contacteu amb la Gestió acadèmica.

Una oferta publicada també pot tornar a **Esborrany** automàticament si es desactiva una titulació o si acumula el nombre configurat de períodes acadèmics complets sense interès nou. En aquests casos rebreu un avís i les sol·licituds pendents es cancel·len.

### 5.4 Confidencialitat

> **Com funciona la confidencialitat.** La confidencialitat és una restricció temporal sobre la difusió pública del treball, no una propietat intel·lectual ni un bloqueig per a l'estudiantat. La sol·licitud la revisa el Vicedegà a partir del motiu i de la justificació escrita. Si l'aprova, l'oferta es publica automàticament al catàleg amb la marca **Confidencial** i l'embargament associat; si la rebutja, l'oferta torna a esborrany i podeu publicar-la sense confidencialitat o tornar a sol·licitar-la. La confidencialitat no és automàtica: cal demanar-la expressament.

Si l'oferta pot contenir dades personals no anonimitzables, un contracte industrial confidencial o una invenció o patent, seleccioneu **Confidencialitat** mentre l'oferta és en **Esborrany**.

Heu d'indicar el **Motiu** i una **Justificació escrita**. Els motius disponibles són **Dades personals no anonimitzables**, **Contracte industrial confidencial** i **Intenció d'invenció o patent**.

Mentre la sol·licitud està **Pendent**, l'oferta passa a **Revisió de confidencialitat**: no és visible, no es pot editar ni publicar. El Vicedegà la revisa.

- Si l'aprova, l'oferta es publica automàticament amb la marca **Confidencial** i l'embargament que correspongui: 24 mesos per a dades personals no anonimitzables o contracte industrial confidencial, i 6 mesos per a invenció o patent. A la columna **Confidencialitat** veureu **Confidencial** i **Embargament: N mesos**.
- Si la rebutja, l'oferta torna a **Esborrany**. Podeu publicar-la sense confidencialitat o tornar a sol·licitar-la si encara la necessiteu.

Si torneu una oferta publicada a **Esborrany**, la confidencialitat aprovada es retira; caldrà tornar-la a sol·licitar abans de publicar-la de nou.

### 5.5 Reutilitzar una oferta

> **Com funciona la reutilització.** Quan un treball ja està **Inscrit** o **Cancel·lat**, l'oferta original es pot fer servir com a plantilla. L'aplicació obre un formulari nou amb el títol, el resum, la modalitat, els àmbits, les titulacions i la direcció de l'oferta anterior, però no crea res fins que seleccioneu **Crear oferta** i no copia l'estat ni la confidencialitat anterior.

Quan un treball ja està **Inscrit** o **Cancel·lat**, el titular de l'oferta pot seleccionar **Reutilitzar com a oferta** des de la pestanya **Assignades** de **Les meves ofertes**. L'aplicació obre el formulari de nova oferta amb les dades de l'oferta anterior.

Reviseu sempre el títol, el resum, les titulacions i la confidencialitat abans de publicar la nova oferta. La reutilització no copia l'estat de l'oferta anterior.

### 5.6 Estats de l'oferta

| Estat | Significat | Accions habituals |
|---|---|---|
| **Esborrany** | Encara no és visible als estudiants. | Editar, publicar, demanar confidencialitat. |
| **Revisió de confidencialitat** | Espera la decisió del Vicedegà; no és visible ni editable. | Cap acció de l'oferta; el Vicedegà aprova (i publica) o rebutja (i torna a esborrany). |
| **Publicat** | Visible per als estudiants elegibles. | Retornar a esborrany; rebre sol·licituds. |
| **Assignada** | S'ha assignat a un estudiant i s'ha creat el treball. | Obrir el treball; consultar sol·licituds; reutilitzar quan el treball estigui inscrit o cancel·lat. |

El pas de **Publicat** a **Assignada** és automàtic en acceptar una sol·licitud. Una oferta **Assignada** ja no torna a **Esborrany** per decisió vostra: si el treball es cancel·la (per rebuig de l'esborrany o de la inscripció), l'oferta torna a **Publicat**; si es desactiva una titulació, l'aplicació pot retornar-la a **Esborrany**.

## 6. Sol·licituds

> **Com funciona la tria d'estudiant.** L'estudiantat veu al catàleg només les ofertes publicades de la seva titulació i pot enviar una sol·licitud. Mentre té una sol·licitud pendent, el catàleg li queda ocult i no pot sol·licitar cap altra oferta; si la retira, no pot tornar a sol·licitar la mateixa oferta. Quan accepteu una sol·licitud, l'aplicació assigna l'oferta a aquell estudiant, tanca les altres sol·licituds pendents i crea el treball; quan la rebutgeu, l'estudiant no pot tornar a sol·licitar aquella oferta, però l'oferta continua oberta a altres estudiants. Aquesta decisió no és un tràmit administratiu: és l'acord d'inici de la direcció del treball.

### 6.1 Safata de sol·licituds

Obriu **Safata de sol·licituds** per veure les sol·licituds pendents de les ofertes que dirigiu o tutoritzeu. Les sol·licituds s'agrupen per oferta; cada fila mostra l'estudiant (amb el correu si no és el vostre), la titulació, l'estat de la sol·licitud, la data de sol·licitud i les accions.

Quan decidiu una sol·licitud, desapareix de la safata. Les sol·licituds decidides es conserven amb la seva oferta a la pestanya **Assignades**, dins de **Sol·licituds** de l'oferta. Si no hi ha res pendent, veureu **Tot al dia**.

<figure class="manual-figure manual-figure-wide">
  <img src="assets/teacher/requests.png" alt="Safata de sol·licituds agrupada per oferta amb una sol·licitud pendent." />
  <figcaption><strong>Figura 4.</strong> Safata de sol·licituds. Cada fila és una sol·licitud pendent; acceptar-la crea el treball i assigna l'oferta. Dades de demostració.</figcaption>
</figure>

### 6.2 Acceptar una sol·licitud

> **Com funciona l'acceptació.** Acceptar una sol·licitud és un compromís de direcció: l'aplicació crea el treball, registra la vostra part de l'acord i tanca les altres sol·licituds pendents de la mateixa oferta. L'estudiant només ha de confirmar la seva part de l'acord des del seu espai; si no ho fa, el treball queda aturat en aquest pas i no passa a la Secretaria acadèmica.

1. Seleccioneu **Acceptar** a la sol·licitud.
2. L'acció s'executa directament; no us demana confirmació. Reviseu bé la sol·licitud abans d'acceptar-la.

En acceptar:

- es crea un **treball en esborrany** per a l'estudiant;
- la vostra acceptació de l'acord queda registrada automàticament;
- l'oferta passa a **Assignada**;
- les altres sol·licituds pendents de la mateixa oferta es tanquen automàticament i els estudiants són avisats;
- l'estudiant rep un correu per acceptar l'acord.

No cal que feu cap signatura separada de l'acord. Si accepteu la sol·licitud, la vostra acceptació ja queda registrada.

Acceptar una sol·licitud és un compromís de direcció. Assegureu-vos que podeu assumir el treball, la modalitat i les condicions de l'oferta.

### 6.3 Rebutjar una sol·licitud

> **Com funciona el rebuig.** Rebutjar no esborra la sol·licitud: la deixa a l'historial com a **Rebutjat** i impedeix que aquell estudiant torni a sol·licitar la mateixa oferta, però l'oferta continua publicada per a altres estudiants.

1. Seleccioneu **Rebutjar**.
2. Confirmeu l'acció al diàleg.

L'estudiant rep l'avís i no podrà tornar a sol·licitar la mateixa oferta. L'oferta continua publicada i pot rebre altres sol·licituds.

### 6.4 Competició, retirada i historial

> **Com funciona la competició.** Diversos estudiants poden sol·licitar la mateixa oferta mentre està publicada. Acceptar-ne un tanca automàticament les sol·licituds pendents dels altres, que reben un correu perquè puguin buscar una altra oferta. Aquesta tancada no és un rebuig: si l'oferta torna a publicar-se més endavant, aquests estudiants poden tornar a sol·licitar-la.

Un estudiant només pot tenir una sol·licitud activa (pendent o acceptada) alhora. Mentre la sol·licitud és pendent, el catàleg li queda ocult fins que decidiu; si ja té un treball actiu, tampoc pot sol·licitar una altra oferta.

Si l'estudiant retira la sol·licitud:

- la sol·licitud queda cancel·lada;
- vosaltres rebeu l'avís;
- l'estudiant no pot tornar a sol·licitar la mateixa oferta.

Quan accepteu una sol·licitud, les altres sol·licituds pendents de la mateixa oferta es tanquen automàticament. Cada estudiant afectat rep un correu per poder buscar una altra oferta. A l'historial de l'oferta les veureu com a **Tancada** amb el motiu **Oferta assignada a un altre estudiant**; si l'oferta torna a estar publicada, aquests estudiants poden tornar a sol·licitar-la.

### 6.5 Si no podeu acceptar o rebutjar

| Què veieu | Causa habitual | Què feu |
|---|---|---|
| La sol·licitud ja no és pendent. | Ja s'ha decidit en una altra sessió o l'estudiant l'ha retirada. | Actualitzeu la pàgina i consulteu l'historial de l'oferta. |
| L'oferta no és oberta. | L'oferta s'ha retornat a esborrany, està en revisió de confidencialitat o ja està assignada. | Reviseu l'estat de l'oferta. |
| No es pot assignar l'estudiant. | El perfil de l'estudiant o la titulació sol·licitada no és actiu, o les dades de la sol·licitud no coincideixen amb el perfil. | Contacteu amb la Gestió acadèmica; no insistiu des de la pantalla. |
| L'acció falla per versió desactualitzada. | Una altra persona ha canviat el registre. | Actualitzeu la pàgina i torneu-ho a provar. |

La Gestió acadèmica pot permetre o bloquejar que un estudiant creï noves sol·licituds d'oferta (**Sol·licituds d'oferta: Permeses** o **Bloquejades**). Aquest bloqueig només afecta la creació de sol·licituds noves: les sol·licituds pendents es poden seguir decidint i els treballs en curs continuen. No és un estat acadèmic que impedeixi l'assignació, l'acord o la inscripció; els fets oficials de la Secretaria acadèmica es gestionen amb els seus propis registres.

## 7. El treball i l'acord

> **Com funciona l'acord i la inscripció.** El treball és l'expedient individual que segueix l'estudiant des que accepteu la sol·licitud fins a la defensa. L'acord té dues parts: la vostra acceptació, que es registra automàticament en acceptar la sol·licitud, i l'acceptació de l'estudiant. Quan totes dues consten, la Secretaria acadèmica rep la tasca per confirmar la inscripció a l'expedient acadèmic. A partir d'aquí, els canvis d'estat del treball depenen d'altres persones (estudiant, Secretaria acadèmica i Gestió acadèmica); la vostra feina és seguir l'estat, acompanyar l'estudiant i corregir el que us correspon com a supervisor.

### 7.1 Quan s'accepta la sol·licitud

En acceptar la sol·licitud es crea el treball en esborrany. La vostra acceptació de l'acord queda registrada automàticament. L'estudiant ha d'acceptar l'acord des del seu espai.

Mentrestant, el treball mostra **Acord de l'estudiant pendent**. No heu de fer res més; podeu contactar amb l'estudiant si necessiteu recordar-li.

Quan l'estudiant accepta, l'acord queda complet, rebeu un correu d'acord complet i la Secretaria acadèmica rep la tasca d'inscripció. El treball passa a **Pendent d'inscripció**.

### 7.2 Consultar el treball

> **Com funciona el detall del treball.** La vista del treball és la font de veritat per seguir l'expedient: la targeta **Estat del treball** indica el pas visible actual, **Contingut del treball** recull títol i resum, **Dades acadèmiques** mostra estudiant, titulacions, crèdits, modalitat, supervisió, matrícula, tribunal i defensa, i **Registres** explica la història cronològica de sol·licitud, acceptacions, inscripció, matrícula, lliurament, tribunal i defensa. El registre **Lliurament** mostra la data de pujada quan el treball ja té una versió enviada; la matrícula pot aparèixer com a **Caducat** si va vèncer per termini. Un registre **No assolit** no és un error: vol dir que el pas anterior encara no ha passat. Un registre **Pendent** vol dir que el pas ja existeix però espera una altra persona.

Podeu obrir el treball des de:

- **Els meus TFEs**;
- la pestanya **Assignades** de **Les meves ofertes**;
- l'enllaç del treball a la sol·licitud o al tribunal.

La vista del treball mostra l'estat, el contingut, les dades acadèmiques i els registres de l'acord, la inscripció, la matrícula, el lliurament, el tribunal i la defensa. Si sou codirector, la vista és de només lectura: no podeu acceptar l'acord, no podeu modificar dades i no podeu decidir sol·licituds. Si sou codirector intern, també veureu el bloc **Lliurament i versions** en mode de només lectura, amb les versions i els fitxers descarregables, sense les accions de revisió i aprovació.

### 7.3 L'estudiant rebutja el treball

> **Com funciona el rebuig de l'estudiant.** Mentre el treball és en esborrany i l'estudiant encara no ha acceptat l'acord, pot rebutjar el treball. L'aplicació no conserva un treball buit: elimina l'esborrany, tanca la sol·licitud com a rebutjada i torna a publicar l'oferta perquè altres estudiants la puguin sol·licitar. Els estudiants que havien quedat fora reben un avís perquè puguin tornar a sol·licitar-la.

Si l'estudiant rebutja el treball en esborrany:

- el treball en esborrany s'elimina;
- la sol·licitud acceptada queda rebutjada;
- l'oferta torna a estar publicada;
- vosaltres rebeu l'avís;
- els estudiants que havien quedat fora poden tornar a sol·licitar l'oferta.

L'estudiant que ha rebutjat el treball no pot tornar a sol·licitar la mateixa oferta. No és una acció que pugueu desfer des de la vostra pantalla. Si el rebuig és un error, contacteu amb la Gestió acadèmica.

### 7.4 La Secretaria acadèmica confirma la inscripció

> **Com funciona la inscripció.** La inscripció és la confirmació oficial de la Secretaria acadèmica que el treball queda reconegut a l'expedient acadèmic. No és el mateix que la matrícula: la inscripció reconeix el treball; la matrícula el vincula a una convocatòria de defensa. Per això, després de la inscripció, el treball encara ha de passar per la matrícula abans del tribunal i la defensa.

Quan la Secretaria acadèmica confirma la inscripció, el registre d'inscripció queda confirmat i el treball passa a **Pendent de matrícula**. A la pestanya **Assignades** de l'oferta, l'etapa es mostra com a **Inscrit**.

El següent pas és la matrícula a la convocatòria: l'estudiant completa la matrícula oficial a l'expedient acadèmic oficial i la Secretaria acadèmica o la Gestió acadèmica en registren la confirmació a l'aplicació.

Podeu seguir l'estat des de **Els meus TFEs**. Si la inscripció no avança, contacteu amb la Secretaria acadèmica; no creeu cap duplicat ni executeu l'acció una altra vegada.

### 7.5 La Secretaria acadèmica rebutja la inscripció

> **Com funciona el rebuig de la inscripció.** Si la Secretaria acadèmica no pot inscriure el treball, l'aplicació torna l'oferta al catàleg i la sol·licitud a pendent perquè la pugueu tornar a decidir o l'estudiant la pugui retirar. El treball cancel·lat no desapareix: queda com a historial amb el motiu i les notes de la Secretaria acadèmica. Els estudiants que havien quedat fora també reben l'avís que l'oferta torna a estar disponible.

Si la inscripció es rebutja:

- el treball queda cancel·lat;
- l'oferta torna a estar publicada;
- la sol·licitud acceptada torna a estar pendent;
- vosaltres, els codirectors, els directors externs i els estudiants interessats rebeu l'avís;
- el treball rebutjat queda visible com a historial, amb el motiu i les notes de la Secretaria acadèmica.

Reviseu el motiu del rebuig i coordineu el següent pas amb la Secretaria acadèmica. Mentre la sol·licitud torna a estar pendent, la podeu acceptar de nou o rebutjar; l'estudiant també la pot retirar. No creeu cap treball per una altra via.

### 7.6 Què no heu de fer

- No editeu el treball des d'altres pantalles ni demaneu canvis per correu si la correcció ha de quedar registrada a l'expedient.
- No prometeu una inscripció ni una matrícula: la inscripció la confirma la Secretaria acadèmica i la matrícula es completa a l'expedient acadèmic oficial.
- No accepteu una sol·licitud si no podeu assumir la direcció.
- No tracteu el correu com un substitut de l'acció a l'aplicació.

## 8. Els meus TFEs

> **Com funciona aquesta llista.** **Els meus TFEs** és el vostre seguiment operatiu dels treballs actius, no un historial complet. Cada fila és un treball en què participeu com a supervisor i s'agrupa segons el progrés visible, de manera que pugueu veure d'un cop d'ull en quin moment és i qui ha de fer el pas següent. Els grups buits desapareixen. Els treballs tancats o cancel·lats no es mostren aquí: els trobareu a l'oferta assignada o a l'historial. Els defensats es mantenen visibles temporalment segons la retenció configurada.

**Els meus TFEs** mostra els treballs actius en què participeu com a director, tutor o codirector. Els treballs tancats no es mostren; els defensats es mantenen visibles temporalment.

La llista s'agrupa pel progrés visible —**Acord i inscripció**, **Matrícula i lliurament**, **En revisió**, **Autoritzat per a defensa** i **Defensat**— i mostra:

- el treball i la modalitat;
- l'estudiant i el correu;
- les titulacions;
- el vostre rol (director, tutor o codirector);
- l'estat visible i, si escau, la convocatòria;
- el tribunal (**Nomenat** i nombre de membres);
- la defensa confirmada o **Sense programar**;
- l'acció per obrir el treball.

Els treballs en codirecció es mostren amb la indicació **Vista de codirecció — només lectura**. Podeu consultar-los, però no decidir sol·licituds ni modificar l'oferta.

### 8.1 Què feu segons l'estat visible

| Estat visible | Significat | Què feu |
|---|---|---|
| **Acord de l'estudiant pendent** | Heu acceptat la sol·licitud; falta l'acceptació de l'estudiant. | Contacteu amb l'estudiant si cal; no repetiu l'acceptació. |
| **Pendent d'inscripció** | L'acord és complet i la Secretaria acadèmica ha de confirmar la inscripció. | Seguiu l'estat; contacteu amb la Secretaria si no avança. |
| **Pendent de matrícula** | El treball està inscrit i falta la matrícula a la convocatòria. | L'estudiant completa la matrícula oficial; la Secretaria o la Gestió acadèmica en registren la confirmació. No teniu cap acció. |
| **Pendent de lliurament** | La matrícula està confirmada i falta el lliurament del treball abans de la data límit. | Si sou director o tutor actual, espereu que l'estudiant pugi la memòria; un cop pujada, apareixerà a **Lliuraments per revisar**. Seguiu el termini i l'estat del treball. |
| **En revisió** | L'estudiant ha pujat una versió activa i el lliurament espera la revisió del director o tutor actual. | Si sou director o tutor actual, obriu **Lliuraments per revisar**, reviseu el lliurament i completeu les comprovacions, l'avaluació i, si escau, l'informe privat abans d'aprovar. Si sou codirector, consulteu el lliurament en mode de només lectura. Si el termini passa sense aprovació, la matrícula de la convocatòria caduca. |
| **Autoritzat per a defensa** | El lliurament s'ha aprovat abans del termini o per aprovació excepcional. El lliurament està bloquejat i el dossier ja és disponible per al tribunal actual. | Consulteu **Els meus TFEs** per veure'n el tribunal i la defensa, **Agenda** per a les properes defenses i **Participació en tribunals** si formeu part del tribunal. La Gestió acadèmica assigna el tribunal i programa la defensa. |
| **Defensat** | La defensa ja s'ha fet. | El registre es manté visible temporalment. |
| **Tancat** | El treball ha acabat el circuit, s'ha cancel·lat o la matrícula ha caducat perquè no es va aprovar abans del termini. | No apareix a la llista de treballs actius; el podeu consultar des de l'oferta assignada o l'historial. Si el lliurament tenia una versió pujada i el director o tutor no la va aprovar a temps, la via excepcional correspon al Vicedegà. |

> **Qui continua el circuit en cada estat.** A **Acord de l'estudiant pendent** el següent pas és de l'estudiant; a **Pendent d'inscripció**, de la Secretaria acadèmica; a **Pendent de matrícula**, de l'estudiant i de la Secretaria o la Gestió acadèmica; a **Pendent de lliurament**, de l'estudiant; a **En revisió**, del director o tutor actual; a **Autoritzat per a defensa**, de la Gestió acadèmica per assignar el tribunal i programar la defensa; i a **Defensat**, el resultat acadèmic arriba després. Aquesta seqüència explica per què de vegades el treball no canvia encara que hàgiu completat la vostra part.

Quan caduca una matrícula, el treball deixa de ser planificable i qualsevol cita provisional o confirmada d'aquella convocatòria es cancel·la automàticament. El tribunal es conserva per a una eventual convocatòria addicional. A les dades de matrícula i als registres del treball, l'estat de la matrícula apareix com a **Caducat** o amb la indicació que va caducar abans de completar-se.

## 9. Lliuraments i aprovació per a defensa

> **Com funciona el lliurament i l'aprovació.** Quan l'estudiant té la matrícula confirmada, pot pujar la memòria PDF del treball i, opcionalment, un fitxer de material complementari. Cada pujada crea una versió immutable; una versió substitutòria no esborra l'anterior, que queda a l'historial com a **Substituïda**. El director o tutor actual revisa la versió activa, registra les comprovacions de plagi i format, completa l'avaluació de la rúbrica i pot afegir un informe privat. Llavors pot aprovar el lliurament per a la defensa abans de la data límit de la convocatòria. L'aprovació bloqueja el lliurament, congela les comprovacions, l'avaluació i l'informe privat, i posa el dossier de defensa a disposició del tribunal actual. Si el termini passa sense aprovació, la matrícula de la convocatòria caduca; no hi ha cap estat de «canvis sol·licitats» ni una decisió de rebuig dins l'aplicació. Els canvis es comuniquen privadament i l'estudiant pot pujar una versió nova mentre el lliurament no estigui aprovat i el termini sigui obert.

### 9.1 Qui revisa i aprova

- **Director o tutor actual.** En modalitat A, el director; en modalitat B, el tutor intern. És qui pot registrar les comprovacions, completar l'avaluació, escriure l'informe privat i aprovar per a la defensa.
- **Codirector intern.** Té accés de només lectura al lliurament des del detall del treball: pot veure i descarregar les versions i els fitxers, però no pot registrar comprovacions, avaluar, escriure l'informe privat ni aprovar. En veureu el bloc **Lliurament i versions** amb la nota **L'accés com a codirector és de només lectura. Les accions de revisió i aprovació no estan disponibles.**
- **Director extern i codirector extern.** No tenen compte a l'aplicació i no revisen ni aproven el lliurament.
- **Altres professors i membres del tribunal.** No poden veure els fitxers no aprovats ni l'avaluació o l'informe privat. El tribunal actual només rep accés al **Dossier de defensa** després de l'aprovació.
- **Gestió acadèmica i Secretaria acadèmica.** Consulten l'estat operatiu del lliurament, però no poden revisar-lo, declarar comprovacions, avaluar-lo ni aprovar-lo.
- **Vicedegà.** Pot aprovar excepcionalment un lliurament quan el director o tutor no hi pot intervenir; els detalls són al manual complementari de supervisió acadèmica.

### 9.2 Lliuraments i versions

L'estudiant puja el lliurament des del seu espai de treball. Tot i que la pujada la fa l'estudiantat, heu de conèixer-ne les regles perquè condicionen la revisió:

- cada versió ha d'incloure exactament una **Memòria (PDF)**;
- pot incloure, com a màxim, un **Material complementari (opcional)** en format `.zip`, `.tar.gz` o `.tgz`;
- els fitxers es guarden com a versions immutables; una versió substitutòria crea una versió nova i deixa l'anterior com a **Substituïda**;
- es pot pujar o substituir una versió mentre el lliurament és obert i el termini no ha passat; un cop aprovat o passat el termini, no s'hi poden pujar més versions;
- una versió nova invalida les comprovacions i l'avaluació de la versió anterior: cal tornar a revisar la versió activa abans d'aprovar;
- els límits habituals són de 200 MB per a la memòria i 1 GB per al material complementari. L'aplicació rebutja els fitxers que superen el límit, tenen un tipus no permès o no superen la validació;
- els fitxers es mostren amb un títol automàtic llegible basat en l'estudiant, el títol del treball, la convocatòria, la versió i l'extensió. El nom original es conserva com a dada de procedència i no és la referència principal de la pantalla.

### 9.3 Cua de revisió: **Lliuraments per revisar**

Obriu **Lliuraments per revisar** des del grup **El meu TFE** del menú lateral o des d'una targeta de la pàgina **Inici**. El comptador del menú mostra els lliuraments pendents de la vostra revisió.

La cua només conté els lliuraments actius dels treballs on sou director o tutor actual, amb una versió activa, en estat **En revisió**, amb el lliurament obert i abans de la data límit. La taula mostra:

- **Treball**, amb el tipus de convocatòria (**Ordinària** o **Addicional**);
- **Estudiant**;
- **Titulació**;
- **Convocatòria**;
- **Data límit de lliurament**;
- **Versió**;
- **Comprovacions**: **Completa** o **Incompleta**;
- **Avaluació**: **No iniciada**, **Esborrany**, **Completada** o **Congelada**;
- **Informe privat**: **Present** o **Cap**;
- l'acció **Revisa el lliurament**.

Si no hi ha cap lliurament pendent, veureu **No hi ha cap lliurament pendent de la vostra revisió.** Els lliuraments ja aprovats, bloquejats o amb el termini vençut no apareixen a la cua; el detall del treball en mostra l'estat i els registres, i el tribunal actual pot consultar el dossier si el lliurament ja s'ha aprovat.

<figure class="manual-figure manual-figure-wide">
  <img src="assets/teacher/approver-queue.png" alt="Cua Lliuraments per revisar amb dos lliuraments, les comprovacions, l'avaluació, l'informe privat i l'acció Revisa el lliurament." />
  <figcaption><strong>Figura 5.</strong> Cua <strong>Lliuraments per revisar</strong>: treball, estudiant, titulació, convocatòria, data límit, versió, comprovacions, avaluació i informe privat. Cada fila té l'acció <strong>Revisa el lliurament</strong>. Dades de demostració.</figcaption>
</figure>

### 9.4 Revisió del lliurament

Des de la cua, seleccioneu **Revisa el lliurament** per obrir **Revisió del lliurament**. La pàgina mostra el títol del treball, la **Data límit de lliurament** amb l'estat de la matrícula, la **Versió del lliurament** i el seu estat (**Activa** o **Substituïda**), la puntuació calculada si ja existeix i els fitxers de la versió. Podeu descarregar la memòria i, si n'hi ha, el material complementari. El botó **Torna a la cua de revisió** us porta de nou a la llista.

La pàgina és de només lectura quan el lliurament està bloquejat després de l'aprovació, quan el termini ha passat o quan consulteu una versió anterior. En aquests casos veureu un avís com **El lliurament està bloquejat després de l'aprovació. Els registres de revisió són de només lectura.** o **Ha passat la data límit de lliurament; aquesta revisió és de només lectura.**

#### Comprovacions de plagi i format

El bloc **Comprovacions de plagi i format** té dues targetes obligatòries: **Declaració de plagi** i **Declaració de format**. Per a cada una:

1. Reviseu la versió activa i marqueu la confirmació afirmativa:
   - **Confirmo que la comprovació de plagi no ha trobat cap incidència.**
   - **Confirmo que la comprovació de format s'ha superat.**
2. Si cal, afegiu **Notes** (fins a 300 caràcters).
3. Seleccioneu **Desa la comprovació**.

No cal pujar cap fitxer, informe ni referència externa: la declaració registrada és l'única evidència. Les dues declaracions són obligatòries per aprovar. Si una versió es substitueix, calen declaracions noves per a la versió activa; les anteriors queden a l'historial de la versió substituïda. Quan una declaració ja consta, veureu la data de registre i el tipus de declaració (**Declaració normal** o **Declaració excepcional**).

<figure class="manual-figure manual-figure-wide">
  <img src="assets/teacher/approver-review-checks.png" alt="Bloc Comprovacions de plagi i format amb la declaració de plagi registrada i la declaració de format pendent." />
  <figcaption><strong>Figura 6.</strong> Bloc <strong>Comprovacions de plagi i format</strong>: cada declaració és obligatòria, admet notes de fins a 300 caràcters i es desa per separat. La declaració ja registrada mostra la data i el tipus de declaració. Dades de demostració.</figcaption>
</figure>

#### Avaluació de la rúbrica del director o tutor

El bloc **Avaluació de la rúbrica del director o tutor** mostra les dimensions de l'esquema d'avaluació actiu per al nivell de la titulació (grau o màster), amb la descripció i el pes de cada dimensió. Puntueu cada dimensió de 0,00 a 10,00 amb un màxim de dos decimals. L'aplicació valida les puntuacions mentre les introduïu i us indica els errors de format, rang o decimals.

- **Desa l'esborrany** guarda una avaluació parcial o completa en estat **Esborrany**. Podeu editar un esborrany fins a l'aprovació.
- **Envia l'avaluació** requereix totes les dimensions i deixa l'avaluació en estat **Completada**, amb la puntuació calculada.
- Si modifiqueu una avaluació ja completada i la deseu, torna a **Esborrany** fins que la torneu a enviar.
- L'avaluació és privada: no es mostra a l'estudiantat, al tribunal ni a la Gestió acadèmica, i no entra al dossier de defensa. En aprovar el lliurament es congela i es desa una instantània de la rúbrica, les puntuacions i la puntuació calculada.
- Si no hi ha cap esquema actiu per al nivell de la titulació, veureu **No hi ha cap rúbrica activa del director o tutor per a aquest nivell d'estudis.** Contacteu amb el superusuari; els esquemes d'avaluació els administra exclusivament el superusuari.
- Una versió substitutòria no hereta l'avaluació de l'anterior: cal una avaluació nova per a la versió activa.

#### Informe privat pel tribunal

El bloc **Informe privat pel tribunal** és opcional. Podeu escriure un text pla de fins a 2.500 caràcters amb context privat per al tribunal. Seleccioneu **Desa l'informe** per desar-lo o **Esborra l'informe** per retirar-lo mentre no estigui congelat.

L'informe només és visible per al tribunal actual després de l'aprovació i no es mostra mai a l'estudiantat ni a la Gestió acadèmica en les consultes operatives. En aprovar el lliurament, l'informe queda congelat i no es pot editar ni esborrar. Una versió nova comença sense informe privat; l'informe de la versió anterior queda a l'historial d'aquella versió.

#### Aprova per a la defensa

El bloc **Decisió d'aprovació** conté el botó **Aprova per a la defensa**. Per poder aprovar cal que les dues comprovacions siguin vàlides i que l'avaluació estigui **Completada**; l'informe privat és opcional. Si falta algun requisit, l'aplicació us ho indica amb un resum i no obre la confirmació.

En seleccionar **Aprova per a la defensa**, confirmeu l'acció al diàleg **Aprovar aquest lliurament per a la defensa?**. L'aprovació:

- bloqueja el lliurament i n'impedeix qualsevol versió nova;
- congela les comprovacions, l'avaluació i l'informe privat;
- deixa el treball **Autoritzat per a defensa**;
- posa el **Dossier de defensa** a disposició del tribunal actual;
- no es pot desfer.

No hi ha cap botó ni estat de «sol·licitar canvis» o de rebuig: si no aproveu, el lliurament continua pendent de revisió fins que l'estudiant pugui substituir la versió o fins que arribi la data límit. L'aprovació normal només és possible abans de la data límit; si el termini ja ha passat, la revisió és de només lectura.

### 9.5 Dates límit, recordatoris i caducitat

Cada convocatòria té una única **Data límit de lliurament** (a **Dades de referència**, **Termini de lliurament**). Aquesta data és el límit perquè l'estudiant pugui pujar el lliurament i perquè vosaltres pugueu aprovar-lo normalment. No hi ha un termini separat d'aprovació. L'aprovació normal ha de ser estrictament anterior a la data límit; en el mateix instant o després, l'aplicació la rebutja. Després del termini, la revisió és de només lectura i la via normal ja no és possible; l'aprovació excepcional correspon exclusivament al Vicedegà i es descriu al manual complementari de supervisió acadèmica.

Amb la configuració habitual, l'aplicació envia recordatoris per correu:

- a l'estudiant, 7 dies i 2 dies abans de la data límit de lliurament;
- al director o tutor actual, quan la versió activa porta 5 dies pendent de revisió o quan falten 2 dies per a la data límit.

No hi ha escalat automàtic dels recordatoris. Si el termini passa sense aprovació:

- la matrícula passa a **Caducat** i el treball deixa de ser planificable;
- qualsevol cita provisional o confirmada d'aquella convocatòria es cancel·la immediatament;
- el tribunal es conserva per a una convocatòria addicional, si n'hi ha;
- si la matrícula és de la convocatòria ordinària, l'estudiant queda elegible per a la convocatòria addicional;
- una matrícula de la convocatòria addicional que caduca no genera una nova elegibilitat;
- no podeu aprovar-lo després del termini per la via normal; l'aprovació excepcional correspon al Vicedegà.

### 9.6 Errors habituals de revisió

| Què veieu | Causa habitual | Què feu |
|---|---|---|
| No apareix cap lliurament a **Lliuraments per revisar**. | No sou director o tutor actual, el lliurament ja està aprovat o bloquejat, el termini ha passat o el treball encara no està **En revisió**. | Comproveu el rol i l'estat del treball; si el termini ha passat, no podeu aprovar-lo normalment. |
| No puc desar una comprovació. | No heu marcat la confirmació afirmativa, la versió ja no és activa, el termini ha passat o el lliurament està bloquejat. | Marqueu la confirmació, actualitzeu la pàgina i comproveu quin és el lliurament actiu. |
| No puc enviar l'avaluació. | Falta alguna dimensió, alguna puntuació és fora de 0,00–10,00 o té més de dos decimals, o no hi ha cap esquema actiu. | Completeu totes les dimensions i corregiu les puntuacions; si no hi ha esquema actiu, contacteu amb la Gestió acadèmica o el superusuari. |
| No puc aprovar el lliurament. | Falten les dues comprovacions o l'avaluació completada, el termini ha passat, el lliurament està bloquejat o la versió ja no és activa. | Reviseu el resum d'errors, actualitzeu la pàgina i repetiu la revisió sobre la versió activa. |
| La pàgina de revisió és de només lectura. | El lliurament està bloquejat després de l'aprovació o ha passat la data límit. | Consulteu l'historial; després del termini la revisió és de només lectura. |
| No puc editar l'informe privat. | L'informe està congelat perquè el lliurament ja s'ha aprovat. | No es pot modificar; consulteu el dossier de la versió aprovada. |
| El dossier encara no és disponible. | El lliurament encara no s'ha aprovat o no sou membre del tribunal actual. | Espereu l'aprovació o comproveu la vostra participació; una substitució pot retirar l'accés anterior. |

## 10. Agenda i participació en tribunals

> **Com funciona la defensa i la participació en tribunals.** La pàgina **La meva defensa** té dues pestanyes: **Agenda**, oberta per defecte, i **Participació en tribunals**. L'**Agenda** reuneix en una sola llista cronològica totes les defenses confirmades de les tasques TFE: aquelles en què formeu part del tribunal i aquelles dels estudiants amb qui teniu una relació vigent de direcció, codirecció o tutoria. Les defenses provisionals no són fermes i no hi apareixen; si també teniu perfil d'estudiant, la vostra pròpia defensa tampoc no hi apareix. L'**Agenda** inclou les defenses properes i les dels darrers 30 dies, separades en dos grups; les passades porten la marca **Passada** i un tractament atenuat. La pestanya **Participació en tribunals** continua sent el lloc on consulteu els tribunals actius, informeu una incidència, consulteu la disponibilitat aprovada i obriu el dossier de defensa.

Quan un treball està matriculat, la Gestió acadèmica assigna un tribunal de tres membres: **President**, **Primer vocal** i **Segon vocal**. La selecció té en compte la titulació, els àmbits de coneixement, la disponibilitat, la càrrega de participacions i la dedicació del professorat; els supervisors del treball no poden formar part del seu tribunal. Si us assignen un tribunal, la fila apareix a **Participació en tribunals** només mentre la participació és activa. La programació de la defensa és un procés separat: primer hi ha una cita provisional interna i, quan la Gestió acadèmica la confirma, la data, l'hora i l'aula esdevenen fermes i es mostren a la vostra agenda, a la taula de participació i a la de l'estudiant. Un cop el lliurament del treball està aprovat, el tribunal actual pot consultar el **Dossier de defensa**, encara que la defensa encara no estigui programada.

### 10.1 Agenda

Obriu **Agenda** al menú lateral o seleccioneu la pestanya **Agenda** de **La meva defensa**. La taula mostra:

- la data, l'hora d'inici i l'hora de final;
- el treball i l'estudiant;
- el vostre rol: **President**, **Primer vocal**, **Segon vocal**, **Director**, **Codirector** o **Tutor**;
- l'aula.

L'**Agenda** no inclou enllaços ni accions d'accés: és la vista cronològica de les defenses. Per obrir el detall del treball o el dossier de defensa, feu servir les accions de la pestanya **Participació en tribunals**.

Les defenses properes apareixen al grup **Properes**. Les defenses confirmades que ja han finalitzat i tenen la data dins dels darrers 30 dies apareixen al grup **Defenses passades · darrers 30 dies**, amb la marca **Passada** i un tractament visual atenuat. Les defenses anteriors a aquesta finestra no es mostren. Si una defensa confirmada es cancel·la o es reprograma, l'agenda s'actualitza en la propera actualització de la pàgina; les cites provisionals no hi apareixen.

El botó **Descarregar el calendari (.ics)** descarregla un fitxer iCalendar amb les mateixes defenses confirmades de l'agenda. La descàrrega requereix la vostra sessió autenticada; no hi ha cap subscripció automàtica, adreça de subscripció ni enllaç amb clau. El fitxer conté el títol del treball, el nom de l'estudiant, el vostre rol, l'aula, la data i l'hora, i un enllaç a l'aplicació. No conté resums, informes privats, avaluacions, adreces d'altres persones ni invitacions. Si importeu el fitxer al vostre calendari, el proveïdor del calendari rebrà aquestes dades estàndard de l'esdeveniment; l'aplicació continua sent la font de veritat.

Podeu tornar a descarregar el fitxer quan vulgueu: si l'agenda no ha canviat, el contingut és el mateix i no es dupliquen esdeveniments. Quan una defensa es reprograma o cancela, el fitxer conserva la identitat de l'esdeveniment i n'augmenta la revisió; els calendaris compatibles poden actualitzar o retirar l'entrada en tornar-lo a importar, però el comportament depèn del client. Les defenses cancel·lades es mantenen com a cancel·lació durant un període limitat dins de la finestra de l'agenda i després desapareixen de l'exportació. Si una substitució de tribunal us retira d'una defensa, l'esdeveniment desapareix de la vostra agenda i el fitxer següent ho reflecteix; el nou membre rep l'esdeveniment actiu.

Si obriu un treball o un dossier des de **Participació en tribunals**, el botó de tornada us retorna a aquella pestanya.

### 10.2 Els meus tribunals

Obriu **Agenda** i seleccioneu la pestanya **Participació en tribunals** per veure els tribunals en què participeu. La taula mostra:

- el treball i la modalitat;
- l'estudiant;
- el vostre rol: **President**, **Primer vocal** o **Segon vocal**;
- el tribunal (**Nomenat** i els noms curts dels altres dos membres, amb el nom complet en passar-hi el cursor);
- la defensa confirmada, amb data, hora i aula, o **Sense programar**;
- la incidència, si n'hi ha;
- les accions **Dossier** (icona) i l'enllaç per obrir el treball.

La columna **Tribunal** també mostra l'estat d'una substitució del tribunal quan no hi ha cap incidència.

La llista mostra les participacions actives en tribunals. A la columna **Defensa** només es mostren les cites confirmades: una cita provisional no és ferma i no s'hi mostra. Quan es confirmi, veureu la data, l'hora i l'aula; fins aleshores veureu **Sense programar**.

Si una substitució us retira del tribunal, la fila deixa de mostrar-se perquè ja no hi participeu activament; el canvi us arriba per correu i perds l'accés al dossier. Si el canvi afecta un altre membre, la fila mostra el tribunal actualitzat. Els tribunals de defenses ja passades no apareixen a la llista activa; si una defensa confirmada es cancel·la, la fila continua activa amb el tribunal i **Defensa** torna a mostrar **Sense programar**.

<figure class="manual-figure manual-figure-wide">
  <img src="assets/teacher/committee-service.png" alt="Participació en tribunals amb el treball, el rol, la defensa, la incidència i les accions Dossier i obrir el treball." />
  <figcaption><strong>Figura 7.</strong> Participació en tribunals: el treball, el rol, la defensa, la incidència i les accions <strong>Dossier</strong> i obrir el treball. La columna <strong>Incidència</strong> permet informar una incidència sobre la vostra pròpia participació mentre el període és obert. Dades de demostració.</figcaption>
</figure>

### 10.3 Dossier de defensa

Quan el lliurament del treball s'ha aprovat, el tribunal actual rep accés al **Dossier de defensa**. Podeu obrir-lo des de l'acció **Dossier** de la pestanya **Participació en tribunals**. La pàgina **Dossier de defensa** mostra:

- l'estudiant, la titulació, la convocatòria, el període i la data límit de lliurament;
- la **Versió aprovada** del lliurament;
- la **Memòria i material complementari** (Fitxers de la versió aprovada): la memòria i, si n'hi ha, el material complementari, amb descàrrega;
- l'**Informe privat del director o tutor** congelat, si existeix;
- el **Tribunal** amb els tres membres;
- el **Nomenament de defensa** amb data, hora, aula, estat i data de confirmació, o **No programat** si encara no s'ha programat.

El dossier no inclou les comprovacions de plagi i format, l'avaluació de la rúbrica del director o tutor, les versions substituïdes, els esborranys d'informe privat ni el motiu o la categoria d'una aprovació excepcional. Els accessos i les descàrregues del dossier queden registrats per a l'auditoria. L'accés és del tribunal actual: si una substitució canvia un membre, el membre sortint perd l'accés immediatament i el nou membre el rep.

<figure class="manual-figure manual-figure-wide">
  <img src="assets/teacher/dossier.png" alt="Pàgina Dossier de defensa amb les dades del treball, la versió aprovada, els fitxers, l'informe privat congelat, el tribunal actual i el nomenament de defensa." />
  <figcaption><strong>Figura 8.</strong> <strong>Dossier de defensa</strong>: la versió aprovada, els fitxers descarregables, l'informe privat congelat, el tribunal actual i el nomenament de defensa. Les comprovacions i l'avaluació del director o tutor no hi apareixen. Dades de demostració.</figcaption>
</figure>

Si el dossier encara no és disponible, veureu **El dossier de defensa encara no és disponible.** i l'explicació que estarà disponible per al tribunal actual i la supervisió acadèmica quan el lliurament s'hagi aprovat per a la defensa.

### 10.4 Informar incidència

> **Què és una incidència.** Una incidència és un avís puntual que no podreu participar en el tribunal o en la defensa que us han assignat (per exemple, una malaltia o un conflicte sobrevingut). No és una exclusió de disponibilitat: les exclusions es demanen abans de l'assignació i les gestiona la Gestió acadèmica. La incidència només pot afectar la vostra pròpia participació, es presenta per servei de tribunal i la decideix el Vicedegà. Si l'accepta, l'aplicació intenta executar la substitució immediatament; si no es pot completar, la Gestió acadèmica la reintenta o la rebutja.

Podeu informar una incidència sobre la vostra participació en un tribunal mentre el **període d'incidències** és obert.

1. Seleccioneu **Informar incidència** a la fila del tribunal.
2. Expliqueu què us impedeix participar-hi.
3. Seleccioneu **Informar incidència** per enviar-la.

Només podeu informar una incidència sobre la vostra pròpia participació. No podeu informar en nom d'una altra persona. Només podeu presentar una incidència per servei de tribunal: després d'enviar-la, la fila mostra l'estat i ja no ofereix una segona incidència.

Després d'enviar-la:

- la incidència queda **Oberta**;
- el Vicedegà la revisa;
- si l'accepta, l'aplicació intenta la substitució immediatament: si es completa, el tribunal s'actualitza i la incidència passa a **Resolta**; si no es pot completar de seguida, queda **Substitució pendent** i la Gestió acadèmica la reintenta o la rebutja;
- si la descarta, queda **Descartada** amb el motiu;
- si una substitució vinculada finalment es rebutja, la incidència també queda **Descartada** i rebeu l'avís.

No gestioneu la substitució des de la vostra pantalla. Rebeu les notificacions i consulteu l'estat. Si ja s'havia aprovat el lliurament, la substitució també actualitza l'accés al dossier.

### 10.5 Període d'incidències

> **Per què hi ha un termini.** El període d'incidències es fixa per convocatòria perquè la Gestió acadèmica tingui temps de substituir el membre i reprogramar la defensa abans que comenci el període de defensa. Fora d'aquest termini, l'aplicació no us deixa informar la incidència per la pantalla, però la Gestió acadèmica pot resoldre una situació greu de manera excepcional.

El **període d'incidències** es tanca a les 00:00 del dia que mostra la taula (hora de l'escola). Fora d'aquest termini, l'aplicació no us deixa informar la incidència.

Si teniu una incidència greu després del termini, contacteu immediatament amb la Gestió acadèmica. No espereu que la substitució es faci sola.

### 10.6 Disponibilitat

> **Com funciona la disponibilitat.** Les exclusions de disponibilitat són el filtre previ perquè no us assignin a un tribunal o a una defensa en un període en què no hi podeu participar. Les crea la Gestió acadèmica i poden afectar tot el període acadèmic (**Període complet**) o una convocatòria concreta. El factor de capacitat pot anar de 0,00 a 1,00: 0,00 exclou la participació; els valors intermedis redueixen la capacitat de càrrega. La nota privada només la veuen les persones que gestionen la disponibilitat i el propi professorat; no s'inclou al tribunal ni als diagnòstics.

A la pestanya **Participació en tribunals** també veieu les **Exclusions de disponibilitat aprovades**:

- àmbit: el període acadèmic complet (**Període complet**) o una convocatòria;
- motiu;
- capacitat;
- nota privada.

Només es mostren les exclusions aprovades vigents; les cancel·lades i les passades no hi apareixen. La nota privada només la veieu vosaltres i el personal que gestiona la disponibilitat; no es mostra als altres professors ni s'inclou al tribunal.

Les exclusions les crea la Gestió acadèmica. Si necessiteu una exclusió, contacteu-hi; no es crea des d'aquesta pantalla.

### 10.7 Canvis de defensa

> **Com funcionen els canvis.** Mentre una defensa és provisional, la Gestió acadèmica pot moure-la o cancel·lar-la sense que sigui ferma. Quan una defensa ja és confirmada, qualsevol reprogramació o cancel·lació és un canvi ferm que genera avís a l'estudiant, al tribunal i a la supervisió. Per això la data, l'hora i l'aula de la taula són sempre la referència bona; no us refieu d'un correu antic si la taula ja ha canviat.

Si una defensa confirmada es reprograma o es cancel·la, l'**Agenda**, la llista de participació i el dossier s'actualitzen i rebeu l'avís corresponent. Reviseu la data, l'hora i l'aula abans de la defensa. Si una substitució de tribunal us retira d'una defensa, l'esdeveniment desapareix de la vostra agenda i el fitxer `.ics` següent ho reflecteix. Si la matrícula caduca perquè el lliurament no es va aprovar a temps, la cita es cancel·la automàticament i el tribunal es conserva per a la convocatòria addicional; no cal que feu cap acció.

Si veieu un conflicte que no podeu resoldre, contacteu amb la Gestió acadèmica immediatament. Si no podeu assistir a la defensa, informeu-ne una incidència si el període és obert; no deixeu d'assistir-hi sense avisar.

### 10.8 Si no veieu el que espereu

| Què veieu | Causa habitual | Què feu |
|---|---|---|
| No apareix cap defensa a l'**Agenda**. | La defensa encara és provisional, és la vostra pròpia defensa com a estudiant o queda fora de la finestra de les properes i dels darrers 30 dies. | Comproveu que la defensa sigui confirmada i dins de la finestra; les properes i els darrers 30 dies són l'única llista de l'agenda. |
| Una defensa surt marcada com a **Passada**. | La defensa ja ha finalitzat i encara és dins dels darrers 30 dies. | És normal; la fila es manté atenuada amb la marca **Passada** fins que surt de la finestra. |
| El calendari importat no reflecteix un canvi. | El client no ha tornat a importar el fitxer o no aplica actualitzacions o cancel·lacions. | Torneu a descarregar i importar el `.ics`; l'Agenda de l'aplicació és sempre la referència bona. |
| No hi ha cap tribunal. | No teniu cap participació activa assignada. | És normal si encara no us han nomenat. |
| No apareix la defensa. | La defensa encara és provisional o no s'ha programat. | Consulteu-ho més endavant; només les defenses confirmades són fermes. |
| No apareix l'acció **Dossier** o el dossier no és disponible. | El lliurament encara no s'ha aprovat o no sou membre del tribunal actual. | Consulteu l'estat del lliurament i la vostra participació; si us han substituït, ja no hi teniu accés. |
| No puc informar una incidència. | El període és tancat, ja n'heu informat una o no sou membre actiu del tribunal. | Contacteu amb la Gestió acadèmica si el problema és greu. |
| La substitució està pendent. | La Gestió acadèmica està reintentant o resolent la substitució. | Espereu l'avís; no envieu una segona incidència. |
| La defensa ha canviat. | S'ha reprogramat o cancel·lat. | Reviseu la nova informació i, si cal, contacteu amb la Gestió acadèmica. |

## 11. Notificacions i correu

> **Com funcionen els avisos.** L'aplicació envia correu només a qui canvia d'estat o ha de fer una acció, i ho fa per persona: si algú té diversos rols, rep un sol avís per canvi. Qui fa l'acció no rep còpia del correu, perquè ja veu la confirmació a la pantalla. Els directors i tutors reben els avisos del treball; els codirectors i directors externs reben els de publicació i els que els afecten; els membres del tribunal reben els de la seva participació. Els avisos de seguretat i compte són l'excepció i sempre arriben al titular.

L'aplicació envia correu a l'adreça corporativa (o a l'adreça de la persona externa, si escau) quan hi ha un canvi rellevant per a una altra persona. Aquestes són les fites habituals:

| Fita | Qui rep l'avís |
|---|---|
| Publicació d'una oferta amb codirecció o direcció externa | Codirector o director extern, amb el títol, la direcció o tutoria i les titulacions ofertes |
| Sol·licitud d'oferta rebuda o retirada | Titular de l'oferta |
| Sol·licitud acceptada | Estudiant; els altres sol·licitants pendents reben que l'oferta s'ha assignat a un altre estudiant |
| Sol·licitud rebutjada | Estudiant |
| Decisió de confidencialitat | Titular de l'oferta |
| Estudiant rebutja el treball en esborrany | Titular i estudiants que havien quedat fora, que poden tornar a sol·licitar l'oferta |
| Estudiant accepta l'acord | Director o tutor: acord complet i inscripció pendent |
| Inscripció confirmada | Estudiant i director o tutor |
| Inscripció rebutjada | Estudiant, direcció i tutoria, codirecció, direcció externa i estudiants interessats; inclou el motiu i els detalls |
| Lliurament pujat o substituït | Director o tutor actual: **Lliurament pendent de revisió**, amb el títol, la convocatòria, la versió i la data límit; no inclou el contingut de les comprovacions, l'avaluació ni l'informe privat |
| Recordatori de revisió | Director o tutor actual: **Recordatori de revisió del lliurament** quan la versió activa porta 5 dies pendent de revisió o falten 2 dies per a la data límit |
| Recordatori de data límit | Estudiant: **Recordatori de data límit de lliurament** 7 dies i 2 dies abans del termini |
| Lliurament aprovat per a la defensa | Estudiant: **Lliurament aprovat per a la defensa**; també s'usa quan l'aprovació és excepcional |
| Dossier de defensa disponible | Membres del tribunal actual: **Dossier de defensa disponible**, quan el lliurament s'aprova o quan el tribunal es constitueix després de l'aprovació |
| Data límit de lliurament superada | Estudiant, director o tutor actual i tribunal actual: **Data límit de lliurament superada**; si hi havia una cita, inclou la cancel·lació. Cada persona en rep un sol avís consolidat |
| Defensa confirmada, reprogramada o cancel·lada | Estudiant, tribunal i supervisió |
| Canvi de tribunal per substitució completada | Membre substituït, nou tribunal i direcció o tutoria interna; si la cita és provisional, l'avís arriba en confirmar-se |
| Incidència descartada o substitució no completada | Professorat que va informar de la incidència |
| Oferta retornada a esborrany per inactivitat o titulació desactivada | Titular de l'oferta |

No hi ha avís quan deixeu un lliurament sense aprovar ni quan sol·liciteu canvis, perquè l'aplicació no té cap estat de «canvis sol·licitats» ni cap acció de rebuig. Els canvis es comuniquen privadament i l'estudiant pot pujar una versió nova mentre el termini sigui obert i el lliurament no estigui aprovat. Tampoc no hi ha recordatoris després del termini ni escalat automàtic.

El destinatari pot ser l'estudiant, la direcció, la supervisió o el tribunal, segons qui hagi fet l'acció. Normalment no rebreu correu per les vostres pròpies accions: la confirmació apareix a la pantalla. Els avisos de seguretat i compte, com l'activació o el restabliment de la contrasenya, sempre arriben al titular.

Si no rebeu un correu que espereu:

1. comproveu l'adreça corporativa i el correu brossa;
2. actualitzeu la pàgina per confirmar que l'acció s'ha completat;
3. no repetiu l'acció si ja consta com a feta;
4. contacteu amb la Gestió acadèmica si el problema continua.

No compartiu enllaços d'activació, contrasenyes ni codis de doble factor.

## 12. Situacions no estàndard

> **Com llegir aquesta taula.** La majoria de situacions no estàndard no són errors del sistema, sinó conseqüència de l'estat del registre, del rol o d'una altra persona que ha canviat una dada. Abans de repetir una acció, actualitzeu la pàgina i comproveu l'estat; les accions queden registrades a l'auditoria i no cal duplicar-les.

| Què veieu | Causa probable | Què feu |
|---|---|---|
| No puc publicar l'oferta. | L'oferta no és en **Esborrany** (per exemple, està en **Revisió de confidencialitat** o ja està assignada), falta el director extern o alguna titulació/base no és activa o no té crèdits TFE. | Reviseu l'estat i completeu el que falti; si és en revisió de confidencialitat, espereu la decisió del Vicedegà. |
| No puc editar l'oferta. | Només es poden editar els esborranys. | Si és publicada, retorneu-la a esborrany; si és en revisió de confidencialitat, espereu la decisió; si és assignada, contacteu amb la Gestió acadèmica. |
| No puc acceptar una sol·licitud. | La sol·licitud ja no és pendent, l'oferta no està publicada, l'estudiant o la titulació sol·licitada no és actiu o la pàgina és desactualitzada. | Actualitzeu i torneu-ho a provar; consulteu l'historial de l'oferta; contacteu amb la Gestió acadèmica si continua. |
| L'estudiant no accepta l'acord. | El treball està pendent de l'acceptació de l'estudiant. | Contacteu amb l'estudiant; no podeu forçar l'acceptació. |
| L'estudiant rebutja el treball. | El treball en esborrany s'elimina, la sol·licitud queda rebutjada i l'oferta torna a publicar-se. | Podeu rebre noves sol·licituds; reviseu l'historial de l'oferta. |
| La inscripció ha estat rebutjada. | La Secretaria acadèmica ha retornat el treball; l'oferta torna a publicar-se i la sol·licitud torna a estar pendent. | Llegiu el motiu i els detalls; decidiu de nou la sol·licitud o coordineu amb la Secretaria acadèmica. |
| La matrícula està pendent. | El treball està inscrit i falta la matrícula a la convocatòria. | L'estudiant ha de completar la matrícula oficial; la Secretaria o la Gestió acadèmica en registren la confirmació. No teniu cap acció. |
| No apareix cap lliurament a **Lliuraments per revisar**. | No sou director o tutor actual, el lliurament ja està aprovat o bloquejat, el termini ha passat o el treball encara no està **En revisió**. | Comproveu el rol i l'estat; si el termini ha passat, no podeu aprovar-lo normalment. |
| No puc desar les comprovacions o l'avaluació. | Falta la confirmació afirmativa, falta alguna dimensió, la puntuació no és vàlida, la versió ha canviat o el termini ha passat. | Completeu els camps, actualitzeu la pàgina i repetiu la revisió sobre la versió activa. |
| No hi ha cap rúbrica activa per al nivell de la titulació. | El superusuari no ha activat cap esquema d'avaluació per a aquell nivell. | Contacteu amb el superusuari; no podeu crear ni activar esquemes. |
| La revisió és de només lectura. | El lliurament està bloquejat després de l'aprovació o ha passat la data límit. | Consulteu l'historial; després del termini la revisió és de només lectura. |
| No puc aprovar perquè ha passat el termini. | L'aprovació normal ha de ser estrictament anterior a la data límit; la matrícula pot haver caducat. | No repetiu l'acció; l'aprovació excepcional correspon al Vicedegà. |
| L'informe privat no es pot editar. | Està congelat perquè la versió ja s'ha aprovat. | No es pot modificar; queda inclòs al dossier de la versió aprovada. |
| No veig el dossier. | El lliurament encara no s'ha aprovat o no sou membre del tribunal actual. | Espereu l'aprovació o comproveu la participació; una substitució us pot retirar l'accés. |
| No veig la defensa. | Encara no s'ha confirmat la cita o està provisional. | Consulteu-ho més endavant; només les cites confirmades són fermes. |
| No puc informar una incidència. | El període és tancat, ja n'heu informat o no sou membre actiu del tribunal. | Contacteu amb la Gestió acadèmica si el problema és greu. |
| La substitució està pendent. | La Gestió acadèmica està reintentant o resolent la substitució. | Espereu l'avís; no envieu una segona incidència. |
| L'oferta ha tornat a esborrany sola. | Inactivitat de l'oferta o desactivació d'una titulació. | Reviseu les dades i torneu a publicar-la si encara és vigent; consulteu l'avís. |
| No apareix l'acció d'acceptar o rebutjar. | No sou el titular de l'oferta o l'oferta no està publicada. | Comproveu el rol i l'estat; si sou codirector, la vista és de només lectura. |
| La pàgina diu que l'acció ha fallat per versió. | Una altra persona ha canviat el registre. | Actualitzeu la pàgina i torneu-ho a provar. |
| La sessió ha caducat. | Heu estat inactiu massa estona. | Torneu a entrar; no repetiu l'acció fins a confirmar l'estat. |
| No veig una oferta o un treball. | No en sou el director, tutor o codirector, ni membre del tribunal, o l'esteu mirant amb un compte diferent. | Reviseu el compte; contacteu amb la Gestió acadèmica si continua. |

### 12.1 A qui contacto

| Situació | Contacte |
|---|---|
| Inscripció, matrícula o expedient acadèmic | Secretaria acadèmica |
| Compte, rols, disponibilitat, substitucions, canvis de defensa o bloqueig de sol·licituds | Gestió acadèmica |
| Revisió, comprovacions, avaluació o aprovació del lliurament | Director o tutor actual; si no hi pot intervenir, Gestió acadèmica |
| Esquemes d'avaluació o rúbrica activa | Superusuari |
| Confidencialitat | Vicedegà, a través de la sol·licitud; dubtes administratius, Gestió acadèmica |
| Incidència en un tribunal | Primer per l'aplicació; si el termini és tancat o la substitució queda pendent, Gestió acadèmica |
| Problemes d'accés o errors tècnics | Suport tècnic de la Universitat |

## 13. Glossari i estats

### 13.1 Termes

| Terme | Significat |
|---|---|
| **TFE** | Treball de Fi d'Estudis. |
| **Titular de l'oferta** | Professorat que crea l'oferta (director o tutor) i que decideix les sol·licituds i edita l'oferta. |
| **Director o tutor actual (aprovador)** | En modalitat A, el director; en modalitat B, el tutor intern. És qui revisa el lliurament i l'aprova per a defensa. |
| **Oferta** | Proposta de treball que el professorat publica perquè l'estudiantat la sol·liciti. |
| **Sol·licitud** | Petició d'un estudiant per una oferta. |
| **Supervisió** | Conjunt de rols que acompanyen el treball: director o tutor, codirector i director extern. |
| **Convocatòria** | Període de defensa dins d'un període acadèmic; pot ser ordinària o addicional. |
| **Període acadèmic** | Divisió del curs acadèmic amb dates, matrícula i convocatòries de defensa. |
| **Elegibilitat** | Decisió oficial de la Secretaria acadèmica que permet matricular el treball en una convocatòria ordinària. |
| **Acord** | Acceptació de les condicions del treball per la direcció o tutoria i per l'estudiant. |
| **Inscripció** | Confirmació de la Secretaria acadèmica que el treball queda inscrit a l'expedient. |
| **Matrícula** | Registre oficial de l'estudiantat a una convocatòria de defensa. Un treball pot tenir una matrícula ordinària o tardana i, si escau, una d'addicional. |
| **Lliurament** | Conjunt de versions de la memòria i del material complementari presentades en una convocatòria. |
| **Versió del lliurament** | Cada pujada immutable del lliurament. La versió vigent és **Activa**; les anteriors queden **Substituïda**. |
| **Memòria** | Document PDF obligatori de cada versió del lliurament. |
| **Material complementari** | Fitxer opcional `.zip`, `.tar.gz` o `.tgz` que acompanya la memòria. |
| **Comprovació de plagi** | Declaració afirmativa del director o tutor actual que la comprovació de plagi no ha trobat cap incidència. |
| **Comprovació de format** | Declaració afirmativa del director o tutor actual que la comprovació de format s'ha superat. |
| **Avaluació del director o tutor** | Aplicació de la rúbrica del director o tutor a la versió activa del lliurament. És privada i es congela amb l'aprovació. |
| **Rúbrica** | Conjunt ponderat de dimensions d'avaluació. |
| **Esquema d'avaluació** | Definició versionada de les rúbriques, els pesos i els criteris d'avaluació. |
| **Informe privat pel tribunal** | Text opcional del director o tutor actual visible només per al tribunal actual després de l'aprovació; queda congelat amb la versió aprovada. |
| **Aprovació per a defensa** | Decisió que bloqueja el lliurament, congela la revisió i deixa el treball **Autoritzat per a defensa**. |
| **Aprovació excepcional** | Aprovació per a defensa reservada al Vicedegà quan el director o tutor no hi pot intervenir; es descriu al manual de supervisió acadèmica. |
| **Dossier de defensa** | Conjunt format per la versió aprovada, l'informe privat congelat i les dades de defensa disponibles per al tribunal actual. No inclou l'avaluació del director o tutor ni les comprovacions. |
| **Tribunal** | Conjunt de tres membres (president, primer vocal i segon vocal) que avaluen la defensa. |
| **Incidència** | Situació que impedeix a un membre del tribunal participar-hi. |
| **Substitució de tribunal** | Canvi d'un membre o del tribunal després d'una incidència o d'una decisió administrativa. |
| **Període d'incidències** | Termini fins al qual es pot informar una incidència. |
| **Confidencialitat** | Restricció d'accés al treball aprovada pel Vicedegà. |
| **Embargament** | Període durant el qual un treball confidencial no es pot fer públic. |
| **Agenda** | Llista cronològica de les defenses confirmades de les tasques TFE (tribunal i estudiants que superviseu), properes i dels darrers 30 dies. |
| **Passada** | Marca explícita d'una defensa confirmada que ja ha finalitzat i que es mostra atenuada dins dels darrers 30 dies. |
| **Exportació `.ics`** | Fitxer iCalendar autenticat amb les defenses confirmades de l'agenda, sense subscripció automàtica. |
| **Cita de defensa** | Defensa programada amb data, hora i aula; pot ser provisional o confirmada. |
| **Exclusió de disponibilitat** | Període aprovat pel qual no podeu ser assignat a un tribunal o a una defensa. |
| **Modalitat A** | Treball amb direcció interna i codirecció opcional. |
| **Modalitat B** | Treball amb tutor intern i director extern obligatori. |

Els estats de la **sol·licitud** i els estats del **treball** són dues coses diferents: una sol·licitud acceptada crea un treball, però el treball té el seu propi estat visible i els seus registres oficials. De la mateixa manera, **Inscrit** és un estat del registre acadèmic i **Pendent de matrícula** és l'estat visible del treball després de la inscripció: el treball ja consta a l'expedient, però encara no s'ha matriculat a la convocatòria.

### 13.2 Estats de l'oferta

| Estat | Significat |
|---|---|
| **Esborrany** | No visible; editable. |
| **Revisió de confidencialitat** | Pendent de la decisió del Vicedegà; no visible ni editable. |
| **Publicat** | Visible per als estudiants elegibles. |
| **Assignada** | S'ha assignat a un estudiant; el treball ja existeix. |

### 13.3 Estats de la sol·licitud

| Estat | Significat |
|---|---|
| **Pendent** | Espera la decisió de la direcció. |
| **Acceptat** | S'ha creat el treball. |
| **Rebutjat** | La direcció l'ha rebutjada o l'estudiant ha rebutjat el treball en esborrany. |
| **Cancel·lat** | L'estudiant ha retirat la sol·licitud o s'ha tancat perquè l'oferta s'ha assignat a un altre estudiant. En aquest darrer cas, la interfície la mostra com a **Tancada** amb el motiu **Oferta assignada a un altre estudiant**. |

### 13.4 Estats del treball

| Estat visible | Significat |
|---|---|
| **Acord de l'estudiant pendent** | La direcció ha acceptat; falta l'estudiant. |
| **Pendent d'inscripció** | L'acord és complet; la Secretaria ha de confirmar. |
| **Pendent de matrícula** | Inscrit; falta la matrícula. |
| **Pendent de lliurament** | Matriculat; falta pujar la memòria abans de la data límit. |
| **En revisió** | Hi ha una versió activa; el director o tutor actual ha de revisar i aprovar el lliurament abans del termini. |
| **Autoritzat per a defensa** | Lliurament aprovat; bloquejat i amb dossier disponible per al tribunal actual. Pot passar al tribunal i a la programació. |
| **Defensat** | La defensa s'ha fet. |
| **Tancat** | El treball ha acabat el circuit, s'ha cancel·lat o la matrícula ha caducat. |

### 13.5 Estats del lliurament i de la revisió

| Estat | Significat |
|---|---|
| **Obert per al lliurament** | Es poden pujar versions o substitucions abans de l'aprovació i del termini. |
| **Bloquejat després de l'aprovació** | El lliurament està aprovat i no admet més versions. |
| **Activa** | Versió vigent del lliurament. |
| **Substituïda** | Versió anterior conservada a l'historial. |
| **Completa** / **Incompleta** | Estat de les dues comprovacions obligatòries a la cua de revisió. |
| **No iniciada** / **Esborrany** / **Completada** / **Congelada** | Estat de l'avaluació de la rúbrica. **Congelada** és l'estat immutable després de l'aprovació. |
| **Present** / **Cap** | Si la versió té o no un informe privat. |
| **Caducat** | La matrícula ha arribat a la data límit sense aprovació; el treball no es pot planificar. |

### 13.6 Estats de la incidència i la substitució

| Estat | Significat |
|---|---|
| **Oberta** | La incidència espera la decisió del Vicedegà. |
| **Substitució pendent** | S'ha acceptat la incidència; la substitució no s'ha pogut completar de seguida i la Gestió acadèmica la reintenta o la rebutja. |
| **Resolta** | La substitució s'ha completat. |
| **Descartada** | El Vicedegà no ha acceptat la incidència, o la substitució vinculada s'ha rebutjat. |
| **Retirada** | Estat reservat; actualment no hi ha cap acció de retirada des de la pantalla del professorat. |

## 14. Checklist i preguntes freqüents

### 14.1 Abans de publicar una oferta

- [ ] El títol i el resum són correctes i no contenen dades confidencials.
- [ ] L'àmbit principal i el secundari són correctes.
- [ ] Les titulacions ofertes són les que voleu i compleixen els requisits.
- [ ] Si és modalitat A i hi ha codirector, la persona és correcta i existeix al directori.
- [ ] Si és modalitat B, el director extern és correcte.
- [ ] Heu decidit si necessiteu confidencialitat; si la necessiteu, el Vicedegà l'ha d'aprovar abans que l'oferta es publiqui.
- [ ] Heu revisat la vista prèvia del resum.

### 14.2 Abans d'acceptar una sol·licitud

- [ ] Podeu assumir la direcció del treball (o la tutoria en modalitat B).
- [ ] La modalitat i les condicions són les correctes.
- [ ] L'estudiant i la titulació sol·licitada són actius; si la pantalla bloqueja l'assignació, contacteu amb la Gestió acadèmica.
- [ ] Heu entès que l'acceptació registra la vostra part de l'acord automàticament.
- [ ] Heu entès que les altres sol·licituds es tancaran i els estudiants seran avisats.

### 14.3 Abans d'aprovar un lliurament

- [ ] Sou el director o tutor actual del treball.
- [ ] Heu revisat la versió activa i els fitxers correctes.
- [ ] Heu registrat les dues comprovacions de plagi i format per a la versió activa.
- [ ] Heu enviat l'avaluació de la rúbrica completa i la puntuació calculada és correcta.
- [ ] Heu revisat l'informe privat, si l'heu afegit.
- [ ] La data límit de lliurament encara no ha passat.
- [ ] Heu entès que l'aprovació bloqueja el lliurament i no es pot desfer.

### 14.4 Preguntes freqüents

**Puc canviar una oferta publicada?**  
No directament. Primer l'heu de retornar a esborrany. Això cancel·la les sol·licituds pendents i retira la confidencialitat aprovada.

**Puc canviar una oferta en revisió de confidencialitat?**<br>
No. L'oferta no es pot editar ni publicar fins que el Vicedegà decideixi. Si la rebutja, torna a esborrany; si l'aprova, es publica automàticament amb la confidencialitat.

**Puc acceptar més d'una sol·licitud per a la mateixa oferta?**  
No. En acceptar una sol·licitud, l'oferta queda assignada i les altres es tanquen.

**He de signar l'acord?**  
No. En acceptar la sol·licitud, la vostra part de l'acord queda registrada automàticament. L'estudiant ha d'acceptar la seva part.

**L'estudiant no accepta. Què faig?**  
Contacteu amb l'estudiant. No podeu forçar l'acceptació ni crear un treball nou per la vostra banda.

**L'estudiant pot tornar a sol·licitar una oferta?**<br>
Si ha retirat la sol·licitud o l'heu rebutjada, no pot tornar a sol·licitar la mateixa oferta. Si l'oferta es va assignar a un altre estudiant i després torna a publicar-se, els estudiants afectats poden tornar a sol·licitar-la.

**Per què no veig les sol·licituds d'una oferta on soc codirector?**<br>
Només el titular de l'oferta veu i decideix les sol·licituds. La vista del codirector és de només lectura.

**Qui confirma la inscripció i la matrícula?**  
La inscripció la confirma la Secretaria acadèmica. La matrícula la completa l'estudiant a l'expedient acadèmic oficial i la confirmació la registren la Secretaria acadèmica o la Gestió acadèmica.

**Qui pot revisar i aprovar el lliurament?**<br>
Només el director o tutor actual (director en modalitat A; tutor intern en modalitat B). El codirector intern el pot consultar i descarregar en mode de només lectura, però no revisar ni aprovar. En casos excepcionals, la decisió correspon al Vicedegà. La Secretaria i la Gestió acadèmica no el poden revisar ni aprovar.

**Puc tornar a pujar o substituir un lliurament després de l'aprovació?**<br>
No. L'aprovació bloqueja el lliurament i cap versió nova és possible. Tampoc no es pot aprovar ni substituir després de la data límit per la via normal.

**Què passa si no aprovo el lliurament abans de la data límit?**<br>
La matrícula caduca automàticament; les cites provisionals o confirmades d'aquella convocatòria es cancel·len i el tribunal es conserva per a la convocatòria addicional. Si la matrícula era de la convocatòria ordinària, l'estudiant queda elegible per a la convocatòria addicional. La via excepcional és competència del Vicedegà.

**Hi ha un botó per rebutjar el lliurament o demanar canvis?**<br>
No. L'aplicació no té cap estat ni acció de «sol·licitar canvis» ni de rebuig. Comuniqueu els canvis privadament; l'estudiant pot pujar una versió nova mentre el termini sigui obert i el lliurament no estigui aprovat. La versió nova requereix comprovacions i avaluació noves.

**L'estudiantat i el tribunal veuen la meva avaluació?**<br>
No. L'avaluació de la rúbrica és privada i no entra al dossier. El tribunal només veu l'informe privat congelat dins del dossier després de l'aprovació. L'estudiantat no veu ni l'avaluació ni l'informe privat.

**Què és el dossier de defensa?**<br>
És el conjunt de la versió aprovada, l'informe privat congelat i les dades de defensa disponibles. Només hi accedeix el tribunal actual després de l'aprovació; si una substitució canvia un membre, el membre sortint perd l'accés i el nou el rep.

**Puc afegir una exclusió de disponibilitat?**  
No des de la vostra pantalla. Contacteu amb la Gestió acadèmica.

**Puc informar una incidència després del termini?**<br>
No des de l'aplicació. Contacteu immediatament amb la Gestió acadèmica.

**On veig les meves defenses com a membre del tribunal i com a director o tutor?**<br>
A l'**Agenda** de **La meva defensa**. Hi apareixen totes les defenses confirmades de les tasques TFE en què formeu part del tribunal o en què teniu una relació vigent de direcció, codirecció o tutoria, amb les properes i les dels darrers 30 dies. Les defenses passades porten la marca **Passada**.

**Puc subscriure el calendari perquè s'actualitzi sol?**<br>
No. L'aplicació ofereix només la descàrrega autenticada **Descarregar el calendari (.ics)**, sense subscripció, adreça de subscripció ni enllaç amb clau. Heu de tornar a importar el fitxer quan vulgueu actualitzar el calendari; l'**Agenda** de l'aplicació és sempre la font de veritat.

**On veig les notificacions?**  
Al correu corporatiu. No hi ha cap safata de notificacions dins de l'aplicació.

## 15. Comentaris sobre aquest esborrany

Aquesta versió recull la revisió de contingut feta el 22 de desembre de 2026 i les actualitzacions del 24 i 25 de desembre de 2026, i incorpora el lliurament, la revisió i l'aprovació per a defensa, el dossier, la caducitat de les matrícules i l'agenda docent amb exportació `.ics`. Els comentaris més útils són:

- passos que no coincideixen amb la pantalla;
- situacions que falten o que no s'expliquen prou;
- terminologia que no és la que feu servir;
- casos en què el contacte o la responsabilitat no són clars.

Els comentaris es podran incorporar abans de traduir el manual a l'anglès i generar la versió final.
