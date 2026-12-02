PHASES = [
    {
        'name': 'Phase 1 – AI Fundamentals',
        'level': 'Beginner',
        'color': '#6366f1',
        'topics': [
            'Introduction to Artificial Intelligence',
            'History and Evolution of AI',
            'Levels of AI – ANI, AGI and ASI',
            'Types of AI based on Functionality',
            'How Artificial Intelligence Works',
            'AI vs Machine Learning vs Deep Learning',
            'Applications of AI in Real Life',
            'Advantages and Disadvantages of AI',
            'AI Problem Solving and Decision Making',
            'AI Ethics, Bias, Privacy and Safety',
        ],
    },
    {
        'name': 'Phase 2 – Mathematics and Data',
        'level': 'Beginner to Intermediate',
        'color': '#0ea5a4',
        'topics': [
            'Introduction to Mathematics for AI',
            'Basic Statistics – Mean, Median, Mode',
            'Probability Fundamentals',
            'Linear Algebra – Vectors and Matrices',
            'Calculus Basics – Derivatives and Gradients',
            'Understanding Data – Structured and Unstructured',
            'Data Collection, Cleaning and Preprocessing',
            'Feature Engineering and Data Visualization',
        ],
    },
    {
        'name': 'Phase 3 – Machine Learning',
        'level': 'Intermediate',
        'color': '#f59e0b',
        'topics': [
            'Introduction to Machine Learning',
            'How Machine Learning Works',
            'Supervised Learning',
            'Unsupervised Learning',
            'Reinforcement Learning',
            'Regression Algorithms',
            'Classification Algorithms',
            'Clustering Algorithms',
            'Training Data, Testing Data and Validation',
            'Overfitting and Underfitting',
            'Model Evaluation Metrics',
            'Machine Learning Model Lifecycle',
        ],
    },
    {
        'name': 'Phase 4 – Deep Learning',
        'level': 'Intermediate to Advanced',
        'color': '#ec4899',
        'topics': [
            'Introduction to Deep Learning',
            'Artificial Neural Networks (ANN)',
            'Neurons and Activation Functions',
            'Forward Propagation and Backpropagation',
            'Convolutional Neural Networks (CNN)',
            'Recurrent Neural Networks (RNN) and LSTM',
            'Transformers and Attention Mechanism',
            'Model Optimization and Transfer Learning',
        ],
    },
    {
        'name': 'Phase 5 – Generative AI and LLMs',
        'level': 'Advanced',
        'color': '#8b5cf6',
        'topics': [
            'Introduction to Generative AI',
            'Large Language Models (LLMs)',
            'How LLMs Work',
            'Tokenization and Embeddings',
            'Prompt Engineering',
            'Transformer Architecture in Detail',
            'Fine-Tuning and Model Customization',
            'Retrieval-Augmented Generation (RAG)',
            'Vector Databases and Semantic Search',
            'LLM Evaluation, Hallucinations and Limitations',
        ],
    },
    {
        'name': 'Phase 6 – AI Agent Development',
        'level': 'Advanced',
        'color': '#ef4444',
        'topics': [
            'Introduction to AI Agents',
            'AI Agents vs AI Chatbots',
            'AI Agent Architecture',
            'Reasoning, Planning and Decision Making',
            'AI Agent Memory Systems',
            'Tools, Function Calling and API Integration',
            'Single-Agent and Multi-Agent Systems',
            'LangChain and LangGraph',
            'CrewAI and Agent Collaboration',
            'Model Context Protocol (MCP)',
            'AI Agent Evaluation, Security and Guardrails',
            'Complete Autonomous AI Agent Architecture',
        ],
    },
]

LESSONS = []
_lid = 0
for _pi, _ph in enumerate(PHASES):
    _ph['start'] = _lid + 1
    for _title in _ph['topics']:
        _lid += 1
        LESSONS.append({
            'id': _lid,
            'title': _title,
            'phase_index': _pi,
            'phase_name': _ph['name'],
            'level': _ph['level'],
            'color': _ph['color'],
        })
    _ph['end'] = _lid

LESSONS_BY_ID = {item['id']: item for item in LESSONS}


