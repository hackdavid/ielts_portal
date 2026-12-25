# ruff: noqa: E501
"""PTE writing and reading bank."""

# (difficulty, topic, passage, key points)
SWT = {
    "mock1": [
        (
            3,
            "environment",
            "In the 1970s, hillsides across Nepal were losing trees so quickly that some experts predicted they would be bare within a generation. The government owned the forests, but it had too few staff to protect them, and villagers had no reason to limit what they took. The policy changed when control was handed to local user groups. Each group agrees its own rules, sells some timber and spends the income on schools, paths and new planting. Satellite images now show that forest cover has increased substantially. Researchers point out that success is not automatic: groups work best when poorer households have a real voice in decisions, because they depend most on the forest for fuel and fodder.",
            [
                "forest|forests|trees",
                "local|community|user groups|villagers",
                "government",
                "rules|control|manage|managed",
                "increased|recovered|recovery|grown",
                "poorer|poor|households|voice",
            ],
        ),
        (
            4,
            "technology",
            "Weather forecasts have become far more accurate, yet they still fail to protect many people from floods. The reason is rarely the science. A warning issued by a national centre must travel through several offices before it reaches a village, and it often arrives as a technical statement about millimetres of rain. Projects in several river basins have tried a different approach. Volunteers upstream read a simple gauge and phone families downstream as soon as the water passes a painted mark. The message is short, comes from a person the family knows and says exactly what to do. Evaluations suggest that these systems save lives at very low cost, although they rely on volunteers who must be trained and thanked if they are to stay.",
            [
                "forecasts|forecast|warnings|warning",
                "flood|floods",
                "villages|village|families|people",
                "volunteers",
                "simple|short|clear",
                "lives|save|cost|cheap",
                "upstream|downstream|gauge|phone",
            ],
        ),
    ],
    "mock2": [
        (
            3,
            "health",
            "Walking is so ordinary that it is seldom described as exercise. However, long-term studies of office workers show that people who walk briskly for thirty minutes a day have a lower risk of heart disease than those who drive everywhere, even when their diets are similar. Walking also appears to improve mood, partly because it takes people outdoors. City planners can make a difference here. Where pavements are wide, shaded and well lit, residents walk more without being told to. In other words, a healthy habit may depend less on individual willpower than on the design of the street outside the front door.",
            [
                "walking|walk",
                "health|healthy|heart",
                "thirty|30|daily",
                "mood|outdoors",
                "city|street|streets|pavements|planners",
                "design|willpower",
            ],
        ),
    ],
    "practice": [
        (
            2,
            "food",
            "Fermenting vegetables is an old way to keep food through the winter. Leaves such as mustard or radish are left to wilt, packed tightly in a jar and kept warm for several days. Natural bacteria turn the sugar into acid, which stops the food from going bad. The result is light, lasts for months and has a pleasant sour taste. Today scientists are interested in it for another reason: fermented food may support healthy bacteria in the body.",
            [
                "fermenting|fermentation|fermented",
                "vegetables|leaves|food",
                "winter|months|keep|preserve",
                "bacteria",
                "acid|sour",
                "healthy|health|body",
            ],
        ),
        (
            3,
            "education",
            "Many parents believe that children learn a second language best if they start as early as possible. Young children do acquire natural pronunciation more easily, but research shows that older learners make faster progress in grammar and vocabulary because they already understand how languages work. What matters more than age is the number of hours of meaningful contact with the language. A ten-year-old who uses English every day will soon overtake a six-year-old who hears it once a week.",
            [
                "language|languages",
                "young|early|children",
                "pronunciation",
                "older",
                "grammar|vocabulary|faster",
                "hours|contact|practice|use|daily",
            ],
        ),
        (
            5,
            "economy",
            "Hydropower is often presented as the natural future of mountain economies, since steep rivers offer cheap and renewable energy. The picture is more complicated. Rivers fed by snow and monsoon rain run high in summer and low in winter, exactly when demand for heating and lighting peaks. Large dams can store water, but they flood farmland and are vulnerable to earthquakes and sediment. Some planners therefore argue for a mixture: smaller plants spread across many valleys, combined with solar power, which performs well on clear winter days, and trade in electricity with neighbouring countries. Such a system would be harder to manage but considerably more resilient.",
            [
                "hydropower|rivers|river",
                "winter|season|seasonal|summer",
                "dams|dam",
                "solar",
                "small|smaller|mixture|mix|combination",
                "trade|neighbouring",
                "resilient|reliable",
            ],
        ),
    ],
}

