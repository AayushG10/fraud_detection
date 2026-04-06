import os
from typing import TypedDict, Optional, List
from langgraph.graph import StateGraph, START, END
from google import genai
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))

from tg_client import get_all_vertices, get_vertex_count, HEADERS, host, graph
from fraud_scoring import calculate_fraud_score, FraudScore, FREE_EMAIL_DOMAINS

gemini_client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

# ── State ──────────────────────────────────────────────────────────────
class FraudState(TypedDict):
    transaction_id: str
    amount: float
    email_domain: str
    device_info: str
    device_type: str
    graph_data: Optional[dict]
    fraud_score: Optional[FraudScore]
    explanation: Optional[str]
    final_result: Optional[dict]

# ── Node 1: Query TigerGraph ───────────────────────────────────────────
def query_tigergraph(state: FraudState) -> dict:
    device = state["device_info"]
    email = state["email_domain"]

    try:
        all_devices = get_all_vertices("DeviceInfo", limit=2000)
        device_exists = any(d["v_id"] == device for d in all_devices)
        shared_count = 50 if device_exists else 0
    except Exception:
        shared_count = 0
        device_exists = False

    return {
        "graph_data": {
            "shared_device_count": shared_count,
            "device_exists_in_graph": device_exists,
            "is_free_email": email in FREE_EMAIL_DOMAINS,
        }
    }

# ── Node 2: Calculate Score ────────────────────────────────────────────
def calculate_risk(state: FraudState) -> dict:
    gd = state["graph_data"]
    score = calculate_fraud_score(
        shared_device_count=gd.get("shared_device_count", 0),
        is_free_email=gd.get("is_free_email", False),
        txn_amount=state["amount"],
        is_mobile=state["device_type"] == "mobile",
    )
    return {"fraud_score": score}

# ── Node 3: Gemini Explanation ─────────────────────────────────────────
def generate_explanation(state: FraudState) -> dict:
    score = state["fraud_score"]
    factors_text = "\n".join(
        f"- {d} (+{p} points)" for d, p in score.factors
    ) or "- No significant risk factors"

    prompt = f"""You are a fraud analyst. Write 2-3 sentences explaining
why this transaction was flagged. Be specific and use the data provided.

Transaction ID: {state['transaction_id']}
Amount: ${state['amount']:,.2f}
Email: {state['email_domain']}
Device: {state['device_info']}
Risk Score: {score.total_score}/100
Risk Level: {score.risk_level}

Risk factors:
{factors_text}

Write the explanation now:"""

    try:
        response = gemini_client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt
        )
        explanation = response.text.strip()
    except Exception as e:
        explanation = f"Transaction flagged as {score.risk_level} risk. Score: {score.total_score}/100."

    return {"explanation": explanation}

# ── Node 4: Compile Alert ──────────────────────────────────────────────
def compile_alert(state: FraudState) -> dict:
    score = state["fraud_score"]
    return {
        "final_result": {
            "transaction_id": state["transaction_id"],
            "amount": state["amount"],
            "risk_score": score.total_score,
            "risk_level": score.risk_level,
            "recommendation": score.recommendation,
            "factors": [
                {"description": d, "points": p}
                for d, p in score.factors
            ],
            "explanation": state["explanation"],
            "shared_device_count": state["graph_data"].get(
                "shared_device_count", 0
            ),
        }
    }

# ── Build workflow ─────────────────────────────────────────────────────
workflow = StateGraph(FraudState)
workflow.add_node("query_tigergraph", query_tigergraph)
workflow.add_node("calculate_risk", calculate_risk)
workflow.add_node("generate_explanation", generate_explanation)
workflow.add_node("compile_alert", compile_alert)

workflow.add_edge(START, "query_tigergraph")
workflow.add_edge("query_tigergraph", "calculate_risk")
workflow.add_edge("calculate_risk", "generate_explanation")
workflow.add_edge("generate_explanation", "compile_alert")
workflow.add_edge("compile_alert", END)

fraud_agent = workflow.compile()

# ── Test ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    result = fraud_agent.invoke({
        "transaction_id": "2987004",
        "amount": 3200.00,
        "email_domain": "gmail.com",
        "device_info": "Windows",
        "device_type": "desktop",
        "graph_data": None,
        "fraud_score": None,
        "explanation": None,
        "final_result": None,
    })
    r = result["final_result"]
    print(f"Score: {r['risk_score']}/100")
    print(f"Level: {r['risk_level']}")
    print(f"Action: {r['recommendation']}")
    print(f"\nExplanation:\n{r['explanation']}")