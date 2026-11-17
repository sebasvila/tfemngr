> **Historical source snapshot — not normative for evaluation terminology.**
> Current final evaluation values and `NP`/MH terminology are defined in
> [Evaluation results](../../guides/evaluation-results.md). This snapshot retains
> its original wording.

# Degree and Master Thesis Management System #

## Description ##

The target of this project is a software application devoted to manage
the administrative procedure that goes from a thesis topic to an
evaluated thesis. Here thesis means a capstone project of a degree or
a master thesis. Both objects are managed in the same procedure
despite having some differences. 

This application must be the front end between the clerks desk and
both the students and teaching staff. It is intended to be a bridge
between several registrar office applications, which manage some
'hard' parts of the procedure like enrolment, and the users. This is
needed because users don't have a single application for this rather
complex procedure: users became lost in the procedure and
administrative staff spends a big amount of resources managing it.

Application must be mainly in charge of:
- Interaction with students and teachers.
- Managing the life cicle of thesis, beginning with thesis topic
  (thesis proposal) and ending in an evaluated thesis.
- Managing automatic communication to actors through email. In
  particular, announcing deadlines, confirming actions done, etc.
- Managing tribunal members life cycle.
- Managing thesis manuscript submit and distribution to tribunal.
- Managing defence appointments.
- Managing defence evaluation.
- Managing bidirectional communication with internal registrar applications.
- Extracting and making public some KPI's and other summarizing
  information related to this procedure.

## Actors ##

Actors in this applications are:
- students
- teachers
- clerks
- vice-dean in charge

Some of them have several roles:
- teacher: advisor, co-advisor, tutor, tribunal president, tribunal
  vocal, degree coordinator (scoped assignment), vice-dean (scoped assigment)
- clerk: admin, plain

External (to University) persons can be involved, but in this case
they are simply annoted and do not interact with the application.


## Organization ##

We are designing a single school application (not multitennant). A
school manages a set of degrees, some of them of graduated level an
others of master level. Studies are organized by academic years. Each
academic year is subdivided in one or more (usually two) terms. Each
term is a autocontained academic period: has its own enrolment and
evaluation. All degrees are managed on the same set of terms. In the
case of thesis, each term has an ordinary period of defence and an
additional defence period.


## Life Cycle of a Thesis

### Modality A Thesis

Most of thesis are of modality A: thesis done in the
University. Modality A thesis follow the next life cycle.

#### Thesis Topics and Inscription

Teachers propose 'thesis topics'. A thesis topic offers a topic to
work in a thesis. Topics are intended to be a specific thesis offering
instead of a generic 'working area'. Thus, one thesis topic usually
evolutes to one thesis. There is a set of available topics to students
looking for a thesis. Students interested in a topic raise the hand
creating an request for a topic. Only a single request can be active
at a time for each student. Owner of the topic can accept at most one
student on this topic. A student request can also be rejected. If
rejected, student can request another topic. Once a topic has been
agreed, a thesis is created that must be formally inscribed under the
agreement of both the student and the advisor.

Thesis topics are independent of academic year or term. They have its
own life cycle. It could make sense that topics that didn't catch any
student interest for a number of terms were automatically marked as
disabled (but not deleted). Topics assigned to a student are
automatically disabled but can they be modified and enabled again.

Topics are offered to students of one or more degrees. Teachers can
offer topics only for the degrees where the teacher is teaching.

#### Thesis Enrolment

An inscribed thesis should be enroled by the student at the beginning
of a term. Although usually a thesis is enroled in the first term
possible after incription, its is not mandatory and it can be enroled
in a later term. 

#### Thesis Committee and Defence Appointment

After enrolment period ends, all enroled thesis for the current term
are assigned a commitee and appointed a defence date+time+place. A
commitee is three teachers, one with president role (in charge of all
the management of the defence act) and other two are vocals.

#### Thesis Submission for Defence

A term usually has two defence calls. An ordinary one and an
additional one. 

Thesis must be submitted before the ordinary call submission
deadline. The submission procedure requires first that student submit
the manuscript (and maybe some auxiliary files). After that, submitted
manuscript must be approved for defence by the advisor. This explicit
approval carries some mandatory checks: plagiarism check and format
check. It also require the advisor to evaluate the student work
following a standard rubric and optionally attach a short private
notice for the commitee. When done, thesis is formally considered
submitted for defence.

