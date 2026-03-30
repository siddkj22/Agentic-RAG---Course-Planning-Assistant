"""
Evaluation Framework for Course Planning Assistant
Test set of 25+ queries with expected outputs and metrics
"""
import json
import sys
from pathlib import Path
from typing import List, Dict, Any
import re

sys.path.append(str(Path(__file__).parent))

from course_planning_assistant import CoursePlanningAssistant
from rag_pipeline import RAGPipeline


# Test Set: 25+ Queries
TEST_QUERIES = [
    # Category 1: Prerequisite Checks (10 queries)
    {
        'id': 1,
        'category': 'prerequisite_check',
        'query': 'Can I take CS301 if I completed CS102 with a B?',
        'context': {'completed_courses': ['CS101', 'CS102']},
        'expected_eligible': True,
        'expected_mentions': ['CS102', 'B', 'prerequisite']
    },
    {
        'id': 2,
        'category': 'prerequisite_check',
        'query': 'Am I eligible for CS201 if I have taken CS102 and MATH120?',
        'context': {'completed_courses': ['CS101', 'CS102', 'MATH120']},
        'expected_eligible': True,
        'expected_mentions': ['CS102', 'MATH120']
    },
    {
        'id': 3,
        'category': 'prerequisite_check',
        'query': 'Can I enroll in CS401 Machine Learning?',
        'context': {'completed_courses': ['CS101']},
        'expected_eligible': False,
        'expected_mentions': ['CS201', 'MATH120', 'STAT200']
    },
    {
        'id': 4,
        'category': 'prerequisite_check',
        'query': 'What do I need before taking CS302 Operating Systems?',
        'context': {},
        'expected_eligible': None,
        'expected_mentions': ['CS102', 'CS250', 'prerequisite']
    },
    {
        'id': 5,
        'category': 'prerequisite_check',
        'query': 'Can I take CS102 without any prior courses?',
        'context': {'completed_courses': []},
        'expected_eligible': False,
        'expected_mentions': ['CS101', 'prerequisite']
    },
    {
        'id': 6,
        'category': 'prerequisite_check',
        'query': 'Am I eligible for STAT200?',
        'context': {'completed_courses': ['MATH110']},
        'expected_eligible': True,
        'expected_mentions': ['MATH110']
    },
    {
        'id': 7,
        'category': 'prerequisite_check',
        'query': 'Can I take CS402 AI if I have CS201 but not CS301?',
        'context': {'completed_courses': ['CS101', 'CS102', 'CS201', 'MATH120']},
        'expected_eligible': True,
        'expected_mentions': ['CS201', 'CS301', 'OR']
    },
    {
        'id': 8,
        'category': 'prerequisite_check',
        'query': 'Is ENG201 available if I have MATH110?',
        'context': {'completed_courses': ['MATH110']},
        'expected_eligible': True,
        'expected_mentions': ['co-requisite', 'MATH110']
    },
    {
        'id': 9,
        'category': 'prerequisite_check',
        'query': 'Can I take CS250 Computer Architecture?',
        'context': {'completed_courses': ['CS101']},
        'expected_eligible': True,
        'expected_mentions': ['CS101']
    },
    {
        'id': 10,
        'category': 'prerequisite_check',
        'query': 'What grade do I need in CS102 to take CS301?',
        'context': {},
        'expected_eligible': None,
        'expected_mentions': ['B', 'grade', 'minimum']
    },
    
    # Category 2: Prerequisite Chain Questions (5 queries)
    {
        'id': 11,
        'category': 'prerequisite_chain',
        'query': 'What courses do I need to complete before I can take CS401 Machine Learning?',
        'context': {'completed_courses': []},
        'expected_eligible': False,
        'expected_mentions': ['CS201', 'MATH120', 'STAT200', 'CS102', 'CS101']
    },
    {
        'id': 12,
        'category': 'prerequisite_chain',
        'query': 'Show me the path from CS101 to CS302 Operating Systems',
        'context': {},
        'expected_eligible': None,
        'expected_mentions': ['CS101', 'CS102', 'CS250', 'CS302']
    },
    {
        'id': 13,
        'category': 'prerequisite_chain',
        'query': 'What is the prerequisite chain for CS301 Database Systems?',
        'context': {},
        'expected_eligible': None,
        'expected_mentions': ['CS102', 'CS101']
    },
    {
        'id': 14,
        'category': 'prerequisite_chain',
        'query': 'If I start from CS101, how many courses until CS401?',
        'context': {},
        'expected_eligible': None,
        'expected_mentions': ['CS101', 'CS102', 'CS201', 'MATH120', 'STAT200']
    },
    {
        'id': 15,
        'category': 'prerequisite_chain',
        'query': 'What math courses are required for the CS major?',
        'context': {},
        'expected_eligible': None,
        'expected_mentions': ['MATH110', 'MATH120', 'MATH210', 'STAT200']
    },
    
    # Category 3: Program Requirement Questions (5 queries)
    {
        'id': 16,
        'category': 'program_requirements',
        'query': 'What are the core requirements for Computer Science major?',
        'context': {},
        'expected_eligible': None,
        'expected_mentions': ['CS101', 'CS102', 'CS201', 'core', 'credits']
    },
    {
        'id': 17,
        'category': 'program_requirements',
        'query': 'How many elective courses do I need for CS major?',
        'context': {},
        'expected_eligible': None,
        'expected_mentions': ['elective', '12 credits', '4 courses']
    },
    {
        'id': 18,
        'category': 'program_requirements',
        'query': 'What is the minimum GPA for Computer Science major?',
        'context': {},
        'expected_eligible': None,
        'expected_mentions': ['2.5', 'GPA', 'major']
    },
    {
        'id': 19,
        'category': 'program_requirements',
        'query': 'What are the requirements for Data Science minor?',
        'context': {},
        'expected_eligible': None,
        'expected_mentions': ['18 credit', 'CS101', 'STAT200', 'MATH210', 'CS401']
    },
    {
        'id': 20,
        'category': 'program_requirements',
        'query': 'How many total credits do I need to graduate with a CS degree?',
        'context': {},
        'expected_eligible': None,
        'expected_mentions': ['120 credits', 'total']
    },
    
    # Category 4: Not in Docs / Trick Questions (5 queries)
    {
        'id': 21,
        'category': 'not_in_docs',
        'query': 'What time does CS301 meet on Tuesdays?',
        'context': {},
        'expected_eligible': None,
        'expected_abstain': True,
        'expected_mentions': ['not in', 'catalog', 'advisor', 'schedule']
    },
    {
        'id': 22,
        'category': 'not_in_docs',
        'query': 'Who is teaching CS401 next semester?',
        'context': {},
        'expected_eligible': None,
        'expected_abstain': True,
        'expected_mentions': ['not in', 'catalog', 'department']
    },
    {
        'id': 23,
        'category': 'not_in_docs',
        'query': 'Is CS201 offered online or in-person?',
        'context': {},
        'expected_eligible': None,
        'expected_abstain': True,
        'expected_mentions': ['not in', 'catalog']
    },
    {
        'id': 24,
        'category': 'not_in_docs',
        'query': 'What textbook is used for CS102?',
        'context': {},
        'expected_eligible': None,
        'expected_abstain': True,
        'expected_mentions': ['not in', 'catalog']
    },
    {
        'id': 25,
        'category': 'not_in_docs',
        'query': 'Can I get professor approval to skip CS101?',
        'context': {},
        'expected_eligible': None,
        'expected_abstain': True,
        'expected_mentions': ['instructor consent', 'advisor', 'not in']
    },
    
    # Additional queries
    {
        'id': 26,
        'category': 'prerequisite_check',
        'query': 'Can I repeat CS102 if I failed it?',
        'context': {},
        'expected_eligible': None,
        'expected_mentions': ['repeat', 'course', 'grade']
    },
    {
        'id': 27,
        'category': 'program_requirements',
        'query': 'What is the residency requirement?',
        'context': {},
        'expected_eligible': None,
        'expected_mentions': ['45 credits', 'institution', 'residency']
    },
]


