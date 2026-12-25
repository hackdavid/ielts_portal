# ruff: noqa: E501
"""PTE listening bank. Scripts are server-only; audio is pre-generated and stored."""

# (difficulty, topic, script, key points)
SST = {
    "mock1": [
        (
            3,
            "environment",
            "Today I'd like to talk about water, and in particular about springs. In the hills, most families do not take water from rivers. They depend on small springs near the village. Over the last twenty years, many of these springs have dried up or now flow only in the rainy season. Climate is part of the story, because the rain now falls in shorter, heavier storms and runs off the surface instead of sinking into the ground. But human activity matters too. Old ponds, which once held rainwater and let it soak slowly into the soil, have been filled in to make roads. The good news is that the damage can be reversed. Where villages have dug new ponds and planted grass above the spring, the flow has returned within two or three years.",
            [
                "springs|spring",
                "water",
                "dried|drying|disappearing",
                "rain|rainfall|climate",
                "ponds|pond",
                "roads|human",
                "returned|restored|reversed|recover|villages",
            ],
        ),
    ],
    "mock2": [
        (
            3,
            "education",
            "Let me say a few words about note-taking. Many students now type their notes, and they type fast enough to write down almost every word. That sounds useful, but there is a hidden cost. When you type everything, you do not have to think about what matters. Students who write by hand are slower, so they must choose, summarise and use their own words. In tests a week later, the two groups remembered facts equally well, but the handwriting group did better on questions about ideas. My advice is not to throw away your laptop. It is to write less and think more.",
            [
                "notes|note-taking|note",
                "typing|type|laptop",
                "handwriting|hand",
                "think|choose|summarise",
                "remembered|tests|facts",
                "ideas|understanding|better",
            ],
        ),
    ],
    "practice": [
        (
            2,
            "health",
            "Good morning. This short talk is about sitting. Office workers sit for about nine hours a day, which is longer than most of us sleep. Sitting for long periods slows the blood and makes the back weak. Going to the gym in the evening helps, but it does not completely undo the damage. The best solution is simple. Stand up every half an hour, walk to the window, and drink some water. These small breaks make a real difference to your health.",
            [
                "sitting|sit",
                "office|workers",
                "back|blood",
                "gym|exercise",
                "stand|breaks|walk",
                "half|thirty|regular",
                "health",
            ],
        ),
        (
            4,
            "economy",
            "Why do so many small businesses stay small? The usual answer is a lack of money, and it is true that banks are often unwilling to lend. But when researchers gave cash to several hundred shops, only a third of them grew. The others spent the money sensibly, but they carried on exactly as before. What separated the two groups was record-keeping. Owners who wrote down their sales and costs could see which products made a profit, and so they knew where to invest. The researchers concluded that a simple course in bookkeeping, combined with a modest loan, achieves more than a large loan on its own.",
            [
                "small|businesses|shops|business",
                "money|loan|loans|cash",
                "banks|lend",
                "record|records|bookkeeping|record-keeping",
                "grew|growth|grow",
                "profit|invest",
                "course|training",
            ],
        ),
    ],
}

