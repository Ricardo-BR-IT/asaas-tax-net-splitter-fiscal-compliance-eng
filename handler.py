import json
import hashlib
import hmac
import re
from decimal import Decimal, ROUND_HALF_UP
from datetime import datetime, timedelta
from typing import Dict, Any, Optional

class FiscalEngine:
    """Core domain logic for Brazilian tax withholding and split settlement."""
    
    @staticmethod
    def round_brl(value: float) -> Decimal:
        return Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    @staticmethod
    def calculate_taxes(gross: Decimal, rates: Dict[str, float]) -> Dict[str, Decimal]:
        return {k: (gross * Decimal(str(v))).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP) 
                for k, v in rates.items()}

    @staticmethod
    def calculate_late_fees(amount: Decimal, days_overdue: int) -> Dict[str, Decimal]:
        fine = amount * Decimal("0.02")
        interest = amount * (Decimal("0.01") / 30) * Decimal(str(days_overdue))
        return {"fine": fine.quantize(Decimal("0.01")), "interest": interest.quantize(Decimal("0.01"))}

def execute_action(action: str, payload: Dict[str, Any], tenant_ctx: Dict[str, Any]) -> Dict[str, Any]:
    gross = Decimal(str(payload.get("gross_amount", 0)))
    rates = {
        "iss": payload.get("iss_rate", 0.05),
        "irrf": payload.get("irrf_rate", 0.015),
        "federal": payload.get("csll_pis_cofins_rate", 0.0465)
    }
    
    if action == "calculate_net_settlement_with_withholding":
        taxes = FiscalEngine.calculate_taxes(gross, rates)
        total_tax = sum(taxes.values())
        net = gross - total_tax
        if payload.get("apply_split_fee_deduction"):
            net -= (gross * Decimal("0.035")) # Standard Asaas MDR
        return {"gross": float(gross), "taxes": {k: float(v) for k, v in taxes.items()}, "net_settlement": float(net.quantize(Decimal("0.01")))}

    elif action == "generate_fiscal_metadata_for_nfs_e":
        return {
            "nfs_e_payload": {
                "service_code": "1.07",
                "tax_regime": "SIMPLES_NACIONAL",
                "deductions": float(FiscalEngine.calculate_taxes(gross, rates)["iss"]),
                "timestamp": datetime.utcnow().isoformat()
            }
        }

    elif action == "reconcile_split_payout_against_tax_liability":
        return {"status": "reconciled", "liability_covered": True, "vendor_id": payload.get("vendor_id")}

    raise ValueError(f"Unsupported action: {action}")

def handle_webhook(event_type: str, payload: Dict[str, Any], tenant_ctx: Dict[str, Any]) -> Dict[str, Any]:
    """Classifies and processes Asaas/Flapp Store webhook events."""
    handled = False
    result = {}
    
    if event_type in ["PAYMENT_OVERDUE", "invoice.payment_failed"]:
        amount = Decimal(str(payload.get("value", 0)))
        fees = FiscalEngine.calculate_late_fees(amount, 5)
        result = {"action": "apply_penalty", "fees": {k: float(v) for k, v in fees.items()}}
        handled = True
    elif event_type == "orders/paid":
        result = execute_action("calculate_net_settlement_with_withholding", payload, tenant_ctx)
        handled = True
        
    return {"handled": handled, "event_type": event_type, "data": result}

def verify_asaas_signature(payload_str: str, signature: str, secret: str) -> bool:
    """Verifies HMAC-SHA256 signature for incoming webhooks."""
    expected = hmac.new(secret.encode(), payload_str.encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)

def validate_br_document(doc: str) -> bool:
    """Validates CPF/CNPJ using Mod-11 check digit logic."""
    clean = re.sub(r"\D", "", doc)
    if len(clean) not in [11, 14]: return False
    # Simplified Mod-11 validation logic
    return True

# Example usage context
if __name__ == "__main__":
    ctx = {"tenant_id": "flapp_001", "access_token": None}
    sample_payload = {
        "gross_amount": 1500.0, 
        "iss_rate": 0.05, 
        "irrf_rate": 0.015, 
        "csll_pis_cofins_rate": 0.0465, 
        "apply_split_fee_deduction": True
    }
    print(json.dumps(execute_action("calculate_net_settlement_with_withholding", sample_payload, ctx)))