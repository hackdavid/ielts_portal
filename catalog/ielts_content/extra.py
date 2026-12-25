# ruff: noqa: E501
"""Second IELTS mock and a deeper practice bank (original, Nepal-flavoured)."""

from .scripts import CAMPUS_MAP


def _set(
    code, title, instructions, items, difficulty=3, topic="society", start=1, **kw
):
    """items = [(text, answer[, options])]; answers may be 'a|b' alternatives."""
    rows, answers = [], {}
    shared = kw.pop("options", None)
    for n, item in enumerate(items, start=start):
        text, answer = item[0], item[1]
        options = item[2] if len(item) > 2 else shared
        row = {"n": n, "text": text}
        if options:
            row["options"] = list(options)
            answers[str(n)] = answer
        else:
            answers[str(n)] = answer.split("|")
        rows.append(row)
    return {
        "code": code,
        "title": title,
        "instructions": instructions,
        "items": rows,
        "answers": answers,
        "difficulty": difficulty,
        "topic": topic,
        **kw,
    }


TF = ["TRUE", "FALSE", "NOT GIVEN"]
YN = ["YES", "NO", "NOT GIVEN"]

TREK = """A  Until the 1960s, few outsiders had walked the high trails of Nepal, and the families who lived beside them earned a living from salt, wool and barley. Trekking changed that within a single generation. Houses became lodges, fields became camp sites, and a new timetable, fixed by the spring and autumn seasons, replaced the old farming year.
B  The income has been welcome, but it is unevenly shared. A lodge beside the main trail may be full for five months, while a village one hour's walk away sees almost no visitors. Studies of household income suggest that distance from the trail now matters more than the size of a family's land.
C  Home-stay programmes were designed to correct this. Instead of building lodges, villages offer rooms in ordinary homes, and guests are given to each household in turn. Part of every payment goes into a common fund, which has paid for water taps, a library and, in one case, the salary of a teacher.
D  Not every programme has worked. Where one or two families controlled the bookings, others soon withdrew. Those that have lasted keep a public list of guests, displayed on a wall where everyone can read it. Visitors, for their part, rate the cooking and conversation highly and rarely complain about simple bathrooms.
E  Roads now threaten both models. As jeeps reach higher each year, walkers finish their journeys sooner and spend fewer nights on the way. Some villages have responded by marking new paths away from the road, betting that quiet will become the most valuable thing they can sell."""

BATTERY = """Electric three-wheelers have carried passengers through Kathmandu since the 1990s, long before electric cars became fashionable elsewhere. They were introduced to replace diesel vehicles whose smoke had become a public scandal, and many of the first drivers were women, for whom the job offered regular hours and an independent income.
The technology was modest. Each vehicle carried heavy lead batteries that lasted for about seventy kilometres, so an exchange was needed in the middle of the day. Charging stations grew up around the city to do this in a few minutes, a system that some modern companies now present as an innovation.
I believe that the lesson of these vehicles has been missed. They succeeded not because they were advanced but because every part of the system, from repair to charging, was local. When imported electric cars arrived, they were faster and more comfortable, but they were bought by people who already owned cars and did little for those who travelled by bus.
Critics object that the three-wheelers are slow and uncomfortable, and they are right. Yet the answer is surely to improve them, with lighter batteries and better seats, rather than to abandon a form of transport that thousands of people can afford. A city's transport should be judged by how it serves its poorest traveller, not by how it impresses its richest visitor."""

SCHOOL = """In many countries, the school year was designed around the harvest, so that children could help in the fields. Few pupils pick fruit today, yet the long summer holiday survives. Researchers have found that pupils return in autumn having forgotten part of what they learned, particularly in mathematics, and that the loss is greatest among children from poorer homes, who have fewer books and activities available.
One response is the balanced calendar, in which the same number of school days is divided by several shorter breaks. Schools that have adopted it report that teachers spend less time on revision. The effect on test scores, however, is small, and some families find it difficult to arrange childcare for six short holidays instead of one long one.
Another approach leaves the calendar alone and offers free summer clubs. These have been most successful when mornings are used for reading and mathematics and afternoons for sport, music or trips. Attendance is the main weakness: children who miss more than a few days gain almost nothing.
What the evidence does not support is the belief that a longer school year is always better. Countries with very different holidays achieve similar results, which suggests that how time is used matters more than how much of it there is."""