# (difficulty, topic, prompt, key points)
WE = {
    "mock1": [
        (
            3,
            "technology",
            "Many young people now learn new skills from free online videos instead of attending classes. Do the advantages of this trend outweigh the disadvantages? Support your answer with reasons and examples from your own experience.",
            [
                "online|videos|video|internet",
                "learn|learning|skills",
                "free|cost|cheap|affordable",
                "teacher|teachers|classes|classroom",
                "feedback|quality|guidance",
                "advantage|advantages|benefit|benefits",
                "disadvantage|disadvantages|drawback|drawbacks",
            ],
        ),
    ],
    "mock2": [
        (
            4,
            "economy",
            "Some people think that governments should encourage educated young people to stay and work in their own country rather than move abroad. To what extent do you agree? Support your opinion with reasons and examples.",
            [
                "abroad|overseas|foreign",
                "government|governments",
                "young|graduates|educated",
                "jobs|work|employment|opportunities",
                "country|nation|economy",
                "skills|experience|knowledge",
                "remittance|money|income|salary",
            ],
        ),
    ],
    "practice": [
        (
            2,
            "health",
            "Should schools give students more time for sport and physical activity? Explain your view with reasons and examples.",
            [
                "school|schools|students",
                "sport|sports|physical|exercise",
                "health|healthy|fitness",
                "study|academic|lessons|learning",
                "time",
                "teamwork|confidence|stress",
            ],
        ),
        (
            3,
            "travel",
            "Tourism brings money to mountain communities, but it can also damage the environment. How can this problem be solved? Give reasons and examples.",
            [
                "tourism|tourists|tourist",
                "environment|pollution|waste|rubbish",
                "local|community|communities",
                "money|income|jobs",
                "rules|limit|fee|permit|government",
                "solution|solve|reduce",
            ],
        ),
        (
            5,
            "society",
            "'Success is mostly a matter of luck.' Discuss this statement and give your own opinion, using reasons and examples.",
            [
                "success|successful",
                "luck|lucky|chance|fortune",
                "hard work|effort|work",
                "opportunity|opportunities|family|background",
                "skill|skills|talent|education",
                "opinion|believe|view",
            ],
        ),
    ],
}

WEM = {
    "mock1": [
        (
            3,
            "work",
            "You recently bought a pair of walking boots online, but the wrong size was delivered. Write an email to the shop. In your email you should: explain the problem; say when you need the correct boots and why; ask how the exchange will work.",
            [
                "boots",
                "size|wrong",
                "order|ordered|bought|delivered",
                "need|trip|trek",
                "exchange|replace|replacement|return",
                "how|when|could",
            ],
        ),
    ],
    "mock2": [
        (
            3,
            "society",
            "Your neighbourhood group is organising a clean-up day. Write an email to a local café owner. In your email you should: describe the event; ask the owner to support it; suggest one benefit for the café.",
            [
                "clean|clean-up|cleaning",
                "saturday|sunday|day|date|event",
                "neighbourhood|neighborhood|community|local",
                "support|help|donate|provide|offer",
                "customers|advertise|publicity|benefit",
                "tea|coffee|food|drinks|snacks|café|cafe",
            ],
        ),
    ],
    "practice": [
        (
            2,
            "travel",
            "You are visiting a friend in another city next month. Write an email to your friend. In your email you should: say when you will arrive; ask about the weather; suggest something to do together.",
            [
                "arrive|arriving|visit",
                "month|date|friday|saturday",
                "weather|cold|rain|warm",
                "together|we could|let's",
                "see you|looking forward|excited",
            ],
        ),
        (
            3,
            "education",
            "You want to join an evening computer course, but the class is full. Write an email to the course organiser. In your email you should: explain why you want to join; ask about other dates; request more information about the cost.",
            [
                "course|class",
                "full|join|place",
                "work|job|skills|improve",
                "dates|date|another|other|next",
                "cost|price|fee|fees",
                "information|details",
            ],
        ),
        (
            4,
            "work",
            "Your manager has asked staff for ideas to make the office quieter. Write an email to your manager. In your email you should: describe the main cause of the noise; suggest two changes; explain how the changes would help.",
            [
                "noise|noisy|loud",
                "phone|calls|meetings|conversations|traffic",
                "suggest|could|propose",
                "room|area|headphones|rules",
                "concentrate|focus|productive|productivity",
                "help|improve|benefit",
            ],
        ),
    ],
}

