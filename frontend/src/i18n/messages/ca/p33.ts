export const p33 = {
  "nav.evaluationSchemes": "Esquemes d'avaluació",
  "p33.schemes.kicker": "Política d'avaluació",
  "p33.schemes.title": "Esquemes d'avaluació",
  "p33.schemes.lede":
    "Esquemes versionats i rúbriques del director o tutor per als TFEs de grau i màster. Les versions actives i retirades són immutables.",
  "p33.schemes.createKicker": "Gestió de versions",
  "p33.schemes.createTitle": "Crea una versió esborrany",
  "p33.schemes.createLede":
    "Partiu d'un esquema existent o creeu un esborrany d'una dimensió per editar-lo.",
  "p33.schemes.level": "Nivell d'estudis",
  "p33.schemes.filterLevel": "Filtra per nivell",
  "p33.schemes.filterStatus": "Filtra per estat",
  "p33.schemes.allLevels": "Tots els nivells",
  "p33.schemes.LEVEL.UNDERGRADUATE": "Grau",
  "p33.schemes.LEVEL.MASTER": "Màster",
  "p33.schemes.source": "Copiar de l'esquema",
  "p33.schemes.sourceNone": "Nova rúbrica del director o tutor",
  "p33.schemes.create": "Crea l'esborrany",
  "p33.schemes.creating": "Creant…",
  "p33.schemes.created": "S'ha creat l'esquema d'avaluació esborrany.",
  "p33.schemes.createFailed":
    "No s'ha pogut crear l'esquema d'avaluació. Reviseu els camps i torneu-ho a provar.",
  "p33.schemes.listTitle": "Versions de l'esquema",
  "p33.schemes.noSchemes": "No hi ha esquemes d'avaluació amb aquests filtres.",
  "p33.schemes.version": "Versió",
  "p33.schemes.status": "Estat",
  "p33.schemes.STATUS.DRAFT": "Esborrany",
  "p33.schemes.STATUS.ACTIVE": "Actiu",
  "p33.schemes.STATUS.RETIRED": "Retirat",
  "p33.schemes.advisorRubric": "Rúbrica del director o tutor",
  "p33.schemes.dimensionCount": "{{count}} dimensions",
  "p33.schemes.activated": "Activat",
  "p33.schemes.retired": "Retirat",
  "p33.schemes.open": "Obre",
  "p33.schemes.openFor": "Obre la versió de l'esquema {{level}} v{{version}}",
  "p33.schemes.detailKicker": "Detall de l'esquema",
  "p33.schemes.detailTitle": "Esquema de {{level}} v{{version}}",
  "p33.schemes.readOnly": "Els esquemes actius i retirats són de només lectura.",
  "p33.schemes.rubricTitle": "Títol de la rúbrica",
  "p33.schemes.dimensionsTitle": "Dimensions de la rúbrica",
  "p33.schemes.dimensionTitle": "Títol de la dimensió {{number}}",
  "p33.schemes.fieldRequired": "Aquest camp és obligatori.",
  "p33.schemes.fieldTooLong": "Feu servir com a màxim {{max}} caràcters.",
  "p33.schemes.dimensionDescription": "Descripció",
  "p33.schemes.dimensionWeight": "Pes (%)",
  "p33.schemes.moveUp": "Mou la dimensió {{number}} amunt",
  "p33.schemes.moveUpTooltip": "Mou amunt",
  "p33.schemes.moveDown": "Mou la dimensió {{number}} avall",
  "p33.schemes.moveDownTooltip": "Mou avall",
  "p33.schemes.remove": "Elimina",
  "p33.schemes.addDimension": "Afegeix una dimensió",
  "p33.schemes.weightSum": "Els pesos sumen {{total}}%.",
  "p33.schemes.weightSumInvalid": "Els pesos han de sumar exactament 100%.",
  "p33.schemes.save": "Desa l'esborrany",
  "p33.schemes.saving": "Desant…",
  "p33.schemes.saved": "S'ha desat l'esborrany.",
  "p33.schemes.saveFailed":
    "No s'ha pogut desar aquest esquema d'avaluació. Reviseu els camps de la rúbrica i torneu-ho a provar.",
  "p33.schemes.stale":
    "Aquest esquema ha canviat des que el vau obrir. Actualitzeu i torneu-ho a provar.",
  "p33.schemes.activate": "Activa aquesta versió",
  "p33.schemes.activateTitle": "Activar aquest esquema d'avaluació?",
  "p33.schemes.activateDescription":
    "L'esquema actiu actual esdevé retirat i les avaluacions noves del director o tutor faran servir aquesta versió. Les avaluacions existents conserven l'esquema original.",
  "p33.schemes.activateConfirm": "Activa l'esquema",
  "p33.schemes.activatedNotice": "S'ha activat l'esquema d'avaluació.",
  "p33.schemes.activateFailed":
    "No s'ha pogut activar aquest esquema d'avaluació. Actualitzeu i torneu-ho a provar.",
  "p33.schemes.loadFailed": "No s'han pogut carregar els esquemes d'avaluació.",
  "problem.SUBMISSION_REVIEW_INCOMPLETE":
    "La revisió del lliurament encara no és completa. Comproveu les declaracions o les dimensions de la rúbrica.",
  "problem.EXCEPTIONAL_APPROVAL_NOT_ELIGIBLE":
    "Aquest intent no és elegible per a l'aprovació excepcional.",
  "problem.PRIVATE_NOTICE_EXISTS":
    "Ja existeix un esborrany d'informe privat; editeu-lo o reutilitzeu-lo en lloc de substituir-lo.",
  "problem.NO_ACTIVE_EVALUATION_SCHEME":
    "No hi ha cap esquema d'avaluació actiu per a aquest nivell d'estudis.",
  "problem.EVALUATION_SCHEME_NOT_EDITABLE":
    "Només es pot modificar un esquema d'avaluació esborrany.",
  "problem.EVALUATION_SCHEME_INCOMPLETE":
    "L'esquema d'avaluació és incomplet i no es pot activar.",
  "problem.SUBMISSION_VERSION_NOT_ACTIVE":
    "Aquesta versió del lliurament ja no és activa. Recarregueu la versió actual.",
  "problem.REVIEW_RECORD_ALREADY_EXISTS":
    "Ja existeix un registre de revisió vàlid i s'ha de reutilitzar.",
  "problem.SUBMISSION_LOCKED": "El lliurament està bloquejat després de l'aprovació.",
  "problem.SUBMISSION_DEADLINE_PASSED": "Ha passat el termini de lliurament.",
  "problem.APPROVAL_DEADLINE_PASSED":
    "L'aprovació normal només està disponible abans del termini de lliurament.",
  "problem.EXCEPTIONAL_APPROVAL_LATER_ATTEMPT_EXISTS":
    "Existeix un intent posterior; l'aprovació excepcional ha d'anar dirigida a aquell intent.",
} as const;
