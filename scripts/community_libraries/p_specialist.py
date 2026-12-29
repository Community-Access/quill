from framework import Pack

DNU = "Write it out: on the Joint Commission's Do Not Use list."
ISMP = "Write it out: on the ISMP list of error-prone abbreviations."

medical = Pack(
    key="medical-terms",
    name="Medical terms and abbreviations, written out",
    description="Prescription abbreviations, tests, conditions and eye-care terms typed out in full, plus a few patient messages.",
    who="Patients and caregivers reading or writing about care, medical transcriptionists, and anyone keeping health notes.",
    convention="`;mx` and the abbreviation as clinicians write it, in small letters: `;mxbid`, `;mxcbc`.",
    intro=(
        "Every entry turns a medical abbreviation into plain words, which is the safe direction: "
        "several abbreviations here (QD, QOD, U, OD, OS, OU, HS, SC) are on safety lists "
        "precisely because the short form gets misread. These are words and phrases only, not "
        "medical advice. US terms; UK differences are in the notes."
    ),
    groups=[
        (
            "How and when medicine is taken",
            [
                (";mxqd", "daily", "QD. " + DNU),
                (";mxqod", "every other day", "QOD. " + DNU),
                (";mxbid", "twice a day", "BID, from Latin bis in die."),
                (";mxtid", "three times a day", "TID."),
                (";mxqid", "four times a day", "QID."),
                (";mxq4h", "every 4 hours", "q4h."),
                (";mxq6h", "every 6 hours", "q6h."),
                (";mxq8h", "every 8 hours", "q8h."),
                (";mxq12h", "every 12 hours", "q12h."),
                (";mxqhs", "at bedtime", "QHS or HS. " + ISMP),
                (";mxprn", "as needed", "PRN, from Latin pro re nata."),
                (";mxac", "before meals", "AC, from Latin ante cibum."),
                (";mxpc", "after meals", "PC, from Latin post cibum."),
                (";mxstat", "immediately", "STAT."),
                (";mxpo", "by mouth", "PO, from Latin per os."),
                (";mxnpo", "nothing by mouth", "NPO, from Latin nil per os."),
                (";mxsl", "under the tongue (sublingual)", "SL."),
                (";mxim", "into a muscle (intramuscular)", "IM."),
                (";mxiv", "into a vein (intravenous)", "IV."),
                (";mxsubq", "under the skin (subcutaneous)", "SC, SQ or subq. " + ISMP),
                (";mxunits", "units", "U. " + DNU),
                (";mxgtt", "drops", "gtt, from Latin guttae."),
                (";mxtab", "tablet", "tab."),
                (";mxcap", "capsule", "cap."),
            ],
        ),
        (
            "Vital signs and tests",
            [
                (";mxbp", "blood pressure (BP)", ""),
                (";mxhr", "heart rate (HR)", ""),
                (";mxrr", "respiratory rate (RR)", ""),
                (";mxspo2", "oxygen saturation (SpO2)", ""),
                (";mxbmi", "body mass index (BMI)", ""),
                (";mxcbc", "complete blood count (CBC)", "UK: full blood count (FBC)."),
                (";mxbmp", "basic metabolic panel (BMP)", ""),
                (";mxcmp", "comprehensive metabolic panel (CMP)", ""),
                (";mxa1c", "hemoglobin A1c (HbA1c)", "UK spelling: haemoglobin."),
                (";mxldl", "low-density lipoprotein (LDL) cholesterol", ""),
                (";mxhdl", "high-density lipoprotein (HDL) cholesterol", ""),
                (";mxecg", "electrocardiogram (ECG or EKG)", ""),
                (";mxeeg", "electroencephalogram (EEG)", ""),
                (";mxmri", "magnetic resonance imaging (MRI)", ""),
                (";mxct", "computed tomography (CT) scan", ""),
            ],
        ),
        (
            "Conditions",
            [
                (";mxhtn", "hypertension (high blood pressure)", "HTN."),
                (";mxmi", "myocardial infarction (heart attack)", "MI."),
                (";mxchf", "congestive heart failure (CHF)", ""),
                (";mxcopd", "chronic obstructive pulmonary disease (COPD)", ""),
                (";mxcva", "cerebrovascular accident (stroke)", "CVA."),
                (";mxtia", "transient ischemic attack (TIA)", "UK spelling: ischaemic."),
                (";mxdvt", "deep vein thrombosis (DVT)", ""),
                (";mxpe", "pulmonary embolism (PE)", ""),
                (
                    ";mxgerd",
                    "gastroesophageal reflux disease (GERD)",
                    "UK: gastro-oesophageal reflux disease (GORD).",
                ),
                (";mxuti", "urinary tract infection (UTI)", ""),
                (";mxt1d", "type 1 diabetes", ""),
                (";mxt2d", "type 2 diabetes", ""),
                (";mxra", "rheumatoid arthritis (RA)", ""),
                (
                    ";mxms",
                    "multiple sclerosis (MS)",
                    "As a diagnosis; MS for a drug name is on the Do Not Use list.",
                ),
            ],
        ),
        (
            "Eyes and vision",
            [
                (";mxod", "right eye", "OD. " + ISMP),
                (";mxos", "left eye", "OS. " + ISMP),
                (";mxou", "both eyes", "OU. " + ISMP),
                (";mxva", "visual acuity (VA)", ""),
                (";mxvf", "visual field", ""),
                (";mxiop", "intraocular pressure (IOP)", ""),
                (";mxlp", "light perception (LP)", ""),
                (";mxnlp", "no light perception (NLP)", ""),
                (";mxamd", "age-related macular degeneration (AMD)", ""),
                (";mxdr", "diabetic retinopathy", ""),
                (";mxrp", "retinitis pigmentosa (RP)", ""),
                (";mxrop", "retinopathy of prematurity (ROP)", ""),
                (";mxlca", "Leber congenital amaurosis (LCA)", ""),
                (";mxlhon", "Leber hereditary optic neuropathy (LHON)", ""),
                (";mxonh", "optic nerve hypoplasia (ONH)", ""),
                (
                    ";mxcvi",
                    "cerebral visual impairment (CVI)",
                    "Also called cortical visual impairment.",
                ),
            ],
        ),
        (
            "Records and care",
            [
                (";mxdx", "diagnosis", "Dx."),
                (";mxrx", "prescription", "Rx."),
                (";mxtx", "treatment", "Tx."),
                (";mxhx", "history", "Hx."),
                (";mxsx", "symptoms", "Sx."),
                (";mxfx", "fracture", "Fx."),
                (";mxphys", "physical therapy (PT)", "UK: physiotherapy."),
                (";mxocc", "occupational therapy (OT)", ""),
                (";mxadl", "activities of daily living (ADLs)", ""),
                (";mxdnr", "do not resuscitate (DNR)", ""),
                (";mxnsaid", "nonsteroidal anti-inflammatory drug (NSAID)", ""),
                (";mxotc", "over the counter (OTC)", ""),
                (";mxprimary", "primary care provider (PCP)", "PCP. UK: GP."),
                (";mxer", "emergency room (ER)", "UK: accident and emergency (A&E)."),
                (";mxicu", "intensive care unit (ICU)", ""),
                (";mxehr", "electronic health record (EHR)", ""),
                (";mxhipaa", "Health Insurance Portability and Accountability Act (HIPAA)", "US."),
            ],
        ),
        (
            "Messages to a practice",
            [
                (
                    ";mxappt",
                    "I would like to make an appointment with ${field:Doctor or clinic} about ${field:Reason}. I am available ${field:Days and times}.",
                    "Booking.",
                ),
                (
                    ";mxrefill",
                    "I would like to request a refill of ${field:Medicine and strength}, prescribed by ${field:Prescriber}.",
                    "Refill request.",
                ),
                (
                    ";mxformat",
                    "I am blind, so please send my test results, visit summaries and letters in an accessible format, such as ${field:Format=email or an accessible PDF}.",
                    "Accessible formats request.",
                ),
            ],
        ),
    ],
)
for _, rows in medical.groups:
    for i, (t, e, n) in enumerate(rows):
        if not n:
            rows[i] = (t, e, "Spelled out.")