# Gaps: {answer/distractor/distractor/distractor}. (difficulty, topic, text)
RW_FIB = {
    "mock1": [
        (
            2,
            "culture",
            "Momo is a small dumpling that has become one of the most {popular/famously/likes/crowded} snacks in Nepal. The filling is wrapped in thin dough and {steamed/boiled up/steaming/smoked} for about ten minutes. It is usually {served/serving/spent/kept} with a spicy tomato sauce, and every family {claims/tells/speaks/argues} to have the best recipe.",
        ),
        (
            3,
            "environment",
            "Snow leopards are difficult to count {because/despite/although/unless} they live alone in steep, rocky country. Researchers now {rely on/depend/look/result in} cameras that are triggered by movement. Each animal has a {unique/single/lonely/usual} pattern of spots, so individuals can be {identified/identity/noticed to/invented} from a photograph.",
        ),
        (
            3,
            "economy",
            "Small loans can help a family {set up/put off/give up/turn down} a business, but they are not a solution to every problem. Borrowers who receive {training/trains/trainers/trained} as well as money are more likely to succeed. Without it, a loan may simply {add to/reduce/get over/point to} the pressure on a household that already has {debts/depths/doubts/duties}.",
        ),
        (
            4,
            "science",
            "Earthquakes cannot be predicted with any {accuracy/accurate/accurately/exact}, but their effects can be reduced. Buildings that bend slightly are less {likely/probable/possible/able} to collapse than rigid ones. For this {reason/cause/result/purpose}, engineers place steel bars inside concrete columns, {allowing/allow/letting to/permitted} them to move without breaking.",
        ),
        (
            4,
            "education",
            "Reading for pleasure has been {linked/joined/tied up/attached} to better results in subjects as different as history and mathematics. One explanation is vocabulary: children who read {widely/width/largely/broad} meet words that are rarely used in {conversation/converse/conversing/talkative}. Another is concentration, a skill that is {increasingly/increase/increased/more} hard to develop in a world of short messages.",
        ),
    ],
    "mock2": [
        (
            3,
            "travel",
            "The first road into the valley was {completed/completing/finished up/full} in the 1950s. Before then, even cars had to be {carried/worn/lifted off/driven} over the hills by teams of porters. The road brought goods and visitors, but it also {led to/caused of/arrived/brought in to} rapid growth, and the fields around the city soon {disappeared/disappear/vanishes/missed}.",
        ),
    ],
    "practice": [
        (
            1,
            "food",
            "Rice needs a lot of {water/watery/waters/wet} to grow. Farmers plant it when the rain {begins/begin/beginning/begun} in June. They {harvest/harvests/harvesting/buy} it in autumn, when the fields turn {yellow/yellows/colour/ripe up}.",
        ),
        (
            3,
            "health",
            "Drinking tea and coffee in {moderate/moderation/moderately/modern} amounts is not harmful for most adults. Problems tend to {arise/raise/rise up/arouse} when people drink them late in the day, since caffeine {remains/remain/rests/leaves} in the body for several hours and can {disturb/annoy/disturbing/upset of} sleep.",
        ),
        (
            5,
            "society",
            "Migration is seldom the result of a single {factor/factory/fact/feature}. People weigh what they might gain {against/beside/versus to/instead} what they would leave behind, and their decisions are {shaped/formed up/shape/figured} by family expectations as much as by wages. Policies that ignore this {complexity/complex/complexes/complicated} rarely achieve their aims.",
        ),
    ],
}