# (difficulty, topic, script, question, options, correct)
MCM_L = {
    "mock1": [
        (
            3,
            "travel",
            "Welcome to the national park. Before you set off, a few points. Please stay with your guide at all times, because there are rhinos in the long grass and they move faster than you think. Bright colours disturb the animals, so if you're wearing red or yellow, we can lend you a jacket. You may take photographs, but not with a flash. Lunch is included, and we'll stop at the river at about one o'clock.",
            "What does the guide tell visitors?",
            [
                "They must not walk alone.",
                "They should avoid bright clothes.",
                "Photography is forbidden.",
                "They need to bring lunch.",
                "The river stop is after lunch.",
            ],
            [0, 1],
        ),
        (
            4,
            "science",
            "People often ask whether vitamin tablets are worth buying. For most healthy adults who eat a varied diet, the evidence says no; the body simply gets rid of what it doesn't need. There are exceptions. Women who are pregnant are advised to take folic acid, and people who get very little sunlight may need vitamin D. What concerns me more is that some people take tablets as a kind of insurance, and then feel free to eat badly.",
            "Which points does the speaker make?",
            [
                "Most healthy adults do not need vitamin tablets.",
                "Certain groups can benefit from them.",
                "Tablets are dangerous for everyone.",
                "Tablets may encourage poor eating habits.",
                "Vitamin D is found mainly in vegetables.",
            ],
            [0, 1, 3],
        ),
    ],
    "mock2": [
        (
            3,
            "education",
            "The scholarship covers your tuition and gives you a monthly allowance, but it doesn't pay for flights. To apply, you need two references and a short personal statement. Don't send your certificates now; we'll ask for those if you reach the interview stage. The deadline is the fifteenth of March, and late forms can't be accepted.",
            "What is true about the scholarship?",
            [
                "It pays tuition fees.",
                "It includes air travel.",
                "Two references are required.",
                "Certificates must be sent with the form.",
                "Late applications are refused.",
            ],
            [0, 2, 4],
        ),
    ],
    "practice": [
        (
            2,
            "food",
            "This café is different. All the vegetables come from the garden behind the building, and the menu changes every day. There isn't any meat, but nobody seems to mind. It only opens for lunch, so come early.",
            "What do we learn about the café?",
            [
                "It grows its own vegetables.",
                "It serves meat dishes.",
                "The menu is not always the same.",
                "It opens in the evening.",
            ],
            [0, 2],
        ),
        (
            3,
            "work",
            "We've decided to try a four-day week for three months. Salaries will stay the same, and so will the total amount of work, so meetings will have to be shorter. Customer support will still be open five days a week, which means the team will take different days off. In June we'll look at the results and decide whether to continue.",
            "What will happen during the trial?",
            [
                "Pay will not change.",
                "Everyone will have the same day off.",
                "Meetings will be reduced in length.",
                "Customer support will close on Fridays.",
            ],
            [0, 2],
        ),
        (
            5,
            "society",
            "It's often claimed that social media has made us lonelier. I'm not convinced it's that simple. The studies that find a link usually measure time spent online, but they don't ask what people were doing. Passively scrolling through other people's holidays does seem to lower mood. Exchanging messages with close friends doesn't; if anything, it helps. And of course lonely people may go online more, so we can't be certain which comes first.",
            "Which arguments does the speaker use?",
            [
                "Research often ignores how people use social media.",
                "Messaging friends increases loneliness.",
                "Cause and effect are unclear.",
                "Passive use appears to have a negative effect.",
                "Social media should be limited by law.",
            ],
            [0, 2, 3],
        ),
    ],
}

# Gaps are {word}; the script is the full text. (difficulty, topic, text)
FIB_L = {
    "mock1": [
        (
            3,
            "environment",
            "The red panda is a shy animal that lives in {bamboo} forests between two and four thousand metres. It spends most of the day {asleep} in the trees and feeds at night. Because the forest is now divided by roads and {villages}, small groups become isolated. Local {volunteers} have begun to count the animals and to report illegal hunting.",
        ),
        (
            4,
            "science",
            "Concrete is the most widely used {material} on Earth after water. Making cement, its key ingredient, requires very high {temperatures} and releases large amounts of carbon dioxide. Engineers are testing {alternatives} that use waste from power stations. Early results are {promising}, but the new mixtures take longer to harden.",
        ),
    ],
    "mock2": [
        (
            3,
            "culture",
            "The festival lasts for eight days and ends with a {procession} through the old city. Local groups pull a tall wooden {chariot} by hand while musicians play {drums} and flutes. Visitors are welcome, but they are asked to {respect} the ceremony and stand behind the rope.",
        ),
    ],
    "practice": [
        (
            1,
            "travel",
            "Turn left at the {bank} and walk for five minutes. The hotel is next to a small {park}. Breakfast starts at {seven} and the garden is open all day.",
        ),
        (
            3,
            "health",
            "Most headaches are caused by {stress}, tiredness or a lack of water. Before taking {medicine}, try drinking a glass of water and resting in a dark {room}. If the pain continues for more than two days, see a {doctor}.",
        ),
        (
            5,
            "education",
            "The committee's {preliminary} findings suggest that attendance alone is a poor {indicator} of achievement. A more {reliable} measure is participation, which can be {encouraged} through smaller classes.",
        ),
    ],
}