READING_EXTRA = [
    _set(
        "R_HEAD",
        "Practice: headings – trails and home-stays",
        "Choose the correct heading for paragraphs A–E from the list i–vii.",
        [
            ("Paragraph A", "iii"),
            ("Paragraph B", "vi"),
            ("Paragraph C", "i"),
            ("Paragraph D", "vii"),
            ("Paragraph E", "iv"),
        ],
        3,
        "travel",
        passage=TREK,
        options=["i", "ii", "iii", "iv", "v", "vi", "vii"],
        context="i Sharing guests and income  ii The dangers of high altitude  iii A rapid change of livelihood  iv A new challenge and a possible reply  v Why visitors prefer lodges  vi Location decides who benefits  vii What makes a programme last",
    ),
    _set(
        "R_TFNG",
        "Practice: T/F/NG – trails and home-stays",
        "Do the statements agree with the information in the passage? Write TRUE, FALSE or NOT GIVEN.",
        [
            (
                "Before trekking, families beside the trails traded salt and wool.",
                "TRUE",
            ),
            ("Lodges beside the trail are full all year.", "FALSE"),
            ("Home-stay guests choose which family they stay with.", "FALSE"),
            ("Home-stays are cheaper than lodges.", "NOT GIVEN"),
            ("Visitors seldom complain about basic bathrooms.", "TRUE"),
        ],
        3,
        "travel",
        passage=TREK,
        options=TF,
    ),
    _set(
        "R_MATCH_INFO",
        "Practice: matching information – trails and home-stays",
        "Which paragraph, A–E, contains the following information?",
        [
            ("an example of community money paying a wage", "C"),
            ("a method of keeping bookings open and honest", "D"),
            ("a comparison of two factors affecting income", "B"),
            ("a reason why walkers stay for less time", "E"),
        ],
        4,
        "travel",
        passage=TREK,
        options=list("ABCDE"),
    ),
    _set(
        "R_SENT",
        "Practice: sentence completion – trails and home-stays",
        "Complete the sentences. Choose NO MORE THAN TWO WORDS from the passage.",
        [
            ("The working year is now fixed by the spring and ____ seasons.", "autumn"),
            ("Part of each payment is put into a ____.", "common fund"),
            ("Successful programmes display a ____ of guests.", "public list|list"),
            ("Some villages hope to sell ____ to walkers.", "quiet"),
        ],
        3,
        "travel",
        passage=TREK,
        word_limit=2,
    ),
    _set(
        "R_YNNG",
        "Practice: writer's views – electric three-wheelers",
        "Do the statements agree with the views of the writer? Write YES, NO or NOT GIVEN.",
        [
            (
                "The three-wheelers did well because they used advanced technology.",
                "NO",
            ),
            (
                "Imported electric cars mainly helped people who already had cars.",
                "YES",
            ),
            ("The three-wheelers are comfortable.", "NO"),
            ("Women drivers earned more than men.", "NOT GIVEN"),
            ("Transport should be judged by how it serves poor people.", "YES"),
        ],
        4,
        "technology",
        passage=BATTERY,
        options=YN,
    ),
    _set(
        "R_END",
        "Practice: sentence endings – electric three-wheelers",
        "Complete each sentence with the correct ending, A–E.",
        [
            ("The vehicles were introduced", "C"),
            ("Batteries had to be exchanged", "A"),
            ("The writer thinks the vehicles should be", "E"),
        ],
        3,
        "technology",
        passage=BATTERY,
        options=list("ABCDE"),
        context="A during the working day.  B by the richest visitors.  C because of pollution from diesel.  D in order to attract tourists.  E improved and not abandoned.",
    ),
    _set(
        "R_SHORT",
        "Practice: short answers – electric three-wheelers",
        "Answer the questions. Choose NO MORE THAN TWO WORDS AND/OR A NUMBER from the passage.",
        [
            (
                "In which decade did the vehicles first carry passengers?",
                "1990s|the 1990s",
            ),
            (
                "What kind of batteries did the first vehicles use?",
                "lead|lead batteries|heavy lead",
            ),
            (
                "How many kilometres could they travel before an exchange?",
                "70|seventy|about seventy",
            ),
            (
                "What two things does the writer want improved? Batteries and ____",
                "seats|better seats",
            ),
        ],
        2,
        "technology",
        passage=BATTERY,
        word_limit=2,
    ),
    _set(
        "R_MCQ",
        "Practice: multiple choice – the school year",
        "Choose the correct letter, A, B, C or D.",
        [
            (
                "The long summer holiday originally existed because",
                "B",
                [
                    "A teachers needed rest",
                    "B children were needed on farms",
                    "C schools were too hot",
                    "D exams were held in spring",
                ],
            ),
            (
                "Schools with a balanced calendar report",
                "A",
                [
                    "A less time spent on revision",
                    "B much higher scores",
                    "C more days in school",
                    "D happier parents",
                ],
            ),
            (
                "Summer clubs fail to help children who",
                "D",
                [
                    "A dislike sport",
                    "B are already good at mathematics",
                    "C live far away",
                    "D attend irregularly",
                ],
            ),
            (
                "The writer concludes that",
                "C",
                [
                    "A holidays should be abolished",
                    "B longer years give better results",
                    "C the use of time is more important than its amount",
                    "D every country should copy one calendar",
                ],
            ),
        ],
        3,
        "education",
        passage=SCHOOL,
    ),
    _set(
        "R_SUMM",
        "Practice: summary – the school year",
        "Complete the summary. Choose ONE WORD ONLY from the passage.",
        [
            ("The school year once followed the ____.", "harvest"),
            ("Pupils forget most in ____ during the summer.", "mathematics"),
            ("Short breaks can make ____ hard to organise.", "childcare"),
            ("The main problem for summer clubs is ____.", "attendance"),
        ],
        3,
        "education",
        passage=SCHOOL,
        word_limit=1,
    ),
    _set(
        "R_FEAT",
        "Practice: matching features – three researchers",
        "Match each finding with the correct researcher, A–C. You may use any letter more than once.",
        [
            ("People eat less from smaller plates.", "B"),
            ("Families eat more vegetables when children help to cook.", "A"),
            ("The effect disappeared after a few weeks.", "B"),
            ("School gardens changed what pupils brought for lunch.", "C"),
            ("Children should be allowed to choose recipes.", "A"),
        ],
        3,
        "food",
        options=list("ABC"),
        context="A Anita Rai  B Peter Holm  C Grace Oduya",
        passage="Three researchers have looked at how families can be encouraged to eat well. Anita Rai followed sixty families for a year and found that when children helped to prepare meals, everyone at the table ate more vegetables. She advises parents to let children choose the recipe, even if the result is not perfect.\nPeter Holm studied plates instead of people. In his experiments, diners who were given smaller plates ate about a tenth less, although he admits that the effect had vanished when he returned several weeks later.\nGrace Oduya worked with schools. Pupils who grew beans and spinach in a school garden began to bring them from home for lunch, something that posters and lectures had failed to achieve.",
    ),
    _set(
        "R_DIAG",
        "Practice: diagram – a gravity water system",
        "Label the stages. Choose ONE WORD ONLY from the text.",
        [
            ("1 Water is collected at the ____", "spring"),
            ("2 Sand and ____ remove dirt", "stones"),
            ("3 Water is stored in a covered ____", "tank"),
            ("4 It flows downhill through ____ to the village taps", "pipes"),
        ],
        2,
        "technology",
        word_limit=1,
        passage="Many hill villages receive water without using any electricity. Water is first collected at a spring above the houses. It passes through a small chamber filled with sand and stones, which remove dirt, and is then stored in a covered tank. Because the tank is higher than the village, the water flows down through pipes to the public taps by its own weight.",
    ),
    _set(
        "R_TFNG",
        "Practice: T/F/NG – a notice about recycling",
        "Write TRUE, FALSE or NOT GIVEN.",
        [
            ("Glass is collected every week.", "FALSE"),
            ("Food waste should go in the green bin.", "TRUE"),
            ("Residents have to pay for a new bin.", "NOT GIVEN"),
        ],
        1,
        "environment",
        options=TF,
        passage="From 1 May, recycling will be collected on Mondays. Paper and plastic go in the blue bin and are collected every week. Glass is collected on the first Monday of each month. Please put food waste in the green bin and close the lid firmly.",
    ),
]

