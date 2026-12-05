import pytest
from decimal import Decimal
from handler import execute_action, handle_webhook

@pytest.fixture
def tenant_ctx():
    return {"tenant_id": "test_tenant_001"}

def test_calculate_net_settlement_with_withholding_invariants(tenant_ctx):
    payload = {
        "gross_amount": 1500.0,
        "iss_rate": 0.05,
        "irrf_rate": 0.015,
        "csll_pis_cofins_rate": 0.0465,
        "apply_split_fee_deduction": True,
        "vendor_id": "cus_000123456789",
        "currency": "BRL"
    }
    result = execute_action("calculate_net_settlement_with_withholding", payload, tenant_ctx)
    
    # Calculations:
    # ISS: 1500 * 0.05 = 75.00
    # IRRF: 1500 * 0.015 = 22.50
    # Federal: 1500 * 0.0465 = 69.75
    # Total Tax: 167.25
    # Split Fee: 1500 * 0.035 = 52.50
    # Net: 1500 - 167.25 - 52.50 = 1280.25
    
    assert result["gross"] == 1500.0
    assert result["taxes"]["iss"] == 75.00
    assert result["taxes"]["irrf"] == 22.50
    assert result["taxes"]["federal"] == 69.75
    assert result["net_settlement"] == 1280.25

def test_fiscal_metadata_and_reconciliation_actions(tenant_ctx):
    payload = {"gross_amount": 1000.0, "vendor_id": "v_999"}
    
    # Test NFS-e metadata
    nfs_res = execute_action("generate_fiscal_metadata_for_nfs_e", payload, tenant_ctx)
    assert "nfs_e_payload" in nfs_res
    assert nfs_res["nfs_e_payload"]["service_code"] == "1.07"
    assert nfs_res["nfs_e_payload"]["deductions"] == 50.0  # 1000 * 0.05
    
    # Test Reconciliation
    recon_res = execute_action("reconcile_split_payout_against_tax_liability", payload, tenant_ctx)
    assert recon_res["status"] == "reconciled"
    assert recon_res["vendor_id"] == "v_999"

def test_handle_webhook_logic(tenant_ctx):
    # Test PAYMENT_OVERDUE
    overdue_payload = {"value": 100.0}
    res = handle_webhook("PAYMENT_OVERDUE", overdue_payload, tenant_ctx)
    assert res["handled"] is True
    assert res["data"]["action"] == "apply_penalty"
    assert res["data"]["fees"]["fine"] == 2.0
    
    # Test orders/paid
    order_payload = {"gross_amount": 200.0}
    res_order = handle_webhook("orders/paid", order_payload, tenant_ctx)
    assert res_order["handled"] is True
    assert "net_settlement" in res_order["data"]

def test_boundary_and_invalid_values(tenant_ctx):
    # Zero value resilience
    zero_payload = {"gross_amount": 0.0}
    res = execute_action("calculate_net_settlement_with_withholding", zero_payload, tenant_ctx)
    assert res["net_settlement"] == 0.0
    
    # Unsupported action
    with pytest.raises(ValueError, match="Unsupported action"):
        execute_action("INVALID_ACTION", {}, tenant_ctx)
        
    # Missing keys in webhook
    res_empty = handle_webhook("unknown_event", {}, tenant_ctx)
    assert res_empty["handled"] is False
    assert res_empty["data"] == {}

def test_high_precision_rounding(tenant_ctx):
    # Test rounding behavior (e.g., 0.005 -> 0.01)
    payload = {"gross_amount": 10.005} # 10.005 * 0.05 = 0.50025 -> 0.50
    res = execute_action("calculate_net_settlement_with_withholding", payload, tenant_ctx)
    assert res["taxes"]["iss"] == 0.50
    
    # Test large values
    large_payload = {"gross_amount": 1_000_000.0}
    res_large = execute_action("calculate_net_settlement_with_withholding", large_payload, tenant_ctx)
    assert res_large["net_settlement"] > 0
    assert isinstance(res_large["net_settlement"], float)