"""Deterministic specifications and realistic synthetic content for the volume profile."""

from __future__ import annotations

import random
from dataclasses import dataclass
from datetime import date, time, timedelta
from itertools import product
from pathlib import Path
from zoneinfo import ZoneInfo

from backend.shared.domain import (
    ConfidentialityReason,
    ConfidentialityStatus,
    DefenceCallKind,
    DegreeKind,
    DegreeLevel,
    RecordStatus,
    ThesisModality,
    ThesisTopicStatus,
)

PASSWORD = "test-0000-ppp"
NAMESPACE = "vol"
MAX_SCALE = 4
DEFAULT_SEED = 20261217

BASE_TEACHERS = 60
BASE_THESIS_STUDENTS = 320
BASE_PRE_STUDENTS = 40
BASE_PEAK_THESES = 224
BASE_T1_THESES = 96
BASE_ADDITIONAL = 4
BASE_LATE = 4
BASE_OPEN_TOPICS = 140
BASE_DRAFT_TOPICS = 30
BASE_APPROVAL_TOPICS = 10
BASE_EXTERNAL_ADVISORS = 8
BASE_ISSUES = 14
BASE_REPLACEMENTS = 10


@dataclass(frozen=True)
class DegreeSpec:
    code: str
    name: str
    level: DegreeLevel
    kind: DegreeKind
    tfe_credits: int | None
    base_codes: tuple[str, ...] = ()
    short_name: str = ""


@dataclass(frozen=True)
class AreaSpec:
    code: str
    name: str
    description: str


@dataclass(frozen=True)
class RoomSpec:
    code: str
    name: str
    concurrent_defences: int
    status: RecordStatus = RecordStatus.ACTIVE


