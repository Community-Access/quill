from framework import Pack

N = "${field:Your name; remember}"
NB = " "  # narrow no-break space, French typography before ? and !


def _conv(code: str, extra: str = "") -> str:
    return (
        f"`;{code}` and the phrase or word written without accents or spaces: `;{code}...`.{extra}"
    )


spanish = Pack(
    key="spanish",
    name="Spanish phrases and words",
    description="Greetings, courtesy, email openings and closings, celebrations and common accented words in Spanish.",
    who="Spanish speakers on an English keyboard, learners, teachers, and anyone writing to Spanish-speaking contacts.",
    convention="`;es` and the phrase without accents or spaces: `;esgracias`, `;esmanana`.",
    intro=(
        "Phrases include the opening ¡ and ¿ that Spanish puts before exclamations and "
        "questions. Where Spain and Latin America differ, the note says which is which. Letters "
        "in Spanish put a colon after the greeting (Estimada Ana:), as here."
    ),
    groups=[
        (
            "Greetings",
            [
                (";eshola", "¡Hola!", "Hello."),
                (";esbuenosdias", "Buenos días", "Good morning."),
                (";esbuenastardes", "Buenas tardes", "Good afternoon."),
                (";esbuenasnoches", "Buenas noches", "Good evening, good night."),
                (";esquetal", "¿Qué tal?", "How are things?"),
                (";escomoestas", "¿Cómo estás?", "How are you? (informal)"),
                (";escomousted", "¿Cómo está usted?", "How are you? (formal)"),
                (";esmuchogusto", "Mucho gusto.", "Pleased to meet you."),
                (";eshastaluego", "Hasta luego.", "See you later."),
                (";eshastamanana", "Hasta mañana.", "See you tomorrow."),
                (";esadios", "Adiós.", "Goodbye."),
            ],
        ),
        (
            "Courtesy",
            [
                (";esgracias", "Muchas gracias.", "Thank you very much."),
                (";esdenada", "De nada.", "You are welcome."),
                (";esporfavor", "por favor", "Please."),
                (";esperdon", "Perdón.", "Sorry; excuse me."),
                (";esdisculpe", "Disculpe.", "Excuse me (formal)."),
                (";eslosiento", "Lo siento.", "I am sorry."),
                (";esnohay", "No hay problema.", "No problem."),
            ],
        ),
        (
            "Email and letters",
            [
                (
                    ";esestimado",
                    "${choice:Saludo|Estimada|Estimado} ${field:Nombre}:",
                    "Dear (to a woman or a man).",
                ),
                (";esmuysenores", "Muy señores míos:", "Dear Sirs (formal, mostly Spain)."),
                (";essumensaje", "Gracias por su mensaje.", "Thank you for your message (formal)."),
                (";esadjunto", "Le adjunto ${field:Documento}.", "I attach (formal)."),
                (
                    ";esquedo",
                    "Quedo a su disposición para cualquier consulta.",
                    "I remain at your disposal for any questions.",
                ),
                (
                    ";esespero",
                    "Quedo a la espera de su respuesta.",
                    "I look forward to your reply.",
                ),
                (";esatentamente", f"Atentamente,\n{N}", "Yours sincerely (formal)."),
                (";escordiales", f"Saludos cordiales,\n{N}", "Kind regards."),
                (";esunsaludo", f"Un saludo,\n{N}", "Regards (common in Spain)."),
                (";esabrazo", f"Un abrazo,\n{N}", "A hug: warm, informal."),
            ],
        ),
        (
            "Celebrations",
            [
                (";escumple", "¡Feliz cumpleaños!", "Happy birthday!"),
                (";esnavidad", "¡Feliz Navidad!", "Merry Christmas!"),
                (";esanonuevo", "¡Feliz Año Nuevo!", "Happy New Year!"),
                (";esfelicidades", "¡Felicidades!", "Congratulations! (everywhere)"),
                (";esenhorabuena", "¡Enhorabuena!", "Congratulations! (mostly Spain)"),
            ],
        ),
        (
            "Common accented words",
            [
                (";esmanana", "mañana", "Tomorrow; morning."),
                (";esyear", "año", "Year."),
                (";estambien", "también", "Also."),
                (";esinformacion", "información", "Information."),
                (";esnumero", "número", "Number."),
                (";estelefono", "teléfono", "Telephone."),
                (";escorreo", "correo electrónico", "Email."),
                (";esdireccion", "dirección", "Address; direction."),
                (";essir", "señor", "Mr.; sir."),
                (";esmadam", "señora", "Mrs.; madam."),
                (";esmiss", "señorita", "Miss."),
                (";esnino", "niño", "Child (boy)."),
                (";esespanol", "español", "Spanish."),
                (";esingles", "inglés", "English."),
                (";esdespues", "después", "After."),
                (";esaqui", "aquí", "Here."),
                (";esmas", "más", "More."),
                (";esyes", "sí", "Yes (with accent; si without it means if)."),
                (";esporque", "¿Por qué?", "Why?"),
                (";esdonde", "¿Dónde?", "Where?"),
                (";esfacil", "fácil", "Easy."),
                (";esdificil", "difícil", "Difficult."),
                (";espagina", "página", "Page."),
                (";esmusica", "música", "Music."),
            ],
        ),
    ],
    notes="- `;essir`, `;esmadam`, `;esyes` and `;esyear` use English words because `;essenor` would be the start of `;essenora`, `;essi` the start of `;essir`, and `;esano` the start of `;esanonuevo`.",
)

