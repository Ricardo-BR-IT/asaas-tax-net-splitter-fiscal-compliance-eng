# Asaas Tax-Net Splitter & Fiscal Compliance Engine (ASAAS)

Automates the precise calculation and withholding of Brazilian federal taxes (ISS, IRRF, CSLL, PIS, COFINS) on split payments, ensuring net-of-tax settlements are deposited into sub-account wallets while generating compliant fiscal metadata for NFS-e issuance.

- **Live Cloud Console & OAuth Install:** https://www.cronorio.com.br/platform-hub/apps/asaas/asaas-tax-net-splitter-fiscal-compliance-eng
- **REST Execution Endpoint:** `https://www.cronorio.com.br/platform-hub/api/asaas/asaas-tax-net-splitter-fiscal-compliance-eng/execute`
- **Webhook Receiver:** `https://www.cronorio.com.br/platform-hub/webhooks/asaas/asaas-tax-net-splitter-fiscal-compliance-eng`
- **Commercial License (Stripe / PIX):** https://www.cronorio.com.br/venture-studio/apps/asaas-tax-net-splitter-fiscal-compliance-eng/checkout.php?plan=Pro&amount=79

## Run Tests Locally
```bash
pytest test_handler.py -v
```