@dataclass(frozen=True)
class VolumeSpec:
    anchor: date
    seed: int = DEFAULT_SEED
    scale: int = 1

    def __post_init__(self) -> None:
        if self.scale < 1 or self.scale > MAX_SCALE:
            raise ValueError(f"scale must be between 1 and {MAX_SCALE}")

    # Reference counts
    @property
    def teachers(self) -> int:
        return BASE_TEACHERS * self.scale

    @property
    def thesis_students(self) -> int:
        return BASE_THESIS_STUDENTS * self.scale

    @property
    def pre_students(self) -> int:
        return BASE_PRE_STUDENTS * self.scale

    @property
    def students(self) -> int:
        return self.thesis_students + self.pre_students

    @property
    def external_advisors(self) -> int:
        return BASE_EXTERNAL_ADVISORS * self.scale

    @property
    def peak_theses(self) -> int:
        return BASE_PEAK_THESES * self.scale

    @property
    def t1_total(self) -> int:
        return BASE_T1_THESES * self.scale

    @property
    def additional_theses(self) -> int:
        return BASE_ADDITIONAL * self.scale

    @property
    def late_theses(self) -> int:
        return BASE_LATE * self.scale

    @property
    def t1_active(self) -> int:
        return self.t1_total - self.additional_theses

    @property
    def theses(self) -> int:
        return self.t1_total + self.peak_theses

    @property
    def representative_index(self) -> int:
        return self.additional_theses

    @property
    def open_topics(self) -> int:
        return BASE_OPEN_TOPICS * self.scale

    @property
    def draft_topics(self) -> int:
        return BASE_DRAFT_TOPICS * self.scale

    @property
    def approval_topics(self) -> int:
        return BASE_APPROVAL_TOPICS * self.scale

    @property
    def assigned_topics(self) -> int:
        return self.theses

    @property
    def topics(self) -> int:
        return self.assigned_topics + self.open_topics + self.draft_topics + self.approval_topics

    @property
    def pending_requests(self) -> int:
        return 32 * self.scale

    @property
    def rejected_requests(self) -> int:
        return 40 * self.scale

    @property
    def cancelled_assigned_requests(self) -> int:
        return 24 * self.scale

    @property
    def cancelled_withdrawn_requests(self) -> int:
        return 16 * self.scale

    @property
    def requests(self) -> int:
        return (
            self.assigned_topics
            + self.pending_requests
            + self.rejected_requests
            + self.cancelled_assigned_requests
            + self.cancelled_withdrawn_requests
        )

    @property
    def approved_assigned_confidential(self) -> int:
        return 8 * self.scale

    @property
    def approved_open_confidential(self) -> int:
        return 4 * self.scale

    @property
    def pending_confidential(self) -> int:
        return 10 * self.scale

    @property
    def rejected_confidential(self) -> int:
        return 4 * self.scale

    @property
    def withdrawn_confidential(self) -> int:
        return 2 * self.scale

    @property
    def issues(self) -> int:
        return BASE_ISSUES * self.scale

    @property
    def replacements(self) -> int:
        return BASE_REPLACEMENTS * self.scale

    @property
    def pending_replacements(self) -> int:
        return 6 * self.scale

    # Phase 3 submission/review/dossier/expiry sample dataset.
    @property
    def submission_review(self) -> int:
        return 30 * self.scale

    @property
    def submission_approved(self) -> int:
        return 8 * self.scale

    @property
    def submission_expired(self) -> int:
        return 4 * self.scale

    @property
    def submissions(self) -> int:
        return self.submission_review + self.submission_approved + self.submission_expired

    @property
    def superseded_versions(self) -> int:
        return 10 * self.scale

    @property
    def submission_versions(self) -> int:
        return self.submissions + self.superseded_versions

    @property
    def auxiliary_files(self) -> int:
        return 10 * self.scale

    @property
    def file_objects(self) -> int:
        return self.submission_versions + self.auxiliary_files

    @property
    def approved_checks(self) -> int:
        return 16 * self.scale

    @property
    def approved_evaluations(self) -> int:
        return 8 * self.scale

    @property
    def private_notices(self) -> int:
        return 4 * self.scale

    @property
    def active_access_grants(self) -> int:
        return 24 * self.scale

    @property
    def active_appointments(self) -> int:
        return self.theses - self.submission_expired

    @property
    def cancelled_appointments(self) -> int:
        return self.additional_theses + self.submission_expired

    @property
    def rejected_replacements(self) -> int:
        return 4 * self.scale

    # Calendar derived from the anchor's academic year (September-August).
    @property
    def start_year(self) -> int:
        return self.anchor.year if self.anchor.month >= 9 else self.anchor.year - 1

    @property
    def year_code(self) -> str:
        return f"{self.start_year}-{self.start_year + 1}"

    @property
    def year_name(self) -> str:
        return f"{self.start_year}–{self.start_year + 1}"

    @property
    def year_start(self) -> date:
        return date(self.start_year, 9, 1)

    @property
    def year_end(self) -> date:
        return date(self.start_year + 1, 8, 31)

    @property
    def t1_start(self) -> date:
        return date(self.start_year, 9, 1)

    @property
    def t1_end(self) -> date:
        return date(self.start_year + 1, 1, 31)

    @property
    def t2_start(self) -> date:
        return date(self.start_year + 1, 2, 1)

    @property
    def t2_end(self) -> date:
        return date(self.start_year + 1, 6, 30)

    @property
    def t1_call_defence_start(self) -> date:
        return date(self.start_year + 1, 1, 11)

    @property
    def t1_call_defence_end(self) -> date:
        return date(self.start_year + 1, 1, 25)

    @property
    def t2_call_defence_start(self) -> date:
        return date(self.start_year + 1, 5, 10)

    @property
    def t2_call_defence_end(self) -> date:
        return date(self.start_year + 1, 6, 10)

    @property
    def t2_additional_defence_start(self) -> date:
        return date(self.start_year + 1, 6, 15)

    @property
    def t2_additional_defence_end(self) -> date:
        return date(self.start_year + 1, 6, 25)

    @property
    def timezone(self) -> ZoneInfo:
        return ZoneInfo("Europe/Andorra")


DEGREES: tuple[DegreeSpec, ...] = (
    DegreeSpec(
        "GINF",
        "Grau en Enginyeria Informàtica",
        DegreeLevel.UNDERGRADUATE,
        DegreeKind.SINGLE,
        18,
        short_name="GINF",
    ),
    DegreeSpec(
        "GTIC",
        "Grau en Tecnologies de la Informació i la Comunicació",
        DegreeLevel.UNDERGRADUATE,
        DegreeKind.SINGLE,
        20,
        short_name="GTIC",
    ),
    DegreeSpec(
        "DDST",
        "Doble Grau en Enginyeria Informàtica i Tecnologies de la Informació",
        DegreeLevel.UNDERGRADUATE,
        DegreeKind.DOUBLE,
        None,
        ("GINF", "GTIC"),
        short_name="DDST",
    ),
    DegreeSpec(
        "MINF",
        "Màster en Enginyeria Informàtica",
        DegreeLevel.MASTER,
        DegreeKind.SINGLE,
        24,
        short_name="MINF",
    ),
)

