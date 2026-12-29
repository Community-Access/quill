from framework import Pack

podcast = Pack(
    key="podcast-and-radio",
    name="Podcast and internet radio",
    description="Show notes, chapters, intros and outros, transcript conventions, and on-air lines for internet radio.",
    who="Podcast hosts and producers, internet radio presenters, and people who write transcripts.",
    convention="`;pd` and a short word: `;pdshownotes`, `;pdnowplaying`.",
    intro="The show name, host name and website are remembered after the first time, so the intro and outro fill themselves in.",
    groups=[
        (
            "Show notes and episodes",
            [
                (
                    ";pdshownotes",
                    "${field:Show name; remember}, episode ${field:Episode number}: ${field:Episode title}\n\n${area:Summary}\n\nIn this episode:\n- ${cursor}\n\nLinks:\n- \n\nTranscript: ${field:Transcript address=https://}\n",
                    "Show notes.",
                ),
                (
                    ";pdepisode",
                    "Episode ${field:Episode number}: ${field:Episode title}",
                    "Episode title line.",
                ),
                (
                    ";pdchapterlist",
                    "Chapters:\n00:00 Introduction\n${cursor}",
                    "Start of a chapter list.",
                ),
                (
                    ";pdchapterline",
                    "${field:Time, such as 12:34} ${field:Chapter title}",
                    "One chapter.",
                ),
                (
                    ";pdguest",
                    "${field:Guest name} is ${field:Who they are}. Find ${field:Guest name} at ${field:Guest link}.",
                    "Guest bio.",
                ),
                (";pdrecorded", "Recorded on ${date}.", "Recording date."),
                (
                    ";pdcontent",
                    "Content note: this episode discusses ${field:Topics}.",
                    "Content note.",
                ),
                (
                    ";pdlicense",
                    'Music: "${field:Track}" by ${field:Artist}, licensed under ${field:License, such as CC BY 4.0}.',
                    "Music credit.",
                ),
                (";pdrss", "RSS feed: ${field:Feed address=https://}", "Feed address."),
            ],
        ),
        (
            "On the air",
            [
                (
                    ";pdintro",
                    "Welcome to ${field:Show name; remember}, the show about ${field:Topic; remember}. I'm ${field:Host name; remember}.",
                    "Opening script.",
                ),
                (
                    ";pdoutro",
                    "Thanks for listening to ${field:Show name; remember}. If you enjoyed this episode, please share it with a friend. Show notes and a full transcript are at ${field:Website; remember}.",
                    "Closing script.",
                ),
                (";pdsubscribe", "Subscribe wherever you get your podcasts.", "Call to subscribe."),
                (
                    ";pdreview",
                    "If you have a moment, a rating or review helps new listeners find the show.",
                    "Ask for reviews.",
                ),
                (
                    ";pdfeedback",
                    "Send us your feedback at ${field:Email; remember}.",
                    "Feedback address.",
                ),
                (
                    ";pdsponsor",
                    "This episode is supported by ${field:Sponsor}. ${cursor}",
                    "Sponsor read.",
                ),
                (
                    ";pdtranscript",
                    "A full transcript of this episode is at ${field:Transcript address=https://}.",
                    "Transcript notice.",
                ),
            ],
        ),
        (
            "Internet radio",
            [
                (
                    ";pdnowplaying",
                    'Now playing: "${field:Title}" by ${field:Artist}',
                    "Now playing.",
                ),
                (";pdupnext", 'Coming up next: "${field:Title}" by ${field:Artist}', "Up next."),
                (
                    ";pdstationid",
                    "You're listening to ${field:Station name; remember}, ${field:Station slogan; remember}.",
                    "Station identification.",
                ),
                (
                    ";pdschedule",
                    "${field:Show name} airs ${field:Day and time} on ${field:Station name; remember}.",
                    "Schedule line.",
                ),
                (
                    ";pdlive",
                    "We're live! Listen at ${field:Stream address=https://}",
                    "Going live.",
                ),
                (
                    ";pdrequest",
                    'Song request: "${field:Title}" by ${field:Artist}, for ${field:Dedicated to}.',
                    "A listener request.",
                ),
            ],
        ),
        (
            "Transcript conventions",
            [
                (";pdspeaker", "${field:Speaker name}: ", "Speaker label."),
                (";pdtimestamp", "[${field:Time, such as 12:34}]", "Timestamp."),
                (";pdcrosstalk", "[crosstalk]", "People talking at once."),
                (
                    ";pdinaudible",
                    "[inaudible ${field:Time, such as 12:34}]",
                    "Unclear words, with the time.",
                ),
                (";pdlaughter", "[laughter]", "Laughter."),
                (";pdmusic", "[music]", "Music playing."),
                (";pdpause", "[pause]", "A long pause."),
            ],
        ),
    ],
)

