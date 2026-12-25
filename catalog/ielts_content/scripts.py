# ruff: noqa: E501
"""Full listening scripts (speaker turns) keyed by question-set title.

Audio is generated from these once and stored; the text is shown to students
only in the answer review.
"""

SCRIPTS = {
    "Riverside Community Centre booking form": [
        ("Receptionist", "Good morning, Riverside Community Centre. How can I help?"),
        ("Maria", "Hello. I'd like to book a room for a weekly class, please."),
        ("Receptionist", "Of course. Let me open the form. Could I have your name?"),
        ("Maria", "It's Maria Delgado."),
        ("Receptionist", "Could you spell your surname for me?"),
        ("Maria", "Yes, it's D, E, L, G, A, D, O."),
        (
            "Receptionist",
            "Thank you. And what sort of class is it? We have painting and dance classes at the moment.",
        ),
        ("Maria", "It's a pottery class, for beginners."),
        (
            "Receptionist",
            "Lovely. Which day were you thinking of? Tuesdays are very busy, I'm afraid.",
        ),
        ("Maria", "I was hoping for Wednesday."),
        (
            "Receptionist",
            "Wednesday's taken by the choir. But Thursday evenings are free.",
        ),
        ("Maria", "Thursday would be fine. Every Thursday, then."),
        ("Receptionist", "And what time would you like to begin? Six?"),
        (
            "Maria",
            "Most people come straight from work, so seven would be better. Seven p.m.",
        ),
        ("Receptionist", "Seven o'clock. How many people are you expecting?"),
        (
            "Maria",
            "Twelve have signed up so far, but I think it'll grow to about eighteen.",
        ),
        (
            "Receptionist",
            "I'll put eighteen, so you get a room that's big enough. Do you need any equipment? A projector, perhaps?",
        ),
        (
            "Maria",
            "No projector, thanks. But I do like to play music while people work, so a sound system would be useful.",
        ),
        ("Receptionist", "A sound system. That's no problem at all."),
    ],
    "Riverside Community Centre – extra details": [
        (
            "Receptionist",
            "Right, Maria, let me tell you about the room. We've got three studios. The one on the second floor has the best view, but there's no lift.",
        ),
        ("Maria", "Clay is heavy, so stairs would be difficult."),
        (
            "Receptionist",
            "Then I'd suggest the ground-floor studio. It has a sink as well.",
        ),
        ("Maria", "Perfect, I'll take that one. What does it cost?"),
        (
            "Receptionist",
            "It's forty pounds a week. That includes cleaning after each class. Parking is separate, I'm afraid. It's two pounds per car, and there's a machine for drinks and snacks in the hall.",
        ),
        ("Maria", "That's reasonable. Do I have to pay today?"),
        (
            "Receptionist",
            "Not today, no. We ask for a deposit of fifty pounds by Friday, and then the first week's rent on the day you start.",
        ),
        (
            "Maria",
            "By Friday. OK, I'll do that online. Will you send me something in writing?",
        ),
        (
            "Receptionist",
            "Yes. We used to post a letter, but now everything goes by email. You'll have it this afternoon. We only use text messages if a class is cancelled.",
        ),
        ("Maria", "Great. Thank you for your help."),
    ],
    "Greenhill Park visitor map": [
        (
            "Ranger",
            "Hello everyone, and welcome to Greenhill Park. My name's Joe and I'm one of the rangers. Before you set off, let me explain the new layout. If you look at the map, you're standing at the main gate, at the bottom.",
        ),
        (
            "Ranger",
            "Bike hire has moved. It's now just inside the main gate, immediately on your left as you come in, so you can pick up a bike straight away.",
        ),
        (
            "Ranger",
            "The first-aid point is also close to the gate, but on the other side of the path. As you come in, it's immediately on your right.",
        ),
        (
            "Ranger",
            "Many of you will be looking for the café. Follow the main path straight ahead until you reach the lake. The café is right there, on the south shore, where the path meets the water, so there's a lovely view.",
        ),
        (
            "Ranger",
            "Now, the bird hide. We needed somewhere quiet, so we built it on the far side of the lake, on the north shore, directly opposite the café.",
        ),
        (
            "Ranger",
            "And finally the children's playground. It isn't beside the water any more, for safety reasons. Take the path to the west, away from the lake, and you'll find it next to the west exit.",
        ),
        (
            "Ranger",
            "The other two letters on the map are a picnic area and the ranger's office, and I'll show you those later.",
        ),
    ],
    "Greenhill Park volunteer roles": [
        (
            "Ranger",
            "Some of you have asked about volunteering, so let me run through the roles we have at the moment.",
        ),
        (
            "Ranger",
            "First, tree planting. This is very popular, but we only do it on Saturdays and Sundays, because that's when the tools and the supervisors are available.",
        ),
        (
            "Ranger",
            "Then there's bird counting. It's wonderful, but I should warn you: the birds are most active at sunrise, so you'd need to be here by five thirty in the morning.",
        ),
        (
            "Ranger",
            "If you don't like the idea of rain, you could help in the visitor centre. You'd be answering questions and running the small shop, and you'd be under a roof the whole time.",
        ),
        (
            "Ranger",
            "Litter patrol sounds dull, but it's actually great fun. Lots of parents come with their children. The little ones love using the grabbers, so it's perfect if you've got a family.",
        ),
        (
            "Ranger",
            "And lastly, guided walks. You can't simply turn up and lead a group, I'm afraid. We ask all our walk leaders to do a one-day course first, on safety and first aid.",
        ),
        (
            "Ranger",
            "None of the roles needs a car, and they've all been running for several years, so you'll have experienced people to help you.",
        ),
    ],
    "Students planning a transport survey": [
        (
            "Tom",
            "So, Aisha, we've got to finish the plan for our survey. I'm glad we chose student transport.",
        ),
        (
            "Aisha",
            "Me too. When Dr Evans gave us that list of topics, this wasn't even on it. But I spend two hours a day on buses, and you cycle through all that traffic, so it's something we both live with.",
        ),
        (
            "Tom",
            "Exactly. There's plenty of research on it already, so at least we'll have something to read. Now, how do we collect the data? We could stop people in the street.",
        ),
        (
            "Aisha",
            "In November? No, thank you. And counting traffic wouldn't tell us why people travel the way they do. I think an online questionnaire is the most sensible.",
        ),
        ("Tom", "Agreed. We'll get hundreds of answers that way."),
        (
            "Aisha",
            "We probably will, so I'm not concerned about numbers. My worry is who answers. It'll nearly all be first-years, because they're the ones who read those emails. So we'd have a very young sample.",
        ),
        (
            "Tom",
            "Good point. We could write to the older students directly. What did Dr Evans say when you showed her the draft?",
        ),
        (
            "Aisha",
            "She was happy with the length of the questions, and the deadline's fixed. But she said we should try it out on a small group first.",
        ),
        ("Tom", "A pilot study. OK. And how shall we present the results? Bar charts?"),
        (
            "Aisha",
            "Everybody does bar charts. Why don't we show journey times on a map of the city? You'd see the problem areas at once.",
        ),
        (
            "Tom",
            "I like that. I was going to suggest a short video, but a map is clearer. Let's do that.",
        ),
    ],
    "Transport survey – next steps": [
        ("Tom", "Let's write down who does what. The pilot first. Who shall we ask?"),
        (
            "Aisha",
            "My flatmate's in the engineering department, and she says her classmates would be happy to do it.",
        ),
        (
            "Tom",
            "Great, engineering students, then. I'll go through the questions again before we send them. Some of them sounded a bit biased. You know, 'How terrible is the bus service?'",
        ),
        (
            "Aisha",
            "Yes, we must take out any biased language. I'll arrange to see the sustainability officer. She has figures on car parking that we can use.",
        ),
        (
            "Tom",
            "The sustainability officer. Good. What about storing the answers? We can't just leave them on my laptop.",
        ),
        (
            "Aisha",
            "No, the rules are strict. Everything has to be kept on a secure drive. The university gives you one if you ask.",
        ),
        (
            "Tom",
            "I'll apply for a secure drive today. When's the final report due? The end of February?",
        ),
        (
            "Aisha",
            "The presentation is in February. The report is due at the end of March.",
        ),
        ("Tom", "The end of March. That's not as bad as I thought."),
    ],
    "Lecture: the history of urban rooftop gardens": [
        (
            "Lecturer",
            "Good afternoon. Today I'm going to talk about gardens in an unusual place: on top of buildings. The idea is far from new. Several centuries ago, people were already growing herbs on flat roofs. They weren't growing them for cooking, as you might expect. Their main purpose was medicinal; they were used to treat common illnesses.",
        ),
        (
            "Lecturer",
            "The modern rooftop garden is a rather different thing. Wet soil is extremely heavy, so the building underneath has to be able to bear it. That's why architects now insist on strong beams, usually made of steel, to carry the weight.",
        ),
        (
            "Lecturer",
            "So why go to all this trouble? There are several benefits. In summer, a layer of plants shades the roof, and studies show that it lowers temperatures inside the building by several degrees. Then there's water. When it rains heavily, a normal roof sends all the water into the street at once. Plants and soil hold it back, and this reduces the risk of flooding.",
        ),
        (
            "Lecturer",
            "Rooftop gardens are also good for wildlife. They're too high for most animals, but they're an excellent habitat for insects. Bees, in particular, do remarkably well there.",
        ),
        (
            "Lecturer",
            "If they're so useful, why don't we see them everywhere? The answer is simple. It's the cost. The initial cost of building one is high, and it takes many years to earn that money back. To deal with this, some cities now offer grants to the owners of buildings. A grant might pay for up to half of the work.",
        ),
        (
            "Lecturer",
            "Let me turn to people. Where a garden is shared by residents, researchers have noticed clear improvements in mental health. People feel calmer, and they get to know their neighbours.",
        ),
        (
            "Lecturer",
            "How do we know whether a garden is working? In the past, someone had to climb up and look. Now, small moisture sensors in the soil send information to a computer, and researchers can see exactly how much water is being held.",
        ),
        (
            "Lecturer",
            "And finally, the future. The most exciting designs combine plants with solar panels. The plants keep the panels cool, and cool panels produce more electricity. So the two work better together than either does alone.",
        ),
    ],
    "Practice: lost property office": [
        ("Clerk", "Lost property, good afternoon."),
        ("Traveller", "Hello. I think I left my bag on a bus this morning."),
        ("Clerk", "I'm sorry to hear that. What does it look like?"),
        ("Traveller", "It's a backpack. It's dark green, with a black strap."),
        ("Clerk", "Dark green. And which bus were you on?"),
        (
            "Traveller",
            "The forty-two. I usually take the twenty-four, but it was late.",
        ),
        ("Clerk", "The number forty-two. Was there anything valuable inside?"),
        (
            "Traveller",
            "My laptop. There was a book and an umbrella too, but it's the laptop I'm worried about.",
        ),
        (
            "Clerk",
            "I can't see it here yet, but bags often arrive the next day. We keep everything for thirty days, so please call again tomorrow.",
        ),
        ("Traveller", "Thirty days. Thank you, I will."),
    ],
    "Practice: gym membership enquiry": [
        ("Assistant", "Hi, welcome to the gym. Are you interested in joining?"),
        ("Customer", "Yes. What kinds of membership do you have?"),
        (
            "Assistant",
            "There's a standard one at thirty-five pounds a month, a family one, and a student one.",
        ),
        ("Customer", "I'm at the university, so I'd like the student membership."),
        ("Assistant", "Good choice. That's twenty-four pounds a month."),
        ("Customer", "Twenty-four pounds. Does that include any classes?"),
        (
            "Assistant",
            "You get one free class. It used to be dance, but at the moment it's yoga, on Monday evenings.",
        ),
        ("Customer", "Yoga sounds perfect."),
    ],
}