AREAS: tuple[AreaSpec, ...] = (
    AreaSpec("CS", "Ciències de la Computació", "Algorismes, sistemes i teoria de la computació."),
    AreaSpec(
        "SE", "Enginyeria del Programari", "Construcció, arquitectura i qualitat del programari."
    ),
    AreaSpec("DS", "Ciència de Dades", "Gestió de dades, analítica i aprenentatge automàtic."),
    AreaSpec(
        "IA", "Intel·ligència Artificial", "Aprenentatge, raonament i sistemes intel·ligents."
    ),
    AreaSpec("XS", "Sistemes i Xarxes", "Sistemes distribuïts, xarxes i infraestructura."),
    AreaSpec("CSG", "Ciberseguretat", "Seguretat de sistemes, xarxes i aplicacions."),
    AreaSpec(
        "IHC",
        "Interacció Persona-Computadora",
        "Interfícies, accessibilitat i experiència d'usuari.",
    ),
    AreaSpec("ROB", "Robòtica", "Percepció, control i sistemes autònoms."),
)

ROOMS: tuple[RoomSpec, ...] = (
    RoomSpec("AULA-A", "Aula A · Sala de defenses", 1),
    RoomSpec("AULA-B", "Aula B · Sala de defenses", 1),
    RoomSpec("AULA-C", "Aula C · Sala doble", 2),
    RoomSpec("AULA-D", "Aula D · Sala de graus", 1),
    RoomSpec("AULA-E", "Aula E · Sala doble", 2),
    RoomSpec("AULA-F", "Aula F · Seminari", 1),
    RoomSpec("AULA-G", "Aula G · Manteniment", 1, RecordStatus.DISABLED),
)

CALL_CODES = {
    "t1": "T1-ORD",
    "t2": "T2-ORD",
    "additional": "T2-ADD",
}

# Called "first term" and "second term" in the UI; codes are user-visible.
TERM_CODES = ("T1", "T2")

FIRST_NAMES: tuple[str, ...] = (
    "Núria",
    "Jordi",
    "Laia",
    "Oriol",
    "Berta",
    "Marc",
    "Aina",
    "Pau",
    "Clara",
    "Sergi",
    "Mireia",
    "Arnau",
    "Helena",
    "Guillem",
    "Marta",
    "Roger",
    "Emma",
    "Nil",
    "Jana",
    "Adrià",
    "Laura",
    "Xavier",
    "Elena",
    "Albert",
    "Sofia",
    "Víctor",
    "Carla",
    "Ivan",
    "Noa",
    "Hugo",
    "Rita",
    "Joan",
    "Clàudia",
    "Pol",
    "Maria",
    "Gerard",
    "Irene",
    "Quim",
    "Judith",
    "Ot",
    "Ireneu",
    "Marina",
    "Toni",
    "Alba",
    "Ferran",
    "Lídia",
    "Ramon",
    "Ariadna",
)

LAST_NAMES: tuple[str, ...] = (
    "Puig",
    "Serra",
    "Vidal",
    "Roca",
    "Bosch",
    "Ferrer",
    "Soler",
    "Casals",
    "Ribas",
    "Pujol",
    "Gómez",
    "Martínez",
    "García",
    "López",
    "Sánchez",
    "Pérez",
    "Fernández",
    "Torres",
    "Ruiz",
    "Navarro",
    "Morell",
    "Sitges",
    "Font",
    "Costa",
    "Pla",
    "Vila",
    "Sala",
    "Mestre",
    "Batlle",
    "Camps",
    "Roig",
    "Mir",
    "Prat",
    "Garriga",
    "Oliver",
    "Palau",
    "Rovira",
    "Esteve",
    "Duran",
    "Grau",
    "Vilar",
    "Solà",
    "Carbó",
    "Saura",
    "Cerdà",
    "Fàbrega",
    "Amat",
    "Boada",
    "Santaló",
    "Montaner",
)

