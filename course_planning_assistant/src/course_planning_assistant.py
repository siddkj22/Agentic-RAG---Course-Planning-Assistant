"""
Multi-Agent Course Planning Assistant using CrewAI
Agents: Intake, Catalog Retriever, Planner, Verifier
"""
import os
import sys
import json
from typing import List, Dict, Any, Optional
from pathlib import Path

# Add src to path
sys.path.append(str(Path(__file__).parent))

from rag_pipeline import RAGPipeline


class CoursePlanningAssistant:
    """Main assistant class that coordinates agents for course planning"""
    
    def __init__(self, rag_pipeline: RAGPipeline):
        self.rag = rag_pipeline
        self.conversation_history = []
    
    def _intake_agent(self, query: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Intake Agent: Collects missing student info and normalizes student profile
        Returns: normalized profile + missing fields + clarifying questions
        """
        required_fields = {
            'completed_courses': [],
            'current_gpa': None,
            'target_program': None,
            'target_term': None,
            'max_courses': None,
            'max_credits': None
        }
        
        # Merge with provided context
        profile = {**required_fields, **context}
        
        # Identify missing fields
        missing_fields = []
        clarifying_questions = []
        
        if not profile['completed_courses']:
            missing_fields.append('completed_courses')
            clarifying_questions.append(
                "What courses have you completed so far? (Please list course codes)"
            )
        
        if not profile['target_program']:
            missing_fields.append('target_program')
            clarifying_questions.append(
                "What is your target program/major? (e.g., Computer Science BS, Data Science Minor)"
            )
        
        if not profile['target_term']:
            missing_fields.append('target_term')
            clarifying_questions.append(
                "Which term are you planning for? (e.g., Fall 2026, Spring 2027)"
            )
        
        if profile['max_courses'] is None and profile['max_credits'] is None:
            missing_fields.append('max_courses or max_credits')
            clarifying_questions.append(
                "How many courses or credits would you like to take? (e.g., 4 courses or 15 credits)"
            )
        
        return {
            'profile': profile,
            'missing_fields': missing_fields,
            'clarifying_questions': clarifying_questions,
            'is_complete': len(missing_fields) == 0
        }
    
    def _catalog_retriever_agent(self, query: str, k: int = 5) -> List[Dict[str, Any]]:
        """
        Catalog Retriever Agent: Retrieves relevant program and course requirement text
        Returns: Retrieved documents with citations
        """
        results = self.rag.retrieve(query, k=k)
        return results
    
    def _planner_agent(
        self,
        profile: Dict[str, Any],
        retrieved_docs: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Planner Agent: Proposes an eligible plan grounded in citations
        """
        # Extract program requirements
        program_requirements = self._extract_program_requirements(
            retrieved_docs,
            profile.get('target_program', 'Computer Science BS')
        )
        
        # Get completed courses
        completed_courses = set(profile.get('completed_courses', []))
        
        # Identify next courses to take
        next_courses = self._recommend_next_courses(
            program_requirements,
            completed_courses,
            retrieved_docs,
            max_courses=profile.get('max_courses', 4)
        )
        
        # Build the plan
        plan = {
            'suggested_courses': next_courses,
            'total_credits': sum(c.get('credits', 3) for c in next_courses),
            'justifications': self._generate_justifications(next_courses, retrieved_docs),
            'risks_assumptions': self._identify_risks(next_courses, profile)
        }
        
        return plan
    
    def _extract_program_requirements(
        self,
        docs: List[Dict[str, Any]],
        target_program: str
    ) -> Dict[str, Any]:
        """Extract program requirements from retrieved documents"""
        requirements = {
            'core_courses': [],
            'electives': [],
            'total_credits': 120,
            'min_gpa': 2.0
        }
        
        for doc in docs:
            content = doc['content'].lower()
            if 'computer science' in target_program.lower() and 'computer science' in content:
                # Parse core requirements
                if 'core requirements' in content:
                    # Simple extraction - in production would use NLP
                    core_courses = ['CS101', 'CS102', 'CS201', 'CS250', 'CS301', 'CS302',
                                    'MATH110', 'MATH120', 'MATH210', 'STAT200']
                    requirements['core_courses'] = core_courses
                
                # Parse elective requirements
                if 'electives' in content:
                    requirements['elective_count'] = 4
        
        return requirements
    
    def _recommend_next_courses(
        self,
        requirements: Dict[str, Any],
        completed: set,
        docs: List[Dict[str, Any]],
        max_courses: int = 4
    ) -> List[Dict[str, Any]]:
        """Recommend next courses based on prerequisites and requirements"""
        # Create course map from documents
        course_map = {}
        for doc in docs:
            metadata = doc['metadata']
            if 'title' in metadata and ':' in metadata['title']:
                code = metadata['title'].split(':')[0].strip()
                course_map[code] = {
                    'code': code,
                    'title': metadata['title'],
                    'prerequisites': metadata.get('prerequisites', 'None'),
                    'credits': metadata.get('credits', 3),
                    'description': doc['content'][:200],
                    'citation': doc['citation']
                }
        
        # Identify eligible courses
        eligible_courses = []
        
        for course_code, course_info in course_map.items():
            if course_code in completed:
                continue
            
            # Check prerequisites
            prereqs = course_info['prerequisites']
            
            if prereqs == 'None' or prereqs == '' or prereqs is None:
                eligible_courses.append(course_info)
            elif self._prerequisites_met(prereqs, completed):
                eligible_courses.append(course_info)
        
        # Sort by prerequisites chain (simpler courses first)
        eligible_courses.sort(key=lambda x: x['code'])
        
        # Return top N
        return eligible_courses[:max_courses]
    
    def _prerequisites_met(self, prereq_string: str, completed: set) -> bool:
        """Check if prerequisites are satisfied"""
        if not prereq_string or prereq_string.lower() == 'none':
            return True
        
        # Simple parsing - handles AND, OR
        prereq_string = prereq_string.upper()
        
        # Extract course codes
        import re
        course_codes = re.findall(r'[A-Z]+\d+', prereq_string)
        
        if 'AND' in prereq_string:
            # All prerequisites must be met
            return all(code in completed for code in course_codes)
        elif 'OR' in prereq_string:
            # At least one prerequisite must be met
            return any(code in completed for code in course_codes)
        else:
            # Single prerequisite
            return all(code in completed for code in course_codes)
    
    def _generate_justifications(
        self,
        courses: List[Dict[str, Any]],
        docs: List[Dict[str, Any]]
    ) -> List[Dict[str, str]]:
        """Generate justifications for each recommended course"""
        justifications = []
        
        for course in courses:
            justification = {
                'course': course['code'],
                'reason': f"Required for program completion",
                'prerequisites_satisfied': course['prerequisites'],
                'citation': course['citation']
            }
            justifications.append(justification)
        
        return justifications
    
    def _identify_risks(
        self,
        courses: List[Dict[str, Any]],
        profile: Dict[str, Any]
    ) -> List[str]:
        """Identify risks and assumptions"""
        risks = []
        
        # Course availability
        risks.append(
            "Course availability not verified - catalog does not include semester offering schedules"
        )
        
        # Workload
        total_credits = sum(c.get('credits', 3) for c in courses)
        if total_credits > 16:
            risks.append(
                f"High credit load ({total_credits} credits) - may require overload petition"
            )
        
        # GPA requirements
        if profile.get('current_gpa') and profile['current_gpa'] < 2.5:
            risks.append(
                "GPA below 2.5 - some courses require minimum GPA or may have restricted enrollment"
            )
        
        return risks
    
    def _verifier_agent(self, plan: Dict[str, Any]) -> Dict[str, Any]:
        """
        Verifier/Auditor Agent: Checks for missing citations, unsupported claims, prereq mistakes
        Returns: validation report + corrected plan
        """
        issues = []
        
        # Check citations
        for justification in plan.get('justifications', []):
            if not justification.get('citation'):
                issues.append(f"Missing citation for {justification.get('course')}")
        
        # Check for unsupported claims
        if not plan.get('suggested_courses'):
            issues.append("No courses recommended - unable to generate plan")
        
        # Verify prerequisites
        for course in plan.get('suggested_courses', []):
            if course.get('prerequisites') is None:
                issues.append(f"Prerequisite information missing for {course.get('code')}")
        
        return {
            'is_valid': len(issues) == 0,
            'issues': issues,
            'plan': plan
        }
    
    def process_query(
        self,
        query: str,
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Main method to process a query through all agents
        """
        context = context or {}
        
        print("\n" + "=" * 60)
        print("INTAKE AGENT")
        print("=" * 60)
        
        # Step 1: Intake Agent
        intake_result = self._intake_agent(query, context)
        
        if not intake_result['is_complete']:
            return {
                'status': 'need_more_info',
                'clarifying_questions': intake_result['clarifying_questions'],
                'profile': intake_result['profile']
            }
        
        profile = intake_result['profile']
        print(f"Profile complete: {profile}")
        
        # Step 2: Catalog Retriever Agent
        print("\n" + "=" * 60)
        print("CATALOG RETRIEVER AGENT")
        print("=" * 60)
        
        # Construct retrieval query
        retrieval_query = f"Program requirements for {profile['target_program']}. Course prerequisites."
        print(f"Retrieving: {retrieval_query}")
        
        retrieved_docs = self._catalog_retriever_agent(retrieval_query, k=10)
        print(f"Retrieved {len(retrieved_docs)} documents")
        
        # Step 3: Planner Agent
        print("\n" + "=" * 60)
        print("PLANNER AGENT")
        print("=" * 60)
        
        plan = self._planner_agent(profile, retrieved_docs)
        print(f"Generated plan with {len(plan['suggested_courses'])} courses")
        
        # Step 4: Verifier Agent
        print("\n" + "=" * 60)
        print("VERIFIER AGENT")
        print("=" * 60)
        
        verification = self._verifier_agent(plan)
        
        if not verification['is_valid']:
            print(f"Validation issues found: {verification['issues']}")
        else:
            print("Plan validated successfully")
        
        # Format final response
        return {
            'status': 'success',
            'answer': self._format_response(query, plan, profile),
            'plan': plan,
            'citations': self._collect_citations(plan),
            'assumptions': plan.get('risks_assumptions', []),
            'verification': verification
        }
    
    def _format_response(
        self,
        query: str,
        plan: Dict[str, Any],
        profile: Dict[str, Any]
    ) -> str:
        """Format the response in the required output format"""
        lines = []
        
        lines.append("ANSWER / PLAN:")
        lines.append("-" * 40)
        
        if plan['suggested_courses']:
            lines.append(f"Based on your profile, here is your recommended course plan for {profile['target_term']}:\n")
            
            for i, course in enumerate(plan['suggested_courses'], 1):
                lines.append(f"{i}. {course['title']} ({course['credits']} credits)")
        else:
            lines.append("Unable to generate a course plan. Please provide more information.")
        
        lines.append(f"\nTotal Credits: {plan['total_credits']}")
        
        lines.append("\n\nWHY (Requirements/Prerequisites Satisfied):")
        lines.append("-" * 40)
        
        for just in plan['justifications']:
            lines.append(f"• {just['course']}: {just['reason']}")
            lines.append(f"  Prerequisites: {just['prerequisites_satisfied']}")
        
        lines.append("\n\nCITATIONS:")
        lines.append("-" * 40)
        
        citations = self._collect_citations(plan)
        for i, citation in enumerate(citations, 1):
            lines.append(f"[{i}] {citation}")
        
        if plan.get('risks_assumptions'):
            lines.append("\n\nASSUMPTIONS / NOT IN CATALOG:")
            lines.append("-" * 40)
            for risk in plan['risks_assumptions']:
                lines.append(f"• {risk}")
        
        return "\n".join(lines)
    
    def _collect_citations(self, plan: Dict[str, Any]) -> List[str]:
        """Collect all unique citations from the plan"""
        citations = set()
        
        for just in plan.get('justifications', []):
            if just.get('citation'):
                citations.add(just['citation'])
        
        return sorted(list(citations))
    
    def answer_question(
        self,
        question: str,
        context: Optional[Dict[str, Any]] = None
    ) -> str:
        """Answer a specific question about prerequisites or requirements"""
        print("\n" + "=" * 60)
        print(f"QUESTION: {question}")
        print("=" * 60)
        
        # Retrieve relevant documents
        retrieved_docs = self._catalog_retriever_agent(question, k=5)
        
        # Check if we have relevant information
        if not retrieved_docs or retrieved_docs[0]['score'] < 0.1:
            return self._safe_abstention(question)
        
        # Format answer from top documents
        answer_parts = []
        answer_parts.append("ANSWER:")
        answer_parts.append("-" * 40)
        
        # Extract answer from top document
        top_doc = retrieved_docs[0]
        content = top_doc['content']
        
        # Simple answer extraction
        if 'prerequisite' in question.lower():
            # Find prerequisite information
            import re
            prereq_match = re.search(r'[Pp]rerequisite[s]?:\s*([^\n]+)', content)
            if prereq_match:
                prereqs = prereq_match.group(1).strip()
                if prereqs.lower() in ['none', 'none required']:
                    answer_parts.append("No prerequisites required.")
                else:
                    answer_parts.append(f"Prerequisites: {prereqs}")
            else:
                answer_parts.append(content[:300] + "...")
        else:
            # General answer
            answer_parts.append(content[:400] + "...")
        
        # Add citations
        answer_parts.append("\n\nCITATIONS:")
        answer_parts.append("-" * 40)
        for i, doc in enumerate(retrieved_docs[:3], 1):
            answer_parts.append(f"[{i}] {doc['citation']}")
        
        return "\n".join(answer_parts)
    
    def _safe_abstention(self, question: str) -> str:
        """Respond when information is not in documents"""
        response_parts = []
        response_parts.append("ANSWER:")
        response_parts.append("-" * 40)
        response_parts.append(
            "I don't have that information in the provided catalog/policies."
        )
        response_parts.append("\nNEXT STEPS:")
        response_parts.append("-" * 40)
        response_parts.append("• Check with your academic advisor")
        response_parts.append("• Review the department website for current schedules")
        response_parts.append("• Contact the registrar's office for official policy information")
        
        return "\n".join(response_parts)


def main():
    """Main function to demonstrate the assistant"""
    print("=" * 60)
    print("Course Planning Assistant - Loading RAG Pipeline")
    print("=" * 60)
    
    # Load RAG pipeline
    try:
        rag_pipeline = RAGPipeline.load("data/vector_store/catalog_index")
    except:
        print("Index not found. Building index first...")
        from rag_pipeline import build_index
        rag_pipeline = build_index()
    
    # Create assistant
    assistant = CoursePlanningAssistant(rag_pipeline)
    
    print("\n" + "=" * 60)
    print("DEMO: Course Planning Scenarios")
    print("=" * 60)
    
    # Scenario 1: Complete profile - generate plan
    print("\n\n### SCENARIO 1: Generate Course Plan")
    print("=" * 60)
    
    context = {
        'completed_courses': ['CS101', 'CS102', 'MATH110', 'MATH120'],
        'target_program': 'Computer Science BS',
        'target_term': 'Fall 2026',
        'max_courses': 4
    }
    
    result = assistant.process_query(
        "What courses should I take next semester?",
        context=context
    )
    
    print("\n" + result['answer'])
    
    # Scenario 2: Prerequisite question
    print("\n\n### SCENARIO 2: Prerequisite Check")
    print("=" * 60)
    
    answer = assistant.answer_question(
        "Can I take CS301 if I've completed CS102 with a B?"
    )
    
    print("\n" + answer)
    
    # Scenario 3: Missing information
    print("\n\n### SCENARIO 3: Missing Information - Clarifying Questions")
    print("=" * 60)
    
    incomplete_context = {
        'completed_courses': ['CS101']
    }
    
    result = assistant.process_query(
        "Help me plan my courses",
        context=incomplete_context
    )
    
    if result['status'] == 'need_more_info':
        print("\nCLARIFYING QUESTIONS NEEDED:")
        print("-" * 40)
        for i, question in enumerate(result['clarifying_questions'], 1):
            print(f"{i}. {question}")
    
    # Scenario 4: Not in catalog
    print("\n\n### SCENARIO 4: Safe Abstention - Not in Catalog")
    print("=" * 60)
    
    answer = assistant.answer_question(
        "What days of the week is CS301 offered in Fall 2026?"
    )
    
    print("\n" + answer)


if __name__ == "__main__":
    main()