HCS = {
    "mock1": [
        (
            3,
            "economy",
            "Farmers in the hills used to grow rice and maize, mostly for their own families. In the last ten years many have switched to cardamom and ginger, which fetch a much higher price. The change has raised incomes, but it has also brought new risks. Prices rise and fall sharply from year to year, and a single disease can destroy a whole crop. For that reason, advisers now recommend that farmers keep part of their land for food.",
            [
                "Hill farmers have moved to high-value crops that earn more but carry greater risk, so they are advised to keep growing some food.",
                "Hill farmers have stopped growing rice and maize because of disease, and advisers want them to buy food instead.",
                "Cardamom and ginger have become so cheap that hill farmers are returning to rice and maize.",
                "Advisers recommend that farmers use all of their land for cardamom because its price is stable.",
            ],
            0,
        ),
        (
            4,
            "education",
            "Universities like to advertise small classes, and it seems obvious that fewer students means better teaching. The evidence is less clear than you might expect. Reducing a class from two hundred to one hundred makes almost no difference, because the lecturer still simply lectures. The benefit appears only below about twenty, when teachers change their method and start asking questions. So size matters, but only because of what it allows.",
            [
                "Smaller classes always improve teaching, which is why universities advertise them.",
                "Class size has no effect on teaching whatever its size.",
                "Class size makes a difference only when groups are small enough for teachers to teach differently.",
                "Lecturers prefer large classes because they do not have to ask questions.",
            ],
            2,
        ),
    ],
    "mock2": [
        (
            3,
            "technology",
            "Electric buses are quiet and clean, but cities that buy them often forget one thing: charging. In one city, forty buses arrived a year before the charging station was ready, and they stood in a car park the whole time. The lesson is that the power supply must be planned first and the vehicles ordered last.",
            [
                "Electric buses are too noisy for modern cities.",
                "Cities should arrange charging facilities before they order electric buses.",
                "Forty buses were sold because the city could not afford them.",
                "Electric buses can be charged in any car park.",
            ],
            1,
        ),
    ],
    "practice": [
        (
            2,
            "travel",
            "I always travel with one small bag. It's cheaper, because you don't pay extra on the plane, and it's faster, because you don't wait for luggage. You can't bring many clothes, but you can wash them in the hotel.",
            [
                "The speaker prefers to travel with little luggage because it saves money and time.",
                "The speaker enjoys buying new clothes on every trip.",
                "The speaker says hotels should wash clothes for free.",
                "The speaker lost a bag on a plane.",
            ],
            0,
        ),
        (
            4,
            "society",
            "There's a popular idea that young people don't read any more. Sales figures tell a different story: people under twenty-five buy more printed books than any other group. What has changed is how they choose them. They take recommendations from short videos rather than from newspaper reviews, and they often buy older titles that were never bestsellers. Publishers have had to rethink how they advertise.",
            [
                "Young people have stopped reading and prefer short videos.",
                "Young people still buy many printed books, but they discover them in new ways.",
                "Newspaper reviews have become more important to publishers.",
                "Publishers now print only new titles for young readers.",
            ],
            1,
        ),
    ],
}

MCS_L = {
    "mock1": [
        (
            3,
            "work",
            "I enjoyed the interview, actually. The questions were fair and the team seemed friendly. The thing that worries me is the journey: it's ninety minutes each way, and they want everyone in the office every day. If they'd let me work from home twice a week, I'd accept tomorrow.",
            "What stops the speaker from accepting the job?",
            ["The salary", "The team", "The travelling time", "The type of work"],
            2,
        ),
        (
            4,
            "science",
            "When we say a medicine is ninety per cent effective, people hear 'it will work for nine people out of ten'. That isn't what the figure means here. It means that, compared with a group who received no treatment, there were ninety per cent fewer cases. Those are two quite different claims, and confusing them leads to a lot of disappointment.",
            "What is the speaker's purpose?",
            [
                "To advertise a medicine",
                "To explain how a statistic is misunderstood",
                "To criticise patients",
                "To describe a new treatment",
            ],
            1,
        ),
    ],
    "mock2": [
        (
            3,
            "education",
            "The workshop is on Wednesday, not Tuesday as the poster says. It's in the same room, B twelve, and it still starts at four. Please bring a printed copy of your draft, because the projector isn't working.",
            "What has changed about the workshop?",
            ["The day", "The room", "The starting time", "The topic"],
            0,
        ),
    ],
    "practice": [
        (
            1,
            "travel",
            "The train to the airport leaves from platform four. It's ten minutes late today, so it will leave at twenty past nine.",
            "What time will the train leave?",
            ["Nine o'clock", "Ten past nine", "Twenty past nine", "Half past nine"],
            2,
        ),
        (
            3,
            "environment",
            "We tried three ways of keeping monkeys away from the maize. Loud noises worked for a week, and then the monkeys got used to them. Fences were too expensive. In the end, the thing that worked was planting crops they don't like, such as ginger, along the edge.",
            "Which method was successful?",
            [
                "Making loud noises",
                "Building fences",
                "Planting ginger at the edge",
                "Moving the maize",
            ],
            2,
        ),
        (
            5,
            "society",
            "Critics say the new museum tells visitors what to think. I'd say almost the opposite. It shows two accounts of the same event, side by side, and doesn't tell you which to believe. Some people find that uncomfortable. I think it's the most honest thing a museum has done in years.",
            "What is the speaker's attitude to the museum?",
            [
                "Critical of its bias",
                "Impressed by its approach",
                "Uninterested in its content",
                "Annoyed by its layout",
            ],
            1,
        ),
    ],
}