ORGANISATIONS: tuple[str, ...] = (
    "Andorra Telecom",
    "Aigües del Pirineu",
    "Hospital Nostra Senyora de Meritxell",
    "Fundació Crèdit Andorrà",
    "Mobilitat Verda SCCL",
    "Electra Nord",
    "Biblioteques Nacionals",
    "Indústries Cerdanya",
    "Observatori de la Neu",
    "Fintech Pirinenc",
    "Centre de Recerca Ambiental",
    "Ràdio i Televisió d'Andorra",
    "Transports Públics Interurbans",
    "Clínica Dental Vallnord",
    "Associació de Municipis",
    "Cooperativa Agrària del Segre",
)

SUBJECTS: tuple[str, ...] = (
    "Sistemes de monitoratge intel·ligent",
    "Plataformes de dades en temps real",
    "Models predictius per a la mobilitat urbana",
    "Arquitectures de microserveis resilients",
    "Xarxes definides per programari",
    "Eines de ciberseguretat defensiva",
    "Interfícies conversacionals accessibles",
    "Sistemes de robòtica col·laborativa",
    "Algorismes de planificació de recursos",
    "Tècniques de visió per computador",
    "Aplicacions de traçabilitat distribuïda",
    "Sistemes recomanadors personalitzats",
    "Processament del llenguatge natural en català",
    "Plataformes d'aprenentatge federat",
    "Bessons digitals per a la indústria",
    "Sensors de baix consum i xarxes IoT",
    "Optimització combinatòria en logística",
    "Simulació de sistemes físics en temps real",
    "Anàlisi de fluxos de dades massives",
    "Arquitectures de núvol híbrid",
    "Models de llenguatge per a la docència",
    "Sistemes de detecció d'anomalies",
    "Automatització de proves de programari",
    "Plataformes de governança de dades",
    "Xarxes neuronals eficients en dispositius",
    "Interfícies de realitat augmentada",
    "Sistemes de seguretat per a aplicacions mòbils",
    "Optimització d'algorismes d'encaminament",
    "Eines de desplegament continu",
    "Anàlisi de vulnerabilitats en serveis web",
    "Sistemes de gestió d'identitats digitals",
    "Plataformes de comerç electrònic sostenible",
    "Models de predicció de demanda energètica",
    "Sistemes de suport a la decisió clínica",
    "Tècniques de compressió de dades",
    "Arquitectures orientades a esdeveniments",
    "Sistemes de monitoratge ambiental",
    "Plataformes de participació ciutadana",
    "Algorismes d'assignació justa de recursos",
    "Eines de visualització interactiva de dades",
    "Xarxes de sensors per a l'agricultura",
    "Sistemes de transport intel·ligent",
    "Models estadístics per a l'avaluació educativa",
    "Plataformes de formació en línia adaptativa",
    "Sistemes de recomanació en entorns universitaris",
    "Tècniques de mineria de processos",
    "Arquitectures de dades obertes",
    "Eines de seguretat per a la cadena de subministrament",
    "Sistemes de robòtica mòbil autònoma",
    "Models de detecció d'incendis forestals",
    "Plataformes de telemedicina",
    "Sistemes de verificació de programari",
    "Algorismes de cerca i recuperació d'informació",
    "Xarxes de comunicació segura",
    "Eines de gestió de la configuració",
    "Sistemes de simulació per a la formació",
    "Plataformes de ciència ciutadana",
    "Models de sentiment en xarxes socials",
    "Tècniques de seguretat en contenidors",
    "Arquitectures de sistemes encastats",
    "Sensors intel·ligents per a la llar",
    "Sistemes de planificació de viatges",
    "Eines d'anàlisi de codi obert",
    "Plataformes de gestió documental",
    "Models de generació de contingut assistit",
    "Sistemes de control de qualitat industrial",
    "Tècniques de recuperació de dades",
    "Xarxes de col·laboració entre agents",
    "Arquitectures de sistemes distribuïts",
    "Eines de privacitat diferencial",
    "Sistemes de gestió del coneixement",
    "Serveis digitals per a la ciutadania",
)