french = Pack(
    key="french",
    name="French phrases and words",
    description="Greetings, courtesy, letter openings and formal closings, celebrations and common accented words in French.",
    who="French speakers on an English keyboard, learners, teachers, and anyone writing to French-speaking contacts.",
    convention="`;fr` and the phrase without accents or spaces: `;frmerci`, `;frdeja`.",
    intro=(
        "French typography in France puts a narrow non-breaking space before ? and ! (and ; and "
        "an ordinary non-breaking space before :). The phrases here include it, so the mark never "
        "starts a new line on its own. Canadian French usually leaves that space out; delete it if "
        "you write for Quebec. Apostrophes are typed straight (') for simplicity."
    ),
    groups=[
        (
            "Greetings",
            [
                (";frbonjour", "Bonjour", "Hello, good morning."),
                (";frbonsoir", "Bonsoir", "Good evening."),
                (";frsalut", "Salut", "Hi (informal)."),
                (";frcava", f"Ça va{NB}?", "How are you? (informal)"),
                (";frcomment", f"Comment allez-vous{NB}?", "How are you? (formal)"),
                (";frenchante", "Enchanté.", "Pleased to meet you (a woman writes Enchantée)."),
                (";fraurevoir", "Au revoir.", "Goodbye."),
                (";frabientot", "À bientôt.", "See you soon."),
                (";frademain", "À demain.", "See you tomorrow."),
                (";frbonnejournee", "Bonne journée.", "Have a good day."),
                (";frbonnesoiree", "Bonne soirée.", "Have a good evening."),
            ],
        ),
        (
            "Courtesy",
            [
                (";frmerci", "Merci beaucoup.", "Thank you very much."),
                (";frjevous", "Je vous en prie.", "You are welcome (formal)."),
                (";frderien", "De rien.", "You are welcome."),
                (";frsvp", "s'il vous plaît", "Please (formal)."),
                (";frexcusez", "Excusez-moi.", "Excuse me."),
                (";frdesole", "Désolé.", "Sorry (a woman writes Désolée)."),
                (";frpasdeprobleme", "Pas de problème.", "No problem."),
            ],
        ),
        (
            "Email and letters",
            [
                (";frmadamemonsieur", "Madame, Monsieur,", "Dear Sir or Madam."),
                (
                    ";frcher",
                    "${choice:Formule|Chère|Cher} ${field:Nom},",
                    "Dear (to a woman or a man).",
                ),
                (";frvotremessage", "Merci pour votre message.", "Thank you for your message."),
                (
                    ";frcijoint",
                    "Veuillez trouver ci-joint ${field:Document}.",
                    "Please find attached.",
                ),
                (
                    ";frdisposition",
                    "Je reste à votre disposition pour tout renseignement complémentaire.",
                    "I remain available for any further information.",
                ),
                (
                    ";frattente",
                    "Dans l'attente de votre réponse, ",
                    "Looking forward to your reply.",
                ),
                (";frcordialement", f"Cordialement,\n{N}", "Regards: the usual email close."),
                (";frbiencordialement", f"Bien cordialement,\n{N}", "Kind regards."),
                (
                    ";frdistinguees",
                    f"Je vous prie d'agréer, ${{field:Formule=Madame, Monsieur}}, l'expression de mes salutations distinguées.\n\n{N}",
                    "Formal letter close.",
                ),
            ],
        ),
        (
            "Celebrations",
            [
                (";franniversaire", f"Joyeux anniversaire{NB}!", "Happy birthday!"),
                (";frjoyeuxnoel", f"Joyeux Noël{NB}!", "Merry Christmas!"),
                (";frbonneannee", f"Bonne année{NB}!", "Happy New Year!"),
                (";frfelicitations", f"Félicitations{NB}!", "Congratulations!"),
            ],
        ),
        (
            "Common accented words",
            [
                (";frtres", "très", "Very."),
                (";frdeja", "déjà", "Already."),
                (";frou", "où", "Where (ou without the accent means or)."),
                (";fretre", "être", "To be."),
                (";frapres", "après", "After."),
                (";freleve", "élève", "Pupil."),
                (";frfrancais", "français", "French."),
                (";frete", "été", "Summer; been."),
                (";frpremiere", "première", "First (feminine)."),
                (";frprobleme", "problème", "Problem."),
                (";frfenetre", "fenêtre", "Window."),
                (";frgarcon", "garçon", "Boy."),
                (";frecole", "école", "School."),
                (";frmeme", "même", "Same; even."),
                (";frpeutetre", "peut-être", "Maybe."),
                (";frhopital", "hôpital", "Hospital."),
                (";frtelephone", "téléphone", "Telephone."),
            ],
        ),
    ],
    notes="- The single letters à and ça are in the Accented letters pack (`;agrave`, `;ccedil`), because `;fra` and `;frca` would be the start of other triggers here.",
)