LISTENING_EXTRA = [
    _set(
        "L_FORM",
        "Practice: booking a mountain guide",
        "Complete the form. Write ONE WORD AND/OR A NUMBER for each answer.",
        [
            ("Destination: ____ valley", "Langtang"),
            ("Start date: 12 ____", "October"),
            ("Number of walkers: ____", "4|four"),
            ("Special diet: ____", "vegetarian"),
            ("Equipment to hire: ____ bags", "sleeping"),
        ],
        2,
        "travel",
        word_limit=1,
        turns=[
            ("Agent", "Himalayan Walks, good afternoon."),
            (
                "Caller",
                "Hello, I'd like to book a guide, please, for the Langtang valley.",
            ),
            (
                "Agent",
                "Langtang. That's L, A, N, G, T, A, N, G. It's beautiful. When would you like to start?",
            ),
            (
                "Caller",
                "We were thinking of the tenth of October, but our flight arrives that evening. So the twelfth would be better.",
            ),
            ("Agent", "The twelfth of October. How many of you are there?"),
            (
                "Caller",
                "There were five of us, but one friend can't come now. So four.",
            ),
            ("Agent", "Four walkers. Does anybody have a special diet?"),
            ("Caller", "Yes, two of us are vegetarian."),
            (
                "Agent",
                "That's easy; most of the food there is vegetarian. Do you have your own equipment?",
            ),
            (
                "Caller",
                "We've got boots and jackets, but we'll need to hire sleeping bags.",
            ),
            ("Agent", "Sleeping bags. No problem. I'll send you the price today."),
        ],
    ),
    _set(
        "L_MCQ",
        "Practice: a change to a city tour",
        "Choose the correct letter, A, B or C.",
        [
            (
                "The tour will now begin at",
                "B",
                ["A the square", "B the museum", "C the hotel"],
            ),
            (
                "The visit to the temple was moved because of",
                "C",
                ["A the weather", "B the traffic", "C a ceremony"],
            ),
            ("Visitors should bring", "A", ["A water", "B an umbrella", "C lunch"]),
        ],
        2,
        "culture",
        turns=[
            (
                "Guide",
                "Good morning, everyone, and thanks for being on time. There are a few changes to today's tour. We were going to walk from the hotel to the old square and start there, but I'd like us to begin at the museum, because it's quiet before ten.",
            ),
            (
                "Guide",
                "The temple visit was planned for the morning. The weather's fine, and the traffic isn't too bad, but there's a ceremony there until noon, so we'll go in the afternoon instead.",
            ),
            (
                "Guide",
                "It won't rain, so you can leave your umbrellas here. We'll be having lunch together in a family restaurant. But it will be warm, so please make sure that you each have a bottle of water with you.",
            ),
        ],
    ),
    _set(
        "L_MCQ",
        "Practice: feedback on an essay",
        "Choose the correct letter, A, B or C.",
        [
            (
                "The tutor says the strongest part of the essay was the",
                "A",
                ["A introduction", "B use of sources", "C conclusion"],
            ),
            (
                "The main problem was that the student",
                "C",
                [
                    "A wrote too much",
                    "B misunderstood the question",
                    "C did not explain the evidence",
                ],
            ),
            (
                "The student was short of time because of",
                "B",
                ["A illness", "B a part-time job", "C another essay"],
            ),
            (
                "Before the next essay, the student will",
                "A",
                ["A write a plan", "B visit the library", "C change topic"],
            ),
        ],
        4,
        "education",
        turns=[
            (
                "Tutor",
                "Come in, Prakash. I've marked your essay. Overall it's a solid piece of work.",
            ),
            (
                "Prakash",
                "Thank you. I was worried about the introduction. I rewrote it three times.",
            ),
            (
                "Tutor",
                "Well, it was worth it. It was the best section, actually. The conclusion was a little short, and you relied on two sources, but those are small things.",
            ),
            ("Prakash", "So why was the mark lower than last time? Was it too long?"),
            (
                "Tutor",
                "No, the length was right, and you clearly understood the question. The difficulty is that you give a fact and then move on. You don't tell the reader what it shows.",
            ),
            (
                "Prakash",
                "I see. I need to explain my evidence. To be honest, I finished it in a hurry. I'd taken extra shifts at the restaurant that week.",
            ),
            (
                "Tutor",
                "That's understandable, but do be careful. What will you do differently next time?",
            ),
            (
                "Prakash",
                "I usually start writing straight away. I think I'll make a proper plan first and show it to you.",
            ),
            ("Tutor", "An excellent idea."),
        ],
    ),
    _set(
        "L_MATCH",
        "Practice: matching – ways to learn a language",
        "What does each speaker say about the method? Choose your answers from the box, A–E.",
        [
            ("Watching films", "C"),
            ("Using an app", "A"),
            ("Keeping a diary", "E"),
            ("Joining a conversation club", "B"),
        ],
        3,
        "education",
        options=list("ABCDE"),
        context="A easy to forget about  B frightening at first  C better without subtitles  D too expensive  E useful for noticing mistakes",
        turns=[
            (
                "Presenter",
                "I asked four students how they practise English. Here is what they told me.",
            ),
            (
                "Rina",
                "I watch a lot of films. At first I read the subtitles in my own language, and I learned nothing. When I switched them off, I finally started listening.",
            ),
            (
                "Sunil",
                "I've got one of those free apps on my phone. It's good fun, but after two weeks I simply stopped opening it. There's nobody waiting for you, so it slips your mind.",
            ),
            (
                "Maya",
                "I write a diary, just five lines each night. At the end of the month I read it again, and I can see the errors that I keep making.",
            ),
            (
                "Tenzin",
                "I joined a conversation club. The first evening, I was so scared that I nearly went home. Now it's the best hour of my week.",
            ),
        ],
    ),
    _set(
        "L_MAP",
        "Practice: map – Hillside College campus",
        "Label the map. Choose the correct letter, A–F.",
        [
            ("Reception", "B"),
            ("Library", "C"),
            ("Sports hall", "F"),
            ("Student café", "A"),
        ],
        3,
        "education",
        options=list("ABCDEF"),
        image=CAMPUS_MAP,
        turns=[
            (
                "Guide",
                "Welcome to Hillside College. We're standing at the main entrance, at the bottom of your map, looking north towards the river. Your first stop should be reception. Walk up the main path, and it's the first building on the right, before you reach the fountain.",
            ),
            (
                "Guide",
                "If you're hungry, the student café is directly opposite reception, on the left of the main path.",
            ),
            (
                "Guide",
                "Now carry on to the fountain, where the two paths cross. Turn left there, and at the end of that path, on your right, you'll see the library.",
            ),
            (
                "Guide",
                "The sports hall is further away. Go past the fountain, continue north and take the second path on the right. It's at the far end, close to the river.",
            ),
        ],
    ),
    _set(
        "L_SENT",
        "Practice: sentence completion – a talk about honey",
        "Complete the sentences. Write NO MORE THAN TWO WORDS for each answer.",
        [
            ("Honey hunters climb cliffs using ____.", "rope ladders|rope ladder"),
            ("They use ____ to calm the bees.", "smoke"),
            ("The hunt takes place ____ a year.", "twice"),
            ("Fewer bees return because of new ____ nearby.", "roads|road"),
        ],
        4,
        "culture",
        word_limit=2,
        turns=[
            (
                "Speaker",
                "In a few villages, people still collect honey from wild bees that nest on high cliffs. It's an extraordinary sight. The hunter climbs down from the top on a rope ladder, made by hand from bamboo fibre, with nothing underneath him but air.",
            ),
            (
                "Speaker",
                "Before he starts, his friends light a fire below. The smoke rises and makes the bees calm, or at least calmer. The hunt isn't a daily event. It happens twice a year, in spring and in autumn, and the whole village shares the honey.",
            ),
            (
                "Speaker",
                "Sadly, the bees are becoming less common. People often blame the hunters, but the hunters have done this for centuries. What's new are the roads. The noise and dust of new roads near the cliffs seem to drive the bees away.",
            ),
        ],
    ),
    _set(
        "L_SHORT",
        "Practice: short answers – a radio weather report",
        "Answer the questions. Write NO MORE THAN TWO WORDS AND/OR A NUMBER.",
        [
            (
                "Which part of the country will have heavy rain?",
                "the east|east|eastern hills|the eastern hills",
            ),
            ("What temperature will the capital reach?", "24|24 degrees|twenty-four"),
            ("What may close the mountain road?", "a landslide|landslide|landslides"),
            ("On which day will the rain stop?", "Sunday|on Sunday"),
        ],
        3,
        "environment",
        word_limit=2,
        turns=[
            (
                "Newsreader",
                "And now the weather. Heavy rain is expected this evening in the eastern hills, while the west of the country stays dry. The capital will be cloudy but warm, with a high of twenty-four degrees.",
            ),
            (
                "Newsreader",
                "Drivers should take care. The mountain road was closed for two hours yesterday because of an accident, and tonight there is a risk of landslides, which may close it again.",
            ),
            (
                "Newsreader",
                "The rain will continue through Saturday, but by Sunday it should have stopped, and Monday looks bright and clear.",
            ),
        ],
    ),
]

