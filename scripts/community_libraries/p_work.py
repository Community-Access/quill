from framework import Pack

dates = Pack(
    key="dates-and-times",
    name="Dates and times",
    description="Today's date in US, UK and ISO styles, the time, timestamps, and dates worked out from today such as next Monday.",
    who="Everyone: email, logs, forms, journals and file names.",
    convention="`;dt` and a short word: `;dtiso`, `;dtnextmon`.",
    intro=(
        "Every date is worked out at the moment the entry expands, using Inkwell's date "
        "variables (user guide section 6b). The examples in the notes are for Tuesday, "
        "December 29, 2026 at 2:30 in the afternoon."
    ),
    groups=[
        (
            "Today",
            [
                (";dttoday", "${date}", "Long date: December 29, 2026."),
                (
                    ";dtiso",
                    "${date:yyyy-MM-dd}",
                    "ISO 8601: 2026-12-29. Sorts correctly in file names.",
                ),
                (";dtnumus", "${date:MM/dd/yyyy}", "US numeric: 12/29/2026."),
                (";dtnumuk", "${date:dd/MM/yyyy}", "UK and most of the world: 29/12/2026."),
                (
                    ";dtwordus",
                    "${date:dddd, MMMM d, yyyy}",
                    "US with weekday: Tuesday, December 29, 2026.",
                ),
                (
                    ";dtworduk",
                    "${date:dddd d MMMM yyyy}",
                    "UK with weekday: Tuesday 29 December 2026.",
                ),
                (";dtday", "${date:dddd}", "The weekday: Tuesday."),
                (";dtyear", "${year}", "The year: 2026."),
            ],
        ),
        (
            "The time",
            [
                (";dtclock12", "${time:12-hour}", "12-hour clock: 2:30 PM."),
                (";dtclock24", "${time:24-hour}", "24-hour clock: 14:30."),
                (";dtstamp", "${date:yyyy-MM-dd} ${time:24-hour}", "Timestamp: 2026-12-29 14:30."),
                (
                    ";dtnow",
                    "${date}, ${time:12-hour}",
                    "Date and time: December 29, 2026, 2:30 PM.",
                ),
                (";dtinhour", "${time+1h:12-hour}", "An hour from now: 3:30 PM."),
            ],
        ),
        (
            "Days from today",
            [
                (
                    ";dttomorrow",
                    "${date:tomorrow:dddd, MMMM d}",
                    "Tomorrow: Wednesday, December 30.",
                ),
                (
                    ";dtyesterday",
                    "${date:yesterday:dddd, MMMM d}",
                    "Yesterday: Monday, December 28.",
                ),
                (
                    ";dtnextmon",
                    "${date:next monday:dddd, MMMM d}",
                    "Next Monday: Monday, January 4.",
                ),
                (
                    ";dtnextfri",
                    "${date:next friday:dddd, MMMM d}",
                    "Next Friday: Friday, January 1.",
                ),
                (";dtweek", "${date+7d:dddd, MMMM d}", "A week from today: Tuesday, January 5."),
                (
                    ";dt2work",
                    "${date+2 workdays:dddd, MMMM d}",
                    "Two working days ahead: Thursday, December 31.",
                ),
                (
                    ";dt5work",
                    "${date+5 workdays:dddd, MMMM d}",
                    "Five working days ahead: Tuesday, January 5.",
                ),
                (";dtmonth", "${date+1m:MMMM d, yyyy}", "A month from today: January 29, 2027."),
            ],
        ),
        (
            "Phrases",
            [
                (";dtasof", "As of ${date:MMMM d, yyyy}, ", "Start of a dated statement."),
                (";dtupdated", "Last updated: ${date}", "Document footer."),
                (
                    ";dtlog",
                    "## ${date:yyyy-MM-dd}, ${date:dddd}\n\n${cursor}",
                    "A journal or log heading in Markdown.",
                ),
                (
                    ";dtcopyright",
                    "© ${year} ${field:Owner; remember}",
                    "Copyright line with this year.",
                ),
                (
                    ";dtdue",
                    "Due ${datefield:Due date=+7d}",
                    "Asks for a due date, starting a week ahead.",
                ),
            ],
        ),
    ],
    notes=(
        "- Working days skip Saturday and Sunday only; public holidays are not known to Inkwell.\n"
        "- `;dtnextfri` on a Friday gives the Friday a week later, which is how `next friday` is defined in Inkwell."
    ),
)

S = "${field:Student name; remember}"