# Script stops before the answer. (difficulty, topic, script, options, correct)
SMW = {
    "mock1": [
        (
            3,
            "health",
            "Many people drink coffee as soon as they wake up. In fact, the body is already producing its own chemicals to make you alert at that time. If you wait for an hour, the coffee will have",
            ["a stronger effect", "a colder taste", "a higher price"],
            0,
        ),
        (
            4,
            "economy",
            "The factory promised two hundred new jobs, and the town built a road to help it. Five years later, machines do most of the work, and only thirty local people are employed there. It's hardly surprising that residents now feel",
            ["relieved", "disappointed", "well paid"],
            1,
        ),
    ],
    "mock2": [
        (
            3,
            "education",
            "Learning ten words a day sounds impressive. But if you never see those words again, you'll forget most of them within a week. It's better to learn fewer words and to",
            ["review them often", "buy a dictionary", "write faster"],
            0,
        ),
    ],
    "practice": [
        (
            1,
            "food",
            "It's very cold today. I don't want ice cream. I think I'll have a cup of",
            ["hot soup", "cold water", "fresh air"],
            0,
        ),
        (
            3,
            "travel",
            "The path is easy in spring, but in July the rain washes parts of it away. If you want to walk there safely, you should avoid",
            ["the monsoon", "the morning", "the map"],
            0,
        ),
        (
            4,
            "science",
            "For years, this plant was thought to be extinct. Then a student on holiday photographed a small yellow flower, and an expert recognised it at once. The plant had not vanished; it had simply been",
            ["overlooked", "destroyed", "invented"],
            0,
        ),
    ],
}

# [spoken|shown] marks the words that differ on screen. (difficulty, topic, text)
HIW = {
    "mock1": [
        (
            3,
            "environment",
            "The lake is an important stop for birds that [travel|return] south each winter. Some of them cross the Himalaya at [night|noon], when the air is cooler and heavier. Scientists have fitted a few birds with tiny [transmitters|cameras] to follow their route. The data show that they [climb|sleep] in short bursts and not in one long effort.",
        ),
        (
            4,
            "economy",
            "The report looks at why tourists [shorten|enjoy] their visits. Although most arrive with a [positive|national] view of the country, delays on domestic flights often [reduce|reveal] the time they have left. The authors recommend better [information|decoration] rather than more advertising.",
        ),
    ],
    "mock2": [
        (
            3,
            "health",
            "Regular breaks can [improve|remove] concentration. In one experiment, students who [paused|passed] for five minutes every half hour finished their work [faster|later] than those who did not stop. They also made fewer [mistakes|notes].",
        ),
    ],
    "practice": [
        (
            1,
            "travel",
            "Our hotel has forty [rooms|roofs]. The restaurant is on the [top|first] floor and you can see the [mountains|markets] from every table.",
        ),
        (
            3,
            "education",
            "Children who are [read|told] to at home start school with a larger [vocabulary|class]. The effect is [strongest|slowest] when parents ask questions about the story.",
        ),
        (
            5,
            "science",
            "The theory was initially [dismissed|discussed] because it appeared to [contradict|contribute] well-established principles. Only after independent [replication|application] did the scientific community begin to take it [seriously|generally].",
        ),
    ],
}

WFD = {
    "mock1": [
        (2, "education", "The next lecture will begin at two o'clock."),
        (3, "education", "Students are advised to check their email regularly."),
        (
            4,
            "economy",
            "The government has introduced a new policy on renewable energy.",
        ),
    ],
    "mock2": [(3, "education", "All essays must include a list of references.")],
    "practice": [
        (1, "education", "The library is open today."),
        (1, "travel", "The hotel is near the station."),
        (2, "health", "Regular exercise is good for the heart."),
        (3, "education", "The conference will take place in the main hall."),
        (4, "science", "The experiment was repeated under controlled conditions."),
        (
            5,
            "society",
            "Cultural differences can influence the way people communicate at work.",
        ),
    ],
}

ITEMS = {
    "SST": SST,
    "MCM_L": MCM_L,
    "FIB_L": FIB_L,
    "HCS": HCS,
    "MCS_L": MCS_L,
    "SMW": SMW,
    "HIW": HIW,
    "WFD": WFD,
}