ham = Pack(
    key="ham-radio",
    name="Ham radio",
    description="Q-codes, prosigns and common amateur radio abbreviations with their meanings, plus a CQ call, log line and net check-in.",
    who="Amateur radio operators, newcomers studying for a license, club newsletter writers and Elmers.",
    convention="`;am` (amateur) and the code in small letters: `;amqth`, `;am73`. Prosigns are `;amps` and the prosign: `;ampssk`.",
    intro=(
        "Each Q-code and abbreviation types the code with its meaning in brackets, the style "
        "used when explaining it to a newcomer or in a club newsletter. Q-codes are the "
        'amateur meanings; each also has a question form (QTH? means "What is your location?").'
    ),
    groups=[
        (
            "Q-codes",
            [
                (
                    ";amqrl",
                    "QRL (is this frequency in use?)",
                    "Asked before calling on a frequency.",
                ),
                (";amqrm", "QRM (interference from other stations)", "Man-made interference."),
                (";amqrn", "QRN (static, natural noise)", "Natural interference."),
                (";amqro", "QRO (high power)", "Increase power."),
                (
                    ";amqrp",
                    "QRP (low power, usually 5 watts or less)",
                    "Reduce power; low-power operating.",
                ),
                (";amqrq", "QRQ (send faster)", "Morse speed."),
                (";amqrs", "QRS (send more slowly)", "Morse speed."),
                (";amqrt", "QRT (stopping transmission, closing down)", ""),
                (";amqru", "QRU (I have nothing for you)", ""),
                (";amqrv", "QRV (I am ready)", ""),
                (";amqrx", "QRX (wait, stand by)", ""),
                (";amqrz", "QRZ (who is calling me?)", ""),
                (";amqsb", "QSB (fading signal)", ""),
                (";amqsk", "QSK (full break-in)", "CW: hearing between characters."),
                (";amqsl", "QSL (I confirm receipt)", "Also the QSL card that confirms a contact."),
                (";amqso", "QSO (a contact)", "A two-way conversation."),
                (";amqsp", "QSP (relay a message)", ""),
                (";amqst", "QST (a general call to all amateurs)", ""),
                (";amqsy", "QSY (change frequency)", ""),
                (";amqth", "QTH (location)", ""),
            ],
        ),
        (
            "Prosigns",
            [
                (";ampsar", "AR (end of message)", "Sent as one character: didahdidahdit."),
                (";ampssk", "SK (end of contact)", ""),
                (";ampskn", "KN (go ahead, named station only)", ""),
                (";ampsbk", "BK (break)", ""),
                (";ampsbt", "BT (pause, new paragraph)", "Often written as =."),
                (";ampscl", "CL (closing station, going off the air)", ""),
            ],
        ),
        (
            "Abbreviations",
            [
                (";am73", "73 (best regards)", ""),
                (";am88", "88 (love and kisses)", ""),
                (";amcq", "CQ (calling any station)", ""),
                (";amde", "DE (from; this is)", ""),
                (";amdx", "DX (a distant station)", ""),
                (";amom", "OM (old man: any male operator)", ""),
                (";amyl", "YL (young lady: any female operator)", ""),
                (";amxyl", "XYL (wife)", ""),
                (";amrst", "RST (readability, strength, tone)", "Signal report, such as 599."),
                (";amswr", "SWR (standing wave ratio)", ""),
                (";amptt", "PTT (push to talk)", ""),
                (";amht", "HT (handheld transceiver)", ""),
                (";amssb", "SSB (single sideband)", ""),
                (";amcw", "CW (continuous wave: Morse code)", ""),
                (";amft8", "FT8 (a weak-signal digital mode)", ""),
                (";amaprs", "APRS (Automatic Packet Reporting System)", ""),
                (";amares", "ARES (Amateur Radio Emergency Service)", ""),
                (";amraces", "RACES (Radio Amateur Civil Emergency Service)", ""),
                (";amarrl", "ARRL (the national association for amateur radio in the US)", ""),
                (";amelmer", "Elmer (a mentor to new hams)", ""),
            ],
        ),
        (
            "Templates",
            [
                (
                    ";amcalling",
                    "CQ CQ CQ de ${field:Your call sign; remember} ${field:Your call sign; remember} ${field:Your call sign; remember} K",
                    "A CQ call: your call sign asked once, sent three times.",
                ),
                (";amid", "This is ${field:Your call sign; remember}.", "Station identification."),
                (
                    ";amnet",
                    "This is ${field:Your call sign; remember}, ${field:Your name; remember}, in ${field:Your location; remember}, checking in with ${choice:Traffic|no traffic|traffic}.",
                    "Net check-in.",
                ),
                (
                    ";amlog",
                    "${date:yyyy-MM-dd} ${field:Time in UTC, such as 1432}Z, ${field:Station worked}, ${field:Frequency in MHz} MHz, ${choice:Mode|SSB|CW|FM|FT8|AM|RTTY}, sent ${field:Report sent=59}, received ${field:Report received=59}.",
                    "A log line.",
                ),
            ],
        ),
    ],
    notes=(
        "- `;amlog` types today's local date but asks for the UTC time; near midnight UTC the date may need changing.\n"
        "- The prosign K (go ahead, any station) is left out, because `;ampsk` would be the start of `;ampskn`.\n"
        "- The code is `;am` because `;hr` is the horizontal rule in the built-in Markdown library.\n"
        '- ARRL\'s own wording is "the national association for Amateur Radio".'
    ),
)
for _, rows in ham.groups:
    for i, (t, e, n) in enumerate(rows):
        if not n:
            rows[i] = (t, e, "The code with its meaning.")