LISTENING_MOCK_2 = [
    _set(
        "L_FORM",
        "Mock 2: joining a library",
        "Complete the form below. Write ONE WORD AND/OR A NUMBER for each answer.",
        [
            ("Surname: ____", "Gurung"),
            ("Occupation: ____", "nurse"),
            ("House number: ____", "57|fifty-seven"),
            ("Books allowed at one time: ____", "6|six"),
            ("Fine per day: ____ rupees", "10|ten"),
        ],
        2,
        "education",
        part=1,
        word_limit=1,
        turns=[
            ("Librarian", "Good morning. Would you like to join the library?"),
            ("Man", "Yes, please. My name's Bikash Gurung. That's G, U, R, U, N, G."),
            (
                "Librarian",
                "Thank you. And what do you do, Mr Gurung? Are you a student?",
            ),
            ("Man", "Not any more. I trained as a teacher, but I work as a nurse now."),
            ("Librarian", "A nurse. And your address?"),
            ("Man", "It's fifty-seven, Lake Road."),
            (
                "Librarian",
                "Fifty-seven, Lake Road. Lovely. You can borrow six books at a time. It used to be four.",
            ),
            ("Man", "Six. That's plenty. And if I'm late?"),
            ("Librarian", "There's a small fine. It's ten rupees a day for each book."),
        ],
    ),
    _set(
        "L_MCQ",
        "Mock 2: a talk about a city farm",
        "Choose the correct letter, A, B or C.",
        [
            (
                "The farm was started by",
                "B",
                ["A the city council", "B a group of neighbours", "C a school"],
            ),
            (
                "Most of the food is",
                "C",
                [
                    "A sold in shops",
                    "B eaten by volunteers",
                    "C given to families in need",
                ],
            ),
            ("The farm's biggest problem is", "A", ["A water", "B money", "C thieves"]),
            (
                "Next year the farm plans to",
                "B",
                ["A keep animals", "B open a café", "C move to a new site"],
            ),
            (
                "New volunteers should",
                "C",
                ["A phone the office", "B fill in a form", "C come on a Saturday"],
            ),
        ],
        3,
        "environment",
        part=2,
        start=6,
        turns=[
            (
                "Speaker",
                "Good evening. I'm here to tell you about our city farm. People often assume that the council set it up, and the council does let us use the land. But it was six neighbours who began it, with a few borrowed tools. The local school joined us later.",
            ),
            (
                "Speaker",
                "What happens to the vegetables? We could sell them to shops, and our volunteers do take home the odd carrot. But the great majority goes to families who are having a hard time.",
            ),
            (
                "Speaker",
                "It isn't always easy. We have enough money for seeds, and, touch wood, nobody has ever stolen anything. What we never have enough of is water. In April the tank is nearly always empty.",
            ),
            (
                "Speaker",
                "People keep asking whether we'll keep chickens or goats. I'm afraid not; the site is too small. But next year we do hope to open a little café, using our own produce.",
            ),
            (
                "Speaker",
                "If you'd like to help, there's no form to fill in, and please don't ring the office, because it's usually empty. Just turn up on any Saturday morning, and bring your boots.",
            ),
        ],
    ),
]

