
import time
import csv
from pathlib import Path

import httpx


BASE_URL = "http://127.0.0.1:8000"
ASK_ENDPOINT = f"{BASE_URL}/ask"

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RESULTS_FILE = Path(__file__).resolve().parent / "results.csv"


# The evaluation set covers the 15 policy questions mapped
# from the assignment materials.
TEST_CASES = [
    {
        "id": 1,
        "question": "How many days of annual leave do full-time employees receive after probation?",
        "should_answer": True,
        "required_groups": [
            ["20 working days", "20 days"],
            ["after completing probation", "after probation"]
        ],
        "expected_citations": {
            ("01_annual_leave_policy", "3")
        }
    },
    {
        "id": 2,
        "question": "How many unused annual leave days can employees carry over, and when must they use them?",
        "should_answer": True,
        "required_groups": [
            ["5", "5 days"],
            ["31 March", "march"]
        ],
        "expected_citations": {
            ("01_annual_leave_policy", "5")
        }
    },
    {
        "id": 3,
        "question": "When must an employee provide a medical certificate for sick leave?",
        "should_answer": True,
        "required_groups": [
            ["2 consecutive working days", "more than 2 consecutive working days"]
        ],
        "expected_citations": {
            ("02_sick_leave_policy", "3")
        }
    },
    {
        "id": 4,
        "question": "How many days per week must hybrid employees work from the Lagos office?",
        "should_answer": True,
        "required_groups": [
            ["2 days", "two days"],
            ["tuesday", "thursday"]
        ],
        "expected_citations": {
            ("03_remote_and_hybrid_work_policy", "1")
        }
    },
    {
        "id": 5,
        "question": "How far in advance must international business travel be requested?",
        "should_answer": True,
        "required_groups": [
            ["21 days", "21 days ahead"]
        ],
        "expected_citations": {
            ("04_business_travel_policy", "2")
        }
    },
    {
        "id": 6,
        "question": "How long do employees have to submit expense reimbursement claims?",
        "should_answer": True,
        "required_groups": [
            ["30 days", "30 calendar days"]
        ],
        "expected_citations": {
            ("05_expense_reimbursement_policy", "2")
        }
    },
    {
        "id": 7,
        "question": "What should an employee do if their company laptop is stolen?",
        "should_answer": True,
        "required_groups": [
            ["24 hours", "within 24 hours"],
            ["it"]
        ],
        "expected_citations": {
            ("06_it_equipment_and_security_policy", "2")
        }
    },
    {
        "id": 8,
        "question": "What is the annual learning and development budget for permanent employees?",
        "should_answer": True,
        "required_groups": [
            ["400,000", "400000"],
            ["annual", "per year"]
        ],
        "expected_citations": {
            ("07_learning_and_development_policy", "1")
        }
    },
    {
        "id": 9,
        "question": "How much paternity leave do fathers and partners receive?",
        "should_answer": True,
        "required_groups": [
            ["10 working days", "10 days"],
            ["full pay"]
        ],
        "expected_citations": {
            ("08_parental_leave_policy", "2")
        }
    },
    {
        "id": 10,
        "question": "A supplier gives an employee a gift worth NGN25,000. What should the employee do?",
        "should_answer": True,
        "required_groups": [
            ["15,000", "15000"],
            ["5 working days", "five working days"],
            ["compliance", "declare"]
        ],
        "expected_citations": {
            ("09_code_of_conduct_gifts_policy", "2")
        }
    },
    {
        "id": 11,
        "question": "An employee books a domestic hotel for NGN70,000 per night and submits a claim above NGN50,000. Is the hotel within the limit, and whose approval is required for the claim?",
        "should_answer": True,
        "required_groups": [
            ["80,000", "80000"],
            ["50,000", "50000"],
            ["line manager"],
            ["finance"]
        ],
        "expected_citations": {
            ("04_business_travel_policy", "4"),
            ("05_expense_reimbursement_policy", "3")
        }
    },
    {
        "id": 12,
        "question": "An employee completes a NGN300,000 certification paid for by the company and resigns within 12 months of completing it. How much must they repay? What happens to their accrued unused annual leave?",
        "should_answer": True,
        "required_groups": [
            ["50%"],
            ["150,000", "150000"],
            ["basic daily rate"]
        ],
        "expected_citations": {
            ("07_learning_and_development_policy", "4"),
            ("01_annual_leave_policy", "6")
        }
    },
    {
        "id": 13,
        "question": "What percentage of an employee's salary does the company contribute to their pension?",
        "should_answer": False,
        "required_groups": [],
        "expected_citations": set()
    },
    {
        "id": 14,
        "question": "Can employees bring their dogs to the office?",
        "should_answer": False,
        "required_groups": [],
        "expected_citations": set()
    },
    {
        "id": 15,
        "question": "When do employee stock options vest?",
        "should_answer": False,
        "required_groups": [],
        "expected_citations": set()
    }
]