# Word-bank gaps: {answer}; extra bank words follow. (difficulty, topic, text, extras)
R_FIB = {
    "mock1": [
        (
            2,
            "travel",
            "The airport at Lukla is one of the shortest in the world. Its runway is built on a {slope} so that planes slow down as they land. Flights operate mainly in the {morning}, when the wind is light. If clouds {cover} the hills, passengers may have to {wait} for days.",
            ["flat", "arrive", "evening"],
        ),
        (
            3,
            "technology",
            "Solar water pumps are changing farming on the plains. Unlike diesel pumps, they have no {fuel} costs once they are installed. Farmers can {irrigate} their fields in the dry season and grow a second {crop}. The main {obstacle} is the price, which many cannot pay without a loan.",
            ["benefit", "rainfall", "machine"],
        ),
        (
            3,
            "culture",
            "Traditional paper is made from the {bark} of a bush that grows in the hills. The plant is cut above the root, so it grows again within a few {years}. The paper is strong and resists {insects}, which is why it was used for official {documents} for centuries.",
            ["flowers", "metals", "days"],
        ),
        (
            4,
            "science",
            "A map is never neutral. Every map-maker must {select} what to show and what to leave out, and these choices {reflect} the purpose of the map. A tourist map may {exaggerate} the size of a temple, while a road map will {omit} it completely.",
            ["measure", "invent", "forbid"],
        ),
    ],
    "mock2": [
        (
            3,
            "environment",
            "Rhododendrons flower at different times on the same mountain. Those on the lower slopes {bloom} in early spring, while those near the tree line may wait until {May}. As average temperatures rise, this {pattern} is shifting, and insects that depend on the flowers must {adapt} quickly.",
            ["freeze", "colour", "ignore"],
        ),
    ],
    "practice": [
        (
            1,
            "education",
            "Our college opens at eight. Students can eat {breakfast} in the canteen before class. Lessons {last} for fifty minutes, and there is a short {break} after each one. The library is open until late in the {evening}.",
            ["last night", "sleep", "table"],
        ),
        (
            3,
            "health",
            "Mental health is as important as physical health, yet many people are {reluctant} to talk about it. A friend who listens without {judging} can make a real difference. If a low mood {lasts} for several weeks, it is wise to seek professional {advice}.",
            ["advise", "happily", "ends"],
        ),
        (
            4,
            "economy",
            "When a bridge or road is planned, the {benefits} are easy to list, but the costs are often {underestimated}. Studies of large projects show that most finish late and over {budget}. Planners could avoid this by {comparing} each proposal with similar projects from the past.",
            ["income", "celebrated", "avoided"],
        ),
    ],
}