CONTEXTS: tuple[str, ...] = (
    "per a la gestió d'aigua",
    "per a hospitals universitaris",
    "en entorns de fabricació flexible",
    "per a la transició energètica",
    "en plataformes financeres",
    "per a la mobilitat urbana",
    "en biblioteques públiques",
    "per a l'administració pública",
    "en entorns educatius",
    "per a petites i mitjanes empreses",
    "en la indústria agroalimentària",
    "per a la gestió del patrimoni cultural",
    "en xarxes de transport públic",
    "per a la salut pública",
    "en entorns industrials",
    "per a la sostenibilitat ambiental",
    "en serveis de proximitat",
    "per a la investigació científica",
    "en entorns rurals",
    "per a la seguretat ciutadana",
    "en plataformes educatives",
    "per a la gestió de residus",
    "en mercats energètics",
    "per a l'accessibilitat digital",
    "en processos de fabricació",
    "per a la conservació de la biodiversitat",
    "en sistemes de salut mental",
    "per a la logística de proximitat",
    "en espais comercials",
    "per a la gestió de crisi",
    "en organitzacions esportives",
    "per a la cooperació internacional",
    "en projectes europeus",
    "per a la docència universitària",
    "en laboratoris de recerca",
    "per a la indústria del videojoc",
    "en mitjans de comunicació",
    "per a l'orientació professional",
    "en entorns marítims",
    "per a la gestió forestal",
    "en el sector turístic",
    "per a la inclusió social",
    "en biblioteques digitals",
    "per a la seguretat alimentària",
    "en laboratoris farmacèutics",
    "per a la gestió de projectes",
    "en serveis d'emergència",
    "per a l'optimització de recursos",
)

METHODS: tuple[str, ...] = (
    "aprenentatge automàtic supervisat",
    "models probabilístics i inferència bayesiana",
    "optimització combinatòria i programació lineal",
    "arquitectures orientades a esdeveniments",
    "proves de concepte amb dades obertes",
    "simulació discreta i validació experimental",
    "anàlisi qualitativa i avaluació amb usuaris",
    "processament distribuït de fluxos de dades",
    "tècniques de seguretat per disseny",
    "prototipatge iteratiu amb mètriques quantitatives",
)

CONFIDENTIALITY_REASONS: tuple[ConfidentialityReason, ...] = (
    ConfidentialityReason.NON_ANONYMIZABLE_PERSONAL_DATA,
    ConfidentialityReason.CONFIDENTIAL_INDUSTRY_CONTRACT,
    ConfidentialityReason.INVENTION_OR_PATENT,
)

CONFIDENTIALITY_JUSTIFICATIONS: tuple[str, ...] = (
    "El treball utilitza dades clíniques no anonimitzables d'un conveni de recerca.",
    (
        "El projecte inclou resultats protegits per un contracte industrial "
        "amb clàusula de confidencialitat."
    ),
    (
        "La recerca deriva d'una sol·licitud de patent en tramitació "
        "i requereix un període d'embargament."
    ),
    "Les dades provenen d'un servei públic amb informació personal sensible i accés restringit.",
)

ISSUE_REASONS: tuple[str, ...] = (
    "Impediment sobrevingut per una comissió clínica durant la setmana de defensa.",
    "Conflicte d'agenda sobrevingut amb una conferència internacional ja compromesa.",
    "Motiu de salut familiar que afecta la disponibilitat en les dates de defensa.",
    "Canvi de residència temporal que impedeix l'assistència presencial al tribunal.",
)

REPLACEMENT_REASONS: tuple[str, ...] = (
    "Substitució per indisponibilitat sobrevinguda del membre del tribunal.",
    "Reassignació per conflicte d'agenda degudament justificat.",
    "Substitució sol·licitada per motius de salut del membre titular.",
    "Canvi de disponibilitat comunicat després del tancament del calendari.",
)

REQUEST_REJECTION_REASONS: tuple[str, ...] = (
    "El tema ja estava assignat a un altre expedient.",
    "La sol·licitud no s'ajustava als requisits de l'oferta.",
    "El professor va proposar un altre tema més adequat.",
    "La sol·licitud es va retirar abans de la revisió.",
)

