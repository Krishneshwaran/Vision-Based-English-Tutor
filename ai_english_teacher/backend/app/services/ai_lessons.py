import random
import json
from typing import Dict, List, Any
from groq import Groq
from bson import ObjectId

from app.core.config import get_settings
from app.models.models import Lesson, Progress

settings = get_settings()

groq_client = Groq(api_key=settings.groq_api_key)

class AILessonGenerator:
    def __init__(self):
        self.client = groq_client

    async def _analyze_user_performance(self, user_level: str, user_progress: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze user performance to determine strengths, weaknesses, and next best topic"""

        if not user_progress:
            # New user - start with first module
            curriculum = self._get_curriculum_for_level(user_level)
            return {
                "recommended_module": curriculum["modules"][0],
                "reason": "New user - starting with foundational concepts",
                "performance_score": 0,
                "weak_areas": [],
                "strong_areas": []
            }

        # Analyze activity performance from user progress data
        validation_performance = {}

        for progress_item in user_progress:
            if progress_item.get("completed"):
                # For completed lessons, we can analyze based on stored data
                # This is a simplified version - in practice, we'd want to analyze the actual validation results
                module_id = progress_item.get("module_id", "")
                if module_id:
                    # Assume good performance for completed modules (this can be enhanced)
                    # In a full implementation, we'd store detailed validation results
                    pass

        # For now, use a simpler analysis based on completed modules
        completed_module_ids = [p.get("module_id", "") for p in user_progress if p.get("completed", False)]

        # Calculate basic performance score
        total_attempts = len(user_progress)
        completed_count = len(completed_module_ids)
        avg_score = (completed_count / max(total_attempts, 1)) * 100

        # Use AI to analyze patterns and recommend next topic
        curriculum = self._get_curriculum_for_level(user_level)
        modules = curriculum["modules"]

        # If user has some completed modules, prioritize sequential progression
        for module in modules:
            if module["id"] not in completed_module_ids:
                return {
                    "recommended_module": module,
                    "reason": "Sequential progression through curriculum",
                    "performance_score": avg_score,
                    "weak_areas": [],  # Simplified for now
                    "strong_areas": []  # Simplified for now
                }

        # All modules completed - recommend review
        return {
            "recommended_module": modules[0],
            "reason": "All modules completed - reviewing fundamentals",
            "performance_score": avg_score,
            "weak_areas": [],
            "strong_areas": []
        }

    async def generate_lesson(self, user_level: str, user_progress: List[Dict[str, Any]] = None, module_id: str = None) -> Dict[str, Any]:
        """Generate an AI-driven lesson based on user performance analysis or specific module"""

        if module_id:
            # Generate lesson for specific module
            curriculum = self._get_curriculum_for_level(user_level)
            modules = curriculum["modules"]
            next_module = next((m for m in modules if m["id"] == module_id), None)
            if not next_module:
                raise ValueError(f"Module {module_id} not found for level {user_level}")

            analysis = {
                "recommended_module": next_module,
                "reason": f"User requested specific module: {next_module['title']}",
                "performance_score": 0,
                "weak_areas": [],
                "strong_areas": []
            }
        else:
            # Analyze user performance to determine next best topic
            analysis = await self._analyze_user_performance(user_level, user_progress or [])
            next_module = analysis["recommended_module"]

        print(f"AI Analysis - Recommended module: {next_module['title']}")
        print(f"Reason: {analysis['reason']}")
        print(f"Performance score: {analysis['performance_score']:.1f}%")
        if analysis['weak_areas']:
            print(f"Weak areas: {', '.join(analysis['weak_areas'])}")
        if analysis['strong_areas']:
            print(f"Strong areas: {', '.join(analysis['strong_areas'])}")

        # Generate lesson content based on module
        lesson_content = {
            "objective": f"Master {next_module['title']} - {next_module['definition']}",
            "vocabulary": [],  # Will be populated from examples
            "grammar_focus": next_module["title"],
            "explanation": next_module["explanation"],
            "examples": next_module["examples"],
            "dialogue": f"Example conversation demonstrating {next_module['title'].lower()}.",
            "tips": next_module["usage_patterns"]
        }

        # Generate activities based on module exercises
        activities = []
        for i, exercise in enumerate(next_module["exercises"]):
            activity = {
                "id": f"{user_level}_{next_module['id']}_exercise_{i}",
                "type": exercise["type"],
                "title": f"Exercise {i+1}: {exercise['question']}",
                "description": exercise["question"],
                "instruction": exercise["question"],
                "validation_type": exercise["validation_type"],
                "required_completions": 1,
                "current_progress": 0,
                "is_completed": False
            }

            # Copy exercise-specific properties
            exercise_keys = ["correct_answers", "options", "correct_answer", "text", "incorrect_sentences",
                           "correct_sentences", "sentences", "hints", "story_starter", "requirements",
                           "situations", "topics", "starters", "direct_sentences", "sentence_pairs",
                           "informal_sentences", "required_sentences", "words", "word_count", "slides"]
            for key in exercise_keys:
                if key in exercise:
                    activity[key] = exercise[key]

            activities.append(activity)

        # Create roadmap structure
        curriculum = self._get_curriculum_for_level(user_level)
        modules = curriculum["modules"]
        completed_module_ids = [p.get("module_id", "") for p in (user_progress or []) if p.get("completed", False)]

        total_modules = len(modules)
        completed_count = len(completed_module_ids)
        current_module_index = next((i for i, m in enumerate(modules) if m["id"] == next_module["id"]), 0)

        roadmap = {
            "total_modules": total_modules,
            "completed_modules": completed_count,
            "current_module": current_module_index + 1,
            "module_title": next_module["title"],
            "module_order": next_module["order"],
            "is_locked": False,
            "estimated_time": f"{len(activities) * 8} minutes",
            "progress_percentage": int((completed_count / total_modules) * 100) if total_modules > 0 else 0,
            "ai_analysis": {
                "reason": analysis["reason"],
                "performance_score": analysis["performance_score"],
                "weak_areas": analysis["weak_areas"],
                "strong_areas": analysis["strong_areas"]
            }
        }

        return {
            "module_id": next_module["id"],
            "title": next_module["title"],
            "content": lesson_content,
            "activities": activities,
            "roadmap": roadmap,
            "level": user_level,
            "ai_analysis": analysis,
            "lesson_id": f"{user_level}_{next_module['id']}_{random.randint(1000, 9999)}"
        }

    def _get_curriculum_for_level(self, level: str) -> Dict[str, Any]:
        """Get comprehensive English curriculum for each level"""

        curriculum = {
            "beginner": {
                "modules": [
                    {
                        "id": "nouns_basics",
                        "title": "Nouns - The Building Blocks",
                        "order": 1,
                        "definition": "Nouns are words that name people, places, things, or ideas. They are the basic building blocks of sentences.",
                        "explanation": "Nouns can be common (book, city) or proper (London, John). They can be singular or plural, and countable or uncountable.",
                        "examples": [
                            "Person: teacher, doctor, student",
                            "Place: school, park, home",
                            "Thing: book, computer, apple",
                            "Idea: love, freedom, happiness"
                        ],
                        "usage_patterns": [
                            "Subject: The teacher explains the lesson.",
                            "Object: I read a book.",
                            "Possessive: John's car is red."
                        ],
                        "exercises": [
                            {
                                "type": "identification",
                                "question": "Identify the nouns in: 'Mary goes to school every day.'",
                                "correct_answers": ["mary", "school", "day"],
                                "validation_type": "noun_identification"
                            },
                            {
                                "type": "classification",
                                "question": "Classify these as person, place, or thing: teacher, London, book",
                                "correct_answers": ["person", "place", "thing"],
                                "validation_type": "noun_classification"
                            }
                        ]
                    },
                    {
                        "id": "pronouns_basics",
                        "title": "Pronouns - Word Replacers",
                        "order": 2,
                        "definition": "Pronouns are words that replace nouns to avoid repetition. They refer back to a noun mentioned earlier.",
                        "explanation": "Personal pronouns (I, you, he, she, it, we, they) replace specific people or things. Possessive pronouns show ownership.",
                        "examples": [
                            "I am a student. (replaces speaker)",
                            "You are my friend. (replaces listener)",
                            "He/She is happy. (replaces male/female)",
                            "It is raining. (replaces weather/thing)"
                        ],
                        "usage_patterns": [
                            "Subject: She is reading.",
                            "Object: Give it to me.",
                            "Possessive: This is my book."
                        ],
                        "exercises": [
                            {
                                "type": "replacement",
                                "question": "Replace the nouns with pronouns: 'John has a car. John drives the car.'",
                                "correct_answers": ["he", "his"],
                                "validation_type": "pronoun_replacement"
                            }
                        ]
                    },
                    {
                        "id": "present_simple",
                        "title": "Present Simple - Daily Routines",
                        "order": 3,
                        "definition": "Present Simple tense describes habits, routines, facts, and general truths that happen regularly.",
                        "explanation": "Use present simple for things that happen every day, scientific facts, and permanent situations.",
                        "examples": [
                            "I eat breakfast every morning.",
                            "She works in a bank.",
                            "The sun rises in the east.",
                            "Water boils at 100°C."
                        ],
                        "usage_patterns": [
                            "Habit: I brush my teeth twice a day.",
                            "Fact: London is in England.",
                            "Schedule: The train leaves at 9 PM."
                        ],
                        "exercises": [
                            {
                                "type": "sentence_formation",
                                "question": "Write sentences about your daily routine using present simple:",
                                "required_sentences": 3,
                                "validation_type": "present_simple_usage"
                            }
                        ]
                    },
                    {
                        "id": "basic_adjectives",
                        "title": "Adjectives - Descriptive Words",
                        "order": 4,
                        "definition": "Adjectives are words that describe or modify nouns, giving more information about their qualities.",
                        "explanation": "Adjectives answer questions like: What kind? Which one? How many? They usually come before nouns.",
                        "examples": [
                            "Color: red, blue, green",
                            "Size: big, small, tall",
                            "Opinion: beautiful, ugly, delicious",
                            "Age: young, old, new"
                        ],
                        "usage_patterns": [
                            "Before noun: A beautiful flower",
                            "After verb: The flower is beautiful.",
                            "With linking verbs: She looks happy."
                        ],
                        "exercises": [
                            {
                                "type": "description",
                                "question": "Describe these objects using 3 adjectives each: car, house, person",
                                "validation_type": "adjective_usage"
                            }
                        ]
                    }
                ]
            },
            "intermediate": {
                "modules": [
                    {
                        "id": "past_tenses",
                        "title": "Past Tenses - Storytelling",
                        "order": 1,
                        "definition": "Past tenses describe actions or situations that happened and finished before now. They help us tell stories about the past.",
                        "explanation": "English has three main past tenses: Past Simple (for completed actions), Past Continuous (for ongoing actions in the past), and Past Perfect (for actions that happened before other past actions). Each tense has specific uses and time expressions that help indicate when something happened.",
                        "examples": [
                            "Past Simple: I visited Paris last year. (completed action)",
                            "Past Continuous: I was watching TV when she called. (ongoing action interrupted)",
                            "Past Perfect: I had finished my homework before dinner. (action completed before another)",
                            "Storytelling: Yesterday, I woke up early and went to the market. While I was shopping, I met an old friend. We had lunch together and talked about our childhood memories."
                        ],
                        "usage_patterns": [
                            "Past Simple: yesterday, last week, in 2020, when I was young",
                            "Past Continuous: while, when, as, all day yesterday",
                            "Past Perfect: before, after, already, just, never, ever, since, for"
                        ],
                        "exercises": [
                            {
                                "type": "multiple_choice",
                                "question": "Choose the correct past tense form: 'I ________ (watch) TV when the power went out.'",
                                "options": ["watched", "was watching", "had watched"],
                                "correct_answer": "was watching",
                                "explanation": "Use Past Continuous for an ongoing action that was interrupted.",
                                "validation_type": "past_tense_multiple_choice"
                            },
                            {
                                "type": "fill_blanks",
                                "question": "Complete the story with the correct past tense forms:",
                                "text": "Last weekend, I ________ (decide) to visit my grandmother. While I ________ (drive) to her house, I ________ (see) a beautiful sunset. When I ________ (arrive), she ________ (already prepare) dinner for us.",
                                "correct_answers": ["decided", "was driving", "saw", "arrived", "had already prepared"],
                                "validation_type": "past_tense_fill_blanks"
                            },
                            {
                                "type": "sentence_correction",
                                "question": "Correct the mistakes in these sentences:",
                                "incorrect_sentences": [
                                    "I was eating dinner when the phone ring.",
                                    "She had visit Paris before she moved there.",
                                    "While I walked home, I see my friend."
                                ],
                                "correct_sentences": [
                                    "I was eating dinner when the phone rang.",
                                    "She had visited Paris before she moved there.",
                                    "While I was walking home, I saw my friend."
                                ],
                                "validation_type": "past_tense_correction"
                            },
                            {
                                "type": "tense_transformation",
                                "question": "Change these present tense sentences to appropriate past tenses:",
                                "sentences": [
                                    "I eat breakfast at 8 AM every day.",
                                    "She works in a bank.",
                                    "They live in London."
                                ],
                                "hints": [
                                    "Use Past Simple for habits in the past",
                                    "Use Past Simple for completed actions",
                                    "Use Past Simple for states that ended"
                                ],
                                "validation_type": "past_tense_transformation"
                            },
                            {
                                "type": "story_completion",
                                "question": "Complete this story by writing 3-4 sentences using different past tenses:",
                                "story_starter": "Yesterday was a very interesting day. I woke up early and decided to go for a walk in the park.",
                                "requirements": "Use at least one Past Simple, one Past Continuous, and one Past Perfect in your story.",
                                "validation_type": "past_tense_story"
                            }
                        ]
                    },
                    {
                        "id": "present_continuous",
                        "title": "Present Continuous - Current Actions",
                        "order": 2,
                        "definition": "Present Continuous describes actions happening right now or around the current time.",
                        "explanation": "Formed with 'be' + verb-ing. Used for temporary actions, changing situations, and future arrangements.",
                        "examples": [
                            "Right now: I am writing an email.",
                            "Temporary: She is living in London this month.",
                            "Future: We are meeting tomorrow.",
                            "Changing: The weather is getting warmer."
                        ],
                        "usage_patterns": [
                            "Current activity: He is playing football.",
                            "Temporary situation: I am staying at a hotel.",
                            "Future plan: They are coming next week."
                        ],
                        "exercises": [
                            {
                                "type": "situation_description",
                                "question": "Describe what's happening in these situations using present continuous:",
                                "situations": ["busy street", "party", "classroom"],
                                "validation_type": "continuous_tense"
                            }
                        ]
                    },
                    {
                        "id": "comparative_superlative",
                        "title": "Comparatives & Superlatives - Making Comparisons",
                        "order": 3,
                        "definition": "Comparative adjectives compare two things. Superlative adjectives compare three or more things.",
                        "explanation": "Short adjectives: add -er/-est. Long adjectives: use more/most. Irregular forms exist.",
                        "examples": [
                            "Comparative: bigger, more interesting, better",
                            "Superlative: biggest, most interesting, best",
                            "Usage: Paris is more beautiful than London. Paris is the most beautiful city."
                        ],
                        "usage_patterns": [
                            "Two items: A is bigger than B.",
                            "Multiple items: A is the biggest.",
                            "With 'than': She's taller than her sister."
                        ],
                        "exercises": [
                            {
                                "type": "comparison_writing",
                                "question": "Write comparative and superlative sentences about these topics:",
                                "topics": ["cities", "animals", "movies"],
                                "validation_type": "comparison_forms"
                            }
                        ]
                    },
                    {
                        "id": "conditionals",
                        "title": "Conditionals - If Clauses",
                        "order": 4,
                        "definition": "Conditional sentences express hypothetical situations and their consequences.",
                        "explanation": "Zero conditional for general truths, First for real possibilities, Second for hypothetical present/future, Third for past hypotheticals.",
                        "examples": [
                            "Zero: If it rains, the ground gets wet.",
                            "First: If it rains tomorrow, I'll stay home.",
                            "Second: If I won the lottery, I would travel the world.",
                            "Third: If I had studied harder, I would have passed."
                        ],
                        "usage_patterns": [
                            "Advice: If I were you, I would study more.",
                            "Regret: If I had known, I would have come.",
                            "Future: If it doesn't rain, we'll go to the beach."
                        ],
                        "exercises": [
                            {
                                "type": "conditional_completion",
                                "question": "Complete these conditional sentences:",
                                "starters": ["If I had more time,", "If she calls,", "If they don't hurry,"],
                                "validation_type": "conditional_structures"
                            }
                        ]
                    }
                ]
            },
            "advanced": {
                "modules": [
                    {
                        "id": "passive_voice",
                        "title": "Passive Voice - Focus on the Action",
                        "order": 1,
                        "definition": "Passive voice emphasizes the action or result rather than who performs the action.",
                        "explanation": "Formed with 'be' + past participle. Used when the doer is unknown, unimportant, or obvious.",
                        "examples": [
                            "Active: Someone stole my wallet. → Passive: My wallet was stolen.",
                            "Active: They are building a new school. → Passive: A new school is being built.",
                            "Active: People speak English here. → Passive: English is spoken here."
                        ],
                        "usage_patterns": [
                            "Unknown doer: The painting was stolen.",
                            "Process: The cake is made with flour and eggs.",
                            "Official: The law was passed in 2020."
                        ],
                        "exercises": [
                            {
                                "type": "voice_transformation",
                                "question": "Change these active sentences to passive voice:",
                                "sentences": ["They built this house in 1990.", "Someone will repair the car.", "People use computers every day."],
                                "validation_type": "passive_construction"
                            }
                        ]
                    },
                    {
                        "id": "reported_speech",
                        "title": "Reported Speech - Indirect Communication",
                        "order": 2,
                        "definition": "Reported speech conveys what someone said without using their exact words.",
                        "explanation": "Changes pronouns, tenses, and time expressions when reporting what was said earlier.",
                        "examples": [
                            "Direct: 'I love chocolate,' she said. → Reported: She said that she loved chocolate.",
                            "Direct: 'I'm going tomorrow,' he said. → Reported: He said that he was going the next day.",
                            "Questions: 'Where do you live?' → 'He asked where I lived.'"
                        ],
                        "usage_patterns": [
                            "Statements: He said that he was tired.",
                            "Questions: She asked if I was coming.",
                            "Commands: The teacher told us to be quiet."
                        ],
                        "exercises": [
                            {
                                "type": "speech_transformation",
                                "question": "Convert these direct speech sentences to reported speech:",
                                "direct_sentences": ["'I am happy,' she said.", "'What time is it?' he asked.", "'Don't go,' I said."],
                                "validation_type": "reported_speech"
                            }
                        ]
                    },
                    {
                        "id": "complex_structures",
                        "title": "Complex Sentence Structures",
                        "order": 3,
                        "definition": "Complex sentences combine independent and dependent clauses using conjunctions and relative pronouns.",
                        "explanation": "Use subordinating conjunctions (although, because, when) and relative pronouns (who, which, that) to create sophisticated sentences.",
                        "examples": [
                            "Although it was raining, we went for a walk.",
                            "The book that I bought yesterday is interesting.",
                            "She works hard because she wants to succeed.",
                            "The man who lives next door is a doctor."
                        ],
                        "usage_patterns": [
                            "Contrast: Although it was expensive, I bought it.",
                            "Reason: I stayed home because I was tired.",
                            "Definition: The person who called is my friend."
                        ],
                        "exercises": [
                            {
                                "type": "complex_construction",
                                "question": "Combine these simple sentences into complex ones:",
                                "sentence_pairs": [["It was raining.", "We went out."], ["She is talented.", "She works hard."]],
                                "validation_type": "complex_sentences"
                            }
                        ]
                    },
                    {
                        "id": "academic_writing",
                        "title": "Academic Writing - Formal Expression",
                        "order": 4,
                        "definition": "Academic writing uses formal language, complex structures, and objective tone for scholarly communication.",
                        "explanation": "Avoids contractions, colloquialisms, and personal pronouns. Uses passive voice, complex vocabulary, and formal linking words.",
                        "examples": [
                            "Formal: It has been observed that... (not: People think that...)",
                            "Objective: The research indicates... (not: I think...)",
                            "Complex: Notwithstanding the challenges... (not: But there are problems...)"
                        ],
                        "usage_patterns": [
                            "Introduction: This study examines...",
                            "Discussion: The findings suggest...",
                            "Conclusion: In conclusion, it can be stated..."
                        ],
                        "exercises": [
                            {
                                "type": "formal_rewriting",
                                "question": "Rewrite these informal sentences in academic style:",
                                "informal_sentences": ["Kids love video games.", "I think climate change is bad.", "People should recycle."],
                                "validation_type": "academic_style"
                            }
                        ]
                    }
                ]
            }
        }

        return curriculum.get(level, curriculum["beginner"])

    def _create_lesson_prompt(self, level: str, topic: str, progress: List[Dict[str, Any]] = None) -> str:
        """Create prompt for AI lesson generation"""
        progress_summary = ""
        if progress:
            recent_topics = [p.get("topic", "") for p in progress[-3:]]  # Last 3 lessons
            progress_summary = f"Recent topics covered: {', '.join(recent_topics)}. "

        # Level-specific guidance
        level_guidance = {
            "beginner": "Use simple vocabulary, basic sentence structures, and common everyday words. Focus on practical communication.",
            "intermediate": "Use moderately complex vocabulary and grammar. Include professional and everyday contexts. Challenge the student appropriately.",
            "advanced": "Use sophisticated vocabulary, complex grammar structures, and academic/professional language. Include nuanced concepts and cultural context."
        }

        guidance = level_guidance.get(level, level_guidance["intermediate"])

        return f"""
Create an English lesson for {level} level students on the topic: "{topic}".

{progress_summary}

IMPORTANT: Generate general, adaptable content that can be applied to various contexts. Avoid specific scenarios or hardcoded examples. Focus on building fundamental {level} level skills.

Return ONLY a JSON object with this exact structure. Do not include any other text, explanations, or formatting:

{{
  "objective": "Clear, general learning objective for {level} level English development",
  "vocabulary": ["word1", "word2", "word3", "word4", "word5", "word6", "word7", "word8"],
  "grammar_focus": "General grammar point appropriate for {level} level",
  "explanation": "General explanation of language concepts and skills to develop",
  "examples": ["General example 1", "General example 2", "General example 3"],
  "dialogue": "General sample dialogue showing natural language usage",
  "tips": ["General learning tip 1", "General learning tip 2", "General learning tip 3"]
}}

Make the content flexible and applicable to multiple situations, not specific to particular topics or scenarios.
"""

    def _generate_unique_activities(self, level: str, topic: str, content: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generate interactive activities with input validation for the lesson roadmap"""

        vocabulary = content.get("vocabulary", [])
        grammar_focus = content.get("grammar_focus", "")

        if level == "beginner":
            activities = [
                {
                    "id": f"{level}_vocabulary_input",
                    "type": "vocabulary_input",
                    "title": "Vocabulary Practice",
                    "description": "Type each vocabulary word correctly to practice spelling",
                    "instruction": "Enter the correct spelling for each word:",
                    "items": vocabulary[:4],
                    "validation_type": "exact_match",
                    "required_completions": 4,
                    "current_progress": 0,
                    "is_completed": False
                },
                {
                    "id": f"{level}_sentence_building",
                    "type": "sentence_input",
                    "title": "Build Simple Sentences",
                    "description": "Create simple sentences using the vocabulary words",
                    "instruction": "Write a simple sentence using at least one vocabulary word:",
                    "examples": ["I like apples.", "The cat is big."],
                    "validation_type": "sentence_structure",
                    "min_words": 3,
                    "required_completions": 3,
                    "current_progress": 0,
                    "is_completed": False
                },
                {
                    "id": f"{level}_word_order",
                    "type": "word_order_input",
                    "title": "Word Order Challenge",
                    "description": "Arrange the words to form correct sentences",
                    "instruction": "Rearrange these words to make a correct sentence:",
                    "word_sets": [
                        ["hello", "my", "name", "is"],
                        ["I", "like", "to", "eat"],
                        ["the", "weather", "is", "nice"]
                    ],
                    "validation_type": "word_order",
                    "required_completions": 3,
                    "current_progress": 0,
                    "is_completed": False
                }
            ]
        elif level == "intermediate":
            activities = [
                {
                    "id": f"{level}_grammar_application",
                    "type": "grammar_input",
                    "title": f"Practice {grammar_focus}",
                    "description": f"Apply {grammar_focus.lower()} in your sentences",
                    "instruction": f"Write sentences using {grammar_focus.lower()}:",
                    "examples": content.get("examples", [])[:2],
                    "validation_type": "grammar_check",
                    "grammar_rule": grammar_focus,
                    "required_completions": 4,
                    "current_progress": 0,
                    "is_completed": False
                },
                {
                    "id": f"{level}_conversation_builder",
                    "type": "conversation_input",
                    "title": "Build a Conversation",
                    "description": "Continue the dialogue by writing appropriate responses",
                    "instruction": "Read the dialogue and write the next response:",
                    "dialogue_starter": "Person A: Hello! How are you today?",
                    "validation_type": "conversation_logic",
                    "required_completions": 3,
                    "current_progress": 0,
                    "is_completed": False
                },
                {
                    "id": f"{level}_vocabulary_usage",
                    "type": "vocabulary_application",
                    "title": "Vocabulary in Context",
                    "description": "Use vocabulary words in meaningful sentences",
                    "instruction": "Write sentences using these vocabulary words:",
                    "word_sets": [vocabulary[i:i+2] for i in range(0, len(vocabulary), 2)][:3],
                    "validation_type": "vocabulary_usage",
                    "required_completions": 3,
                    "current_progress": 0,
                    "is_completed": False
                }
            ]
        else:  # advanced
            activities = [
                {
                    "id": f"{level}_complex_sentence",
                    "type": "advanced_grammar_input",
                    "title": "Complex Sentence Construction",
                    "description": f"Create complex sentences using {grammar_focus.lower()}",
                    "instruction": f"Write complex sentences demonstrating {grammar_focus.lower()}:",
                    "validation_type": "complex_structure",
                    "grammar_rule": grammar_focus,
                    "min_clauses": 2,
                    "required_completions": 3,
                    "current_progress": 0,
                    "is_completed": False
                },
                {
                    "id": f"{level}_opinion_expression",
                    "type": "opinion_input",
                    "title": "Express Your Opinion",
                    "description": "Write well-structured opinions using advanced vocabulary",
                    "instruction": "Express your opinion on a topic using advanced vocabulary:",
                    "topics": ["technology", "environment", "education"],
                    "validation_type": "opinion_structure",
                    "min_sentences": 4,
                    "required_completions": 2,
                    "current_progress": 0,
                    "is_completed": False
                },
                {
                    "id": f"{level}_persuasive_writing",
                    "type": "persuasive_input",
                    "title": "Persuasive Writing",
                    "description": "Write persuasive paragraphs using advanced language structures",
                    "instruction": "Write a persuasive paragraph on an important topic:",
                    "validation_type": "persuasive_structure",
                    "min_words": 100,
                    "required_completions": 1,
                    "current_progress": 0,
                    "is_completed": False
                }
            ]

        return activities

    def validate_activity_input(self, activity_id: str, user_input: str, activity_data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate user input for curriculum-based activities"""

        validation_type = activity_data.get("validation_type", "")
        current_progress = activity_data.get("current_progress", 0)
        required_completions = activity_data.get("required_completions", 1)

        is_valid = False
        feedback = ""
        updated_progress = current_progress

        try:
            if validation_type == "noun_identification":
                # Identify nouns in a sentence
                correct_answers = activity_data.get("correct_answers", [])
                user_answers = [word.strip().lower() for word in user_input.split(",")]
                correct_answers_lower = [ans.lower() for ans in correct_answers]

                # Check if user identified most of the nouns correctly
                correct_count = sum(1 for ans in user_answers if ans in correct_answers_lower)
                if correct_count >= len(correct_answers) * 0.7:  # 70% correct
                    is_valid = True
                    feedback = f"Good job! You identified {correct_count}/{len(correct_answers)} nouns correctly."
                    updated_progress = min(current_progress + 1, required_completions)
                else:
                    feedback = f"You identified {correct_count}/{len(correct_answers)} nouns. The correct nouns are: {', '.join(correct_answers)}"

            elif validation_type == "noun_classification":
                # Classify nouns into categories
                correct_answers = activity_data.get("correct_answers", [])
                user_input_lower = user_input.lower().strip()

                # Simple check - if user mentions the categories
                categories_mentioned = sum(1 for category in ["person", "place", "thing"] if category in user_input_lower)
                if categories_mentioned >= 2:
                    is_valid = True
                    feedback = "Good classification of nouns!"
                    updated_progress = min(current_progress + 1, required_completions)
                else:
                    feedback = "Try classifying the nouns into categories like person, place, or thing."

            elif validation_type == "pronoun_replacement":
                # Replace nouns with pronouns
                correct_answers = activity_data.get("correct_answers", [])
                user_answers = [word.strip().lower() for word in user_input.split(",")]

                if len(user_answers) == len(correct_answers) and all(ans in correct_answers for ans in user_answers):
                    is_valid = True
                    feedback = "Perfect pronoun replacement!"
                    updated_progress = min(current_progress + 1, required_completions)
                else:
                    feedback = f"Incorrect. Expected pronouns: {', '.join(correct_answers)}"

            elif validation_type == "present_simple_usage":
                # Check present simple sentences
                sentences = [s.strip() for s in user_input.split(".") if s.strip()]
                valid_sentences = 0

                for sentence in sentences:
                    # Basic check for present simple structure
                    if len(sentence.split()) >= 3 and not any(word in sentence.lower() for word in ["am", "is", "are", "was", "were"]):
                        # Check for base form verbs (very basic check)
                        valid_sentences += 1

                if valid_sentences >= 2:
                    is_valid = True
                    feedback = f"Good present simple usage! You wrote {valid_sentences} valid sentences."
                    updated_progress = min(current_progress + 1, required_completions)
                else:
                    feedback = "Try writing sentences using present simple tense (I eat, She works, etc.)"

            elif validation_type == "adjective_usage":
                # Check adjective usage in descriptions
                descriptions = [d.strip() for d in user_input.split(",") if d.strip()]
                valid_descriptions = 0

                for desc in descriptions:
                    words = desc.split()
                    # Check if description has adjectives (basic check)
                    if len(words) >= 3:
                        valid_descriptions += 1

                if valid_descriptions >= 2:
                    is_valid = True
                    feedback = f"Great descriptions! You created {valid_descriptions} adjective descriptions."
                    updated_progress = min(current_progress + 1, required_completions)
                else:
                    feedback = "Try describing objects using multiple adjectives (big red car, beautiful sunny day, etc.)"

            elif validation_type == "past_tense_multiple_choice":
                # Multiple choice past tense question
                correct_answer = activity_data.get("correct_answer", "").lower().strip()
                user_answer = user_input.lower().strip()

                if user_answer == correct_answer:
                    is_valid = True
                    feedback = "🎉 Excellent! That's the correct past tense form. " + activity_data.get("explanation", "")
                    updated_progress = min(current_progress + 1, required_completions)
                else:
                    feedback = f"Not quite right. The correct answer is '{correct_answer}'. {activity_data.get('explanation', '')}"

            elif validation_type == "past_tense_fill_blanks":
                # Fill in the blanks with correct past tense forms
                correct_answers = activity_data.get("correct_answers", [])
                user_input_lower = user_input.lower().strip()

                # Check if all correct verbs are present in the user's completed story
                correct_count = 0
                for correct_verb in correct_answers:
                    if correct_verb.lower() in user_input_lower:
                        correct_count += 1

                if correct_count >= len(correct_answers) * 0.8:  # 80% correct
                    is_valid = True
                    feedback = f"🌟 Fantastic! You got {correct_count}/{len(correct_answers)} past tense forms correct in your story."
                    updated_progress = min(current_progress + 1, required_completions)
                else:
                    feedback = f"You included {correct_count}/{len(correct_answers)} correct forms. The correct verbs to include are: {', '.join(correct_answers)}"

            elif validation_type == "past_tense_correction":
                # Correct mistakes in past tense sentences
                correct_sentences = activity_data.get("correct_sentences", [])
                user_sentences = [s.strip() for s in user_input.split(".") if s.strip()]

                correct_count = 0
                corrections_needed = []

                for i, user_sentence in enumerate(user_sentences):
                    if i < len(correct_sentences):
                        correct_sentence = correct_sentences[i]
                        # Simple similarity check (could be improved with better NLP)
                        user_words = set(user_sentence.lower().split())
                        correct_words = set(correct_sentence.lower().split())
                        similarity = len(user_words.intersection(correct_words)) / len(correct_words.union(user_words))

                        if similarity > 0.7:  # 70% similar
                            correct_count += 1
                        else:
                            corrections_needed.append(f"Your: '{user_sentence}' → Correct: '{correct_sentence}'")

                if correct_count >= len(correct_sentences) * 0.7:
                    is_valid = True
                    feedback = f"⭐ Great corrections! You got {correct_count}/{len(correct_sentences)} sentences right."
                    updated_progress = min(current_progress + 1, required_completions)
                else:
                    feedback = f"You corrected {correct_count}/{len(correct_sentences)} sentences. Corrections needed:\n" + "\n".join(corrections_needed[:2])

            elif validation_type == "past_tense_transformation":
                # Transform present to past tense
                sentences = [s.strip() for s in user_input.split(".") if s.strip()]
                hints = activity_data.get("hints", [])

                valid_transforms = 0
                feedback_parts = []

                for i, sentence in enumerate(sentences):
                    has_past_marker = any(marker in sentence.lower() for marker in ["ed ", "was ", "were ", "did ", "had "])
                    if has_past_marker:
                        valid_transforms += 1
                        feedback_parts.append(f"✓ Sentence {i+1}: Good past tense usage")
                    else:
                        if i < len(hints):
                            feedback_parts.append(f"✗ Sentence {i+1}: {hints[i]}")

                if valid_transforms >= len(sentences) * 0.8:
                    is_valid = True
                    feedback = f"🎯 Excellent transformations! {valid_transforms}/{len(sentences)} sentences correctly changed to past tense."
                    updated_progress = min(current_progress + 1, required_completions)
                else:
                    feedback = f"You transformed {valid_transforms}/{len(sentences)} sentences correctly:\n" + "\n".join(feedback_parts)

            elif validation_type == "past_tense_story":
                # Write a story using different past tenses
                story_text = user_input.strip()
                word_count = len(story_text.split())

                # Check for different past tense markers
                has_simple_past = any(word.endswith(ending) for word in story_text.split() for ending in ["ed", "d"]) or "did" in story_text.lower()
                has_continuous = "was " in story_text.lower() or "were " in story_text.lower()
                has_perfect = "had " in story_text.lower()

                tense_count = sum([has_simple_past, has_continuous, has_perfect])

                if word_count >= 30 and tense_count >= 2:
                    is_valid = True
                    feedback = f"📖 Wonderful storytelling! Your story uses {tense_count} different past tenses and has {word_count} words. Great job incorporating past simple, continuous, and perfect!"
                    updated_progress = min(current_progress + 1, required_completions)
                elif word_count < 30:
                    feedback = f"Your story needs more detail. Currently {word_count} words - try to write at least 30 words using different past tenses."
                else:
                    feedback = f"Good length! Try to include more past tense variety. You used {tense_count}/3 types (simple past, past continuous, past perfect)."

            elif validation_type == "continuous_tense":
                # Check present continuous usage
                sentences = [s.strip() for s in user_input.split(".") if s.strip()]
                valid_sentences = 0

                for sentence in sentences:
                    # Check for present continuous structure
                    if " is " in sentence or " are " in sentence or " am " in sentence:
                        if "ing " in sentence:
                            valid_sentences += 1

                if valid_sentences >= 2:
                    is_valid = True
                    feedback = f"Excellent present continuous! You wrote {valid_sentences} valid sentences."
                    updated_progress = min(current_progress + 1, required_completions)
                else:
                    feedback = "Use present continuous: am/is/are + verb-ing (I am eating, She is running)"

            elif validation_type == "comparison_forms":
                # Check comparative and superlative usage
                user_input_lower = user_input.lower()
                has_comparative = any(word in user_input_lower for word in ["er ", "more ", "than"])
                has_superlative = any(word in user_input_lower for word in ["est ", "most ", "the "])

                if has_comparative and has_superlative:
                    is_valid = True
                    feedback = "Perfect! You used both comparative and superlative forms."
                    updated_progress = min(current_progress + 1, required_completions)
                elif has_comparative:
                    feedback = "Good comparative usage! Now try adding superlative forms (biggest, most interesting)."
                elif has_superlative:
                    feedback = "Good superlative usage! Now try adding comparative forms (bigger, more interesting)."
                else:
                    feedback = "Try using comparative (bigger than) and superlative (the biggest) forms."

            elif validation_type == "conditional_structures":
                # Check conditional sentence structure
                starters = activity_data.get("starters", [])
                user_sentences = [s.strip() for s in user_input.split(".") if s.strip()]

                valid_conditionals = 0
                for sentence in user_sentences:
                    if "if " in sentence.lower() and ("would " in sentence.lower() or "could " in sentence.lower()):
                        valid_conditionals += 1

                if valid_conditionals >= len(starters):
                    is_valid = True
                    feedback = f"Excellent conditional sentences! You completed {valid_conditionals} conditionals."
                    updated_progress = min(current_progress + 1, required_completions)
                else:
                    feedback = "Complete the conditional sentences using 'If... would/could...' structure."

            elif validation_type == "passive_construction":
                # Check passive voice construction
                sentences = activity_data.get("sentences", [])
                user_sentences = [s.strip() for s in user_input.split(".") if s.strip()]

                valid_passives = 0
                for sentence in user_sentences:
                    # Check for passive structure (was/were/is/are + past participle)
                    if any(aux in sentence.lower() for aux in ["was ", "were ", "is ", "are "]) and "ed " in sentence:
                        valid_passives += 1

                if valid_passives >= len(sentences):
                    is_valid = True
                    feedback = f"Perfect passive voice! You transformed {valid_passives} sentences."
                    updated_progress = min(current_progress + 1, required_completions)
                else:
                    feedback = "Use passive voice: was/were/is/are + past participle (was built, is eaten)"

            elif validation_type == "reported_speech":
                # Check reported speech transformation
                direct_sentences = activity_data.get("direct_sentences", [])
                user_sentences = [s.strip() for s in user_input.split(".") if s.strip()]

                valid_reports = 0
                for sentence in user_sentences:
                    # Check for reported speech markers
                    if any(marker in sentence.lower() for marker in ["said that", "asked if", "told me"]):
                        valid_reports += 1

                if valid_reports >= len(direct_sentences):
                    is_valid = True
                    feedback = f"Excellent reported speech! You transformed {valid_reports} sentences."
                    updated_progress = min(current_progress + 1, required_completions)
                else:
                    feedback = "Use reported speech: He said that..., She asked if..., etc."

            elif validation_type == "complex_sentences":
                # Check complex sentence construction
                sentence_pairs = activity_data.get("sentence_pairs", [])
                user_sentences = [s.strip() for s in user_input.split(".") if s.strip()]

                valid_complex = 0
                for sentence in user_sentences:
                    # Check for complex sentence markers
                    has_conjunction = any(conj in sentence.lower() for conj in ["although", "because", "when", "if", "since"])
                    has_clause = "," in sentence and len(sentence.split(",")) >= 2

                    if has_conjunction or has_clause:
                        valid_complex += 1

                if valid_complex >= len(sentence_pairs):
                    is_valid = True
                    feedback = f"Excellent complex sentences! You created {valid_complex} complex structures."
                    updated_progress = min(current_progress + 1, required_completions)
                else:
                    feedback = "Combine the sentences using conjunctions (although, because, when) or relative clauses."

            elif validation_type == "academic_style":
                # Check academic writing style
                informal_sentences = activity_data.get("informal_sentences", [])
                user_sentences = [s.strip() for s in user_input.split(".") if s.strip()]

                valid_academic = 0
                for sentence in user_sentences:
                    # Check for academic style (no contractions, formal language)
                    has_contractions = any(cont in sentence.lower() for cont in ["don't", "can't", "won't", "i'm"])
                    has_informal = any(word in sentence.lower() for word in ["kids", "stuff", "really", "super"])

                    if not has_contractions and not has_informal and len(sentence.split()) >= 8:
                        valid_academic += 1

                if valid_academic >= len(informal_sentences):
                    is_valid = True
                    feedback = f"Excellent academic writing! You rewrote {valid_academic} sentences formally."
                    updated_progress = min(current_progress + 1, required_completions)
                else:
                    feedback = "Use formal academic style: no contractions, formal vocabulary, objective tone."

            elif validation_type == "exact_match":
                # Check exact word matching
                items = activity_data.get("items", [])
                user_words = [word.strip().lower() for word in user_input.split(",")]

                correct_matches = 0
                for item in items:
                    if item.lower() in user_words:
                        correct_matches += 1

                if correct_matches >= len(items):
                    is_valid = True
                    feedback = f"Perfect spelling! You got all {correct_matches} words correct."
                    updated_progress = min(current_progress + 1, required_completions)
                else:
                    feedback = f"You spelled {correct_matches}/{len(items)} words correctly. Check your spelling."

            elif validation_type == "sentence_structure":
                # Check sentence structure and grammar
                min_words = activity_data.get("min_words", 10)
                word_count = len(user_input.split())

                if word_count >= min_words:
                    # Basic sentence structure check
                    has_subject = any(word in user_input.lower() for word in ["i", "you", "he", "she", "it", "we", "they", "this", "that"])
                    has_verb = any(word in user_input.lower() for word in ["is", "are", "was", "were", "has", "have", "do", "does"])

                    if has_subject and has_verb:
                        is_valid = True
                        feedback = f"Good sentence structure! You wrote {word_count} words."
                        updated_progress = min(current_progress + 1, required_completions)
                    else:
                        feedback = "Make sure your sentences have a subject and a verb."
                else:
                    feedback = f"Write at least {min_words} words. You wrote {word_count}."

            elif validation_type == "opinion_structure":
                # Check opinion/debate structure
                min_sentences = activity_data.get("min_sentences", 3)
                sentences = [s.strip() for s in user_input.split(".") if s.strip()]

                if len(sentences) >= min_sentences:
                    is_valid = True
                    feedback = f"Good opinion structure! You wrote {len(sentences)} sentences."
                    updated_progress = min(current_progress + 1, required_completions)
                else:
                    feedback = f"Write at least {min_sentences} sentences expressing your opinion."

            elif validation_type == "persuasive_structure":
                # Check persuasive/presentation structure
                min_words = activity_data.get("min_words", 100)
                word_count = len(user_input.split())

                if word_count >= min_words:
                    is_valid = True
                    feedback = f"Excellent presentation! You wrote {word_count} words."
                    updated_progress = min(current_progress + 1, required_completions)
                else:
                    feedback = f"Write at least {min_words} words for your presentation. You wrote {word_count}."

            else:
                # Default validation
                if len(user_input.strip()) > 10:
                    is_valid = True
                    feedback = "Input accepted!"
                    updated_progress = min(current_progress + 1, required_completions)
                else:
                    feedback = "Please provide a more complete response."

        except Exception as e:
            feedback = f"Validation error: {str(e)}"
            is_valid = False

        # Check if activity is now completed
        is_completed = updated_progress >= required_completions

        return {
            "is_valid": is_valid,
            "feedback": feedback,
            "updated_progress": updated_progress,
            "is_completed": is_completed,
            "required_completions": required_completions
        }

    def _create_fallback_lesson(self, level: str, topic: str) -> Dict[str, Any]:
        """Create a professional lesson if AI generation fails"""

        # Create dynamic, general content based on level and topic
        base_vocabularies = {
            "beginner": ["hello", "goodbye", "please", "thank you", "yes", "no", "water", "food"],
            "intermediate": ["important", "necessary", "beautiful", "interesting", "difficult", "easy", "happy", "sad"],
            "advanced": ["sophisticated", "complex", "innovative", "challenging", "comprehensive", "fundamental", "essential", "crucial"]
        }

        base_grammar = {
            "beginner": "Basic present tense",
            "intermediate": "Present continuous and past tense",
            "advanced": "Complex sentence structures and conditionals"
        }

        vocabulary = base_vocabularies.get(level, base_vocabularies["intermediate"])
        grammar_focus = base_grammar.get(level, base_grammar["intermediate"])

        # Generate dynamic content based on topic
        content = {
            "objective": f"Develop {level} level English communication skills through {topic.lower()}",
            "vocabulary": vocabulary,
            "grammar_focus": grammar_focus,
            "explanation": f"This lesson focuses on building {level} level English proficiency through practical {topic.lower()} scenarios and vocabulary.",
            "examples": [
                f"This is a {level} level example related to {topic.lower()}.",
                f"Practice this {topic.lower()} scenario in English.",
                f"Apply your {level} level skills to discuss {topic.lower()}."
            ],
            "dialogue": f"Person A: Can you tell me about {topic.lower()}? Person B: Yes, {topic.lower()} is very interesting and important to learn at the {level} level.",
            "tips": [
                f"Focus on {level} level vocabulary and pronunciation",
                f"Practice {topic.lower()} conversations regularly",
                f"Apply these {level} level concepts in real situations"
            ]
        }

        # Level-specific activities
        activities = []
        if level == "intermediate":
            activities = [
                {
                    "id": f"{level}_conversation_practice",
                    "type": "conversation_input",
                    "title": "Conversation Practice",
                    "description": f"Practice {topic.lower()} conversations with proper responses",
                    "instruction": "Write a natural response to continue the conversation:",
                    "validation_type": "conversation_logic",
                    "required_completions": 3,
                    "current_progress": 0,
                    "is_completed": False
                },
                {
                    "id": f"{level}_vocabulary_application",
                    "type": "vocabulary_input",
                    "title": "Vocabulary Application",
                    "description": f"Use {topic.lower()} vocabulary in complete sentences",
                    "instruction": "Write sentences using the vocabulary words:",
                    "validation_type": "vocabulary_usage",
                    "word_sets": [vocabulary[i:i+2] for i in range(0, len(vocabulary), 2)][:3],
                    "required_completions": 3,
                    "current_progress": 0,
                    "is_completed": False
                },
                {
                    "id": f"{level}_writing_exercise",
                    "type": "sentence_input",
                    "title": "Writing Exercise",
                    "description": f"Write a short paragraph describing a {topic.lower()} situation",
                    "instruction": "Write a coherent paragraph:",
                    "validation_type": "sentence_structure",
                    "min_words": 20,
                    "required_completions": 1,
                    "current_progress": 0,
                    "is_completed": False
                }
            ]
        elif level == "advanced":
            activities = [
                {
                    "id": f"{level}_debate_preparation",
                    "type": "opinion_input",
                    "title": "Debate Preparation",
                    "description": f"Prepare arguments for discussing {topic.lower()}",
                    "instruction": "Write your position and supporting arguments:",
                    "validation_type": "opinion_structure",
                    "min_sentences": 5,
                    "required_completions": 1,
                    "current_progress": 0,
                    "is_completed": False
                },
                {
                    "id": f"{level}_presentation_skills",
                    "type": "persuasive_input",
                    "title": "Presentation Skills",
                    "description": f"Create a presentation outline on {topic.lower()}",
                    "instruction": "Write a presentation script:",
                    "validation_type": "persuasive_structure",
                    "min_words": 150,
                    "required_completions": 1,
                    "current_progress": 0,
                    "is_completed": False
                }
            ]
        else:  # beginner
            activities = [
                {
                    "id": f"{level}_vocabulary_practice",
                    "type": "vocabulary_input",
                    "title": "Vocabulary Practice",
                    "description": f"Practice spelling {topic.lower()} vocabulary words",
                    "instruction": "Type each word correctly:",
                    "items": vocabulary[:4],
                    "validation_type": "exact_match",
                    "required_completions": 4,
                    "current_progress": 0,
                    "is_completed": False
                },
                {
                    "id": f"{level}_listening_repeat",
                    "type": "sentence_input",
                    "title": "Listening and Repeating",
                    "description": f"Practice forming simple {topic.lower()} sentences",
                    "instruction": "Write simple sentences:",
                    "validation_type": "sentence_structure",
                    "min_words": 3,
                    "required_completions": 3,
                    "current_progress": 0,
                    "is_completed": False
                }
            ]

        # Create roadmap structure
        roadmap = {
            "total_steps": len(activities),
            "completed_steps": 0,
            "current_step": 0,
            "is_locked": False,
            "estimated_time": f"{len(activities) * 5} minutes"
        }

        return {
            "topic": topic,
            "content": content,
            "activities": activities,
            "roadmap": roadmap,
            "level": level,
            "lesson_id": f"{level}_{topic.replace(' ', '_')}_{random.randint(1000, 9999)}"
        }

# Global instance
ai_lesson_generator = AILessonGenerator()