#### Thesis Defence and Evaluation

Once submitted, thesis manuscript and advisor private notice, if any,
is made available to committee members. 

When defence act ends, thesis is privately evaluated by each member
following a standard rubric. The set of member evaluations plus the
advisor evaluation results in the final note for the thesis as
explained in the corresponding section. 

Submitted committee evaluations and advisor evaluation are only
visible to committee members after act closes. This wants to guarantee
freedom of evaluation to each member.

After being evaluated, in case thesis note is greater or equal to some
stablished limit, the committee can propose this thesis for honors. At
the end of the term, degree coordinator decides which thesis deserve
honors guaranteeing that the maximum number of honors thesis isn't
excedeed. Honors quota is per degree and term.

When consolidated, the final note is available to student. This
includes, if the case, the proposal to honors or the honors if finally
given.

#### Evaluation Scheme and Rubrics

Scores are two-decimal values in the range 0.00 to 10.00, or NP.
NP is a special value meaning 'not evaluated'. The pass mark is 5.00;
NP and any score below 5.00 are fails.

Evaluation is based on two distinct rubrics: the advisor rubric and the
committee-member rubric. Applying a rubric produces a score. Committee
members have equal weight, so the committee score is the mean of the
member scores. The defence evaluation score is a weighted mean of the
advisor score and the committee score. The weights are global
parameters defined in policy.

A rubric is a short set of dimensions. Every dimension must be scored
for the rubric to be complete. Each dimension has a short title, a
descriptive text, and a weight. The sum of all the weights in a rubric
must be 100%.

A student who does not attend the defence act receives NP.

There are two evaluation scheme instances: one for master degrees and
one for undergraduate degrees.


### Modality B Thesis

Thesis done by students during an internship in external organizations are
modality B thesis. Modality B thesis follow mostly the same flow than
A thesis. Student must privately look for a teacher that will act as
the tutor of this thesis. Once agreed, tutor in pectore is the
responsible to submit a thesis topic ---that the student must
request---, and the responsible for approval of submitted
thesis. Thesis advisor, in this case, is an external person in the
receiving organization. Tutor, in some sense, is the advisor proxy in
University. Other than that, the rest of the flow is the same.

There are other modalities, that for now are managed outside this
application.


## Additional call for defence ##

Each term has an ordinary call for defence and an additional
call. Additional call is intendend only for theses not fully submitted
before the stablished deadline. Going to the additional call requires
a new specific enrolment.

If a committee considers a thesis failed, student must begin again the
procedure as new, with the same thesis or with a new one.


## Interaction With Other Applications ##

There are other applications used by registrar office that manage some
of the hard issues of this procedure. Main one manages the enrolment
(and payment) and it is also the responsible of students academic
records. 

The application defined here must interact with these registrar
applications but, to simplify things we decide that interaction will
be mediated by a human. Thus, no direct connection between this
application and others will be implemented by now.

However, to make more feasible future evolutions, we will build a
process that acts as a bidirectional bus to these
applications. Actually, this bus will not be connected to the
applications but to a kind of clerk console where a clerk gets tasks
to do against a system or reflects events comunicated by other
systems.

Some of these interactions are:
- Transfer registered thesis to registrar application.
- Mark which students are elegible for enroling from the registrar
  application.
- Mark with students enroled its thesis from the registrar
  application.
- Transfer student notes after defence to registrar application.

In case of multiple data interactions like elegibility of students for
enroling or enroled students for a term, using a suitable CVS file
would be best for clercks.

## Users and roles

There is always a superuser with full powers. Initially, it is the
single user.

Other users are created via the UI or bulk loaded through the clerks
interface.

Other than superuser, other users a classified as:
- Clerk. Two roles: CLERK_ADMIN, CLERK_PLAIN
- Teacher. Several roles: VICEDEAN, TEACHER, DEGREE_COORDINATOR

Users have the following attributes at least:

- Name and Surname.
- UserId. A unique userid. It is the usual login id. It is shared with
  other corporative services.
- Email. The unique corporative email of this user.
- IdCardNumber. The identifier of the legal id card (string).
- RegistrarUserId. A unique registrar code for students (not faculty nor staff).

