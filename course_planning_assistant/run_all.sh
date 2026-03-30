#!/bin/bash
# Master run script for Course Planning Assistant
# Purple Merit AI/ML Engineer Intern Assessment

echo "=========================================="
echo "Course Planning Assistant"
echo "Assessment 1: Agentic RAG Challenge"
echo "=========================================="
echo ""

# Check Python version
echo "Checking Python version..."
python3 --version
echo ""

# Install dependencies
echo "=========================================="
echo "Step 1: Installing Dependencies"
echo "=========================================="
pip install -r requirements.txt -q
echo "✓ Dependencies installed"
echo ""

# Collect data (already done, but can re-run)
echo "=========================================="
echo "Step 2: Data Collection"
echo "=========================================="
python3 src/collect_data.py
echo "✓ Data collected"
echo ""

# Build RAG index
echo "=========================================="
echo "Step 3: Building RAG Index"
echo "=========================================="
python3 src/rag_pipeline.py
echo "✓ RAG index built"
echo ""

# Run demo
echo "=========================================="
echo "Step 4: Running Demo"
echo "=========================================="
python3 src/course_planning_assistant.py
echo "✓ Demo complete"
echo ""

# Run evaluation
echo "=========================================="
echo "Step 5: Running Evaluation"
echo "=========================================="
python3 src/evaluate.py
echo "✓ Evaluation complete"
echo ""

# Summary
echo "=========================================="
echo "✓ ALL STEPS COMPLETE"
echo "=========================================="
echo ""
echo "Results saved to:"
echo "  - outputs/evaluation_metrics.json"
echo "  - outputs/example_1_eligibility_decision.txt"
echo "  - outputs/example_2_course_plan.txt"
echo "  - outputs/example_3_abstention.txt"
echo ""
echo "Documentation:"
echo "  - README.md - Setup and usage guide"
echo "  - docs/WRITEUP.md - Technical write-up"
echo "  - SUBMISSION_SUMMARY.md - Complete overview"
echo ""
echo "Next steps:"
echo "  1. Review outputs/ directory for evaluation results"
echo "  2. Check example transcripts for quality"
echo "  3. See README.md for detailed documentation"
echo ""
echo "Thank you for reviewing this submission!"
echo "=========================================="