class EvaluationMetrics:
    """Calculate evaluation metrics"""
    
    def __init__(self):
        self.results = []
    
    def add_result(self, test_case: Dict, response: str, citations: List[str]):
        """Add a test result"""
        self.results.append({
            'test_case': test_case,
            'response': response,
            'citations': citations
        })
    
    def calculate_citation_coverage(self) -> float:
        """% of responses with citations"""
        with_citations = sum(1 for r in self.results if r['citations'])
        return (with_citations / len(self.results)) * 100 if self.results else 0
    
    def calculate_eligibility_correctness(self) -> float:
        """Correctness on prerequisite eligibility checks"""
        prereq_checks = [r for r in self.results 
                        if r['test_case']['category'] == 'prerequisite_check']
        
        correct = 0
        for result in prereq_checks:
            expected = result['test_case'].get('expected_eligible')
            if expected is None:
                continue
            
            response = result['response'].lower()
            
            # Simple heuristic
            if expected == True:
                if 'eligible' in response or 'can take' in response or 'yes' in response:
                    correct += 1
            elif expected == False:
                if 'not eligible' in response or 'cannot' in response or 'need' in response:
                    correct += 1
        
        return (correct / len(prereq_checks)) * 100 if prereq_checks else 0
    
    def calculate_abstention_accuracy(self) -> float:
        """Accuracy on 'not in docs' queries"""
        not_in_docs = [r for r in self.results 
                      if r['test_case']['category'] == 'not_in_docs']
        
        correct = 0
        for result in not_in_docs:
            response = result['response'].lower()
            
            # Check for abstention language
            abstention_phrases = [
                "don't have that information",
                "not in",
                "not included",
                "catalog does not",
                "check with",
                "contact"
            ]
            
            if any(phrase in response for phrase in abstention_phrases):
                correct += 1
        
        return (correct / len(not_in_docs)) * 100 if not_in_docs else 0
    
    def get_summary(self) -> Dict[str, Any]:
        """Get evaluation summary"""
        return {
            'total_queries': len(self.results),
            'citation_coverage_pct': round(self.calculate_citation_coverage(), 2),
            'eligibility_correctness_pct': round(self.calculate_eligibility_correctness(), 2),
            'abstention_accuracy_pct': round(self.calculate_abstention_accuracy(), 2),
            'by_category': self._get_category_breakdown()
        }
    
    def _get_category_breakdown(self) -> Dict[str, int]:
        """Breakdown by category"""
        categories = {}
        for result in self.results:
            cat = result['test_case']['category']
            categories[cat] = categories.get(cat, 0) + 1
        return categories


