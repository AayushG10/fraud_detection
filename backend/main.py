import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List
import uvicorn

from tg_client import get_vertex_count
from fraud_agent import fraud_agent

app = FastAPI(title="FraudGuard AI", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

class TransactionInput(BaseModel):
    transaction_id: str
    amount: float
    email_domain: str = "unknown"
    device_info: str = "unknown"
    device_type: str = "desktop"

class FactorItem(BaseModel):
    description: str
    points: int

class FraudResult(BaseModel):
    transaction_id: str
    amount: float
    risk_score: int
    risk_level: str
    recommendation: str
    factors: List[FactorItem]
    explanation: str
    shared_device_count: int

@app.post("/analyze-transaction", response_model=FraudResult)
async def analyze_transaction(txn: TransactionInput):
    try:
        result = fraud_agent.invoke({
            "transaction_id": txn.transaction_id,
            "amount": txn.amount,
            "email_domain": txn.email_domain,
            "device_info": txn.device_info,
            "device_type": txn.device_type,
            "graph_data": None,
            "fraud_score": None,
            "explanation": None,
            "final_result": None,
        })
        return FraudResult(**result["final_result"])
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/fraud-report")
async def fraud_report():
    return {
        "total_transactions": get_vertex_count("Transaction"),
        "total_devices": get_vertex_count("DeviceInfo"),
        "total_email_domains": get_vertex_count("EmailDomain"),
        "status": "active"
    }

@app.get("/health")
async def health():
    return {"status": "ok"}

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)