_ABSTRACT_TEMPLATES: tuple[str, ...] = (
    (
        "Aquest treball analitza {title_lower} i proposa una solució orientada a {context}. "
        "La metodologia combina {method} amb una validació progressiva sobre dades reals. "
        "El resultat esperat és un prototip reproduïble i una avaluació quantitativa dels "
        "beneficis i de les limitacions en un entorn docent i professional."
    ),
    (
        "El projecte estudia els reptes de {title_lower} en el context de {context}. "
        "Es dissenyarà una arquitectura modular basada en {method}, amb especial atenció a "
        "la seguretat, la sostenibilitat i l'accessibilitat. La memòria inclourà una anàlisi "
        "comparativa i les recomanacions per a un desplegament gradual."
    ),
    (
        "La recerca aborda {title_lower} per donar resposta a necessitats detectades {context}. "
        "S'utilitzaran {method} i un conjunt de casos d'estudi representatius per construir "
        "una proposta tècnica verificable. L'avaluació es farà amb indicadors de rendiment, "
        "qualitat de dades i experiència dels usuaris finals."
    ),
    (
        "Aquesta proposta se centra en {title_lower}, amb aplicació directa {context}. "
        "El treball desenvoluparà un model conceptual, un prototip i un pla de proves que "
        "combina {method} amb la revisió d'estàndards actuals. Es documentaran també els "
        "riscos, les alternatives descartades i el cost estimat de manteniment."
    ),
    (
        "El treball explora com {title_lower} pot transformar els processos actuals {context}. "
        "Es partirà d'una revisió bibliogràfica i d'entrevistes breus amb persones expertes, "
        "i es construirà una solució experimental amb {method}. Els resultats es presentaran "
        "de manera visual per facilitar la transferència a altres contextos similars."
    ),
)

# Fixed shuffled pools keep deterministic content independent of the chosen scale.
_NAME_PAIRS = list(product(FIRST_NAMES, LAST_NAMES))
random.Random(DEFAULT_SEED).shuffle(_NAME_PAIRS)
_TITLE_PAIRS = list(product(SUBJECTS, CONTEXTS))
random.Random(DEFAULT_SEED + 1).shuffle(_TITLE_PAIRS)

TEACHER_NAME_OFFSET = 0
STUDENT_NAME_OFFSET = 300
EXTERNAL_NAME_OFFSET = 1800


def person_name(offset: int) -> tuple[str, str]:
    first, last = _NAME_PAIRS[offset % len(_NAME_PAIRS)]
    return first, last


def topic_content(index: int) -> tuple[str, str]:
    subject, context = _TITLE_PAIRS[index % len(_TITLE_PAIRS)]
    title = f"{subject} {context}"
    area = AREAS[index % len(AREAS)]
    template = _ABSTRACT_TEMPLATES[index % len(_ABSTRACT_TEMPLATES)]
    abstract = template.format(
        title_lower=title[0].lower() + title[1:],
        context=context,
        method=METHODS[(index * 3) % len(METHODS)],
    )
    if index % 5 == 0:
        abstract += f" El treball s'emmarca dins l'àmbit de {area.name.lower()}."
    return title, abstract


def degree_for_index(index: int) -> DegreeSpec:
    pattern = ("GINF", "GTIC", "GINF", "MINF", "GTIC", "GINF", "GTIC", "DDST", "GINF", "MINF")
    code = pattern[index % len(pattern)]
    return next(degree for degree in DEGREES if degree.code == code)


def modality_for_index(index: int) -> ThesisModality:
    return ThesisModality.B if index % 37 == 5 else ThesisModality.A


def offered_degrees(primary: DegreeSpec) -> tuple[str, ...]:
    if primary.code == "GINF":
        return ("GINF", "DDST")
    if primary.code == "GTIC":
        return ("GTIC", "DDST")
    if primary.code == "DDST":
        return ("DDST", "GINF", "GTIC")
    return ("MINF",)


def teacher_shape(index: int, total: int) -> tuple[tuple[int, ...], tuple[str, ...], bool, str]:
    """Return areas, degree codes, full-time flag, and availability factor."""

    main_area = index % len(AREAS)
    areas = [main_area]
    if index % 3 == 0:
        areas.append((main_area + 3) % len(AREAS))
    degrees = ["GINF", "MINF"] if index % 2 == 0 else ["GTIC"]
    if index % 2 == 1 and index % 5 == 0:
        degrees.append("MINF")
    vice_index = total - 2
    coordinator_index = total - 1
    block = index % BASE_TEACHERS
    full_time = not (block in (3, 41) or index in (vice_index, coordinator_index))
    if block in (7, 55):
        factor = "0"
    elif block in (12, 24, 36, 48):
        factor = "0.5"
    else:
        factor = "1"
    return tuple(areas), tuple(degrees), full_time, factor


def teacher_availability_call(index: int) -> str | None:
    """Return 'term', 'call', or None for the availability snapshot."""

    block = index % BASE_TEACHERS
    if block in (7, 55):
        return "call"
    if block in (12, 24, 36, 48):
        return "term"
    return None