# (difficulty, topic, passage, question, options, correct indexes)
MCM_R = {
    "mock1": [
        (
            3,
            "environment",
            "After the climbing season, teams of guides carry rubbish down from the high camps of the world's tallest mountain. The work is dangerous and slow, because empty oxygen bottles and torn tents are often frozen into the ice. Climbers now pay a deposit that is returned only if they bring back a fixed weight of waste. The rule has reduced new litter near base camp, though it is harder to check what is left higher up.",
            "According to the passage, which statements are true?",
            [
                "Some of the rubbish is trapped in ice.",
                "Climbers can lose money if they leave waste behind.",
                "All rubbish above base camp has been removed.",
                "Guides refuse to work at high camps.",
                "The rule has had some effect at lower altitude.",
            ],
            [0, 1, 4],
        ),
        (
            4,
            "education",
            "Exam results tell us what a student could do on one morning. They say little about curiosity, persistence or the ability to work with others, qualities that employers often mention first. Supporters of exams reply that these qualities are difficult to measure fairly, and that any alternative would give an advantage to students whose teachers know them well. A sensible compromise may be to use exams for knowledge and to assess longer projects for everything else.",
            "Which points does the writer make?",
            [
                "Exams measure performance at a single moment.",
                "Employers do not value teamwork.",
                "Judging personal qualities fairly is hard.",
                "Projects could be used together with exams.",
                "Exams should be abolished.",
            ],
            [0, 2, 3],
        ),
    ],
    "mock2": [
        (
            3,
            "health",
            "Street food has a poor reputation, but a survey of forty stalls found that most of them cooked food to order at a high temperature, which kills harmful bacteria. The risks came from elsewhere: plates washed in cold water, and raw salad prepared hours in advance. Stall owners who attended a two-hour course made lasting improvements.",
            "Which statements does the survey support?",
            [
                "Food cooked to order was usually safe.",
                "Raw salad could be a source of risk.",
                "Stalls should be closed.",
                "Short training made a difference.",
                "Most stalls reheated old food.",
            ],
            [0, 1, 3],
        ),
    ],
    "practice": [
        (
            2,
            "travel",
            "The night bus is cheaper than the plane, and it saves the cost of a hotel. However, the seats are narrow and the road is rough. Older travellers usually fly, while students choose the bus.",
            "What does the passage say about the night bus?",
            [
                "It costs less than flying.",
                "It has wide seats.",
                "Students often use it.",
                "It runs only in summer.",
            ],
            [0, 2],
        ),
        (
            3,
            "technology",
            "Digital maps have made travel easier, but they may weaken our sense of direction. In one study, drivers who followed spoken instructions could not draw the route afterwards, while those who used a paper map could. The authors suggest looking at the whole route before setting off and turning the voice off on familiar roads.",
            "Which statements are true according to the passage?",
            [
                "Paper-map users remembered the route better.",
                "Voice guidance helped drivers remember the route.",
                "The authors advise viewing the full route first.",
                "The authors say digital maps should be banned.",
            ],
            [0, 2],
        ),
        (
            5,
            "society",
            "Volunteers are frequently described as free labour, a phrase that misleads in two ways. First, they are not free: they need training, supervision and insurance. Second, treating them as labour ignores why they come. Most stay because of friendships and a sense of purpose, and they leave when they are given tasks that nobody else wants. Organisations that understand this spend more on volunteers, not less, and lose fewer of them.",
            "Which ideas are expressed by the writer?",
            [
                "Volunteers cost organisations money.",
                "Volunteers mainly want to gain qualifications.",
                "Dull tasks cause volunteers to leave.",
                "Spending on volunteers can reduce losses.",
                "Volunteers should replace paid staff.",
            ],
            [0, 2, 3],
        ),
    ],
}