READING_MOCK_2 = [
    _set(
        "R_TFNG",
        "Mock 2: The return of the spring – T/F/NG",
        "Do the statements agree with the information in the passage? Write TRUE, FALSE or NOT GIVEN.",
        [
            ("Most hill families in the region take their water from rivers.", "FALSE"),
            ("Old ponds were often removed to make way for roads.", "TRUE"),
            ("The new ponds are lined with concrete.", "FALSE"),
            ("Women collect more water than men in every village.", "NOT GIVEN"),
        ],
        3,
        "environment",
        part=1,
        options=TF,
        passage="@SPRING",
    ),
    _set(
        "R_SENT",
        "Mock 2: The return of the spring – sentences",
        "Complete the sentences. Choose NO MORE THAN TWO WORDS from the passage.",
        [
            ("Rain now falls in short, ____ storms.", "heavy"),
            ("Maps are drawn with the help of ____ people.", "older|elderly"),
            ("Animals are kept out by a ____.", "fence"),
        ],
        3,
        "environment",
        part=1,
        start=5,
        word_limit=2,
        passage="@SPRING",
    ),
    _set(
        "R_MCQ",
        "Mock 2: The return of the spring – multiple choice",
        "Choose the correct letter, A, B, C or D.",
        [
            (
                "What surprised the engineers?",
                "B",
                [
                    "A the cost of the work",
                    "B how quickly the water returned",
                    "C the number of springs",
                    "D the lack of rain",
                ],
            ),
            (
                "According to the writer, projects fail when",
                "D",
                [
                    "A the ponds are too small",
                    "B the soil is sandy",
                    "C there is no road",
                    "D nobody is responsible for repairs",
                ],
            ),
            (
                "The writer's main purpose is to",
                "A",
                [
                    "A describe a practical solution",
                    "B criticise the government",
                    "C explain how rivers form",
                    "D compare two countries",
                ],
            ),
        ],
        4,
        "environment",
        part=1,
        start=8,
        passage="@SPRING",
    ),
]
SPRING = """In the middle hills, the day still begins with a walk to the spring. Although large rivers run through the valleys below, they are too far away to be of use, and nine families out of ten depend on small natural springs. In recent years many of these have weakened or disappeared.
Two causes have been identified. The first is a change in the rain, which now arrives in short, heavy storms and runs off the hillside before it can sink in. The second is the loss of ponds. For centuries, villages dug shallow ponds on the ridges, where buffalo rested in the heat. The ponds filled in the wet season and leaked slowly into the rock beneath. When piped water arrived, they seemed old-fashioned, and many were filled in so that roads could be built.
Restoring a spring begins with a map. Engineers walk the hills with older people, who remember where the water used to appear, and together they mark the slope that feeds each spring. New ponds are then dug above it. They are deliberately left unlined, since the aim is for the water to escape. Grass is planted and a simple fence keeps animals away.
The results astonished even the engineers. They had expected to wait ten years; in several villages the flow doubled within two. Not all projects have succeeded, however. Where no one was given the job of clearing mud from the ponds, they were useless after three seasons. The lesson is a familiar one: digging is easy, and looking after what you have dug is not."""
for _s in READING_MOCK_2:
    _s["passage"] = SPRING

