from typing import Dict, Any, List
import json
from groq import Groq
import os
from datetime import datetime

class AILessonsService:
    def __init__(self):
        self.client = Groq(api_key=os.getenv('GROQ_API_KEY'))

    def generate_lesson(self, level: str, topic: str, progress: List[Dict[str, Any]] = None) -> Dict[str, Any]:
        curriculum_data = self._get_curriculum_for_level(level)
        
        target_module = None
        for module in curriculum_data.get('modules', []):
            if module['id'] == topic or module['title'].lower().replace(' ', '_') == topic.lower().replace(' ', '_'):
                target_module = module
                break
        
        if target_module:
            return self._generate_curriculum_lesson(target_module, level)
        else:
            return self._generate_ai_lesson(level, topic, progress)

    def _get_curriculum_for_level(self, level: str) -> Dict[str, Any]:
        curriculum = {
            'beginner': {
                'modules': [
                    {
                        'id': 'greetings_introductions',
                        'title': 'Greetings & Introductions',
                        'order': 1,
                        'definition': 'Basic greetings and self-introductions are the foundation of communication.',
                        'explanation': 'Learn common greetings for different times of day, how to introduce yourself, and basic polite expressions.',
                        'examples': [
                            'Hello! / Hi! / Good morning!',
                            'My name is John. / I\'m Sarah.',
                            'Nice to meet you. / How are you?',
                            'Goodbye! / See you later!'
                        ],
                        'usage_patterns': [
                            'Formal: Good morning, sir. How do you do?',
                            'Informal: Hey! What\'s up?',
                            'Introductions: Hi, I\'m Alex. I\'m from Canada.'
                        ],
                        'exercises': [
                            {
                                'type': 'role_play',
                                'question': 'Practice introducing yourself in different situations',
                                'instruction': 'Write a short introduction for each scenario',
                                'scenarios': ['meeting a new classmate', 'at a job interview', 'meeting a friend\'s parents'],
                                'validation_type': 'ai_evaluation',
                                'expected_answer': 'Should include greeting, name, origin/basic info, and closing'
                            }
                        ]
                    }
                ]
            },
            'intermediate': {
                'modules': [
                    {
                        'id': 'past_tenses',
                        'title': 'Past Tenses - Complete System',
                        'order': 1,
                        'definition': 'Master all past tenses: Simple, Continuous, and Perfect for comprehensive storytelling.',
                        'explanation': 'Past Simple for completed actions, Past Continuous for ongoing past actions, Past Perfect for actions before other past actions.',
                        'examples': [
                            'Past Simple: I visited Paris last year.',
                            'Past Continuous: I was watching TV when she called.',
                            'Past Perfect: I had finished my homework before dinner.'
                        ],
                        'usage_patterns': [
                            'Past Simple: yesterday, last week, in 2020',
                            'Past Continuous: while, when, as, all day yesterday',
                            'Past Perfect: before, after, already, just, since, for'
                        ],
                        'exercises': [
                            {
                                'type': 'story_completion',
                                'question': 'Complete this story using appropriate past tenses',
                                'story_starter': 'Yesterday was a very unusual day. I woke up late and rushed to work. While I was driving, something strange happened...',
                                'requirements': 'Use at least 3 different past tense forms',
                                'validation_type': 'past_tense_story'
                            }
                        ]
                    }
                ]
            },
            'advanced': {
                'modules': [
                    {
                        'id': 'third_conditional',
                        'title': 'Third Conditional - Past Hypotheticals',
                        'order': 1,
                        'definition': 'Talk about hypothetical situations in the past and their consequences.',
                        'explanation': 'If + past perfect  would have + past participle. Used for unreal past situations.',
                        'examples': [
                            'If I had studied harder, I would have passed the exam.',
                            'If she had called me, I would have helped her.',
                            'If we had left earlier, we wouldn\'t have missed the train.'
                        ],
                        'usage_patterns': [
                            'Regret: If I had known, I would have come.',
                            'Criticism: If you had listened to me, you wouldn\'t have that problem.',
                            'Speculation: If he had been there, things might have been different.'
                        ],
                        'exercises': [
                            {
                                'type': 'past_regrets',
                                'question': 'Express regrets about past situations using third conditional',
                                'instruction': 'Write 5 sentences about things you regret or hypothetical past situations',
                                'validation_type': 'ai_evaluation',
                                'expected_answer': 'Should use if + past perfect, would have + past participle structure'
                            }
                        ]
                    }
                ]
            }
        }
        
        return curriculum.get(level, curriculum['beginner'])

    def _generate_curriculum_lesson(self, module: Dict[str, Any], level: str) -> Dict[str, Any]:
        activities = []
        for exercise in module.get('exercises', []):
            activity = {
                'id': f'{module['id']}_{exercise['type']}',
                'type': exercise['type'],
                'question': exercise['question'],
                'instruction': exercise.get('instruction', ''),
                'validation_type': exercise.get('validation_type', 'ai_evaluation'),
                'expected_answer': exercise.get('expected_answer', ''),
                'scenarios': exercise.get('scenarios', []),
                'numbers': exercise.get('numbers', []),
                'phrasal_verbs': exercise.get('phrasal_verbs', []),
                'sentences': exercise.get('sentences', []),
                'sentence_pairs': exercise.get('sentence_pairs', []),
                'informal_sentences': exercise.get('informal_sentences', []),
                'story_starter': exercise.get('story_starter', ''),
                'requirements': exercise.get('requirements', ''),
                'situations': exercise.get('situations', []),
                'topics': exercise.get('topics', []),
                'starters': exercise.get('starters', []),
                'direct_sentences': exercise.get('direct_sentences', []),
                'direct_statements': exercise.get('direct_statements', [])
            }
            activities.append(activity)

        return {
            'id': f'{level}_{module['id']}',
            'title': module['title'],
            'level': level,
            'definition': module['definition'],
            'explanation': module['explanation'],
            'examples': module['examples'],
            'usage_patterns': module['usage_patterns'],
            'activities': activities,
            'module_id': module['id'],
            'order': module['order']
        }

    def _generate_ai_lesson(self, level: str, topic: str, progress: List[Dict[str, Any]] = None) -> Dict[str, Any]:
        prompt = f'''
        Generate a comprehensive English lesson for {level} level on the topic: {topic}.

        Include:
        1. Clear definition and explanation
        2. 5-8 relevant examples
        3. Common usage patterns
        4. 2-3 practical activities with instructions
        5. Appropriate validation types for each activity

        Format as JSON with these keys: definition, explanation, examples, usage_patterns, activities
        '''

        try:
            response = self.client.chat.completions.create(
                model='mixtral-8x7b-32768',
                messages=[{'role': 'user', 'content': prompt}],
                temperature=0.7,
                max_tokens=2000
            )

            lesson_data = json.loads(response.choices[0].message.content)

            return {
                'id': f'{level}_{topic.replace(' ', '_')}',
                'title': topic.replace('_', ' ').title(),
                'level': level,
                'definition': lesson_data.get('definition', ''),
                'explanation': lesson_data.get('explanation', ''),
                'examples': lesson_data.get('examples', []),
                'usage_patterns': lesson_data.get('usage_patterns', []),
                'activities': lesson_data.get('activities', []),
                'module_id': topic
            }

        except Exception as e:
            return {
                'id': f'{level}_{topic.replace(' ', '_')}',
                'title': topic.replace('_', ' ').title(),
                'level': level,
                'definition': f'Learn about {topic} in English',
                'explanation': f'This lesson covers {topic} for {level} level English learners.',
                'examples': [f'Example related to {topic}'],
                'usage_patterns': [f'Common usage of {topic}'],
                'activities': [{
                    'id': f'{topic}_practice',
                    'type': 'general_practice',
                    'question': f'Practice using {topic} in sentences',
                    'instruction': f'Write 3-5 sentences using {topic}',
                    'validation_type': 'ai_evaluation',
                    'expected_answer': f'Should demonstrate understanding of {topic}'
                }],
                'module_id': topic
            }

    def validate_answer(self, activity_type: str, user_answer: str, expected_answer: str = '', **kwargs) -> Dict[str, Any]:
        if activity_type == 'ai_evaluation':
            return self._validate_with_ai(user_answer, expected_answer, **kwargs)
        else:
            return self._validate_rule_based(activity_type, user_answer, expected_answer, **kwargs)

    def _validate_with_ai(self, user_answer: str, expected_answer: str, **kwargs) -> Dict[str, Any]:
        prompt = f'''
        Evaluate this English language exercise answer. Be encouraging and provide constructive feedback.

        Expected context: {expected_answer}
        User's answer: {user_answer}

        Provide:
        1. Score (0-100)
        2. Brief feedback (2-3 sentences)
        3. Specific suggestions for improvement
        4. Whether the answer is acceptable (true/false)

        Format as JSON with keys: score, feedback, suggestions, acceptable
        '''

        try:
            response = self.client.chat.completions.create(
                model='mixtral-8x7b-32768',
                messages=[{'role': 'user', 'content': prompt}],
                temperature=0.3,
                max_tokens=500
            )

            result = json.loads(response.choices[0].message.content)

            return {
                'is_correct': result.get('acceptable', False),
                'score': result.get('score', 0),
                'feedback': result.get('feedback', 'Good effort!'),
                'suggestions': result.get('suggestions', []),
                'validation_type': 'ai_evaluation'
            }

        except Exception as e:
            return {
                'is_correct': len(user_answer.strip()) > 10,
                'score': 70 if len(user_answer.strip()) > 10 else 40,
                'feedback': 'Your answer shows effort. Try to be more specific next time.',
                'suggestions': ['Add more details', 'Check grammar'],
                'validation_type': 'ai_evaluation'
            }

    def _validate_rule_based(self, activity_type: str, user_answer: str, expected_answer: str, **kwargs) -> Dict[str, Any]:
        if activity_type == 'exact_match':
            is_correct = user_answer.strip().lower() == expected_answer.strip().lower()
            return {
                'is_correct': is_correct,
                'score': 100 if is_correct else 0,
                'feedback': 'Correct!' if is_correct else f'Incorrect. Expected: {expected_answer}',
                'suggestions': [] if is_correct else ['Check spelling and try again'],
                'validation_type': 'exact_match'
            }

        elif activity_type == 'present_simple_usage':
            answer_lower = user_answer.lower()
            has_correct_forms = any(phrase in answer_lower for phrase in ['lives', 'don\'t play', 'do you eat'])
            return {
                'is_correct': has_correct_forms,
                'score': 80 if has_correct_forms else 30,
                'feedback': 'Good use of present simple!' if has_correct_forms else 'Check your present simple verb forms',
                'suggestions': ['Use base verb + s for he/she/it', 'Use don\'t/doesn\'t for negatives'],
                'validation_type': 'present_simple_usage'
            }

        return {
            'is_correct': len(user_answer.strip()) > 0,
            'score': 50,
            'feedback': 'Answer submitted. Keep practicing!',
            'suggestions': ['Try to be more detailed'],
            'validation_type': 'basic'
        }