IdCardNumber is a controversial info because there are several kinds
of legal cards (passport, idcard, workpermission, health system
number, etc). Modelling it in the right way is far beyond this
application. Assume just a string with an informative role.


## Email notifications

Some transitions of the system should generate email notifications to
some actors. For instance, when a thesis is approved to submission by
the student must be notified. Or, when a thesis uploaded received no
attention by the advisor some days before the submission deadline, an
email urging the advisor to take a decission should be sent.

Users cannot decide which email notifications they receive. 

External advisors could also receive some specific notifications.


## About the Committee

One committee serves one defence. The commitee members are appointed
as soon as the thesis is enroled and all the involved actors are
notified. 

Committee members must fulfill some requirements. Some of them are
related to knowledge areas.

There is a set of knowledge areas. Every teacher is bound to one or
more knowledge areas. A thesis topic is classified into a main area
and, optionally, to a secondary one. This classification is copied
into the corresponding thesis.

Committee members fulfill next rules:
- No advisor, tutor or coadvisor can be member of the committee.
- Let president areas be in set P. Let thesis areas be in set T. Then
  P intersection T must be non-empty.
- Let first vocal areas be in set P. Let thesis areas be in set
  T. Then P intersection T must be non-empty.
- Let thesis main area be m. Let president and first vocal areas be
  respectively P and V. Then m\in P or m\in V.
- Second vocal must have no area in common with the thesis
- President and first vocal must teach on the thesis degree.
- Committee members must be full-time professors.

In the case of master thesis some additional/alternative rules hold:
- Let second vocal areas be in set S.  Let thesis areas be in A. 
  S intersection A must be non-empty.

Committee members must be choosed guaranteeing that all members
maintain a similar number of services along time. Thus, number of
services should be accounted.

Despite committee is bound to thesis immediately after enrolment,
should be possible to replace actual committee by a new one at any
time. This is an excepcion procedure devoted to solve incidences.
Thus, an on-line algorithm to get new committees is preferred to a
batch one. After new replacement is considered solid, all involved
actors must be notified. The reason for replacement must be annotated.

## Defence appointment

Following an optimistic policy, defence appointment for the ordinary
call is written down as soon as the enroled thesis has an assigned
committee.

If student fails to submit thesis for this call, the same committee is
appointed for additional call and ordinary call appointment cancelled.

Appointment always includes date/hour/place.

Appointments for the full set of thesis going to be defenced in a call
are better assigned in a batch run. They are considered an
optimization problem that requires to be solved all together. The
following items should be considered:

- There is a set of rooms. Some of them could be marked as not be
  available for defence appointments in some calls.
- There is a committee and its members cannot be in two defences at
  the same time.
- Directors/codirectors/tutors should be able to assist the defence
  act of his students. Thus no defeces of students with the same
  director/codirector/tutor can be held simultaneously.
- Defences must be programmed in a given set of time slots for a given
  call.
- A committee member could not assist more than K consecutive defence
  acts.
  
There should be a configurable policy to manage the appointment
run. As always, procedures for manual intervention must exist to
manage exceptions and corner cases.


## Thesis Confidential Character

Finished thesis are understood by default as public. In some special
cases, rules allow certain confidential status. Confidentiality status
requires specific approval by the vice-dean.

Confidentiality is consigned in the thesis topic. A thesis topic
marked for confidentiality must be approved by vice-dean before it is
visible to students.

Confidentiality condition is not permanent. Confidentiality window
depends on confidentiality reason.

Only a closed set or reasons are admitted:
1. Requires non anonimizable personal data. (2 years)
2. It is developed inside an industry contract which is
   confidential. (2 years)
3. All o parts of the results are an invention and there is explicit
   intention by the author to apply to patent. (6 months)

Supporting docs must be attached for vice-dean evaluation before
approval.

Confidentiality status has no connection to IP. IP considerations are
out of this application domain.


## Main deadlines

- *end-of-inscription-period* (for a given term) Only thesis inscribed
  before this deadline are elegible to enrolment in this term.
- *end-of-submission-period* (for a given term+call) Only thesis
  submitted and approved before this deadline are eligible for defence
  in this call.


## Management of Appeals and Incidences

Appeals and incidences are not managed by this application. We assume
these unstandard situations are managed by humans and the result
mapped on the application manually.