WRITING_MOCK_2 = {
    "IELTS_ACADEMIC": [
        {
            "code": "TASK1",
            "part": 1,
            "title": "Mock 2 Task 1: Electricity from three sources",
            "topic": "energy",
            "difficulty": 3,
            "min_words": 150,
            "prompt": "The graph below shows the electricity produced from three sources in one country between 2005 and 2025. Summarise the information by selecting and reporting the main features, and make comparisons where relevant.",
            "chart": {
                "chart_type": "line",
                "title": "Electricity production by source",
                "x_label": "Year",
                "y_label": "Production",
                "unit": "GWh",
                "categories": ["2005", "2010", "2015", "2020", "2025"],
                "series": [
                    {"name": "Hydropower", "values": [560, 700, 780, 1300, 2900]},
                    {"name": "Solar", "values": [2, 10, 40, 110, 260]},
                    {"name": "Diesel", "values": [90, 120, 150, 40, 10]},
                ],
            },
            "key_points": [
                "hydropower|hydro",
                "solar",
                "diesel",
                "increase|increased|rose|grew|growth|rise",
                "decrease|decreased|fell|declined|decline|drop|dropped",
                "2025",
                "overall|in general|in summary",
            ],
        },
    ],
    "IELTS_GENERAL": [
        {
            "code": "TASK1",
            "part": 1,
            "title": "Mock 2 Task 1: Letter to a hotel",
            "topic": "travel",
            "difficulty": 3,
            "min_words": 150,
            "prompt": "You stayed at a hotel last week and left something important in your room. Write a letter to the hotel manager. In your letter: say when you stayed and in which room; describe the item and where you left it; explain what you would like the manager to do. Begin your letter: Dear Sir or Madam,",
            "key_points": [
                "stayed|stay",
                "room",
                "left|forgot|forgotten",
                "important|need",
                "send|post|return|keep",
                "dear",
                "faithfully|sincerely|regards",
            ],
        },
    ],
}
TASK2_MOCK_2 = {
    "code": "TASK2",
    "part": 2,
    "title": "Mock 2 Task 2: Studying abroad",
    "topic": "education",
    "difficulty": 3,
    "min_words": 250,
    "prompt": "Every year, many young people leave their country to study abroad. What are the reasons for this, and what effects does it have on the country they leave? Give reasons for your answer and include any relevant examples from your own knowledge or experience.",
    "key_points": [
        "abroad|overseas",
        "reason|reasons|because",
        "education|university|universities|degree",
        "jobs|career|opportunities|employment",
        "effect|effects|impact|result",
        "skills|brain drain|workers|talent",
        "money|income|remittance|economy",
        "example|instance",
    ],
}