weather = Pack(
    key="weather-terms",
    name="Weather terms",
    description="US National Weather Service alert names, weather terms and agencies spelled out, and report templates.",
    who="Weather writers and hobbyists, storm spotters, emergency communicators, teachers and listeners.",
    convention="`;wx` and a short word: `;wxtorwarn`, `;wxdewpoint`.",
    intro=(
        "Alert names are the US National Weather Service's current product names, including the "
        "renamed heat and cold products."
    ),
    groups=[
        (
            "National Weather Service alerts",
            [
                (";wxtorwatch", "Tornado Watch", "Conditions favor tornadoes."),
                (";wxtorwarn", "Tornado Warning", "A tornado is happening or imminent."),
                (";wxsvrwatch", "Severe Thunderstorm Watch", ""),
                (";wxsvrwarn", "Severe Thunderstorm Warning", ""),
                (";wxffwarn", "Flash Flood Warning", ""),
                (";wxfloodwatch", "Flood Watch", ""),
                (";wxwswatch", "Winter Storm Watch", ""),
                (";wxwswarn", "Winter Storm Warning", ""),
                (";wxwwadv", "Winter Weather Advisory", ""),
                (";wxblizzard", "Blizzard Warning", ""),
                (";wxicestorm", "Ice Storm Warning", ""),
                (";wxheatadv", "Heat Advisory", ""),
                (
                    ";wxheatwarn",
                    "Extreme Heat Warning",
                    "Called Excessive Heat Warning until 2025.",
                ),
                (";wxcoldwarn", "Extreme Cold Warning", "Replaced the Wind Chill Warning in 2024."),
                (
                    ";wxcoldadv",
                    "Cold Weather Advisory",
                    "Replaced the Wind Chill Advisory in 2024.",
                ),
                (";wxhurrwatch", "Hurricane Watch", ""),
                (";wxhurrwarn", "Hurricane Warning", ""),
                (";wxtswarn", "Tropical Storm Warning", ""),
                (";wxredflag", "Red Flag Warning", "Fire weather."),
                (";wxwindadv", "Wind Advisory", ""),
                (";wxhighwind", "High Wind Warning", ""),
                (";wxfogadv", "Dense Fog Advisory", ""),
                (";wxsps", "Special Weather Statement", ""),
                (";wxaqa", "Air Quality Alert", ""),
                (
                    ";wxwatchwarn",
                    "A watch means conditions are right for ${field:Hazard} to develop. A warning means it is happening or about to happen.",
                    "Watch and warning explained.",
                ),
            ],
        ),
        (
            "Weather terms",
            [
                (";wxdewpoint", "dew point", ""),
                (";wxhumidity", "relative humidity", ""),
                (";wxpressure", "barometric pressure", ""),
                (";wxheatindex", "heat index", "How hot it feels with humidity."),
                (";wxwindchill", "wind chill", "How cold it feels with wind."),
                (";wxgusts", "with gusts up to ${field:Speed} mph", "Wind gusts."),
                (
                    ";wxchance",
                    "${field:Percent} percent chance of ${choice:Kind|rain|showers|thunderstorms|snow}",
                    "Chance of precipitation.",
                ),
                (";wxprecip", "precipitation", ""),
                (";wxvisibility", "visibility", ""),
                (";wxinhg", "inches of mercury (inHg)", "US pressure unit."),
                (";wxhpa", "hectopascals (hPa)", "Same value as millibars."),
                (";wxriver", "atmospheric river", ""),
                (";wxderecho", "derecho", "A long-lived, widespread windstorm."),
                (";wxmicroburst", "microburst", ""),
                (";wxgraupel", "graupel", "Soft hail."),
                (";wxnoreaster", "nor'easter", ""),
                (";wxpolarvortex", "polar vortex", ""),
                (";wxelnino", "El Niño", ""),
                (";wxlanina", "La Niña", ""),
                (";wxsaffir", "Saffir-Simpson Hurricane Wind Scale", "Categories 1 to 5."),
                (";wxef", "Enhanced Fujita (EF) Scale", "Tornado ratings EF0 to EF5."),
            ],
        ),
        (
            "Agencies and systems",
            [
                (";wxnws", "National Weather Service (NWS)", ""),
                (";wxnoaa", "National Oceanic and Atmospheric Administration (NOAA)", ""),
                (";wxspc", "Storm Prediction Center (SPC)", ""),
                (";wxnhc", "National Hurricane Center (NHC)", ""),
                (";wxnwr", "NOAA Weather Radio All Hazards (NWR)", ""),
                (
                    ";wxsame",
                    "Specific Area Message Encoding (SAME)",
                    "The codes weather radios use for areas.",
                ),
                (";wxwea", "Wireless Emergency Alerts (WEA)", "Alerts sent to phones."),
                (";wxeas", "Emergency Alert System (EAS)", "Alerts on broadcast radio and TV."),
                (";wxskywarn", "SKYWARN storm spotter", "NWS volunteer spotter program."),
                (";wxmetar", "Meteorological Aerodrome Report (METAR)", "Airport observation."),
                (";wxtaf", "Terminal Aerodrome Forecast (TAF)", "Airport forecast."),
                (";wxmetoffice", "Met Office", "The UK national weather service."),
                (";wxeccc", "Environment and Climate Change Canada (ECCC)", ""),
            ],
        ),
        (
            "Templates",
            [
                (
                    ";wxreport",
                    "Weather for ${field:Place; remember} at ${time:12-hour} on ${date}: ${field:Conditions}, ${field:Temperature}°F, wind ${field:Wind}, humidity ${field:Humidity} percent.",
                    "A current conditions line.",
                ),
                (
                    ";wxspotter",
                    "Spotter report: ${choice:Hazard|hail|tornado|funnel cloud|wind damage|flooding|heavy snow} at ${field:Location} at ${time:12-hour}. ${field:Details, such as hail size or wind speed}.",
                    "A storm spotter report.",
                ),
            ],
        ),
    ],
    notes=(
        "- Please check the two renames against weather.gov before publishing: Excessive Heat to Extreme Heat (2025), and the wind chill products to Extreme Cold Warning and Cold Weather Advisory (October 2024). I am confident of both but they are recent.\n"
        "- `;wxreport` uses °F; change it to °C for use outside the US."
    ),
)
for _, rows in weather.groups:
    for i, (t, e, n) in enumerate(rows):
        if not n:
            rows[i] = (t, e, "The term.")