def call_windows(spec: VolumeSpec) -> dict[str, dict[str, object]]:
    tz = spec.timezone
    sy = spec.start_year

    def at(day: date, hour: int, minute: int) -> object:
        from datetime import datetime

        return datetime.combine(day, time(hour, minute), tzinfo=tz)

    return {
        "t1": {
            "code": CALL_CODES["t1"],
            "name": "Primera convocatòria ordinària",
            "kind": DefenceCallKind.ORDINARY,
            "term": "T1",
            "submission_deadline": at(date(sy, 10, 31), 23, 59),
            "enrolment_opens_at": at(spec.t1_start, 8, 0),
            "enrolment_closes_at": at(date(sy, 9, 30), 23, 59),
            "defence_starts_on": spec.t1_call_defence_start,
            "defence_ends_on": spec.t1_call_defence_end,
            "consecutive_service_limit": 3,
            "max_simultaneous_defences": 2,
            "solver_time_limit_seconds": 180,
            "issue_cutoff_weeks": 2,
        },
        "t2": {
            "code": CALL_CODES["t2"],
            "name": "Segona convocatòria ordinària",
            "kind": DefenceCallKind.ORDINARY,
            "term": "T2",
            "submission_deadline": at(date(sy + 1, 4, 15), 23, 59),
            "enrolment_opens_at": at(spec.t2_start, 8, 0),
            "enrolment_closes_at": at(date(sy + 1, 2, 28), 23, 59),
            "defence_starts_on": spec.t2_call_defence_start,
            "defence_ends_on": spec.t2_call_defence_end,
            "consecutive_service_limit": 3,
            "max_simultaneous_defences": 2,
            "solver_time_limit_seconds": 240,
            "issue_cutoff_weeks": 2,
        },
        "additional": {
            "code": CALL_CODES["additional"],
            "name": "Convocatòria addicional",
            "kind": DefenceCallKind.ADDITIONAL,
            "term": "T2",
            "submission_deadline": at(date(sy + 1, 5, 31), 23, 59),
            "enrolment_opens_at": at(date(sy + 1, 5, 10), 8, 0),
            "enrolment_closes_at": at(date(sy + 1, 5, 30), 23, 59),
            "defence_starts_on": spec.t2_additional_defence_start,
            "defence_ends_on": spec.t2_additional_defence_end,
            "consecutive_service_limit": 3,
            "max_simultaneous_defences": 2,
            "solver_time_limit_seconds": 90,
            "issue_cutoff_weeks": 2,
        },
    }


def manifest_relative_path() -> Path:
    return Path("volume") / "volume-manifest.json"


def call_slot_size_minutes(spec: VolumeSpec) -> int:
    return 60 // spec.scale


def call_slots_per_day(spec: VolumeSpec) -> int:
    return 9 * spec.scale


def call_slot_count(spec: VolumeSpec, key: str) -> int:
    call = call_windows(spec)[key]
    start = call["defence_starts_on"]
    end = call["defence_ends_on"]
    assert isinstance(start, date) and isinstance(end, date)
    return ((end - start).days + 1) * call_slots_per_day(spec)


def representative_topic_title(spec: VolumeSpec) -> str:
    return topic_content(spec.representative_index)[0]


def confidentiality_status_values() -> tuple[ConfidentialityStatus, ...]:
    return (
        ConfidentialityStatus.APPROVED,
        ConfidentialityStatus.PENDING,
        ConfidentialityStatus.REJECTED,
        ConfidentialityStatus.WITHDRAWN,
    )


def topic_status_values() -> tuple[ThesisTopicStatus, ...]:
    return tuple(ThesisTopicStatus)


def anchor_today(timezone_name: str = "Europe/Andorra") -> date:
    from datetime import datetime

    return datetime.now(ZoneInfo(timezone_name)).date()


def volume_year_span(spec: VolumeSpec) -> tuple[date, date]:
    return spec.year_start, spec.year_end


def relative_date(spec: VolumeSpec, offset_days: int) -> date:
    return spec.anchor + timedelta(days=offset_days)


def owner_email(login_id: str) -> str:
    return f"{login_id}@example.com"


def volume_marker() -> str:
    return f"{NAMESPACE}-"


def confidentiality_window(reason: ConfidentialityReason) -> int:
    from backend.modules.topics.confidentiality import CONFIDENTIALITY_WINDOWS

    return CONFIDENTIALITY_WINDOWS[reason]