medical.notes = (
    "- The Do Not Use list is The Joint Commission's (US); the error-prone list is the Institute for Safe Medication Practices' (ISMP). Both are worth a check by someone in the field.\n"
    '- `;mxcvi`: "cerebral" is now the more common term in the US; some still write "cortical".\n'
    '- `;mxformat` says "I am blind"; a person may want to change that to their own words.'
)

legal = Pack(
    key="legal-phrases",
    name="Legal and formal phrases",
    description="Latin legal terms, contract and correspondence phrases, and disability rights terms, correctly spelled.",
    who="Legal writers, paralegals, advocates, HR staff, students, and business writers.",
    convention="`;lg` and a short word: `;lgprobono`, `;lgwithout`.",
    intro="Terms and phrases only, with US usage. Nothing here is legal advice.",
    groups=[
        (
            "Latin and French in law",
            [
                (";lgprobono", "pro bono", "Free of charge, for the public good."),
                (";lgprose", "pro se", "Representing oneself in court (UK: litigant in person)."),
                (";lgbonafide", "bona fide", "In good faith; genuine."),
                (
                    ";lghabeas",
                    "habeas corpus",
                    "A writ requiring a person to be brought before a court.",
                ),
                (";lgvoirdire", "voir dire", "Questioning of potential jurors or witnesses."),
                (";lgresjudicata", "res judicata", "A matter already decided."),
                (";lgstare", "stare decisis", "Following precedent."),
                (";lgamicus", "amicus curiae", "Friend of the court."),
                (";lgetal", "et al.", "And others."),
                (";lginteralia", "inter alia", "Among other things."),
                (";lgprimafacie", "prima facie", "On first view; at first sight."),
                (";lgmensrea", "mens rea", "Guilty mind; criminal intent."),
                (";lgdefacto", "de facto", "In fact, whether or not by law."),
                (";lgdejure", "de jure", "By law."),
                (";lgincamera", "in camera", "In private, in a judge's chambers."),
                (";lgexparte", "ex parte", "For one party, without the other present."),
                (";lgducestecum", "subpoena duces tecum", "A subpoena to bring documents."),
                (";lgsubjudice", "sub judice", "Under judicial consideration."),
                (";lgforcemajeure", "force majeure", "An unforeseeable event beyond control."),
                (";lgcaveat", "caveat emptor", "Let the buyer beware."),
                (";lgversus", "v.", "Versus, in a case name: Smith v. Jones."),
            ],
        ),
        (
            "Contracts and correspondence",
            [
                (";lgwithout", "Without prejudice", "Heading for settlement correspondence."),
                (
                    ";lgnotwithstanding",
                    "Notwithstanding the foregoing, ",
                    "Despite what was said before.",
                ),
                (
                    ";lghereinafter",
                    '(hereinafter referred to as "${field:Short name}")',
                    "Defining a short name.",
                ),
                (";lgpursuant", "pursuant to ", "In accordance with."),
                (
                    ";lgwitness",
                    "IN WITNESS WHEREOF, the parties have executed this Agreement as of the date first written above.",
                    "Contract signing clause.",
                ),
                (";lgundersigned", "the undersigned", "The person signing."),
                (
                    ";lgprivileged",
                    "Privileged and confidential: attorney-client communication",
                    "Header for privileged email.",
                ),
                (
                    ";lgsworn",
                    "Subscribed and sworn to before me on ${date}.",
                    "Notary line with today's date; check your state's exact wording.",
                ),
                (";lgpoa", "power of attorney", ""),
                (";lgesq", "Esq.", "Esquire, after an attorney's name."),
                (";lgjd", "Juris Doctor (J.D.)", "US law degree."),
            ],
        ),
        (
            "Disability rights",
            [
                (
                    ";lgreasonable",
                    "reasonable accommodation",
                    "ADA term (UK Equality Act: reasonable adjustment).",
                ),
                (";lgundue", "undue hardship", "ADA employer defense."),
                (";lginteractive", "interactive process", "ADA employer and employee discussion."),
                (";lgeffective", "effective communication", "ADA Titles II and III."),
                (
                    ";lgauxiliary",
                    "auxiliary aids and services",
                    "ADA term, such as braille, captioning or interpreters.",
                ),
                (
                    ";lgrequest",
                    "Dear ${field:Name},\n\nI am writing to request a reasonable accommodation under the Americans with Disabilities Act. Because of ${field:Disability or need, in as much detail as you choose}, I need ${field:The accommodation} so that I can ${field:What it lets you do}.\n\nI am happy to discuss this as part of the interactive process. Please reply by ${datefield:Reply by=+14d}.\n\nSincerely,\n${field:Your name; remember}",
                    "Accommodation request letter: a starting point, not legal advice.",
                ),
            ],
        ),
    ],
)
for _, rows in legal.groups:
    for i, (t, e, n) in enumerate(rows):
        if not n:
            rows[i] = (t, e, "The phrase.")