def default_questions_for_lesson(lesson_id: int) -> list[dict]:
    """Return 10 default AI test questions for any lesson 1-60."""
    meta = LESSONS_BY_ID[lesson_id]
    title = meta['title']
    phase = meta['phase_name']
    level = meta['level']

    if lesson_id == 1:
        return [
            {
                'question_text': 'Which best describes Artificial Intelligence (AI)?',
                'options': [
                    'A system that performs tasks needing human-like intelligence',
                    'A faster type of calculator',
                    'A kind of database',
                    'A website design tool',
                ],
                'correct_option': 0,
            },
            {
                'question_text': 'What does a modern AI model primarily learn patterns from?',
                'options': ['Electricity', 'Data', 'Screen size', 'Passwords'],
                'correct_option': 1,
            },
            {
                'question_text': 'Which is a real-world AI example?',
                'options': ['A paper map', 'A light switch', 'Netflix recommendations', 'A basic calculator'],
                'correct_option': 2,
            },
            {
                'question_text': 'What is the correct order of the basic AI workflow loop?',
                'options': [
                    'Decision → Data → Model → Learning',
                    'Data → Learning → Model → Decision → Feedback',
                    'Feedback → Hardware → Screen → Data',
                    'Model → Password → Output → Storage',
                ],
                'correct_option': 1,
            },
            {
                'question_text': 'How does AI differ from traditional rule-based automation?',
                'options': [
                    'AI learns patterns from data and adapts to new inputs',
                    'AI does not use computers',
                    'Traditional automation uses neural networks only',
                    'AI only works without electricity',
                ],
                'correct_option': 0,
            },
            {
                'question_text': 'How do AI systems make decisions on new inputs?',
                'options': [
                    'By guessing randomly every time',
                    'By converting input into numbers and scoring the most likely output',
                    'By asking a human to type every answer',
                    'By deleting previous training data',
                ],
                'correct_option': 1,
            },
            {
                'question_text': 'Which is a key advantage of AI systems?',
                'options': [
                    'They never need any data',
                    'They work 24/7 without fatigue and scale to huge datasets',
                    'They are always 100% error-free',
                    'They require zero computing power',
                ],
                'correct_option': 1,
            },
            {
                'question_text': 'Which is a common risk or limitation of AI?',
                'options': [
                    'AI can inherit bias from poor-quality training data',
                    'AI refuses to run on servers',
                    'AI cannot process numbers',
                    'AI works only on paper',
                ],
                'correct_option': 0,
            },
            {
                'question_text': 'What role does feedback play in the AI loop?',
                'options': [
                    'It slows down the display',
                    'It measures results and helps improve the model over time',
                    'It removes the model completely',
                    'It replaces the user interface',
                ],
                'correct_option': 1,
            },
            {
                'question_text': 'Which problem type is AI commonly used to solve?',
                'options': [
                    'Prediction, recognition, recommendation, and language understanding',
                    'Replacing physical power cables',
                    'Manufacturing wooden furniture by hand',
                    'Printing static paper flyers',
                ],
                'correct_option': 0,
            },
        ]

    return [
        {
            'question_text': f'What is the main focus of Lesson {lesson_id:02d}: "{title}"?',
            'options': [
                f'Understanding and applying {title} within {phase}',
                'Assembling desktop power supplies',
                'Formatting print newspapers',
                'Configuring unrelated office printers',
            ],
            'correct_option': 0,
        },
        {
            'question_text': f'Which phase of Nconix AI Academy Lab includes "{title}"?',
            'options': [
                'Graphic Print Design',
                phase,
                'Basic Typing Skills',
                'Hardware Soldering',
            ],
            'correct_option': 1,
        },
        {
            'question_text': f'What skill level is "{title}" designed for?',
            'options': [
                'Unrelated to AI engineering',
                'Hardware-only technicians',
                level,
                'Non-technical accounting only',
            ],
            'correct_option': 2,
        },
        {
            'question_text': f'Why is "{title}" important when building modern AI systems?',
            'options': [
                'It provides core concepts and reliable workflows for AI development',
                'It eliminates the need for any testing',
                'It replaces all software with paper forms',
                'It prevents models from reading data',
            ],
            'correct_option': 0,
        },
        {
            'question_text': f'In a practical "{title}" workflow, what should come first?',
            'options': [
                'Deploying to production without checks',
                'Clearly defining the problem and preparing clean inputs',
                'Deleting all evaluation metrics',
                'Ignoring data quality',
            ],
            'correct_option': 1,
        },
        {
            'question_text': f'How do AI engineers validate results in "{title}"?',
            'options': [
                'By never measuring accuracy',
                'By testing on real examples, measuring metrics, and iterating',
                'By hardcoding random outputs',
                'By disabling feedback loops',
            ],
            'correct_option': 1,
        },
        {
            'question_text': f'What happens when poor or biased inputs are used in "{title}"?',
            'options': [
                'The system automatically becomes 100% accurate',
                'Output quality drops and errors or bias can propagate',
                'Compute cost drops to zero',
                'No evaluation is needed',
            ],
            'correct_option': 1,
        },
        {
            'question_text': f'Which practice best supports reliability in "{title}"?',
            'options': [
                'Skipping documentation and version control',
                'Structured experimentation, validation, and human oversight',
                'Running untested code directly on user data',
                'Ignoring edge cases',
            ],
            'correct_option': 1,
        },
        {
            'question_text': f'How does "{title}" connect to the rest of {phase}?',
            'options': [
                'It is completely isolated from AI workflows',
                'It builds foundational techniques used across downstream AI tasks',
                'It only applies to static HTML styling',
                'It replaces Python and data pipelines',
            ],
            'correct_option': 1,
        },
        {
            'question_text': f'After watching the recording and studying "{title}", what is the best next step?',
            'options': [
                'Complete the lesson test and apply the concept in a hands-on exercise',
                'Clear all progress and skip validation',
                'Avoid testing with sample data',
                'Stop learning before completing the phase',
            ],
            'correct_option': 0,
        },
    ]