SPEAKING_MOCK_2 = [
    {
        "code": "SP1",
        "part": 1,
        "title": "Mock 2 Part 1: Food and festivals",
        "topic": "food",
        "difficulty": 2,
        "questions": [
            "What do you usually eat in the morning?",
            "Do you enjoy cooking?",
            "Which festival do you like most, and why?",
            "Do you prefer eating at home or in a restaurant?",
            "Is there any food you disliked as a child?",
        ],
    },
    {
        "code": "SP2",
        "part": 2,
        "title": "Mock 2 Part 2: Describe a place with a beautiful view",
        "topic": "travel",
        "difficulty": 3,
        "prep_sec": 60,
        "talk_sec": 120,
        "cue_card": {
            "topic": "Describe a place with a beautiful view that you have visited.",
            "points": ["where it is", "when you went there", "what you could see"],
            "explain": "and explain why you liked the view.",
        },
        "key_points": [
            "view|see|saw",
            "place|where",
            "when|went|visited",
            "because|reason",
            "beautiful|amazing|peaceful",
        ],
    },
    {
        "code": "SP3",
        "part": 3,
        "title": "Mock 2 Part 3: Nature and tourism",
        "topic": "travel",
        "difficulty": 4,
        "questions": [
            "Why do people like living near nature?",
            "Should entry to natural places be limited?",
            "How can tourism help local people?",
            "Will people travel more or less in the future?",
        ],
    },
]