The requirement for this to work is that some privileged used must be
able to change any record while guaranteeng data model invariants.

There are some exceptions to this rule:

1. The result of a defence act should include an 'incidence minute'
for each committee member. Here member can annotate exceptional
circumstances if any. In case a defence result includes an incidence
minute, it must be reviewed by vice-dean before note is considered
solid.
2. In case a committee member fails to come in last minute, committee
   can work with two members. If it is the president who fails, one of
   the remaining members is automatically designed as the new
   president.  This must be consigned in the defence act result and
   weights adapted to current circumstances.


## Retention Policy

Given the fact that this is a mirror application and important records
are preserved on registrar applications, it is not needed to preserve
permanent historical records. However, being this the real interface
with users for the administrative thesis management process, it is the
natural owner of detailed procedure data which is of interest. This
conduces to a moderate retention policy with emphasis on some specific
data.

In general, application must preserve only a window of few academic
years, say for instance 5 years. Expunging an old academic year
requires to previously make an universally readable extract of all
year data, for instance as a static web set of pages and files, or a
set of CSV tables and other files. This extract is not public and must
be preserved by clerks according to his own rules.

Some specific data could be stored for a longer term if
needed. Specifically, attendace of teachers to a
committee and maybe other.

Student users that have passed are also expunged when its associated
data (all data about their thesis) is expunged. Clerks and teachers
are usually not removed but manually marked as inactive if needed.


## Public Information

Aside from KPI and summarizing reports, other informations are usually
made public and automatically updated:

For all, included anonymous users:
- Thesis in development (enroled in current term): title, degree,
  credits, abstract, advisor/coadvisor/tutor, commitee, defence
  appointment, confidentiality (if apply).

For teachers:
- Current sorted list of confirmed committee atendances
- Current sorted list of unattendaces (appointed committee members
  that eventually didn't attend the defence)
- Current sorted list of incompatabilities raised by each teacher
  (number of times each teacher filed an issue against being member of
  a designed committee that forces to design a new committee; this
  subprocedure is managed by vice chair manually but finally ends in
  designing a new committee, which let's application to register the
  issue).


## Technical considerations

### Generic
- Data model included invariants and constraints
- File submission (manuscript+attachments) is really critical and must
  be assured against failures.
- Some deadlines, say thesis submission deadline for instance, could
  induce a workload peak of last minute attempts. This must be managed
  accordingly.

### Volumes
- No more than 320 theses by academic year but maybe 70% of them
  concentrated on 2nd term first call.
- Expect between 10 and 20 emails per thesis at most.
- Expect no more than 20 daily public KPI information queries.

### Frameworks

- Python
- FastAPI
- SQLite
- React

SQLite is the initial database requirement. PostgreSQL may replace it
if that makes development easier or improves operations, so a
low-friction replacement path is desirable.

### Identity

Although it would be desirable to work with the corporative identity
provider, in a first attempt better use local identities. Design
things considering a future integration as highly probable.

Students are incorporated to application in batches through the
registrar bridge. A student is added to the system when clerks
consider it eligible to begin thesis procedure. For each new student
data will provide: name and surname, id card number, unique registrar
ref, degree, and email.

Student is expected to activate application access the first time by
checking identity through his email. Email is corporative and
guaranteed to be linked to the student. Students not in application
cannot access it, there is no way for an user to create a new account.

Teachers operate in the same way.

Despite batch procedures, applications needs an interface to manage
users and its details. This includes adding new single users.

Staff members -clercks- are added and managed through this interface.

### Email

Assume email would be relayed through gmail service. University has a
google education license and operates corporative email through Google
service. Quotas are standard in this service.

### Internationalization

- Language for coding and internals is english. 
- UI must be available in both catalan and english.

### File upload

- A manuscript upload has a mandatory pdf document upload plus an
  optional file with auxiliary material. Optional file uses to be a
  zip like file. 
- The manuscript budget is about 40GB; the optional file budget is
  about 60GB.
  
### Optimization of appointments

- From previous experience, the OR-Tools library is a very good fit
  for solving the bulk defence appointments problem.

### UI Considerations

Application UI must be responsive but:
- Managers UI could assume medium/big screens if it favours usability.
- Some UI must be specifically designed targetting small celular
  screens. Particulary:
  - Defence evaluation
  - Teacher and student dashboards