german = Pack(
    key="german",
    name="German phrases and words",
    description="Greetings, courtesy, letter openings and closings, celebrations and common words with umlauts and ß.",
    who="German speakers on an English keyboard, learners, teachers, and anyone writing to German-speaking contacts.",
    convention=(
        "`;de` and the phrase written the way German is written without umlauts: ae for ä, oe "
        "for ö, ue for ü, ss for ß. So `;defuer` gives für and `;destrasse` gives Straße."
    ),
    intro=(
        "German letters and emails put no comma after the closing (Mit freundlichen Grüßen, then "
        "the name on the next line), and the phrases here follow that. Formal phrases use Sie. "
        "Swiss German writes ss instead of ß."
    ),
    groups=[
        (
            "Greetings",
            [
                (";dehallo", "Hallo", "Hello."),
                (";degutenmorgen", "Guten Morgen", "Good morning."),
                (";degutentag", "Guten Tag", "Good day, hello."),
                (";degutenabend", "Guten Abend", "Good evening."),
                (";degutenacht", "Gute Nacht", "Good night."),
                (";degruessgott", "Grüß Gott", "Hello (southern Germany and Austria)."),
                (";dewiegehts", "Wie geht's?", "How are you? (informal)"),
                (";dewiegehtesihnen", "Wie geht es Ihnen?", "How are you? (formal)"),
                (";deaufwiedersehen", "Auf Wiedersehen.", "Goodbye."),
                (";detschuess", "Tschüss!", "Bye!"),
                (";debismorgen", "Bis morgen.", "See you tomorrow."),
                (";debisbald", "Bis bald.", "See you soon."),
            ],
        ),
        (
            "Courtesy",
            [
                (";dedanke", "Vielen Dank.", "Thank you very much."),
                (";debitte", "Bitte.", "Please; you are welcome."),
                (";degerngeschehen", "Gern geschehen.", "You are welcome."),
                (";deentschuldigung", "Entschuldigung.", "Excuse me; sorry."),
                (";detutmirleid", "Es tut mir leid.", "I am sorry."),
                (";dekeinproblem", "Kein Problem.", "No problem."),
            ],
        ),
        (
            "Email and letters",
            [
                (";desehrgeehrte", "Sehr geehrte Damen und Herren,", "Dear Sir or Madam."),
                (";desgfrau", "Sehr geehrte Frau ${field:Nachname},", "Dear Ms. (formal)."),
                (";desgherr", "Sehr geehrter Herr ${field:Nachname},", "Dear Mr. (formal)."),
                (
                    ";deliebe",
                    "${choice:Anrede|Liebe|Lieber} ${field:Name},",
                    "Dear (to a woman or a man, informal).",
                ),
                (
                    ";deihrenachricht",
                    "Vielen Dank für Ihre Nachricht.",
                    "Thank you for your message.",
                ),
                (";deanbei", "Anbei finden Sie ${field:Dokument}.", "Please find attached."),
                (
                    ";defragen",
                    "Bei Fragen stehe ich Ihnen gerne zur Verfügung.",
                    "I am happy to answer any questions.",
                ),
                (";defreue", "Ich freue mich auf Ihre Antwort.", "I look forward to your reply."),
                (";demfg", f"Mit freundlichen Grüßen\n{N}", "Yours sincerely (formal)."),
                (";debestegruesse", f"Beste Grüße\n{N}", "Best regards."),
                (";devielegruesse", f"Viele Grüße\n{N}", "Many greetings: friendly."),
                (";deherzlichegruesse", f"Herzliche Grüße\n{N}", "Warm regards."),
                (";delg", f"Liebe Grüße\n{N}", "Love: friends and family."),
            ],
        ),
        (
            "Celebrations",
            [
                (";degeburtstag", "Alles Gute zum Geburtstag!", "Happy birthday!"),
                (";deglueckwunsch", "Herzlichen Glückwunsch!", "Congratulations!"),
                (";deweihnachten", "Frohe Weihnachten!", "Merry Christmas!"),
                (";deneuesjahr", "Frohes neues Jahr!", "Happy New Year!"),
            ],
        ),
        (
            "Common words with umlauts and ß",
            [
                (";defuer", "für", "For."),
                (";deueber", "über", "Over; about."),
                (";deschoen", "schön", "Beautiful; nice."),
                (";denatuerlich", "natürlich", "Of course."),
                (";demoeglich", "möglich", "Possible."),
                (";degroesse", "Größe", "Size."),
                (";demaedchen", "Mädchen", "Girl."),
                (";defruehstueck", "Frühstück", "Breakfast."),
                (";dezurueck", "zurück", "Back."),
                (";destrasse", "Straße", "Street."),
                (";deheissen", "heißen", "To be called."),
                (";deweiss", "weiß", "White; (I) know."),
                (";dehoeren", "hören", "To hear."),
                (";demuessen", "müssen", "Must."),
                (";dekoennen", "können", "Can."),
                (";deaendern", "ändern", "To change."),
                (";defuenf", "fünf", "Five."),
                (";demaerz", "März", "March."),
            ],
        ),
    ],
)

