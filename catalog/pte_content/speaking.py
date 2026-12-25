# ruff: noqa: E501
"""PTE speaking bank. Rows are (difficulty, topic, ...type-specific fields)."""

RA = {
    "mock1": [
        (
            2,
            "environment",
            "Community forests cover many of the middle hills of Nepal. Local user groups decide when firewood may be collected, how grazing is controlled and which trees can be cut. As a result, slopes that were bare forty years ago are now green again.",
        ),
        (
            3,
            "culture",
            "The old squares of the Kathmandu Valley are not museums. People still meet there each morning to buy vegetables, light lamps and exchange news, so repairing them after an earthquake means protecting daily life as well as brick and carved wood.",
        ),
        (
            3,
            "technology",
            "Mobile payments have changed how small shops do business. A customer scans a printed code, types an amount and leaves without touching cash. For the shopkeeper, the greatest benefit is often the record of every sale, which makes borrowing easier.",
        ),
        (
            4,
            "health",
            "Living at high altitude alters the body in several ways. Breathing becomes deeper, the heart works harder and, over several weeks, the blood carries more oxygen. Communities that have lived in the mountains for generations show further inherited adaptations.",
        ),
        (
            3,
            "education",
            "Students who explain an idea to a classmate usually remember it better than those who simply read it twice. Teaching forces the mind to organise information, notice gaps and find clear examples, which is why many universities now encourage study groups.",
        ),
        (
            4,
            "economy",
            "Money sent home by workers overseas supports millions of households. Economists disagree about its long-term effect: it pays for schooling and better housing, but it may also reduce the pressure to create skilled jobs within the country itself.",
        ),
    ],
    "mock2": [
        (
            3,
            "environment",
            "Glaciers act as natural reservoirs, storing water in winter and releasing it slowly through the dry months. As they shrink, rivers may first carry more water and then, some decades later, considerably less than farmers downstream depend on today.",
        ),
    ],
    "practice": [
        (
            1,
            "travel",
            "The bus to Pokhara leaves at seven in the morning. Please arrive twenty minutes early, show your ticket at the counter and keep small bags with you.",
        ),
        (
            2,
            "culture",
            "During Tihar, families clean their homes, draw colourful patterns at the door and light rows of small lamps. Children sing in the street and neighbours share sweets.",
        ),
        (
            3,
            "environment",
            "Bees are sensitive to small changes in temperature and rainfall. When flowers open earlier than usual, a colony may miss its main source of food, and nearby fruit trees will produce a smaller harvest.",
        ),
        (
            5,
            "science",
            "Although the Himalaya appears permanent, it is geologically young and still rising by several millimetres a year. Simultaneously, erosion by rivers and ice strips material from its slopes, so the height we measure reflects a continuing contest between uplift and decay.",
        ),
    ],
}

RS = {
    "mock1": [
        (1, "education", "The library closes at six on Fridays."),
        (2, "education", "Please submit your assignment before noon on Monday."),
        (2, "education", "The seminar has been moved to the second floor."),
        (3, "education", "Students must register for the field trip by Thursday."),
        (3, "science", "The results were very different from what we expected."),
        (
            3,
            "education",
            "You can borrow a laptop from the help desk near the entrance.",
        ),
        (3, "environment", "Heavy rain has delayed the opening of the mountain road."),
        (
            4,
            "education",
            "The professor will discuss the reading list at the end of the lecture.",
        ),
        (4, "health", "A balanced diet is only one part of a healthy lifestyle."),
        (
            5,
            "economy",
            "Economic growth does not always lead to an improvement in living standards.",
        ),
    ],
    "mock2": [
        (
            3,
            "education",
            "The new science building will open at the start of next term.",
        )
    ],
    "practice": [
        (1, "education", "My tutor is in the main office."),
        (1, "travel", "The next bus leaves in ten minutes."),
        (2, "education", "The exam timetable is now available online."),
        (
            3,
            "environment",
            "Solar panels provide most of the electricity for this village.",
        ),
        (
            4,
            "education",
            "All laboratory equipment must be returned before the end of the session.",
        ),
        (
            5,
            "science",
            "The evidence suggests that early intervention produces the most lasting benefits.",
        ),
    ],
}


def _chart(kind, title, x, y, unit, cats, *series):
    return {
        "chart_type": kind,
        "title": title,
        "x_label": x,
        "y_label": y,
        "unit": unit,
        "categories": cats,
        "series": [{"name": n, "values": v} for n, v in series],
    }


