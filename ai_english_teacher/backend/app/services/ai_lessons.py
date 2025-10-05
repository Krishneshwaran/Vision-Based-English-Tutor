from typing import Dict, Any, List
import json
from groq import Groq
import os
from datetime import datetime
from app.core.config import get_settings

class AILessonsService:
    def __init__(self):
        self.settings = get_settings()
        self.client = None
        self.models = [
            'llama-3.3-70b-versatile',
            'llama-3.1-8b-instant', 
            'openai/gpt-oss-120b',
            'openai/gpt-oss-20b'
        ]
        try:
            api_key = self.settings.groq_api_key
            if api_key:
                self.client = Groq(api_key=api_key)
        except Exception as e:
            print(f"Warning: Could not initialize Groq client: {e}")
            self.client = None

    def generate_lesson(self, level: str, topic: str, progress: List[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Generate a complete lesson using AI based on level and topic"""
        # Handle case where topic might be None or not a string
        if not isinstance(topic, str):
            topic = str(topic) if topic is not None else None
            
        # If topic is None or empty, let AI choose an appropriate topic
        if not topic or topic == "auto":
            curriculum_data = self._get_curriculum_for_level(level)
            available_topics = curriculum_data.get('topics', [])
            if available_topics:
                topic = available_topics[0]  # Use first topic as default
            else:
                topic = "general_english_conversation"

        # Generate the complete lesson using AI
        return self._generate_ai_lesson(level, topic, progress)

    def _make_ai_request(self, messages: List[Dict[str, str]], temperature: float = 0.7, max_tokens: int = 1000) -> Dict[str, Any]:
        """Make AI request with fallback to multiple models"""
        if not self.client:
            raise Exception("AI client not initialized")

        last_error = None
        for model in self.models:
            try:
                response = self.client.chat.completions.create(
                    model=model,
                    messages=messages,
                    temperature=temperature,
                    max_tokens=max_tokens
                )
                return response
            except Exception as e:
                last_error = e
                print(f"Model {model} failed: {e}")
                continue
        
        raise Exception(f"All AI models failed. Last error: {last_error}")

    def _get_curriculum_for_level(self, level: str) -> Dict[str, Any]:
        """Generate dynamic curriculum topics based on level using AI"""
        if not self.client:
            # Fallback topics when AI is not available
            fallback_topics = {
                'beginner': ['basic_greetings', 'numbers_1_10', 'colors', 'family_members', 'daily_routines'],
                'intermediate': ['past_tenses', 'future_plans', 'giving_directions', 'food_and_restaurants', 'travel'],
                'advanced': ['idioms', 'formal_business_english', 'debate_topics', 'literary_analysis', 'cultural_differences']
            }
            return {'topics': fallback_topics.get(level, ['general_conversation'])}

        # Use AI to generate appropriate topics for the level
        prompt = f"""
        Generate 8-12 English learning topics that are perfect for {level} level students.
        Focus on practical, conversational English that builds real communication skills.
        
        For {level} level, consider:
        {'Basic vocabulary, simple sentences, everyday situations' if level == 'beginner' else ''}
        {'Complex grammar, professional communication, abstract concepts' if level == 'intermediate' else ''}
        {'Advanced vocabulary, nuanced expressions, cultural contexts' if level == 'advanced' else ''}
        
        Return ONLY a JSON object with this exact format:
        {{"topics": ["topic1", "topic2", "topic3", ...]}}
        
        Make topics engaging and relevant to modern life.
        """

        try:
            response = self._make_ai_request(
                messages=[{'role': 'user', 'content': prompt}],
                temperature=0.8,
                max_tokens=300
            )

            content = response.choices[0].message.content.strip()
            print(f"AI Response for {level}: {content[:200]}...")  # Debug log
            
            # Try to extract JSON from response
            import re
            json_match = re.search(r'\{.*\}', content, re.DOTALL)
            if json_match:
                result = json.loads(json_match.group())
                return result
            else:
                print(f"No JSON found in response: {content}")
                raise ValueError("No JSON found in AI response")

        except Exception as e:
            print(f"AI topic generation failed: {e}")
            fallback_topics = {
                'beginner': ['basic_greetings', 'numbers_1_10', 'colors', 'family_members', 'daily_routines'],
                'intermediate': ['past_tenses', 'future_plans', 'giving_directions', 'food_and_restaurants', 'travel'],
                'advanced': ['idioms', 'formal_business_english', 'debate_topics', 'literary_analysis', 'cultural_differences']
            }
            return {'topics': fallback_topics.get(level, ['general_conversation'])}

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
        """Generate a comprehensive AI-powered lesson with multiple activities"""
        # Ensure topic is a string
        if not isinstance(topic, str):
            topic = str(topic) if topic is not None else "general_english_conversation"
            
        # Create personalized prompt based on user progress
        progress_context = ""
        if progress:
            completed_topics = [p.get('module_id', '') for p in progress if p.get('completed')]
            progress_context = f"User has completed: {', '.join(completed_topics[:5])}. " if completed_topics else ""
        
        prompt = f"""
        Create a comprehensive English lesson for a {level} level student on the topic: "{topic}".
        {progress_context}
        
        Generate a complete lesson with:
        1. An engaging title
        2. Clear definition of the topic
        3. Detailed explanation appropriate for {level} level
        4. 6-8 relevant examples with context
        5. Common usage patterns and situations
        6. 4-6 diverse activities including:
           - Vocabulary/grammar practice
           - Speaking/conversation exercises
           - Writing tasks
           - Interactive role-plays or scenarios
           - Error correction activities
           - Creative application tasks
        
        For {level} level, ensure content is:
        {'Simple vocabulary, basic structures, everyday situations' if level == 'beginner' else ''}
        {'Intermediate grammar, professional contexts, complex ideas' if level == 'intermediate' else ''}
        {'Advanced vocabulary, nuanced expressions, sophisticated topics' if level == 'advanced' else ''}
        
        Each activity should include:
        - Clear instructions
        - Expected outcomes
        - Appropriate validation type (use 'ai_evaluation' for most activities, 'exact_match' only for very specific single-word answers)
        
        IMPORTANT: For fill-in-the-blank exercises, use 'ai_evaluation' validation type and expect complete sentences as answers, not just single words.
        
        Return ONLY a JSON object with this exact format:
        {{
        "title": "Lesson Title",
        "definition": "Clear definition of the topic",
        "explanation": "Detailed explanation appropriate for level",
        "examples": ["example1", "example2", "example3"],
        "usage_patterns": ["pattern1", "pattern2"],
        "activities": [
            {{
                "id": "activity_id",
                "type": "vocabulary_practice",
                "question": "Activity question",
                "instruction": "Clear instructions",
                "validation_type": "ai_evaluation",
                "expected_answer": "Expected outcome"
            }}
        ]
        }}
        Make it engaging and personalized for real learning.
        """

        try:
            if not self.client:
                # Enhanced fallback when AI client is not available
                return self._generate_enhanced_fallback_lesson(level, topic)

            response = self._make_ai_request(
                messages=[{'role': 'user', 'content': prompt}],
                temperature=0.7,
                max_tokens=2500
            )

            content = response.choices[0].message.content.strip()
            print(f"AI Lesson Response: {content[:300]}...")  # Debug log
            
            # Try to extract JSON from response
            import re
            json_match = re.search(r'\{.*\}', content, re.DOTALL)
            if json_match:
                result = json.loads(json_match.group())
                
                # Process and map AI-generated activities to frontend format
                ai_activities = result.get('activities', [])
                if ai_activities:
                    # Map AI activity fields to frontend expected fields
                    mapped_activities = []
                    for i, activity in enumerate(ai_activities):
                        mapped_activity = {
                            'id': f'{level}_{topic.lower().replace(" ", "_")}_exercise_{i}',
                            'type': activity.get('type', 'general_practice'),
                            'title': activity.get('question', f'Activity {i+1}'),  # Map question to title
                            'description': activity.get('instruction', ''),  # Map instruction to description
                            'instruction': activity.get('instruction', ''),
                            'validation_type': activity.get('validation_type', 'ai_evaluation'),
                            'expected_answer': activity.get('expected_answer', ''),
                            'question': activity.get('question', ''),
                            'is_completed': False
                        }
                        mapped_activities.append(mapped_activity)
                    
                    activities_data = mapped_activities
                else:
                    activities_data = self._generate_fallback_activities(level, topic)
                
                # Structure the response
                lesson_data = {
                    'id': f'{level}_{topic.replace(" ", "_").lower()}',
                    'title': result.get('title', f'Learning {topic.title()}'),
                    'level': level,
                    'definition': result.get('definition', f'Understanding {topic} in English'),
                    'explanation': result.get('explanation', f'This lesson covers {topic} for {level} level learners.'),
                    'examples': result.get('examples', [f'Example of {topic}']),
                    'usage_patterns': result.get('usage_patterns', [f'Common ways to use {topic}']),
                    'activities': activities_data,
                    'module_id': topic.lower().replace(' ', '_')
                }
                
                # Add content field for backward compatibility
                content_parts = []
                if lesson_data.get("explanation"):
                    content_parts.append(lesson_data["explanation"])
                if lesson_data.get("examples"):
                    content_parts.append("Examples:")
                    content_parts.extend(lesson_data["examples"][:3])  # Limit examples in content
                lesson_data["content"] = "\n\n".join(content_parts)
                
                # Generate confirmation content
                confirmation_content = self.generate_confirmation_content(level, topic, lesson_data)
                lesson_data["confirmation_content"] = confirmation_content
                
                return lesson_data
            else:
                print(f"No JSON found in lesson response: {content[:500]}")
                raise ValueError("No JSON found in AI lesson response")

        except Exception as e:
            print(f"AI lesson generation failed: {e}")
            return self._generate_enhanced_fallback_lesson(level, topic)

    def _generate_enhanced_fallback_lesson(self, level: str, topic: str) -> Dict[str, Any]:
        """Generate an enhanced fallback lesson when AI client is not available"""
        return {
            'id': f'{level}_{topic.replace(" ", "_").lower()}',
            'title': f'Learning {topic.title()}',
            'level': level,
            'definition': f'Understanding {topic} in English',
            'explanation': f'This lesson covers {topic} for {level} level learners. Practice the concepts through various activities.',
            'examples': [
                f'Example 1: Basic usage of {topic}',
                f'Example 2: {topic} in context',
                f'Example 3: Advanced application of {topic}'
            ],
            'usage_patterns': [
                f'Common situations where {topic} is used',
                f'Professional contexts for {topic}',
                f'Everyday applications of {topic}'
            ],
            'activities': self._generate_fallback_activities(level, topic),
            'module_id': topic.lower().replace(' ', '_'),
            'content': f'This lesson covers {topic} for {level} level learners. Practice the concepts through various activities.\n\nExamples:\n- Basic usage of {topic}\n- {topic} in context\n- Advanced application of {topic}'
        }

        # Add confirmation content to fallback lesson
        lesson_data = self._generate_enhanced_fallback_lesson(level, topic)
        confirmation_content = self.generate_confirmation_content(level, topic, lesson_data)
        lesson_data["confirmation_content"] = confirmation_content
        
        return lesson_data

    def _generate_fallback_activities(self, level: str, topic: str) -> List[Dict[str, Any]]:
        """Generate fallback activities when AI is not available"""
        module_id = topic.lower().replace(' ', '_')
        base_activities = [
            {
                'id': f'{level}_{module_id}_exercise_0',
                'type': 'vocabulary_practice',
                'question': f'Write 3 sentences using {topic} correctly',
                'instruction': f'Create sentences that demonstrate your understanding of {topic}',
                'validation_type': 'ai_evaluation',
                'expected_answer': f'Should show proper usage of {topic} in context'
            },
            {
                'id': f'{level}_{module_id}_exercise_1',
                'type': 'conversation_practice',
                'question': f'How would you use {topic} in a conversation?',
                'instruction': f'Provide a short dialogue or conversation example using {topic}',
                'validation_type': 'ai_evaluation',
                'expected_answer': f'Should demonstrate conversational use of {topic}'
            },
            {
                'id': f'{level}_{module_id}_exercise_2',
                'type': 'writing_task',
                'question': f'Write a short paragraph about {topic}',
                'instruction': f'Compose a coherent paragraph that incorporates {topic} naturally',
                'validation_type': 'ai_evaluation',
                'expected_answer': f'Should contain proper grammar and natural use of {topic}'
            },
            {
                'id': f'{level}_{module_id}_exercise_3',
                'type': 'roleplay_scenario',
                'question': f'Create a role-play scenario using {topic}',
                'instruction': f'Describe a situation and write dialogue that uses {topic} appropriately',
                'validation_type': 'ai_evaluation',
                'expected_answer': f'Should include realistic dialogue with proper {topic} usage'
            }
        ]
        
        # Adjust complexity based on level
        if level == 'beginner':
            base_activities = base_activities[:2]  # Simpler activities
        elif level == 'intermediate':
            base_activities = base_activities[:3]  # Medium complexity
        # Advanced gets all activities
        
        return base_activities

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
            if not self.client:
                # Fallback validation when AI client is not available
                return self._validate_fallback(user_answer, expected_answer, **kwargs)

            response = self._make_ai_request(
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

    def _validate_fallback(self, user_answer: str, expected_answer: str, **kwargs) -> Dict[str, Any]:
        """Fallback validation when AI client is not available"""
        return {
            'is_correct': len(user_answer.strip()) > 10,
            'score': 70 if len(user_answer.strip()) > 10 else 40,
            'feedback': 'Your answer shows effort. Try to be more specific next time.',
            'suggestions': ['Add more details', 'Check grammar'],
            'validation_type': 'basic'
        }

    def _validate_rule_based(self, activity_type: str, user_answer: str, expected_answer: str, **kwargs) -> Dict[str, Any]:
        if activity_type == 'exact_match':
            # For fill-in-the-blank activities, be more flexible
            # Check if the expected answer is a single word and user provided a complete sentence
            user_lower = user_answer.strip().lower()
            expected_lower = expected_answer.strip().lower()

            # If expected answer is a single word (no spaces) and user answer contains it
            if ' ' not in expected_lower and expected_lower in user_lower:
                return {
                    'is_correct': True,
                    'score': 100,
                    'feedback': 'Correct! You provided the complete sentence with the right answer.',
                    'suggestions': [],
                    'validation_type': 'exact_match'
                }

            # Standard exact match
            is_correct = user_lower == expected_lower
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

        elif activity_type == 'past_tense_story':
            answer_lower = user_answer.lower()
            # Check for various past tense forms
            past_simple_indicators = ['ed ', 'went', 'saw', 'came', 'had', 'did', 'was', 'were']
            past_continuous_indicators = ['was ', 'were ', 'ing ']
            past_perfect_indicators = ['had ', 'had been']
            
            has_past_simple = any(indicator in answer_lower for indicator in past_simple_indicators)
            has_past_continuous = any(indicator in answer_lower for indicator in past_continuous_indicators)
            has_past_perfect = any(indicator in answer_lower for indicator in past_perfect_indicators)
            
            tense_count = sum([has_past_simple, has_past_continuous, has_past_perfect])
            score = min(100, 30 + (tense_count * 20) + (len(user_answer.split()) // 10))
            
            return {
                'is_correct': tense_count >= 2,
                'score': score,
                'feedback': f'Good story! You used {tense_count} different past tense forms.' if tense_count >= 2 else 'Try using more different past tense forms in your story.',
                'suggestions': ['Include Past Simple for completed actions', 'Use Past Continuous for ongoing actions', 'Add Past Perfect for actions before other past actions'],
                'validation_type': 'past_tense_story'
            }

        return {
            'is_correct': len(user_answer.strip()) > 0,
            'score': 50,
            'feedback': 'Answer submitted. Keep practicing!',
            'suggestions': ['Try to be more detailed'],
            'validation_type': 'basic'
        }

    def validate_activity_input(self, activity_id: str, user_input: str, activity: Dict[str, Any]) -> Dict[str, Any]:
        """Validate user input for a specific activity - matches the router interface"""
        activity_type = activity.get('validation_type', 'ai_evaluation')
        expected_answer = activity.get('expected_answer', '')

        # Create a copy of activity without expected_answer to avoid conflicts
        activity_kwargs = {k: v for k, v in activity.items() if k != 'expected_answer'}

        # Call the main validation method
        result = self.validate_answer(activity_type, user_input, expected_answer, **activity_kwargs)

        # Map the result to match the expected interface
        return {
            'is_valid': result.get('is_correct', False),
            'score': result.get('score', 0),
            'feedback': result.get('feedback', ''),
            'suggestions': result.get('suggestions', []),
            'validation_type': result.get('validation_type', 'basic')
        }

    def generate_confirmation_content(self, level: str, topic: str, lesson_data: Dict[str, Any]) -> Dict[str, Any]:
        """Generate confirmation content for a lesson (what will be taught and benefits)"""
        if not self.client:
            # Fallback confirmation content
            return {
                'topic_overview': f'This lesson covers {topic} for {level} level learners.',
                'learning_objectives': [
                    f'Understand the basics of {topic}',
                    f'Practice using {topic} in sentences',
                    f'Apply {topic} in real conversations'
                ],
                'benefits': [
                    f'Improve your {topic} skills',
                    'Build confidence in English communication',
                    'Learn practical English for everyday use'
                ],
                'estimated_time': '15-20 minutes',
                'difficulty_level': level.capitalize()
            }

        prompt = f"""
        Based on this lesson data, create engaging confirmation content that tells the user what they will learn and the benefits.

        Lesson Topic: {topic}
        Level: {level}
        Title: {lesson_data.get('title', 'Unknown')}
        Definition: {lesson_data.get('definition', 'Unknown')}
        Explanation: {lesson_data.get('explanation', 'Unknown')[:200]}...

        Generate confirmation content that includes:
        1. A brief overview of what will be taught (2-3 sentences)
        2. 3-4 specific learning objectives
        3. 3-4 key benefits of completing this lesson
        4. Estimated completion time
        5. Difficulty level confirmation

        Make it encouraging and motivating. Focus on practical benefits for real-life English usage.

        Return ONLY a JSON object with this exact format:
        {{
        "topic_overview": "Brief overview text",
        "learning_objectives": ["objective1", "objective2", "objective3"],
        "benefits": ["benefit1", "benefit2", "benefit3"],
        "estimated_time": "15-20 minutes",
        "difficulty_level": "{level.capitalize()}"
        }}
        """

        try:
            response = self._make_ai_request(
                messages=[{'role': 'user', 'content': prompt}],
                temperature=0.6,
                max_tokens=800
            )

            content = response.choices[0].message.content.strip()
            print(f"AI Confirmation Response: {content[:200]}...")  # Debug log

            # Try to extract JSON from response
            import re
            json_match = re.search(r'\{.*\}', content, re.DOTALL)
            if json_match:
                result = json.loads(json_match.group())
                return result
            else:
                print(f"No JSON found in confirmation response: {content}")
                raise ValueError("No JSON found in AI confirmation response")

        except Exception as e:
            print(f"AI confirmation generation failed: {e}")
            # Return fallback content
            return {
                'topic_overview': f'This lesson covers {topic} for {level} level learners.',
                'learning_objectives': [
                    f'Understand the basics of {topic}',
                    f'Practice using {topic} in sentences',
                    f'Apply {topic} in real conversations'
                ],
                'benefits': [
                    f'Improve your {topic} skills',
                    'Build confidence in English communication',
                    'Learn practical English for everyday use'
                ],
                'estimated_time': '15-20 minutes',
                'difficulty_level': level.capitalize()
            }


# Create a singleton instance for import
ai_lesson_generator = AILessonsService()