meetings = Pack(
    key="meetings",
    name="Meeting notes and agendas",
    description="An agenda, meeting notes, action items, invitations and the sentences that make a meeting accessible.",
    who="Anyone who chairs, minutes or organizes meetings, in person or online.",
    convention="`;mt` and a short word: `;mtagenda`, `;mtaction`.",
    groups=[
        (
            "Templates",
            [
                (
                    ";mtagenda",
                    "Agenda: ${field:Meeting name}\nDate: ${datefield:Date}\nTime: ${field:Time}\nWhere: ${field:Place or link}\n\n1. Welcome and introductions\n2. ${cursor}\n3. Any other business\n4. Date of the next meeting\n",
                    "An agenda.",
                ),
                (
                    ";mtnotes",
                    "Meeting notes: ${field:Meeting name}\nDate: ${date}\nPresent: ${field:Who was there}\nApologies: ${field:Who sent apologies=None}\nNotes by: ${field:Your name; remember}\n\nDecisions\n- \n\nAction items\n- \n\nNotes\n${cursor}\n",
                    "Meeting notes, dated today.",
                ),
                (
                    ";mtrecap",
                    "Thank you all for coming. A short summary of what we agreed:\n\n${area:Summary}\n\nAction items:\n\n${area:Action items}\n",
                    "Follow-up email.",
                ),
            ],
        ),
        (
            "Lines for the notes",
            [
                (
                    ";mtaction",
                    "Action: ${field:Who} to ${field:Do what} by ${datefield:By when=+7d}.",
                    "An action item with an owner and a date.",
                ),
                (";mtdecision", "Decision: ${cursor}", "A decision."),
                (";mtpresent", "Present: ${cursor}", "Who was there."),
                (";mtapologies", "Apologies: ${cursor}", "Who could not come."),
                (";mtaob", "Any other business", "Agenda item."),
                (";mtparking", "Parking lot (to discuss later): ${cursor}", "An item set aside."),
                (
                    ";mtnext",
                    "Next meeting: ${datefield:Date=+7d} at ${field:Time}.",
                    "Next meeting.",
                ),
            ],
        ),
        (
            "Invitations and changes",
            [
                (
                    ";mtinvite",
                    "You are invited to ${field:Meeting name} on ${datefield:Date} at ${field:Time} (${field:Time zone=Eastern Time}). Join here: ${field:Link}\n\nThe agenda is below.\n\n${cursor}",
                    "An invitation.",
                ),
                (
                    ";mtreschedule",
                    "I need to move our meeting on ${field:Original date}. Would ${field:New date and time} work instead?",
                    "Rescheduling.",
                ),
                (
                    ";mtdecline",
                    "Thank you for the invitation. I am not able to attend on ${field:Date}, but please send me the notes.",
                    "Declining.",
                ),
            ],
        ),
        (
            "Making the meeting accessible",
            [
                (
                    ";mtaccess",
                    "If you need an accommodation to take part, such as captions, a sign language interpreter or the documents in advance, please let me know by ${field:Date}.",
                    "Invite accommodation requests.",
                ),
                (
                    ";mtdocs",
                    "The documents for this meeting are attached as accessible Word files. Please tell me if you need another format.",
                    "Accessible documents.",
                ),
                (
                    ";mtcaptions",
                    "Captions are available in this meeting. To turn them on, ${field:How to turn them on}.",
                    "Captions notice.",
                ),
                (
                    ";mtrecording",
                    "This meeting is being recorded. Please say now if you have any concerns.",
                    "Recording notice.",
                ),
                (
                    ";mtdescribe",
                    "For anyone listening, I will describe what is on the screen as I go.",
                    "Describing shared slides.",
                ),
                (
                    ";mtnames",
                    "Please say your name before you speak, so everyone knows who is talking.",
                    "Helps listeners and captioners.",
                ),
            ],
        ),
    ],
)