music = Pack(
    key="music-terms",
    name="Music terms",
    description="Italian tempo, dynamics and expression terms spelled correctly, score directions, and music symbols.",
    who="Musicians, music students and teachers, braille music readers, and anyone writing program notes.",
    convention="`;ms` and the term without spaces: `;msallegro`, `;msdacapo`. Symbols are `;ms` and the name: `;msflat`.",
    intro=(
        "The symbols (♭, ♯ and the rest) expand the moment the last letter is typed and work "
        "inside a word, so `B;msflat` gives B♭. Some screen readers say nothing for the musical "
        "symbols outside the basic set; the note gives each one's name."
    ),
    symbol_triggers=(
        ";msflat",
        ";mssharp",
        ";msnatural",
        ";msquarter",
        ";mseighth",
        ";msbeamed",
        ";msgclef",
        ";msfclef",
        ";mssignsegno",
        ";mssigncoda",
        ";mssignfermata",
    ),
    groups=[
        (
            "Tempo",
            [
                (";mslargo", "largo", "Very slow and broad."),
                (";mslento", "lento", "Slow."),
                (";msadagio", "adagio", "Slow, at ease."),
                (";msandante", "andante", "At a walking pace."),
                (";msmoderato", "moderato", "Moderate."),
                (";msallegretto", "allegretto", "Moderately fast."),
                (";msallegro", "allegro", "Fast, lively."),
                (";msvivace", "vivace", "Lively."),
                (";mspresto", "presto", "Very fast."),
                (";msprestissimo", "prestissimo", "As fast as possible."),
                (";msaccelerando", "accelerando", "Getting faster (accel.)."),
                (";msritardando", "ritardando", "Slowing down (rit.)."),
                (";msrallentando", "rallentando", "Slowing down (rall.)."),
                (";msatempo", "a tempo", "Back to the original speed."),
                (";msrubato", "rubato", "Flexible tempo."),
                (";msfermata", "fermata", "Hold the note."),
            ],
        ),
        (
            "Dynamics",
            [
                (";mspianissimo", "pianissimo", "Very soft (pp)."),
                (";mspiano", "piano", "Soft (p)."),
                (";msmezzopiano", "mezzo-piano", "Moderately soft (mp)."),
                (";msmezzoforte", "mezzo-forte", "Moderately loud (mf)."),
                (";msforte", "forte", "Loud (f)."),
                (";msfortissimo", "fortissimo", "Very loud (ff)."),
                (";mssforzando", "sforzando", "A sudden strong accent (sfz)."),
                (";mscrescendo", "crescendo", "Getting louder (cresc.)."),
                (";msdecrescendo", "decrescendo", "Getting softer (decresc.)."),
                (";msdiminuendo", "diminuendo", "Getting softer (dim.)."),
            ],
        ),
        (
            "Articulation and expression",
            [
                (";msstaccato", "staccato", "Short and detached."),
                (";mslegato", "legato", "Smoothly connected."),
                (";mstenuto", "tenuto", "Held for full value."),
                (";msmarcato", "marcato", "Marked, accented."),
                (";mspizzicato", "pizzicato", "Plucked (pizz.)."),
                (";msarco", "arco", "With the bow."),
                (";msglissando", "glissando", "Sliding between pitches."),
                (";mstremolo", "tremolo", "Rapidly repeated."),
                (";mssordino", "con sordino", "With a mute."),
                (";msdolce", "dolce", "Sweetly."),
                (";mscantabile", "cantabile", "In a singing style."),
                (";msconbrio", "con brio", "With vigor."),
                (";msespressivo", "espressivo", "Expressively."),
                (";mssottovoce", "sotto voce", "In an undertone."),
                (";mstutti", "tutti", "Everyone plays."),
            ],
        ),
        (
            "Score directions",
            [
                (";msdacapo", "da capo", "From the beginning (D.C.)."),
                (";msdalsegno", "dal segno", "From the sign (D.S.)."),
                (";msdcalfine", "D.C. al Fine", "From the beginning to Fine."),
                (";msdsalcoda", "D.S. al Coda", "From the sign to the coda."),
                (";mscoda", "coda", "Closing section."),
                (";msfine", "Fine", "The end."),
            ],
        ),
        (
            "Symbols",
            [
                (";msflat", "♭", "Flat."),
                (";mssharp", "♯", "Sharp."),
                (";msnatural", "♮", "Natural."),
                (";msquarter", "♩", "Quarter note (UK: crotchet)."),
                (";mseighth", "♪", "Eighth note (UK: quaver)."),
                (";msbeamed", "♫", "Beamed eighth notes."),
                (";msgclef", "𝄞", "Treble clef (G clef)."),
                (";msfclef", "𝄢", "Bass clef (F clef)."),
                (";mssignsegno", "𝄋", "Segno sign."),
                (";mssigncoda", "𝄌", "Coda sign."),
                (";mssignfermata", "𝄐", "Fermata sign."),
            ],
        ),
    ],
    notes="- The code is `;ms` rather than `;mu` because `;mu` is the start of `;music` in the built-in Folders library.",
)

PACKS = [podcast, ham, weather, music]
