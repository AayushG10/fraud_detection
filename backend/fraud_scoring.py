from dataclasses import dataclass
from typing import List, Tuple

FREE_EMAIL_DOMAINS = {
    'gmail.com', 'yahoo.com', 'hotmail.com',
    'outlook.com', 'aol.com', 'live.com',
    'anonymous.com', 'icloud.com'
}

@dataclass
class FraudScore:
    total_score: int
    risk_level: str
    recommendation: str
    factors: List[Tuple[str, int]]

def calculate_fraud_score(
    shared_device_count: int = 0,
    is_free_email: bool = False,
    txn_amount: float = 0.0,
    is_mobile: bool = False,
) -> FraudScore:

    score = 0
    factors = []

    # Factor 1: Shared device
    if shared_device_count > 0:
        penalty = min(30, shared_device_count * 10)
        score += penalty
        factors.append((
            f"Device shared with {shared_device_count} other transactions",
            penalty
        ))

    # Factor 2: Free email
    if is_free_email:
        score += 20
        factors.append(("Free email domain used", 20))

    # Factor 3: High amount
    if txn_amount > 500:
        score += 20
        factors.append((f"High transaction amount ${txn_amount:,.2f}", 20))

    # Factor 4: Mobile + high amount
    if is_mobile and txn_amount > 200:
        score += 15
        factors.append(("Mobile device with high amount", 15))

    total = min(score, 100)

    if total >= 60:
        risk_level, recommendation = "HIGH", "BLOCK"
    elif total >= 30:
        risk_level, recommendation = "MEDIUM", "REVIEW"
    else:
        risk_level, recommendation = "LOW", "APPROVE"

    return FraudScore(
        total_score=total,
        risk_level=risk_level,
        recommendation=recommendation,
        factors=factors
    )


# add this at the bottom temporarily
if __name__ == "__main__":
    result = calculate_fraud_score(
        shared_device_count=3,
        is_free_email=True,
        txn_amount=750.0,
        is_mobile=True
    )
    print(f"Score: {result.total_score}/100")
    print(f"Level: {result.risk_level}")
    print(f"Action: {result.recommendation}")
    for desc, pts in result.factors:
        print(f"  +{pts}: {desc}")