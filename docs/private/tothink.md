% -*- markdown -*-

# Detalls i idees per rumiar



## Millores en la terminologia UI

- Àrees -> Àmbits
- Terme -> Període Acadèmic
- Finestra (de matrícula) -> Període
- Servei al tribunal -> 
- Incidència (referida a no poder anar a un tribunal) ->
- Execucions (de tribunals) ->
- 


## Estat global del procediment pels clerks

Els clerks necessiten tenir una visió de com està l'estat general del
procés, en certa forma saber 'per on passen'. Per exemple:

- Saber si tots els treballs matriculats en un quadrimestre tenen
  tribunal i si tots els tribunals tenen cita.
  
- Saber quants estudiants amb treball pactat no estan matriculats, o
  no estan inscrits.
  
En certa forma, com un estudiant sap on està a nivell procés del seu
treball, un clerk necessita saber on està a nivell execució del
procediment de cada quadrimestre.

La cosa és una mica complicada per que el sac d'estudiants no es
defineix per un quadrimestre fins que es matricula. Caldria pensar un
model raonable que donés prou feedback a un clerk. També hi ha l'acció
de 'programar un quadrimestre', sense la qual el quadrimestre no
existeix i la de 'tancar un quadrimestre', sense la qual el
quadrimestre no deixa d'existir.

## Moure tribunal de data

Garantir que no es pot moure a un slot passat (en el cas que es moguin
en darrera instància). Fer que en el picker no surtin slots antics.

## Counters a /committees estan a l'esquerra

## Garantir que la cascada de fonts es ok per Linux

Ara mateix carrega fonts privatius sobretot del mon Apple

## Les divisions en el rail necessiten ser pensades

Ara son creades tal com raja. Cal pensar amb cura com han de ser.

## Generacio slots

Ara es fixen dates i franjes i es generen slots per totes les aules
(llevat les excloses despres)? Mmm.. aixo posa per defecte totes les
aules a disposicio sempre. Potser cal partir d'un subconjunt d'aules a
cada convocatòria.