# Map drawn for the labelling task (fractions of width / height; y grows down).
PARK_MAP = {
    "type": "map",
    "title": "Greenhill Park",
    "lake": [0.60, 0.42, 0.36, 0.26],
    "paths": [
        [[0.60, 1.0], [0.60, 0.56]],
        [[0.60, 0.74], [0.08, 0.74]],
        [
            [0.60, 0.74],
            [0.90, 0.74],
            [0.90, 0.20],
            [0.60, 0.20],
            [0.30, 0.20],
            [0.30, 0.74],
        ],
    ],
    "text": [
        ["Lake", 0.60, 0.42],
        ["Main gate", 0.60, 0.965],
        ["West exit", 0.075, 0.81],
    ],
    "labels": {
        "A": [0.52, 0.88],
        "B": [0.68, 0.88],
        "C": [0.60, 0.60],
        "D": [0.90, 0.47],
        "E": [0.60, 0.24],
        "F": [0.13, 0.66],
        "G": [0.30, 0.20],
    },
}

CAMPUS_MAP = {
    "type": "map",
    "title": "Hillside College campus",
    "lake": None,
    "paths": [
        [[0.50, 1.0], [0.50, 0.12]],
        [[0.10, 0.55], [0.90, 0.55]],
        [[0.10, 0.25], [0.90, 0.25]],
    ],
    "text": [
        ["Main entrance", 0.50, 0.965],
        ["Fountain", 0.50, 0.55],
        ["River", 0.50, 0.05],
    ],
    "labels": {
        "A": [0.36, 0.78],
        "B": [0.64, 0.78],
        "C": [0.20, 0.47],
        "D": [0.80, 0.47],
        "E": [0.20, 0.17],
        "F": [0.80, 0.17],
    },
}