jobs = Pack(
    key="job-search",
    name="Job search and cover letters",
    description="A cover letter, thank-you and follow-up messages, offer replies, a resignation letter and interview phrases.",
    who="Job seekers, students, career and employment counselors, and vocational rehabilitation staff.",
    convention="`;jb` and a short word: `;jbcover`, `;jbthanks`.",
    intro="Your name is remembered after the first time, so every letter after the first signs itself.",
    groups=[
        (
            "Letters",
            [
                (
                    ";jbcover",
                    "Dear ${field:Hiring manager's name=Hiring Manager},\n\nI am writing to apply for the ${field:Job title} position at ${field:Company}, which I saw on ${field:Where you saw it}. ${cursor}\n\nThank you for considering my application. I would welcome the chance to discuss how I could contribute to ${field:Company}.\n\nSincerely,\n${field:Your name; remember}",
                    "A cover letter.",
                ),
                (
                    ";jbthanks",
                    "Dear ${field:Interviewer's name},\n\nThank you for taking the time to meet with me on ${field:Day} about the ${field:Job title} role. I enjoyed learning about ${field:Something you discussed}, and I am even more interested in joining ${field:Company}.\n\nPlease let me know if you need anything else from me.\n\nBest regards,\n${field:Your name; remember}",
                    "Thank you after an interview.",
                ),
                (
                    ";jbfollow",
                    "Dear ${field:Name},\n\nI applied for the ${field:Job title} position on ${field:Date applied} and wanted to confirm that my application arrived. I am still very interested in the role and happy to provide anything else you need.\n\nBest regards,\n${field:Your name; remember}",
                    "Following up on an application.",
                ),
                (
                    ";jbaccept",
                    "Dear ${field:Name},\n\nThank you for offering me the position of ${field:Job title}. I am delighted to accept, and I look forward to starting on ${field:Start date}.\n\nBest regards,\n${field:Your name; remember}",
                    "Accepting an offer.",
                ),
                (
                    ";jbdecline",
                    "Dear ${field:Name},\n\nThank you for offering me the position of ${field:Job title}. After careful thought, I have decided to decline. I appreciated the time you and the team gave me, and I hope our paths cross again.\n\nBest regards,\n${field:Your name; remember}",
                    "Declining an offer.",
                ),
                (
                    ";jbresign",
                    "Dear ${field:Manager's name},\n\nPlease accept this letter as notice of my resignation from my position as ${field:Job title}. My last day will be ${field:Last day}.\n\nThank you for the opportunities I have had here. I will do everything I can to make the handover smooth.\n\nSincerely,\n${field:Your name; remember}",
                    "Resignation letter.",
                ),
                (
                    ";jbreference",
                    "Dear ${field:Name},\n\nI am applying for a ${field:Job title} role and wondered whether you would be willing to act as a reference for me. I enjoyed working with you at ${field:Where}, and I think you could speak to ${field:What they could speak to}.\n\nThank you,\n${field:Your name; remember}",
                    "Asking for a reference.",
                ),
                (
                    ";jbconnect",
                    "Hello ${field:Name}, I am ${field:Your role or field} and I admire your work on ${field:Their work}. I would value connecting and learning from your experience.",
                    "Networking message.",
                ),
            ],
        ),
        (
            "Phrases",
            [
                (
                    ";jbskills",
                    "In my current role as ${field:Current role} at ${field:Current employer}, I ${cursor}",
                    "Experience sentence.",
                ),
                (";jbexcited", "I was excited to see this role because ${cursor}", "Why this job."),
                (
                    ";jbavail",
                    "I am available for an interview on ${field:Days and times}.",
                    "Availability.",
                ),
                (
                    ";jbaccom",
                    "For the interview, I would like to request an accommodation: ${field:What you need, such as the documents in advance or an accessible format}.",
                    "Interview accommodation request.",
                ),
                (
                    ";jbsalary",
                    "My salary expectation is in the range of ${field:Range}, depending on the full benefits package.",
                    "Salary range.",
                ),
                (";jbrefs", "References are available on request.", "End of a résumé."),
                (";jbresume", "résumé", "Correctly accented."),
                (
                    ";jbsummary",
                    "${field:Job title} with ${field:Number} years of experience in ${field:Field}. ${cursor}",
                    "Résumé summary line.",
                ),
                (
                    ";jbstar",
                    "Situation: ${cursor}\nTask: \nAction: \nResult: ",
                    "STAR outline for interview answers.",
                ),
            ],
        ),
    ],
    notes='- "Résumé" is US usage; UK and Ireland usually say CV (curriculum vitae).',
)