MCS_R = {
    "mock1": [
        (
            3,
            "culture",
            "When a carved window is stolen from an old house, the loss is not only artistic. Each window was made for a particular wall, by a carver whose family may have served the same street for generations. Placed in a gallery, it becomes a beautiful object; it no longer tells us how people looked out at their neighbours.",
            "What is the writer's main point?",
            [
                "Carved windows are too expensive.",
                "An object loses meaning when it is removed from its place.",
                "Galleries should not charge visitors.",
                "Modern carvers are less skilled.",
            ],
            1,
        ),
        (
            4,
            "science",
            "It is tempting to believe that more information always leads to better decisions. Yet when doctors in one trial were given ten additional test results, most of them irrelevant, their diagnoses became slower and slightly less accurate. The extra data did not replace good judgement; it competed with it for attention.",
            "What did the trial suggest?",
            [
                "Doctors need longer training.",
                "Irrelevant information can harm decisions.",
                "Medical tests are usually wrong.",
                "Fast decisions are always better.",
            ],
            1,
        ),
    ],
    "mock2": [
        (
            3,
            "economy",
            "The village shop survives not because it is cheap but because it is flexible. It opens when the first bus leaves, keeps parcels for neighbours and lets families pay at the end of the month. No supermarket has found a way to copy that.",
            "Why does the shop survive, according to the writer?",
            [
                "Its prices are low.",
                "It offers services that suit local people.",
                "There is no supermarket nearby.",
                "It receives government support.",
            ],
            1,
        ),
    ],
    "practice": [
        (
            1,
            "education",
            "The museum is free for students on Tuesdays. On other days a ticket costs two hundred rupees. The museum is closed on public holidays.",
            "When can students enter without paying?",
            ["Every day", "On Tuesdays", "On public holidays", "At weekends"],
            1,
        ),
        (
            3,
            "environment",
            "Farmers on the plains once treated wild elephants simply as a danger. Several villages now grow lemon trees and chilli around their fields, because elephants avoid both. The animals keep their old routes, and the farmers have a new crop to sell.",
            "What is an advantage of the new method?",
            [
                "Elephants have left the area.",
                "Farmers gain extra income.",
                "Fields no longer need water.",
                "Tourists visit the farms.",
            ],
            1,
        ),
        (
            5,
            "society",
            "Languages do not die because they are difficult or lack words for modern life. They fade when parents, often with the best intentions, decide that another language will serve their children better. It follows that saving a language has less to do with dictionaries than with changing what parents expect from the future.",
            "According to the writer, a language is most likely to survive if",
            [
                "linguists publish better dictionaries.",
                "its grammar is simplified.",
                "parents believe it will be useful to their children.",
                "it borrows modern words.",
            ],
            2,
        ),
    ],
}

# Sentences in the correct order. (difficulty, topic, sentences)
RO = {
    "mock1": [
        (
            3,
            "culture",
            [
                "Before radio arrived, news in the hills travelled at walking speed.",
                "It was carried by runners, who ran in stages between small post houses.",
                "At each post house, a fresh runner took the bag and set off immediately.",
                "In this way, a letter could cross the country in a matter of days.",
            ],
        ),
        (
            4,
            "science",
            [
                "Scientists once assumed that plants were passive victims of insects.",
                "That view changed when they noticed that damaged leaves release chemicals into the air.",
                "These chemicals attract wasps, which feed on the insects causing the damage.",
                "Even more surprisingly, neighbouring plants respond to the same signal.",
                "They begin producing bitter compounds before a single insect has arrived.",
            ],
        ),
    ],
    "mock2": [
        (
            3,
            "health",
            [
                "A new clinic opened in the valley last spring.",
                "At first, few people came, because they did not know the staff.",
                "The nurses therefore began visiting homes in the evenings.",
                "Within three months, the waiting room was full.",
            ],
        ),
    ],
    "practice": [
        (
            1,
            "food",
            [
                "First, wash the rice in cold water.",
                "Then put it in a pot with twice as much water.",
                "Bring it to the boil and cover it.",
                "Finally, leave it to rest for five minutes before serving.",
            ],
        ),
        (
            3,
            "technology",
            [
                "In 2010, a small group of students built a website for used textbooks.",
                "They expected it to serve only their own college.",
                "Within a year, however, it was being used across the city.",
                "That success persuaded them to turn the project into a company.",
            ],
        ),
        (
            5,
            "economy",
            [
                "Minimum wages are usually defended on moral grounds.",
                "Economists, by contrast, tend to ask whether they destroy jobs.",
                "Early studies suggested that they did, though the data were limited.",
                "Later work, which compared neighbouring regions, found little effect.",
                "The debate has consequently shifted from whether to set a minimum to how high it should be.",
            ],
        ),
    ],
}

ITEMS = {
    "SWT": SWT,
    "WE": WE,
    "WEM": WEM,
    "RW_FIB": RW_FIB,
    "R_FIB": R_FIB,
    "MCM_R": MCM_R,
    "MCS_R": MCS_R,
    "RO": RO,
}