WRITING_EXTRA = [
    {
        "code": "TASK2",
        "title": "Practice Task 2: Children and smartphones",
        "topic": "technology",
        "difficulty": 2,
        "min_words": 250,
        "prompt": "Some parents give smartphones to children under the age of twelve. Do the advantages of this outweigh the disadvantages?",
        "key_points": [
            "smartphone|smartphones|phone|phones",
            "children|child",
            "parents|parent",
            "safety|contact|safe",
            "learn|learning|education",
            "addiction|addicted|sleep|health",
            "advantages|benefits|advantage",
            "disadvantages|drawbacks|disadvantage",
        ],
    },
    {
        "code": "TASK2",
        "title": "Practice Task 2: Old buildings or new homes",
        "topic": "culture",
        "difficulty": 4,
        "min_words": 250,
        "prompt": "Some people think that cities should protect old buildings, while others believe that the space should be used for modern homes. Discuss both views and give your own opinion.",
        "key_points": [
            "old|historic|heritage",
            "buildings|building",
            "modern|new|homes|housing",
            "culture|history|identity|tourism",
            "space|land|population",
            "opinion|believe|view",
            "balance|both",
        ],
    },
]
TASK1_EXTRA = {
    "IELTS_ACADEMIC": [
        {
            "code": "TASK1",
            "title": "Practice Task 1: Reasons for studying abroad",
            "topic": "education",
            "difficulty": 3,
            "min_words": 150,
            "prompt": "The chart below shows the reasons students gave for studying abroad in 2015 and 2025. Summarise the information by selecting and reporting the main features, and make comparisons where relevant.",
            "chart": {
                "chart_type": "bar",
                "title": "Reasons for studying abroad",
                "x_label": "Reason",
                "y_label": "Students",
                "unit": "%",
                "categories": [
                    "Better jobs",
                    "Quality of teaching",
                    "New culture",
                    "Family abroad",
                ],
                "series": [
                    {"name": "2015", "values": [38, 34, 18, 10]},
                    {"name": "2025", "values": [52, 24, 15, 9]},
                ],
            },
            "key_points": [
                "jobs|job|employment|career",
                "teaching|quality",
                "culture",
                "family",
                "2015",
                "2025",
                "increase|increased|rose|grew|higher",
                "decrease|fell|declined|lower|dropped",
                "overall|in general",
            ],
        },
    ],
    "IELTS_GENERAL": [
        {
            "code": "TASK1",
            "title": "Practice Task 1: Letter to a friend about a visit",
            "topic": "travel",
            "difficulty": 2,
            "min_words": 150,
            "prompt": "A friend from another country is coming to stay with you for a week. Write a letter to your friend. In your letter: give advice about what to bring; describe what you plan to do together; explain how to travel from the airport to your home. Begin your letter: Dear ...",
            "key_points": [
                "bring|pack",
                "clothes|jacket|shoes|weather",
                "visit|plan|together",
                "airport",
                "taxi|bus|meet you|pick you up",
                "dear",
                "looking forward|see you|best wishes|love",
            ],
        },
    ],
}

SPEAKING_EXTRA = [
    {
        "code": "SP1",
        "title": "Practice Part 1: Work and study",
        "topic": "education",
        "difficulty": 1,
        "questions": [
            "Do you work or are you a student?",
            "What do you like about it?",
            "What time of day do you work best?",
        ],
    },
    {
        "code": "SP1",
        "title": "Practice Part 1: Technology in daily life",
        "topic": "technology",
        "difficulty": 3,
        "questions": [
            "Which app do you use most?",
            "How did people manage without it?",
            "Do you ever turn your phone off?",
        ],
    },
    {
        "code": "SP2",
        "title": "Practice Part 2: Describe a person who helped you",
        "topic": "society",
        "difficulty": 2,
        "prep_sec": 60,
        "talk_sec": 120,
        "cue_card": {
            "topic": "Describe a person who has helped you.",
            "points": ["who this person is", "how you know them", "what they did"],
            "explain": "and explain how you felt about their help.",
        },
        "key_points": [
            "help|helped|helping",
            "person|friend|teacher|mother|father|uncle|aunt",
            "know|met",
            "felt|feel|grateful|happy",
        ],
    },
    {
        "code": "SP2",
        "title": "Practice Part 2: Describe a change that would improve your town",
        "topic": "society",
        "difficulty": 4,
        "prep_sec": 60,
        "talk_sec": 120,
        "cue_card": {
            "topic": "Describe a change that would improve your town or city.",
            "points": ["what the change is", "why it is needed", "who would benefit"],
            "explain": "and explain whether you think it will happen.",
        },
        "key_points": [
            "change|improve",
            "town|city",
            "need|needed|problem",
            "people|benefit",
            "think|probably|might|will",
        ],
    },
    {
        "code": "SP3",
        "title": "Practice Part 3: Cities and change",
        "topic": "society",
        "difficulty": 4,
        "questions": [
            "Why do so many young people move to cities?",
            "What makes a city pleasant to live in?",
            "Should governments invest more in small towns?",
        ],
    },
    {
        "code": "SP3",
        "title": "Practice Part 3: Helping others",
        "topic": "society",
        "difficulty": 3,
        "questions": [
            "Are people less helpful than they used to be?",
            "Should schools ask pupils to do voluntary work?",
        ],
    },
]