teacher = Pack(
    key="teacher-comments",
    name="Teacher comments",
    description="Report card comments, marking feedback and notes to families, with the student's name asked once and remembered.",
    who="Teachers, teachers of students with visual impairments, tutors and teaching assistants.",
    convention="`;tc` and a short word: `;tcprogress`, `;tcglow`.",
    intro=(
        'The comments use the student\'s name, never "he" or "she", so they work for every '
        "student. The name is remembered, so a run of comments for one student asks once and "
        "then offers the same name; type a new name for the next student."
    ),
    groups=[
        (
            "Strengths",
            [
                (
                    ";tcprogress",
                    f"{S} has made excellent progress in ${{field:Subject}} this term.",
                    "Progress.",
                ),
                (";tceffort", f"{S} works hard and puts real effort into every task.", "Effort."),
                (
                    ";tcparticipates",
                    f"{S} takes an active part in class discussions and shares thoughtful ideas.",
                    "Participation.",
                ),
                (";tckind", f"{S} is kind and helpful to classmates.", "Kindness."),
                (
                    ";tcindependent",
                    f"{S} works well independently and manages time well.",
                    "Independence.",
                ),
                (
                    ";tcgroup",
                    f"{S} works well in a group, listens to others and contributes fairly.",
                    "Group work.",
                ),
                (";tccreative", f"{S} shows creativity and original thinking.", "Creativity."),
                (";tcreading", f"{S} reads with growing fluency and understanding.", "Reading."),
                (";tcwriting", f"{S}'s writing is well organized and clear.", "Writing."),
                (
                    ";tcunderstands",
                    f"{S} has a secure understanding of ${{field:Topic}}.",
                    "Understanding of a topic.",
                ),
                (
                    ";tcquestions",
                    f"{S} asks thoughtful questions that deepen the discussion.",
                    "Curiosity.",
                ),
                (";tcleader", f"{S} shows leadership and is a good role model.", "Leadership."),
                (
                    ";tcimproved",
                    f"{S}'s ${{field:Area}} has improved noticeably since the start of the year.",
                    "Improvement.",
                ),
            ],
        ),
        (
            "Next steps",
            [
                (
                    ";tchomework",
                    f"{S} would benefit from completing homework more consistently.",
                    "Homework.",
                ),
                (
                    ";tcfocus",
                    f"{S} is encouraged to stay focused during independent work.",
                    "Focus.",
                ),
                (
                    ";tccheck",
                    f"{S} should take time to check work carefully before handing it in.",
                    "Checking work.",
                ),
                (
                    ";tcask",
                    f"{S} is encouraged to ask for help when something is unclear.",
                    "Asking for help.",
                ),
                (
                    ";tcorganize",
                    f"{S} would benefit from keeping notes and materials better organized.",
                    "Organization.",
                ),
                (
                    ";tcreadhome",
                    f"Reading at home for ${{field:Minutes=20}} minutes a day would help {S} build fluency.",
                    "Reading at home.",
                ),
                (
                    ";tcpractice",
                    f"Regular practice of ${{field:Skill}} at home would help {S} build confidence.",
                    "Practice.",
                ),
                (
                    ";tcshare",
                    f"{S} has good ideas and is encouraged to share them in class more often.",
                    "Speaking up.",
                ),
                (";tcontime", f"{S} is encouraged to hand work in on time.", "Deadlines."),
                (";tcgoal", f"Next term, {S}'s goal is to ${{field:Goal}}.", "A goal."),
            ],
        ),
        (
            "Vision and access skills",
            [
                (
                    ";tcbraille",
                    f"{S} is reading braille with growing speed and accuracy.",
                    "Braille reading.",
                ),
                (
                    ";tcat",
                    f"{S} is becoming more independent with ${{field:Assistive technology, such as a screen reader}}.",
                    "Assistive technology skills.",
                ),
                (
                    ";tcadvocacy",
                    f"{S} is learning to ask for accommodations and for materials in accessible formats.",
                    "Self-advocacy.",
                ),
                (
                    ";tctravel",
                    f"{S} is traveling more independently around the school.",
                    "Orientation and mobility.",
                ),
            ],
        ),
        (
            "Marking feedback",
            [
                (";tcgood", "Good work. ${cursor}", "Short praise."),
                (";tcexcellent", "Excellent work!", "Strong praise."),
                (
                    ";tcevidence",
                    "Good point. Can you support it with evidence from the text?",
                    "Ask for evidence.",
                ),
                (
                    ";tcworking",
                    "Show your working, so I can see how you reached the answer.",
                    "Math working (UK and US).",
                ),
                (";tcexpand", "Can you expand on this idea?", "Ask for more."),
                (";tccite", "Remember to cite your sources.", "Citations."),
                (
                    ";tcredo",
                    "Please correct this and hand it in again by ${datefield:By=+7d}.",
                    "Resubmission with a date.",
                ),
                (";tcseeme", "Please see me about this assignment.", "Talk in person."),
                (";tcscore", "Score: ${field:Score} out of ${field:Out of}. ${cursor}", "A score."),
                (
                    ";tcglow",
                    "Glow: ${field:What went well}\nGrow: ${field:What to work on next}",
                    "Glow and grow feedback.",
                ),
            ],
        ),
        (
            "To families",
            [
                (
                    ";tcparent",
                    "Dear ${field:Parent or guardian's name},\n\nI am writing to let you know ${cursor}\n\nPlease contact me if you have any questions.\n\nKind regards,\n${field:Your name; remember}",
                    "A note home.",
                ),
                (
                    ";tcnews",
                    f"I wanted to share some good news about {S}: ${{cursor}}",
                    "Good news.",
                ),
                (
                    ";tcmeet",
                    f"I would like to arrange a meeting to talk about {S}'s progress. Are you available on ${{field:Days and times}}?",
                    "Ask to meet.",
                ),
            ],
        ),
    ],
    notes='- `;tcworking` says "show your working", which is UK wording; US teachers usually write "show your work".',
)

PACKS = [dates, meetings, jobs, teacher]