portuguese = Pack(
    key="portuguese",
    name="Portuguese phrases and words",
    description="Greetings, courtesy, email openings and closings, celebrations and common accented words in Portuguese.",
    who="Portuguese speakers on an English keyboard, learners, teachers, and anyone writing to Portuguese-speaking contacts.",
    convention="`;pt` and the phrase without accents or spaces: `;ptobrigado`, `;ptnao`.",
    intro=(
        "Brazilian Portuguese is the default, because it has the most speakers. Where Portugal "
        "differs, the note says so."
    ),
    groups=[
        (
            "Greetings",
            [
                (";ptola", "Olá", "Hello."),
                (";ptoi", "Oi", "Hi (Brazil)."),
                (";ptbomdia", "Bom dia", "Good morning."),
                (";ptboatarde", "Boa tarde", "Good afternoon."),
                (";ptboanoite", "Boa noite", "Good evening, good night."),
                (";pttudobem", "Tudo bem?", "How are things?"),
                (";ptcomovai", "Como vai?", "How are you?"),
                (";ptprazer", "Muito prazer.", "Pleased to meet you."),
                (";ptatelogo", "Até logo.", "See you later."),
                (";ptateamanha", "Até amanhã.", "See you tomorrow."),
                (";pttchau", "Tchau!", "Bye!"),
            ],
        ),
        (
            "Courtesy",
            [
                (";ptobrigado", "Obrigado.", "Thank you (said by a man)."),
                (";ptobrigada", "Obrigada.", "Thank you (said by a woman)."),
                (";ptdenada", "De nada.", "You are welcome."),
                (";ptporfavor", "por favor", "Please."),
                (";ptcomlicenca", "Com licença.", "Excuse me."),
                (";ptdesculpe", "Desculpe.", "Sorry."),
                (";ptsinto", "Sinto muito.", "I am very sorry."),
            ],
        ),
        (
            "Email and letters",
            [
                (
                    ";ptprezado",
                    "${choice:Saudação|Prezada|Prezado} ${field:Nome},",
                    "Dear (formal, Brazil).",
                ),
                (
                    ";ptcaro",
                    "${choice:Saudação|Cara|Caro} ${field:Nome},",
                    "Dear (both countries).",
                ),
                (";ptemanexo", "Segue em anexo ${field:Documento}.", "Attached is (Brazil)."),
                (
                    ";ptaguardo",
                    "Fico no aguardo do seu retorno.",
                    "I look forward to your reply (Brazil).",
                ),
                (
                    ";ptdisposicao",
                    "Estou à disposição para qualquer dúvida.",
                    "I am available for any questions.",
                ),
                (";ptatenciosamente", f"Atenciosamente,\n{N}", "Yours sincerely (Brazil)."),
                (";ptcordialmente", f"Cordialmente,\n{N}", "Regards."),
                (
                    ";ptcumprimentos",
                    f"Com os melhores cumprimentos,\n{N}",
                    "Best regards (Portugal).",
                ),
                (";ptabracos", f"Abraços,\n{N}", "Hugs: friendly (Brazil)."),
            ],
        ),
        (
            "Celebrations",
            [
                (";ptaniversario", "Feliz aniversário!", "Happy birthday!"),
                (";ptnatal", "Feliz Natal!", "Merry Christmas!"),
                (";ptanonovo", "Feliz Ano Novo!", "Happy New Year!"),
                (";ptparabens", "Parabéns!", "Congratulations!"),
            ],
        ),
        (
            "Common accented words",
            [
                (";ptnao", "não", "No; not."),
                (";ptvoce", "você", "You."),
                (";pttambem", "também", "Also."),
                (";ptinformacao", "informação", "Information."),
                (";ptportugues", "português", "Portuguese."),
                (";ptcoracao", "coração", "Heart."),
                (
                    ";ptacao",
                    "ação",
                    "Action (Portugal writes ação too since the 1990 spelling agreement).",
                ),
                (";ptentao", "então", "So; then."),
                (";ptmae", "mãe", "Mother."),
                (";ptirma", "irmã", "Sister."),
                (";ptpao", "pão", "Bread."),
                (";ptja", "já", "Already."),
                (";ptesta", "está", "Is (estar)."),
                (";ptlicao", "lição", "Lesson."),
                (";ptmusica", "música", "Music."),
                (";ptonibus", "ônibus", "Bus (Brazil; Portugal says autocarro)."),
                (";ptpossivel", "possível", "Possible."),
                (";ptduvida", "dúvida", "Question; doubt."),
                (";ptsaopaulo", "São Paulo", "The city and state."),
            ],
        ),
    ],
)