# (difficulty, topic, chart, key points as "synonym|synonym" groups)
DI = {
    "mock1": [
        (
            2,
            "travel",
            _chart(
                "bar",
                "Visitors to a hill town by season",
                "Season",
                "Visitors",
                "thousand",
                ["Spring", "Summer", "Autumn", "Winter"],
                ("Visitors", [42, 18, 61, 15]),
            ),
            [
                "visitors|tourists",
                "season|seasons",
                "autumn",
                "highest|largest|most|peak",
                "winter",
                "lowest|fewest|least",
                "sixty|61|sixty-one",
            ],
        ),
        (
            3,
            "energy",
            _chart(
                "line",
                "Homes with electricity, 2000 to 2020",
                "Year",
                "Homes",
                "%",
                ["2000", "2005", "2010", "2015", "2020"],
                ("Urban", [78, 85, 92, 96, 99]),
                ("Rural", [18, 33, 55, 76, 90]),
            ),
            [
                "electricity|power",
                "urban|city|cities",
                "rural|village|villages",
                "increase|increased|rose|grew|growth|rising",
                "gap|difference|narrowed",
                "2020|twenty twenty",
                "ninety|90",
            ],
        ),
        (
            3,
            "economy",
            _chart(
                "pie",
                "How a household spends its income",
                "",
                "",
                "%",
                ["Food", "Education", "Housing", "Transport", "Savings"],
                ("Share", [38, 22, 18, 12, 10]),
            ),
            [
                "household|family",
                "income|spending|spends|money",
                "food",
                "largest|biggest|most|highest",
                "education",
                "savings|saving",
                "smallest|least|lowest",
                "ten|10",
            ],
        ),
        (
            4,
            "education",
            _chart(
                "bar",
                "Study methods used by two age groups",
                "Method",
                "Students",
                "%",
                ["Videos", "Books", "Group study", "Private tutor"],
                ("Age 16-18", [64, 41, 35, 52]),
                ("Age 19-24", [71, 58, 29, 20]),
            ),
            [
                "study|studying|learning",
                "videos|video",
                "books",
                "age|younger|older",
                "tutor|tutors",
                "popular|common|highest",
                "group",
            ],
        ),
        (
            4,
            "environment",
            _chart(
                "line",
                "Average monthly rainfall",
                "Month",
                "Rainfall",
                "mm",
                ["Jan", "Mar", "May", "Jul", "Sep", "Nov"],
                ("Hills", [15, 35, 120, 370, 190, 10]),
                ("Plains", [12, 18, 75, 420, 230, 6]),
            ),
            [
                "rainfall|rain",
                "hills|hill",
                "plains|plain",
                "july|jul",
                "peak|highest|maximum",
                "november|winter|dry|lowest",
                "monsoon|summer|sharply",
            ],
        ),
    ],
    "mock2": [
        (
            3,
            "travel",
            _chart(
                "bar",
                "How students travel to college",
                "Transport",
                "Students",
                "%",
                ["Bus", "Scooter", "Walking", "Car"],
                ("Students", [46, 28, 19, 7]),
            ),
            [
                "students",
                "travel|transport",
                "bus",
                "most|highest|popular|largest",
                "scooter|motorbike",
                "walk|walking",
                "car|cars",
                "least|lowest|only",
            ],
        ),
    ],
    "practice": [
        (
            2,
            "food",
            _chart(
                "bar",
                "Cups of tea sold per day",
                "Day",
                "Cups",
                "",
                ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri"],
                ("Cups", [120, 90, 95, 110, 130, 180]),
            ),
            [
                "tea|cups",
                "sold|sales",
                "friday",
                "highest|most|peak",
                "monday",
                "lowest|fewest|least",
                "week|day",
            ],
        ),
        (
            3,
            "environment",
            _chart(
                "pie",
                "Waste collected in one city",
                "",
                "",
                "%",
                ["Organic", "Plastic", "Paper", "Glass and metal"],
                ("Share", [58, 20, 13, 9]),
            ),
            [
                "waste|rubbish|garbage",
                "organic",
                "half|majority|largest|most",
                "plastic",
                "paper",
                "glass|metal",
                "smallest|least",
            ],
        ),
        (
            4,
            "technology",
            _chart(
                "line",
                "Internet users by age group",
                "Year",
                "Users",
                "%",
                ["2012", "2015", "2018", "2021", "2024"],
                ("Under 30", [30, 52, 74, 88, 95]),
                ("Over 50", [3, 8, 19, 36, 54]),
            ),
            [
                "internet|online",
                "users|people",
                "thirty|30|young|younger",
                "fifty|50|older",
                "increase|increased|rose|grew|growth",
                "gap|difference",
                "2024",
            ],
        ),
    ],
}