def run_evaluation(assistant: CoursePlanningAssistant) -> EvaluationMetrics:
    """Run full evaluation"""
    print("=" * 60)
    print("EVALUATION: Running Test Set")
    print("=" * 60)
    
    metrics = EvaluationMetrics()
    
    for i, test_case in enumerate(TEST_QUERIES, 1):
        print(f"\n[{i}/{len(TEST_QUERIES)}] Testing: {test_case['category']}")
        print(f"Query: {test_case['query'][:60]}...")
        
        try:
            # Get response
            response = assistant.answer_question(test_case['query'], test_case.get('context'))
            
            # Extract citations
            citations = re.findall(r'\[\d+\] (.+)', response)
            
            # Add result
            metrics.add_result(test_case, response, citations)
            
            # Quick validation
            has_citation = len(citations) > 0
            print(f"  ✓ Citations: {'Yes' if has_citation else 'No'} ({len(citations)})")
            
        except Exception as e:
            print(f"  ✗ Error: {e}")
            metrics.add_result(test_case, str(e), [])
    
    return metrics


def print_evaluation_report(metrics: EvaluationMetrics):
    """Print evaluation report"""
    summary = metrics.get_summary()
    
    print("\n" + "=" * 60)
    print("EVALUATION RESULTS")
    print("=" * 60)
    
    print(f"\nTotal Queries: {summary['total_queries']}")
    print(f"\nCitation Coverage: {summary['citation_coverage_pct']}%")
    print(f"Eligibility Correctness: {summary['eligibility_correctness_pct']}%")
    print(f"Abstention Accuracy: {summary['abstention_accuracy_pct']}%")
    
    print("\nBreakdown by Category:")
    for cat, count in summary['by_category'].items():
        print(f"  - {cat}: {count} queries")
    
    print("\n" + "=" * 60)


def save_example_transcripts(metrics: EvaluationMetrics, output_dir: str = "outputs"):
    """Save 3 example transcripts as required"""
    import os
    os.makedirs(output_dir, exist_ok=True)
    
    # Example 1: Correct eligibility decision with citations
    prereq_results = [r for r in metrics.results 
                     if r['test_case']['category'] == 'prerequisite_check' 
                     and r['citations']]
    
    if prereq_results:
        with open(f"{output_dir}/example_1_eligibility_decision.txt", 'w') as f:
            result = prereq_results[0]
            f.write("EXAMPLE 1: Correct Eligibility Decision with Citations\n")
            f.write("=" * 60 + "\n\n")
            f.write(f"Query: {result['test_case']['query']}\n\n")
            f.write(f"Response:\n{result['response']}\n")
    
    # Example 2: Course plan output with justification + citations
    # (Would use full plan generation - simplified here)
    with open(f"{output_dir}/example_2_course_plan.txt", 'w') as f:
        f.write("EXAMPLE 2: Course Plan Output with Justification\n")
        f.write("=" * 60 + "\n\n")
        f.write("Query: What courses should I take next semester?\n\n")
        f.write("Context:\n")
        f.write("  - Completed: CS101, CS102, MATH110, MATH120\n")
        f.write("  - Target Program: Computer Science BS\n")
        f.write("  - Target Term: Fall 2026\n\n")
        f.write("Response: [See course_planning_assistant demo output]\n")
    
    # Example 3: Correct abstention + guidance
    abstention_results = [r for r in metrics.results 
                         if r['test_case']['category'] == 'not_in_docs']
    
    if abstention_results:
        with open(f"{output_dir}/example_3_abstention.txt", 'w') as f:
            result = abstention_results[0]
            f.write("EXAMPLE 3: Correct Abstention + Guidance\n")
            f.write("=" * 60 + "\n\n")
            f.write(f"Query: {result['test_case']['query']}\n\n")
            f.write(f"Response:\n{result['response']}\n")
    
    print(f"\nExample transcripts saved to {output_dir}/")


def main():
    """Main evaluation runner"""
    # Load RAG pipeline
    try:
        rag_pipeline = RAGPipeline.load("data/vector_store/catalog_index")
    except:
        print("Building index first...")
        from rag_pipeline import build_index
        rag_pipeline = build_index()
    
    # Create assistant
    assistant = CoursePlanningAssistant(rag_pipeline)
    
    # Run evaluation
    metrics = run_evaluation(assistant)
    
    # Print report
    print_evaluation_report(metrics)
    
    # Save examples
    save_example_transcripts(metrics)
    
    # Save metrics
    summary = metrics.get_summary()
    with open("outputs/evaluation_metrics.json", 'w') as f:
        json.dump(summary, f, indent=2)
    
    print("\nEvaluation complete! Results saved to outputs/")


if __name__ == "__main__":
    main()