def check_answer(answer, required_groups):
    """
    Each group contains alternative phrases.
    At least one phrase in every group must appear.
    """
    answer_lower = answer.lower()

    return all(
        any(term.lower() in answer_lower for term in group)
        for group in required_groups
    )


def get_citation_set(citations):
    return {
        (item.get("doc_id"), str(item.get("section")))
        for item in citations
    }


def evaluate_case(client, test_case):
    time.sleep(2)
    
    question = test_case["question"]

    try:
        response = client.post(
            ASK_ENDPOINT,
            json={"question": question},
            timeout=180.0
        )

        response.raise_for_status()
        data = response.json()

        answered = data["answered"]
        answer = data["answer"]
        citations = data["citations"]

        citation_set = get_citation_set(citations)
        expected_citations = test_case["expected_citations"]

        citations_text = ";".join(
            f"{doc_id}#{section}"
            for doc_id, section in sorted(citation_set)
        )

        if not test_case["should_answer"]:
            if not answered and not citations:
                outcome = "correct_refusal"
                notes = "Correctly refused an unsupported question."
            elif answered:
                outcome = "missed_refusal"
                notes = "Answered a question not supported by the policies."
            else:
                outcome = "incorrect"
                notes = "Refusal response contained unexpected citations."

        elif not answered:
            outcome = "wrong_refusal"
            notes = "Refused a question that should be answerable."

        else:
            content_correct = check_answer(
                answer,
                test_case["required_groups"]
            )

            citations_correct = expected_citations.issubset(citation_set)

            if content_correct and citations_correct:
                outcome = "correct"
                notes = "Answer content and expected citations are correct."

            elif content_correct or (
                expected_citations.intersection(citation_set)
            ):
                outcome = "partially_correct"
                notes = (
                    f"Content correct: {content_correct}. "
                    f"Expected citations present: {citations_correct}."
                )

            else:
                outcome = "incorrect"
                notes = (
                    "Answer did not satisfy the expected content "
                    "or citation requirements."
                )

        return {
            "id": test_case["id"],
            "question": question,
            "answered": answered,
            "answer": answer,
            "citations": citations_text,
            "outcome": outcome,
            "notes": notes
        }

    except Exception as error:
        return {
            "id": test_case["id"],
            "question": question,
            "answered": "",
            "answer": "",
            "citations": "",
            "outcome": "incorrect",
            "notes": f"Evaluation/API error: {error}"
        }

def main():
    print("Starting company policy assistant evaluation...")
    print(f"Testing {len(TEST_CASES)} questions.\n")

    results = []

    with httpx.Client() as client:
        for test_case in TEST_CASES:
            print(
                f"Evaluating question {test_case['id']}/"
                f"{len(TEST_CASES)}..."
            )

            result = evaluate_case(client, test_case)
            results.append(result)

            print(f"Outcome: {result['outcome']}\n")

    fieldnames = [
        "id",
        "question",
        "answered",
        "answer",
        "citations",
        "outcome",
        "notes"
    ]

    with open(
        RESULTS_FILE,
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as csvfile:
        writer = csv.DictWriter(
            csvfile,
            fieldnames=fieldnames
        )
        writer.writeheader()
        writer.writerows(results)

    # Print evaluation summary.
    counts = {}

    for result in results:
        outcome = result["outcome"]
        counts[outcome] = counts.get(outcome, 0) + 1

    print("=" * 55)
    print("EVALUATION SUMMARY")
    print("=" * 55)

    for outcome in [
        "correct",
        "partially_correct",
        "incorrect",
        "correct_refusal",
        "wrong_refusal",
        "missed_refusal"
    ]:
        print(f"{outcome}: {counts.get(outcome, 0)}")

    successful = (
        counts.get("correct", 0)
        + counts.get("correct_refusal", 0)
    )

    print("-" * 55)
    print(f"Total questions: {len(results)}")
    print(f"Fully successful: {successful}/{len(results)}")
    print(f"Results saved to: {RESULTS_FILE}")


if __name__ == "__main__":
    main()