# (difficulty, topic, title, turns, key points)
RL = {
    "mock1": [
        (
            3,
            "environment",
            "Lecture: suspension bridges",
            [
                (
                    "Lecturer",
                    "Let's consider something simple: the footbridge. In the hills of Nepal, a river that takes two minutes to cross by bridge can take three hours to walk around. Over the past few decades, thousands of suspension bridges have been built for walkers. Villagers usually carry the materials and provide labour, while engineers supply the design and the steel cable. The results are measurable. School attendance rises, especially during the monsoon, and mothers reach clinics sooner. What matters most, however, is ownership: because local people build and maintain the bridges, they remain in use for decades.",
                )
            ],
            [
                "bridge|bridges|footbridge",
                "river|rivers",
                "villagers|local|community",
                "school|attendance|children",
                "clinic|clinics|hospital|health",
                "maintain|maintenance|ownership",
                "engineers|cable|steel",
            ],
        ),
        (
            4,
            "science",
            "Lecture: how sleep supports memory",
            [
                (
                    "Lecturer",
                    "Why do we sleep? One answer is memory. During the day the brain gathers a huge amount of information, but it stores it in a temporary form. At night, particularly in deep sleep, the brain replays recent experiences and moves the important ones into long-term storage. In experiments, students who slept after learning a list of words remembered around twenty per cent more than those who stayed awake. So studying all night before an exam is a poor strategy. You gain a few hours of reading, but you lose the process that makes the reading last.",
                )
            ],
            [
                "sleep|sleeping",
                "memory|remember|remembered",
                "brain",
                "deep",
                "long-term|storage|stores",
                "students|experiment|experiments",
                "exam|night",
            ],
        ),
    ],
    "mock2": [
        (
            3,
            "food",
            "Lecture: growing tea in the hills",
            [
                (
                    "Lecturer",
                    "Tea grows best where nights are cool and rain is frequent, which is why the eastern hills are ideal. The bushes there grow slowly, and slow growth gives the leaf a stronger flavour. Most of the crop comes from small farms rather than large estates. These farmers used to sell fresh leaves at a low price, but many have now joined cooperatives with their own small factories. By processing the leaf themselves, they earn far more from the same field.",
                )
            ],
            [
                "tea",
                "hills|eastern",
                "cool|rain|climate",
                "slowly|slow|flavour",
                "small|farmers|farms",
                "cooperatives|cooperative|factories|factory",
                "earn|income|price",
            ],
        ),
    ],
    "practice": [
        (
            2,
            "health",
            "Lecture: washing hands",
            [
                (
                    "Lecturer",
                    "Washing your hands with soap is one of the cheapest ways to stay healthy. Soap does not simply kill germs. It loosens them from the skin so that water can carry them away. This takes about twenty seconds, which is longer than most people think. Studies in schools show that children who wash their hands before lunch miss fewer days because of stomach illness.",
                )
            ],
            [
                "hands|hand",
                "soap",
                "germs|germ",
                "twenty|seconds",
                "water",
                "school|schools|children",
                "illness|healthy|sick",
            ],
        ),
        (
            3,
            "culture",
            "Lecture: saving old songs",
            [
                (
                    "Lecturer",
                    "A song that is never recorded can disappear within a single generation. That is the concern of researchers who travel to remote villages with small recorders. They ask older singers to perform, and also to explain what the words mean and when each song was used, for example at a wedding or while planting rice. The recordings are then stored in a public archive. Young musicians have started to use them, mixing old melodies with modern instruments.",
                )
            ],
            [
                "songs|song",
                "disappear|lost",
                "researchers",
                "villages|village",
                "older|singers",
                "archive|recordings|recorded",
                "young|musicians|modern",
            ],
        ),
        (
            5,
            "science",
            "Lecture: mountains that make weather",
            [
                (
                    "Lecturer",
                    "Mountains do not merely experience weather; they create it. When moist air from the ocean meets a high range, it is forced upwards, where it cools. Cool air holds less water, so the moisture falls as heavy rain on the windward slope. By the time the air crosses the summit it is dry. This explains a striking contrast: one side of a range may be covered in dense forest while the other, only a short distance away, is almost a desert. Geographers call the dry side a rain shadow.",
                )
            ],
            [
                "mountains|mountain",
                "air",
                "rises|upwards|forced",
                "cools|cool",
                "rain|moisture",
                "dry|desert",
                "shadow",
                "forest|slope",
            ],
        ),
    ],
}