loan = Pack(
    key="borrowed-words",
    name="Latin and borrowed words, correctly accented",
    description="Latin phrases and words English borrowed from French, Spanish, German and others, with their accents: déjà vu, piñata, naïve.",
    who="Everyone who writes in English, and especially anyone whose keyboard or spelling checker drops the accents.",
    convention="`;lw` and the word without accents or spaces: `;lwdejavu`, `;lwpinata`.",
    intro=(
        "Many of these are also correct in English without their accents (cafe, naive, resume). "
        "The accented spellings here are the traditional ones and the ones most style guides "
        "prefer for formal writing."
    ),
    groups=[
        (
            "Latin",
            [
                (";lwadhoc", "ad hoc", "For this purpose only."),
                (";lwadinfinitum", "ad infinitum", "Endlessly."),
                (";lwadnauseam", "ad nauseam", "To a tiresome degree."),
                (";lwapriori", "a priori", "From reasoning, before experience."),
                (";lwaposteriori", "a posteriori", "From experience."),
                (";lwcarpediem", "carpe diem", "Seize the day."),
                (";lwcirca", "circa", "Around (a date): circa 1850."),
                (";lwcv", "curriculum vitae", "CV."),
                (";lwetc", "et cetera", "And so on."),
                (";lwinsitu", "in situ", "In its original place."),
                (";lwinvitro", "in vitro", "In a test tube."),
                (";lwinvivo", "in vivo", "In a living body."),
                (";lwipsofacto", "ipso facto", "By that very fact."),
                (";lwlinguafranca", "lingua franca", "A shared language."),
                (";lwmagnumopus", "magnum opus", "Great work."),
                (";lwmeaculpa", "mea culpa", "My fault."),
                (";lwmodusoperandi", "modus operandi", "Method of working."),
                (";lwnonsequitur", "non sequitur", "Something that does not follow."),
                (";lwpercapita", "per capita", "Per person."),
                (";lwperannum", "per annum", "Per year."),
                (";lwperse", "per se", "In itself."),
                (";lwpersona", "persona non grata", "An unwelcome person."),
                (
                    ";lwpostmortem",
                    "post mortem",
                    "After death; hyphenated (post-mortem) as an adjective.",
                ),
                (";lwprorata", "pro rata", "In proportion."),
                (";lwquidproquo", "quid pro quo", "Something for something."),
                (";lwsic", "[sic]", "Quoted exactly, errors included."),
                (";lwsinequanon", "sine qua non", "An essential condition."),
                (";lwstatusquo", "status quo", "The existing state."),
                (";lwtabularasa", "tabula rasa", "A blank slate."),
                (";lwviceversa", "vice versa", "The other way round."),
                (";lwcumlaude", "cum laude", "With honors."),
                (";lwmagna", "magna cum laude", "With great honors."),
                (";lwsumma", "summa cum laude", "With highest honors."),
                (";lwalmamater", "alma mater", "One's former school."),
                (";lwdeusex", "deus ex machina", "A contrived rescue in a plot."),
            ],
        ),
        (
            "From French",
            [
                (";lwdejavu", "déjà vu", ""),
                (";lwfauxpas", "faux pas", ""),
                (";lwraisondetre", "raison d'être", ""),
                (";lwalacarte", "à la carte", ""),
                (";lwalamode", "à la mode", ""),
                (";lwbonappetit", "bon appétit", ""),
                (";lwcafe", "café", ""),
                (";lwaulait", "café au lait", ""),
                (";lwcliche", "cliché", ""),
                (";lwnaive", "naïve", ""),
                (";lwfacade", "façade", ""),
                (";lwfiancem", "fiancé", "A man engaged to be married."),
                (";lwfiancef", "fiancée", "A woman engaged to be married."),
                (";lwprotege", "protégé", ""),
                (";lwvisavis", "vis-à-vis", ""),
                (";lwcoupdetat", "coup d'état", ""),
                (";lwjoiedevivre", "joie de vivre", ""),
                (";lwbrulee", "crème brûlée", ""),
                (";lwdelacreme", "crème de la crème", ""),
                (";lwentree", "entrée", "US: a main course; UK: a starter."),
                (";lwsoiree", "soirée", ""),
                (";lwpiece", "pièce de résistance", ""),
                (";lwteteatete", "tête-à-tête", ""),
                (";lwnee", "née", "Born as: Jane Smith, née Brown."),
                (";lwattache", "attaché", ""),
                (";lwcommunique", "communiqué", ""),
                (";lwdecor", "décor", ""),
                (";lweclair", "éclair", ""),
                (";lwpapiermache", "papier-mâché", ""),
                (";lwpasse", "passé", ""),
                (";lwpremiere", "première", ""),
                (";lwpuree", "purée", ""),
                (";lwsaute", "sauté", ""),
                (";lwtouche", "touché", ""),
                (";lwmatinee", "matinée", ""),
                (";lwexpose", "exposé", ""),
            ],
        ),
        (
            "From Spanish, German and others",
            [
                (";lwpinata", "piñata", ""),
                (";lwjalapeno", "jalapeño", ""),
                (";lwquinceanera", "quinceañera", ""),
                (";lwelnino", "El Niño", "Also a weather term."),
                (";lwlanina", "La Niña", "Also a weather term."),
                (";lwdoppelganger", "doppelgänger", ""),
                (
                    ";lwzeitgeist",
                    "Zeitgeist",
                    "Capitalized as in German; English often writes zeitgeist.",
                ),
                (";lwschadenfreude", "Schadenfreude", "Capitalized as in German."),
                (";lwwanderlust", "wanderlust", ""),
                (";lwsmorgasbord", "smörgåsbord", "From Swedish."),
            ],
        ),
    ],
    notes="- Señor and señora are in the Spanish pack.",
)
for _, rows in loan.groups:
    for i, (t, e, n) in enumerate(rows):
        if not n:
            rows[i] = (t, e, "Accented spelling.")

PACKS = [medical, legal, loan]