italian = Pack(
    key="italian",
    name="Italian phrases and words",
    description="Greetings, courtesy, email openings and closings, celebrations, the days of the week and common accented words in Italian.",
    who="Italian speakers on an English keyboard, learners, teachers, and anyone writing to Italian-speaking contacts.",
    convention="`;it` and the phrase without accents or spaces: `;itgrazie`, `;itperche`.",
    intro=(
        "Italian accents fall on the last letter. Most are grave (città, più, così), but perché, "
        "poiché and benché take an acute é, and the entries spell each one correctly."
    ),
    groups=[
        (
            "Greetings",
            [
                (";itciao", "Ciao", "Hi; bye (informal)."),
                (";itbuongiorno", "Buongiorno", "Good morning, hello."),
                (";itbuonasera", "Buonasera", "Good evening."),
                (";itbuonanotte", "Buonanotte", "Good night."),
                (";itcomesta", "Come sta?", "How are you? (formal)"),
                (";itcomeva", "Come va?", "How is it going?"),
                (";itpiacere", "Piacere.", "Pleased to meet you."),
                (";itarrivederci", "Arrivederci.", "Goodbye."),
                (";itapresto", "A presto.", "See you soon."),
                (";itadomani", "A domani.", "See you tomorrow."),
            ],
        ),
        (
            "Courtesy",
            [
                (";itgrazie", "Grazie mille.", "Thank you very much."),
                (";itprego", "Prego.", "You are welcome."),
                (";itperfavore", "per favore", "Please."),
                (";itscusi", "Scusi.", "Excuse me (formal)."),
                (";itmidispiace", "Mi dispiace.", "I am sorry."),
                (";itdinulla", "Di nulla.", "It was nothing."),
            ],
        ),
        (
            "Email and letters",
            [
                (
                    ";itgentile",
                    "${choice:Saluto|Gentile|Gentilissima|Gentilissimo} ${field:Nome},",
                    "Dear (formal).",
                ),
                (";itegregio", "Egregio ${field:Nome},", "Dear (very formal, to a man)."),
                (
                    ";itinallegato",
                    "In allegato trova ${field:Documento}.",
                    "Attached you will find.",
                ),
                (
                    ";itdisposizione",
                    "Resto a disposizione per qualsiasi chiarimento.",
                    "I remain available for any clarification.",
                ),
                (
                    ";itattesa",
                    "In attesa di un Suo cortese riscontro, ",
                    "Awaiting your kind reply.",
                ),
                (";itcordiali", f"Cordiali saluti,\n{N}", "Kind regards."),
                (";itdistinti", f"Distinti saluti,\n{N}", "Yours faithfully (formal)."),
                (";itunsaluto", f"Un saluto,\n{N}", "Regards (friendly)."),
            ],
        ),
        (
            "Celebrations",
            [
                (";itcompleanno", "Buon compleanno!", "Happy birthday!"),
                (";itauguri", "Tanti auguri!", "Best wishes!"),
                (";itnatale", "Buon Natale!", "Merry Christmas!"),
                (";itannonuovo", "Felice anno nuovo!", "Happy New Year!"),
                (";itcomplimenti", "Complimenti!", "Well done!"),
            ],
        ),
        (
            "Days with accents",
            [
                (";itlunedi", "lunedì", "Monday."),
                (";itmartedi", "martedì", "Tuesday."),
                (";itmercoledi", "mercoledì", "Wednesday."),
                (";itgiovedi", "giovedì", "Thursday."),
                (";itvenerdi", "venerdì", "Friday."),
            ],
        ),
        (
            "Common accented words",
            [
                (";itperche", "perché", "Why; because (acute accent)."),
                (";itpoiche", "poiché", "Since (acute accent)."),
                (";itbenche", "benché", "Although (acute accent)."),
                (";itpiu", "più", "More."),
                (";itcitta", "città", "City."),
                (";itgia", "già", "Already."),
                (";itcosi", "così", "So; like this."),
                (";itcaffe", "caffè", "Coffee."),
                (";ituniversita", "università", "University."),
                (";itpero", "però", "But."),
                (";itcio", "ciò", "That."),
                (";itpuo", "può", "Can (he, she, you formal)."),
                (";itquantita", "quantità", "Quantity."),
                (";itliberta", "libertà", "Freedom."),
            ],
        ),
    ],
    notes="- The single letter è (is) is `;egrave` in the Accented letters pack.",
)

PACKS = [spanish, french, german, portuguese, italian]