ASQ = {
    "mock1": [
        (
            1,
            "education",
            "Where do you go to borrow books?",
            ["library", "a library", "the library"],
        ),
        (2, "science", "What do we call frozen water?", ["ice"]),
        (2, "health", "Who treats problems with your teeth?", ["dentist", "a dentist"]),
        (
            3,
            "science",
            "Which part of a plant grows under the ground?",
            ["root", "roots", "the roots", "the root"],
        ),
        (
            4,
            "economy",
            "What do we call goods that a country sells to other countries?",
            ["exports", "export"],
        ),
    ],
    "mock2": [(2, "science", "How many sides does a triangle have?", ["three", "3"])],
    "practice": [
        (1, "science", "What do bees make?", ["honey"]),
        (
            1,
            "travel",
            "What do you need to show at the airport when you travel to another country?",
            ["passport", "a passport", "your passport"],
        ),
        (2, "science", "Which season comes after summer?", ["autumn", "fall"]),
        (
            3,
            "science",
            "What instrument is used to measure temperature?",
            ["thermometer", "a thermometer"],
        ),
        (
            4,
            "education",
            "What do we call a book that lists words and their meanings?",
            ["dictionary", "a dictionary"],
        ),
        (
            5,
            "science",
            "What is the process by which water turns into vapour?",
            ["evaporation"],
        ),
    ],
}

RTS = {
    "mock1": [
        (
            3,
            "education",
            "You borrowed a reference book from a classmate and have spilled tea on two of its pages. She needs the book for an exam next week. Speak to your classmate: explain what happened, apologise and suggest how you will solve the problem.",
            [
                "sorry|apologise|apologize",
                "tea|spilled|spilt",
                "book|pages",
                "exam|next week",
                "replace|buy|new copy|photocopy|copy",
                "can|could|will|let me",
            ],
        ),
        (
            4,
            "work",
            "Your team has to give a presentation tomorrow, but heavy rain has closed the road and you cannot reach the office. Call your manager: describe the situation, explain how you can still take part and say what help you need.",
            [
                "rain|road|closed",
                "presentation",
                "tomorrow",
                "online|video|call|zoom|phone",
                "send|share|slides",
                "colleague|team|someone",
                "could|would|please",
            ],
        ),
    ],
    "mock2": [
        (
            3,
            "education",
            "You are working on a group project, but one member has missed the last two meetings. Speak to him politely: say what you have noticed, ask if there is a problem and explain what the group needs from him this week.",
            [
                "noticed|missed",
                "meetings|meeting",
                "okay|problem|wrong|all right",
                "help",
                "project|group|part",
                "this week|friday|by",
                "could|please",
            ],
        ),
    ],
    "practice": [
        (
            2,
            "travel",
            "You are staying at a hotel in Pokhara and there is no hot water in your room. Call the reception desk: explain the problem and ask for a solution.",
            [
                "hot water|water",
                "room",
                "problem|working|no",
                "could|please|can",
                "fix|repair|someone|another|change",
                "hello|hi|good",
            ],
        ),
        (
            3,
            "work",
            "A friend has a job interview tomorrow and is very nervous. Give your friend some advice and encouragement.",
            [
                "interview",
                "worry|nervous|relax|calm",
                "prepare|practise|practice",
                "questions|answer",
                "early|time|sleep",
                "good luck|confident|sure|well",
            ],
        ),
        (
            4,
            "education",
            "You need two more days to finish an essay because you were ill. Speak to your lecturer: explain your situation, ask for an extension and say when you will submit the work.",
            [
                "ill|sick|unwell|fever",
                "essay|assignment",
                "extension|more time|two days|extra",
                "submit|hand in|send",
                "doctor|certificate|note",
                "could|would|please|grateful",
            ],
        ),
    ],
}

SGD = {
    "mock1": [
        (
            3,
            "education",
            "Discussion: phones in class",
            [
                (
                    "Asha",
                    "I think phones should stay in our bags during lectures. I looked around last week and half the class was scrolling.",
                ),
                (
                    "Ben",
                    "I see that, but I use mine to look up terms I don't know. If you ban phones, you also take away a useful tool.",
                ),
                (
                    "Chandra",
                    "Maybe the problem isn't the phone, it's having nothing to do. In my chemistry class we answer quiz questions on our phones, and nobody gets distracted.",
                ),
                (
                    "Asha",
                    "That's fair. So phones are fine when the lecturer plans an activity, but not the rest of the time?",
                ),
                (
                    "Ben",
                    "I could accept that. Perhaps the lecturer could say 'phones out' and 'phones away'.",
                ),
                (
                    "Chandra",
                    "Right, a clear signal. Let's suggest it to the student committee.",
                ),
            ],
            [
                "phones|phone",
                "distracted|distraction|scrolling",
                "look up|tool|useful",
                "quiz|activity|activities",
                "lecturer|teacher",
                "signal|agree|agreed|suggest",
                "ban|bags|away",
                "committee",
            ],
        ),
        (
            4,
            "environment",
            "Discussion: reducing plastic on campus",
            [
                (
                    "Maya",
                    "The canteen throws away about two thousand plastic cups a week. I'd like the college to stop selling drinks in them.",
                ),
                (
                    "Dipesh",
                    "What would people use instead? Paper cups have a plastic lining, so they aren't much better.",
                ),
                (
                    "Elena",
                    "At my last university we paid a small deposit for a steel cup and got it back when we returned it.",
                ),
                (
                    "Dipesh",
                    "That needs staff to wash the cups, though. Who pays for that?",
                ),
                (
                    "Maya",
                    "The canteen already saves money if it stops buying disposable ones. We could compare the two costs.",
                ),
                (
                    "Elena",
                    "Good idea. Let's collect the figures first, then propose a one-month trial.",
                ),
            ],
            [
                "plastic",
                "cups|cup",
                "canteen",
                "deposit|steel|return",
                "wash|washing|staff",
                "cost|costs|money|figures",
                "trial|month|propose",
                "paper",
            ],
        ),
    ],
    "mock2": [
        (
            3,
            "travel",
            "Discussion: planning a field trip",
            [
                (
                    "Nima",
                    "For the geography trip I'd suggest the lake. It's only two hours away and we can study water quality.",
                ),
                (
                    "Sara",
                    "The lake was last year's trip. What about the landslide area? It fits this term's topic better.",
                ),
                (
                    "Tom",
                    "It fits, but is it safe in July? The rain makes those slopes unstable.",
                ),
                (
                    "Nima",
                    "Then we could go to the lake now and to the landslide site in November, when it's dry.",
                ),
                (
                    "Sara",
                    "That works. I'll ask the department whether there's money for two short trips.",
                ),
            ],
            [
                "trip|trips",
                "lake",
                "water",
                "landslide",
                "safe|safety|rain|unstable",
                "november|dry",
                "department|money",
            ],
        ),
    ],
    "practice": [
        (
            2,
            "work",
            "Discussion: choosing a study time",
            [
                ("Rita", "Can we meet on Saturday mornings to study?"),
                ("Sam", "I work on Saturdays. Sunday is free for me."),
                ("Kiran", "Sunday is fine, but not too early, please."),
                ("Rita", "Ten o'clock on Sunday, then, in the library?"),
                ("Sam", "The library is closed on Sundays. Let's use the café."),
            ],
            [
                "study|meet",
                "saturday",
                "work|works",
                "sunday",
                "ten|early|morning",
                "library|closed",
                "café|cafe",
            ],
        ),
        (
            4,
            "economy",
            "Discussion: work experience or a master's degree",
            [
                (
                    "Leela",
                    "Everyone tells me to do a master's straight away, but I'd rather work for two years first.",
                ),
                (
                    "Oscar",
                    "Aren't you worried you'll never go back to studying? That happened to my brother.",
                ),
                (
                    "Pooja",
                    "Employers in my field want experience. The degree only helped my sister once she'd already worked.",
                ),
                (
                    "Oscar",
                    "In research it's different. You can't start without the degree.",
                ),
                (
                    "Leela",
                    "So it depends on the career. I'm going into marketing, so experience probably matters more.",
                ),
            ],
            [
                "master|master's|degree",
                "work|working|job",
                "experience",
                "employers|field",
                "research",
                "depends|career",
                "marketing",
                "study|studying|back",
            ],
        ),
    ],
}

ITEMS = {"RA": RA, "RS": RS, "DI": DI, "RL": RL, "ASQ": ASQ, "RTS": RTS, "SGD": SGD}
